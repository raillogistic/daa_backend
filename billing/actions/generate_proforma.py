import datetime
from decimal import Decimal
from statistics import quantiles
from reference.models import Direction
from src.dynamic_api import generate_graphql_type
from operation.models import PvReceptionItem, Conteneur, Depotage
from billing.models import BonCommandeItem, Facture, Proforma, Groupe, GroupeLigne, LigneProforma, StatusEnum
from bareme.models import  PrestationOccasionelle, Prestation
from django.db.models import Sum
from bareme.models import Rubrique
# Define the input and output fields for generate_proforma action
from rest_framework.exceptions import ValidationError,APIException
from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist

# Define helper functions for proforma generation
def calculate_storage_days(container, regime, containers, date):
    """Calculate the number of days a container has been in storage."""
    # Determine start date based on methode_calcule
    if regime.methode_de_calcule == "A la date d'accostage":
        # Starting date is article.mrn.date_accostage
        start_date = container.article.mrn.date_accostage
    elif regime.methode_de_calcule == "A l'entéée du premier TC":
        # Get all selected container IDs for this article
        article_container_ids = [c.id for c in containers if c.article.id == container.article.id]
        
        # Find the earliest date_reception for these containers
        earliest_reception = PvReceptionItem.objects.filter(
            conteneur_id__in=article_container_ids
        ).order_by('date_reception').first()
        
        if earliest_reception:
            start_date = earliest_reception.date_reception
        else:
            # Fallback to accostage date if no reception records found
            start_date = container.article.mrn.date_accostage
    elif regime.methode_de_calcule == "A l'entrée du dernier TC":
        # Get all selected container IDs for this article
        article_container_ids = [c.id for c in containers if c.article.id == container.article.id]
        
        # Find the latest date_reception for these containers
        latest_reception = PvReceptionItem.objects.filter(
            conteneur_id__in=article_container_ids
        ).order_by('-date_reception').first()
        
        if latest_reception:
            start_date = latest_reception.date_reception
        else:
            # Fallback to accostage date if no reception records found
            start_date = container.article.mrn.date_accostage
    else:
        # Default to accostage date if method is unknown
        start_date = container.article.mrn.date_accostage
    
    # Ensure both are date objects for comparison and are not None
    if isinstance(start_date, datetime.datetime):
        start_date = start_date.date()
    if isinstance(date, datetime.datetime): 
         date = date.date()

    # End date is the input date by default
    end_date = date
    
    # For groupage containers, use the depotage date as the end date if available
    if container.groupage:
        try:
            depotage = Depotage.objects.get(conteneur=container)
            if depotage and depotage.date_depotage:
                depotage_date = depotage.date_depotage
                if isinstance(depotage_date, datetime.datetime):
                    depotage_date = depotage_date.date()
                end_date = depotage_date
        except Depotage.DoesNotExist:
            # If no depotage record exists, keep using the default end date
            pass
    
    # Calculate duration in days
    if start_date and end_date and end_date >= start_date:
        days_in_storage = (end_date - start_date).days + 1  # Including both start and end days
    else:
        days_in_storage = 0
        
    return {
        'container': container,
        'start_date': start_date,
        'end_date': end_date,
        'days_in_storage': days_in_storage,
        'is_groupage': container.groupage
    }

def group_containers_by_type_and_nature(container_data, containers):
    """Group containers by type and nature for billing purposes."""
    container_groups = {}
    
    for data in container_data:
        container = data['container']
        days = data['days_in_storage']
        key = (container.type_conteneur.id, container.nature_conteneur.id if container.nature_conteneur else None)
        
        if key not in container_groups:
            container_groups[key] = {
                'type_conteneur': container.type_conteneur,
                'nature_conteneur': container.nature_conteneur,
                'containers': [],
                'days_in_storage': days,  # Use the first container's days as reference
                'conteneurs_count': 0    # Initialize counter
            }
        
        container_groups[key]['containers'].append(container)
        container_groups[key]['conteneurs_count'] += 1
    
    # Correctly count all selected containers with the same type_conteneur and nature_conteneur
    for key, group_data in container_groups.items():
        group_data['conteneurs_count'] = len([c for c in containers if (c.type_conteneur.id, c.nature_conteneur.id if c.nature_conteneur else None) == key])
    
    return container_groups

def create_container_groups(proforma, container_groups):
    """Create Groupe and GroupeLigne records for each container group."""
    created_groups = []
    
    for group_key, group_data in container_groups.items():
        # Create Groupe
        groupe = Groupe.objects.create(
            proforma=proforma,
            type_conteneur=group_data['type_conteneur'],
            nature_conteneur=group_data['nature_conteneur'],
            conteneurs_count=group_data['conteneurs_count'],
            days_in_storage=group_data['days_in_storage']
        )
        created_groups.append(groupe)
        
        # Create GroupeLigne for each container in the group
        for container in group_data['containers']:
            GroupeLigne.objects.create(
                groupe=groupe,
                conteneur=container
            )
    
    return created_groups

