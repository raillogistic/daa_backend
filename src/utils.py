from io import BytesIO
import django_filters
from django.db import models
from django.http import HttpResponse
from django.template.loader import get_template
from django.conf import settings
from num2words import num2words
import math
try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False
    HTML = None
from rest_framework.pagination import PageNumberPagination
from django.apps import apps 
import sys 
from django.views.decorators.csrf import csrf_exempt
import json
from django.db.models import Q, Exists, OuterRef
from django.db import transaction
from collections import defaultdict
from rest_framework import serializers
from apps.core.models import CompanySettings
from rest_flex_fields import FlexFieldsModelSerializer
from decimal import Decimal
import logging
import datetime
from django.contrib.contenttypes.models import ContentType
try:
    from weasyprint import CSS
    CSS_AVAILABLE = True
except ImportError:
    CSS_AVAILABLE = False
    CSS = None
from django.conf import settings
from pathlib import Path
BASE_DIR = settings.BASE_DIR if hasattr(settings, 'BASE_DIR') else Path(__file__).resolve().parent.parent
from django.http import HttpResponse
import platform
import tempfile

can_delete = False if platform.system() == "Windows" else True


def write_doc(results, response):
    delete = False if platform.system() == "Windows" else True
    with tempfile.NamedTemporaryFile(delete=delete) as output:
        # for result in ress:
        output.write(results)
        output.flush()
        output = open(output.name, "+br")
        response.write(output.read())
    return response


class PdfGenerator:
    """
    Generate a PDF out of a rendered template, with the possibility to integrate nicely
    a header and a footer if provided.

    Notes:
    ------
    - When Weasyprint renders an html into a PDF, it goes though several intermediate steps.
      Here, in this class, we deal mostly with a box representation: 1 `Document` have 1 `Page`
      or more, each `Page` 1 `Box` or more. Each box can contain other box. Hence the recursive
      method `get_element` for example.
      For more, see:
      https://weasyprint.readthedocs.io/en/stable/hacking.html#dive-into-the-source
      https://weasyprint.readthedocs.io/en/stable/hacking.html#formatting-structure
    - Warning: the logic of this class relies heavily on the internal Weasyprint API. This
      snippet was written at the time of the release 47, it might break in the future.
    - This generator draws its inspiration and, also a bit of its implementation, from this
      discussion in the library github issues: https://github.com/Kozea/WeasyPrint/issues/92
    """

    OVERLAY_LAYOUT = "@page {size: A4 portrait;padding:0; margin:0;}"

    def __init__(
        self,
        main_html,
        header_html=None,
        footer_html=None,
        base_url=None,
        side_margin=0,
        extra_vertical_margin=40,
        annex=None,
    ):
        """
        Parameters
        ----------
        main_html: str
            An HTML file (most of the time a template rendered into a string) which represents
            the core of the PDF to generate.
        header_html: str
            An optional header html.
        footer_html: str
            An optional footer html.
        base_url: str
            An absolute url to the page which serves as a reference to Weasyprint to fetch assets,
            required to get our media.
        side_margin: int, interpreted in cm, by default 2cm
            The margin to apply on the core of the rendered PDF (i.e. main_html).
        extra_vertical_margin: int, interpreted in pixel, by default 30 pixels
            An extra margin to apply between the main content and header and the footer.
            The goal is to avoid having the content of `main_html` touching the header or the
            footer.
        """
        self.main_html = main_html
        self.header_html = header_html
        self.footer_html = footer_html
        self.base_url = base_url
        self.side_margin = side_margin
        self.extra_vertical_margin = extra_vertical_margin
        self.annex = annex

    def _compute_overlay_element(self, element: str):
        html = HTML(
            string=getattr(self, f"{element}_html"),
            base_url=self.base_url,
        )

        element_doc = html.render(stylesheets=[CSS(string=self.OVERLAY_LAYOUT)] if CSS_AVAILABLE and CSS else [])
        element_page = element_doc.pages[0]
        element_body = PdfGenerator.get_element(
            element_page._page_box.all_children(), "body"
        )
        element_body = element_body.copy_with_children(element_body.all_children())
        element_html = PdfGenerator.get_element(
            element_page._page_box.all_children(), element
        )

        if element == "header":
            element_height = getattr(element_html, "height")
        if element == "footer":
            print("xxxxxxxxxxxxxxxx")
            element_height = element_page.height - element_html.position_y
        return element_body, element_height

    def _apply_overlay_on_main(self, main_doc, header_body=None, footer_body=None):
        for page in main_doc.pages:
            page_body = PdfGenerator.get_element(page._page_box.all_children(), "body")

            if header_body:
                page_body.children += header_body.all_children()
            if footer_body:
                page_body.children += footer_body.all_children()

    @classmethod
    def join_pages(self, documents):
        all_pages = [page for document in documents for page in document.pages]
        return documents[0].copy(all_pages).write_pdf()

    def render_page(
        self,
    ):
        if self.header_html:
            header_body, header_height = self._compute_overlay_element("header")
        else:
            header_body, header_height = None, 0
        if self.footer_html:
            footer_body, footer_height = self._compute_overlay_element("footer")
        else:
            footer_body, footer_height = None, 0

        margins = "{header_size}px {side_margin} {footer_size}px {side_margin}".format(
            header_size=header_height + self.extra_vertical_margin,
            footer_size=footer_height + self.extra_vertical_margin,
            side_margin="1cm",
        )
        content_print_layout = "@page {size: A4 portrait; margin: %s;}" % margins

        html = HTML(
            string=self.main_html,
            base_url=self.base_url,
        )

        main_doc = html.render(stylesheets=[CSS(string=content_print_layout)] if CSS_AVAILABLE and CSS else [])

        if self.header_html or self.footer_html:
            self._apply_overlay_on_main(main_doc, header_body, footer_body)

        return main_doc

    def render_pdf(self, annex_doc, no_margin=False):
        """
        Returns
        -------
        pdf: a bytes sequence
            The rendered PDF.
        """
        if self.header_html:
            header_body, header_height = self._compute_overlay_element("header")
        else:
            header_body, header_height = None, 0
        if self.footer_html:
            footer_body, footer_height = self._compute_overlay_element("footer")
        else:
            footer_body, footer_height = None, 0

        margins = "{header_size}px {side_margin} {footer_size}px {side_margin}".format(
            header_size=header_height + self.extra_vertical_margin,
            footer_size=footer_height + self.extra_vertical_margin,
            side_margin="1cm",
        )
        if no_margin:
            content_print_layout = "@page {size: A4 portrait; margin: 0px;}"
        else:
            content_print_layout = "@page {size: A4 portrait; margin: %s;}" % margins

        html = HTML(
            string=self.main_html,
            base_url=self.base_url,
        )

        main_doc = html.render(stylesheets=[CSS(string=content_print_layout)] if CSS_AVAILABLE and CSS else [])

        if self.header_html or self.footer_html:
            self._apply_overlay_on_main(main_doc, header_body, footer_body)

        documents = [
            main_doc,
        ]
        documents.extend(annex_doc)
        all_pages = [page for document in documents for page in document.pages]
        pdf = documents[0].copy(all_pages).write_pdf()
        # pdf = main_doc.write_pdf()

        return pdf

    @staticmethod
    def get_element(boxes, element):
        """
        Given a set of boxes representing the elements of a PDF page in a DOM-like way, find the
        box which is named `element`.

        Look at the notes of the class for more details on Weasyprint insides.
        """
        for box in boxes:
            if box.element_tag == element:
                return box
            return PdfGenerator.get_element(box.all_children(), element)

