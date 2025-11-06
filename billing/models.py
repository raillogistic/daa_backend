from copyreg import constructor
from typing import override
from django.db import models, transaction
from enum import Enum
from django.db.models.signals import post_delete, post_save
import logging
from django.db.models.fields import BooleanField, related
from bareme.models import Rubrique
from data.models import Article, SousArticle, Conteneur
from reference.models import Client, Direction, Nature, TypeConteneur
from polymorphic.models import PolymorphicModel
from decimal import Decimal
from django.db.models import Max, Sum
from src.utils import decimalToText

def generate_invoice_number(model_class, prefix, year, digits=4):
    with transaction.atomic():
        last_invoice = (
            model_class.objects
            .select_for_update()
            .filter(numero__startswith=f"{prefix}-{year}")
            .order_by('-numero')
            .first()
        )
        last_num = int(last_invoice.numero[-digits:]) if last_invoice and last_invoice.numero else 0
        return f"{prefix}-{year}-{last_num + 1:0{digits}d}"

class StatusEnum(Enum):
    PAID = "Paid"
    NOT_PAID = "Not Paid"
    CANCELED = "Canceled"

class ProformaStatusEnum(Enum): 
    VALIDE = "valide"
    NOT_VALIDE = "Not Valide"
    CANCELED = "Canceled"

class ModePaiement(models.TextChoices):
    CHEQUE = "Chèque", "Chèque"
    ESPECE = "Espèce", "Espèce"
    VIREMENT = "Virement", "Virement"

class ProformaBase(PolymorphicModel): 
    numero = models.CharField(max_length=50, blank=True, unique=True)
    date  = models.DateField(null=False, blank=True)
    created_at  = models.DateField(auto_now_add=True,null=False, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    ht = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True)
    tva = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True)
    ttc = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True)
    remise = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True)
    debours  = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True)
    tva_applicable = models.BooleanField(default=True)

    status = models.CharField(
        max_length=20,
        choices=[(tag.name, tag.value) for tag in ProformaStatusEnum],
        default=ProformaStatusEnum.NOT_VALIDE.name,
    )


    @property
    def client_name(self) -> str:
        return str(self.client.raison_sociale)


    class Meta:
        indexes = [
            models.Index(fields=['numero']),
            models.Index(fields=['date']),
            models.Index(fields=['client']),
        ]

    def save(self, *args, **kwargs):
        if not self.numero:
            with transaction.atomic():
                self.numero = self.generate_numero()
        super().save(*args, **kwargs)

    def generate_numero(self):
        raise NotImplementedError("Subclasses must implement generate_numero()")   

    def __str__(self):
        return self.numero

class FactureBase(PolymorphicModel): 
    numero = models.CharField(max_length=50, blank=True, unique=True)
    date  = models.DateField(null=False, blank=True)
    created_at  = models.DateField(auto_now_add=True,null=False, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)
    client = models.ForeignKey(Client, on_delete=models.CASCADE, blank=True)
    ht = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True)
    tva = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True)
    ttc = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True)
    remise = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True)
    debours  = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True)
    timber = models.DecimalField(max_digits=15, decimal_places=2,null=True, blank=True,default=0)
    status = models.CharField(
        max_length=20,
        choices=[(tag.name, tag.value) for tag in StatusEnum],
        default=StatusEnum.NOT_PAID.name,
    )
    valide = models.BooleanField(default=False)

    def __str__(self):
        return self.numero
    

    class Meta:
        indexes = [
            models.Index(fields=['numero']),
            models.Index(fields=['date']),
            models.Index(fields=['client']),
        ]

    def save(self, *args, **kwargs):
        if not self.numero:
            with transaction.atomic():
                self.numero = self.generate_numero()
        super().save(*args, **kwargs)

    def generate_numero(self):
        raise NotImplementedError("Subclasses must implement generate_numero()")       

