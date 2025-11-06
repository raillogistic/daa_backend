import datetime
from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.exceptions import ValidationError, NotFound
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
from operation.models import Depotage, VisiteGroupage
from rest_framework.exceptions import APIException

def get_unite_groupage(sous_article,prestation):
    unite = 1 
    unite_label = None
    unite_groupage = prestation.rubrique.unite_groupage
    if unite_groupage == "volume" and hasattr(sous_article, 'volume') and sous_article.volume is not None:
        unite = sous_article.volume
        unite_label = "Volume"
    elif unite_groupage == "poids" and hasattr(sous_article, 'poids') and sous_article.poids is not None:
        unite = sous_article.poids
        unite_label = "Poids"
    elif unite_groupage == "surface" and hasattr(sous_article, 'surface') and sous_article.surface is not None:
        unite = sous_article.surface
        unite_label = "Surface"
    elif unite_groupage == "quantite" and hasattr(sous_article, 'quantite') and sous_article.quantite is not None:
        unite = sous_article.quantite
        unite_label = "Quantite"
    elif unite_groupage == "nombre_colis" and hasattr(sous_article, 'nombre_colis') and sous_article.nombre_colis is not None:
        unite = sous_article.nombre_colis
        unite_label = "NBR colis"

    return unite ,unite_label

def process_automatic_normal_prestation(proforma_groupage,bareme,days_in_storage):
    """Process a normal-type prestation for a sous-article."""

    sous_article = proforma_groupage.sous_article
 
    prestations = PrestationSousArticle.objects.filter(
        bareme=bareme,
        type="normal",
        nature_conteneur__isnull=True,
        rubrique__type = "Automatique"
    ) |  PrestationSousArticle.objects.filter(
        bareme=bareme,
        nature_conteneur=sous_article.nature_sous_article,
        type="normal", 
        rubrique__type = "Automatique"
    ) 

    for prestation in prestations:

        unite,unite_label = get_unite_groupage(sous_article, prestation)

        if prestation.rubrique.quantite == "Jour x unite":
            quantity = unite * days_in_storage 
        elif prestation.rubrique.quantite == "Jour":
            quantity = days_in_storage
        elif prestation.rubrique.quantite == "Unite":
            quantity = unite 
        else: 
            quantity = 1 

        ligne = LigneProformaGroupage.objects.create(
            proforma_groupage=proforma_groupage,
            rubrique=prestation.rubrique.designation,
            tarif=prestation.prix,
            quantite=quantity,
            is_debours=prestation.debours,
            direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None, 
            tva_applicable = proforma_groupage.tva_applicable, 
            rubrique_object =  prestation.rubrique
        )
        
def process_visite_normal_prestation(proforma_groupage,bareme,days_in_storage):
    """Process a normal-type prestation for a sous-article."""
    
    sous_article = proforma_groupage.sous_article
    visites = VisiteGroupage.objects.filter(sous_article=sous_article)
    if visites.exists():
        prestations = PrestationSousArticle.objects.filter(
            bareme=bareme,
            type="normal",
            nature_conteneur__isnull=True,
            rubrique__type = "Visite"
        ) | PrestationSousArticle.objects.filter(
            bareme=bareme,
            nature_conteneur=sous_article.nature_sous_article,
            type="normal", 
            rubrique__type = "Visite"
        )

        nombre_des_visite = visites.count()
        for prestation in prestations:

            unite,unite_label = get_unite_groupage(sous_article, prestation)

            if prestation.rubrique.quantite == "Jour x unite":
                quantity = unite * days_in_storage * nombre_des_visite
            elif prestation.rubrique.quantite == "Jour":
                quantity = days_in_storage * nombre_des_visite
            elif prestation.rubrique.quantite == "Unite":
                quantity = unite * nombre_des_visite
            else: 
                quantity = 1 

            ligne = LigneProformaGroupage.objects.create(
                proforma_groupage=proforma_groupage,
                rubrique=prestation.rubrique.designation,
                tarif=prestation.prix,
                quantite=quantity,
                is_debours=prestation.debours,
                direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None, 
                tva_applicable = proforma_groupage.tva_applicable, 
                rubrique_object =  prestation.rubrique
            )

