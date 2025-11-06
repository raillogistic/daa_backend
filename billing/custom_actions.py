import graphene
from src.dynamic_api import register_custom_action
from billing.actions.facture_pdf import facture_print_pdf_action
from billing.actions.proforma_pdf import proforma_print_pdf_action
from billing.actions.generate_proforma import generate_proforma_action,generate_proforma_input_fields,generate_proforma_output_fields
from billing.actions.validate_proforma import validate_proforma_action,validate_proforma_input_fields,validate_proforma_output_fields
from billing.actions.create_proforma_groupage import create_proforma_groupage_action, create_proforma_groupage_input_fields, create_proforma_groupage_output_fields
from billing.actions.proforma_groupage_pdf import proforma_groupage_print_pdf_action

# Define output fields for print_pdf action
print_pdf_output_fields = {
    'success': graphene.Boolean(description="Whether the print action was successful"),
    'filename': graphene.String(description="Filename of the generated PDF"),
    'content_type': graphene.String(description="Content type of the generated file"),
    'pdf_data': graphene.String(description="Base64 encoded PDF data"),
    'message': graphene.String(description="Status message")
}


# Register the print_pdf action for Facture
register_custom_action(
    model_name='Facture', 
    action_name='print_pdf', 
    action_function=facture_print_pdf_action,
    input_fields={},
    output_fields=print_pdf_output_fields
)

# Register the print_pdf action for Proforma
register_custom_action(
    model_name='Proforma', 
    action_name='print_pdf', 
    action_function=proforma_print_pdf_action,
    input_fields={},
    output_fields=print_pdf_output_fields
)

# Register the generate_proforma action for Proforma
register_custom_action(
    model_name='Proforma',
    action_name='generate_proforma',
    action_function=generate_proforma_action,
    input_fields=generate_proforma_input_fields,
    output_fields=generate_proforma_output_fields
)

# === Validate Proforma (Convert Proforma to Facture) ===

# Register the validate_proforma custom action
register_custom_action(
    model_name='Proforma',
    action_name='validate_proforma',
    action_function=validate_proforma_action,
    input_fields=validate_proforma_input_fields,
    output_fields=validate_proforma_output_fields
)

# Register the GenerateProformaGroupage action
register_custom_action(
    model_name='ProformaGroupage',
    action_name='GenerateProformaGroupage',
    action_function=create_proforma_groupage_action,
    input_fields=create_proforma_groupage_input_fields,
    output_fields=create_proforma_groupage_output_fields
)

# Register the print_pdf action for ProformaGroupage
register_custom_action(
    model_name='ProformaGroupage', 
    action_name='print_pdf', 
    action_function=proforma_groupage_print_pdf_action,
    input_fields={},
    output_fields=print_pdf_output_fields
)