class Proforma(ProformaBase):
    article = models.ForeignKey(Article, on_delete=models.CASCADE)

    def generate_numero(self):
        return generate_invoice_number(Proforma, "P-ALG", self.date.year)

    @property 
    def numero_article(self): 
        return self.article.numero

    @property 
    def numero_mrn(self): 
        return self.article.mrn.numero_mrn

    def save(self, *args, **kwargs):
        # Recalculate totals if this is an existing record with ID
        if self.id:
            from django.db.models import Sum, Q
            
            # Calculate totals from related LigneProforma records
            totals = LigneProforma.objects.filter(proforma=self).aggregate(
                # Sum HT only from non-debours lines
                sum_ht=Sum('HT', filter=Q(is_debours=False)),
                # Sum TVA from all lines (debours lines should have TVA=0)
                sum_tva=Sum('TVA'),
                # Sum TTC from non-debours lines
                sum_ttc=Sum('TTC', filter=Q(is_debours=False)),
                # Sum debours amount from debours lines
                sum_debours=Sum('debours', filter=Q(is_debours=True))
            )
            
            self.ht = totals['sum_ht'] or Decimal('0.00')
            self.tva = totals['sum_tva'] or Decimal('0.00')
            # TTC is the sum of non-debours TTC values + sum of debours amounts
            debours_amount = totals['sum_debours'] or Decimal('0.00')
            self.debours = debours_amount
            # Total TTC includes both regular TTC and debours
            non_debours_ttc = totals['sum_ttc'] or Decimal('0.00')
            self.ttc = non_debours_ttc + debours_amount
        
        super().save(*args, **kwargs)

    def update_totals(self):
        from django.db.models import Sum
        totals = LigneProforma.objects.filter(proforma=self).aggregate(
            sum_ht=Sum('HT'),
            sum_tva=Sum('TVA'),
            sum_ttc=Sum('TTC')
        )
        
        self.ht = totals['sum_ht'] or Decimal('0.00')
        self.tva = totals['sum_tva'] or Decimal('0.00')
        self.ttc = totals['sum_ttc'] or Decimal('0.00')
        self.save()

class ProformaGroupage(ProformaBase):
    sous_article = models.ForeignKey(SousArticle, on_delete=models.CASCADE)

    def generate_numero(self):
        return generate_invoice_number(ProformaGroupage, "P-GRP", self.date.year)

class Facture(FactureBase):
    proforma = models.ForeignKey(Proforma, on_delete=models.CASCADE)
    article = models.ForeignKey(Article, on_delete=models.CASCADE)

    @property
    def client_name(self) -> str:
        return str(self.article.client)

    @property
    def numero_proforma(self) -> str:
        return str(self.proforma.numero)

    @property
    def crn(self) -> str:
        return f"{self.article.mrn.numero_mrn} | {self.article.numero}" 

    def generate_numero(self):
        return generate_invoice_number(Facture, "ALG", self.date.year)

    @override
    def __str__(self) -> str:
        return self.numero

    def get_total_paiments(self): 
        if self.paiements.all().count() > 0 : 
            return self.paiements.filter(canceled=False).aggregate(total=Sum('montant'))['total']
        else: 
            return 0   

    def delete(self, *args, **kwargs):
        # Reset related containers' billed status
        related_containers = Conteneur.objects.filter(groupeligne__groupe__proforma_id=self.proforma.id).distinct()
        for container in related_containers:
            container.billed = False
            container.date_laivrison = None
            container.save()

        # Reset proforma status
        self.proforma.status = ProformaStatusEnum.NOT_VALIDE.name
        self.proforma.save()
    
        super(Facture, self).delete(*args, **kwargs)
    


    def get_total_espece_paiaments(self): 
        total = self.paiements.filter(mode__in=[ModePaiement.ESPECE]).aggregate(total=Sum('montant'))['total']
        if total is None: 
            return 0 
        else: 
            return total 

    def refrech_totals(self):
        lignes = self.lignes.all()

        # Totals from lines
        self.ttc = sum([r.TTC for r in lignes])  + sum([r.debours for r in lignes]) 
        self.tva = sum([r.TVA for r in lignes]) 
        self.ht = sum([r.HT for r in lignes]) 
        self.debours = sum([r.debours for r in lignes]) 

        self.save()

        total_espece = self.get_total_espece_paiaments()

        if total_espece > 0:
            # Since total_espece already includes timber, we need to calculate:
            # original_amount = total_espece / 1.01
            # timber = original_amount * 0.01
            # Which simplifies to:
            timber = (total_espece * Decimal('0.01') / Decimal('1.01')).quantize(Decimal('0.01'))

            # Min 5 DA, Max 2500 DA
            if timber < Decimal('5'):
                timber = Decimal('5')
            elif timber > Decimal('2500'):
                timber = Decimal('2500')

            self.timber = timber
            self.ttc = self.ttc + timber 
        else:
            self.timber = Decimal('0.00')

        with transaction.atomic():
            self.save()
            self.refrech_status()

    def refrech_status(self):
        total_payments = self.get_total_paiments()
        if total_payments and total_payments >= self.ttc: 
            self.status = StatusEnum.PAID.name 
        else: 
            self.status = StatusEnum.NOT_PAID.name 

        self.save()

        with transaction.atomic():
            self.save()