def generate_pdf(
    request,
    context,
    header=None,
    main=None,
    filename="exported_file",
    no_margin=False,
):
    
    if header:
        header = render_to_string(header, context)
    
    main = render_to_string(
        main,
        {"context": context, },
    )

    annexes = []

    generator = PdfGenerator(
        main_html=main,
        header_html=header if header else None,
        base_url=os.path.join(BASE_DIR, "build"),
    )

    result = generator.render_pdf(
        annexes,
    )
    response = HttpResponse(content_type="application/pdf;")

    content = f"inline; filename={filename}.pdf"
    download = request.GET.get("download")
    if download:
        content = f"attachment; filename='{filename}.pdf'"
    response["Content-Disposition"] = content
    response["Content-Transfer-Encoding"] = "binary"

    # with tempfile.NamedTemporaryFile(delete=True) as output:
    #     output.write(result)
    #     output.flush()
    #     output = open(output.name, 'br')
    #     response.write(output.read())
    return write_doc(result, response)



logger = logging.getLogger(__name__)

class ContentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentType
        fields = '__all__'

class ModelPropertiesMixin(FlexFieldsModelSerializer):
    def to_representation(self, instance):
        data = super().to_representation(instance)
        property_data = {}
        properties = getattr(self.Meta, "properties", [])

        for name in properties:
            try:
                value = getattr(instance, name)
                logger.debug(f"Property {name}: value={value}, type={type(value)}")
                if value is None:
                    property_data[name] = None
                elif isinstance(value, (str, int, float, bool)):
                    property_data[name] = value
                elif isinstance(value, Decimal):
                    property_data[name] = str(value)
                elif isinstance(value, (datetime.date, datetime.datetime)):
                    property_data[name] = value.isoformat() if value else None
                else:
                    property_data[name] = str(value)
            except (AttributeError, TypeError) as e:
                # Handle cases where related field is None or doesn't exist
                logger.debug(f"Property {name} access failed on {instance}: {e}")
                property_data[name] = None
            except Exception as e:
                # Log other unexpected errors for debugging
                logger.error(f"Unexpected error accessing property {name} on {instance}: {e}")
                property_data[name] = None

        data.update(property_data)
        return data

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for prop in getattr(self.Meta, "properties", []):
            if not hasattr(self.Meta.model, prop):
                logger.warning(f"Property {prop} not found on {self.Meta.model.__name__}")

