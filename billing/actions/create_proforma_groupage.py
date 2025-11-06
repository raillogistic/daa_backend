import datetime
from decimal import Decimal
from src.dynamic_api import generate_graphql_type
import graphene
from django.db import transaction
from bareme.models import (
    Bareme, Prestation, PrestationOccasionelleGroupage, 
    PrestationOccasionelleBase, PrestationBase, PrestationRangeItem,
    PrestationSousArticle, UniteEnum
)
from billing.models import (
    ProformaGroupage, LigneProformaGroupage,
    Groupe, GroupeLigne
)
from data.models import SousArticle, CompanySettings
from reference.models import Client
from bareme.models import Rubrique

# Define the input and output fields for createProformaGroupage action
create_proforma_groupage_input_fields = {
    'date': graphene.Date(description="The date for the proforma"),
    'sous_article_id': graphene.ID(description="ID of the sous_article to create proforma for"),
}

create_proforma_groupage_output_fields = {
    'success': graphene.Boolean(description="Whether the action was successful"),
    'message': graphene.String(description="Status message"),
    'proforma_groupage': graphene.Field(lambda: generate_graphql_type(ProformaGroupage), description="ProformaGroupage object with related data")
}


def process_normal_prestation(prestation, proforma_groupage, is_debours=False):
    """Process a normal-type prestation for a sous-article."""
    # Get basic details from the prestation
    rubrique_text = prestation.rubrique.designation
    unit_price = prestation.prix
    quantity = 1  # Default quantity is 1 for normal prestations
    
    # Check if we should use the unite_groupage field for quantity calculation
    sous_article = proforma_groupage.sous_article
    if sous_article and hasattr(prestation.rubrique, 'unite_groupage') and prestation.rubrique.unite_groupage:
        unite = prestation.rubrique.unite_groupage
        
        # Get the quantity based on the specified unit
        if unite == UniteEnum.VOLUME and hasattr(sous_article, 'volume') and sous_article.volume is not None:
            quantity = sous_article.volume
            print(f"Using volume for quantity calculation: {quantity}")
        elif unite == UniteEnum.POIDS and hasattr(sous_article, 'poids') and sous_article.poids is not None:
            quantity = sous_article.poids
            print(f"Using poids for quantity calculation: {quantity}")
        elif unite == UniteEnum.SURFACE and hasattr(sous_article, 'surface') and sous_article.surface is not None:
            quantity = sous_article.surface
            print(f"Using surface for quantity calculation: {quantity}")
        elif unite == UniteEnum.QUANTITE and hasattr(sous_article, 'quantite') and sous_article.quantite is not None:
            quantity = sous_article.quantite
            print(f"Using quantite for quantity calculation: {quantity}")
        elif unite == UniteEnum.NOMBRECOLIS and hasattr(sous_article, 'nombre_colis') and sous_article.nombre_colis is not None:
            quantity = sous_article.nombre_colis
            print(f"Using nombre_colis for quantity calculation: {quantity}")
    
    # Calculate amounts
    ht_amount = unit_price * Decimal(quantity)
    
    # Calculate TVA (if not debours)
    tva_amount = Decimal('0.00')
    if not is_debours:
        # Use a standard TVA rate of 19% if not specified
        tva_rate = Decimal('19.00')
        tva_amount = ht_amount * (tva_rate / 100)
    
    # Calculate TTC
    ttc_amount = ht_amount + tva_amount
    
    # Create the LigneProformaGroupage entry
    ligne = LigneProformaGroupage.objects.create(
        proforma_groupage=proforma_groupage,
        rubrique=rubrique_text,
        tarif=unit_price,
        quantite=quantity,
        HT=ht_amount,
        TVA=tva_amount,
        TTC=ttc_amount,
        debours=ht_amount if is_debours else Decimal('0.00'),
        is_debours=is_debours,
        direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None
    )
    
    return ligne