def process_range_prestation(prestation, groupe, proforma, group_data):
    """Process a range-type prestation for a group."""
    range_items = prestation.ranges.all().order_by('de')
    days_count = group_data['days_in_storage']
    
    if prestation.range_application_type == "easy":
        # EASY mode - multiple ranges may apply
        days_remaining = days_count
        current_day = 1
        
        for range_item in range_items:
            if days_remaining <= 0:
                break
            
            # Calculate days in this range
            range_start = range_item.de
            range_end = range_item.a if range_item.a is not None else float('inf')
            
            # Skip if we're past this range
            if current_day > range_end:
                continue
            
            # Adjust start day if needed
            if current_day < range_start:
                current_day = range_start
            
            # Calculate days to charge in this range
            days_in_range = min(range_end - current_day + 1, days_remaining)
            
            if days_in_range > 0:
                # Create LigneProforma for this range
                if range_item.a is not None:
                    rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} a {range_item.a} JRS"
                else:
                    rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} au dela"
                
                # Calculate the correct quantity based on rubrique.quantite
                quantity = days_in_range
                if prestation.rubrique.quantite == "Jour x unite":
                    # For "Jour x unite", multiply days by container count
                    quantity = days_in_range * group_data['conteneurs_count']
                elif prestation.rubrique.quantite == "Unite":
                    # For "Unite", use only container count
                    quantity = group_data['conteneurs_count']
                
                unit_price = range_item.prix
                montant = quantity * unit_price

                # Handle debours
                ligne_ht = Decimal('0.00')
                ligne_debours = Decimal('0.00')
                ligne_tva = Decimal('0.00')
                ligne_ttc = Decimal('0.00')
                is_debours_line = prestation.debours

                if is_debours_line:
                    ligne_debours = montant
                    ligne_ht = Decimal('0.00')
                    ligne_tva = Decimal('0.00')
                    ligne_ttc = montant
                else:
                    ligne_ht = montant
                    # TVA and TTC will be calculated by LigneProforma.save()
                
                create_kwargs = {
                    'proforma': proforma,
                    'groupe': groupe,
                    'rubrique': rubrique_text,
                    'quantite': quantity,
                    'tarif': unit_price,
                    'is_debours': is_debours_line,
                    'HT': ligne_ht,
                    'debours': ligne_debours,
                    'direction': range_item.prestation.rubrique.direction,
                    'rubrique_object': range_item.prestation.rubrique,
                    'tva_applicable': proforma.tva_applicable
                }

          
                if is_debours_line:
                    create_kwargs['TVA'] = Decimal('0.00')
                    create_kwargs['TTC'] = Decimal('0.00')
                print("created in 411")
                LigneProforma.objects.create(**create_kwargs)
                
                # Update counters
                current_day += days_in_range
                days_remaining -= days_in_range
    
    else:  # HARD mode
        # Find the first range where range_end >= days_count
        applicable_range = None
        
        for range_item in range_items:
            range_end = range_item.a if range_item.a is not None else float('inf')
            if range_item.de <= days_count <= range_end:
                applicable_range = range_item
                break
        
        if applicable_range:
            # Create a single LigneProforma for the applicable range
            if applicable_range.a is not None:
                rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} a {applicable_range.a} JRS"
            else:
                rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} au dela"
            
            # Calculate the correct quantity based on rubrique.quantite
            quantity = days_count
            if prestation.rubrique.quantite == "Jour x unite":
                # For "Jour x unite", multiply days by container count
                quantity = days_count * group_data['conteneurs_count']
            elif prestation.rubrique.quantite == "Unite":
                # For "Unite", use only container count
                quantity = group_data['conteneurs_count']
            
            unit_price = applicable_range.prix
            montant = quantity * unit_price

            # Handle debours
            ligne_ht = Decimal('0.00')
            ligne_debours = Decimal('0.00')
            ligne_tva = Decimal('0.00')
            ligne_ttc = Decimal('0.00')
            is_debours_line = prestation.debours

            if is_debours_line:
                ligne_debours = montant
                ligne_ht = Decimal('0.00')
                ligne_tva = Decimal('0.00')
                ligne_ttc = montant
            else:
                ligne_ht = montant
                # TVA and TTC will be calculated by LigneProforma.save()
            
            create_kwargs = {
                'proforma': proforma,
                'groupe': groupe,
                'rubrique': rubrique_text,
                'quantite': quantity,
                'tarif': unit_price,
                'is_debours': is_debours_line,
                'HT': ligne_ht,
                'debours': ligne_debours,
                'direction': prestation.rubrique.direction,
                'rubrique_object': prestation.rubrique,
                'tva_applicable': proforma.tva_applicable

            }

            if is_debours_line:
                create_kwargs['TVA'] = Decimal('0.00')
                create_kwargs['TTC'] = Decimal('0.00')
            print("created in 478")
            LigneProforma.objects.create(**create_kwargs)

def process_visite_range_prestation(prestation, groupe, proforma, group_data,visite_count,groupage):
    """Process a range-type prestation for a group."""
    range_items = prestation.ranges.all().order_by('de')
    days_count = group_data['days_in_storage']
    
    if prestation.range_application_type == "easy":
        # EASY mode - multiple ranges may apply
        days_remaining = days_count
        current_day = 1
        
        for range_item in range_items:
            if days_remaining <= 0:
                break
            
            # Calculate days in this range
            range_start = range_item.de
            range_end = range_item.a if range_item.a is not None else float('inf')
            
            # Skip if we're past this range
            if current_day > range_end:
                continue
            
            # Adjust start day if needed
            if current_day < range_start:
                current_day = range_start
            
            # Calculate days to charge in this range
            days_in_range = min(range_end - current_day + 1, days_remaining)
            
            if days_in_range > 0:
                # Create LigneProforma for this range
                if range_item.a is not None:
                    rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} a {range_item.a} JRS"
                else:
                    rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} au dela"
                
                # Calculate the correct quantity based on rubrique.quantite
                quantity = days_in_range
                if prestation.rubrique.quantite == "Jour x unite":
                    # For "Jour x unite", multiply days by container count
                    quantity = days_in_range * visite_count
                elif prestation.rubrique.quantite == "Unite":
                    # For "Unite", use only container count
                    quantity = visite_count
                
                unit_price = range_item.prix
                montant = quantity * unit_price

                # Handle debours
                ligne_ht = Decimal('0.00')
                ligne_debours = Decimal('0.00')
                ligne_tva = Decimal('0.00')
                ligne_ttc = Decimal('0.00')
                is_debours_line = prestation.debours

                if is_debours_line:
                    ligne_debours = montant
                    ligne_ht = Decimal('0.00')
                    ligne_tva = Decimal('0.00')
                    ligne_ttc = montant
                else:
                    ligne_ht = montant
                    # TVA and TTC will be calculated by LigneProforma.save()
                
                create_kwargs = {
                    'proforma': proforma,
                    'groupe': groupe,
                    'rubrique': rubrique_text,
                    'quantite': quantity,
                    'tarif': unit_price,
                    'is_debours': is_debours_line,
                    'HT': ligne_ht,
                    'debours': ligne_debours,
                    'direction': range_item.prestation.rubrique.direction,
                    'rubrique_object': range_item.prestation.rubrique,
                    'tva_applicable': proforma.tva_applicable
                }

        
                if is_debours_line:
                    create_kwargs['TVA'] = Decimal('0.00')
                    create_kwargs['TTC'] = Decimal('0.00')
                print("created in 587")
                LigneProforma.objects.create(**create_kwargs)
                
                # Update counters
                current_day += days_in_range
                days_remaining -= days_in_range
    
    else:  # HARD mode
        # Find the first range where range_end >= days_count
        applicable_range = None
        
        for range_item in range_items:
            range_end = range_item.a if range_item.a is not None else float('inf')
            if range_item.de <= days_count <= range_end:
                applicable_range = range_item
                break
        
        if applicable_range:
            # Create a single LigneProforma for the applicable range
            if applicable_range.a is not None:
                rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} a {applicable_range.a} JRS"
            else:
                rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} au dela"
            
            # Calculate the correct quantity based on rubrique.quantite
            quantity = days_count
            if prestation.rubrique.quantite == "Jour x unite":
                # For "Jour x unite", multiply days by container count
                quantity = days_count * visite_count
            elif prestation.rubrique.quantite == "Unite":
                # For "Unite", use only container count
                quantity = visite_count
            
            unit_price = applicable_range.prix
            montant = quantity * unit_price

            # Handle debours
            ligne_ht = Decimal('0.00')
            ligne_debours = Decimal('0.00')
            ligne_tva = Decimal('0.00')
            ligne_ttc = Decimal('0.00')
            is_debours_line = prestation.debours

            if is_debours_line:
                ligne_debours = montant
                ligne_ht = Decimal('0.00')
                ligne_tva = Decimal('0.00')
                ligne_ttc = montant
            else:
                ligne_ht = montant
                # TVA and TTC will be calculated by LigneProforma.save()
            
            create_kwargs = {
                'proforma': proforma,
                'groupe': groupe,
                'rubrique': rubrique_text,
                'quantite': quantity,
                'tarif': unit_price,
                'is_debours': is_debours_line,
                'HT': ligne_ht,
                'debours': ligne_debours,
                'direction': prestation.rubrique.direction,
                'rubrique_object': prestation.rubrique,
                'tva_applicable': proforma.tva_applicable

            }

            if is_debours_line:
                create_kwargs['TVA'] = Decimal('0.00')
                create_kwargs['TTC'] = Decimal('0.00')
            print("created in 365")
            LigneProforma.objects.create(**create_kwargs)

