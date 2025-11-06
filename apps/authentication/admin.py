from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import AdminPasswordChangeForm
from django.utils.translation import gettext_lazy as _
from django.core.exceptions import PermissionDenied
from django.utils.html import format_html
from django.urls import reverse
from .models import CustomUser


# Define available pages for selection
AVAILABLE_PAGES = [
    {
        'path': '/dashboard',
        'name': 'Dashboard',
        'children': [
            {'path': '/dashboard', 'name': 'Dashboard'},
        ],
    },
    {
        'path': '/rotations',
        'name': 'Rotations',
        'children': [
            {'path': '/rotations/mrns', 'name': 'Mrns'},
            {'path': '/rotations/chargement', 'name': 'Chargement'},
            {'path': '/rotations/reception', 'name': 'Reception'},
        ],
    },
    {
        'path': '/conteneurs',
        'name': 'Conteneurs',
    },
    {
        'path': '/bareme',
        'name': 'Bareme',
    },
    {
        'path': '/facturation',
        'name': 'Facturation',
        'children': [
            {'path': '/facturation', 'name': 'Facturation'},
        ],
    },
    {
        'path': '/visites',
        'name': 'Visites',
        'children': [
            {'path': '/visites/ordinaire', 'name': 'Ordinaire'},
            {'path': '/visites/groupage', 'name': 'Groupage'},
        ],
    },
    {
        'path': '/documents',
        'name': 'Documents',
        'children': [
            {'path': '/documents/factures', 'name': 'Factures'},
            {'path': '/documents/proformas', 'name': 'Proformas'},
            {'path': '/documents/paiements', 'name': 'Paiements'},
            {'path': '/documents/prestations', 'name': 'Prestations'},
        ],
    },
    {
        'path': '/documentsgroupage',
        'name': 'Documents Groupage',
        'children': [
            {'path': '/documentsgroupage/factures', 'name': 'Factures Groupage'},
            {'path': '/documentsgroupage/proformas', 'name': 'Proformas Groupage'},
            {'path': '/documentsgroupage/bonsorties', 'name': 'Bons Sortie Groupage'},
        ],
    },
    {
        'path': '/dynamic-report',
        'name': 'Rapports Dynamiques',
    },
    {
        'path': '/references',
        'name': 'References',
    }
]


def flatten_pages_with_hierarchy(pages, prefix=""):
    """Flatten nested pages into a list with visual hierarchy"""
    result = []
    for page in pages:
        label = f"{prefix}{page['name']}"
        result.append((page["path"], label))
        if "children" in page and page["children"]:
            result.extend(flatten_pages_with_hierarchy(page["children"], prefix=prefix + "    "))
    return result


from django import forms


class AllowedPagesWidget(forms.SelectMultiple):
    """Custom widget that displays pages like Django's FilteredSelectMultiple"""
    
    @property
    def media(self):
        return forms.Media(
            js=[
                'admin/js/vendor/jquery/jquery.js',
                'admin/js/jquery.init.js',
                'admin/js/core.js',
                'admin/js/SelectBox.js',
                'admin/js/SelectFilter2.js',
            ],
        )
    
    def __init__(self, verbose_name, is_stacked=False, attrs=None, choices=()):
        self.verbose_name = verbose_name
        self.is_stacked = is_stacked
        super().__init__(attrs, choices)
    
    def render(self, name, value, attrs=None, renderer=None):
        if attrs is None:
            attrs = {}
        attrs['class'] = 'selectfilter'
        if self.is_stacked:
            attrs['class'] += 'stacked'
        output = super().render(name, value, attrs, renderer)
        return output


class CustomUserAdminForm(forms.ModelForm):
    """Custom form for User admin with allowed_pages as filtered select"""
    
    allowed_pages = forms.MultipleChoiceField(
        choices=flatten_pages_with_hierarchy(AVAILABLE_PAGES),
        widget=AllowedPagesWidget(verbose_name=_('allowed pages'), is_stacked=False),
        required=False,
        label=_('Allowed pages'),
        help_text=_('Hold down "Control", or "Command" on a Mac, to select more than one.'),
    )
    
    class Meta:
        model = CustomUser
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set initial value for allowed_pages if instance exists
        if self.instance and self.instance.pk:
            self.initial['allowed_pages'] = self.instance.allowed_pages or []