def getValue(current_object,item): 

    for attr_name in item["schema"]:
        try:
            current_object = getattr(current_object, attr_name)
        except: 
            current_object = "/"

    return current_object 

def excelGenerator(filtered_queryset, columns): 
    rows = [] 
    for item in filtered_queryset: 
        row = {}
        for col in columns:

            row[col["header"]] = getValue(item, col)
        
        rows.append(row)
    print(rows)
    return rows 

from django.http import JsonResponse

 
def decimalToText(sum): 
    decimal_part , integer_part = math.modf(sum)
    decimal_part = round(decimal_part,2)
    return num2words(int(integer_part), lang='fr') + " Dinar Algerien et " +  num2words(int(decimal_part * 100), lang='fr') + " Centime(s)"

class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 10000


def render_to_pdf(template_src, context_dict={}):
    if not WEASYPRINT_AVAILABLE:
        raise ImportError(
            "WeasyPrint is not installed. Please install it with: "
            "pip install weasyprint"
        )
    
    template = get_template(template_src)
    html = template.render(context_dict)

    # Generate PDF using weasyprint
    try:
        pdf_file = BytesIO()
        HTML(string=html, base_url=settings.BASE_DIR if hasattr(settings, 'BASE_DIR') else None).write_pdf(pdf_file)
        pdf_file.seek(0)
        return HttpResponse(pdf_file.getvalue(), content_type='application/pdf')
    except Exception as e:
        return None
 
 
def render_to_pdf_rest(template_src, context_dict={}):
    if not WEASYPRINT_AVAILABLE:
        raise ImportError(
            "WeasyPrint is not installed. Please install it with: "
            "pip install weasyprint"
        )
    
    template = get_template(template_src)
    html = template.render(context_dict)

    # Generate PDF using weasyprint
    try:
        pdf_file = BytesIO()
        HTML(string=html, base_url=settings.BASE_DIR if hasattr(settings, 'BASE_DIR') else None).write_pdf(pdf_file)
        pdf_file.seek(0)
        return pdf_file.getvalue()  # Return PDF content as bytes
    except Exception as e:
        return None

from io import BytesIO
from django.template.loader import get_template
from django.http import HttpResponse

from django.db.models import Q
import django_filters
from django.db import models