def process_normal_prestation(prestation, groupe, proforma, group_data):
    """Process a normal-type prestation for a group."""
    # Calculate quantity based on rubrique.quantite type
    quantite = 1  # Default
    if prestation.rubrique.quantite == "Jour x unite":
        quantite = group_data['days_in_storage'] * group_data['conteneurs_count']
    elif prestation.rubrique.quantite == "Jour":
        quantite = group_data['days_in_storage']
    elif prestation.rubrique.quantite == "Unite":
        quantite = group_data['conteneurs_count']
    
    unit_price = prestation.prix
    montant = quantite * unit_price

    # Handle debours
    ligne_ht = Decimal('0.00')
    ligne_debours = Decimal('0.00')
    ligne_tva = Decimal('0.00')
    ligne_ttc = Decimal('0.00')
    is_debours_line = prestation.debours

    if is_debours_line:
        ligne_debours = montant
        ligne_ht = Decimal('0.00')
        ligne_tva = Decimal('0.00')
        ligne_ttc = montant
    else:
        ligne_ht = montant
        # TVA and TTC will be calculated by LigneProforma.save()
    
    create_kwargs = {
        'proforma': proforma,
        'groupe': groupe,
        'rubrique': prestation.rubrique.designation,
        'tarif': unit_price,  
        'quantite': quantite,
        'is_debours': is_debours_line,
        'HT': ligne_ht,
        'debours': ligne_debours,
        'direction': prestation.rubrique.direction,
        'rubrique_object': prestation.rubrique,
        'tva_applicable': proforma.tva_applicable
    }

    if is_debours_line:
        create_kwargs['TVA'] = Decimal('0.00')
        create_kwargs['TTC'] = Decimal('0.00')
    print("created in 879")
    LigneProforma.objects.create(**create_kwargs)

def process_visite_prestations(groupe, proforma, group_data, bareme,groupage):
    """
    Process VISITE prestations based on VisiteItems for the containers in the group.
    For each groupe, find all VisiteItems related to the containers of the groupe,
    then get the prestations that correspond to that groupe with rubrique__type "Visite"
    and add the LigneProforma entries.
    """
    from bareme.models import Prestation
    from operation.models import VisiteItem  # Import the VisiteItem model
    
    # Get container IDs in this group
    container_ids = [container.id for container in group_data['containers']]
    
    # Count VisiteItems for these containers
    visite_items = VisiteItem.objects.filter(conteneur_id__in=container_ids)
    visite_count = visite_items.count()
    
    # If there are VisiteItems, find and apply VISITE prestations
    if visite_count > 0:
        # Find prestations with rubrique.type "Visite" for this container type and nature
        visite_prestations = Prestation.objects.filter(
            rubrique__type__in = ["visite","Visite", "VISITE"],
            bareme=bareme,
            type_conteneur=group_data['type_conteneur'],
            nature_conteneur=group_data['nature_conteneur'],
            groupage=groupage  # Only use non-groupage prestations for regular containers
        )

        # Check if the client has exclusion profiles and filter out excluded prestations
        excluded_rubrique_ids = []
        if proforma.client.prestation_exclusions.exists():
            # Collect all excluded rubrique IDs from all exclusion profiles
            for profile in proforma.client.prestation_exclusions.all():
                excluded_rubrique_ids.extend(profile.rubriques.values_list('id', flat=True))
            
            # Remove duplicates by converting to set and back to list
            excluded_rubrique_ids = list(set(excluded_rubrique_ids))
            
            # Exclude prestations with rubriques in the exclusion list
            if excluded_rubrique_ids:
                visite_prestations = visite_prestations.exclude(rubrique__id__in=excluded_rubrique_ids)
        
        # Process each visite prestation once per type
        for prestation in visite_prestations:
            if prestation.type == "range":
                # For range-type prestations, use the days_in_storage to determine the applicable range
                # but override the quantity to be the visite count
                modified_group_data = group_data.copy()
                # Use a custom process for range prestations with visite count
                process_visite_range_prestation(prestation, groupe, proforma, modified_group_data,visite_count,groupage)
            else:  # NORMAL type prestation
                # Create a single LigneProforma for the applicable range
                if prestation.rubrique.quantite == "Jour x unite":
                    quantity = group_data['days_in_storage'] * group_data['conteneurs_count']
                elif prestation.rubrique.quantite == "Jour":
                    quantity = group_data['days_in_storage']
                else:
                    quantity = visite_count
                
                unit_price = prestation.prix
                montant = quantity * unit_price

                # Handle debours
                ligne_ht = Decimal('0.00')
                ligne_debours = Decimal('0.00')
                ligne_tva = Decimal('0.00')
                ligne_ttc = Decimal('0.00')
                is_debours_line = prestation.debours

                if is_debours_line:
                    ligne_debours = montant
                    ligne_ttc = montant
                else:
                    ligne_ht = montant
                    ligne_tva = ligne_ht * Decimal('0.19')  # Apply 19% TVA
                    ligne_ttc = ligne_ht + ligne_tva

                # Create LigneProforma
                print("created in 325")
                LigneProforma.objects.create(
                    proforma=proforma,
                    groupe=groupe,
                    rubrique=prestation.rubrique.designation,
                    tarif=unit_price,
                    quantite=quantity,
                    HT=ligne_ht,
                    TVA=ligne_tva,
                    TTC=ligne_ttc,
                    debours=ligne_debours,
                    is_debours=is_debours_line,
                    direction=prestation.rubrique.direction,
                    rubrique_object=prestation.rubrique,
                    tva_applicable=proforma.tva_applicable
                )