def process_automatic_range_prestation(proforma_groupage,bareme, days_in_storage):   
    """Process a range-type prestation for a sous-article."""

    sous_article = proforma_groupage.sous_article

    prestations = PrestationSousArticle.objects.filter(
        bareme=bareme,
        type="range",
        nature_conteneur__isnull=True,
        rubrique__type = "Automatique"
    ) |  PrestationSousArticle.objects.filter(
        bareme=bareme,
        nature_conteneur=sous_article.nature_sous_article,
        type="range", 
        rubrique__type = "Automatique"
    ) 

    for prestation in prestations: 

        range_items = PrestationRangeItem.objects.filter(prestation=prestation).order_by('de')
        
        is_debours = prestation.debours
        unite_value,unite_label = get_unite_groupage(sous_article, prestation)

        quantity = 1 
        if prestation.rubrique.quantite == "Jour x unite":
            quantity = unite_value * days_in_storage 
        elif prestation.rubrique.quantite == "Jour":
            quantity = days_in_storage 
        elif prestation.rubrique.quantite == "Unite":
            quantity = unite_value 

        if prestation.range_type == "Pick":

            picked_range_item = PrestationRangeItem.objects.filter(prestation=prestation,de__lt=unite_value,a__gte=unite_value).first()
            if picked_range_item is None: 
                raise APIException("No range item found for prestation")
            ligne = LigneProformaGroupage.objects.create(
                proforma_groupage=proforma_groupage,
                rubrique=prestation.rubrique.designation,
                tarif=picked_range_item.prix,
                quantite=quantity,
                is_debours=prestation.debours,
                direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None,
                tva_applicable = proforma_groupage.tva_applicable, 
                rubrique_object =  prestation.rubrique
            )
            
            return ligne
        else:
            
            if prestation.range_application_type == "easy":
                
                ligne = None
                current_day = 1
                days_remaining = days_in_storage
                
                for range_item in range_items:
                    range_start = range_item.de
                    range_end = range_item.a if range_item.a is not None else float('inf')
                    
                    if current_day > days_in_storage:
                        break
                    
                    if range_start <= current_day and current_day <= range_end:
                        range_length = range_end - range_start + 1
                        current_position = current_day - range_start
                        days_in_range = min(range_length - current_position, days_remaining)
                        
                        if range_item.a is None:
                            days_in_range = days_remaining
                        
                        if days_in_range > 0:
                            if range_item.a is not None:
                                rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} a {range_item.a} JRS"
                            else:
                                rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} au dela"
                            
                            unit_price = range_item.prix
                            raw_quantity = Decimal(str(days_in_range))

                            quantity = 1 
                            if prestation.rubrique.quantite == "Jour x unite":
                                quantity = unite_value * days_in_range 
                            elif prestation.rubrique.quantite == "Jour":
                                quantity = days_in_range 
                            elif prestation.rubrique.quantite == "Unite":
                                quantity = unite_value 
        
                            ligne = LigneProformaGroupage.objects.create(
                                proforma_groupage=proforma_groupage,
                                rubrique=rubrique_text,
                                tarif=unit_price,
                                quantite=raw_quantity * quantity,
                                is_debours=is_debours,
                                direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None,
                                tva_applicable = proforma_groupage.tva_applicable, 
                                rubrique_object =  prestation.rubrique
                            )
                            
                            current_day += days_in_range
                            days_remaining -= days_in_range
                
                return ligne
            
            else:  # HARD mode
                applicable_range = None
                
                for range_item in range_items:
                    range_end = range_item.a if range_item.a is not None else float('inf')
                    if range_item.de <= days_in_storage <= range_end:
                        applicable_range = range_item
                        break
                
                if applicable_range:
         
                    rubrique_text = f"{prestation.rubrique.designation}"

                    
                    unit_price = applicable_range.prix
                    raw_quantity = Decimal(str(days_in_storage))

                    quantity = 1 
                    if prestation.rubrique.quantite == "Jour x unite":
                        quantity = unite_value * days_in_storage 
                    elif prestation.rubrique.quantite == "Jour":
                        quantity = days_in_storage 
                    elif prestation.rubrique.quantite == "Unite":
                        quantity = unite_value 

                    

                    
                    ligne = LigneProformaGroupage.objects.create(
                        proforma_groupage=proforma_groupage,
                        rubrique=rubrique_text,
                        tarif=unit_price,
                        quantite=quantity,
                        is_debours=is_debours,
                        direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None,
                        tva_applicable = proforma_groupage.tva_applicable, 
                        rubrique_object =  prestation.rubrique
                    )
                    
