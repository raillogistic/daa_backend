from .models import *
from .serializers import *
from src.utils import generate_filter_set

# Base models filters
ProformaBaseFilter = generate_filter_set(ProformaBase)
FactureBaseFilter = generate_filter_set(FactureBase)

# Concrete model filters
ProformaFilter = generate_filter_set(Proforma)
ProformaGroupageFilter = generate_filter_set(ProformaGroupage)
FactureFilter = generate_filter_set(Facture)
FactureComplementaireFilter = generate_filter_set(FactureComplementaire)
FactureAvoireFilter = generate_filter_set(FactureAvoire)
FactureGroupageFilter = generate_filter_set(FactureGroupage)
FactureComplementaireGroupageFilter = generate_filter_set(FactureComplementaireGroupage)
FactureAvoireGroupageFilter = generate_filter_set(FactureAvoireGroupage)
GroupeFilter = generate_filter_set(Groupe)

# Line model filters
LigneFactureBaseFilter = generate_filter_set(LigneFactureBase)
LigneFactureFilter = generate_filter_set(LigneFacture)
LigneFactureGroupageFilter = generate_filter_set(LigneFactureGroupage)
LigneFactureAvoireFilter = generate_filter_set(LigneFactureAvoire)
LigneFactureAvoireGroupageFilter = generate_filter_set(LigneFactureAvoireGroupage)
LigneFactureComplementaireFilter = generate_filter_set(LigneFactureComplementaire)
LigneFactureComplementaireGroupageFilter = generate_filter_set(LigneFactureComplementaireGroupage)
LigneProformaFilter = generate_filter_set(LigneProforma)
LigneProformaGroupageFilter = generate_filter_set(LigneProformaGroupage)

# Payment model filters
PaiementBaseFilter = generate_filter_set(PaiementBase)
PaiementFactureFilter = generate_filter_set(PaiementFacture)
PaiementFactureGroupageFilter = generate_filter_set(PaiementFactureGroupage)
PaiementFactureComplementaireFilter = generate_filter_set(PaiementFactureComplementaire)
PaiementFactureComplementaireGroupageFilter = generate_filter_set(PaiementFactureComplementaireGroupage)

# Bon Commande model filters
BonCommandeFilter = generate_filter_set(BonCommande)
BonCommandeItemFilter = generate_filter_set(BonCommandeItem)
