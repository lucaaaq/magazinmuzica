import logging

from django.contrib import messages
from django.urls import reverse
from django.utils.html import format_html

from .models import Accesare
from .utils import get_ip

logger = logging.getLogger('magazin_muzica')


class AccesareMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.ip_client = get_ip(request)

        if request.path.startswith('/magazin_muzica/'):
            request.accesare = Accesare.objects.create(
                ip_client=request.ip_client,
                url=request.get_full_path(),
                parametri=dict(request.GET.lists()),
                utilizator=request.user if request.user.is_authenticated else None,
            )
            print(request.accesare)
            logger.debug(f"Accesare: {request.accesare}")

        if request.user.is_authenticated and request.user.notificare_profil:
            messages.warning(request, format_html(
                'Profilul tău nu este complet (data nașterii, instrumentul preferat). '
                '<a href="{}">Actualizează date</a>', reverse('magazin_muzica:editeaza_profil')))
            request.user.notificare_profil = False
            request.user.save(update_fields=['notificare_profil'])

        return self.get_response(request)
