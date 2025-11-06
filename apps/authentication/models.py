from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.conf import settings


class CustomUser(AbstractUser):
    """
    Custom User model with integrated profile settings and employee information.
    """
    email = models.EmailField(unique=True, blank=False)
    
    # Profile fields
    theme_mode = models.CharField(
        max_length=10,
        choices=[('light', 'Light'), ('dark', 'Dark')],
        default='light'
    )
    theme_color = models.CharField(max_length=50, default='blue', blank=True)
    layout_preference = models.CharField(
        max_length=10,
        choices=[('top', 'Top'), ('side', 'Side')],
        default='side'
    )
    allowed_pages = models.JSONField(default=list, blank=True)
    last_connected = models.DateTimeField(null=True, blank=True)
    
    # Employee fields (optional - user can be just a user or also an employee)
    employee_number = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True,
        verbose_name="Matricule",
        help_text="Employee number/matricule"
    )
    department = models.ForeignKey(
        'core.Department',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='employees',
        verbose_name="Département"
    )
    position = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="Poste",
        help_text="Employee position/title"
    )
    employee_active = models.BooleanField(
        default=True,
        verbose_name="Employé actif",
        help_text="Whether the employee is active"
    )
    is_direction_des_achat = models.BooleanField(
        default=False,
        verbose_name="Direction des Achats",
        help_text="User can see all purchase requests from all departments (DAA department)"
    )
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return self.get_full_name() or self.username
    
    @property
    def is_employee(self):
        """Check if user has employee information"""
        return bool(self.employee_number)
    
    @property
    def is_manager(self):
        """Check if user is a department manager"""
        if not self.is_employee:
            return False
        from apps.core.models import Department
        return Department.objects.filter(manager=self).exists()
    
    @property
    def desc(self):
        """Return full name for use in reference selects"""
        if self.is_employee and self.employee_number:
            return f"{self.get_full_name() or self.username} ({self.employee_number})"
        return self.get_full_name() or self.username