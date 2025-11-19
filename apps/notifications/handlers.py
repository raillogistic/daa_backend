"""
Signal handlers for purchase management system
"""
from django.contrib.auth.models import User
from .services import NotificationService, NotificationBuilder, PurchaseNotificationService


class PurchaseNotificationHandler:
    """Handler for purchase-related notifications"""
    
    @staticmethod
    def notify_approval_request(document, step, approver):
        """Notify approver of new approval request"""
        doc_type = document.__class__.__name__
        doc_type_name = PurchaseNotificationService.get_document_type_name(doc_type)
        doc_ref = getattr(document, 'reference', 'N/A')
        
        # In-app notification
        NotificationBuilder() \
            .to(approver) \
            .with_title(f"Approbation requise: {doc_type_name} {doc_ref}") \
            .with_message(
                f"Une nouvelle {doc_type_name} nécessite votre approbation.\n\n"
                f"Référence: {doc_ref}\n"
                f"Titre: {document.title}\n"
                f"Créateur: {document.creator.get_full_name()}\n"
                f"Département: {document.department.name}\n"
                f"Étape: {step.name}"
            ) \
            .of_type('approval_request') \
            .with_priority(3) \
            .related_to(document) \
            .send()
        
        # Email notification
        if step.send_email and approver.email:
            subject = f"[Approbation Requise] {doc_type_name} {doc_ref}"
            body = f"""
Bonjour {approver.get_full_name()},

Une nouvelle {doc_type_name} nécessite votre approbation:

Référence: {doc_ref}
Titre: {document.title}
Créateur: {document.creator.get_full_name()}
Département: {document.department.name}
Fournisseur: {document.supplier.name}
Montant Total: {document.get_total_amount():.2f}

Étape: {step.name}
Votre Action: Approuver ou Rejeter

Veuillez vous connecter au système pour traiter cette demande.

Cordialement,
Système de Gestion des Achats
            """
            
            NotificationService.send_email(
                [approver.email],
                subject,
                body,
                event_type='approval_request',
                related_object=document
            )
    
    @staticmethod
    def notify_approval_complete(document, approval_instance):
        """Notify stakeholders of approval completion"""
        doc_type = document.__class__.__name__
        doc_type_name = PurchaseNotificationService.get_document_type_name(doc_type)
        doc_ref = getattr(document, 'order_number', None) or \
                  getattr(document, 'reference', 'N/A')
        
        # Collect recipients
        recipients = [document.creator]
        
        if document.department.manager:
            recipients.append(document.department.manager)
        
        # Add all approvers
        recipients.extend(approval_instance.get_all_approvers())
        
        # Remove duplicates
        recipients = list(set(recipients))
        
        # In-app notifications
        NotificationBuilder() \
            .to(*recipients) \
            .with_title(f"Approuvée: {doc_type_name} {doc_ref}") \
            .with_message(
                f"La {doc_type_name} a été entièrement approuvée.\n\n"
                f"Référence: {doc_ref}\n"
                f"Titre: {document.title}\n"
                f"Montant Total: {document.get_total_amount():.2f}\n\n"
                f"Toutes les étapes d'approbation ont été complétées avec succès."
            ) \
            .of_type('approval_complete') \
            .with_priority(2) \
            .related_to(document) \
            .send()
        
        # Email notification
        email_addresses = [r.email for r in recipients if r.email]
        if email_addresses:
            subject = f"[Approuvée] {doc_type_name} {doc_ref}"
            body = f"""
Bonjour,

La {doc_type_name} suivante a été entièrement approuvée:

Référence: {doc_ref}
Titre: {document.title}
Créateur: {document.creator.get_full_name()}
Département: {document.department.name}
Fournisseur: {document.supplier.name}
Montant Total: {document.get_total_amount():.2f}

Toutes les étapes d'approbation ont été complétées avec succès.

Cordialement,
Système de Gestion des Achats
            """
            
            NotificationService.send_email(
                email_addresses,
                subject,
                body,
                event_type='approval_complete',
                related_object=document
            )
    
    @staticmethod
    def notify_rejection(document, approver, reason):
        """Notify creator of rejection"""
        doc_type = document.__class__.__name__
        doc_type_name = PurchaseNotificationService.get_document_type_name(doc_type)
        doc_ref = getattr(document, 'reference', 'N/A')
        
        # In-app notification
        NotificationBuilder() \
            .to(document.creator) \
            .with_title(f"Rejetée: {doc_type_name} {doc_ref}") \
            .with_message(
                f"Votre {doc_type_name} a été rejetée.\n\n"
                f"Référence: {doc_ref}\n"
                f"Rejetée par: {approver.get_full_name()}\n"
                f"Raison: {reason}\n\n"
                f"Vous pouvez modifier et soumettre à nouveau votre demande."
            ) \
            .of_type('approval_rejected') \
            .with_priority(3) \
            .related_to(document) \
            .send()
        
        # Email notification
        if document.creator.email:
            subject = f"[Rejetée] {doc_type_name} {doc_ref}"
            body = f"""
Bonjour {document.creator.get_full_name()},

Votre {doc_type_name} a été rejetée:

Référence: {doc_ref}
Titre: {document.title}
Rejetée par: {approver.get_full_name()}
Raison: {reason}

Vous pouvez modifier et soumettre à nouveau votre demande.

Cordialement,
Système de Gestion des Achats
            """
            
            NotificationService.send_email(
                [document.creator.email],
                subject,
                body,
                event_type='approval_rejected',
                related_object=document
            )
    
    @staticmethod
    def notify_status_change(document, old_status, new_status):
        """Notify creator of status change"""
        doc_type = document.__class__.__name__
        doc_type_name = PurchaseNotificationService.get_document_type_name(doc_type)
        doc_ref = getattr(document, 'reference', 'N/A')
        
        # In-app notification
        NotificationBuilder() \
            .to(document.creator) \
            .with_title(f"Changement de statut: {doc_type_name} {doc_ref}") \
            .with_message(
                f"Le statut de votre {doc_type_name} a changé.\n\n"
                f"Référence: {doc_ref}\n"
                f"Ancien statut: {old_status}\n"
                f"Nouveau statut: {new_status}"
            ) \
            .of_type('status_changed') \
            .with_priority(2) \
            .related_to(document) \
            .send()
    
    @staticmethod
    def notify_step_approved(document, step, approver):
        """Notify creator that a step was approved"""
        doc_type = document.__class__.__name__
        doc_type_name = PurchaseNotificationService.get_document_type_name(doc_type)
        doc_ref = getattr(document, 'reference', 'N/A')
        
        # In-app notification
        NotificationBuilder() \
            .to(document.creator) \
            .with_title(f"Étape approuvée: {doc_type_name} {doc_ref}") \
            .with_message(
                f"Une étape d'approbation a été complétée.\n\n"
                f"Référence: {doc_ref}\n"
                f"Étape: {step.name}\n"
                f"Approuvée par: {approver.get_full_name()}"
            ) \
            .of_type('approval_step_approved') \
            .with_priority(1) \
            .related_to(document) \
            .send()
