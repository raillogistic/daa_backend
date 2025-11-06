from django.db import transaction
from django.utils import timezone
import graphene
from operation.models import Conteneur
from billing.models import Groupe, Proforma, GroupeLigne, LigneProforma, Facture, LigneFacture

# Input fields for validate_proforma action
validate_proforma_input_fields = {
    'proforma_id': graphene.ID(required=True, description="The ID of the proforma to validate"),
}

# Output fields for validate_proforma action
validate_proforma_output_fields = {
    'success': graphene.Boolean(description="Whether the action was successful"),
    'message': graphene.String(description="A message describing the result of the action"),
    'facture': graphene.String(description="The ID of the generated facture"),
}


def validate_proforma_action(parent, info, *args, **kwargs):
    """
    Action to validate a proforma and convert it to a facture.
    This creates a new facture based on the proforma data and clones all LigneProforma records to LigneFacture records.
    """
    try:
        # Extract the proforma_id from kwargs
        proforma_id = args
        if not proforma_id:
            return {
                'success': False,
                'message': "No proforma ID provided",
                'facture': None,
            }
        
        # Find the proforma
        try:
            proforma = Proforma.objects.get(pk=proforma_id)
        except Proforma.DoesNotExist:
            return {
                'success': False,
                'message': f"Proforma with ID {proforma_id} not found",
                'facture': None,
            }
        
        # Check if proforma is already validated
        if proforma.status == "VALIDE":
            return {
                'success': False,
                'message': f"Proforma with ID {proforma_id} is already validated",
                'facture': None,
            }
            
        # Use a transaction to ensure all operations succeed or fail together
        with transaction.atomic():
            # Step 1: Create a new Facture based on the Proforma
            facture = Facture.objects.create(
                proforma=proforma,  # Link back to the source proforma
                article=proforma.article,
                client=proforma.client,
                date=timezone.now(),
                ht=proforma.ht,
                tva=proforma.tva,
                ttc=proforma.ttc,
                debours=proforma.debours,
                # Any other fields that need to be copied
            )
            
            # Step 2: Clone all Groupes and LigneProforma records to LigneFacture
            ligne_proformas = LigneProforma.objects.filter(proforma=proforma)
            
            proforma_groupes = Groupe.objects.filter(proforma=proforma)

            for groupe in proforma_groupes: 
                groupe_lignes = LigneProforma.objects.filter(groupe=groupe)
                
                groupe_facture = Groupe.objects.create(
                    facture=facture,
                    type_conteneur=groupe.type_conteneur,
                    nature_conteneur=groupe.nature_conteneur,
                    conteneurs_count=groupe.conteneurs_count,
                    days_in_storage=groupe.days_in_storage
                )
 
                for groupe_ligne in GroupeLigne.objects.filter(groupe=groupe):
                    GroupeLigne.objects.create(
                        groupe=groupe_facture,
                        conteneur=groupe_ligne.conteneur
                    )
                
                if groupe_facture: 
                    for ligne in groupe_lignes:
                        LigneFacture.objects.create(
                            facture=facture,
                            groupe=groupe_facture,
                            rubrique=ligne.rubrique,
                            tarif=ligne.tarif,
                            quantite=ligne.quantite,
                            HT=ligne.HT,
                            TVA=ligne.TVA,
                            TTC=ligne.TTC,
                            debours=ligne.debours,
                            is_debours=ligne.is_debours,
                            date=timezone.now(),
                            tva_applicable=ligne.tva_applicable, 
                            direction=ligne.direction
                        )

            proforma_non_groupe_lignes = LigneProforma.objects.filter(proforma=proforma).exclude(groupe__isnull=False)
            
            for ligne in proforma_non_groupe_lignes:
                LigneFacture.objects.create(
                    facture=facture,
                    tva_applicable=ligne.tva_applicable,
                    groupe=None,
                    rubrique=ligne.rubrique,
                    tarif=ligne.tarif,
                    quantite=ligne.quantite,
                    HT=ligne.HT,
                    TVA=ligne.TVA,
                    TTC=ligne.TTC,
                    debours=ligne.debours,
                    is_debours=ligne.is_debours,
                    date=timezone.now(),
                    direction=ligne.direction
                )
                
            # for ligne in ligne_proformas:
            #     # Create a new LigneFacture for each LigneProforma
            #     LigneFacture.objects.create(
            #         facture=facture,
            #         groupe=ligne.groupe,  # Copy the group reference if any
            #         rubrique=ligne.rubrique,
            #         tarif=ligne.tarif,
            #         quantite=ligne.quantite,
            #         HT=ligne.HT,
            #         TVA=ligne.TVA,
            #         TTC=ligne.TTC,
            #         debours=ligne.debours,
            #         is_debours=ligne.is_debours,
            #         date=timezone.now(),
            #         # Any other fields that need to be copied
            #     )
            
            # Step 3: Get all unique container IDs associated with this proforma
            # Need to query through GroupeLigne which links Groupe (Proforma) and Conteneur
            container_ids = GroupeLigne.objects.filter(
                groupe__proforma=proforma
            ).values_list('conteneur_id', flat=True).distinct()
            
            # Step 4: Update the 'billed' status for these containers
            if container_ids:
                # Use the imported Conteneur model (from operation.models based on user's last edits)
                updated_count = Conteneur.objects.filter(id__in=list(container_ids)).update(billed=True,date_laivrison=proforma.date)
                # Optional: Add logging if helpful for debugging
                # print(f"Marked {updated_count} containers as billed for proforma {proforma_id}.") 
            # Step 5: Mark the Proforma as validated
            proforma.status = "VALIDE"
            proforma.save()
            Proforma.objects.filter(article=proforma.article).exclude(status="VALIDE").update(status="CANCELED")
            # Step 6: Return success response
            return {
                'success': True,
                'message': f"Proforma successfully validated. Facture {facture.numero} created.",
                'facture': str(facture.id),
            }
    except Exception as e:
        # Log the error for debugging
        print(f"Error validating proforma: {str(e)}")
        return {
            'success': False,
            'message': f"Error validating proforma: {str(e)}",
            'facture': "",
        }