def process_depotage_prestations(groupe, proforma, group_data, bareme,groupage):
    """
    Process DEPOTAGE prestations based on Depotage records for the containers in the group.
    For each groupe, find all Depotage records related to the containers of the groupe,
    then get the prestations that correspond to that groupe with rubrique__type "Depotage"
    and add the LigneProforma entries. Note that one container should have just one depotage.
    """
    from bareme.models import Prestation
    from operation.models import Depotage  # Import the Depotage model
    
    # Get container IDs in this group
    container_ids = [container.id for container in group_data['containers']]
    
    # Get Depotage records for these containers
    # Since one container should have just one depotage, we count unique containers
    depotage_records = Depotage.objects.filter(conteneur_id__in=container_ids)
    depotaged_container_ids = depotage_records.values_list('conteneur_id', flat=True).distinct()
    depotage_count = len(depotaged_container_ids)
    
    # If there are Depotage records, find and apply DEPOTAGE prestations
    if depotage_count > 0:
        # Find prestations with rubrique.type "Depotage" for this container type and nature
        depotage_prestations = Prestation.objects.filter(
            rubrique__type__in=["depotage", "Depotage", "DEPOTAGE"],
            bareme=bareme,
            type_conteneur=group_data['type_conteneur'],
            nature_conteneur=group_data['nature_conteneur'],
            groupage=groupage  # Only use non-groupage prestations for regular containers
        )
        
        # Check if the client has exclusion profiles and filter out excluded prestations
        excluded_rubrique_ids = []
        if proforma.client.prestation_exclusions.exists():
            # Collect all excluded rubrique IDs from all exclusion profiles
            for profile in proforma.client.prestation_exclusions.all():
                excluded_rubrique_ids.extend(profile.rubriques.values_list('id', flat=True))
            
            # Remove duplicates by converting to set and back to list
            excluded_rubrique_ids = list(set(excluded_rubrique_ids))
            
            # Exclude prestations with rubriques in the exclusion list
            if excluded_rubrique_ids:
                depotage_prestations = depotage_prestations.exclude(rubrique__id__in=excluded_rubrique_ids)
        
        # Process each depotage prestation once
        for prestation in depotage_prestations:
            if prestation.type == "range":
                # For range-type prestations, use the days_in_storage to determine the applicable range
                # but override the quantity to be the depotage count
                modified_group_data = group_data.copy()
                # Use a custom process for range prestations with depotage count
                process_depotage_range_prestation(prestation, groupe, proforma, modified_group_data, depotage_count)
            else:  # NORMAL type prestation
                # Calculate quantity based on rubrique.quantite type
                quantite = depotage_count # Default for 'Unite'
                if prestation.rubrique.quantite == "Jour x unite":
                    quantite = group_data['days_in_storage'] * depotage_count
                elif prestation.rubrique.quantite == "Jour":
                    quantite = group_data['days_in_storage']
                # else: quantity remains depotage_count for 'Unite'

                unit_price = prestation.prix
                montant = quantite * unit_price

                # Handle debours
                ligne_ht = Decimal('0.00')
                ligne_debours = Decimal('0.00')
                ligne_tva = Decimal('0.00')
                ligne_ttc = Decimal('0.00')
                is_debours_line = prestation.debours

                if is_debours_line:
                    ligne_debours = montant
                    ligne_ht = Decimal('0.00')
                    ligne_tva = Decimal('0.00')
                    ligne_ttc = montant
                else:
                    ligne_ht = montant
                    ligne_tva = ligne_ht * Decimal('0.19')  # Apply 19% TVA
                    ligne_ttc = ligne_ht + ligne_tva
                
                print("created in 654")
                # Create LigneProforma
                LigneProforma.objects.create(
                    proforma=proforma,
                    groupe=groupe,
                    rubrique=prestation.rubrique.designation,
                    tarif=unit_price,
                    quantite=quantite,
                    HT=ligne_ht,
                    TVA=ligne_tva,
                    TTC=ligne_ttc,
                    debours=ligne_debours,
                    is_debours=is_debours_line,
                    direction=prestation.rubrique.direction,
                    rubrique_object=prestation.rubrique,
                    tva_applicable=proforma.tva_applicable
                )