class FactureComplementaire(FactureBase):
    source = models.ForeignKey(Facture, on_delete=models.CASCADE,related_name='complementaires')
    tva_applicable = models.BooleanField(default=True)

    def generate_numero(self):
        return generate_invoice_number(FactureComplementaire, "ALG-C", self.date.year)

    def get_total_paiments(self): 
        if self.paiements.all().count() > 0 : 
            return self.paiements.filter(canceled=False).aggregate(total=Sum('montant'))['total']
        else: 
            return 0   

    def get_total_espece_paiaments(self): 
        total = self.paiements.filter(mode__in=[ModePaiement.ESPECE]).aggregate(total=Sum('montant'))['total']
        if total is None: 
            return 0 
        else: 
            return total 


    @property 
    def article(self):
        return self.source.proforma.article

    @property 
    def mrn(self):
        return self.article.mrn

    def refrech_totals(self):
        lignes = self.lignes.all()

        # Totals from lines
        self.ttc = sum([r.TTC for r in lignes])  + sum([r.debours for r in lignes]) 
        self.tva = sum([r.TVA for r in lignes]) 
        self.ht = sum([r.HT for r in lignes]) 
        self.debours = sum([r.debours for r in lignes]) 

        self.save()

        total_espece = self.get_total_espece_paiaments()

        if total_espece > 0:
            # Since total_espece already includes timber, we need to calculate:
            # original_amount = total_espece / 1.01
            # timber = original_amount * 0.01
            # Which simplifies to:
            timber = (total_espece * Decimal('0.01') / Decimal('1.01')).quantize(Decimal('0.01'))

            # Min 5 DA, Max 2500 DA
            if timber < Decimal('5'):
                timber = Decimal('5')
            elif timber > Decimal('2500'):
                timber = Decimal('2500')

            self.timber = timber
            self.ttc = self.ttc + timber 
        else:
            self.timber = Decimal('0.00')

        with transaction.atomic():
            self.save()
            self.refrech_status()

    def refrech_status(self):
        total_payments = self.get_total_paiments()
        if total_payments and total_payments >= self.ttc: 
            self.status = StatusEnum.PAID.name 
        else: 
            self.status = StatusEnum.NOT_PAID.name 

        self.save()

        with transaction.atomic():
            self.save()

    def get_total_lettre(self): 
        return decimalToText(self.ttc).replace("Dinar", "Dinar(s)") 

class FactureAvoire(FactureBase):
    source = models.ForeignKey(Facture, on_delete=models.CASCADE,related_name='avoirs')
    tva_applicable = models.BooleanField(default=True)
    lines_cloned = models.BooleanField(default=False)
    def generate_numero(self):
        return generate_invoice_number(FactureAvoire, "ALG-A", self.date.year)



    def refrech_totals(self):
        lignes = self.lignes.all()

        # Totals from lines
        self.ttc = sum([r.TTC for r in lignes])  + sum([r.debours for r in lignes]) 
        self.tva = sum([r.TVA for r in lignes]) 
        self.ht = sum([r.HT for r in lignes]) 
        self.debours = sum([r.debours for r in lignes]) 

        with transaction.atomic():
            self.save()




    def get_total_lettre(self): 
        return decimalToText(self.ttc).replace("Dinar", "Dinar(s)") 

