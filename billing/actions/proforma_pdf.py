from datetime import datetime
from num2words import num2words
from billing.models import Proforma, LigneProforma, Groupe, GroupeLigne
from data.models import CompanySettings
from src.common_logic import generate_pdf_from_template 
from src.utils import render_to_pdf_rest
from django.db.models import Min, Max
from django.http import HttpResponse
import base64
import io
from operation.models import PvReceptionItem

# Print PDF action for Proforma
def proforma_print_pdf_action(root, info, id, **kwargs):
    try:
        # Check if the client wants JSON or actual file (default to json for backward compatibility)
        response_type = kwargs.get('response_type', 'json')
        
        # Get the proforma with all its related data
        proforma = Proforma.objects.get(pk=id)
        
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
        total_lettre = num2words(float(proforma.ttc), lang='fr') + " dinars"
        
        # Get all proforma lines with no group (article level)
        lignes_prestations_article = LigneProforma.objects.filter(
            proforma=proforma, 
            groupe__isnull=True
        ).order_by('rubrique')
        
        # Get all groups
        groups = Groupe.objects.filter(proforma=proforma).order_by('type_conteneur__designation')
        
        # Get all lines in groups
        groups_lignes = GroupeLigne.objects.filter(groupe__in=groups).order_by('conteneur__matricule')
        
        # Get all proforma lines related to groups
        all_lignes_prestations = LigneProforma.objects.filter(
            proforma=proforma, 
            groupe__isnull=False
        ).order_by('groupe__type_conteneur__designation', 'rubrique')

        # Separate debours lines from non-debours lines
        non_debours_lignes = all_lignes_prestations.filter(is_debours=False)
        debours_lignes = all_lignes_prestations.filter(is_debours=True)

        # Calculate total containers
        tcs = groups_lignes.count()

        # Calculate the appropriate "Date d'entrée" based on regime method
        calculated_date_entree = None
        try:
            regime = proforma.article.mrn.regime
            if regime and regime.methode_de_calcule:
                # Get unique container IDs associated with this proforma
                container_ids = list(set(groups_lignes.values_list('conteneur_id', flat=True)))
                
                if container_ids:
                    reception_items = PvReceptionItem.objects.filter(conteneur_id__in=container_ids)
                    
                    if regime.methode_de_calcule == "A l'entéée du premier TC":
                        result = reception_items.aggregate(earliest_date=Min('date_reception'))
                        calculated_date_entree = result.get('earliest_date')
                    elif regime.methode_de_calcule == "A l'entrée du dernier TC":
                        result = reception_items.aggregate(latest_date=Max('date_reception'))
                        calculated_date_entree = result.get('latest_date')
                    # Default to accostage date if other methods or no reception items
                    elif proforma.article and proforma.article.mrn:
                        calculated_date_entree = proforma.article.mrn.date_accostage
        except Exception as e:
             print(f"Error calculating date entree: {e}")
             # Fallback to accostage date
             if proforma.article and proforma.article.mrn:
                 calculated_date_entree = proforma.article.mrn.date_accostage

        # Calculate storage days if date_entree is available
        enterposage = 0
        if calculated_date_entree and proforma.date:
            # Calculate days between calculated_date_entree and proforma.date
            if isinstance(calculated_date_entree, datetime):
                calculated_date_entree = calculated_date_entree.date()
            if isinstance(proforma.date, datetime):
                proforma_date = proforma.date.date()
            else:
                proforma_date = proforma.date
                
            enterposage = (proforma_date - calculated_date_entree).days + 1  # Include both start and end days
        
        # Context for the template
        context = {
            'proforma': proforma,
            'company': company,
            'logo_data_uri': logo_data_uri,  # Use the base64 data URI instead of file path
            'total_lettre': total_lettre,
            'lignes_prestations_article': lignes_prestations_article,
            'groups': groups,
            'groups_lignes': groups_lignes,
            'lignes_prestations': all_lignes_prestations,
            'non_debours_lignes': non_debours_lignes,
            'debours_lignes': debours_lignes,
            'tcs': tcs,
            'enterposage': enterposage,
            'calculated_date_entree': calculated_date_entree
        }
        
        # Generate PDF content
        if response_type == 'json':
            # Generate PDF for base64 encoding in JSON response
            pdf_content, error = generate_pdf_from_template('proforma.html', context)
            
            if error:
                return {
                    'success': False,
                    'instance': proforma,
                    'filename': None,
                    'content_type': None,
                    'pdf_data': None,
                    'message': error
                }
            
            # Return success response with PDF data
            return {
                'success': True,
                'instance': proforma,
                'filename': f"proforma_{proforma.numero}_{datetime.now().strftime('%Y%m%d')}.pdf",
                'content_type': 'application/pdf',
                'pdf_data': pdf_content,
                'message': f"Successfully generated PDF for proforma {proforma.numero}"
            }
        else:
            # Generate PDF for direct download
            pdf = render_to_pdf_rest('proforma.html', context)
            
            if not pdf:
                return {
                    'success': False,
                    'message': "Error generating PDF file"
                }
                
            # Create response with PDF file
            filename = f"PROFORMA_{proforma.numero}.pdf"
            response = HttpResponse(pdf, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
    except Proforma.DoesNotExist:
        if kwargs.get('response_type') == 'file':
            return HttpResponse(f"Proforma with ID {id} not found", status=404)
        else:
            return {
                'success': False,
                'instance': None,
                'filename': None,
                'content_type': None,
                'pdf_data': None,
                'message': f"Proforma with ID {id} not found"
            }
    except Exception as e:
        if kwargs.get('response_type') == 'file':
            return HttpResponse(f"Error generating PDF: {str(e)}", status=500)
        else:
            return {
                'success': False,
                'instance': None,
                'filename': None,
                'content_type': None,
                'pdf_data': None,
                'message': f"Error generating PDF: {str(e)}"
            }