def process_visite_range_prestation(proforma_groupage,bareme, days_in_storage):   
    """Process a range-type prestation for a sous-article."""

    sous_article = proforma_groupage.sous_article

    sous_article = proforma_groupage.sous_article
    visites = VisiteGroupage.objects.filter(sous_article=sous_article)
    
    if visites.exists():
        prestations = PrestationSousArticle.objects.filter(
            bareme=bareme,
            type="range",
            nature_conteneur__isnull=True,
            rubrique__type = "Visite"
        ) | PrestationSousArticle.objects.filter(
            bareme=bareme,
            nature_conteneur=sous_article.nature_sous_article,
            type="range", 
            rubrique__type = "Visite"
        )

        nombre_des_visite = visites.count()
    else: 
        return None 

    for prestation in prestations: 

        range_items = PrestationRangeItem.objects.filter(prestation=prestation).order_by('de')
        
        is_debours = prestation.debours
        unite_value,unite_label = get_unite_groupage(sous_article, prestation)

        quantity = 1 
        if prestation.rubrique.quantite == "Jour x unite":
            quantity = unite_value * days_in_storage * nombre_des_visite
        elif prestation.rubrique.quantite == "Jour":
            quantity = days_in_storage * nombre_des_visite
        elif prestation.rubrique.quantite == "Unite":
            quantity = unite_value * nombre_des_visite

        if prestation.range_type == "Pick":

            picked_range_item = PrestationRangeItem.objects.filter(prestation=prestation,de__lt=unite_value,a__gte=unite_value).first()
            if picked_range_item is None: 
                raise APIException("No range item found for prestation")
            ligne = LigneProformaGroupage.objects.create(
                proforma_groupage=proforma_groupage,
                rubrique=prestation.rubrique.designation,
                tarif=picked_range_item.prix,
                quantite=quantity,
                is_debours=prestation.debours,
                direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None,
                tva_applicable = proforma_groupage.tva_applicable, 
                rubrique_object =  prestation.rubrique
            )
            
            return ligne
        else:
            
            if prestation.range_application_type == "easy":
                
                ligne = None
                current_day = 1
                days_remaining = days_in_storage
                
                for range_item in range_items:
                    range_start = range_item.de
                    range_end = range_item.a if range_item.a is not None else float('inf')
                    
                    if current_day > days_in_storage:
                        break
                    
                    if range_start <= current_day and current_day <= range_end:
                        range_length = range_end - range_start + 1
                        current_position = current_day - range_start
                        days_in_range = min(range_length - current_position, days_remaining)
                        
                        if range_item.a is None:
                            days_in_range = days_remaining
                        
                        if days_in_range > 0:
                            if range_item.a is not None:
                                rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} a {range_item.a} JRS"
                            else:
                                rubrique_text = f"{prestation.rubrique.designation} de {range_item.de} au dela"
                            
                            unit_price = range_item.prix

                            quantity = 1 
                            if prestation.rubrique.quantite == "Jour x unite":
                                quantity = unite_value * days_in_range * nombre_des_visite
                            elif prestation.rubrique.quantite == "Jour":
                                quantity = days_in_range * nombre_des_visite 
                            elif prestation.rubrique.quantite == "Unite":
                                quantity = unite_value * nombre_des_visite 
        
                            ligne = LigneProformaGroupage.objects.create(
                                proforma_groupage=proforma_groupage,
                                rubrique=rubrique_text,
                                tarif=unit_price,
                                quantite=quantity,
                                is_debours=is_debours,
                                direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None,
                                tva_applicable = proforma_groupage.tva_applicable, 
                                rubrique_object =  prestation.rubrique
                            )
                            
                            current_day += days_in_range
                            days_remaining -= days_in_range
                
                return ligne
            
            else:  # HARD mode
                applicable_range = None
                
                for range_item in range_items:
                    range_end = range_item.a if range_item.a is not None else float('inf')
                    if range_item.de <= days_in_storage <= range_end:
                        applicable_range = range_item
                        break
                
                if applicable_range:
                    if applicable_range.a is not None:
                        rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} a {applicable_range.a} JRS"
                    else:
                        rubrique_text = f"{prestation.rubrique.designation} de {applicable_range.de} au dela"
                    
                    unit_price = applicable_range.prix

                    quantity = 1 
                    if prestation.rubrique.quantite == "Jour x unite":
                        quantity = unite_value * days_in_storage * nombre_des_visite
                    elif prestation.rubrique.quantite == "Jour":
                        quantity = days_in_storage * nombre_des_visite
                    elif prestation.rubrique.quantite == "Unite":
                        quantity = unite_value * nombre_des_visite

                    

                    
                    ligne = LigneProformaGroupage.objects.create(
                        proforma_groupage=proforma_groupage,
                        rubrique=rubrique_text,
                        tarif=unit_price,
                        quantite=quantity,
                        is_debours=is_debours,
                        direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None,
                        tva_applicable = proforma_groupage.tva_applicable, 
                        rubrique_object =  prestation.rubrique
                    )

