from rest_framework import serializers
from .models import *
from src.utils import ModelPropertiesMixin 
from bareme.models import Rubrique 
from src.utils import ContentTypeSerializer
# Base model serializers
class ProformaBaseSerializer(ModelPropertiesMixin):
    class Meta:
        model = ProformaBase
        properties = ["client_name"]
        fields = '__all__'
        


class FactureBaseSerializer(ModelPropertiesMixin):
    class Meta:
        model = FactureBase
        fields = '__all__'
        properties = ["canceled"]
        
        expandable_fields = {
            'client': ('reference.serializers.ClientSerializer', {'many': False}),
            'lignes': ('billing.serializers.LigneFactureBaseSerializer', {'many': True}),
        }

class LigneProformaSerializer(ModelPropertiesMixin):
    class Meta:
        model = LigneProforma
        fields = '__all__'

        expandable_fields = {
            # Use string references to avoid circular imports
            'direction': ('reference.serializers.DirectionSerializer', {'many': False}),
            'proforma': ('billing.serializers.ProformaSerializer', {'many': False}),
            'groupe': ('billing.serializers.GroupeSerializer', {'many': False})
        }


# Concrete model serializers
class ProformaSerializer(ModelPropertiesMixin):


    class Meta:
        model = Proforma
        properties = ["client_name","numero_article","numero_mrn"]
        fields = '__all__'
        
    expandable_fields = {
        'client': ('reference.serializers.ClientSerializer', {'many': False}),
        'article': ('data.serializers.ArticleSerializer', {'many': False}),
        'lignes': ('billing.serializers.LigneProformaSerializer', {'many': True}),
    }

class ProformaGroupageSerializer(ModelPropertiesMixin):
    class Meta:
        model = ProformaGroupage
        fields = '__all__'
        
        expandable_fields = {
            'client': ('reference.serializers.ClientSerializer', {'many': False}),
            'sous_article': ('data.serializers.SousArticleSerializer', {'many': False}),
            'lignes': ('billing.serializers.LigneProformaGroupageSerializer', {'many': True}),
        }



class FactureSerializer(ModelPropertiesMixin):
    class Meta:
        model = Facture
        fields = '__all__'
        properties = ["client_name","crn","numero_proforma"]
        expandable_fields = {
            'client': ('reference.serializers.ClientSerializer', {'many': False}),
            'proforma': ('billing.serializers.ProformaSerializer', {'many': False}),
            'article': ('data.serializers.ArticleSerializer', {'many': False}),
            'lignes': ('billing.serializers.LigneFactureSerializer', {'many': True}),
            'paiements': ('billing.serializers.PaiementFactureSerializer', {'many': True}),
        }

class FactureComplementaireSerializer(ModelPropertiesMixin):
    class Meta:
        model = FactureComplementaire
        fields = '__all__'
        
    expandable_fields = {
        'article': ('data.serializers.ArticleSerializer', {'many': False}),
        'mrn': ('data.serializers.MrnSerializer', {'many': False}),
        'client': ('reference.serializers.ClientSerializer', {'many': False}),
        'source': ('billing.serializers.FactureSerializer', {'many': False}),
        'lignes': ('billing.serializers.LigneFactureComplementaireSerializer', {'many': True}),
        'paiements': ('billing.serializers.PaiementFactureSerializer', {'many': True}),
    }
        
class FactureAvoireSerializer(ModelPropertiesMixin):
    class Meta:
        model = FactureAvoire
        fields = '__all__'
        
        expandable_fields = {
            'client': ('reference.serializers.ClientSerializer', {'many': False}),
            'source': ('billing.serializers.FactureSerializer', {'many': False}),
            'lignes': ('billing.serializers.LigneFactureAvoireSerializer', {'many': True}),
            'paiements': ('billing.serializers.PaiementFactureSerializer', {'many': True}),
        }

class FactureGroupageSerializer(ModelPropertiesMixin):
    class Meta:
        model = FactureGroupage
        fields = '__all__'
        properties = ["mrn","client_name","proforma_groupage_numero","groupeur_name","numero_article","numero_mrn","nature","crn","numero_sous_article","groupeur_id","proforma_groupage_date"]

        expandable_fields = {
            'client': ('reference.serializers.ClientSerializer', {'many': False}),
            'proforma_groupage': ('billing.serializers.ProformaGroupageSerializer', {'many': False}),
            'sous_article': ('data.serializers.SousArticleSerializer', {'many': False}),
            'lignes': ('billing.serializers.LigneFactureGroupageSerializer', {'many': True}),
            'paiements': ('billing.serializers.PaiementFactureGroupageSerializer', {'many': True}),
        }


class FactureComplementaireGroupageSerializer(ModelPropertiesMixin):
    class Meta:
        model = FactureComplementaireGroupage
        fields = '__all__'

    expandable_fields = {
        'client': ('reference.serializers.ClientSerializer', {'many': False}),
        'source': ('billing.serializers.FactureGroupageSerializer', {'many': False}),
        'lignes': ('billing.serializers.LigneFactureComplementaireSerializer', {'many': True}),
        'paiements': ('billing.serializers.PaiementFactureSerializer', {'many': True}),
    }


class FactureAvoireGroupageSerializer(ModelPropertiesMixin):
    class Meta:
        model = FactureAvoireGroupage
        properties = ["numero_facture"]
        fields = '__all__'

    expandable_fields = {
        'source': ('billing.serializers.FactureGroupageSerializer', {'many': False}),
    }
 