def process_range_prestation(prestation, proforma_groupage, sous_article, days_count, is_debours=False):
    """Process a range-type prestation for a sous-article."""
    # Get range items related to this prestation
    from bareme.models import PrestationRangeItem
    range_items = PrestationRangeItem.objects.filter(prestation=prestation).order_by('de')
    
    # No range items, handle as normal prestation
    if not range_items.exists():
        # If no range items, treat as normal prestation
        return process_normal_prestation(prestation, proforma_groupage, is_debours)
    
    # Check if we should use unite_groupage for multiplication with days
    unite_value = Decimal('1.0')  # Default multiplier is 1, use Decimal for precision
    if hasattr(prestation.rubrique, 'unite_groupage') and prestation.rubrique.unite_groupage:
        unite = prestation.rubrique.unite_groupage
        # Check if the quantite type indicates multiplication with days
        quantite_type = prestation.rubrique.quantite if hasattr(prestation.rubrique, 'quantite') else None
        
        # Print detailed debug info
        print(f"DEBUG - Rubrique: {prestation.rubrique.designation}")
        print(f"DEBUG - unite_groupage: {unite}")
        print(f"DEBUG - quantite_type: {quantite_type}")
        
        # Check for any quantite type that might involve multiplication with days
        should_multiply = quantite_type == "Jour x unite"
        if should_multiply:
            print("DEBUG - Should multiply: YES - using Jour x unite")
        else:
            print(f"DEBUG - Should multiply: NO - quantite_type '{quantite_type}' is not 'Jour x unite'")
        
        if should_multiply and sous_article:
            # Get the value based on the specified unit
            if unite == "volume" and hasattr(sous_article, 'volume') and sous_article.volume is not None:
                # Ensure we get a proper Decimal
                unite_value = sous_article.volume
                print(f"DEBUG - Using volume for multiplication with days: {unite_value} (type: {type(unite_value)})")
            elif unite == "poids" and hasattr(sous_article, 'poids') and sous_article.poids is not None:
                unite_value = sous_article.poids
                print(f"DEBUG - Using poids for multiplication with days: {unite_value} (type: {type(unite_value)})")
            elif unite == "surface" and hasattr(sous_article, 'surface') and sous_article.surface is not None:
                unite_value = sous_article.surface
                print(f"DEBUG - Using surface for multiplication with days: {unite_value} (type: {type(unite_value)})")
            elif unite == "quantite" and hasattr(sous_article, 'quantite') and sous_article.quantite is not None:
                unite_value = Decimal(str(sous_article.quantite))
                print(f"DEBUG - Using quantite for multiplication with days: {unite_value} (type: {type(unite_value)})")
            elif unite == "nombre_colis" and hasattr(sous_article, 'nombre_colis') and sous_article.nombre_colis is not None:
                unite_value = Decimal(str(sous_article.nombre_colis))
                print(f"DEBUG - Using nombre_colis for multiplication with days: {unite_value} (type: {type(unite_value)})")
    
    print(f"DEBUG - Final unite_value to use as multiplier: {unite_value} (type: {type(unite_value)})")

    # Check the range application type from the prestation (easy or hard mode)
    if prestation.range_application_type == "easy":
        # Process each applicable range
        ligne = None
        current_day = 1
        days_remaining = days_count
        
        for range_item in range_items:
            # Calculate range start and end
            range_start = range_item.de
            range_end = range_item.a if range_item.a is not None else float('inf')
            
            # Check if this range applies
            if current_day > days_count:
                # We've processed all days
                break
            
            if range_start <= current_day and current_day <= range_end:
                # Calculate how many days are in this range
                range_length = range_end - range_start + 1
                current_position = current_day - range_start
                days_in_range = min(range_length - current_position, days_remaining)
                
                # If unlimited range (a is None), use remaining days
                if range_item.a is None:
                    days_in_range = days_remaining
                
                # Only create an entry if there are days in this range
                if days_in_range > 0:
                    # Create LigneProformaGroupage for this range
                    if range_item.a is not None:
                        rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} a {range_item.a} JRS"
                    else:
                        rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} au dela"
                    
                    # Calculate amount
                    unit_price = range_item.prix
                    
                    # Apply the multiplier if needed
                    raw_quantity = Decimal(str(days_in_range))
                    # If quantite is "Jour x unite", multiply days by the unite_value
                    if prestation.rubrique.quantite == "Jour x unite":
                        quantity = raw_quantity * unite_value
                        print(f"DEBUG - Range {range_item.de}-{range_item.a}: days_in_range={days_in_range} * unite_value={unite_value} = final quantity={quantity}")
                    else:
                        quantity = raw_quantity
                        print(f"DEBUG - Range {range_item.de}-{range_item.a}: Using days only as quantity: {quantity}")
                    
                    ht_amount = unit_price * quantity
                    
                    # Calculate TVA (if not debours)
                    tva_amount = Decimal('0.00')
                    if not is_debours:
                        # Use a standard TVA rate of 19% if not specified
                        tva_rate = Decimal('19.00')
                        tva_amount = ht_amount * (tva_rate / 100)
                    
                    # Calculate TTC
                    ttc_amount = ht_amount + tva_amount
                    
                    # Create the LigneProformaGroupage entry
                    ligne = LigneProformaGroupage.objects.create(
                        proforma_groupage=proforma_groupage,
                        rubrique=rubrique_text,
                        tarif=unit_price,
                        quantite=quantity,
                        HT=ht_amount,
                        TVA=tva_amount,
                        TTC=ttc_amount,
                        debours=ht_amount if is_debours else Decimal('0.00'),
                        is_debours=is_debours,
                        direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None
                    )
                    
                    # Update counters for next range
                    current_day += days_in_range
                    days_remaining -= days_in_range
        
        # Return the last created line or None
        return ligne
    
    else:  # HARD mode
        # Find the first range where range_end >= days_count
        applicable_range = None
        
        for range_item in range_items:
            range_end = range_item.a if range_item.a is not None else float('inf')
            if range_item.de <= days_count <= range_end:
                applicable_range = range_item
                break
        
        if applicable_range:
            # Create a single LigneProformaGroupage for the applicable range
            if applicable_range.a is not None:
                rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} a {applicable_range.a} JRS"
            else:
                rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} au dela"
            
            # Calculate amount
            unit_price = applicable_range.prix
            
            # Apply the multiplier if needed
            raw_quantity = Decimal(str(days_count))
            # If quantite is "Jour x unite", multiply days by the unite_value
            if prestation.rubrique.quantite == "Jour x unite":
                quantity = raw_quantity * unite_value
                print(f"DEBUG - Hard mode: days_count={days_count} * unite_value={unite_value} = final quantity={quantity}")
            else:
                quantity = raw_quantity
                print(f"DEBUG - Hard mode: Using days only as quantity: {quantity}")
            
            ht_amount = unit_price * quantity
            
            # Calculate TVA (if not debours)
            tva_amount = Decimal('0.00')
            if not is_debours:
                # Use a standard TVA rate of 19% if not specified
                tva_rate = Decimal('19.00')
                tva_amount = ht_amount * (tva_rate / 100)
            
            # Calculate TTC
            ttc_amount = ht_amount + tva_amount
            
            # Create the LigneProformaGroupage entry
            ligne = LigneProformaGroupage.objects.create(
                proforma_groupage=proforma_groupage,
                rubrique=rubrique_text,
                tarif=unit_price,
                quantite=quantity,
                HT=ht_amount,
                TVA=tva_amount,
                TTC=ttc_amount,
                debours=ht_amount if is_debours else Decimal('0.00'),
                is_debours=is_debours,
                direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None
            )
            
            return ligne
        
        # If no applicable range, fallback to normal prestation
        return process_normal_prestation(prestation, proforma_groupage, is_debours)

