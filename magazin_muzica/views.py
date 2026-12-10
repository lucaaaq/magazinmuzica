import json
import logging
import os
import re
import time
from collections import Counter
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.models import Permission
from django.core.mail import send_mass_mail
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.html import escape
from django.utils.text import slugify

from .forms import ContactForm, FiltruProduseForm, ProdusForm, PromotieForm
from .models import (Accesare, Brand, Categorie, Departament, MagazinFizic, Produs, TipMesaj, Utilizator,
                     Vizualizare)
from .utils import calculeaza_varsta, este_admin_site, mail_admini, raspuns_403

logger = logging.getLogger('magazin_muzica')
PORNIRE_SERVER = timezone.now()


def pagina_eroare(request, mesaj):
    return render(request, 'magazin_muzica/eroare.html', {'mesaj': mesaj}, status=404)


def index(request):
    return render(request, 'magazin_muzica/index.html')


def despre(request):
    return render(request, 'magazin_muzica/despre.html')


def istoric(request):
    return render(request, 'magazin_muzica/istoric.html')


def cos_virtual(request):
    return render(request, 'magazin_muzica/in_lucru.html')


def info(request):
    if not este_admin_site(request.user):
        return raspuns_403(request, 'Acces restricționat', 'Doar administratorii site-ului pot vedea /info.')
    tip = request.GET.get('data')
    sectiune_data = request.accesare.calculeaza_data(tip=tip if tip in ('zi', 'timp') else 'tot')
    return render(request, 'magazin_muzica/info.html', {'sectiune_data': sectiune_data})


def log(request):
    if not este_admin_site(request.user):
        return raspuns_403(request, 'Acces restricționat', 'Doar administratorii site-ului pot vedea /log.')
    toate = list(Accesare.objects.all())
    accesari = toate
    eroare = None

    iduri = [int(x) for grup in request.GET.getlist('iduri') for x in grup.split(',') if x.strip().isdigit()]
    if iduri:
        if request.GET.get('dubluri') != 'true':
            iduri = list(dict.fromkeys(iduri))
        dupa_id = {a.id: a for a in toate}
        accesari = [dupa_id[i] for i in iduri if i in dupa_id]

    ultimele = request.GET.get('ultimele')
    if ultimele is not None:
        if not ultimele.isdigit():
            eroare = 'Parametrul „ultimele” trebuie să fie un număr întreg.'
        elif int(ultimele) > len(toate):
            eroare = f"Exista doar {len(toate)} accesari fata de {ultimele} accesari cerute"
        else:
            accesari = toate[len(toate) - int(ultimele):]

    coloane_posibile = ['id', 'ip_client', 'url', 'parametri', 'data', 'utilizator']
    tabel = request.GET.get('tabel', '')
    coloane = coloane_posibile if tabel == 'tot' else [c for c in tabel.split(',') if c in coloane_posibile]
    randuri = [[getattr(a, c) for c in coloane] for a in accesari]

    contor_pagini = Counter(a.pagina() for a in toate).most_common()
    return render(request, 'magazin_muzica/log.html', {
        'accesari': accesari,
        'eroare': eroare,
        'afisare': request.GET.get('accesari'),
        'nr_de_la_pornire': Accesare.objects.filter(data__gte=PORNIRE_SERVER).count(),
        'parametri': list(request.GET.keys()),
        'coloane': coloane,
        'randuri': randuri,
        'cea_mai_accesata': contor_pagini[0],
        'cea_mai_putin_accesata': contor_pagini[-1],
    })


def accesare(request, id):
    return render(request, 'magazin_muzica/accesare.html', {
        'accesare': Accesare.objects.filter(id=id).first(), 'id': id})


FILTRE = {
    'nume': 'nume__icontains',
    'descriere': 'descriere__icontains',
    'pret_min': 'pret__gte',
    'pret_max': 'pret__lte',
    'stoc_min': 'stoc__gte',
    'nivel_recomandat': 'nivel_recomandat',
    'material_principal': 'material_principal__icontains',
    'greutate_max': 'greutate_kg__lte',
    'acustic': 'acustic',
    'garantie_min': 'garantie_luni__gte',
    'adaugat_dupa': 'data_adaugare__date__gte',
    'categorie': 'categorie',
    'brand': 'brand',
    'furnizor': 'furnizor',
    'serviciu': 'servicii_aditionale',
    'cuvant_cheie': 'taguri__icontains',
}


