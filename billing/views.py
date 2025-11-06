import re
from statistics import quantiles
from typing import override
from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from billing.actions.validate_proforma_groupage import validate_proforma_groupage_action
from bareme.models import Rubrique
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_flex_fields.views import FlexFieldsMixin
from rest_flex_fields import is_expanded
from operation.models import BonSortieItem, PvReceptionItem
from src.cache_utils import cacheable_viewset
from data.models import CompanySettings,Conteneur 
from .models import *
from .serializers import *
from .filters import *
from billing.actions.generate_proforma_groupage_action import generate_proforma_groupage_action
from billing.actions.generate_proforma import generate_proforma_action
from billing.actions.validate_proforma import validate_proforma_action
from src.utils import getCompanyLogoUrl, render_to_pdf_rest
from num2words import num2words
from data.serializers import ConteneurSerializer 
from io import BytesIO
from .actions.proforma_pdf import proforma_print_pdf_action 
# Base model viewsets
from src.common_logic import generate_pdf_from_template 


class ProformaBaseViewSet(viewsets.ModelViewSet):
    queryset = ProformaBase.objects.all()
    serializer_class = ProformaBaseSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = ProformaBaseFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero', 'client__raison_sociale']
    ordering_fields = ['numero', 'date', 'client__raison_sociale', 'ht', 'ttc']
    ordering = ['-date']
    
    def get_queryset(self):
        queryset = ProformaBase.objects.all()
        if is_expanded(self.request, 'client'):
            queryset = queryset.select_related('client')
        return queryset

  
class FactureBaseViewSet(viewsets.ModelViewSet):
    queryset = FactureBase.objects.all()
    serializer_class = FactureBaseSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = FactureBaseFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero', 'client__raison_sociale', 'status']
    ordering_fields = ['numero', 'date', 'client__raison_sociale', 'ht', 'ttc', 'status']
    ordering = ['-date']
    
    def get_queryset(self):
        queryset = FactureBase.objects.all()
        if is_expanded(self.request, 'client'):
            queryset = queryset.select_related('client')
        return queryset