def process_occasional_prestations(sous_article, proforma_groupage):
    """Process occasional prestations specific to the sous-article."""
    occasional_prestations = PrestationOccasionelleGroupage.objects.filter(sous_article=sous_article)
    count = 0
    
    for prestation in occasional_prestations:
        # Get basic details from the prestation
        rubrique_text = prestation.rubrique.designation
        unit_price = prestation.prix
        quantity = prestation.quantite
        is_debours = prestation.debours
        
        # Calculate amounts
        ht_amount = unit_price * Decimal(quantity)
        
        # Calculate TVA (if not debours)
        tva_amount = Decimal('0.00')
        if not is_debours:
            # Use a standard TVA rate of 19% if not specified
            tva_rate = Decimal('19.00')
            tva_amount = ht_amount * (tva_rate / 100)
        
        # Calculate TTC
        ttc_amount = ht_amount + tva_amount
        
        # Create the LigneProformaGroupage entry
        ligne = LigneProformaGroupage.objects.create(
            proforma_groupage=proforma_groupage,
            rubrique=rubrique_text,
            tarif=unit_price,
            quantite=quantity,
            HT=ht_amount,
            TVA=tva_amount,
            TTC=ttc_amount,
            debours=ht_amount if is_debours else Decimal('0.00'),
            is_debours=is_debours,
            direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None
        )
        count += 1
    
    return count

