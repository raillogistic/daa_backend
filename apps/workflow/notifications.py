from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string


def get_document_type_name(class_name):
    """Get French name for document class"""
    translations = {
        'PurchaseRequest': "Demande d'achat",
        'PurchaseOrder': "Bon de commande",
        'PaymentRequest': "Demande de paiement",
    }
    return translations.get(class_name, class_name)


def send_approval_request_notification(approval_instance, step):
    """Send notification to approver when step is activated"""
    document = approval_instance.content_object
    approver = step.approver
    
    doc_type = document.__class__.__name__
    doc_type_name = get_document_type_name(doc_type)
    doc_ref = getattr(document, 'reference', 'N/A')
    
    if not step.send_email or not approver.email:
        return
    
    # Handle PaymentRequest which doesn't have title/department directly
    doc_title = getattr(document, 'title', None)
    if not doc_title and hasattr(document, 'supplier'):
        doc_title = f"Demande de paiement - {document.supplier.name if document.supplier else 'N/A'}"
    
    doc_department = getattr(document, 'department', None)
    if not doc_department and hasattr(document, 'creator') and document.creator:
        doc_department = getattr(document.creator, 'department', None)
    
    subject = f"[Approbation Requise] {doc_type_name} {doc_ref}"
    
    message = f"""
Bonjour {approver.get_full_name()},

Une nouvelle {doc_type_name} nécessite votre approbation:

Référence: {doc_ref}
Titre: {doc_title or doc_ref}
Créateur: {document.creator.get_full_name()}
Département: {doc_department.name if doc_department else 'N/A'}
Fournisseur: {getattr(document, 'supplier', None) and document.supplier.name or 'N/A'}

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
    doc_type_name = get_document_type_name(doc_type)
    doc_ref = getattr(document, 'order_number', None) or getattr(document, 'reference', 'N/A')
    
    # Handle PaymentRequest which doesn't have title/department directly
    doc_title = getattr(document, 'title', None)
    if not doc_title and hasattr(document, 'supplier'):
        doc_title = f"Demande de paiement - {document.supplier.name if document.supplier else 'N/A'}"
    
    doc_department = getattr(document, 'department', None)
    if not doc_department and hasattr(document, 'creator') and document.creator:
        doc_department = getattr(document.creator, 'department', None)
    
    subject = f"[Approuvée] {doc_type_name} {doc_ref}"
    
    message = f"""
Bonjour,

La {doc_type_name} suivante a été entièrement approuvée:

Référence: {doc_ref}
Titre: {doc_title or doc_ref}
Créateur: {document.creator.get_full_name()}
Département: {doc_department.name if doc_department else 'N/A'}
Fournisseur: {getattr(document, 'supplier', None) and document.supplier.name or 'N/A'}

Toutes les étapes d'approbation ont été complétées avec succès.

Cordialement,
Système de Gestion des Achats
    """
    
    # Collect recipients
    recipients = []
    
    if document.creator.email:
        recipients.append(document.creator.email)
    
    doc_department = getattr(document, 'department', None)
    if not doc_department and hasattr(document, 'creator') and document.creator:
        doc_department = getattr(document.creator, 'department', None)
    
    if doc_department and doc_department.manager and doc_department.manager.email:
        recipients.append(doc_department.manager.email)
    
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
    doc_type_name = get_document_type_name(doc_type)
    doc_ref = getattr(document, 'reference', 'N/A')
    
    # Handle PaymentRequest which doesn't have title/department directly
    doc_title = getattr(document, 'title', None)
    if not doc_title and hasattr(document, 'supplier'):
        doc_title = f"Demande de paiement - {document.supplier.name if document.supplier else 'N/A'}"
    
    subject = f"[Rejetée] {doc_type_name} {doc_ref}"
    
    message = f"""
Bonjour {document.creator.get_full_name()},

Votre {doc_type_name} a été rejetée:

Référence: {doc_ref}
Titre: {doc_title or doc_ref}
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