def generate_filter_set(selected_model):
    class DynamicFilterSetMeta(django_filters.filterset.FilterSetMetaclass):
        def __new__(cls, name, bases, attrs, **kwargs):
            new_class = super().__new__(cls, name, bases, attrs, **kwargs)

            # Add methods to handle the "in" lookup for related model ids dynamically
            for field in new_class.base_filters.values():
                if isinstance(field, django_filters.filters.BaseInFilter):
                    related_model = field.field.related_model
                    method_name = f'filter_{related_model.__name__.lower()}_ids'

                    def filter_related_model_ids(queryset, name, value, related_model=related_model):
                        return queryset.filter(**{f'{name}__id__in': value})

                    # Attach the "in" lookup handler to the DynamicFilterSet
                    setattr(new_class, method_name, filter_related_model_ids)

            return new_class
    
    class DynamicFilterSet(django_filters.FilterSet, metaclass=DynamicFilterSetMeta):
        class Meta:
            model = selected_model
            fields = []

    def add_filters(selected_model, prefix='', processed_models=None):
        if processed_models is None:
            processed_models = set()

        if selected_model in processed_models:
            return

        processed_models.add(selected_model)

        # Handle database fields
        for field in selected_model._meta.fields:
            filter_name = f'{prefix}{field.name}'
            label_base = field.verbose_name.capitalize() if field.verbose_name else field.name.replace('_', ' ').capitalize()

            if isinstance(field, models.ForeignKey):
                # For ForeignKey fields, determine the database field name
                # Django stores FK as {field}_id in the database
                if prefix:
                    # When we have a prefix (recursive call), use the full path
                    # e.g., if prefix='category__' and field='parent', filter_name='category__parent'
                    # then db_field_name should be 'category__parent_id'
                    db_field_name = f'{filter_name}_id'
                else:
                    # For root level FK fields (no prefix), use the _id suffix directly
                    # e.g., field='category' -> db_field_name='category_id'
                    db_field_name = f'{field.name}_id'
                
                # Add direct filter by field name (e.g., category=1 filters by category_id=1)
                # This allows filtering like ?category=1 in the API
                DynamicFilterSet.base_filters[filter_name] = django_filters.NumberFilter(
                    field_name=db_field_name,
                    lookup_expr='exact',
                    label=f"{label_base} (ID)"
                )
                # Recursive call for related fields (e.g., category__name, document_type__name)
                # This creates filters like category__name, category__reference, etc.
                # It also handles nested ForeignKeys if the related model has them
                add_filters(field.related_model, f'{filter_name}__', processed_models)
                # Add "in" filter for multiple IDs (e.g., category__in=1,2,3)
                DynamicFilterSet.base_filters[f'{filter_name}__in'] = django_filters.BaseInFilter(
                    field_name=db_field_name,
                    lookup_expr='in',
                    label=f"{label_base} (in list)"
                )
                DynamicFilterSet.base_filters[f'{filter_name}__not_in'] = django_filters.BaseInFilter(
                    field_name=db_field_name,
                    lookup_expr='in',
                    exclude=True,
                    label=f"{label_base} (not in list)"
                )
            else:
                if isinstance(field, models.CharField):
                    DynamicFilterSet.base_filters[filter_name + '__icontains'] = django_filters.CharFilter(
                        field_name=filter_name, lookup_expr='icontains',
                        label=f"{label_base} (contains, case-insensitive)"
                    )
                    DynamicFilterSet.base_filters[filter_name + '__not_icontains'] = django_filters.CharFilter(
                        field_name=filter_name, lookup_expr='icontains',
                        exclude=True,
                        label=f"{label_base} (does not contain, case-insensitive)"
                    )
                    DynamicFilterSet.base_filters[filter_name + '__exact'] = django_filters.CharFilter(
                        field_name=filter_name, lookup_expr='exact',
                        label=f"{label_base} (exact, case-sensitive)"
                    )
                    DynamicFilterSet.base_filters[filter_name + '__not_exact'] = django_filters.CharFilter(
                        field_name=filter_name, lookup_expr='exact',
                        exclude=True,
                        label=f"{label_base} (not exact, case-sensitive)"
                    )

                    if field.choices:
                        DynamicFilterSet.base_filters[f'{filter_name}__in'] = django_filters.BaseInFilter(
                            field_name=filter_name,
                            lookup_expr='in',
                            label=f"{label_base} (in list)"
                        )
                        DynamicFilterSet.base_filters[f'{filter_name}__not_in'] = django_filters.BaseInFilter(
                            field_name=filter_name,
                            lookup_expr='in',
                            exclude=True,
                            label=f"{label_base} (not in list)"
    )
                elif isinstance(field, (models.FloatField, models.DecimalField, models.IntegerField)):
                    DynamicFilterSet.base_filters[filter_name] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='exact',
                        label=label_base
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__not'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='exact',
                        exclude=True,
                        label=f"{label_base} (not equal)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__gt'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='gt',
                        label=f"{label_base} (greater than)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__lt'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='lt',
                        label=f"{label_base} (less than)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__gte'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='gte',
                        label=f"{label_base} (greater than or equal)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__lte'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='lte',
                        label=f"{label_base} (less than or equal)"
                    )

                elif isinstance(field, models.DateTimeField):
                    DynamicFilterSet.base_filters[f'{filter_name}__date'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='date',
                        label=f"{label_base} (date is)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__not_date'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='date',
                        exclude=True,
                        label=f"{label_base} (date is not)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__date__gt'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='date__gt',
                        label=f"{label_base} (date after)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__date__lt'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='date__lt',
                        label=f"{label_base} (date before)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__date__gte'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='date__gte',
                        label=f"{label_base} (date on or after)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__date__lte'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='date__lte',
                        label=f"{label_base} (date on or before)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__year'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='year',
                        label=f"{label_base} (year is)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__year__not'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='year',
                        exclude=True,
                        label=f"{label_base} (year is not)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__month'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='month',
                        label=f"{label_base} (month is)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__month__not'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='month',
                        exclude=True,
                        label=f"{label_base} (month is not)"
                    )

                elif isinstance(field, models.DateField):
                    DynamicFilterSet.base_filters[filter_name] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='exact',
                        label=label_base
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__not'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='exact',
                        exclude=True,
                        label=f"{label_base} (not equal)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__gt'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='gt',
                        label=f"{label_base} (after)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__lt'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='lt',
                        label=f"{label_base} (before)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__gte'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='gte',
                        label=f"{label_base} (on or after)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__lte'] = django_filters.DateFilter(
                        field_name=filter_name, lookup_expr='lte',
                        label=f"{label_base} (on or before)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__year'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='year',
                        label=f"{label_base} (year is)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__year__not'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='year',
                        exclude=True,
                        label=f"{label_base} (year is not)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__month'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='month',
                        label=f"{label_base} (month is)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__month__not'] = django_filters.NumberFilter(
                        field_name=filter_name, lookup_expr='month',
                        exclude=True,
                        label=f"{label_base} (month is not)"
                    )

                elif isinstance(field, models.BooleanField):
                    DynamicFilterSet.base_filters[filter_name] = django_filters.BooleanFilter(
                        field_name=filter_name,
                        label=label_base
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__not'] = django_filters.BooleanFilter(
                        field_name=filter_name,
                        exclude=True,
                        label=f"{label_base} (not)"
                    )
                else:
                    DynamicFilterSet.base_filters[filter_name + '__icontains'] = django_filters.CharFilter(
                        field_name=filter_name, lookup_expr='icontains',
                        label=f"{label_base} (contains, case-insensitive)"
                    )
                    DynamicFilterSet.base_filters[filter_name + '__not_icontains'] = django_filters.CharFilter(
                        field_name=filter_name, lookup_expr='icontains',
                        exclude=True,
                        label=f"{label_base} (does not contain, case-insensitive)"
                    )
                    DynamicFilterSet.base_filters[filter_name + '__exact'] = django_filters.CharFilter(
                        field_name=filter_name, lookup_expr='exact',
                        label=f"{label_base} (exact, case-sensitive)"
                    )
                    DynamicFilterSet.base_filters[filter_name + '__not_exact'] = django_filters.CharFilter(
                        field_name=filter_name, lookup_expr='exact',
                        exclude=True,
                        label=f"{label_base} (not exact, case-sensitive)"
                    )

                if not isinstance(field, models.BooleanField):
                    DynamicFilterSet.base_filters[f'{filter_name}__isnull'] = django_filters.BooleanFilter(
                        field_name=filter_name, lookup_expr='isnull',
                        label=f"{label_base} (is null)"
                    )
                    DynamicFilterSet.base_filters[f'{filter_name}__isnotnull'] = django_filters.BooleanFilter(
                        field_name=filter_name, lookup_expr='isnull',
                        exclude=True,
                        label=f"{label_base} (is not null)"
                    )

        # Handle model properties
        for attr_name in dir(selected_model):
            attr = getattr(selected_model, attr_name)
            if isinstance(attr, property):
                filter_name = f'{prefix}{attr_name}'
                label_base = attr_name.replace('_', ' ').capitalize()

                # Assume property returns a string, number, boolean, or date for filtering
                # Create a custom filter method for the property
                def create_property_filter(attr_name, lookup_type, exclude=False):
                    def filter_property(queryset, name, value):
                        # Iterate over queryset and filter based on property value
                        filtered_ids = []
                        for obj in queryset:
                            prop_value = getattr(obj, attr_name)
                            if lookup_type == 'exact' and prop_value == value:
                                filtered_ids.append(obj.pk)
                            elif lookup_type == 'icontains' and isinstance(prop_value, str) and value.lower() in str(prop_value).lower():
                                filtered_ids.append(obj.pk)
                            elif lookup_type == 'gt' and prop_value is not None and prop_value > value:
                                filtered_ids.append(obj.pk)
                            elif lookup_type == 'lt' and prop_value is not None and prop_value < value:
                                filtered_ids.append(obj.pk)
                            elif lookup_type == 'gte' and prop_value is not None and prop_value >= value:
                                filtered_ids.append(obj.pk)
                            elif lookup_type == 'lte' and prop_value is not None and prop_value <= value:
                                filtered_ids.append(obj.pk)
                        if exclude:
                            return queryset.exclude(pk__in=filtered_ids)
                        return queryset.filter(pk__in=filtered_ids)

                    return filter_property

                # Add filters based on assumed property type
                # For simplicity, assume properties are strings, numbers, or booleans
                DynamicFilterSet.base_filters[f'{filter_name}__exact'] = django_filters.CharFilter(
                    method=create_property_filter(attr_name, 'exact'),
                    label=f"{label_base} (exact)"
                )
                DynamicFilterSet.base_filters[f'{filter_name}__not_exact'] = django_filters.CharFilter(
                    method=create_property_filter(attr_name, 'exact', exclude=True),
                    label=f"{label_base} (not exact)"
                )

                # Add icontains for string-like properties
                DynamicFilterSet.base_filters[f'{filter_name}__icontains'] = django_filters.CharFilter(
                    method=create_property_filter(attr_name, 'icontains'),
                    label=f"{label_base} (contains, case-insensitive)"
                )
                DynamicFilterSet.base_filters[f'{filter_name}__not_icontains'] = django_filters.CharFilter(
                    method=create_property_filter(attr_name, 'icontains', exclude=True),
                    label=f"{label_base} (does not contain, case-insensitive)"
                )

                # Add numeric comparisons (assuming property could return numbers)
                DynamicFilterSet.base_filters[f'{filter_name}__gt'] = django_filters.NumberFilter(
                    method=create_property_filter(attr_name, 'gt'),
                    label=f"{label_base} (greater than)"
                )
                DynamicFilterSet.base_filters[f'{filter_name}__lt'] = django_filters.NumberFilter(
                    method=create_property_filter(attr_name, 'lt'),
                    label=f"{label_base} (less than)"
                )
                DynamicFilterSet.base_filters[f'{filter_name}__gte'] = django_filters.NumberFilter(
                    method=create_property_filter(attr_name, 'gte'),
                    label=f"{label_base} (greater than or equal)"
                )
                DynamicFilterSet.base_filters[f'{filter_name}__lte'] = django_filters.NumberFilter(
                    method=create_property_filter(attr_name, 'lte'),
                    label=f"{label_base} (less than or equal)"
                )

                # Add boolean filter (assuming property could return boolean)
                DynamicFilterSet.base_filters[filter_name] = django_filters.BooleanFilter(
                    method=create_property_filter(attr_name, 'exact'),
                    label=f"{label_base}"
                )
                DynamicFilterSet.base_filters[f'{filter_name}__not'] = django_filters.BooleanFilter(
                    method=create_property_filter(attr_name, 'exact', exclude=True),
                    label=f"{label_base} (not)"
                )

    add_filters(selected_model)

    # Handle reverse one-to-one relations
    for related_object in selected_model._meta.related_objects:
        if hasattr(related_object, 'one_to_one') and related_object.one_to_one:
            # This is a reverse one-to-one relationship
            related_name = related_object.get_accessor_name()
            related_model = related_object.related_model
            
            filter_name = related_name
            label_base = related_name.replace('_', ' ').capitalize()
            
            # Add existence filters for the reverse one-to-one relation
            DynamicFilterSet.base_filters[f'{filter_name}__isnull'] = django_filters.BooleanFilter(
                field_name=filter_name, lookup_expr='isnull',
                label=f"{label_base} (is null)"
            )
            DynamicFilterSet.base_filters[f'{filter_name}__isnotnull'] = django_filters.BooleanFilter(
                field_name=filter_name, lookup_expr='isnull',
                exclude=True,
                label=f"{label_base} (is not null)"
            )
            
            # Add filters for fields in the related model
            add_filters(related_model, f'{filter_name}__', set())

    # Custom OR filter for status
    def filter_title_or(queryset, name, value):
        values = value.split(',')
        filters = Q()
        for val in values:
            filters |= Q(**{f'status__icontains': val.strip()})
        return queryset.filter(filters)

    def filter_title_not_or(queryset, name, value):
        values = value.split(',')
        filters = Q()
        for val in values:
            filters |= Q(**{f'status__icontains': val.strip()})
        return queryset.exclude(filters)

    DynamicFilterSet.base_filters['status__or'] = django_filters.CharFilter(
        method=filter_title_or,
        label='Status (OR, contains, comma-separated)'
    )
    DynamicFilterSet.base_filters['status__not_or'] = django_filters.CharFilter(
        method=filter_title_not_or,
        label='Status (NOT OR, does not contain any of, comma-separated)'
    )

    return DynamicFilterSet