class GroupeSerializer(ModelPropertiesMixin):

    class Meta:
        model = Groupe
        fields = '__all__'

        expandable_fields = {
            # Use string references to avoid circular imports
            'facture': ('billing.serializers.FactureSerializer', {'many': False}),
            'proforma': ('billing.serializers.ProformaSerializer', {'many': False}),
            'nature_conteneur': ('reference.serializers.NatureSerializer', {'many': False}),
            'type_conteneur': ('reference.serializers.TypeConteneurSerializer', {'many': False}),
            'lignes': ('billing.serializers.LigneProformaSerializer', {'many': True}),
            'lignes_facture': ('billing.serializers.LigneFactureSerializer', {'many': True}),
            'conteneurs': ('billing.serializers.GroupeLigneSerializer', {'many': True}),

        }
        
class GroupeLigneSerializer(ModelPropertiesMixin):

    class Meta:
        model = GroupeLigne
        fields = '__all__'

        expandable_fields = {
            # Use string references to avoid circular imports
            'conteneur': ('data.serializers.ConteneurSerializer', {'many': False, 'fields': ['matricule']}),
            'groupe': ('billing.serializers.GroupeSerializer', {'many': False}),
        }
        




# Line model serializers
class LigneFactureBaseSerializer(ModelPropertiesMixin):

    class Meta:
        model = LigneFactureBase
        properties = ["direction_designation"]
        fields = '__all__'

        
        expandable_fields = {
            # Use string references to avoid circular imports
            'direction': ('reference.serializers.DirectionSerializer', {'many': False}),
            'invoice': ('billing.serializers.FactureBaseSerializer', {'many': False}),
            'rubrique_object': ('bareme.serializers.RubriqueSerializer', {'many': False}),
        }
        
class LigneFactureSerializer(ModelPropertiesMixin):
    class Meta:
        model = LigneFacture
        properties=["direction_designation","invoice_number","canceled"]
        fields = '__all__'

        expandable_fields = {
            # Use string references to avoid circular imports
            'facture': ('billing.serializers.FactureSerializer', {'many': False}),
            'direction': ('reference.serializers.DirectionSerializer', {'many': False}),
            'groupe': ('billing.serializers.GroupeSerializer', {'many': False})
        }
        

class LigneFactureGroupageSerializer(ModelPropertiesMixin):
    class Meta:
        model = LigneFactureGroupage
        fields = '__all__'
        
class LigneFactureAvoireSerializer(ModelPropertiesMixin):
    class Meta:
        model = LigneFactureAvoire
        fields = '__all__'

    expandable_fields = {
        'facture_avoire': ('billing.serializers.FactureAvoireSerializer', {'many': False}),
    }

class LigneFactureAvoireGroupageSerializer(ModelPropertiesMixin):
    class Meta:
        model = LigneFactureAvoireGroupage
        fields = '__all__'
        
    expandable_fields = {
        'facture_avoire': ('billing.serializers.FactureAvoireGroupageSerializer', {'many': False}),
    }


class LigneFactureComplementaireSerializer(ModelPropertiesMixin):
    class Meta:
        model = LigneFactureComplementaire
        fields = '__all__'
        
    expandable_fields = {
        'facture_complementaire': ('billing.serializers.FactureComplementaireSerializer', {'many': False}),

    }

class LigneFactureComplementaireGroupageSerializer(ModelPropertiesMixin):
    class Meta:
        model = LigneFactureComplementaireGroupage
        fields = '__all__'
        
    expandable_fields = {
        'facture_complementaire_groupage': ('billing.serializers.FactureComplementaireGroupageSerializer', {'many': False}),
    }

class LigneProformaGroupageSerializer(ModelPropertiesMixin):
    class Meta:
        model = LigneProformaGroupage
        fields = '__all__'

# Payment model serializers
class PaiementBaseSerializer(ModelPropertiesMixin):
    class Meta:
        model = PaiementBase
        properties = ["facture_numero","banque_name","client_name","client_id"]
        fields = '__all__'

    expandable_fields={
        'polymorphic_ctype': (ContentTypeSerializer, {'many': False}),
    }

class PaiementFactureSerializer(ModelPropertiesMixin):
    class Meta:
        model = PaiementFacture
        fields = '__all__'

        expandable_fields = {
            'banque': ('reference.serializers.BanqueSerializer', {'many': False}),
            'facture': ('billing.serializers.FactureSerializer', {'many': False}),
        }
        


class PaiementFactureGroupageSerializer(ModelPropertiesMixin):
    class Meta:
        model = PaiementFactureGroupage
        fields = '__all__'

        expandable_fields = {
            'banque': ('reference.serializers.BanqueSerializer', {'many': False}),
            'facture_groupage': ('billing.serializers.FactureGroupageSerializer', {'many': False}),
        }

class PaiementFactureComplementaireSerializer(ModelPropertiesMixin):
    class Meta:
        model = PaiementFactureComplementaire
        fields = '__all__'

        expandable_fields = {
            'banque': ('reference.serializers.BanqueSerializer', {'many': False}),
            'facture_complementaire': ('billing.serializers.FactureComplementaireSerializer', {'many': False}),
        }

class PaiementFactureComplementaireGroupageSerializer(ModelPropertiesMixin):
    class Meta:
        model = PaiementFactureComplementaireGroupage
        fields = '__all__'



class BonCommandeSerializer(ModelPropertiesMixin):
    class Meta:
        model = BonCommande
        properties = ["nom_client","numero_article","numero_mrn"]
        fields = '__all__'

    expandable_fields = {
        'article': ('data.serializers.ArticleSerializer', {'many': False}),
        'commandes': ('billing.serializers.BonCommandeItemSerializer', {'many': True}),
    }


class BonCommandeItemSerializer(ModelPropertiesMixin):
    class Meta:
        model = BonCommandeItem
        fields = '__all__'

    expandable_fields = {
        'bon_commande': ('billing.serializers.BonCommandeSerializer', {'many': False}),
        'conteneur': ('data.serializers.ConteneurSerializer', {'many': False}),
    }
    