def link_taguri(request, taguri):
    parametri = request.GET.copy()
    parametri.setlist('tag', taguri)
    parametri.pop('pagina', None)
    return '?' + parametri.urlencode()


def produse(request, nume_categorie=None):
    categorie = None
    lista = Produs.objects.select_related('categorie', 'brand')
    if nume_categorie:
        categorie = Categorie.objects.filter(nume=nume_categorie).first()
        if categorie is None:
            return pagina_eroare(request, f'Categoria „{nume_categorie}” nu există.')
        lista = lista.filter(categorie=categorie)

    date_formular = request.GET.copy()
    date_formular.setdefault('prod_per_pag', str(settings.PROD_PER_PAG))
    date_formular.setdefault('nr_coloane', '3')
    if categorie:
        date_formular.setdefault('categorie', str(categorie.pk))
    form = FiltruProduseForm(date_formular, categorie_fixa=categorie)
    if not form.is_valid() and 'categorie' in form.errors:
        logger.error(f"Categorie manipulată în formularul de filtrare (IP {request.ip_client})")
        messages.error(request, form.errors['categorie'][0])

    for camp, conditie in FILTRE.items():
        valoare = form.cleaned_data.get(camp)
        if valoare not in (None, ''):
            lista = lista.filter(**{conditie: valoare})
    if form.cleaned_data.get('doar_cu_imagine'):
        lista = lista.exclude(Q(imagine='') | Q(imagine=None))

    taguri_active = list(dict.fromkeys(request.GET.getlist('tag')))
    if taguri_active:
        lista = lista.filter(taguri__contains=taguri_active)

    col = form.cleaned_data.get('col') or 'pret'
    sort = form.cleaned_data.get('sort')
    if sort == 'a':
        lista = lista.order_by(col, 'id')
    elif sort == 'd':
        lista = lista.order_by('-' + col, 'id')

    per_pag = form.cleaned_data.get('prod_per_pag', settings.PROD_PER_PAG)
    if request.session.get('prod_per_pag', per_pag) != per_pag:
        messages.warning(request, 'Ați schimbat numărul de produse pe pagină: e posibil să fi sărit peste unele '
                                  'produse sau să le vedeți din nou pe cele deja vizualizate.')
    request.session['prod_per_pag'] = per_pag
    pagina = Paginator(lista, per_pag).get_page(request.GET.get('pagina'))

    if pagina.paginator.count == 0:
        messages.info(request, 'Nu există produse care să corespundă filtrelor alese.')
    messages.debug(request, f'Interogarea a returnat {pagina.paginator.count} produse.')
    logger.debug(f"Listare produse: {pagina.paginator.count} rezultate pentru {request.get_full_path()}")

    for produs in pagina:
        produs.linkuri_taguri = [(tag, link_taguri(request, taguri_active + [tag])) for tag in produs.taguri]

    return render(request, 'magazin_muzica/produse.html', {
        'form': form,
        'categorie': categorie,
        'pagina': pagina,
        'nr_coloane': form.cleaned_data.get('nr_coloane', 3),
        'taguri_active': [(tag, link_taguri(request, [t for t in taguri_active if t != tag]))
                          for tag in taguri_active],
    })


def produs(request, id):
    produs = Produs.objects.filter(pk=id).first()
    if produs is None:
        return pagina_eroare(request, f'Instrumentul cu ID-ul {id} nu există în catalog.')

    if request.user.is_authenticated:
        Vizualizare.objects.create(utilizator=request.user, produs=produs)
        vizualizari = Vizualizare.objects.filter(utilizator=request.user)
        if vizualizari.count() > settings.N_VIZUALIZARI_MAX:
            vizualizari.order_by('data_vizualizare').first().delete()
        messages.debug(request, f'Vizualizarea produsului #{produs.pk} a fost salvată.')

    similare = (Produs.objects.filter(categorie=produs.categorie).exclude(pk=produs.pk)
                .order_by('?')[:settings.K_PRODUSE_SIMILARE])
    return render(request, 'magazin_muzica/produs.html', {'produs': produs, 'similare': similare})