def get_filters(model):
    filter_set = generate_filter_set(model)
    filter_set_instance = filter_set()
    return filter_set_instance.base_filters

# def generate_filter_set(selected_model):

# def generate_filter_set(selected_model):

#     class DynamicFilterSetMeta(django_filters.filterset.FilterSetMetaclass):
#         def __new__(cls, name, bases, attrs, **kwargs):
#             new_class = super().__new__(cls, name, bases, attrs, **kwargs)

#             # Add methods to handle the "in" lookup for related model ids dynamically
#             for field in new_class.base_filters.values():
#                 if isinstance(field, django_filters.filters.BaseInFilter):
#                     related_model = field.field.related_model
#                     method_name = f'filter_{related_model.__name__.lower()}_ids'

#                     def filter_related_model_ids(queryset, name, value, related_model=related_model):
#                         return queryset.filter(**{f'{name}__id__in': value})


#                     # Attach the "in" lookup handler to the DynamicFilterSet
#                     setattr(new_class, method_name, filter_related_model_ids)

#             return new_class
    
#     class DynamicFilterSet(django_filters.FilterSet,metaclass=DynamicFilterSetMeta):
#         class Meta:
#             model = selected_model
#             fields = []


#     def add_filters(selected_model, prefix='', processed_models=None):
        
