from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import *

BillingRouter = DefaultRouter()

# Base model viewsets
BillingRouter.register(r'proforma-base', ProformaBaseViewSet)
BillingRouter.register(r'facture-base', FactureBaseViewSet)

# Concrete model viewsets
BillingRouter.register(r'proforma', ProformaViewSet)
BillingRouter.register(r'proforma-groupage', ProformaGroupageViewSet)
BillingRouter.register(r'facture', FactureViewSet)
BillingRouter.register(r'facture-complementaire', FactureComplementaireViewSet)
BillingRouter.register(r'facture-avoire', FactureAvoireViewSet)
BillingRouter.register(r'facture-groupage', FactureGroupageViewSet)
BillingRouter.register(r'facture-complementaire-groupage', FactureComplementaireGroupageViewSet)
BillingRouter.register(r'facture-avoire-groupage', FactureAvoireGroupageViewSet)
BillingRouter.register(r'groupe', GroupeViewSet)

# Line model viewsets
BillingRouter.register(r'ligne-facture-base', LigneFactureBaseViewSet)
BillingRouter.register(r'ligne-facture', LigneFactureViewSet)
BillingRouter.register(r'ligne-facture-groupage', LigneFactureGroupageViewSet)
BillingRouter.register(r'ligne-facture-avoire', LigneFactureAvoireViewSet)
BillingRouter.register(r'ligne-facture-avoire-groupage', LigneFactureAvoireGroupageViewSet)
BillingRouter.register(r'ligne-facture-complementaire', LigneFactureComplementaireViewSet)
BillingRouter.register(r'ligne-facture-complementaire-groupage', LigneFactureComplementaireGroupageViewSet)
BillingRouter.register(r'ligne-proforma', LigneProformaViewSet)
BillingRouter.register(r'ligne-proforma-groupage', LigneProformaGroupageViewSet)

# Payment model viewsets
BillingRouter.register(r'paiement-base', PaiementBaseViewSet)
BillingRouter.register(r'paiement-facture', PaiementFactureViewSet)
BillingRouter.register(r'paiement-facture-groupage', PaiementFactureGroupageViewSet)
BillingRouter.register(r'paiement-facture-complementaire', PaiementFactureComplementaireViewSet)
BillingRouter.register(r'paiement-facture-complementaire-groupage', PaiementFactureComplementaireGroupageViewSet)

BillingRouter.register(r'bon-commande', BonCommandeViewSet)
BillingRouter.register(r'bon-commande-item', BonCommandeItemViewSet)

# urlpatterns = [
#     path('api/', include(router.urls)),
# ]
