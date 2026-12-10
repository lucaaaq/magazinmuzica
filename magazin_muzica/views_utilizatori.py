import logging
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import get_random_string
from django.utils.html import format_html, format_html_join

from .forms import InregistrareForm, LoginForm, ProfilForm, UtilizatorForm
from .models import IncercareLogare, Profil, Utilizator
from .utils import mail_admini, trimite_mail

logger = logging.getLogger('magazin_muzica')


def salveaza_date_in_sesiune(request, u):
    date = {'Username': u.username, 'Nume': u.last_name, 'Prenume': u.first_name, 'E-mail': u.email,
            'Telefon': u.telefon, 'Adresă': f'{u.strada}, {u.oras}, jud. {u.judet}, {u.tara}'}
    profil = Profil.objects.filter(utilizator=u).first()
    if profil:
        date['Data nașterii'] = str(profil.data_nasterii or '-')
        date['Instrument preferat'] = profil.instrument_preferat or '-'
        date['Nivel de experiență'] = profil.get_nivel_experienta_display() or '-'
        date['Despre mine'] = profil.despre_mine or '-'
    request.session['date_utilizator'] = date


def trimite_mail_confirmare(request, utilizator):
    utilizator.cod = get_random_string(32)
    utilizator.cod_generat_la = timezone.now()
    utilizator.save()
    trimite_mail('Bun venit! Confirmă adresa de e-mail', 'magazin_muzica/email/confirmare.html', {
        'utilizator': utilizator,
        'link': request.build_absolute_uri(reverse('magazin_muzica:confirma_mail', args=[utilizator.cod])),
        'logo': request.build_absolute_uri(static('imagini/sigla_admin.svg')),
    }, utilizator.email)


def inregistrare(request):
    form = InregistrareForm(request.POST or None)
    form_profil = ProfilForm(request.POST or None)
    if request.method == 'POST':
        if request.POST.get('username', '').lower() == 'admin':
            logger.critical(f"Încercare de înregistrare cu username-ul admin ({request.POST.get('email')})")
            mail_admini('cineva incearca sa ne preia site-ul',
                        f'S-a încercat înregistrarea cu username-ul admin de pe e-mailul {request.POST.get("email")}')
        if form.is_valid() and form_profil.is_valid():
            utilizator = form.save()
            if form_profil.has_changed():
                profil = form_profil.save(commit=False)
                profil.utilizator = utilizator
                profil.save()
            trimite_mail_confirmare(request, utilizator)
            logger.info(f"Utilizator nou: {utilizator.username}")
            messages.success(request, 'Contul a fost creat! Confirmă adresa de e-mail din mesajul primit.')
            return redirect('magazin_muzica:login')
        messages.error(request, 'Înregistrarea nu a reușit - corectați erorile din formular.')
    return render(request, 'magazin_muzica/inregistrare.html', {'form': form, 'form_profil': form_profil})


def confirma_mail(request, cod):
    utilizator = Utilizator.objects.filter(cod=cod).first()
    if utilizator is None:
        stare = 'invalid'
    elif utilizator.email_confirmat:
        stare = 'deja_confirmat'
        messages.info(request, 'Adresa de e-mail a fost deja confirmată.')
    elif utilizator.cod_confirmare_expirat():
        stare = 'expirat'
        request.session['username_neconfirmat'] = utilizator.username
    else:
        stare = 'confirmat'
        utilizator.email_confirmat = True
        utilizator.save()
        messages.success(request, 'E-mailul a fost confirmat!')
    return render(request, 'magazin_muzica/confirmare_mail.html', {'stare': stare, 'utilizator': utilizator})


def retrimite_confirmare(request):
    utilizator = Utilizator.objects.filter(username=request.session.get('username_neconfirmat')).first()
    if utilizator and not utilizator.email_confirmat:
        trimite_mail_confirmare(request, utilizator)
        messages.success(request, f'Am retrimis e-mailul de confirmare la {utilizator.email}.')
    return redirect('magazin_muzica:login')


def trateaza_logare_esuata(request, username):
    IncercareLogare.objects.create(username=username, ip=request.ip_client)
    nr = IncercareLogare.objects.filter(username=username).count()
    logger.warning(f"Logare eșuată #{nr} pentru '{username}' de la IP {request.ip_client}")
    utilizator = Utilizator.objects.filter(username=username).first()

    if nr == settings.K1_LOGARI_ESUATE:
        mail_admini('Logari suspecte', f'Username: {username}\nIP: {request.ip_client}',
                    f'<p>Username: <b>{username}</b><br>IP: <b>{request.ip_client}</b></p>')
        if utilizator:
            trimite_mail('Încercări suspecte de logare - schimbă-ți parola', 'magazin_muzica/email/alerta_parola.html',
                         {'utilizator': utilizator, 'ip': request.ip_client}, utilizator.email)

    if nr > settings.K2_LOGARI_ESUATE and utilizator:
        utilizator.suspendat_pana_la = timezone.now() + timedelta(minutes=settings.T_SUSPENDARE_MINUTE)
        utilizator.save()
        logger.critical(f"Contul {username} a fost suspendat până la {utilizator.suspendat_pana_la}")
        trimite_mail('Contul tău a fost suspendat temporar', 'magazin_muzica/email/cont_suspendat.html', {
            'utilizator': utilizator,
            'link': request.build_absolute_uri(reverse('magazin_muzica:cere_deblocare') + f'?username={username}'),
        }, utilizator.email)
        return utilizator


