from django.db import transaction
from django.utils import timezone
import graphene
from rest_framework.exceptions import APIException
from data.models import SousArticle
from billing.models import FactureGroupage, LigneFactureGroupage, LigneProformaGroupage, ProformaGroupage

def validate_proforma_groupage_action(instance, info, *args, **kwargs):
    """
    Action to validate a proforma and convert it to a facture.
    This creates a new facture based on the proforma data and clones all LigneProforma records to LigneFacture records.
    """
    try:
        proforma = instance
        # Check if proforma is already validated
        if proforma.status == "VALIDE":
            raise APIException({
            "detail": f"Proforma with ID {proforma_id} is already validated"
            })

        # Use a transaction to ensure all operations succeed or fail together
        with transaction.atomic():
            # Step 1: Create a new Facture based on the Proforma
            print("Before crearting the Facture.")
            facture = FactureGroupage.objects.create(
                proforma_groupage=proforma,  # Link back to the source proforma
                sous_article=proforma.sous_article,
                client=proforma.client,
                date=timezone.now().date(),
                # Any other fields that need to be copied
            )
            print(facture)
            print("After crearting the Facture.")
            # Step 2: Clone all Groupes and LigneProforma records to LigneFacture
            ligne_proformas = LigneProformaGroupage.objects.filter(proforma_groupage=proforma)

            for ligne in ligne_proformas:
                LigneFactureGroupage.objects.create(
                    facture_groupage=facture,
                    tva_applicable=ligne.tva_applicable,
                    rubrique=ligne.rubrique,
                    tarif=ligne.tarif,
                    quantite=ligne.quantite,
                    HT=ligne.HT,
                    TVA=ligne.TVA,
                    TTC=ligne.TTC,
                    debours=ligne.debours,
                    is_debours=ligne.is_debours,
                    date=timezone.now(),
                    direction=ligne.direction,
                )
      
            # Step 4: Update the 'billed' status for these containers
            if instance.sous_article:
                sous_article = SousArticle.objects.filter(id=instance.sous_article.id).update(billed = True)


            proforma.status = "VALIDE"
            proforma.save()
            ProformaGroupage.objects.filter(sous_article=proforma.sous_article).exclude(status="VALIDE").update(status="CANCELED")
            # Step 6: Return success response

            return facture

    except Exception as e:
        # Log the error for debugging
        raise APIException({
            "detail": f"Error validating proforma: {str(e)}"
        })