def brand(request, id):
    brand = Brand.objects.filter(pk=id).first()
    if brand is None:
        return pagina_eroare(request, f'Brandul cu ID-ul {id} nu există.')
    return render(request, 'magazin_muzica/brand.html', {'brand': brand})


def magazin(request, id):
    magazin = MagazinFizic.objects.filter(pk=id).first()
    if magazin is None:
        return pagina_eroare(request, f'Magazinul cu ID-ul {id} nu există.')
    return render(request, 'magazin_muzica/magazin.html', {'magazin': magazin})


def adauga_produs(request):
    if not request.user.has_perm('magazin_muzica.add_produs'):
        return raspuns_403(request, 'Eroare adaugare produse', 'Nu ai voie să adaugi instrumente muzicale')

    form = ProdusForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        produs = form.save(commit=False)
        produs.pret = form.cleaned_data['pret']
        produs.slug = slugify(produs.nume)
        while Produs.objects.filter(slug=produs.slug).exists():
            produs.slug += '-1'
        produs.save()
        form.save_m2m()
        logger.info(f"Produs adăugat de {request.user.username}: {produs.nume}")
        messages.success(request, f'Instrumentul „{produs.nume}” a fost adăugat cu prețul de {produs.pret} RON.')
        return redirect(produs)
    return render(request, 'magazin_muzica/adauga_produs.html', {'form': form})


def asigura_folder(cale):
    try:
        os.listdir(cale)
    except FileNotFoundError:
        os.makedirs(cale)
    return cale


def mesaj_in_html(text):
    text = escape(text)
    text = re.sub(r'([.?!]+\s*)(\w)', lambda m: m.group(1) + m.group(2).upper(), text)
    paragrafe = [' '.join(linie.split()) for linie in text.splitlines() if linie.strip()]
    return ''.join(f'<p>{p}</p>' for p in paragrafe)


def salveaza_mesaj(request, cd):
    for dep in Departament.objects.all():
        asigura_folder(settings.DIR_MESAJE / dep.cod)
    folder = settings.DIR_MESAJE / cd['departament']
    timestamp = int(time.time())
    tip = TipMesaj.objects.get(cod=cd['tip_mesaj'])
    urgent = cd['minim_zile_asteptare'] == tip.min_zile_asteptare
    ani, luni = calculeaza_varsta(cd['data_nasterii'])
    acum = timezone.localtime()

    imagini = []
    for camp in ('imagine1', 'imagine2', 'imagine3'):
        if cd[camp]:
            nume_imagine = f'{timestamp}_{cd[camp].name}'
            (folder / nume_imagine).write_bytes(cd[camp].read())
            imagini.append(nume_imagine)

    date = {
        'nume': cd['nume'], 'prenume': cd['prenume'], 'cnp': cd['cnp'],
        'varsta': f'{ani} ani și {luni} luni',
        'email': cd['email'], 'telefon': cd['telefon'],
        'tip_mesaj': cd['tip_mesaj'], 'departament': cd['departament'], 'subiect': cd['subiect'],
        'minim_zile_asteptare': cd['minim_zile_asteptare'], 'mesaj': mesaj_in_html(cd['mesaj']),
        'imagini': imagini, 'gdpr': cd['gdpr'], 'cod_cerere': cd['cod_cerere'], 'urgent': urgent,
        'ip': request.ip_client, 'data_sosire': acum.strftime('%Y-%m-%d'), 'ora_sosire': acum.strftime('%H:%M:%S'),
    }
    nume_fisier = f"mesaj_{timestamp}{'_urgent' if urgent else ''}.json"
    with open(folder / nume_fisier, 'w', encoding='utf-8') as f:
        json.dump(date, f, ensure_ascii=False, indent=4)
    return urgent


