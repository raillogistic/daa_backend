from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string


def send_approval_request_notification(approval_instance, step):
    """Send notification to approver when step is activated"""
    document = approval_instance.content_object
    approver = step.approver
    
    doc_type = document.__class__.__name__
    doc_ref = getattr(document, 'reference', 'N/A')
    
    if not step.send_email or not approver.email:
        return
    
    subject = f"[Approbation Requise] {doc_type} {doc_ref}"
    
    message = f"""
Bonjour {approver.get_full_name()},

Une nouvelle {doc_type} nécessite votre approbation:

Référence: {doc_ref}
Titre: {document.title}
Créateur: {document.creator.get_full_name()}
Département: {document.department.name}
Fournisseur: {document.supplier.name}

Étape: {step.name}
Votre Action: Approuver ou Rejeter

Veuillez vous connecter au système pour traiter cette demande.

Cordialement,
Système de Gestion des Achats
    """
    
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [approver.email],
        fail_silently=True,
    )


def send_approval_complete_notification(approval_instance):
    """Send notification when approval workflow is complete"""
    document = approval_instance.content_object
    
    doc_type = document.__class__.__name__
    doc_ref = getattr(document, 'order_number', None) or getattr(document, 'reference', 'N/A')
    
    subject = f"[Approuvée] {doc_type} {doc_ref}"
    
    message = f"""
Bonjour,

La {doc_type} suivante a été entièrement approuvée:

Référence: {doc_ref}
Titre: {document.title}
Créateur: {document.creator.get_full_name()}
Département: {document.department.name}
Fournisseur: {document.supplier.name}

Toutes les étapes d'approbation ont été complétées avec succès.

Cordialement,
Système de Gestion des Achats
    """
    
    # Collect recipients
    recipients = []
    
    if document.creator.email:
        recipients.append(document.creator.email)
    
    if document.department.manager and document.department.manager.email:
        recipients.append(document.department.manager.email)
    
    for approver in approval_instance.get_all_approvers():
        if approver.email and approver.email not in recipients:
            recipients.append(approver.email)
    
    if recipients:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            recipients,
            fail_silently=True,
        )


def send_rejection_notification(approval_instance, approver, reason):
    """Send notification when document is rejected"""
    document = approval_instance.content_object
    
    doc_type = document.__class__.__name__
    doc_ref = getattr(document, 'reference', 'N/A')
    
    subject = f"[Rejetée] {doc_type} {doc_ref}"
    
    message = f"""
Bonjour {document.creator.get_full_name()},

Votre {doc_type} a été rejetée:

Référence: {doc_ref}
Titre: {document.title}
Rejetée par: {approver.get_full_name()}
Raison: {reason}

Vous pouvez modifier et soumettre à nouveau votre demande.

Cordialement,
Système de Gestion des Achats
    """
    
    if document.creator.email:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [document.creator.email],
            fail_silently=True,
        )