def calculate_totals(proforma_groupage):
    """Calculate and update the totals for the proforma_groupage."""
    from django.db.models import Sum, Q
    
    # Calculate totals from related LigneProformaGroupage records
    totals = LigneProformaGroupage.objects.filter(proforma_groupage=proforma_groupage).aggregate(
        # Sum HT only from non-debours lines
        sum_ht=Sum('HT', filter=Q(is_debours=False)),
        # Sum TVA from all lines (debours lines should have TVA=0)
        sum_tva=Sum('TVA'),
        # Sum TTC from non-debours lines
        sum_ttc=Sum('TTC', filter=Q(is_debours=False)),
        # Sum debours amount from debours lines
        sum_debours=Sum('debours', filter=Q(is_debours=True))
    )
    
    proforma_groupage.ht = totals['sum_ht'] or Decimal('0.00')
    proforma_groupage.tva = totals['sum_tva'] or Decimal('0.00')
    
    # Debours amount
    debours_amount = totals['sum_debours'] or Decimal('0.00')
    proforma_groupage.debours = debours_amount
    
    # Total TTC includes both regular TTC and debours
    non_debours_ttc = totals['sum_ttc'] or Decimal('0.00')
    proforma_groupage.ttc = non_debours_ttc + debours_amount
    
    proforma_groupage.save()

