import json
import logging
import os
import random
import zipfile
from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mass_mail
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.html import escape

from .models import Accesare, IncercareLogare, Produs, Profil, Utilizator
from .utils import mail_admini

logger = logging.getLogger('magazin_muzica')


def sterge_utilizatori_neconfirmati():
    limita = timezone.now() - timedelta(minutes=settings.T_MINUTE_NECONFIRMAT)
    for u in Utilizator.objects.filter(email_confirmat=False, is_staff=False, date_joined__lt=limita):
        logger.warning(f"Task: utilizatorul {u.username} ({u.email}) a fost șters - e-mail neconfirmat")
        u.delete()


SFATURI = [
    'Schimbă corzile chitarei la 2-3 luni dacă cânți des.',
    'Ține pianul digital departe de calorifer și de lumina directă a soarelui.',
    'Acordează instrumentul înainte de fiecare repetiție, nu doar când „sună ciudat”.',
    'Șterge corzile cu o lavetă uscată după ce cânți - rezistă de două ori mai mult.',
    'Exersează cu metronomul: 10 minute pe zi fac o diferență mare.',
    'Verifică lunar pielea tobelor și strânge șuruburile uniform, în cruce.',
]


def newsletter():
    noutati = list(Produs.objects.order_by('-data_adaugare')[:3])
    limita = timezone.now() - timedelta(minutes=settings.X_MINUTE_NEWSLETTER)
    mesaje = []
    for u in Utilizator.objects.filter(date_joined__lt=limita).exclude(email=''):
        categorii_vazute = u.vizualizari.values_list('produs__categorie', flat=True)
        recomandari = Produs.objects.filter(categorie__in=categorii_vazute) if categorii_vazute else Produs.objects
        text = render_to_string('magazin_muzica/email/newsletter.txt', {
            'utilizator': u,
            'recomandari': recomandari.order_by('?')[:3],
            'noutati': noutati,
            'sfat': random.choice(SFATURI),
            'url_site': settings.URL_SITE,
        })
        mesaje.append(('Newsletter-ul săptămânii - Symphonia Music', text, None, [u.email]))
    send_mass_mail(mesaje)
    logger.info(f"Task: newsletter trimis către {len(mesaje)} utilizatori")


def curata_logari_esuate():
    limita = timezone.now() - timedelta(minutes=settings.MIN_INTERVAL_LOGARI)
    nr, _ = IncercareLogare.objects.filter(data__lt=limita).delete()
    for u in Utilizator.objects.filter(suspendat_pana_la__lt=timezone.now()):
        u.ridica_suspendarea()
    logger.info(f"Task: {nr} logări eșuate vechi au fost șterse")


def raport_stoc():
    produse = Produs.objects.filter(stoc__lt=settings.STOC_MIN).order_by('stoc')
    text = '\n'.join(f'{p.nume}: {p.stoc} buc.' for p in produse) or 'Toate produsele au stoc suficient.'
    html = '<ul>' + ''.join(f'<li>{escape(p.nume)}: <b>{p.stoc}</b> buc.</li>' for p in produse) + '</ul>'
    mail_admini('Raport săptămânal - produse cu stoc limitat', text, html)
    logger.info(f"Task: raport de stoc trimis ({len(produse)} produse cu stoc limitat)")


def arhiveaza_accesari():
    vechi = Accesare.objects.filter(data__lt=timezone.now() - timedelta(days=settings.V_ZILE_ARHIVARE))
    if not vechi.exists():
        return
    continut = json.dumps(list(vechi.values()), default=str, ensure_ascii=False, indent=2)

    os.makedirs(settings.DIR_ARHIVE, exist_ok=True)
    arhive = sorted(settings.DIR_ARHIVE.glob('accesari_*.zip'))
    if arhive and arhive[-1].stat().st_size <= settings.D_MAX_ARHIVA_KB * 1024:
        arhiva = arhive[-1]
    else:
        arhiva = settings.DIR_ARHIVE / f'accesari_{len(arhive) + 1:03d}.zip'
    with zipfile.ZipFile(arhiva, 'a', compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr(f'accesari_{timezone.localtime():%Y-%m-%d_%H-%M-%S}.json', continut)

    nr, _ = vechi.delete()
    logger.info(f"Task: {nr} accesări arhivate în {arhiva.name}")


def notifica_profil_incomplet():
    acum = timezone.now()
    for u in Utilizator.objects.all():
        profil = Profil.objects.filter(utilizator=u).first()
        incomplet = any(not getattr(profil, camp, None) for camp in settings.CAMPURI_PROFIL_IMPORTANTE)
        ultima = u.data_ultimei_notificari or u.date_joined
        if incomplet and acum - ultima >= timedelta(days=settings.NZL_ZILE):
            u.notificare_profil = True
            u.data_ultimei_notificari = acum
            u.save()
            logger.info(f"Task: notificare de profil incomplet pentru {u.username}")