def process_depotage_range_prestation(prestation, groupe, proforma, group_data, depotage_count):
    """Process a range-type prestation for depotages, using depotage_count as the quantity."""
    range_items = prestation.ranges.all().order_by('de')
    days_count = group_data['days_in_storage']
    
    if prestation.range_application_type == "easy":
        # EASY mode - multiple ranges may apply
        days_remaining = days_count
        current_day = 1
        
        for range_item in range_items:
            if days_remaining <= 0:
                break
            
            # Calculate days in this range
            range_start = range_item.de
            range_end = range_item.a if range_item.a is not None else float('inf')
            
            # Skip if we're past this range
            if current_day > range_end:
                continue
            
            # Adjust start day if needed
            if current_day < range_start:
                current_day = range_start
            
            # Calculate days to charge in this range
            days_in_range = min(range_end - current_day + 1, days_remaining)
            
            if days_in_range > 0:
                # Create LigneProforma for this range
                if range_item.a is not None:
                    rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} a {range_item.a} JRS"
                else:
                    rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} au dela"
                
                # Calculate quantity based on rubrique type, using depotage_count
                quantity = depotage_count # Default for 'Unite'
                if prestation.rubrique.quantite == "Jour x unite":
                    quantity = days_in_range * depotage_count
                elif prestation.rubrique.quantite == "Jour":
                    quantity = days_in_range
                # else: quantity remains depotage_count for 'Unite'

                unit_price = range_item.prix
                montant = quantity * unit_price

                # Handle debours
                ligne_ht = Decimal('0.00')
                ligne_debours = Decimal('0.00')
                ligne_tva = Decimal('0.00')
                ligne_ttc = Decimal('0.00')
                is_debours_line = prestation.debours

                if is_debours_line:
                    ligne_debours = montant
                    ligne_ht = Decimal('0.00')
                    ligne_tva = Decimal('0.00')
                    ligne_ttc = montant
                else:
                    ligne_ht = montant
                    ligne_tva = ligne_ht * Decimal('0.19')  # Apply 19% TVA
                    ligne_ttc = ligne_ht + ligne_tva

                print("created in 8744")
                # Create LigneProforma
                LigneProforma.objects.create(
                    proforma=proforma,
                    groupe=groupe,
                    rubrique=rubrique_text,
                    quantite=quantity,
                    tarif=unit_price,
                    HT=ligne_ht,
                    TVA=ligne_tva,
                    TTC=ligne_ttc,
                    debours=ligne_debours,
                    is_debours=is_debours_line,
                    direction=prestation.rubrique.direction,
                    rubrique_object=prestation.rubrique,
                    tva_applicable=proforma.tva_applicable
                )
                
                # Update counters
                current_day += days_in_range
                days_remaining -= days_in_range
    
    else:  # HARD mode
        # Find the first range where range_end >= days_count
        applicable_range = None
        
        for range_item in range_items:
            range_end = range_item.a if range_item.a is not None else float('inf')
            if range_item.de <= days_count <= range_end:
                applicable_range = range_item
                break
        
        if applicable_range:
            # Create a single LigneProforma for the applicable range
            if applicable_range.a is not None:
                rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} a {applicable_range.a} JRS"
            else:
                rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} au dela"
            
            # Calculate quantity based on rubrique type, using depotage_count
            # For HARD mode range, typically uses total days for 'Jour'/'Jour x unite'
            quantity = depotage_count # Default for 'Unite'
            if prestation.rubrique.quantite == "Jour x unite":
                 quantity = days_count * depotage_count # Use total days_count here
            elif prestation.rubrique.quantite == "Jour":
                 quantity = days_count # Use total days_count here
            # else: quantity remains depotage_count for 'Unite'

            unit_price = applicable_range.prix
            montant = quantity * unit_price

            # Handle debours
            ligne_ht = Decimal('0.00')
            ligne_debours = Decimal('0.00')
            ligne_tva = Decimal('0.00')
            ligne_ttc = Decimal('0.00')
            is_debours_line = prestation.debours

            if is_debours_line:
                ligne_debours = montant
                ligne_ht = Decimal('0.00')
                ligne_tva = Decimal('0.00')
                ligne_ttc = montant
            else:
                ligne_ht = montant
                ligne_tva = ligne_ht * Decimal('0.19')  # Apply 19% TVA
                ligne_ttc = ligne_ht + ligne_tva
           
            # Create LigneProforma
            print("created in 5488")
            LigneProforma.objects.create(
                proforma=proforma,
                groupe=groupe,
                rubrique=rubrique_text,
                quantite=quantity,
                tarif=unit_price,
                HT=ligne_ht,
                TVA=ligne_tva,
                TTC=ligne_ttc,
                debours=ligne_debours,
                is_debours=is_debours_line,
                direction=prestation.rubrique.direction,
                rubrique_object=prestation.rubrique,
                tva_applicable=proforma.tva_applicable
            )

def process_group_prestations(groupe, proforma, group_data, bareme,groupage):
    """Process all applicable prestations for a container group."""

    from bareme.models import Prestation
    # Get containers in the group
    containers = group_data['containers']
    type_conteneur = group_data['type_conteneur']
    nature_conteneur = group_data['nature_conteneur']

    # Find applicable prestations for this container type/nature
    prestations = Prestation.objects.filter(
        bareme=bareme,
        type_conteneur=type_conteneur,
        nature_conteneur=nature_conteneur,
        # Only use non-groupage prestations for regular containers
        groupage=groupage
    ).select_related('rubrique')

    # Check if the client has exclusion profiles and filter out excluded prestations
    excluded_rubrique_ids = []
    if proforma.client.prestation_exclusions.exists():
        # Collect all excluded rubrique IDs from all exclusion profiles
        for profile in proforma.client.prestation_exclusions.all():
            excluded_rubrique_ids.extend(profile.rubriques.values_list('id', flat=True))
        
        # Remove duplicates by converting to set and back to list
        excluded_rubrique_ids = list(set(excluded_rubrique_ids))
        
        # Exclude prestations with rubriques in the exclusion list
        if excluded_rubrique_ids:
            prestations = prestations.exclude(rubrique__id__in=excluded_rubrique_ids)

    # Process each prestation
    for prestation in prestations:
        # Process only AUTOMATIQUE prestations here
        if prestation.rubrique.type == "Automatique":
            # Process range or normal prestation based on type
            if prestation.type == "range":
                process_range_prestation(prestation, groupe, proforma, group_data)
            else:  # Normal prestation
                process_normal_prestation(prestation, groupe, proforma, group_data)
    
    # Process VISITE prestations
    process_visite_prestations(groupe, proforma, group_data, bareme,groupage)
    
    # Process DEPOTAGE prestations
    process_depotage_prestations(groupe, proforma, group_data, bareme,groupage)