class FactureGroupage(FactureBase):
    proforma_groupage = models.ForeignKey(ProformaGroupage, on_delete=models.CASCADE)
    sous_article = models.ForeignKey(SousArticle, on_delete=models.CASCADE, related_name="factures")


    def generate_numero(self):
        return generate_invoice_number(FactureGroupage, "GRP", self.date.year)


    @property
    def groupeur_name(self) -> str:
        return self.sous_article.conteneur.article.client
        
    @property
    def proforma_groupage_date(self) -> str:
        return self.proforma_groupage.date
        
    @property
    def groupeur_id(self) -> str:
        return self.sous_article.conteneur.article.client.id

    @property
    def mrn(self) -> str:
        return self.sous_article.conteneur.article.mrn

    @property 
    def numero_article(self): 
        return self.sous_article.conteneur.article.numero 

    @property 
    def numero_sous_article(self): 
        return self.sous_article.numero 

    @property 
    def numero_mrn(self): 
        return self.sous_article.conteneur.article.mrn.numero_mrn 

    @property
    def client_name(self) -> str:
        return str(self.sous_article.client)

    @property 
    def date_depotage(slef): 
        return self.sous_article.date_depotage 

    @property 
    def proforma_groupage_numero(self) -> str:
        return str(self.proforma_groupage.numero)

    @property 
    def nature(self):
        return self.sous_article.nature_conteneur.designation
    
    def get_total_paiments(self): 
        if self.paiements.all().count() > 0 : 
            return self.paiements.filter(canceled=False).aggregate(total=Sum('montant'))['total']
        else: 
            return 0   

    @property
    def crn(self) -> str:
        return f"{self.sous_article.conteneur.article.mrn.numero_mrn} | {self.sous_article.conteneur.article.numero}" 

    def delete(self, *args, **kwargs):
        # Reset related containers' billed status
        self.sous_article.billed = False
        self.sous_article.save()

        # Reset proforma status
        self.proforma_groupage.status = ProformaStatusEnum.NOT_VALIDE.name
        self.proforma_groupage.save()
    
        super(FactureGroupage, self).delete(*args, **kwargs)
    


    def get_total_espece_paiaments(self): 
        total = self.paiements.filter(mode__in=[ModePaiement.ESPECE]).aggregate(total=Sum('montant'))['total']
        if total is None: 
            return 0 
        else: 
            return total 

    def refrech_totals(self):
        lignes = self.lignes.all()

        # Totals from lines
        self.ttc = sum([r.TTC for r in lignes])  + sum([r.debours for r in lignes]) 
        self.tva = sum([r.TVA for r in lignes]) 
        self.ht = sum([r.HT for r in lignes]) 
        self.debours = sum([r.debours for r in lignes]) 

        self.save()

        total_espece = self.get_total_espece_paiaments()

        if total_espece > 0:
            # Since total_espece already includes timber, we need to calculate:
            # original_amount = total_espece / 1.01
            # timber = original_amount * 0.01
            # Which simplifies to:
            timber = (total_espece * Decimal('0.01') / Decimal('1.01')).quantize(Decimal('0.01'))

            # Min 5 DA, Max 2500 DA
            if timber < Decimal('5'):
                timber = Decimal('5')
            elif timber > Decimal('2500'):
                timber = Decimal('2500')

            self.timber = timber
            self.ttc = self.ttc + timber 
        else:
            self.timber = Decimal('0.00')

        with transaction.atomic():
            self.save()
            self.refrech_status()

    def refrech_status(self):
        total_payments = self.get_total_paiments()
        if total_payments and total_payments >= self.ttc: 
            self.status = StatusEnum.PAID.name 
        else: 
            self.status = StatusEnum.NOT_PAID.name 

        self.save()

        with transaction.atomic():
            self.save()

class FactureComplementaireGroupage(FactureBase):
    source = models.ForeignKey(FactureGroupage, on_delete=models.CASCADE)
    tva_applicable = models.BooleanField(default=True)

    def generate_numero(self):
        return generate_invoice_number(FactureComplementaireGroupage, "GRP-C", self.date.year)

    def get_total_paiments(self): 
        if self.paiements.all().count() > 0 : 
            return self.paiements.filter(canceled=False).aggregate(total=Sum('montant'))['total']
        else: 
            return 0   

    def get_total_espece_paiaments(self): 
        total = self.paiements.filter(mode__in=[ModePaiement.ESPECE]).aggregate(total=Sum('montant'))['total']
        if total is None: 
            return 0 
        else: 
            return total 


    @property 
    def sous_article(self):
        return self.source.sous_article

    def refrech_totals(self):
        lignes = self.lignes.all()

        # Totals from lines
        self.ttc = sum([r.TTC for r in lignes])  + sum([r.debours for r in lignes]) 
        self.tva = sum([r.TVA for r in lignes]) 
        self.ht = sum([r.HT for r in lignes]) 
        self.debours = sum([r.debours for r in lignes]) 

        self.save()

        total_espece = self.get_total_espece_paiaments()

        if total_espece > 0:
            # Since total_espece already includes timber, we need to calculate:
            # original_amount = total_espece / 1.01
            # timber = original_amount * 0.01
            # Which simplifies to:
            timber = (total_espece * Decimal('0.01') / Decimal('1.01')).quantize(Decimal('0.01'))

            # Min 5 DA, Max 2500 DA
            if timber < Decimal('5'):
                timber = Decimal('5')
            elif timber > Decimal('2500'):
                timber = Decimal('2500')

            self.timber = timber
            self.ttc = self.ttc + timber 
        else:
            self.timber = Decimal('0.00')

        with transaction.atomic():
            self.save()
            self.refrech_status()

    def refrech_status(self):
        total_payments = self.get_total_paiments()
        if total_payments and total_payments >= self.ttc: 
            self.status = StatusEnum.PAID.name 
        else: 
            self.status = StatusEnum.NOT_PAID.name 

        self.save()

        with transaction.atomic():
            self.save()

    def get_total_lettre(self): 
        return decimalToText(self.ttc).replace("Dinar", "Dinar(s)") 

