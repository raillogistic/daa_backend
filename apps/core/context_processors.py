from .models import CompanySettings

def company_settings(request):
    """Make company settings available in all templates"""
    return {
        'company': CompanySettings.load()
    }