def process_article_prestations(proforma, bareme, container_groups):
    """Process article-level prestations that apply once per proforma."""
    from bareme.models import Prestation
    from billing.models import LigneProforma
    from decimal import Decimal
    
    # Find prestations with rubrique.quantite="article"
    article_prestations = Prestation.objects.filter(
        rubrique__type="Automatique",
        bareme=bareme,
        rubrique__quantite="Article"  # Use existing quantite field set to 'article'
    )
    
    # Check if the client has exclusion profiles and filter out excluded prestations
    excluded_rubrique_ids = []
    if proforma.client.prestation_exclusions.exists():
        # Collect all excluded rubrique IDs from all exclusion profiles
        for profile in proforma.client.prestation_exclusions.all():
            excluded_rubrique_ids.extend(profile.rubriques.values_list('id', flat=True))
        
        # Remove duplicates by converting to set and back to list
        excluded_rubrique_ids = list(set(excluded_rubrique_ids))
        
        # Exclude prestations with rubriques in the exclusion list
        if excluded_rubrique_ids:
            article_prestations = article_prestations.exclude(rubrique__id__in=excluded_rubrique_ids)
    
    # Process each article-level prestation
    for prestation in article_prestations:
        if prestation.type == "normal":
            # Calculate quantity - for article-level prestations, this is usually 1
            quantite = 1  # Default
            # Even for article-level prestations, respect the rubrique.quantite
            if prestation.rubrique.quantite == "Jour":
                # For a Jour quantite, use average days in storage across all groups
                avg_days = sum(group['days_in_storage'] for group in container_groups.values()) / len(container_groups) if container_groups else 0
                quantite = avg_days
            
            unit_price = prestation.prix
            montant = quantite * unit_price

            # Handle debours
            ligne_ht = Decimal('0.00')
            ligne_debours = Decimal('0.00')
            ligne_tva = Decimal('0.00')
            ligne_ttc = Decimal('0.00')
            is_debours_line = prestation.debours

            if is_debours_line:
                ligne_debours = montant
                ligne_ht = Decimal('0.00')
                ligne_tva = Decimal('0.00')
                ligne_ttc = montant
            else:
                ligne_ht = montant
                # TVA and TTC will be calculated by LigneProforma.save()
            
            create_kwargs = {
                'proforma': proforma,
                'rubrique': prestation.rubrique.designation,
                'tarif': unit_price,  
                'quantite': quantite,
                'is_debours': is_debours_line,
                'HT': ligne_ht,
                'debours': ligne_debours,
                'direction': prestation.rubrique.direction,
                'rubrique_object': prestation.rubrique,
                'tva_applicable':proforma.tva_applicable
            }

            if is_debours_line:
                create_kwargs['TVA'] = Decimal('0.00')
                create_kwargs['TTC'] = Decimal('0.00')
            print("Createed in artuicle prestation")
            LigneProforma.objects.create(**create_kwargs)
        
        elif prestation.type == "range":
            # Handle range-type prestations at the article level
            # Calculate average days in storage across all groups for determining applicable range
            avg_days = sum(group['days_in_storage'] for group in container_groups.values()) / len(container_groups) if container_groups else 0
            days_count = int(avg_days)
            
            range_items = prestation.ranges.all().order_by('de')
            
            if prestation.range_application_type == "easy":
                # EASY mode - multiple ranges may apply
                days_remaining = days_count
                current_day = 1
                
                for range_item in range_items:
                    if days_remaining <= 0:
                        break
                    
                    # Calculate days in this range
                    range_start = range_item.de
                    range_end = range_item.a if range_item.a is not None else float('inf')
                    
                    # Skip if we're past this range
                    if current_day > range_end:
                        continue
                    
                    # Adjust start day if needed
                    if current_day < range_start:
                        current_day = range_start
                    
                    # Calculate days to charge in this range
                    days_in_range = min(range_end - current_day + 1, days_remaining)
                    
                    if days_in_range > 0:
                        # Create LigneProforma for this range
                        if range_item.a is not None:
                            rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} a {range_item.a} JRS"
                        else:
                            rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} au dela"
                        
                        # Article-level prestations typically have quantite=1
                        quantity = 1
                        unit_price = range_item.prix
                        montant = quantity * unit_price

                        # Handle debours
                        ligne_ht = Decimal('0.00')
                        ligne_debours = Decimal('0.00')
                        ligne_tva = Decimal('0.00')
                        ligne_ttc = Decimal('0.00')
                        is_debours_line = prestation.debours

                        if is_debours_line:
                            ligne_debours = montant
                            ligne_ht = Decimal('0.00')
                            ligne_tva = Decimal('0.00')
                            ligne_ttc = montant
                        else:
                            ligne_ht = montant
                            # TVA and TTC will be calculated by LigneProforma.save()
                        
                        create_kwargs = {
                            'proforma': proforma,
                            'rubrique': rubrique_text,
                            'quantite': quantity,
                            'tarif': unit_price,
                            'is_debours': is_debours_line,
                            'HT': ligne_ht,
                            'debours': ligne_debours,
                            'direction': prestation.rubrique.direction,
                            'rubrique_object': prestation.rubrique,
                            'tva_applicable': proforma.tva_applicable
                        }

                        if is_debours_line:
                            create_kwargs['TVA'] = Decimal('0.00')
                            create_kwargs['TTC'] = Decimal('0.00')
                        print("creaetd in article")
                        LigneProforma.objects.create(**create_kwargs)
                        
                        # Update counters
                        current_day += days_in_range
                        days_remaining -= days_in_range
            
            else:  # HARD mode
                # Find the first range where range_end >= days_count
                applicable_range = None
                
                for range_item in range_items:
                    range_end = range_item.a if range_item.a is not None else float('inf')
                    if range_item.de <= days_count <= range_end:
                        applicable_range = range_item
                        break
                
                if applicable_range:
                    # Create a single LigneProforma for the applicable range
                    if applicable_range.a is not None:
                        rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} a {applicable_range.a} JRS"
                    else:
                        rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} au dela"
                    
                    # Article-level prestations typically have quantite=1
                    quantity = 1
                    unit_price = applicable_range.prix
                    montant = quantity * unit_price

                    # Handle debours
                    ligne_ht = Decimal('0.00')
                    ligne_debours = Decimal('0.00')
                    ligne_tva = Decimal('0.00')
                    ligne_ttc = Decimal('0.00')
                    is_debours_line = prestation.debours

                    if is_debours_line:
                        ligne_debours = montant
                        ligne_ht = Decimal('0.00')
                        ligne_tva = Decimal('0.00')
                        ligne_ttc = montant
                    else:
                        ligne_ht = montant
                        # TVA and TTC will be calculated by LigneProforma.save()
                    
                    create_kwargs = {
                        'proforma': proforma,
                        'rubrique': rubrique_text,
                        'quantite': quantity,
                        'tarif': unit_price,
                        'is_debours': is_debours_line,
                        'HT': ligne_ht,
                        'debours': ligne_debours,
                        'direction': prestation.rubrique.direction,
                        'rubrique_object': prestation.rubrique,
                        'tva_applicable': proforma.tva_applicable
                    }

                    if is_debours_line:
                        create_kwargs['TVA'] = Decimal('0.00')
                        create_kwargs['TTC'] = Decimal('0.00')
                    print("created from prestation article")
                    LigneProforma.objects.create(**create_kwargs)