class FactureAvoireGroupage(FactureBase):
    source = models.ForeignKey(FactureGroupage, on_delete=models.CASCADE)

    @property 
    def numero_facture(self): 
        return self.source.numero

    def generate_numero(self):
        return generate_invoice_number(FactureAvoireGroupage, "GRP-A", self.date.year)

    def refrech_totals(self):
        lignes = self.lignes.all()

        # Totals from lines
        self.ttc = sum([r.TTC for r in lignes])  + sum([r.debours for r in lignes]) 
        self.tva = sum([r.TVA for r in lignes]) 
        self.ht = sum([r.HT for r in lignes]) 
        self.debours = sum([r.debours for r in lignes]) 

        with transaction.atomic():
            self.save()




    def get_total_lettre(self): 
        return decimalToText(self.ttc).replace("Dinar", "Dinar(s)") 
        
class Groupe(models.Model): 
    proforma = models.ForeignKey(Proforma, on_delete=models.CASCADE,blank=True, null=True)
    facture = models.ForeignKey(Facture, on_delete=models.CASCADE,blank=True, null=True)
    type_conteneur = models.ForeignKey(TypeConteneur, verbose_name="Container type", on_delete=models.SET_NULL, null=True)
    nature_conteneur = models.ForeignKey(Nature, verbose_name="Container nature", on_delete=models.SET_NULL, null=True)
    conteneurs_count = models.IntegerField(null=True, blank=True)
    days_in_storage = models.IntegerField(null=True, blank=True)

    @property 
    def type(self):
        return self.type_conteneur.designation
    
    @property 
    def nature(self):
        return self.nature_conteneur.designation
    
    @property 
    def lines(self): 
        return self.groupeligne_set.all()

    @property
    def containers(self) -> list[Conteneur]:
        """Returns all containers associated with this group."""
 
        return Conteneur.objects.filter(groupeligne__groupe=self)

    class Meta:
        verbose_name_plural = "groupes"
        permissions = [
            ("can_export_groupe", "Can export groups"),
        ]

    def __str__(self):
        return f"{str(self.proforma)} | {str(self.type_conteneur)} | {str(self.nature_conteneur)}"

class GroupeLigne(models.Model): 
    groupe = models.ForeignKey(Groupe, on_delete=models.CASCADE, related_name='conteneurs')
    conteneur = models.ForeignKey(Conteneur, on_delete=models.CASCADE)

    class Meta:
        verbose_name_plural = "lignes groupe"
        permissions = [
            ("can_export_groupeligne", "Can export group lines"),
        ]

    def __str__(self):
        return f" 22 {self.groupe.type_conteneur.designation} {self.conteneur.matricule}"



class LigneFactureBase(PolymorphicModel):
    rubrique = models.CharField(max_length=100)
    tarif = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    quantite = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    HT = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True,default=Decimal('0.00'))
    TVA = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True,default=Decimal('0.00'))
    TTC = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True,default=Decimal('0.00'))
    date = models.DateField(auto_now_add=True)
    debours = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal('0.00'), null=True, blank=True)
    is_debours = models.BooleanField(default=False)
    direction = models.ForeignKey(Direction, on_delete=models.SET_NULL, null=True, blank=True)
    rubrique_object = models.ForeignKey(Rubrique, on_delete=models.SET_NULL, null=True, blank=True)
    tva_applicable = models.BooleanField(default=True)

    @property 
    def invoice(self): 
        return None 

    @property 
    def direction_designation(self): 
        return self.direction.designation if self.direction else None
        
    def save(self, *args, **kwargs):
        # Calculate HT only if it's NOT a debours line and tarif/quantite are provided
        if self.tarif is not None and self.quantite is not None:
            if not self.is_debours:
                self.HT = self.tarif * self.quantite
            # Ensure HT is always 0 for debours lines, overriding any calculation
            else:
                self.HT = Decimal('0.00')
                self.debours = self.tarif * self.quantite
        
        # Calculate TVA and TTC based on debours flag
        if self.HT is not None:
            if self.is_debours:
                self.TVA = Decimal('0')
                self.TTC = self.HT
            else:
                tva_rate = Decimal('0.19') 
                if self.tva_applicable:
                    self.TVA = self.HT * tva_rate
                self.TTC = self.HT + self.TVA
                
        super().save(*args, **kwargs)