class ProformaViewSet(viewsets.ModelViewSet):
    """
    API endpoint for Proforma model
    """
    queryset = Proforma.objects.all()
    serializer_class = ProformaSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = ProformaFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero', 'client__raison_sociale', 'article__numero']
    ordering_fields = ['id','numero', 'date', 'client__raison_sociale', 'ht', 'ttc']
    ordering = ['-id']

    
    def get_queryset(self):
        queryset = Proforma.objects.all()
        if is_expanded(self.request, 'client'):
            queryset = queryset.select_related('client')
        if is_expanded(self.request, 'article'):
            queryset = queryset.select_related('article')
        if is_expanded(self.request, 'lignes'):
            queryset = queryset.prefetch_related('lignes')
        return queryset
        
    @action(detail=True, methods=['get', 'post'], url_path='generate_pdf')
    def generate_pdf(self, request, pk=None):
        """
        Generate PDF for a Proforma.
        """
        try:
            instance = self.get_object()
            
            # Always set response type to file (PDF) unless explicitly requested as JSON
            response_type = request.query_params.get('response_type', 'file')
            
            # Call the action with appropriate parameters
            kwargs = dict(request.data) if request.data else {}
            kwargs['response_type'] = 'file'  # Always force PDF response
            
            # Call the action function and let it handle the response format
            result = proforma_print_pdf_action(None, None, instance.id, **kwargs)
            
            # For JSON responses, we need to remove non-serializable fields
            if response_type == 'json' and isinstance(result, dict) and 'instance' in result:
                result.pop('instance')
                return Response(result)
            
            # For file responses, proforma_print_pdf_action already returns HttpResponse
            return result
                
        except Proforma.DoesNotExist:
            return Response({"error": "Proforma not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['POST'], url_path='generate-proforma')
    def generate_proforma(self, request):
        """
        Generate a Proforma with the specified settings.
        """
        result = generate_proforma_action(None, None, **request.data)
        
        # Remove non-serializable fields from the response
        if 'proforma' in result and hasattr(result['proforma'], '_meta'):
            result['proforma_id'] = result['proforma'].id
            result.pop('proforma')
            
        return Response(result)
    
    @action(detail=True, methods=['post'], url_path='validate-proforma')
    def validate_proforma(self, request, pk=None):
        """
        Validate a Proforma and convert it to a Facture.
        """
        instance = self.get_object()

        if instance.status == "VALIDE": 
            return Response(data={
                'success': False,
                'message': "Cette proforma est déjà validée.",
            }, status=status.HTTP_406_NOT_ACCEPTABLE)
        else: 
            #check already billed containers 
            related_containers =  Conteneur.objects.filter(groupeligne__groupe__proforma_id=instance.id,billed=True).distinct()
            
            if related_containers.exists():
                return Response(data={
                    'success': False,
                    'message': "Cette proforma contient des conteneurs déjà facturés.",
                }, status=status.HTTP_406_NOT_ACCEPTABLE)

            result = validate_proforma_action(None, None, instance.id, **request.data)
            
            # Remove non-serializable fields from the response
            if 'proforma' in result and hasattr(result['proforma'], '_meta'):
                result['proforma_id'] = result['proforma'].id
                result.pop('proforma')
            if 'facture' in result and hasattr(result['facture'], '_meta'):
                result['facture_id'] = result['facture'].id
                result.pop('facture')
                
            return Response(result)

  
class ProformaGroupageViewSet(viewsets.ModelViewSet):
    """
    API endpoint for ProformaGroupage model
    """
    queryset = ProformaGroupage.objects.all()
    serializer_class = ProformaGroupageSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = ProformaGroupageFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero', 'client__raison_sociale', 'sous_article__numero']
    ordering_fields = ['numero', 'date', 'client__raison_sociale', 'ht', 'ttc']
    ordering = ['-numero']
    
    
    def get_queryset(self):
        queryset = ProformaGroupage.objects.all()
        if is_expanded(self.request, 'client'):
            queryset = queryset.select_related('client')
        if is_expanded(self.request, 'sous_article'):
            queryset = queryset.select_related('sous_article')
        if is_expanded(self.request, 'lignes'):
            queryset = queryset.prefetch_related('lignes')
        return queryset
    
    @action(detail=True, methods=['get', 'post'], url_path='generate_pdf')
    def generate_pdf(self, request, pk=None):
        """
        Generate PDF for a ProformaGroupage.
        """
        try:

            import datetime
            
            instance = self.get_object()
            

            date_depotage = instance.sous_article.date_depotage
            days_in_storage = 0

            if date_depotage:

                if isinstance(date_depotage, datetime.datetime):
                    date_depotage = date_depotage.date()

                if instance.date >= date_depotage:
                    days_in_storage = (instance.date - date_depotage).days + 1
                
            # Call the action with appropriate parameters
            kwargs = dict(request.data) if request.data else {}
            kwargs['response_type'] = 'file'  # Always force PDF response
            
            # Use render_to_pdf_rest to generate PDF and return HttpResponse
            context = {
                "proforma": instance,
                "days_in_storage": days_in_storage,
                "non_debours_lignes": instance.lignes.filter(is_debours=False),
                "debours_lignes": instance.lignes.filter(is_debours=True),
                "company": CompanySettings.get_company_details(),
                "logo_url": getCompanyLogoUrl(),
                "total_lettre": decimalToText(instance.ttc).replace("Dinar", "Dinar(s)") 
            }
            

            # Generate PDF file
            pdf = render_to_pdf_rest('proformaGroupage.html', context)
            
            if pdf:
                # Create response with correct headers for download
                response = HttpResponse(pdf, content_type='application/pdf')
                filename = f"PROFORMA_GROUPAGE_{instance.numero}.pdf"
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
            
            return Response({"error": "Error generating PDF"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except ProformaGroupage.DoesNotExist:
            return Response({"error": "ProformaGroupage not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['POST'], url_path='generate-proforma')
    def generate_proforma(self, request, pk=None):
        """
        Generate a Proforma with the specified settings.
        """
        result = generate_proforma_groupage_action(None, None, **request.data)
        
        data = self.get_serializer(result).data

        return Response(data, status=status.HTTP_200_OK)


    @action(detail=True, methods=['post'], url_path='validate-proforma')
    def validate_proforma(self, request, pk=None):
        """
        Validate a Proforma and convert it to a Facture.
        """
        instance = self.get_object()
        print(instance.status)
        if instance.status == ProformaStatusEnum.VALIDE.name: 
            return Response(data={
                'success': False,
                'message': "Cette proforma est déjà validée.",
            }, status=status.HTTP_406_NOT_ACCEPTABLE)
        else: 
            #check already billed containers 
          
            
            if instance.sous_article.billed:
                return Response(data={
                    'success': False,
                    'message': "Cet sous article est déjà facturés.",
                }, status=status.HTTP_406_NOT_ACCEPTABLE)

            result = validate_proforma_groupage_action(instance, None, instance.id, **request.data)
            
            serializer = self.get_serializer(result)
            return Response(serializer.data)

class FactureViewSet(viewsets.ModelViewSet):
    """
    API endpoint for Facture model
    """
    queryset = Facture.objects.all() 
    serializer_class = FactureSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = FactureFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero', 'client__raison_sociale', 'article__numero', 'status']
    ordering_fields = ['numero', 'date', 'client__raison_sociale', 'ht', 'ttc', 'status']
    ordering = ['-id']
    
    def get_queryset(self):
        queryset = self.queryset
        if is_expanded(self.request, 'client'):
            queryset = queryset.select_related('client')
        if is_expanded(self.request, 'article'):
            queryset = queryset.select_related('article')
        if is_expanded(self.request, 'proforma'):
            queryset = queryset.select_related('proforma')
        if is_expanded(self.request, 'lignes'):
            queryset = queryset.prefetch_related('lignes')
        if is_expanded(self.request, 'paiements'):
            queryset = queryset.prefetch_related('paiements')
        return queryset

    @action(detail=True, methods=['get', 'post'], url_path='cancel')
    def cancel(self, request, pk=None):
        try:
            # Get the invoice
            instance = self.get_object()
            instance.status = "CANCELED"
            instance.save()

            
            for paiement in PaiementFacture.objects.filter(facture=instance): 
                paiement.cancel()

            related_containers = Conteneur.objects.filter(groupeligne__groupe__proforma_id=instance.proforma.id).distinct()

            for container in related_containers:
                container.billed = False
                container.date_laivrison = None
                container.save()

            # Reset proforma status
            instance.proforma.status = ProformaStatusEnum.NOT_VALIDE.name
            instance.proforma.save() 


            return Response({"message":"Facture annulée avec succès."}, status=status.HTTP_200_OK)

        except Facture.DoesNotExist:
            return Response({"message":"Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({"error": f"Impossible d’annuler la facture, une erreur s’est produite: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get', 'post'], url_path='validate')
    def validate(self, request, pk=None):

        try:
            # Get the invoice
            instance = self.get_object()
            instance.validate = True
            instance.save()


            return Response({"message":"Facture validée avec succès."}, status=status.HTTP_200_OK)

        except Facture.DoesNotExist:
            return Response({"message":"Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({"error": f"Impossible de valider la facture, une erreur s’est produite: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get', 'post'], url_path='generate_pdf')
    def generate_pdf(self, request, pk=None):

        try:
            # Get the invoice with all its related data
            facture = Facture.objects.get(pk=pk)
            proforma = facture.proforma
            
            # Get company settings (use the first record as specified)
            company = CompanySettings.objects.first()
            
            # Get logo for PDF rendering as data URI
            
            # Calculate total in words
            total_lettre = num2words(float(facture.ttc), lang='fr') + " dinars"
            
            # Get all payment records for this invoice
            paiements = PaiementFacture.objects.filter(facture=facture).order_by('date')
            
            # Get all invoice lines
            lignes_prestations_article = LigneFacture.objects.filter(
                facture=facture, 
                groupe__isnull=True
            ).order_by('id')
            
            # Get all groups
            groups = Groupe.objects.filter(facture=facture).order_by('type_conteneur__designation')
            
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
                'total_lettre': total_lettre,
                'paiements': paiements,
                'lignes_prestations_article': lignes_prestations_article,
                'groups': groups,
                'groups_lignes': groups_lignes,
                'non_debours_lignes': non_debours_lignes,
                'debours_lignes': debours_lignes,
                'tcs': tcs,
                'logo_url': getCompanyLogoUrl(),    
                'ht_before_remise': ht_before_remise,
                # 'date_entree': date_entree, # Remove or keep old one if needed elsewhere?
                'calculated_date_entree': calculated_date_entree, # <-- Add new
                'facture_paid': facture_paid
            }
            
            # Generate PDF using the utility function
            pdf_content = render_to_pdf_rest('facture.html', context)

            # Return success response with PDF data
            response = HttpResponse(pdf_content, content_type='application/pdf')
            filename = f"FACTURE_{facture.numero}.pdf"
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response

        except Facture.DoesNotExist:
            return Response({"error": f"Facture with ID {pk} not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": f"Error generating PDF: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    @action(detail=True, methods=['get', 'post'], url_path='not_delivered_containers')
    def not_delivered_containers(self, request, pk=None):
        try:
            # Get the invoice
            instance = self.get_object()

            containers = Conteneur.objects.filter(groupeligne__groupe__proforma_id=instance.proforma.id).exclude(id__in=BonSortieItem.objects.filter(bon_sortie__facture=instance).values_list("conteneur_id", flat=True))

            serialized_data = ConteneurSerializer(containers, many=True).data
            return Response({"data":serialized_data}, status=status.HTTP_200_OK)

        except Facture.DoesNotExist:
            return Response({"message":"Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({"error": f"Impossible de recuperer les conteneurs: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'])
    def etat_de_case(self, request):
        try:
            date1 = request.data.get('depuis')
            date2 = request.data.get('jusqua')
            numero = request.data.get('numero')
            
            # Handle date order
            if date1 > date2:
                jusqua = date1
                depuis = date2
            else:
                jusqua = date2
                depuis = date1

            # Query both types of factures
            factures = FactureBase.objects.filter(
                date__gte=depuis,
                date__lte=jusqua, 
            ).exclude(status__exact="CANCELED").order_by('polymorphic_ctype')
 
            # Prepare results with payments
            results = []
            for facture in factures:

                if hasattr(facture, 'paiements') and facture.paiements.all().count() > 0:
                    results.append({
                        "facture": facture,
                        "paiamants": facture.paiements.all()
                    })

            # Prepare context
            context = {
                "date1": date1,
                "date2": date2,
                "numero": numero,
                "results": results,
                "logo_url": getCompanyLogoUrl()
            }

            # Generate PDF
            pdf = render_to_pdf_rest('etat_de_case.html', context)
            if pdf:
                response = HttpResponse(pdf, content_type='application/pdf')
                filename = f"ETAT_DE_CASE_{depuis}_{jusqua}.pdf"
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response

            return Response({"error": "Error generating PDF"}, status=500)
        except Exception as e:
            return Response(
                {"error": f"Error generating etat de case: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


    @action(detail=False, methods=['post'])
    def generate_batch_pdf(self, request):
        try:

            import zipfile

            facture_ids = request.data.get('facture_ids', [])
            if not facture_ids:
                return Response({'detail': 'No facture IDs provided.'}, status=status.HTTP_400_BAD_REQUEST)

            # Create a BytesIO buffer to store the zip file
            zip_buffer = BytesIO()
            
            # Create the zip file
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for facture_id in facture_ids:
                    try:
                        
                        facture = Facture.objects.get(id=facture_id)
                        proforma = facture.proforma
                        
                        # Get company settings (use the first record as specified)
                        company = CompanySettings.objects.first()
                        
                        # Get logo for PDF rendering as data URI
                        
                        # Calculate total in words
                        total_lettre = num2words(float(facture.ttc), lang='fr') + " dinars"
                        
                        # Get all payment records for this invoice
                        paiements = PaiementFacture.objects.filter(facture=facture).order_by('date')
                        
                        # Get all invoice lines
                        lignes_prestations_article = LigneFacture.objects.filter(
                            facture=facture, 
                            groupe__isnull=True
                        ).order_by('id')
                        
                        # Get all groups
                        groups = Groupe.objects.filter(facture=facture).order_by('type_conteneur__designation')
                        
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
                        
                        # Context for the template
                        context = {
                            'facture': facture,
                            'proforma': proforma,
                            'company': company,
                            'total_lettre': total_lettre,
                            'paiements': paiements,
                            'lignes_prestations_article': lignes_prestations_article,
                            'groups': groups,
                            'groups_lignes': groups_lignes,
                            'non_debours_lignes': non_debours_lignes,
                            'debours_lignes': debours_lignes,
                            'tcs': tcs,
                            'logo_url': getCompanyLogoUrl(),    
                            'ht_before_remise': ht_before_remise,
                            # 'date_entree': date_entree, # Remove or keep old one if needed elsewhere?
                            'calculated_date_entree': calculated_date_entree, # <-- Add new
                            'facture_paid': facture_paid
                        }
                        
                        # Generate PDF using the utility function
                        pdf = render_to_pdf_rest('facture.html', context)                        
                        
                        if pdf:
                            # Add PDF to zip file with a unique name
                            filename = f"FACTURE_{Facture.objects.get(id=facture_id).numero}.pdf"
                            zip_file.writestr(filename, pdf)
                    except Exception as e:
                        # Log the error but continue processing other factures
                        print(f"Error processing facture {facture_id}: {str(e)}")
                        continue

            # Prepare the response
            zip_buffer.seek(0)
            response = HttpResponse(zip_buffer.getvalue(), content_type='application/zip')
            response['Content-Disposition'] = 'attachment; filename="factures.zip"'
            
            return response

        except Exception as e:
            return Response({'detail': f'Error generating batch PDF: {str(e)}'}, 
                          status=status.HTTP_500_INTERNAL_SERVER_ERROR)



    @action(detail=False, methods=['post'])
    def generate_merged_pdf(self, request):
        try:
            facture_ids = request.data.get('facture_ids', [])
            if not facture_ids:
                return Response({'detail': 'No facture IDs provided.'}, status=status.HTTP_400_BAD_REQUEST)

            # Create a BytesIO buffer to store the merged PDF
            merged_pdf_buffer = BytesIO()
            
            from PyPDF2 import PdfMerger
            merger = PdfMerger()

            for facture_id in facture_ids:
                try:
                    facture = Facture.objects.get(id=facture_id)
                    proforma = facture.proforma
                    
                    # Get company settings (use the first record as specified)
                    company = CompanySettings.objects.first()
                    
                    # Get logo for PDF rendering as data URI
                    
                    # Calculate total in words
                    total_lettre = num2words(float(facture.ttc), lang='fr') + " dinars"
                    
                    # Get all payment records for this invoice
                    paiements = PaiementFacture.objects.filter(facture=facture).order_by('date')
                    
                    # Get all invoice lines
                    lignes_prestations_article = LigneFacture.objects.filter(
                        facture=facture, 
                        groupe__isnull=True
                    ).order_by('id')
                    
                    # Get all groups
                    groups = Groupe.objects.filter(facture=facture).order_by('type_conteneur__designation')
                    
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
                    
                    # Context for the template
                    context = {
                        'facture': facture,
                        'proforma': proforma,
                        'company': company,
                        'total_lettre': total_lettre,
                        'paiements': paiements,
                        'lignes_prestations_article': lignes_prestations_article,
                        'groups': groups,
                        'groups_lignes': groups_lignes,
                        'non_debours_lignes': non_debours_lignes,
                        'debours_lignes': debours_lignes,
                        'tcs': tcs,
                        'logo_url': getCompanyLogoUrl(),    
                        'ht_before_remise': ht_before_remise,
                        # 'date_entree': date_entree, # Remove or keep old one if needed elsewhere?
                        'calculated_date_entree': calculated_date_entree, # <-- Add new
                        'facture_paid': facture_paid
                    }
                    
                    # Generate PDF using the utility function
                    pdf = render_to_pdf_rest('facture.html', context)     
                    if pdf:
                        # Create a BytesIO object from the PDF content
                        pdf_buffer = BytesIO(pdf)
                        merger.append(pdf_buffer)
                except Exception as e:
                    print(f"Error processing facture {facture_id}: {str(e)}")
                    continue

            # Write the merged PDF to the buffer
            merger.write(merged_pdf_buffer)
            merger.close()
            
            # Create response with the merged PDF
            merged_pdf_buffer.seek(0)
            response = HttpResponse(merged_pdf_buffer.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; filename="merged_factures.pdf"'
            return response

        except Exception as e:
            return Response({'detail': f'Error generating merged PDF: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class FactureComplementaireViewSet(viewsets.ModelViewSet):
    queryset = FactureComplementaire.objects.all()
    serializer_class = FactureComplementaireSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = FactureComplementaireFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero', 'client__raison_sociale', 'status']
    ordering_fields = ['numero', 'date', 'client__raison_sociale', 'ht', 'ttc', 'status']
    ordering = ['-date']



    def get_queryset(self):
        queryset = self.queryset
        if is_expanded(self.request, 'client'):
            queryset = queryset.select_related('client')
        if is_expanded(self.request, 'source_facture_complementaire'):
            queryset = queryset.select_related('source_facture_complementaire')
        if is_expanded(self.request, 'lignes'):
            queryset = queryset.prefetch_related('lignes')
        if is_expanded(self.request, 'paiements'):
            queryset = queryset.prefetch_related('paiements')
        return queryset   


    @action(detail=True, methods=['get'], url_path='generate_pdf')
    def generate_pdf(self, request, pk=None):

        try:
            facture = FactureComplementaire.objects.get(id=pk)
            
            print( CompanySettings.get_company_details())
            context = {
                "facture" : facture,
                "non_debours_lignes": facture.lignes.filter(is_debours=False),
                "debours_lignes": facture.lignes.filter(is_debours=True),
                "total_lettre" : facture.get_total_lettre(), 
                "paiements" : facture.paiements.filter(canceled=False),
                "company": CompanySettings.get_company_details(),
                "logo_url": getCompanyLogoUrl()
                } 
            pdf = render_to_pdf_rest('factureComplementaire.html', context)

            if pdf:
                # Create response with correct headers to allow download in frontend
                response = HttpResponse(pdf, content_type='application/pdf')
                filename = f"FACTURECOMPLEMENTAIRE_{context['facture'].numero}.pdf"
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
            return Response({"error": "Error generating PDF"}, status=500)

        except FactureComplementaire.DoesNotExist:
            return Response({"error": "Facture not found"}, status=404)
        except Exception as e:
            return Response({"error": str(e)}, status=500)

    @action(detail=True, methods=['get', 'post'], url_path='cancel')
    def cancel(self, request, pk=None):
        try:
            # Get the invoice
            instance = self.get_object()
            instance.status = "CANCELED"
            instance.save()

            
            for paiement in PaiementFactureComplementaire.objects.filter(facture_complementaire=instance): 
                paiement.cancel()


            return Response({"message":"Facture annulée avec succès."}, status=status.HTTP_200_OK)

        except FactureComplementaire.DoesNotExist:
            return Response({"message":"Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({"error": f"Impossible d’annuler la facture, une erreur s’est produite: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class FactureAvoireViewSet(viewsets.ModelViewSet):
    queryset = FactureAvoire.objects.all()
    serializer_class = FactureAvoireSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = FactureAvoireFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero', 'client__raison_sociale', 'status']
    ordering_fields = ['numero', 'date', 'client__raison_sociale', 'ht', 'ttc', 'status']
    ordering = ['-date']

    def get_queryset(self):
        queryset = self.queryset
        if is_expanded(self.request, 'client'):
            queryset = queryset.select_related('client')
        if is_expanded(self.request, 'source'):
            queryset = queryset.select_related('source')
        if is_expanded(self.request, 'lignes'):
            queryset = queryset.prefetch_related('lignes')

        return queryset   

    def perform_create(self, serializer):
        # Save the FactureAvoire instance
        facture_avoire = serializer.save()

        # Clone lignes from the source Facture
        lignes = facture_avoire.source.lignes.all()


        for ligne in lignes:
            LigneFactureAvoire.objects.create(
                rubrique=ligne.rubrique,
                tarif=ligne.tarif,
                quantite=ligne.quantite,
                HT=ligne.HT,
                tva_applicable=ligne.tva_applicable,
                rubrique_object=ligne.rubrique_object,
                direction=ligne.direction,
                is_debours=ligne.is_debours,
                debours=ligne.debours,
                date=ligne.date,
                facture_avoire=facture_avoire
            )

    @action(detail=True, methods=['get'], url_path='generate_pdf')
    def generate_pdf(self, request, pk=None):

        try:
            facture = FactureAvoire.objects.get(id=pk)
            
            print( CompanySettings.get_company_details())
            context = {
                "facture" : facture,
                "non_debours_lignes": facture.lignes.filter(is_debours=False),
                "debours_lignes": facture.lignes.filter(is_debours=True),
                "total_lettre" : facture.get_total_lettre(), 
                "company": CompanySettings.get_company_details(),
                "logo_url": getCompanyLogoUrl()
                } 
            pdf = render_to_pdf_rest('factureAvoire.html', context)

            if pdf:
                # Create response with correct headers to allow download in frontend
                response = HttpResponse(pdf, content_type='application/pdf')
                filename = f"FACTUREAVOIRE_{context['facture'].numero}.pdf"
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
            return Response({"error": "Error generating PDF"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        except FactureAvoire.DoesNotExist:
            return Response({"error": "Facture not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get', 'post'], url_path='cancel')
    def cancel(self, request, pk=None):
        try:
            # Get the invoice
            instance = self.get_object()
            instance.status = "CANCELED"
            instance.save()

            return Response({"message":"Facture annulée avec succès."}, status=status.HTTP_200_OK)

        except FactureAvoire.DoesNotExist:
            return Response({"message":"Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({"error": f"Impossible d’annuler la facture, une erreur s’est produite: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class FactureGroupageViewSet(viewsets.ModelViewSet):
    queryset = FactureGroupage.objects.all()
    serializer_class = FactureGroupageSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = FactureGroupageFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero', 'client__raison_sociale', 'status']
    ordering_fields = ['numero', 'date', 'client__raison_sociale', 'ht', 'ttc', 'status']
    ordering = ['-numero']


    @action(detail=True, methods=['get', 'post'], url_path='cancel')
    def cancel(self, request, pk=None):
        try:
            # Get the invoice
            instance = self.get_object()
            instance.status = "CANCELED"
            instance.save()

            
            for paiement in PaiementFactureGroupage.objects.filter(facture_groupage=instance): 
                paiement.cancel()


            instance.sous_article.billed = False
            instance.sous_article.save()

            # Reset proforma status
            instance.proforma_groupage.status = ProformaStatusEnum.NOT_VALIDE.name
            instance.proforma_groupage.save() 


            return Response({"message":"Facture annulée avec succès."}, status=status.HTTP_200_OK)

        except Facture.DoesNotExist:
            return Response({"message":"Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({"error": f"Impossible d’annuler la facture, une erreur s’est produite: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get', 'post'], url_path='validate')
    def validate(self, request, pk=None):

        try:
            # Get the invoice
            instance = self.get_object()
            instance.validate = True
            instance.save()


            return Response({"message":"Facture validée avec succès."}, status=status.HTTP_200_OK)

        except Facture.DoesNotExist:
            return Response({"message":"Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({"error": f"Impossible de valider la facture, une erreur s’est produite: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get', 'post'], url_path='generate_pdf')
    def generate_pdf(self, request, pk=None):

        try:

            import datetime

            # Get the invoice with all its related data
            facture = FactureGroupage.objects.get(pk=pk)
            proforma = facture.proforma_groupage
            
            # Get company settings (use the first record as specified)
            company = CompanySettings.objects.first()
            
            # Calculate total in words
            total_lettre = num2words(float(facture.ttc), lang='fr') + " dinars"
            
            # Get all payment records for this invoice
            paiements = PaiementFactureGroupage.objects.filter(facture_groupage=facture).order_by('date')
            
            # Get all invoice lines related to groups
            all_lignes_prestations = LigneFactureGroupage.objects.filter(
                facture_groupage=facture, 
            )
            # Assuming 'is_debours' is a boolean field on the related Rubrique model (or LigneFacture itself)
            non_debours_lignes = all_lignes_prestations.filter(is_debours=False)

            debours_lignes = all_lignes_prestations.filter(is_debours=True)


            # Calculate HT before remise if remise exists
            ht_before_remise = facture.ht
            if facture.remise and facture.remise > 0:
                ht_before_remise = facture.ht + facture.remise
                

            # Check if invoice is paid
            facture_paid = (facture.status == 'PAID')

            date_depotage = facture.sous_article.date_depotage
            days_in_storage = 0

            if date_depotage:
                if isinstance(date_depotage, datetime.datetime):
                    date_depotage = date_depotage.date()

                if facture.date >= date_depotage:
                    days_in_storage = (facture.proforma_groupage.date - date_depotage).days + 1         

            # Context for the template
            context = {
                'facture': facture,
                'proforma': proforma,
                'company': company,
                "logo_url": getCompanyLogoUrl(),
                'total_lettre': total_lettre,
                'paiements': paiements,
                'non_debours_lignes': non_debours_lignes,
                'debours_lignes': debours_lignes,
                'ht_before_remise': ht_before_remise,
                'facture_paid': facture_paid,
                'days_in_storage': days_in_storage
            }
            
            # Generate PDF using the utility function
            pdf_content = render_to_pdf_rest('factureGroupage.html', context)

            # Return success response with PDF data
            response = HttpResponse(pdf_content, content_type='application/pdf')
            filename = f"FACTURE_{facture.numero}.pdf"
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response

        except FactureGroupage.DoesNotExist:
            return Response({"error": f"Facture with ID {pk} not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": f"Error generating PDF: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'])
    def generate_batch_pdf(self, request):
        try:

            import zipfile

            facture_ids = request.data.get('facture_ids', [])
            if not facture_ids:
                return Response({'detail': 'No facture IDs provided.'}, status=status.HTTP_400_BAD_REQUEST)

            # Create a BytesIO buffer to store the zip file
            zip_buffer = BytesIO()
            
            # Create the zip file
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for facture_id in facture_ids:
                    try:
                        import datetime
                        facture = FactureGroupage.objects.get(pk=facture_id)
                        proforma = facture.proforma_groupage
                        
                        # Get company settings (use the first record as specified)
                        company = CompanySettings.objects.first()
                        
                        # Get logo for PDF rendering as data URI
                        
                        # Calculate total in words
                        total_lettre = num2words(float(facture.ttc), lang='fr') + " dinars"
                        
                        # Get all payment records for this invoice
                        paiements = PaiementFactureGroupage.objects.filter(facture_groupage=facture).order_by('date')
                        
                        all_lignes_prestations = LigneFactureGroupage.objects.filter(
                            facture_groupage=facture, 
                        )
                        # Assuming 'is_debours' is a boolean field on the related Rubrique model (or LigneFacture itself)
                        non_debours_lignes = all_lignes_prestations.filter(is_debours=False)

                        debours_lignes = all_lignes_prestations.filter(is_debours=True)


                        # Calculate HT before remise if remise exists
                        ht_before_remise = facture.ht
                        if facture.remise and facture.remise > 0:
                            ht_before_remise = facture.ht + facture.remise
                            

                        # Check if invoice is paid
                        facture_paid = (facture.status == 'PAID')

                        date_depotage = facture.sous_article.date_depotage
                        days_in_storage = 0

                        if date_depotage:
                            if isinstance(date_depotage, datetime.datetime):
                                date_depotage = date_depotage.date()

                            if facture.date >= date_depotage:
                                days_in_storage = (facture.proforma_groupage.date - date_depotage).days + 1         

                        # Context for the template
                        context = {
                            'facture': facture,
                            'proforma': proforma,
                            'company': company,
                            "logo_url": getCompanyLogoUrl(),
                            'total_lettre': total_lettre,
                            'paiements': paiements,
                            'non_debours_lignes': non_debours_lignes,
                            'debours_lignes': debours_lignes,
                            'ht_before_remise': ht_before_remise,
                            'facture_paid': facture_paid,
                            'days_in_storage': days_in_storage
                        }
                        
                        # Generate PDF using the utility function
                        pdf = render_to_pdf_rest('factureGroupage.html', context)                        
                        
                        if pdf:
                            # Add PDF to zip file with a unique name
                            filename = f"FACTURE_{FactureGroupage.objects.get(id=facture_id).numero}.pdf"
                            zip_file.writestr(filename, pdf)
                    except Exception as e:
                        # Log the error but continue processing other factures
                        print(f"Error processing facture {facture_id}: {str(e)}")
                        continue

            # Prepare the response
            zip_buffer.seek(0)
            response = HttpResponse(zip_buffer.getvalue(), content_type='application/zip')
            response['Content-Disposition'] = 'attachment; filename="factures.zip"'
            
            return response

        except Exception as e:
            return Response({'detail': f'Error generating batch PDF: {str(e)}'}, 
                          status=status.HTTP_500_INTERNAL_SERVER_ERROR)



    @action(detail=False, methods=['post'])
    def generate_merged_pdf(self, request):
        try:
            facture_ids = request.data.get('facture_ids', [])
            if not facture_ids:
                return Response({'detail': 'No facture IDs provided.'}, status=status.HTTP_400_BAD_REQUEST)

            # Create a BytesIO buffer to store the merged PDF
            merged_pdf_buffer = BytesIO()
            
            from PyPDF2 import PdfMerger
            merger = PdfMerger()

            for facture_id in facture_ids:
                try:
                    import datetime
                    facture = FactureGroupage.objects.get(pk=facture_id)
                    proforma = facture.proforma_groupage
                    
                    # Get company settings (use the first record as specified)
                    company = CompanySettings.objects.first()
                    
                    # Get logo for PDF rendering as data URI
                    
                    # Calculate total in words
                    total_lettre = num2words(float(facture.ttc), lang='fr') + " dinars"
                    
                    # Get all payment records for this invoice
                    paiements = PaiementFactureGroupage.objects.filter(facture_groupage=facture).order_by('date')
                    
                    all_lignes_prestations = LigneFactureGroupage.objects.filter(
                        facture_groupage=facture, 
                    )
                    # Assuming 'is_debours' is a boolean field on the related Rubrique model (or LigneFacture itself)
                    non_debours_lignes = all_lignes_prestations.filter(is_debours=False)

                    debours_lignes = all_lignes_prestations.filter(is_debours=True)


                    # Calculate HT before remise if remise exists
                    ht_before_remise = facture.ht
                    if facture.remise and facture.remise > 0:
                        ht_before_remise = facture.ht + facture.remise
                        

                    # Check if invoice is paid
                    facture_paid = (facture.status == 'PAID')

                    date_depotage = facture.sous_article.date_depotage
                    days_in_storage = 0

                    if date_depotage:
                        if isinstance(date_depotage, datetime.datetime):
                            date_depotage = date_depotage.date()

                        if facture.date >= date_depotage:
                            days_in_storage = (facture.proforma_groupage.date - date_depotage).days + 1         

                    # Context for the template
                    context = {
                        'facture': facture,
                        'proforma': proforma,
                        'company': company,
                        "logo_url": getCompanyLogoUrl(),
                        'total_lettre': total_lettre,
                        'paiements': paiements,
                        'non_debours_lignes': non_debours_lignes,
                        'debours_lignes': debours_lignes,
                        'ht_before_remise': ht_before_remise,
                        'facture_paid': facture_paid,
                        'days_in_storage': days_in_storage
                    }
                    
                    # Generate PDF using the utility function
                    pdf = render_to_pdf_rest('factureGroupage.html', context)       
                        
                    if pdf:
                        # Create a BytesIO object from the PDF content
                        pdf_buffer = BytesIO(pdf)
                        merger.append(pdf_buffer)
                except Exception as e:
                    print(f"Error processing facture {facture_id}: {str(e)}")
                    continue

            # Write the merged PDF to the buffer
            merger.write(merged_pdf_buffer)
            merger.close()
            
            # Create response with the merged PDF
            merged_pdf_buffer.seek(0)
            response = HttpResponse(merged_pdf_buffer.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; filename="merged_factures.pdf"'
            return response

        except Exception as e:
            return Response({'detail': f'Error generating merged PDF: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



  
class FactureComplementaireGroupageViewSet(viewsets.ModelViewSet):
    queryset = FactureComplementaireGroupage.objects.all()
    serializer_class = FactureComplementaireGroupageSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = FactureComplementaireGroupageFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero', 'client__raison_sociale', 'status']
    ordering_fields = ['numero', 'date', 'client__raison_sociale', 'ht', 'ttc', 'status']
    ordering = ['-numero']

    @action(detail=True, methods=['get'], url_path='generate_pdf')
    def generate_pdf(self, request, pk=None):

        try:
            facture = FactureComplementaireGroupage.objects.get(id=pk)
            source = facture.source
            conteneur = source.sous_article.conteneur
            print( CompanySettings.get_company_details())
            context = {
                "facture" : facture,
                "source" : facture.source,
                "mrn": conteneur.article.mrn,
                "article":conteneur.article,
                "non_debours_lignes": facture.lignes.filter(is_debours=False),
                "debours_lignes": facture.lignes.filter(is_debours=True),
                "total_lettre" : facture.get_total_lettre(), 
                "paiements" : facture.paiements.filter(canceled=False),
                "company": CompanySettings.get_company_details(),
                "logo_url": getCompanyLogoUrl()
                } 
            pdf = render_to_pdf_rest('factureComplementaireGroupage.html', context)

            if pdf:
                # Create response with correct headers to allow download in frontend
                response = HttpResponse(pdf, content_type='application/pdf')
                filename = f"FACTURECOMPLEMENTAIREGROUPAGE_{context['facture'].numero}.pdf"
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
            return Response({"error": "Error generating PDF"}, status=500)

        except FactureComplementaireGroupage.DoesNotExist:
            return Response({"error": "Facture not found"}, status=404)
        except Exception as e:
            return Response({"error": str(e)}, status=500)

    @action(detail=True, methods=['get', 'post'], url_path='cancel')
    def cancel(self, request, pk=None):
        try:
            # Get the invoice
            instance = self.get_object()
            instance.status = "CANCELED"
            instance.save()

            
            for paiement in PaiementFactureComplementaireGroupage.objects.filter(facture_complementaire_groupage=instance): 
                paiement.cancel()


            return Response({"message":"Facture annulée avec succès."}, status=status.HTTP_200_OK)

        except FactureComplementaireGroupage.DoesNotExist:
            return Response({"message":"Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({"error": f"Impossible d’annuler la facture, une erreur s’est produite: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class FactureAvoireGroupageViewSet(viewsets.ModelViewSet):
    queryset = FactureAvoireGroupage.objects.all()
    serializer_class = FactureAvoireGroupageSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = FactureAvoireGroupageFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero', 'client__raison_sociale', 'status']
    ordering_fields = ['numero', 'date', 'client__raison_sociale', 'ht', 'ttc', 'status']
    ordering = ['-date']

    def get_queryset(self):
        queryset = self.queryset
        if is_expanded(self.request, 'client'):
            queryset = queryset.select_related('client')
        if is_expanded(self.request, 'source'):
            queryset = queryset.select_related('source')
        if is_expanded(self.request, 'lignes'):
            queryset = queryset.prefetch_related('lignes')

        return queryset   

    def perform_create(self, serializer):
        # Save the FactureAvoire instance
        facture_avoire = serializer.save()

        # Clone lignes from the source Facture
        lignes = facture_avoire.source.lignes.all()


        for ligne in lignes:
            LigneFactureAvoireGroupage.objects.create(
                rubrique=ligne.rubrique,
                tarif=ligne.tarif,
                quantite=ligne.quantite,
                HT=ligne.HT,
                tva_applicable=ligne.tva_applicable,
                rubrique_object=ligne.rubrique_object,
                direction=ligne.direction,
                is_debours=ligne.is_debours,
                debours=ligne.debours,
                date=ligne.date,
                facture_avoire=facture_avoire
            )

    @action(detail=True, methods=['get'], url_path='generate_pdf')
    def generate_pdf(self, request, pk=None):

        try:
            facture = FactureAvoireGroupage.objects.get(id=pk)
            
            print( CompanySettings.get_company_details())
            context = {
                "facture" : facture,
                "groupeur" : facture.source.sous_article.conteneur.article.client,
                "non_debours_lignes": facture.lignes.filter(is_debours=False),
                "debours_lignes": facture.lignes.filter(is_debours=True),
                "total_lettre" : facture.get_total_lettre(), 
                "company": CompanySettings.get_company_details(),
                "logo_url": getCompanyLogoUrl()
                } 
            pdf = render_to_pdf_rest('factureAvoireGroupage.html', context)

            if pdf:
                # Create response with correct headers to allow download in frontend
                response = HttpResponse(pdf, content_type='application/pdf')
                filename = f"FACTUREAVOIREGROUPAGE_{context['facture'].numero}.pdf"
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                return response
            return Response({"error": "Error generating PDF"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        except FactureAvoireGroupage.DoesNotExist:
            return Response({"error": "Facture not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get', 'post'], url_path='cancel')
    def cancel(self, request, pk=None):
        try:
            # Get the invoice
            instance = self.get_object()
            instance.status = "CANCELED"
            instance.save()

            return Response({"message":"Facture annulée avec succès."}, status=status.HTTP_200_OK)

        except FactureAvoire.DoesNotExist:
            return Response({"message":"Facture introuvable."}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({"error": f"Impossible d’annuler la facture, une erreur s’est produite: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)




  
class GroupeViewSet( viewsets.ModelViewSet):
    queryset = Groupe.objects.all()
    serializer_class = GroupeSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = GroupeFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]

    
    def get_queryset(self):
        queryset = Groupe.objects.all()
        if is_expanded(self.request, 'proforma'):
            queryset = queryset.select_related('proforma')
        if is_expanded(self.request, 'facture'):
            queryset = queryset.select_related('facture')
        if is_expanded(self.request, 'type_conteneur'):
            queryset = queryset.select_related('type_conteneur')
        if is_expanded(self.request, 'nature_conteneur'):
            queryset = queryset.select_related('nature_conteneur')
        if is_expanded(self.request, 'lignes'):
            queryset = queryset.prefetch_related('lignes')

        return queryset

# Line model viewsets
  
class LigneFactureBaseViewSet(viewsets.ModelViewSet):
    queryset = LigneFactureBase.objects.all()
    serializer_class = LigneFactureBaseSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = LigneFactureBaseFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['rubrique']
    ordering_fields = ['rubrique']
    ordering = ['rubrique','id']

    def get_queryset(self):
        queryset = self.queryset
        if is_expanded(self.request, 'direction'):
            queryset = queryset.select_related('direction')
        if is_expanded(self.request, 'rubrique_object'):
            queryset = queryset.select_related('rubrique_object')

        return queryset


  
class LigneFactureViewSet(viewsets.ModelViewSet):
    queryset = LigneFacture.objects.all()
    serializer_class = LigneFactureSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = LigneFactureFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['rubrique', 'facture__numero']
    ordering_fields = ['rubrique', 'facture__numero', 'ht', 'tva', 'ttc']
    ordering = ['facture', 'rubrique']

  
class LigneFactureGroupageViewSet(viewsets.ModelViewSet):
    queryset = LigneFactureGroupage.objects.all()
    serializer_class = LigneFactureGroupageSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = LigneFactureGroupageFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['rubrique', 'facture_groupage__numero']
    ordering_fields = ['rubrique', 'facture_groupage__numero', 'HT', 'TVA', 'TTC']
    ordering = ['facture_groupage', 'rubrique']

  
class LigneFactureAvoireViewSet(viewsets.ModelViewSet):
    queryset = LigneFactureAvoire.objects.all()
    serializer_class = LigneFactureAvoireSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = LigneFactureAvoireFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['rubrique', 'facture_avoire__numero']
    ordering_fields = ['rubrique', 'facture_avoire__numero', 'ht', 'tva', 'ttc']
    ordering = ['facture_avoire', 'rubrique']

    def get_queryset(self):
        queryset = self.queryset

        if is_expanded(self.request, 'facture_avoire'):
            queryset = queryset.select_related('facture_avoire')

        return queryset

class LigneFactureAvoireGroupageViewSet(viewsets.ModelViewSet):
    queryset = LigneFactureAvoireGroupage.objects.all() 
    serializer_class = LigneFactureAvoireGroupageSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = LigneFactureAvoireGroupageFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['rubrique',]
    ordering_fields = ['rubrique', 'ht', 'tva', 'ttc']
    ordering = ['rubrique']


    def get_queryset(self):
        queryset = self.queryset

        if is_expanded(self.request, 'facture_avoire'):
            queryset = queryset.select_related('facture_avoire')

        return queryset



class LigneFactureComplementaireViewSet(viewsets.ModelViewSet):
    queryset = LigneFactureComplementaire.objects.all()
    serializer_class = LigneFactureComplementaireSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = LigneFactureComplementaireFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['rubrique', 'facture_complementaire__numero']
    ordering_fields = ['rubrique', 'facture_complementaire__numero', 'HT', 'TVA', 'TTC']
    ordering = ['facture_complementaire', 'rubrique']

    def get_queryset(self):
        queryset = self.queryset
        if is_expanded(self.request, 'facture_complementaire'):
            queryset = queryset.select_related('facture_complementaire')
        if is_expanded(self.request, 'direction'):
            queryset = queryset.select_related('direction')

        return queryset

    def create(self, request, *args, **kwargs):
        rubrique_id = request.data.get('rubrique_object')
        rubrique_object = Rubrique.objects.get(id=rubrique_id)
        facture_complementaire_id = request.data.get('facture_complementaire')
        facture_complementaire = FactureComplementaire.objects.get(id=facture_complementaire_id)

        new_data = request.data.copy()
        new_data['rubrique'] = rubrique_object.designation
        new_data['tva_applicable'] = facture_complementaire.tva_applicable
        new_data['direction'] = rubrique_object.direction.id

        serializer = self.get_serializer(data=new_data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
  
class LigneFactureComplementaireGroupageViewSet(viewsets.ModelViewSet):
    queryset = LigneFactureComplementaireGroupage.objects.all()
    serializer_class = LigneFactureComplementaireGroupageSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = LigneFactureComplementaireGroupageFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['rubrique', ]
    ordering_fields = ['TTC']

    def get_queryset(self):
        queryset = LigneFactureComplementaireGroupage.objects.all() 
        if is_expanded(self.request, 'facture_complementaire_groupage'):
            queryset = queryset.select_related('facture_complementaire_groupage')
        return queryset

    def create(self, request, *args, **kwargs):
        rubrique_id = request.data.get('rubrique_object')
        rubrique_object = Rubrique.objects.get(id=rubrique_id)
        facture_complementaire_id = request.data.get('facture_complementaire_groupage')
        facture_complementaire = FactureComplementaireGroupage.objects.get(id=facture_complementaire_id)

        new_data = request.data.copy()
        new_data['rubrique'] = rubrique_object.designation
        new_data['tva_applicable'] = facture_complementaire.tva_applicable
        new_data['direction'] = rubrique_object.direction.id

        serializer = self.get_serializer(data=new_data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

class LigneProformaViewSet(viewsets.ModelViewSet):
    queryset = LigneProforma.objects.all()
    serializer_class = LigneProformaSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = LigneProformaFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['rubrique']
    ordering = ['proforma', 'rubrique']
    # Enable field expansion

  
class LigneProformaGroupageViewSet(viewsets.ModelViewSet):
    queryset = LigneProformaGroupage.objects.all()
    serializer_class = LigneProformaGroupageSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = LigneProformaGroupageFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['rubrique__designation', 'proforma_groupage__numero']
    ordering_fields = ['rubrique__designation', 'proforma_groupage__numero', 'HT', 'TVA', 'TTC']
    ordering = ['proforma_groupage', 'rubrique__designation']

# Payment model viewsets
  
class PaiementBaseViewSet(viewsets.ModelViewSet):
    queryset = PaiementBase.objects.all()
    serializer_class = PaiementBaseSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PaiementBaseFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['reference', 'banque__raison_sociale', 'mode']
    ordering_fields = ['date', 'montant', 'mode']
    ordering = ['-date']
    
    # Enable field expansion
    permit_list_expands = ['banque']
    permit_object_expands = ['banque']
    
    def get_queryset(self):
        queryset = PaiementBase.objects.all()
        if is_expanded(self.request, 'banque'):
            queryset = queryset.select_related('banque')
        return queryset

  
class PaiementFactureViewSet(viewsets.ModelViewSet):
    queryset = PaiementFacture.objects.all()
    serializer_class = PaiementFactureSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PaiementFactureFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['reference', 'banque__raison_sociale', 'mode', 'facture__numero']
    ordering_fields = ['date', 'montant', 'mode']
    ordering = ['-date']

    
    def get_queryset(self):
        queryset = PaiementFacture.objects.all()
        selects = []
        if is_expanded(self.request, 'banque'):
            selects.append('banque')
        if is_expanded(self.request, 'facture'):
            selects.append('facture')
        
        if selects:
            queryset = queryset.select_related(*selects)
        return queryset

  
class PaiementFactureGroupageViewSet(viewsets.ModelViewSet):
    queryset = PaiementFactureGroupage.objects.all()
    serializer_class = PaiementFactureGroupageSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PaiementFactureGroupageFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['reference', 'banque__raison_sociale', 'mode', 'facture_groupage__numero']
    ordering_fields = ['date', 'montant', 'mode']
    ordering = ['-date']

  
class PaiementFactureComplementaireViewSet(viewsets.ModelViewSet):
    queryset = PaiementFactureComplementaire.objects.all()
    serializer_class = PaiementFactureComplementaireSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PaiementFactureComplementaireFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['reference', 'banque__raison_sociale', 'mode', 'facture_complementaire__numero']
    ordering_fields = ['date', 'montant', 'mode']
    ordering = ['-date']

  
class PaiementFactureComplementaireGroupageViewSet(viewsets.ModelViewSet):
    queryset = PaiementFactureComplementaireGroupage.objects.all()
    serializer_class = PaiementFactureComplementaireGroupageSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = PaiementFactureComplementaireGroupageFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['reference', 'banque__raison_sociale', 'mode', 'facture_complementaire_groupage__numero']
    ordering_fields = ['date', 'montant', 'mode']
    ordering = ['-date']


class BonCommandeViewSet(viewsets.ModelViewSet):
    queryset = BonCommande.objects.all()
    serializer_class = BonCommandeSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = BonCommandeFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['numero']
    ordering_fields = ['numero', 'date']


    @override
    def get_queryset(self):
        queryset = BonCommande.objects.all()
        if is_expanded(self.request, 'article'):
            queryset = queryset.select_related('article')
        if is_expanded(self.request, 'commandes'):
            queryset = queryset.prefetch_related('commandes')
        return queryset

    def create(self, request, *args, **kwargs):
            # Extract validated data from the serializer

            try: 
                commandes_data = request.data.pop('commandes', [])

                serializer = self.get_serializer(data=request.data)
                serializer.is_valid(raise_exception=True)
                validated_data = serializer.validated_data

                # Pop commandes data from validated_data

                # Create the BonCommande instance
                bon_commande = BonCommande.objects.create(**validated_data)

                # Create related BonCommandeItem instances
                for commande_data in commandes_data:
                    rubrique = Rubrique.objects.get(id=commande_data['rubrique_object'])
                    conteneur = Conteneur.objects.get(id=commande_data['conteneur'])
                    commande_data.pop('conteneur')
                    BonCommandeItem.objects.create(
                        bon_commande=bon_commande,
                        rubrique=rubrique.designation,
                        conteneur=conteneur, 
                        quantite = commande_data['quantite'],
                        rubrique_object=rubrique,
                    )

                # Return the serialized response
                serializer = self.get_serializer(bon_commande)

                
                return Response(serializer.data, status=status.HTTP_201_CREATED) 
            except Exception as e:
                print(e)
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'], url_path='generate_pdf')
    def generate_pdf(self, request, pk=None):
        try:
            logger.info(f"Generating PDF for FactureComplementaire with pk={pk}")
            bon_commande = BonCommande.objects.get(id=pk)
            commandes = bon_commande.commandes.all()
            
            company_details = CompanySettings.get_company_details()
            logo_url = getCompanyLogoUrl()

            context = {
                "bon_commande": bon_commande,
                "commandes": commandes,
                "company": company_details,
                "logo_url": logo_url
            }
            
            pdf = render_to_pdf_rest('bonCommande.html', context)
            if pdf:
                response = HttpResponse(pdf, content_type='application/pdf')
                filename = f"BONCOMMANDER_{context['bon_commande'].numero}.pdf"
                response['Content-Disposition'] = f'attachment; filename="{filename}"'
                logger.info(f"PDF generated successfully: {filename}")
                return response
            logger.error("PDF rendering failed: render_to_pdf_rest returned None")
            return Response({"error": "Error generating PDF"}, status=500)

        except FactureComplementaire.DoesNotExist:
            
            return Response({"error": "FactureComplementaire not found"}, status=404)
        except Exception as e:

            return Response({"error": str(e)}, status=500)

class BonCommandeItemViewSet(viewsets.ModelViewSet):
    queryset = BonCommandeItem.objects.all()
    serializer_class = BonCommandeItemSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = BonCommandeItemFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['rubrique']
    ordering_fields = ['id']
    ordering = ['-id']

    @override
    def get_queryset(self):
        queryset = BonCommandeItem.objects.all()
        if is_expanded(self.request, 'bon_commande'):
            queryset = queryset.select_related('bon_commande')
        if is_expanded(self.request, 'conteneur'):
            queryset = queryset.select_related('conteneur')
        if is_expanded(self.request, 'rubrique_object'):
            queryset = queryset.select_related('rubrique_object')
        return queryset

        