def process_group_commandes(groupe, proforma, group_data, bareme,groupage):
    """
    Process commands for a given group, grouping by rubrique.
    
    Args:
        groupe: Groupe instance
        proforma: Proforma instance
        group_data: Additional group data (not used in the function, consider removing if unnecessary)
        bareme: Bareme instance
    """
    try:
        # Get the related containers for the group
        related_containers = [item.conteneur for item in groupe.conteneurs.all().select_related('conteneur')]
        type_conteneur = related_containers[0].type_conteneur
        nature_conteneur = related_containers[0].nature_conteneur
        # Group BonCommandeItem by rubrique_object, summing quantities
        commandes = (
            BonCommandeItem.objects
            .filter(conteneur__in=related_containers)
            .values("rubrique_object")  # Group by rubrique_object only
            .annotate(quantite=Sum("quantite"))  # Sum quantities for each rubrique
            .order_by("rubrique_object")
        )

        for commande in commandes:
            # Fetch Rubrique instance
            try:
                rubrique = Rubrique.objects.get(id=commande["rubrique_object"])
            except Rubrique.DoesNotExist:
                raise Exception(f"Rubrique with id {commande['rubrique_object']} does not exist")

            # Since we're grouping by rubrique, we need to determine the appropriate conteneur
            # to fetch the correct Prestation. We'll assume the first matching conteneur for simplicity.
            # If conteneur-specific pricing is needed, additional logic may be required.
            try:
                
                # Fetch Prestation for the given bareme, rubrique, and conteneur type/nature
                print(Prestation.objects.filter(
                    bareme=bareme,
                    rubrique=rubrique,
                    type_conteneur=type_conteneur,
                    nature_conteneur=nature_conteneur,
                    groupage=groupage
                ))
                prestation = Prestation.objects.get(
                    bareme=bareme,
                    rubrique=rubrique,
                    type_conteneur=type_conteneur,
                    nature_conteneur=nature_conteneur,
                    groupage=groupage
                )
            except Prestation.DoesNotExist:
                raise Exception(
                    f"No Prestation found for bareme={bareme}, rubrique={rubrique}, "
                    f"type_conteneur={type_conteneur}, nature_conteneur={nature_conteneur}"
                )
            except Conteneur.DoesNotExist:
                raise Exception(f"Conteneur not found for group {groupe}")

            # Fetch Direction (assuming rubrique is linked to a single direction)
            try:
                direction = Direction.objects.get(id=rubrique.direction_id)  # Adjust based on your model normale de votre modèle
            except Direction.DoesNotExist:
                raise Exception(f"Direction not found for rubrique {rubrique}")

            quantite = commande["quantite"]
            prix = prestation.prix

            # Create LigneProforma entry
            create_kwargs = {
                'proforma': proforma,
                'groupe': groupe,
                'rubrique': rubrique.designation,
                'rubrique_object': rubrique,
                'direction': direction,
                'tarif': prix,
                'quantite': quantite,
                'tva_applicable': proforma.tva_applicable
            }
            print("added from commandes")
            LigneProforma.objects.create(**create_kwargs)

    except Exception as e:
        raise Exception(f"Error processing group commandes: {str(e)}")

def process_group_prestations_occasionelles(groupe,proforma): 
    #Get the current groupe related containers 
    related_containers = [item.conteneur for item in groupe.conteneurs.all().select_related('conteneur')]

    prestations_occ = (
        PrestationOccasionelle.objects
        .filter(conteneur__in=related_containers)
        .values("rubrique","rubrique__direction","prix","debours")          # group by rubrique + prix
        .annotate(quantite=Sum("quantite")) # sum quantities
        .order_by("rubrique", "prix")
    )

   
    for prestation_occ in prestations_occ: 
        quantite = prestation_occ["quantite"]
        prix = prestation_occ["prix"]
        direction = Direction.objects.get(id=prestation_occ["rubrique__direction"])
        rubrique = Rubrique.objects.get(id=prestation_occ["rubrique"])

        montant = quantite * prix

        # Handle debours
        ligne_debours = Decimal('0.00')

        is_debours_line = prestation_occ["debours"]

        if is_debours_line:
            ligne_debours = montant

            # TVA and TTC will be calculated by LigneProforma.save()
       
        create_kwargs = {
            'proforma': proforma,
            'groupe': groupe,
            'rubrique': rubrique.designation,
            'rubrique_object': rubrique,
            'direction': direction,
            'tarif': prix,  
            'quantite': quantite,
            'is_debours': is_debours_line,
            'debours': ligne_debours,
            'rubrique_object': rubrique,
            'tva_applicable': proforma.tva_applicable
        }
        # print(create_kwargs)
        print("added from prestation occ")
        LigneProforma.objects.create(**create_kwargs)

def format_proforma_response(proforma, created_groups, total_ht, container_groups):
    """Format the proforma data for the API response."""
    from billing.models import LigneProforma
    import json
    
    # This is the original response formatting which is now only kept for reference
    # and backward compatibility. We're now returning the ProformaType instead
    proforma_data = {
        'id': proforma.id,
        'numero': proforma.numero,
        'date': proforma.date.isoformat() if proforma.date else None,
        'client': {
            'id': proforma.client.id,
            'name': proforma.client.raison_sociale
        },
        'ht': float(proforma.ht) if proforma.ht else 0,
        'tva': float(proforma.tva) if proforma.tva else 0,
        'ttc': float(proforma.ttc) if proforma.ttc else 0,
        'groups': []
    }
    
    # Add groups data
    for groupe in created_groups:
        group_data = {
            'id': groupe.id,
            'type_conteneur': groupe.type_conteneur.designation if groupe.type_conteneur else '',
            'nature_conteneur': groupe.nature_conteneur.designation if groupe.nature_conteneur else '',
            'conteneurs_count': groupe.conteneurs_count,
            'days_in_storage': groupe.days_in_storage,
            'group_lines': [],
            'proforma_lines': []
        }
        
        # Add group lines
        for line in groupe.conteneurs.all().select_related('conteneur'):
            group_data['group_lines'].append({
                'id': line.id,
                'conteneur': {
                    'id': line.conteneur.id,
                    'matricule': line.conteneur.matricule
                }
            })
        
        # Add proforma lines for this group
        for line in LigneProforma.objects.filter(groupe=groupe):
            group_data['proforma_lines'].append({
                'id': line.id,
                'rubrique': line.rubrique,
                'quantite': float(line.quantite) if line.quantite else 0,
                'tarif': float(line.tarif) if line.tarif else 0,
                'montant': float(line.HT) if line.HT else 0  # Use HT field but keep "montant" in the response JSON
            })
        
        proforma_data['groups'].append(group_data)
    
    # Add article-level proforma lines that don't belong to any group
    proforma_data['article_lines'] = []
    for line in LigneProforma.objects.filter(proforma=proforma, groupe__isnull=True):
        proforma_data['article_lines'].append({
            'id': line.id,
            'rubrique': line.rubrique,
            'quantite': float(line.quantite) if line.quantite else 0,
            'tarif': float(line.tarif) if line.tarif else 0,
            'montant': float(line.HT) if line.HT else 0
        })
    
    # Instead of returning the ProformaData, return the ProformaType
    # This will provide access to the full Proforma object and its relations
    return {
        'success': True,
        'message': 'Proforma generated successfully',
        'proforma': proforma
    }