def contact(request):
    form = ContactForm(request.POST or None, request.FILES or None)
    if request.method == 'POST':
        if form.is_valid():
            try:
                urgent = salveaza_mesaj(request, form.cleaned_data)
            except Exception as e:
                logger.critical(f"Mesajul de contact nu a putut fi salvat: {e!r}")
                mail_admini('Eroare la salvarea unui mesaj de contact',
                            f'Mesajul de la {form.cleaned_data["email"]} nu a putut fi salvat: {e!r}',
                            f'<p>Mesajul de la {escape(form.cleaned_data["email"])} nu a putut fi salvat:</p>'
                            f'<p style="background-color: red; color: white;">{escape(repr(e))}</p>')
                messages.error(request, 'Mesajul nu a putut fi salvat. Administratorii au fost anunțați.')
            else:
                messages.success(request, 'Mesajul a fost trimis! Vă vom răspunde cât mai curând.')
                if urgent:
                    messages.warning(request, 'Mesajul a fost marcat ca URGENT.')
                return redirect('magazin_muzica:contact')
        else:
            messages.error(request, 'Formularul conține erori.')

    departamente = {tip.cod: list(tip.departamente.values_list('cod', 'nume')) for tip in TipMesaj.objects.all()}
    return render(request, 'magazin_muzica/contact.html', {'form': form, 'departamente': departamente})


def mesaje(request, departament):
    dep = Departament.objects.filter(cod=departament).first()
    if dep is None:
        return pagina_eroare(request, f'Departamentul „{departament}” nu există.')
    data = request.GET.get('data', '')
    culori = dict(TipMesaj.objects.values_list('cod', 'culoare'))
    lista = []
    for fisier in sorted(asigura_folder(settings.DIR_MESAJE / dep.cod).glob('mesaj_*.json'), reverse=True):
        mesaj = json.loads(fisier.read_text(encoding='utf-8'))
        if mesaj['data_sosire'].startswith(data):
            lista.append({'fisier': fisier.name, 'date': mesaj, 'culoare': culori.get(mesaj['tip_mesaj'])})
    return render(request, 'magazin_muzica/mesaje.html', {'departament': dep, 'data': data, 'lista': lista})


def handler_403(request, exception=None):
    return raspuns_403(request, '', 'Nu ai permisiunea de a accesa această resursă.')


def interzis(request):
    return raspuns_403(request, '', 'Pagina /interzis returnează mereu eroarea 403 (pentru testare).')


@login_required
def activeaza_oferta(request):
    request.user.user_permissions.add(Permission.objects.get(codename='vizualizeaza_oferta'))
    return redirect('magazin_muzica:oferta')


def oferta(request):
    if not request.user.has_perm('magazin_muzica.vizualizeaza_oferta'):
        return raspuns_403(request, 'Eroare afisare oferta', 'Nu ai voie să vizualizezi oferta')
    return render(request, 'magazin_muzica/oferta.html')


@permission_required('magazin_muzica.add_promotie', raise_exception=True)
def promotii(request):
    form = PromotieForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        promotie = form.save(commit=False)
        promotie.data_expirare = timezone.now() + timedelta(days=form.cleaned_data['durata_zile'])
        promotie.save()
        form.save_m2m()

        mesaje_email = []
        for categorie in promotie.categorii.all():
            emailuri = list(Utilizator.objects.exclude(email='')
                            .annotate(nr=Count('vizualizari', filter=Q(vizualizari__produs__categorie=categorie)))
                            .filter(nr__gte=settings.K_VIZUALIZARI_PROMOTIE)
                            .values_list('email', flat=True))
            if emailuri:
                text = render_to_string(settings.TEMPLATE_PROMOTII[categorie.slug], {
                    'promotie': promotie, 'categorie': categorie,
                    'link': request.build_absolute_uri(categorie.get_absolute_url())})
                mesaje_email.append((promotie.subiect, text, None, emailuri))
        try:
            send_mass_mail(mesaje_email)
            messages.success(request, f'Promoția a fost salvată și trimisă ({len(mesaje_email)} categorii).')
        except Exception as e:
            logger.error(f"Promoția {promotie.pk} nu a putut fi trimisă: {e!r}")
            messages.error(request, 'Promoția a fost salvată, dar e-mailurile nu au putut fi trimise.')
        return redirect('magazin_muzica:promotii')
    return render(request, 'magazin_muzica/promotii.html', {'form': form})