#         if processed_models is None:
#             processed_models = set()

#         if selected_model in processed_models:
#             return

#         processed_models.add(selected_model)

#         for field in selected_model._meta.fields:
#             filter_name = f'{prefix}{field.name}'
#             label_base = field.verbose_name.capitalize() if field.verbose_name else field.name.replace('_', ' ').capitalize()

#             if isinstance(field, models.ForeignKey):
#                 # Recursive call for related fields
#                 add_filters(field.related_model, f'{filter_name}__',processed_models)
#                 # Add an "in" lookup for related model ids
#                 DynamicFilterSet.base_filters[f'{filter_name}__in'] = django_filters.BaseInFilter(
#                     field_name=f'{filter_name}__id',
#                     lookup_expr='in',
#                     label=f"{label_base} (in list)"
#                 )
#             else:
#                 if isinstance(field, models.CharField):
#                     DynamicFilterSet.base_filters[filter_name + '__icontains'] = django_filters.CharFilter(
#                         field_name=filter_name, lookup_expr='icontains',
#                         label=f"{label_base} (contains, case-insensitive)"
#                     )
#                     DynamicFilterSet.base_filters[filter_name + '__exact'] = django_filters.CharFilter(
#                         field_name=filter_name, lookup_expr='exact',
#                         label=f"{label_base} (exact, case-sensitive)"
#                     )

