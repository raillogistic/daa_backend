from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.models import User
from .models import Notification, EmailLog, NotificationTemplate
import threading


class NotificationService:
    """Simple notification service"""
    
    @staticmethod
    def notify(user, title, message, related_object=None):
        """Create in-app notification for user"""
        return Notification.create_for_user(
            user=user,
            title=title,
            message=message,
            related_object=related_object
        )
    
    @staticmethod
    def notify_many(users, title, message, related_object=None):
        """Create in-app notifications for multiple users"""
        return Notification.create_for_users(
            users=users,
            title=title,
            message=message,
            related_object=related_object
        )
    
    @staticmethod
    def _send_email_sync(to_email, subject, body):
        """Internal method to send email synchronously"""
        try:
            send_mail(
                subject=subject,
                message=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[to_email],
                fail_silently=False,
            )
            
            # Log success
            EmailLog.objects.create(
                to_email=to_email,
                subject=subject,
                body=body,
                status='sent'
            )
            return True
            
        except Exception as e:
            # Log failure
            EmailLog.objects.create(
                to_email=to_email,
                subject=subject,
                body=body,
                status='failed',
                error_message=str(e)
            )
            return False
    
    @staticmethod
    def send_email(to_email, subject, body, background=True):
        """Send email and log it (asynchronously by default)"""
        if background:
            # Send email in background thread to avoid blocking
            thread = threading.Thread(
                target=NotificationService._send_email_sync,
                args=(to_email, subject, body),
                daemon=True
            )
            thread.start()
            return True  # Return immediately
        else:
            return NotificationService._send_email_sync(to_email, subject, body)
    
    @staticmethod
    def send_email_to_many(emails, subject, body, background=True):
        """Send email to multiple recipients (asynchronously by default)"""
        if background:
            # Send all emails in background threads
            for email in emails:
                NotificationService.send_email(email, subject, body, background=True)
            # Return immediately without waiting
            return {'success': emails, 'failed': []}
        else:
            # Synchronous sending (for testing or special cases)
            results = {'success': [], 'failed': []}
            for email in emails:
                if NotificationService.send_email(email, subject, body, background=False):
                    results['success'].append(email)
                else:
                    results['failed'].append(email)
            return results
    
    @staticmethod
    def notify_and_email(user, title, message, subject=None, body=None, related_object=None):
        """Send both in-app notification and email"""
        # Create in-app notification
        notification = NotificationService.notify(
            user=user,
            title=title,
            message=message,
            related_object=related_object
        )
        
        # Send email if user has email
        email_sent = False
        if user.email:
            email_sent = NotificationService.send_email(
                to_email=user.email,
                subject=subject or title,
                body=body or message
            )
        
        return {
            'notification': notification,
            'email_sent': email_sent
        }
    
    @staticmethod
    def notify_with_push(user, title, message, subject=None, body=None, related_object=None, data=None):
        """Send in-app notification, email, and FCM push notification"""
        # Create in-app notification
        notification = NotificationService.notify(
            user=user,
            title=title,
            message=message,
            related_object=related_object
        )
        
        # Send email if user has email
        email_sent = False
        if user.email:
            email_sent = NotificationService.send_email(
                to_email=user.email,
                subject=subject or title,
                body=body or message
            )
        
        return {
            'notification': notification,
            'email_sent': email_sent
        }