class LigneFacture(LigneFactureBase):
    facture = models.ForeignKey(Facture, on_delete=models.CASCADE,related_name='lignes')
    groupe = models.ForeignKey(Groupe, on_delete=models.CASCADE, null=True, blank=True,related_name='lignes_facture')

    @override 
    def invoice(self): 
        return self.facture

    @property 
    def direction_designation(self): 
        return self.direction.nom if self.direction else None
    
    @property 
    def invoice_number(self): 
        return self.facture.numero      

class LigneFactureGroupage(LigneFactureBase):
    facture_groupage = models.ForeignKey(FactureGroupage, on_delete=models.CASCADE,related_name='lignes')

    @override 
    def invoice(self): 
        return self.facture_groupage
        
    def save(self, *args, **kwargs):
        # Call parent save method first to ensure the line item is saved
        super().save(*args, **kwargs)
        # Update proforma totals
        self.facture_groupage.refrech_totals()
    
    def delete(self, *args, **kwargs):
        # Store the proforma reference before deletion
        facture_groupage = self.facture_groupage
        # Call parent delete method
        super().delete(*args, **kwargs)
        # Update proforma totals after deletion
        facture_groupage.refrech_totals()


class LigneFactureAvoire(LigneFactureBase):
    facture_avoire = models.ForeignKey(FactureAvoire, on_delete=models.CASCADE,related_name='lignes')

    @override 
    def invoice(self): 
        return self.facture_avoire
        
    def save(self, *args, **kwargs):
        # Call parent save method first to ensure the line item is saved
        super().save(*args, **kwargs)
        # Update proforma totals
        self.facture_avoire.refrech_totals()
    
    def delete(self, *args, **kwargs):
        # Store the proforma reference before deletion
        facture_avoire = self.facture_avoire
        # Call parent delete method
        super().delete(*args, **kwargs)
        # Update proforma totals after deletion
        facture_avoire.refrech_totals()

        
class LigneFactureComplementaire(LigneFactureBase):
    facture_complementaire = models.ForeignKey(FactureComplementaire, on_delete=models.CASCADE,related_name='lignes')

    @override 
    def invoice(self): 
        return self.facture_complementaire
        
    def save(self, *args, **kwargs):
        # Call parent save method first to ensure the line item is saved
        super().save(*args, **kwargs)
        # Update proforma totals
        self.facture_complementaire.refrech_totals()
    
    def delete(self, *args, **kwargs):
        # Store the proforma reference before deletion
        facture_complementaire = self.facture_complementaire
        # Call parent delete method
        super().delete(*args, **kwargs)
        # Update proforma totals after deletion
        facture_complementaire.refrech_totals()

class LigneFactureAvoireGroupage(LigneFactureBase):
    facture_avoire = models.ForeignKey(FactureAvoireGroupage, on_delete=models.CASCADE,related_name='lignes')


    @override 
    def invoice(self): 
        return self.facture_avoire
        
    def save(self, *args, **kwargs):
        # Call parent save method first to ensure the line item is saved
        super().save(*args, **kwargs)
        # Update proforma totals
        self.facture_avoire.refrech_totals()
    
    def delete(self, *args, **kwargs):
        # Store the proforma reference before deletion
        facture_avoire = self.facture_avoire
        # Call parent delete method
        super().delete(*args, **kwargs)
        # Update proforma totals after deletion
        facture_avoire.refrech_totals()

class LigneFactureComplementaireGroupage(LigneFactureBase):
    facture_complementaire_groupage = models.ForeignKey(FactureComplementaireGroupage, on_delete=models.CASCADE,related_name='lignes')

    @override 
    def invoice(self): 
        return self.facture_complementaire_groupage
        
    def save(self, *args, **kwargs):
        # Call parent save method first to ensure the line item is saved
        super().save(*args, **kwargs)
        # Update proforma totals
        self.facture_complementaire_groupage.refrech_totals()
    
    def delete(self, *args, **kwargs):
        # Store the proforma reference before deletion
        facture_complementaire_groupage = self.facture_complementaire_groupage
        # Call parent delete method
        super().delete(*args, **kwargs)
        # Update proforma totals after deletion
        facture_complementaire_groupage.refrech_totals()