def process_occasional_prestations(sous_article, proforma_groupage):
    """Process occasional prestations specific to the sous-article."""
    occasional_prestations = PrestationOccasionelleGroupage.objects.filter(sous_article=sous_article)
    
    for prestation in occasional_prestations:
        rubrique_text = prestation.rubrique.designation
        unit_price = prestation.prix
        quantity = prestation.quantite
        is_debours = prestation.debours
        
        
        LigneProformaGroupage.objects.create(
            proforma_groupage=proforma_groupage,
            rubrique=rubrique_text,
            tarif=unit_price,
            quantite=quantity,
            is_debours=is_debours,
            direction=prestation.rubrique.direction if hasattr(prestation.rubrique, 'direction') else None, 
            tva_applicable = proforma_groupage.tva_applicable, 
            rubrique_object =  prestation.rubrique
        )
  
def calculate_totals(proforma_groupage):
    """Calculate and update the totals for the proforma_groupage."""
    from django.db.models import Sum, Q
    
    totals = LigneProformaGroupage.objects.filter(proforma_groupage=proforma_groupage).aggregate(
        sum_ht=Sum('HT', filter=Q(is_debours=False)),
        sum_tva=Sum('TVA'),
        sum_ttc=Sum('TTC', filter=Q(is_debours=False)),
        sum_debours=Sum('debours', filter=Q(is_debours=True))
    )
    
    proforma_groupage.ht = totals['sum_ht'] or Decimal('0.00')
    proforma_groupage.tva = totals['sum_tva'] or Decimal('0.00')
    debours_amount = totals['sum_debours'] or Decimal('0.00')
    proforma_groupage.debours = debours_amount
    non_debours_ttc = totals['sum_ttc'] or Decimal('0.00')
    proforma_groupage.ttc = non_debours_ttc + debours_amount
    
    proforma_groupage.save()

def generate_proforma_groupage_action(root, info, **kwargs):

    try: 
        # Extract and validate inputs
        date = kwargs.get('date')
        tva_applicable = kwargs.get('tva_applicable')
        sous_article_id = kwargs.get('sous_article')

        if not date or not sous_article_id:
            raise ValidationError("Missing required fields: date and sous_article")

        # Convert date to date object if it's a string
        if isinstance(date, str):
            try:
                date = datetime.datetime.strptime(date, '%Y-%m-%d').date()
            except ValueError:
                raise ValidationError("Invalid date format. Use YYYY-MM-DD.")

        # Get the sous_article
        try:
            sous_article = SousArticle.objects.get(pk=sous_article_id)
        except SousArticle.DoesNotExist:
            raise NotFound(f"SousArticle with ID {sous_article_id} not found")

        # Get the client from the sous_article
        client = sous_article.client
        if not client:
            raise ValidationError(f"SousArticle with ID {sous_article_id} has no associated client")

        # Find active bareme
        bareme = None
        conteneur = sous_article.conteneur

        if sous_article.bareme:
            bareme = sous_article.bareme

        if not bareme:
            raise ValidationError("No active bareme found")

        # Calculate days in storage based on depotage date
        days_in_storage = 0
        depotage_date = None

        try:
            if conteneur:
                depotage = Depotage.objects.get(conteneur=conteneur)
                if depotage and depotage.date_depotage:
                    depotage_date = depotage.date_depotage
                    if isinstance(depotage_date, datetime.datetime):
                        depotage_date = depotage_date.date()

                    if date >= depotage_date:
                        days_in_storage = (date - depotage_date).days + 1
        except Depotage.DoesNotExist:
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
                debours=Decimal('0.00'), 
                tva_applicable = tva_applicable 
            )


            # Process normal prestations - for all natures  
            nature = sous_article.nature_sous_article
            process_automatic_normal_prestation(proforma_groupage, bareme,days_in_storage)
            process_automatic_range_prestation( proforma_groupage, bareme, days_in_storage)
            process_visite_normal_prestation(proforma_groupage, bareme, days_in_storage)
            process_visite_range_prestation( proforma_groupage, bareme, days_in_storage)
         
            # Process occasional prestations
            process_occasional_prestations(sous_article, proforma_groupage)

            # Calculate and update totals
            calculate_totals(proforma_groupage)

            return proforma_groupage
        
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