#                 elif isinstance(field, models.FloatField) or isinstance(field, models.DecimalField) or isinstance(field, models.IntegerField):
#                     DynamicFilterSet.base_filters[filter_name] = django_filters.NumberFilter(
#                         field_name=filter_name, lookup_expr='exact',
#                         label=label_base
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__gt'] = django_filters.NumberFilter(
#                         field_name=filter_name, lookup_expr='gt',
#                         label=f"{label_base} (greater than)"
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__lt'] = django_filters.NumberFilter(
#                         field_name=filter_name, lookup_expr='lt',
#                         label=f"{label_base} (less than)"
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__gte'] = django_filters.NumberFilter(
#                         field_name=filter_name, lookup_expr='gte',
#                         label=f"{label_base} (greater than or equal)"
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__lte'] = django_filters.NumberFilter(
#                         field_name=filter_name, lookup_expr='lte',
#                         label=f"{label_base} (less than or equal)"
#                     )
#                 elif isinstance(field, models.DateTimeField):
#                     DynamicFilterSet.base_filters[f'{filter_name}__date'] = django_filters.DateFilter(
#                         field_name=filter_name, lookup_expr='date',
#                         label=f"{label_base} (date is)"
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__date__gt'] = django_filters.DateFilter(
#                         field_name=filter_name, lookup_expr='date__gt',
#                         label=f"{label_base} (date after)"
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__date__lt'] = django_filters.DateFilter(
#                         field_name=filter_name, lookup_expr='date__lt',
#                         label=f"{label_base} (date before)"
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__date__gte'] = django_filters.DateFilter(
#                         field_name=filter_name, lookup_expr='date__gte',
#                         label=f"{label_base} (date on or after)"
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__date__lte'] = django_filters.DateFilter(
#                         field_name=filter_name, lookup_expr='date__lte',
#                         label=f"{label_base} (date on or before)"
#                     )
#                 elif isinstance(field, models.DateField):
#                     DynamicFilterSet.base_filters[filter_name] = django_filters.DateFilter(
#                         field_name=filter_name, lookup_expr='exact',
#                         label=label_base
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__gt'] = django_filters.DateFilter(
#                         field_name=filter_name, lookup_expr='gt',
#                         label=f"{label_base} (after)"
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__lt'] = django_filters.DateFilter(
#                         field_name=filter_name, lookup_expr='lt',
#                         label=f"{label_base} (before)"
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__gte'] = django_filters.DateFilter(
#                         field_name=filter_name, lookup_expr='gte',
#                         label=f"{label_base} (on or after)"
#                     )
#                     DynamicFilterSet.base_filters[f'{filter_name}__lte'] = django_filters.DateFilter(
#                         field_name=filter_name, lookup_expr='lte',
#                         label=f"{label_base} (on or before)"
#                     )