class LigneProformaGroupage(LigneFactureBase):
    proforma_groupage = models.ForeignKey(ProformaGroupage, on_delete=models.CASCADE,related_name='lignes')

class LigneProforma(LigneFactureBase):
    proforma = models.ForeignKey(Proforma, on_delete=models.CASCADE, related_name='lignes')
    groupe = models.ForeignKey(Groupe, on_delete=models.CASCADE, null=True, blank=True, related_name='lignes')

    def __str__(self):
        return f"{self.proforma} ({self.rubrique}) - {self.TTC}"
    
    @property
    def groupe_name(self):
        return self.groupe

    def save(self, *args, **kwargs):
        # Call parent save method first to ensure the line item is saved
        super().save(*args, **kwargs)
        # Update proforma totals
        self.proforma.update_totals()
    
    def delete(self, *args, **kwargs):
        # Store the proforma reference before deletion
        proforma = self.proforma
        # Call parent delete method
        super().delete(*args, **kwargs)
        # Update proforma totals after deletion
        proforma.update_totals()

class PaiementBase(PolymorphicModel):
    date = models.DateField()
    banque = models.ForeignKey("reference.Banque", on_delete=models.SET_NULL, null=True, blank=True)
    mode = models.CharField(
        max_length=50,
        choices=ModePaiement.choices,
        default=ModePaiement.ESPECE
    )
    reference = models.CharField(
        max_length=100, null=True, blank=True,
        help_text="Référence du chèque ou du virement"
    )
    montant = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    canceled = models.BooleanField(default=False, null=True, blank=True)

    @property
    def facture_numero(self):
        return self.facture.numero if self.facture else None

    @property
    def invoice(self):
        return self.facture if self.facture else None

    def cancel(self):
        self.canceled = True
        self.save()


    @property
    def banque_name(self):
        if(self.banque is None):
            return ""
        return self.banque.raison_sociale if self.banque.raison_sociale else ""

    @property
    def client_name(self):
        if(self.invoice is None):
            return ""
        return self.invoice.client.raison_sociale if self.invoice.client.raison_sociale else ""

    @property
    def client_id(self):
        if(self.invoice is None):
            return ""
        return self.invoice.client.id if self.invoice.client.id else ""

logger = logging.getLogger(__name__)

class PaiementFacture(PaiementBase):
    facture = models.ForeignKey(Facture, on_delete=models.CASCADE,related_name='paiements')
    
    @property
    def facture_numero(self):
        return self.facture.numero if self.facture else None

    @property
    def invoice(self):
        return self.facture if self.facture else None

def post_save_paiement(sender, instance,**kwargs): 
    if not instance.canceled:
        facture = instance.facture
        facture.refrech_totals()
        facture.refrech_status()

post_save.connect(post_save_paiement, sender = PaiementFacture)

def post_delete_paiement(sender, instance,**kwargs): 
    try:
        instance.facture.refrech_totals()
        instance.facture.refrech_status() 
    except Exception as e:
        logger.error(f"Error refreshing status for facture {instance.facture.id} after deleting paiement {instance.id}: {e}", exc_info=True)
    
post_delete.connect(post_delete_paiement, sender = PaiementFacture)

class PaiementFactureGroupage(PaiementBase):
    facture_groupage = models.ForeignKey(FactureGroupage, on_delete=models.CASCADE,related_name='paiements')

    @property
    def facture_numero(self):
        return self.facture_groupage.numero if self.facture_groupage else None

    @property
    def invoice(self):
        return self.facture_groupage if self.facture_groupage else None

def post_save_paiement_groupage(sender, instance,**kwargs): 
    if not instance.canceled:
        facture_groupage = instance.facture_groupage
        facture_groupage.refrech_totals()
        facture_groupage.refrech_status()

post_save.connect(post_save_paiement_groupage, sender = PaiementFactureGroupage)

def post_delete_paiement_groupage(sender, instance,**kwargs): 
    try:
        instance.facture_groupage.refrech_totals()
        instance.facture_groupage.refrech_status() 
    except Exception as e:
        logger.error(f"Error refreshing status for facture {instance.facture_groupage.id} after deleting paiement {instance.id}: {e}", exc_info=True)
    
post_delete.connect(post_delete_paiement_groupage, sender = PaiementFactureGroupage)