class PurchaseNotificationService:
    """Purchase-specific notification helpers"""
    
    @staticmethod
    def get_document_type_name(class_name):
        """Get French name for document class"""
        translations = {
            'PurchaseRequest': "Demande d'achat",
            'PurchaseOrder': "Bon de commande",
            'PaymentRequest': "Demande de paiement",
        }
        return translations.get(class_name, class_name)
    
    @staticmethod
    def get_document_title(document):
        """Get document title, handling PaymentRequest which doesn't have title field"""
        doc_title = getattr(document, 'title', None)
        if not doc_title and hasattr(document, 'supplier'):
            doc_title = f"Demande de paiement - {document.supplier.name if document.supplier else 'N/A'}"
        return doc_title or getattr(document, 'reference', 'N/A')
    
    @staticmethod
    def get_document_department(document):
        """Get document department, handling PaymentRequest which uses creator.department"""
        doc_department = getattr(document, 'department', None)
        if not doc_department and hasattr(document, 'creator') and document.creator:
            doc_department = getattr(document.creator, 'department', None)
        return doc_department
    
    @staticmethod
    def get_document_reference(document):
        """Get document reference, preferring document number (request_number/order_number) over reference"""
        # Try to get document number first (preferred)
        doc_number = (
            getattr(document, 'request_number', None) or
            getattr(document, 'order_number', None) or
            None
        )
        # Fall back to reference if no document number
        doc_ref = getattr(document, 'reference', 'N/A')
        return doc_number or doc_ref
    
    @staticmethod
    def notify_approval_request(document, step, approver):
        """Notify approver of approval request and stakeholders at every step"""
        doc_type = document.__class__.__name__
        doc_type_name = PurchaseNotificationService.get_document_type_name(doc_type)
        doc_ref = PurchaseNotificationService.get_document_reference(document)
        
        # Determine document type for template lookup
        if doc_type == 'PurchaseRequest':
            document_type = 'purchase_request'
        elif doc_type == 'PurchaseOrder':
            document_type = 'purchase_order'
        elif doc_type == 'PaymentRequest':
            document_type = 'payment_request'
        else:
            document_type = 'purchase_request'  # Default fallback
        
        # Try to get template
        template = NotificationTemplate.get_active_template(document_type, 'approval_request')
        
        # Prepare context for template
        doc_title = PurchaseNotificationService.get_document_title(document)
        doc_department = PurchaseNotificationService.get_document_department(document)
        
        # Determine URL based on document type
        if document_type == 'purchase_request':
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/purchase-requests/{document.id}"
        elif document_type == 'purchase_order':
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/purchase-orders/{document.id}"
        elif document_type == 'payment_request':
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/payment-requests/{document.id}"
        else:
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/purchase-requests/{document.id}"
        
        context = {
            'approver_name': approver.get_full_name(),
            'approver_email': approver.email,
            'document_reference': doc_ref,  # This now uses document number if available
            'order_number': getattr(document, 'order_number', ''),
            'request_number': getattr(document, 'request_number', ''),
            'document_title': doc_title,
            'creator_name': document.creator.get_full_name(),
            'creator_email': document.creator.email,
            'department_name': doc_department.name if doc_department else 'N/A',
            'supplier_name': getattr(document, 'supplier', None) and document.supplier.name or '',
            'step_name': step.name,
            'document_url': doc_url,
        }
        
        # Use template if available, otherwise use default
        if template:
            rendered = template.render(context)
            email_subject = rendered['subject']
            email_body = rendered['body']
        else:
            # Fallback to default
            email_subject = f"[Approbation Requise] {doc_type_name} {doc_ref}"
            doc_title = PurchaseNotificationService.get_document_title(document)
            doc_department = PurchaseNotificationService.get_document_department(document)
            
            email_body = f"""Bonjour {approver.get_full_name()},

Une nouvelle {doc_type_name} nécessite votre approbation:

Référence: {doc_ref}
Titre: {doc_title}
Créateur: {document.creator.get_full_name()}
Département: {doc_department.name if doc_department else 'N/A'}
Fournisseur: {getattr(document, 'supplier', None) and document.supplier.name or 'N/A'}

Étape: {step.name}
Votre Action: Approuver ou Rejeter

Veuillez vous connecter au système pour traiter cette demande.

Cordialement,
Système de Gestion des Achats"""
        
        # Notify the approver (only when it's their turn)
        title = f"Approbation requise: {doc_type_name} {doc_ref}"
        doc_title = PurchaseNotificationService.get_document_title(document)
        doc_department = PurchaseNotificationService.get_document_department(document)
        
        message = (
            f"Une nouvelle demande nécessite votre approbation.\n\n"
            f"Référence: {doc_ref}\n"
            f"Titre: {doc_title}\n"
            f"Créateur: {document.creator.get_full_name()}\n"
            f"Département: {doc_department.name if doc_department else 'N/A'}\n"
            f"Étape: {step.name}"
        )
        
        # Prepare push notification data
        push_data = {
            'type': 'approval_request',
            'document_type': doc_type,
            'document_id': str(document.id),
            'reference': doc_ref,
            'step_name': step.name,
        }
        
        result = NotificationService.notify_with_push(
            user=approver,
            title=title,
            message=message,
            subject=email_subject,
            body=email_body,
            related_object=document,
            data=push_data
        )
        
        # Notify creator and department manager at every step
        stakeholders = []
        if document.creator and document.creator != approver:
            stakeholders.append(document.creator)
        
        doc_department = PurchaseNotificationService.get_document_department(document)
        if doc_department and doc_department.manager:
            if doc_department.manager != approver and doc_department.manager != document.creator:
                stakeholders.append(doc_department.manager)
        
        if stakeholders:
            # Message for stakeholders (not the approver)
            doc_title = PurchaseNotificationService.get_document_title(document)
            doc_department = PurchaseNotificationService.get_document_department(document)
            
            stakeholder_title = f"Mise à jour: {doc_type_name} {doc_ref}"
            stakeholder_message = (
                f"Une étape d'approbation est en cours.\n\n"
                f"Référence: {doc_ref}\n"
                f"Titre: {doc_title}\n"
                f"Étape actuelle: {step.name}\n"
                f"Approbateur: {approver.get_full_name()}\n"
                f"Département: {doc_department.name if doc_department else 'N/A'}"
            )
            
            stakeholder_email_body = f"""Bonjour,

{stakeholder_message}

Vous recevez cette notification car vous êtes le créateur de cette demande ou le manager du département concerné.

Cordialement,
Système de Gestion des Achats"""
            
            # Send notifications to all stakeholders
            for stakeholder in stakeholders:
                NotificationService.notify_and_email(
                    user=stakeholder,
                    title=stakeholder_title,
                    message=stakeholder_message,
                    subject=f"[Mise à jour] {doc_type_name} {doc_ref} - Étape: {step.name}",
                    body=stakeholder_email_body,
                    related_object=document
                )
        
        return result
    
    @staticmethod
    def notify_approval_complete(document, approval_instance):
        """Notify stakeholders of approval completion"""
        doc_type = document.__class__.__name__
        doc_type_name = PurchaseNotificationService.get_document_type_name(doc_type)
        doc_ref = PurchaseNotificationService.get_document_reference(document)
        
        # Determine document type for template lookup
        if doc_type == 'PurchaseRequest':
            document_type = 'purchase_request'
        elif doc_type == 'PurchaseOrder':
            document_type = 'purchase_order'
        elif doc_type == 'PaymentRequest':
            document_type = 'payment_request'
        else:
            document_type = 'purchase_request'  # Default fallback
        
        # Try to get template
        template = NotificationTemplate.get_active_template(document_type, 'approval_complete')
        
        # Prepare context for template
        doc_title = PurchaseNotificationService.get_document_title(document)
        doc_department = PurchaseNotificationService.get_document_department(document)
        
        # Determine URL based on document type
        if document_type == 'purchase_request':
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/purchase-requests/{document.id}"
        elif document_type == 'purchase_order':
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/purchase-orders/{document.id}"
        elif document_type == 'payment_request':
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/payment-requests/{document.id}"
        else:
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/purchase-requests/{document.id}"
        
        context = {
            'document_reference': doc_ref,  # This now uses document number if available
            'order_number': getattr(document, 'order_number', ''),
            'request_number': getattr(document, 'request_number', ''),
            'document_title': doc_title,
            'creator_name': document.creator.get_full_name(),
            'creator_email': document.creator.email,
            'department_name': doc_department.name if doc_department else 'N/A',
            'supplier_name': getattr(document, 'supplier', None) and document.supplier.name or '',
            'document_url': doc_url,
        }
        
        # Use template if available, otherwise use default
        if template:
            rendered = template.render(context)
            email_subject = rendered['subject']
            email_body = rendered['body']
        else:
            # Fallback to default
            email_subject = f"[Approuvée] {doc_type_name} {doc_ref}"
            doc_title = PurchaseNotificationService.get_document_title(document)
            doc_department = PurchaseNotificationService.get_document_department(document)
            
            email_body = f"""Bonjour,

La {doc_type_name} suivante a été entièrement approuvée:

Référence: {doc_ref}
Titre: {doc_title}
Créateur: {document.creator.get_full_name()}
Département: {doc_department.name if doc_department else 'N/A'}
Fournisseur: {getattr(document, 'supplier', None) and document.supplier.name or 'N/A'}

Toutes les étapes d'approbation ont été complétées avec succès.

Cordialement,
Système de Gestion des Achats"""
        
        title = f"Approuvée: {doc_type_name} {doc_ref}"
        doc_title = PurchaseNotificationService.get_document_title(document)
        
        message = (
            f"La demande a été entièrement approuvée.\n\n"
            f"Référence: {doc_ref}\n"
            f"Titre: {doc_title}\n"
        )
        
        # Add total amount if available
        if hasattr(document, 'get_total_amount'):
            try:
                total = document.get_total_amount()
                message += f"Montant Total: {total:.2f}"
            except:
                pass
        
        # Collect recipients
        recipients = [document.creator]
        
        doc_department = PurchaseNotificationService.get_document_department(document)
        if doc_department and doc_department.manager:
            recipients.append(doc_department.manager)
        
        recipients.extend(approval_instance.get_all_approvers())
        recipients = list(set(recipients))  # Remove duplicates
        
        # Send notifications
        notifications = NotificationService.notify_many(
            users=recipients,
            title=title,
            message=message,
            related_object=document
        )
        
        # Send emails
        emails = [u.email for u in recipients if u.email]
        if emails:
            NotificationService.send_email_to_many(
                emails=emails,
                subject=email_subject,
                body=email_body
            )
        
        return notifications
    
    @staticmethod
    def notify_rejection(document, approver, reason):
        """Notify creator and department manager of rejection"""
        doc_type = document.__class__.__name__
        doc_type_name = PurchaseNotificationService.get_document_type_name(doc_type)
        doc_ref = PurchaseNotificationService.get_document_reference(document)
        
        # Determine document type for template lookup
        if doc_type == 'PurchaseRequest':
            document_type = 'purchase_request'
        elif doc_type == 'PurchaseOrder':
            document_type = 'purchase_order'
        elif doc_type == 'PaymentRequest':
            document_type = 'payment_request'
        else:
            document_type = 'purchase_request'  # Default fallback
        
        # Try to get template
        template = NotificationTemplate.get_active_template(document_type, 'rejection')
        
        # Prepare context for template
        doc_title = PurchaseNotificationService.get_document_title(document)
        doc_department = PurchaseNotificationService.get_document_department(document)
        
        # Determine URL based on document type
        if document_type == 'purchase_request':
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/purchase-requests/{document.id}"
        elif document_type == 'purchase_order':
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/purchase-orders/{document.id}"
        elif document_type == 'payment_request':
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/payment-requests/{document.id}"
        else:
            doc_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')}/purchase-requests/{document.id}"
        
        context = {
            'document_reference': doc_ref,  # This now uses document number if available
            'order_number': getattr(document, 'order_number', ''),
            'request_number': getattr(document, 'request_number', ''),
            'document_title': doc_title,
            'creator_name': document.creator.get_full_name(),
            'creator_email': document.creator.email,
            'rejector_name': approver.get_full_name(),
            'rejection_reason': reason,
            'document_url': doc_url,
        }
        
        # Use template if available, otherwise use default
        if template:
            rendered = template.render(context)
            email_subject = rendered['subject']
            email_body = rendered['body']
        else:
            # Fallback to default
            email_subject = f"[Rejetée] {doc_type_name} {doc_ref}"
            doc_title = PurchaseNotificationService.get_document_title(document)
            
            email_body = f"""Bonjour {document.creator.get_full_name()},

Votre {doc_type_name} a été rejetée:

Référence: {doc_ref}
Titre: {doc_title}
Rejetée par: {approver.get_full_name()}
Raison: {reason}

Vous pouvez modifier et soumettre à nouveau votre demande.

Cordialement,
Système de Gestion des Achats"""
        
        title = f"Rejetée: {doc_type_name} {doc_ref}"
        message = (
            f"La demande a été rejetée.\n\n"
            f"Référence: {doc_ref}\n"
            f"Rejetée par: {approver.get_full_name()}\n"
            f"Raison: {reason}"
        )
        
        # Notify creator
        result = NotificationService.notify_and_email(
            user=document.creator,
            title=title,
            message=message,
            subject=email_subject,
            body=email_body,
            related_object=document
        )
        
        # Also notify department manager if they exist and are different from creator
        doc_department = PurchaseNotificationService.get_document_department(document)
        if doc_department and doc_department.manager:
            if doc_department.manager != document.creator:
                NotificationService.notify_and_email(
                    user=doc_department.manager,
                    title=title,
                    message=message,
                    subject=email_subject,
                    body=email_body,
                    related_object=document
                )
        
        return result
    
    @staticmethod
    def notify_status_change(document, old_status, new_status):
        """Notify creator of status change"""
        doc_type = document.__class__.__name__
        doc_type_name = PurchaseNotificationService.get_document_type_name(doc_type)
        doc_ref = getattr(document, 'reference', 'N/A')
        
        title = f"Changement de statut: {doc_type_name} {doc_ref}"
        
        message = (
            f"Le statut de votre demande a changé.\n\n"
            f"Référence: {doc_ref}\n"
            f"Ancien statut: {old_status}\n"
            f"Nouveau statut: {new_status}"
        )
        
        return NotificationService.notify(
            user=document.creator,
            title=title,
            message=message,
            related_object=document
        )
