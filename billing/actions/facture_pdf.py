from datetime import datetime
from num2words import num2words
from billing.models import Facture, LigneFacture, PaiementFacture, Groupe, GroupeLigne
from data.models import CompanySettings
from src.common_logic import generate_pdf_from_template 
from django.db.models import Min, Max
from operation.models import PvReceptionItem

# Print PDF action for Facture
def facture_print_pdf_action(root, info, id, **kwargs):

    try:
        # Get the invoice with all its related data
        facture = Facture.objects.get(pk=id)
        proforma = facture.proforma
        
        # Get company settings (use the first record as specified)
        company = CompanySettings.objects.first()
        
        # Get logo for PDF rendering as data URI
        logo_data_uri = ""
        if company and company.logo:
            from django.conf import settings
            import os
            import base64
            import mimetypes
            
            # Get the absolute file path to the logo
            logo_path = os.path.join(settings.MEDIA_ROOT, company.logo.name)
            
            # Make sure the path exists and is accessible
            if os.path.exists(logo_path):
                # Determine the MIME type based on file extension
                mime_type, _ = mimetypes.guess_type(logo_path)
                if not mime_type:
                    mime_type = 'image/png'  # Default to PNG if can't determine
                
                # Read the image file and convert to base64
                try:
                    with open(logo_path, 'rb') as img_file:
                        encoded_logo = base64.b64encode(img_file.read()).decode('utf-8')
                        logo_data_uri = f"data:{mime_type};base64,{encoded_logo}"
                except Exception as e:
                    print(f"Warning: Could not read logo file: {str(e)}")
            else:
                print(f"Warning: Logo file not found at {logo_path}")
        
        # Calculate total in words
        total_lettre = num2words(float(facture.ttc), lang='fr') + " dinars"
        
        # Get all payment records for this invoice
        paiements = PaiementFacture.objects.filter(facture=facture).order_by('date')
        
        # Get all invoice lines
        lignes_prestations_article = LigneFacture.objects.filter(
            facture=facture, 
            groupe__isnull=True
        ).order_by('rubrique')
        
        # Get all groups
        groups = Groupe.objects.filter(proforma=proforma).order_by('type_conteneur__designation')
        
        # Get all lines in groups
        groups_lignes = GroupeLigne.objects.filter(groupe__in=groups).order_by('conteneur__matricule')
        
        # Get all invoice lines related to groups
        all_lignes_prestations = LigneFacture.objects.filter(
            facture=facture, 
            groupe__isnull=False
        ).order_by('groupe__type_conteneur__designation', 'rubrique')

        # Assuming 'is_debours' is a boolean field on the related Rubrique model (or LigneFacture itself)
        non_debours_lignes = all_lignes_prestations.filter(is_debours=False)
        debours_lignes = all_lignes_prestations.filter(is_debours=True)

        # Calculate total containers
        tcs = groups_lignes.count()

        # Calculate the appropriate "Date d'entrée" based on regime method
        calculated_date_entree = None
        try:
            regime = proforma.article.mrn.regime
            if regime and regime.methode_de_calcule:
                # Get unique container IDs associated with this proforma/facture
                container_ids = list(set(groups_lignes.values_list('conteneur_id', flat=True)))
                
                if container_ids:
                    reception_items = PvReceptionItem.objects.filter(conteneur_id__in=container_ids)
                    
                    if regime.methode_de_calcule == "A l'entéée du premier TC":
                        result = reception_items.aggregate(earliest_date=Min('date_reception'))
                        calculated_date_entree = result.get('earliest_date')
                    elif regime.methode_de_calcule == "A l'entrée du dernier TC":
                        result = reception_items.aggregate(latest_date=Max('date_reception'))
                        calculated_date_entree = result.get('latest_date')
  


        except Exception as e:
             print(f"Error calculating date entree: {e}") # Log error but continue
             # Optionally fallback to accostage date here as well
             if proforma.article and proforma.article.mrn:
                 calculated_date_entree = proforma.article.mrn.date_accostage


        # Calculate HT before remise if remise exists
        ht_before_remise = facture.ht
        if facture.remise and facture.remise > 0:
            ht_before_remise = facture.ht + facture.remise
            

        
        # Check if invoice is paid
        facture_paid = (facture.status == 'PAID')
        
        print(lignes_prestations_article)
        # Context for the template
        context = {
            'facture': facture,
            'proforma': proforma,
            'company': company,
            'logo_data_uri': logo_data_uri,  # Use base64 data URI instead of file path
            'total_lettre': total_lettre,
            'paiements': paiements,
            'lignes_prestations_article': lignes_prestations_article,
            'groups': groups,
            'groups_lignes': groups_lignes,
            'non_debours_lignes': non_debours_lignes,
            'debours_lignes': debours_lignes,
            'tcs': tcs,

            'ht_before_remise': ht_before_remise,
            # 'date_entree': date_entree, # Remove or keep old one if needed elsewhere?
            'calculated_date_entree': calculated_date_entree, # <-- Add new
            'facture_paid': facture_paid
        }
        
        # Generate PDF using the utility function
        pdf_content, error = generate_pdf_from_template('facture.html', context)
        
        if error:
            return {
                'success': False,
                'instance': facture,
                'filename': None,
                'content_type': None,
                'pdf_data': None,
                'message': error
            }
        
        # Return success response with PDF data
        return {
            'success': True,
            'instance': facture,
            'filename': f"facture_{facture.numero}_{datetime.now().strftime('%Y%m%d')}.pdf",
            'content_type': 'application/pdf',
            'pdf_data': pdf_content,
            'message': f"Successfully generated PDF for invoice {facture.numero}"
        }
    except Facture.DoesNotExist:
        return {
            'success': False,
            'instance': None,
            'filename': None,
            'content_type': None,
            'pdf_data': None,
            'message': f"Invoice with ID {id} not found"
        }
    except Exception as e:
        return {
            'success': False,
            'instance': None,
            'filename': None,
            'content_type': None,
            'pdf_data': None,
            'message': f"Error generating PDF: {str(e)}"
        }