class PaiementFactureComplementaire(PaiementBase):
    facture_complementaire = models.ForeignKey(FactureComplementaire, on_delete=models.CASCADE,related_name='paiements')

    @property
    def invoice(self):
        return self.facture_complementaire if self.facture_complementaire else None

    @property
    def facture_numero(self):
        return self.facture_complementaire.numero if self.facture_complementaire else None


def post_save_paiement_complementaire(sender, instance,**kwargs): 
    if not instance.canceled:
        facture = instance.facture_complementaire
        facture.refrech_totals()
        facture.refrech_status()

post_save.connect(post_save_paiement_complementaire, sender = PaiementFactureComplementaire)

def post_delete_paiement_complementaire(sender, instance,**kwargs): 
    try:
        instance.facture_complementaire.refrech_totals()
        instance.facture_complementaire.refrech_status() 
    except Exception as e:
        logger.error(f"Error refreshing status for facture {instance.facture_complementaire.id} after deleting paiement {instance.id}: {e}", exc_info=True)
    
post_delete.connect(post_delete_paiement_complementaire, sender = PaiementFactureComplementaire)

class PaiementFactureComplementaireGroupage(PaiementBase):
    facture_complementaire_groupage = models.ForeignKey(FactureComplementaireGroupage, on_delete=models.CASCADE,related_name='paiements')

    @property
    def invoice(self):
        return self.facture_complementaire_groupage if self.facture_complementaire_groupage else None   
    @property
    def facture_numero(self):
        return self.facture_complementaire_groupage.numero if self.facture_complementaire_groupage else None

def post_save_paiement_complementaire_groupage(sender, instance,**kwargs): 
    if not instance.canceled:
        facture = instance.facture_complementaire_groupage
        facture.refrech_totals()
        facture.refrech_status()

post_save.connect(post_save_paiement_complementaire_groupage, sender = PaiementFactureComplementaireGroupage)

def post_delete_paiement_complementaire_groupage(sender, instance,**kwargs): 
    try:
        instance.facture_complementaire_groupage.refrech_totals()
        instance.facture_complementaire_groupage.refrech_status() 
    except Exception as e:
        logger.error(f"Error refreshing status for facture {instance.facture_complementaire_groupage.id} after deleting paiement {instance.id}: {e}", exc_info=True)
    
post_delete.connect(post_delete_paiement_complementaire_groupage, sender = PaiementFactureComplementaireGroupage)

class BonCommande(models.Model): 
    numero = models.CharField(max_length=50, blank=True, unique=True)
    date  = models.DateField(null=False, blank=True)
    article = models.ForeignKey(Article,on_delete=models.CASCADE)
    observation = models.CharField(max_length=300, null=True, blank=True)
    created_at  = models.DateField(auto_now_add=True,null=False, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)


    @property
    def numero_article(self):
        return self.article.numero

    @property
    def numero_mrn(self):
        return self.article.mrn.numero_mrn

    @property
    def nom_client(self):
        return self.article.client.raison_sociale

    class Meta: 
        verbose_name = "Bon de Commande"
        verbose_name_plural = "Bon de Commandes"
        ordering = ["-numero"]

    def generate_numero(self):
        return generate_invoice_number(BonCommande, "BC-ALG", self.date.year)

    def save(self, *args, **kwargs):
        if not self.numero:
            with transaction.atomic():
                self.numero = self.generate_numero()
        super().save(*args, **kwargs)

class BonCommandeItem(models.Model): 
    bon_commande = models.ForeignKey(BonCommande, verbose_name=("Bon de Commande"),related_name="commandes",on_delete=models.CASCADE)
    conteneur = models.ForeignKey(Conteneur, verbose_name= "Contenaire", on_delete=models.CASCADE)
    rubrique = models.CharField(max_length=100)
    quantite = models.IntegerField()
    rubrique_object = models.ForeignKey("bareme.Rubrique", related_name="rubrique_commande", on_delete=models.PROTECT, null=True, blank=True)

    class Meta:
        verbose_name_plural = "commandes"

    def __str__(self):
        return self.conteneur.matricule+ " " + self.rubrique + " " + str(self.quantite)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self.bon_commande.save()

def post_delete_bon_commande_item(sender, instance,**kwargs): 
    try:
        if(instance.bon_commande.commandes.count() == 0):
            instance.bon_commande.delete()
    except Exception as e:
        logger.error(f"Error refreshing status for bon_commande {instance.bon_commande.id} after deleting commandes {instance.id}: {e}", exc_info=True)

post_delete.connect(post_delete_bon_commande_item, sender = BonCommandeItem)
