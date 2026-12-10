import logging
import random
import string
from datetime import date

from django.conf import settings
from django.core.mail import mail_admins, send_mail
from django.http import HttpResponseForbidden
from django.shortcuts import render
from django.template.loader import render_to_string
from django.utils.html import escape, strip_tags

logger = logging.getLogger('magazin_muzica')


def get_ip(request):
    str_lista_ip = request.META.get('HTTP_X_FORWARDED_FOR')
    if str_lista_ip:
        return str_lista_ip.split(',')[-1].strip()
    return request.META.get('REMOTE_ADDR')


def calculeaza_varsta(data_nasterii):
    azi = date.today()
    luni = (azi.year - data_nasterii.year) * 12 + azi.month - data_nasterii.month
    if azi.day < data_nasterii.day:
        luni -= 1
    return luni // 12, luni % 12


def cifre_control(litere, cifre):
    return f"{(sum(ord(c) for c in litere) * 7 + sum(int(c) for c in cifre)) % 97:02d}"


def genereaza_cod_cerere():
    litere = ''.join(random.choices(string.ascii_uppercase, k=3))
    cifre = ''.join(random.choices(string.digits, k=6))
    return f"{litere}-{cifre}-{cifre_control(litere, cifre)}"


def cod_cerere_valid(cod):
    parti = cod.split('-')
    if len(parti) != 3:
        return False
    litere, cifre, control = parti
    return (len(litere) == 3 and litere.isascii() and litere.isupper()
            and len(cifre) == 6 and cifre.isdigit() and control == cifre_control(litere, cifre))


def trimite_mail(subiect, template, context, destinatar):
    html = render_to_string(template, context)
    try:
        send_mail(subiect, strip_tags(html), None, [destinatar], html_message=html)
    except Exception as e:
        logger.error(f"E-mailul '{subiect}' către {destinatar} nu a putut fi trimis: {e!r}")


def mail_admini(subiect, text, html=None):
    html = f'<h1 style="color: red;">{escape(subiect)}</h1>' + (html or f'<p>{escape(text)}</p>')
    try:
        mail_admins(subiect, text, html_message=html)
    except Exception as e:
        logger.critical(f"E-mailul către administratori ('{subiect}') nu a putut fi trimis: {e!r}")


def raspuns_403(request, titlu='', mesaj_personalizat=''):
    request.session['nr_403'] = request.session.get('nr_403', 0) + 1
    logger.warning(f"Acces interzis (403) la {request.path} pentru {request.user}: {mesaj_personalizat}")
    return HttpResponseForbidden(render(request, 'magazin_muzica/403.html', {
        'titlu': titlu,
        'mesaj_personalizat': mesaj_personalizat,
        'nr_403': request.session['nr_403'],
        'n_max_403': settings.N_MAX_403,
    }))


def este_admin_site(user):
    return user.is_authenticated and user.groups.filter(name='Administratori_site').exists()
