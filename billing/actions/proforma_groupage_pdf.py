from datetime import datetime, date
from num2words import num2words
from billing.models import ProformaGroupage, LigneProformaGroupage
from data.models import CompanySettings
from src.common_logic import generate_pdf_from_template
from decimal import Decimal

# Print PDF action for ProformaGroupage
def proforma_groupage_print_pdf_action(root, info, id, **kwargs):
    try:
        # Get the proforma groupage with all its related data
        proforma_groupage = ProformaGroupage.objects.get(pk=id)
        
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
        total_lettre = num2words(float(proforma_groupage.ttc), lang='fr') + " dinars"
        
        # Get all proforma lines
        lignes_prestations = LigneProformaGroupage.objects.filter(
            proforma_groupage=proforma_groupage
        ).order_by('rubrique')
        
        # Separate debours lines from non-debours lines
        non_debours_lignes = lignes_prestations.filter(is_debours=False)
        debours_lignes = lignes_prestations.filter(is_debours=True)
        
        # Get sous_article details
        sous_article = proforma_groupage.sous_article
        conteneur = sous_article.conteneur if sous_article else None
        
        # Get additional related data
        mrn = None
        navire = None
        armateur = None
        transitaire = None
        groupeur = None
        date_depotage = None
        
        # First retrieve the depotage date
        if conteneur:
            try:
                # Try to get the related depotage object
                if hasattr(conteneur, 'depotage') and conteneur.depotage:
                    depotage = conteneur.depotage
                    if hasattr(depotage, 'date_depotage'):
                        date_depotage = depotage.date_depotage
            except Exception as e:
                print(f"Error getting depotage date: {str(e)}")
        
        # Now calculate stayed days based on depotage date
        stayed_days = 0
        if date_depotage:
            # Use the proforma date or today if not available
            proforma_date = proforma_groupage.date or date.today()
            
            # Convert both dates to date objects (in case date_depotage is a datetime)
            if isinstance(date_depotage, datetime):
                date_depotage_date = date_depotage.date()
            else:
                date_depotage_date = date_depotage
                
            if isinstance(proforma_date, datetime):
                proforma_date_date = proforma_date.date()
            else:
                proforma_date_date = proforma_date
            
            # Calculate the difference in days
            delta = proforma_date_date - date_depotage_date
            stayed_days = delta.days
            
            # Ensure we don't have negative days
            if stayed_days < 0:
                stayed_days = 0
                
        print(f"Depotage date: {date_depotage}, Proforma date: {proforma_groupage.date}, Stayed days: {stayed_days}")
        
        # Continue getting additional data
        if conteneur and hasattr(conteneur, 'article') and conteneur.article:
            article = conteneur.article
            
            # Get MRN
            if hasattr(article, 'mrn') and article.mrn:
                mrn = article.mrn
                
                # Get navire and armateur from MRN
                if hasattr(mrn, 'navire'):
                    navire = mrn.navire
                    
                if hasattr(mrn, 'armateur'):
                    armateur = mrn.armateur
            
            # Get transitaire from article
            if hasattr(article, 'transitaire'):
                transitaire = sous_article.transitaire
                
            # Get client (groupe) from article
            if hasattr(article, 'client'):
                groupeur = article.client
        
        # Context for the template
        context = {
            'proforma': proforma_groupage,  # Use the same template variable name for compatibility
            'company': company,
            'logo_data_uri': logo_data_uri,  # Use base64 data URI instead of file path
            'total_lettre': total_lettre,
            'sous_article': sous_article,
            'conteneur': conteneur,
            'lignes_prestations': lignes_prestations,
            'non_debours_lignes': non_debours_lignes,
            'debours_lignes': debours_lignes,
            'mrn': mrn,
            'navire': navire,
            'armateur': armateur,
            'transitaire': transitaire,
            'groupeur': groupeur,
            'date_depotage': date_depotage,
            'stayed_days': stayed_days,
            'is_groupage': True  # Flag to indicate this is a groupage proforma
        }
        
        # Generate PDF using the utility function and the dedicated ProformaGroupage template
        pdf_content, error = generate_pdf_from_template('ProformaGroupage.html', context)
        
        if error:
            return {
                'success': False,
                'instance': proforma_groupage,
                'filename': None,
                'content_type': None,
                'pdf_data': None,
                'message': error
            }
        
        # Return success response with PDF data
        return {
            'success': True,
            'instance': proforma_groupage,
            'filename': f"proforma_groupage_{proforma_groupage.numero}_{datetime.now().strftime('%Y%m%d')}.pdf",
            'content_type': 'application/pdf',
            'pdf_data': pdf_content,
            'message': f"Successfully generated PDF for proforma groupage {proforma_groupage.numero}"
        }
    except ProformaGroupage.DoesNotExist:
        return {
            'success': False,
            'instance': None,
            'filename': None,
            'content_type': None,
            'pdf_data': None,
            'message': f"ProformaGroupage with ID {id} not found"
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
