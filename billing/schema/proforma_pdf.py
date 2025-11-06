import graphene
from graphene_django import DjangoObjectType
from billing.models import Proforma
from billing.actions.proforma_pdf import proforma_print_pdf_action
from uploads.generate_file import FileGenerationResult

class ProformaPdfResult(graphene.ObjectType):
    success = graphene.Boolean(required=True)
    instance = graphene.Field('billing.schema.proforma.ProformaType')
    message = graphene.String(required=True)
    filename = graphene.String()
    content_type = graphene.String()
    pdf_data = graphene.String() 

class PrintProformaPdf(graphene.Mutation):
    class Arguments:
        id = graphene.ID(required=True)

    Output = ProformaPdfResult

    def mutate(self, info, id, **kwargs):
        return proforma_print_pdf_action(None, info, id, **kwargs)