# Define the generate_proforma function
def generate_proforma_action(parent, info, *args, **kwargs):
    """
    Generate a proforma based on selected containers.
    - Find active bareme
    - Calculate storage duration for each container
    - Create groups and group lines
    - Calculate pricing based on prestations
    """
    from django.db import transaction, models
    from datetime import datetime
    from decimal import Decimal

    try:
        # Extract parameters from kwargs to avoid conflicts
        date = kwargs.get('date')
        tva_applicable = kwargs.get('tva_applicable', True)
        selected_container_ids = kwargs.get('selected_containers', []) # Use original name
        
        # Ensure we have non-null values
        if not selected_container_ids: # More pythonic check for empty list
            raise ValidationError({"detail": "No containers selected."})

        # --- Modification Start ---
        # 1. Fetch selected containers, ensuring they are NOT already billed
        containers = Conteneur.objects.filter(
            id__in=selected_container_ids, 
            billed=False # <-- Filter out billed containers
        ).select_related('article', 'article__mrn', 'article__mrn__regime', 'type_conteneur', 'nature_conteneur') # Keep select_related if needed

        # 2. Check if the count matches - if not, some selected containers were already billed
        if containers.count() != len(selected_container_ids):
            # Identify which requested IDs were not found (because they were billed)
            fetched_ids = set(containers.values_list('id', flat=True))
            # Convert selected_container_ids to set of ints if they are strings from GraphQL ID
            try:
                selected_ids_set = set(map(int, selected_container_ids))
            except (ValueError, TypeError):
                raise ValidationError({"detail": "Invalid container IDs provided."})
            
            billed_ids = selected_ids_set - fetched_ids 
            # Fetch matricules for a user-friendly error message (optional, adds a query)
            billed_numeros = list(Conteneur.objects.filter(id__in=list(billed_ids)).values_list('matricule', flat=True))
            raise ValidationError({
                "detail": f"Cannot generate proforma. The following containers are already billed: {', '.join(billed_numeros)}"
            })
        
        # 3. Check if *any* containers were found (even if counts match, maybe IDs were invalid)
        # This might be slightly redundant after the count check, but good for safety.
        if not containers.exists(): 
            raise ValidationError({
                "detail": "Selected containers not found (or possibly all were already billed)."
            })
        # --- Modification End ---

        # Convert date string to date object if it's a string
        if isinstance(date, str):
            try:
                date = datetime.strptime(date, "%Y-%m-%d").date()
            except ValueError:
                raise ValidationError({"detail": "Invalid date format. Use YYYY-MM-DD."})
        elif date is None:
            # Default to today if no date provided
            date = datetime.now().date()
        
        # Get the article from the first container (use the filtered list)
        first_container = containers.first() 
        if not first_container or not first_container.article:
            raise ValidationError({"detail": "Container has no associated article."})
        article = first_container.article

        tva_is_applicable = tva_applicable 

        if article.client.soumis_tva == False:
            tva_is_applicable = False

        groupage =  article.groupage
        # Create a new Proforma
        proforma = Proforma(
            article=article,
            client=article.client,
            date=date,
            tva_applicable= tva_is_applicable
        )
        proforma.save()  # This will generate a number via the save method
        
        with transaction.atomic():
            # Determine active bareme
            bareme = article.client.bareme if article.client.bareme else article.mrn.get_bareme()
            # Get the regime directly from the MRN
            regime = article.mrn.regime
            if not regime:
                raise ValidationError({"detail": "No regime found for the MRN."})
            
            # Step 1: Calculate storage duration for each container
            container_data = []
            for container in containers.select_related('article__mrn'):
                container_data.append(calculate_storage_days(container, regime, containers, date))
            
            # Split containers into groupage and non-groupage
            groupage_container_data = [data for data in container_data if data['is_groupage']]
            #non_groupage_container_data = [data for data in container_data if not data['is_groupage']]
            non_groupage_container_data = container_data
            groupage = any(data['is_groupage'] for data in container_data)
            print("IS GROUPAGE: ",groupage )
            # Process non-groupage containers as usual
            non_groupage_groups = []
            non_groupage_container_groups = {}
            if non_groupage_container_data:
                # Step 2: Group containers by type_conteneur and nature_conteneur
                non_groupage_container_groups = group_containers_by_type_and_nature(non_groupage_container_data, containers)
                
                # Step 3: Create Groupe and GroupeLigne for each group
                non_groupage_groups = create_container_groups(proforma, non_groupage_container_groups)
           
                # Step 4: Process group prestations
                for i, groupe in enumerate(non_groupage_groups):

                    # Make sure we're not exceeding the container_groups keys
                    if i < len(list(non_groupage_container_groups.keys())):
                        group_key = list(non_groupage_container_groups.keys())[i]
                        group_data = non_groupage_container_groups[group_key]
                        process_group_prestations(groupe, proforma, group_data, bareme,groupage)
                        process_group_prestations_occasionelles(groupe,proforma)
                        process_group_commandes(groupe, proforma, group_data, bareme,groupage)
            
          
            # Combine groups and container_groups for final processing
            #created_groups = non_groupage_groups + groupage_groups
            created_groups = non_groupage_groups
            container_groups = {**non_groupage_container_groups}

            if not Facture.objects.filter(article=article).exclude(status=StatusEnum.CANCELED.name).exists():
                
                # Step 5: Process article-level prestations using the combined container_groups
                process_article_prestations(proforma, bareme, container_groups)
            

            # Calculate and update totals
            # Aggregate HT, TVA for non-debours lines and TTC for debours lines
            total_ht = LigneProforma.objects.filter(proforma=proforma).aggregate(
                total=models.Sum('HT', filter=models.Q(is_debours=False))
            )['total'] or Decimal('0.00')
            
            total_debours = LigneProforma.objects.filter(proforma=proforma).aggregate(
                total=models.Sum('debours', filter=models.Q(is_debours=True))
            )['total'] or Decimal('0.00')
            
            proforma.ht = total_ht
            proforma.debours = total_debours
            
            # Let Proforma.save() calculate final TVA and TTC based on updated HT and Debours
            proforma.save()
            
            # Format and return the response
            # Pass total_ht (which is now correctly calculated excluding debours) 
            return format_proforma_response(proforma, created_groups, total_ht, container_groups)


    except ValidationError as e:
        # Re-raise ValidationError to be handled by REST Framework
        raise
    except Exception as e:
        # Log the error for debugging
        import traceback
        error_details = traceback.format_exc()
        print(f"Error in generate_proforma_action: {error_details}")
        # Raise a generic APIException for unexpected errors
        raise APIException({
            "detail": f"Error generating proforma: {str(e)}"
        })