def login_view(request):
    form = LoginForm(request, data=request.POST or None)
    context = {'form': form}
    if request.method == 'POST':
        username = request.POST.get('username', '')
        IncercareLogare.objects.filter(
            username=username, data__lt=timezone.now() - timedelta(minutes=settings.MIN_INTERVAL_LOGARI)).delete()

        utilizator = Utilizator.objects.filter(username=username).first()
        if utilizator and utilizator.suspendat_pana_la:
            if timezone.now() < utilizator.suspendat_pana_la:
                messages.warning(request, 'Contul este suspendat temporar.')
                return render(request, 'magazin_muzica/login.html', {'form': form, 'suspendat': utilizator})
            utilizator.ridica_suspendarea()

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            IncercareLogare.objects.filter(username=username).delete()
            request.session.set_expiry(24 * 60 * 60 if form.cleaned_data['ramane_logat'] else 0)
            salveaza_date_in_sesiune(request, user)
            logger.info(f"Logare reușită: {user.username}")
            messages.success(request, f'Bine ai revenit, {user.username}!')
            return redirect('magazin_muzica:profil')

        if form.has_error('__all__', 'invalid_login'):
            context['suspendat'] = trateaza_logare_esuata(request, username)
            messages.error(request, 'Username sau parolă greșită.')
        elif form.has_error('__all__', 'email_neconfirmat'):
            request.session['username_neconfirmat'] = username
            context['email_neconfirmat'] = True
            messages.warning(request, 'E-mailul nu este confirmat.')
    return render(request, 'magazin_muzica/login.html', context)


def logout_view(request):
    logger.info(f"Delogare: {request.user.username}")
    logout(request)
    messages.info(request, 'Te-ai delogat. Te mai așteptăm!')
    return redirect('magazin_muzica:index')


def cere_deblocare(request):
    utilizator = Utilizator.objects.filter(username=request.GET.get('username')).first()
    if utilizator and utilizator.suspendat_pana_la and timezone.now() < utilizator.suspendat_pana_la:
        utilizator.cod_deblocare = get_random_string(32)
        utilizator.save()
        trimite_mail('Deblocare cont', 'magazin_muzica/email/deblocare_cont.html', {
            'utilizator': utilizator,
            'link': request.build_absolute_uri(reverse('magazin_muzica:deblocare', args=[utilizator.cod_deblocare])),
        }, utilizator.email)
        messages.success(request, 'Am trimis pe e-mail linkul de deblocare.')
    return redirect('magazin_muzica:login')


def deblocare(request, cod):
    utilizator = Utilizator.objects.filter(cod_deblocare=cod).first()
    if utilizator and timezone.now() < utilizator.suspendat_pana_la:
        utilizator.ridica_suspendarea()
        messages.success(request, 'Contul a fost deblocat. Te poți loga.')
    else:
        messages.error(request, 'Linkul de deblocare este invalid sau a expirat.')
    return redirect('magazin_muzica:login')


@login_required
def profil(request):
    if 'date_utilizator' not in request.session:
        salveaza_date_in_sesiune(request, request.user)
    return render(request, 'magazin_muzica/profil.html', {'date': request.session['date_utilizator']})


@login_required
def schimba_parola(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        update_session_auth_hash(request, form.save())
        messages.success(request, 'Parola a fost schimbată.')
        return redirect('magazin_muzica:profil')
    return render(request, 'magazin_muzica/schimba_parola.html', {'form': form})


@login_required
def editeaza_profil(request):
    profil = Profil.objects.filter(utilizator=request.user).first()
    form = UtilizatorForm(request.POST or None, instance=request.user)
    form_profil = ProfilForm(request.POST or None, instance=profil)

    if request.method == 'POST':
        if not form.has_changed() and not form_profil.has_changed():
            messages.info(request, 'Nu ai modificat nimic, datele au rămas aceleași.')
        elif form.is_valid() and form_profil.is_valid():
            form.save()
            if form_profil.has_changed():
                profil = form_profil.save(commit=False)
                profil.utilizator = request.user
                profil.save()
            salveaza_date_in_sesiune(request, request.user)
            messages.success(request, 'Datele au fost actualizate.')
            return redirect('magazin_muzica:profil')
    else:
        lipsa = [form_profil[camp].label for camp in form_profil.fields if not getattr(profil, camp, None)]
        if lipsa:
            messages.error(request, format_html(
                'Nu ai completat următoarele câmpuri opționale:<ul>{}</ul>',
                format_html_join('', '<li>{}</li>', ((camp,) for camp in lipsa))))
    return render(request, 'magazin_muzica/editeaza_profil.html', {'form': form, 'form_profil': form_profil})