class CustomUserAdmin(BaseUserAdmin):
    form = CustomUserAdminForm
    change_password_form = AdminPasswordChangeForm
    
    list_display = (
        'username', 
        'email', 
        'first_name', 
        'last_name', 
        'get_employee_info',
        'get_department',
        'is_manager_display',
        'is_staff', 
        'is_active',
        'get_theme_mode',
        'get_allowed_pages_count',
        'password_change_button',  # Added password change button
    )
    
    list_filter = [
        'is_staff', 
        'is_superuser', 
        'is_active', 
        'groups',
        'theme_mode',
        'department',
        'employee_active',
    ]
    
    search_fields = ('username', 'first_name', 'last_name', 'email', 'employee_number')
    ordering = ('username',)
    filter_horizontal = ('groups', 'user_permissions',)
    
    def get_theme_mode(self, obj):
        """Display theme mode with color indicator"""
        if obj.theme_mode == 'dark':
            return '🌙 Dark'
        return '☀️ Light'
    get_theme_mode.short_description = 'Theme'
    get_theme_mode.admin_order_field = 'theme_mode'
    
    def password_change_button(self, obj):
        """Display a button to change password in list view"""
        if obj.pk:
            url = reverse('admin:auth_customuser_password_change', args=[obj.pk])
            return format_html(
                '<a class="button" href="{}" style="padding: 5px 10px; '
                'background: #417690; color: white; border-radius: 4px; '
                'text-decoration: none; font-size: 11px;">Change Password</a>',
                url
            )
        return "-"
    password_change_button.short_description = 'Password'
    password_change_button.allow_tags = True
    
    def get_urls(self):
        """Add custom URL for password change"""
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path(
                '<id>/password/',
                self.admin_site.admin_view(self.user_change_password),
                name='auth_customuser_password_change',
            ),
        ]
        return custom_urls + urls

    def get_allowed_pages_count(self, obj):
        """Display count of allowed pages"""
        if obj.is_superuser:
            return '✓ All Pages'
        
        pages = obj.allowed_pages if obj.allowed_pages else []
        count = len(pages)
        
        if count == 0:
            return '⚠️ No pages'
        elif count == 1:
            return '1 page'
        else:
            return f'{count} pages'
    
    get_allowed_pages_count.short_description = 'Page Access'

    fieldsets = (
        (None, {
            'fields': ('username', 'password')
        }),
        (_('Personal info'), {
            'fields': ('first_name', 'last_name', 'email')
        }),
        (_('Employee Information'), {
            'fields': ('employee_number', 'department', 'position', 'employee_active', 'is_direction_des_achat'),
            'description': _('Employee fields are optional. Fill them only if this user is also an employee. is_direction_des_achat allows user to see all purchase requests.'),
        }),
        (_('Profile Settings'), {
            'fields': ('theme_mode', 'theme_color', 'layout_preference'),
            'classes': ('collapse',),
        }),
        (_('Page Permissions'), {
            'fields': ('allowed_pages',),
            'description': _('Select which pages this user can access. Superusers have access to all pages regardless of this setting.'),
        }),
        (_('Permissions'), {
            'fields': (
                'is_active', 
                'is_staff', 
                'is_superuser', 
                'groups', 
                'user_permissions'
            ),
        }),
        (_('Important dates'), {
            'fields': ('last_login', 'date_joined', 'last_connected'),
            'classes': ('collapse',),
        }),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'username', 
                'email', 
                'password1', 
                'password2',
                'first_name',
                'last_name'
            ),
        }),
        (_('Employee Information (Optional)'), {
            'classes': ('wide', 'collapse'),
            'fields': ('employee_number', 'department', 'position', 'employee_active', 'is_direction_des_achat'),
        }),
        (_('Profile Settings'), {
            'classes': ('wide',),
            'fields': ('theme_mode', 'theme_color', 'layout_preference'),
        }),
        (_('Page Permissions'), {
            'classes': ('wide',),
            'fields': ('allowed_pages',),
        }),
    )
    
    readonly_fields = ('last_login', 'date_joined', 'last_connected')

    def get_employee_info(self, obj):
        """Display employee number if user is an employee"""
        if obj.is_employee:
            return f"{obj.employee_number} - {obj.position or 'N/A'}"
        return "-"
    get_employee_info.short_description = 'Employee Info'
    get_employee_info.admin_order_field = 'employee_number'
    
    def get_department(self, obj):
        """Display department name"""
        if obj.department:
            return obj.department.name
        return "-"
    get_department.short_description = 'Department'
    get_department.admin_order_field = 'department__name'
    
    def is_manager_display(self, obj):
        """Display if user is a manager"""
        if obj.is_manager:
            return format_html('<span style="color: #1890ff; font-weight: bold;">✓ Manager</span>')
        return "-"
    is_manager_display.short_description = 'Manager'

    def user_change_password(self, request, id, form_url=''):
        """View for changing user password"""
        from django.contrib.admin.options import IS_POPUP_VAR
        from django.contrib.auth import update_session_auth_hash
        from django.contrib import messages
        from django.http import HttpResponseRedirect
        from django.template.response import TemplateResponse
        from django.utils.html import escape

        user = self.get_object(request, id)
        if not self.has_change_permission(request, user):
            raise PermissionDenied

        if request.method == 'POST':
            form = self.change_password_form(user, request.POST)
            if form.is_valid():
                form.save()
                change_message = self.construct_change_message(request, form, None)
                self.log_change(request, user, change_message)
                msg = _('Password changed successfully.')
                messages.success(request, msg)
                update_session_auth_hash(request, form.user)
                return HttpResponseRedirect(
                    reverse(
                        '%s:%s_%s_change' % (
                            self.admin_site.name,
                            user._meta.app_label,
                            user._meta.model_name,
                        ),
                        args=(user.pk,),
                    )
                )
        else:
            form = self.change_password_form(user)

        fieldsets = [(None, {'fields': list(form.base_fields)})]
        adminForm = admin.helpers.AdminForm(form, fieldsets, {})

        context = {
            'title': _('Change password: %s') % escape(user.get_username()),
            'adminForm': adminForm,
            'form_url': form_url,
            'form': form,
            'is_popup': (IS_POPUP_VAR in request.POST or IS_POPUP_VAR in request.GET),
            'is_popup_var': IS_POPUP_VAR,
            'add': True,
            'change': False,
            'has_delete_permission': False,
            'has_change_permission': True,
            'has_absolute_url': False,
            'opts': self.model._meta,
            'original': user,
            'save_as': False,
            'show_save': True,
            **self.admin_site.each_context(request),
        }

        request.current_app = self.admin_site.name

        return TemplateResponse(
            request,
            self.change_user_password_template or
            'admin/auth/user/change_password.html',
            context,
        )


# Register the custom user model
admin.site.register(CustomUser, CustomUserAdmin)
