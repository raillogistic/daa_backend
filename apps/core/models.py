from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.core.cache import cache
from django.conf import settings


class Department(models.Model):
    """Department with manager assignment"""
    name = models.CharField(max_length=200, verbose_name=_("Nom du département"))
    code = models.CharField(max_length=50, unique=True, null=True, blank=True, verbose_name=_("Code"))
    shortcut = models.CharField(max_length=50, blank=True, null=True, verbose_name=_("Raccourci"), help_text=_("Abréviation du département (ex: DSI)"))
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='managed_departments',
        verbose_name=_("Manager")
    )
    active = models.BooleanField(default=True, verbose_name=_("Actif"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Département")
        verbose_name_plural = _("Départements")
        ordering = ['name']

    def __str__(self):
        return self.name
    
    @property
    def desc(self):
        """Return name for use in reference selects"""
        return self.name

class CompanySettings(models.Model):
    """
    Singleton model for company-wide settings.
    Only one instance should exist in the database.
    """
    
    # Basic Information
    company_name = models.CharField(
        max_length=200, 
        verbose_name="Company Name",
        help_text="Official company name"
    )
    secondary_name = models.CharField(
        max_length=200, 
        blank=True, 
        verbose_name="Secondary Name",
        help_text="Alternative company name (e.g., in another language)"
    )
    
    # Contact Information
    phone = models.CharField(max_length=50, blank=True)
    fax = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    address = models.TextField(blank=True)
    
    # Bank Details
    bank_account = models.CharField(
        max_length=100, 
        blank=True, 
        verbose_name="Bank Account Number"
    )
    bank_name = models.CharField(
        max_length=200, 
        blank=True, 
        verbose_name="Bank Name"
    )
    rib = models.CharField(
        max_length=23,  # RIB in Algeria is 23 digits
        blank=True,
        verbose_name="RIB",
        help_text="Relevé d'Identité Bancaire"
    )
    
    # Company Registration Details (Algeria specific)
    capital = models.DecimalField(
        max_digits=20, 
        decimal_places=2, 
        blank=True, 
        null=True,
        verbose_name="Company Capital"
    )
    rc = models.CharField(
        max_length=50, 
        blank=True, 
        verbose_name="RC Number",
        help_text="Registre de Commerce"
    )
    nif = models.CharField(
        max_length=50, 
        blank=True, 
        verbose_name="NIF Number",
        help_text="Numéro d'Identification Fiscale"
    )
    ai = models.CharField(
        max_length=50, 
        blank=True, 
        verbose_name="AI Number",
        help_text="Article d'Imposition"
    )
    nis = models.CharField(
        max_length=50, 
        blank=True, 
        verbose_name="NIS Number",
        help_text="Numéro d'Identification Statistique"
    )
    
    # Branding
    logo = models.ImageField(
        upload_to='company_logos/', 
        blank=True, 
        null=True
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    


    class Meta:
        verbose_name = "Company Settings"
        verbose_name_plural = "Company Settings"
        db_table = 'company_settings'
    
    def __str__(self):
        return self.company_name
    
    def clean(self):
        """Validate that only one instance exists"""
        if not self.pk and CompanySettings.objects.exists():
            raise ValidationError(
                "Only one Company Settings instance is allowed. "
                "Please edit the existing settings."
            )
    
    def save(self, *args, **kwargs):
        """Enforce singleton pattern and clear cache"""
        self.clean()
        super().save(*args, **kwargs)
        # Clear cache when settings are updated
        cache.delete('company_settings')
    
    def delete(self, *args, **kwargs):
        """Clear cache on deletion"""
        cache.delete('company_settings')
        super().delete(*args, **kwargs)
    
    @classmethod
    def load(cls):
        """
        Load company settings with caching.
        This is the recommended way to access company settings.
        """
        settings = cache.get('company_settings')
        if settings is None:
            settings = cls.objects.first()
            if settings:
                cache.set('company_settings', settings, 3600)  # Cache for 1 hour
        return settings
    
    @classmethod
    def get_company_details(cls):
        """Get company details as dictionary"""
        company = cls.load()
        if not company:
            return None
        
        return {
            'company_name': company.company_name,
            'secondary_name': company.secondary_name,
            'phone': company.phone,
            'email': company.email,
            'website': company.website,
            'address': company.address,
            'bank_account': company.bank_account,
            'bank_name': company.bank_name,
            'rib': company.rib,
            'capital': company.capital,
            'rc': company.rc,
            'nif': company.nif,
            'ai': company.ai,
            'nis': company.nis,
            'logo_url': company.logo.url if company.logo else None,
        }

