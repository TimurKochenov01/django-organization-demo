from contacts.models import ContactInfo
from directions.models import Direction
from requisites.models import Document, Requisites


def site_settings(request):
    return {
        "ORG": Requisites.load(),
        "CONTACTS": ContactInfo.load(),
        "DOCUMENTS": Document.objects.filter(is_active=True),
        "DIRECTIONS": Direction.objects.filter(is_active=True),
    }
