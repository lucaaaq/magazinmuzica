from django.conf import settings
from django.db.models import Count

from .models import Categorie
from .utils import este_admin_site


def date_globale_site(request):
    return {
        'date_firma': settings.DATE_FIRMA,
        'ip_utilizator': getattr(request, 'ip_client', ''),
        'categorii_meniu': Categorie.objects.annotate(nr_produse=Count('produse')).filter(nr_produse__gt=0),
        'este_admin_site': este_admin_site(request.user),
        'stoc_min': settings.STOC_MIN,
    }