def create_proforma_groupage_action(root, info, *args, **kwargs):
    """
    Create a proforma for a sous-article.
    - Get the sous_article
    - Create the ProformaGroupage
    - Process normal prestations
    - Process range prestations
    - Process occasional prestations
    - Calculate totals
    """
    try:
        # Extract inputs
        date = kwargs.get('date')
        sous_article_id = kwargs.get('sous_article_id')
        debug_info = []
        
        # Convert date string to date object if needed
        if isinstance(date, str):
            date = datetime.datetime.strptime(date, '%Y-%m-%d').date()
        
        # Get the sous_article
        try:
            sous_article = SousArticle.objects.get(pk=sous_article_id)
            debug_info.append(f"Found sous_article: {sous_article}")
        except SousArticle.DoesNotExist:
            return {
                'success': False,
                'message': f"SousArticle with ID {sous_article_id} not found",
                'proforma_groupage': None
            }
        
        # Get the client from the sous_article
        client = sous_article.client
        if not client:
            return {
                'success': False,
                'message': f"SousArticle with ID {sous_article_id} has no associated client",
                'proforma_groupage': None
            }
        debug_info.append(f"Using client: {client}")
        
        # Find active bareme
        # Typically from the container's article's MRN
        bareme = None
        conteneur = sous_article.conteneur
        
        if conteneur and conteneur.article and conteneur.article.mrn:
            bareme = conteneur.article.mrn.get_bareme()
            debug_info.append(f"Found bareme from MRN: {bareme}")
        
        if not bareme:
            # Try to find a default active bareme
            active_baremes = Bareme.objects.filter(actif=True)
            if active_baremes.exists():
                bareme = active_baremes.first()
                debug_info.append(f"Using default active bareme: {bareme}")
            else:
                return {
                    'success': False,
                    'message': "No active bareme found",
                    'proforma_groupage': None
                }
        
        # Calculate days in storage based on depotage date
        days_in_storage = 0
        depotage_date = None
        
        # Check if there's a depotage record for the container
        from operation.models import Depotage
        try:
            if conteneur:
                depotage = Depotage.objects.get(conteneur=conteneur)
                if depotage and depotage.date_depotage:
                    depotage_date = depotage.date_depotage
                    if isinstance(depotage_date, datetime.datetime):
                        depotage_date = depotage_date.date()
                    
                    # Calculate days from depotage date to proforma date
                    if date >= depotage_date:
                        days_in_storage = (date - depotage_date).days + 1  # Including both start and end days
                        debug_info.append(f"Calculated days_in_storage: {days_in_storage} (from {depotage_date} to {date})")
        except Depotage.DoesNotExist:
            # If no depotage record exists, we'll use default value (0)
            debug_info.append("No depotage record found, using days_in_storage=0")
            pass
        
        # Create the ProformaGroupage
        with transaction.atomic():
            proforma_groupage = ProformaGroupage.objects.create(
                date=date,
                client=client,
                sous_article=sous_article,
                ht=Decimal('0.00'),
                tva=Decimal('0.00'),
                ttc=Decimal('0.00'),
                debours=Decimal('0.00')
            )
            debug_info.append(f"Created proforma_groupage: {proforma_groupage.numero}")
            
            # Process normal prestations
            # Get the nature for prestation matching - SousArticle only has nature, not type_conteneur
            nature = sous_article.nature
            
            if not nature:
                debug_info.append("SousArticle has no nature assigned")
            else:
                debug_info.append(f"SousArticle Nature: {nature}")
            
            # First try PrestationSousArticle - use IDs for comparison rather than objects
            if nature:
                nature_id = nature.id
                normal_prestations = PrestationSousArticle.objects.filter(
                    bareme=bareme,
                    nature_conteneur=nature,
                    type="normal"
                )
                print(normal_prestations)

            
            debug_info.append(f"Found {normal_prestations.count()} PrestationSousArticle normal prestations")
            
            # If no PrestationSousArticle found, try with case-insensitive match
            if not normal_prestations.exists() and nature:
                # Try getting any PrestationSousArticle with matching bareme
                all_prestations = PrestationSousArticle.objects.filter(bareme=bareme)
                debug_info.append(f"Found {all_prestations.count()} total PrestationSousArticle for this bareme")
                
                # Add details about all prestations for debugging
                for p in all_prestations:
                    debug_info.append(f"PrestationSousArticle: {p.rubrique.designation}, type={p.type}, nature_id={p.nature_conteneur_id if p.nature_conteneur else 'None'}")
            
            # Process normal prestations
            for prestation in normal_prestations:
                is_debours = prestation.debours
                ligne = process_normal_prestation(prestation, proforma_groupage, is_debours)
                debug_info.append(f"Created normal prestation line: {ligne.rubrique}")
            
            # Same approach for range prestations
            if nature:
                range_prestations = PrestationSousArticle.objects.filter(
                    bareme=bareme,
                    nature_conteneur_id=nature_id,
                    type='Range'
                )
            else:
                range_prestations = PrestationSousArticle.objects.filter(
                    bareme=bareme,
                    type='Range'
                )
            
            debug_info.append(f"Found {range_prestations.count()} PrestationSousArticle range prestations")
            
            # If no PrestationSousArticle found, try with broader criteria
            if not range_prestations.exists():
                # Try just with bareme and type
                range_prestations = PrestationSousArticle.objects.filter(
                    bareme=bareme,
                    type='range'
                )
                debug_info.append(f"Found {range_prestations.count()} PrestationSousArticle range prestations with just bareme filter")
            
            # Process range prestations
            for prestation in range_prestations:
                is_debours = prestation.debours
                ligne = process_range_prestation(prestation, proforma_groupage, sous_article, days_in_storage, is_debours)
                debug_info.append(f"Created range prestation line: {ligne.rubrique}")
            
            # Process occasional prestations
            occasional_count = process_occasional_prestations(sous_article, proforma_groupage)
            debug_info.append(f"Created {occasional_count} occasional prestation lines")
            
            # Calculate and update totals
            calculate_totals(proforma_groupage)
        
        return {
            'success': True,
            'message': f"Successfully created proforma groupage #{proforma_groupage.numero} for sous-article {sous_article}",
            'proforma_groupage': proforma_groupage
        }
    
    except Exception as e:
        # Handle any unexpected errors
        import traceback
        trace = traceback.format_exc()
        return {
            'success': False,
            'message': f"Error creating proforma groupage: {str(e)}\n{trace}",
            'proforma_groupage': None
        }