#                 elif isinstance(field, models.BooleanField):
#                     DynamicFilterSet.base_filters[filter_name] = django_filters.BooleanFilter(
#                         field_name=filter_name,
#                         label=label_base
#                     )
#                 else: # Default for other field types, e.g. TextField, EmailField
#                     DynamicFilterSet.base_filters[filter_name + '__icontains'] = django_filters.CharFilter(
#                         field_name=filter_name, lookup_expr='icontains',
#                         label=f"{label_base} (contains, case-insensitive)"
#                     )
#                     DynamicFilterSet.base_filters[filter_name + '__exact'] = django_filters.CharFilter(
#                         field_name=filter_name, lookup_expr='exact',
#                         label=f"{label_base} (exact, case-sensitive)"
#                     )
  
#                 if not isinstance(field, models.BooleanField):
#                     DynamicFilterSet.base_filters[f'{filter_name}__isnull'] = django_filters.BooleanFilter(
#                         field_name=filter_name, lookup_expr='isnull',
#                         label=f"{label_base} (is null)"
#                     )
                    
#         # Check for app-specific custom filters
#         try:
#             # Determine which app this model belongs to
#             app_label = selected_model._meta.app_label
#             model_name = selected_model._meta.model_name
            
#             # Dynamically import the app's filters module
#             try:
#                 # First attempt with direct app name
#                 filters_module = __import__(f"{app_label}.filters", fromlist=['*'])
#             except ImportError:
#                 # Try with backend.app_name path
#                 try:
#                     filters_module = __import__(f"backend.{app_label}.filters", fromlist=['*'])
#                 except ImportError:
#                     # No filters module found for this app
#                     filters_module = None
            
#             # If we found a filters module, look for model-specific custom filters
#             if filters_module:
#                 # Look for a function named register_MODEL_custom_filters
#                 custom_filters_func = getattr(filters_module, f"register_{model_name}_custom_filters", None)
                
#                 if custom_filters_func and callable(custom_filters_func):
#                     # Call the function, passing the DynamicFilterSet class to allow it to register filters
#                     custom_filters_func(DynamicFilterSet)
#         except (ImportError, AttributeError) as e:
#             # Unable to import app-specific filters, log if needed
#             pass
#     add_filters(selected_model)

#     # Expmale of usage : http://localhost:8000/order/api/note/?category__or=VIANDE,BOISSON,SALADE
#     #In this exmple we are trying to request the categories where category is equale to VIANDE OR BOISSON OR SAlADE 
#     def filter_title_or(queryset, name, value):
#         values = value.split(',')  # Split input into a list of values
#         filters = Q()  # Initialize an empty Q object

#         for val in values:
#             filters |= Q(**{f'status__icontains': val.strip()})

#         return queryset.filter(filters)

#     # Add the custom filter to DynamicFilterSet
#     DynamicFilterSet.base_filters['status__or'] = django_filters.CharFilter(
#         method=filter_title_or,
#         label='Status (OR, contains, comma-separated)'
#     )


#     return DynamicFilterSet


# def get_filters(model):
#     filter_set  = generate_filter_set(model)
#     filter_set_instance = filter_set()
#     filters = filter_set_instance.base_filters
#     return filters


from django.shortcuts import render
from django.http import HttpResponse
from django.template.loader import render_to_string

def render_to_pdf(template_src, context_dict={}):
    if not WEASYPRINT_AVAILABLE:
        raise ImportError(
            "WeasyPrint is not installed. Please install it with: "
            "pip install weasyprint"
        )
    
    template = get_template(template_src)
    html = template.render(context_dict)

    # Generate PDF using weasyprint
    try:
        pdf_file = BytesIO()
        HTML(string=html, base_url=settings.BASE_DIR if hasattr(settings, 'BASE_DIR') else None).write_pdf(pdf_file)
        pdf_file.seek(0)
        return HttpResponse(pdf_file.getvalue(), content_type='application/pdf')
    except Exception as e:
        return None

from django.templatetags.static import static

import os
import base64
import mimetypes
from django.conf import settings


def getCompanyLogoUrl():
    company = CompanySettings.objects.first()
    logo_data_uri = ""

    if company and company.logo:
        # Get the absolute file path to the logo
        logo_path = os.path.join(settings.MEDIA_ROOT, company.logo.name)
        
        # Make sure the path exists and is accessible
        if os.path.exists(logo_path):
            # Determine the MIME type based on file extension
            mime_type, _ = mimetypes.guess_type(logo_path)
            if not mime_type:
                mime_type = 'image/png'  # Default to PNG if can't determine
            
            # Read the image file and convert to base64
            try:
                with open(logo_path, 'rb') as img_file:
                    encoded_logo = base64.b64encode(img_file.read()).decode('utf-8')
                    logo_data_uri = f"data:{mime_type};base64,{encoded_logo}"
            except Exception as e:
                print(f"Warning: Could not read logo file: {str(e)}")
        else:
            print(f"Warning: Logo file not found at {logo_path}")
    
    return logo_data_uri