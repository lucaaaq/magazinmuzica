from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from .validators import valideaza_strada, valideaza_telefon, valideaza_text_majuscula


class Categorie(models.Model):
    nume = models.CharField(max_length=60, unique=True, error_messages={
        'unique': 'Există deja o categorie de instrumente cu acest nume.',
        'blank': 'Numele categoriei este obligatoriu.',
        'max_length': 'Numele categoriei nu poate depăși 60 de caractere.',
    })
    slug = models.SlugField(max_length=70, unique=True)
    descriere = models.TextField()
    culoare = models.CharField(max_length=20, default='#2b5876',
                               help_text='Cod culoare HEX (ex: #e63946) utilizat la stilizarea chenarului și etichetei categoriei.')
    sigla = models.CharField(max_length=60, default='fa-solid fa-music',
                             help_text='Clasa iconului FontAwesome (ex: fa-solid fa-guitar, fa-solid fa-drum).')
    ordine_afisare = models.PositiveIntegerField(default=1, blank=True)

    class Meta:
        ordering = ['ordine_afisare', 'nume']
        verbose_name = 'Categorie'
        verbose_name_plural = 'Categorii'
        indexes = [models.Index(fields=['nume'], name='categorie_nume_idx')]

    def __str__(self):
        return self.nume

    def get_absolute_url(self):
        return reverse('magazin_muzica:categorie', kwargs={'nume_categorie': self.nume})


class Brand(models.Model):
    nume = models.CharField(max_length=80, unique=True)
    tara_origine = models.CharField(max_length=60)
    an_infiintare = models.PositiveIntegerField(default=1950)
    website = models.URLField(blank=True, error_messages={
        'invalid': 'Introduceți un URL valid pentru site-ul oficial al producătorului (ex: https://fender.com).'})
    descriere = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ['nume']
        verbose_name = 'Brand'
        verbose_name_plural = 'Branduri'
        constraints = [models.CheckConstraint(
            condition=Q(an_infiintare__gte=1600) & Q(an_infiintare__lte=2026), name='brand_an_infiintare_valid',
            violation_error_message='Anul înființării brandului trebuie să fie cuprins între 1600 și 2026!')]

    def __str__(self):
        return f"{self.nume} ({self.tara_origine})"

    def get_absolute_url(self):
        return reverse('magazin_muzica:brand', kwargs={'id': self.pk})


class Furnizor(models.Model):
    nume = models.CharField(max_length=100)
    email = models.EmailField(unique=True, error_messages={
        'unique': 'Există deja un furnizor înregistrat cu această adresă de e-mail.',
        'invalid': 'Introduceți o adresă de e-mail validă pentru furnizor.',
        'blank': 'Adresa de e-mail a furnizorului este obligatorie.',
    })
    telefon = models.CharField(max_length=20)
    oras = models.CharField(max_length=60)
    activ = models.BooleanField(default=True)
    data_inceput_colaborare = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = 'Furnizor'
        verbose_name_plural = 'Furnizori'
        indexes = [models.Index(fields=['oras', 'activ'], name='furnizor_oras_activ_idx')]

    def __str__(self):
        return f"{self.nume} - {self.oras}"


class ServiciuAditional(models.Model):
    class TipServiciu(models.TextChoices):
        LUTIERIE = 'lutierie', 'Reglaj și Mentenanță Lutier'
        GARANTIE = 'garantie', 'Extindere Garanție'
        TRANSPORT = 'transport', 'Transport Securizat Instrumente'
        CUSTOM = 'custom', 'Personalizare / Upgrade Componente'

    nume = models.CharField(max_length=100, unique=True)
    tip_serviciu = models.CharField(max_length=20, choices=TipServiciu.choices, default=TipServiciu.LUTIERIE)
    pret_serviciu = models.DecimalField(max_digits=7, decimal_places=2, default=50.00)
    durata_estimata = models.DurationField(null=True, blank=True,
                                           help_text='Durata estimată de execuție a serviciului (ex: 2 days, 04:00:00).')
    descriere = models.TextField(null=True, blank=True)

    class Meta:
        verbose_name = 'Serviciu Adițional'
        verbose_name_plural = 'Servicii Adiționale'
        constraints = [models.CheckConstraint(
            condition=Q(pret_serviciu__gte=0), name='serviciu_pret_nenegativ',
            violation_error_message='Prețul serviciului adițional nu poate fi negativ!')]

    def __str__(self):
        return f"{self.nume} ({self.pret_serviciu} RON)"


class MagazinFizic(models.Model):
    class StatusMagazin(models.TextChoices):
        ACTIV = 'activ', 'Deschis publicului'
        RENOVARE = 'renovare', 'În curs de reamenajare acustică'
        INCHIS = 'inchis', 'Închis temporar'

    nume = models.CharField(max_length=100, unique=True, error_messages={
        'unique': 'Există deja un showroom cu acest nume.',
        'blank': 'Numele showroom-ului este obligatoriu.',
    })
    oras = models.CharField(max_length=60)
    adresa = models.CharField(max_length=200)
    telefon = models.CharField(max_length=20)
    status = models.CharField(max_length=20, choices=StatusMagazin.choices, default=StatusMagazin.ACTIV)

    class Meta:
        ordering = ['oras', 'nume']
        verbose_name = 'Magazin Fizic'
        verbose_name_plural = 'Magazine Fizice'

    def __str__(self):
        return f"{self.nume} ({self.oras})"

    def get_absolute_url(self):
        return reverse('magazin_muzica:magazin', kwargs={'id': self.pk})


class RaionAcustic(models.Model):
    magazin = models.ForeignKey(MagazinFizic, on_delete=models.CASCADE, related_name='raioane')
    cod_raion = models.CharField(max_length=20)
    nume_zona = models.CharField(max_length=80)
    suprafata_mp = models.FloatField(default=25.0)
    capacitate_exponate = models.PositiveIntegerField(default=15)
    izolat_fonic = models.BooleanField(default=True, help_text=(
        'Indică dacă raionul are cameră surdă / tratament acustic pentru testarea amplificatoarelor.'))

    class Meta:
        verbose_name = 'Raion Acustic'
        verbose_name_plural = 'Raioane Acustice'
        constraints = [
            models.UniqueConstraint(fields=['magazin', 'cod_raion'], name='unicitate_raion_in_magazin'),
            models.CheckConstraint(
                condition=Q(suprafata_mp__gte=5.0) & Q(capacitate_exponate__gte=1), name='raion_dimensiuni_minime',
                violation_error_message='Raionul trebuie să aibă minim 5 mp și capacitate de cel puțin 1 exponat!'),
        ]

    def __str__(self):
        return f"Raion {self.cod_raion} - {self.nume_zona} ({self.magazin.nume})"


class Produs(models.Model):
    class NivelRecomandat(models.TextChoices):
        INCEPATOR = 'incepator', 'Începător'
        INTERMEDIAR = 'intermediar', 'Intermediar'
        AVANSAT = 'avansat', 'Avansat'
        PROFESIONIST = 'profesionist', 'Profesionist / Studio'

    nume = models.CharField(max_length=120, unique=True, error_messages={
        'unique': 'Un instrument muzical cu acest nume există deja în catalog.',
        'blank': 'Numele produsului nu poate fi lăsat gol.',
        'max_length': 'Numele produsului nu poate depăși 120 de caractere.',
    })
    slug = models.SlugField(max_length=140, unique=True)
    descriere = models.TextField(null=True, blank=True)
    pret = models.DecimalField(max_digits=10, decimal_places=2, default=500.00, error_messages={
        'invalid': 'Introduceți un preț numeric valid (ex: 1499.99).',
        'max_digits': 'Prețul nu poate avea mai mult de 10 cifre în total.',
        'max_decimal_places': 'Prețul poate avea cel mult 2 zecimale.',
    })
    stoc = models.PositiveIntegerField(default=5)
    nivel_recomandat = models.CharField(max_length=20, choices=NivelRecomandat.choices,
                                        default=NivelRecomandat.INCEPATOR)
    material_principal = models.CharField(max_length=80, null=True, blank=True)
    greutate_kg = models.FloatField(default=2.5, blank=True,
                                    help_text='Greutatea instrumentului în kilograme (fără husă sau cutie).')
    acustic = models.BooleanField(default=True)
    garantie_luni = models.PositiveIntegerField(default=24, blank=True)
    imagine = models.ImageField(upload_to='produse/', null=True, blank=True)
    taguri = ArrayField(models.CharField(max_length=40, blank=True), default=list, blank=True,
                        help_text='Cuvinte cheie separate prin virgulă (ex: chitara, electrica, rock, fender).')
    data_adaugare = models.DateTimeField(auto_now_add=True)

    categorie = models.ForeignKey(Categorie, on_delete=models.CASCADE, related_name='produse')
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name='produse')
    furnizor = models.ForeignKey(Furnizor, on_delete=models.SET_NULL, null=True, blank=True, related_name='produse')
    servicii_aditionale = models.ManyToManyField(ServiciuAditional, blank=True, related_name='produse')

    class Meta:
        ordering = ['nume']
        verbose_name = 'Produs (Instrument Muzical)'
        verbose_name_plural = 'Produse (Instrumente Muzicale)'
        indexes = [
            models.Index(fields=['nume'], name='produs_nume_idx'),
            models.Index(fields=['pret', 'stoc'], name='produs_pret_stoc_idx'),
            models.Index(fields=['stoc'], name='produs_disponibil_idx', condition=Q(stoc__gt=0)),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(pret__gt=0), name='produs_pret_pozitiv',
                                   violation_error_message='Prețul produsului trebuie să fie strict mai mare decât 0!'),
            models.CheckConstraint(condition=Q(greutate_kg__gt=0) & Q(greutate_kg__lte=500), name='produs_greutate_valida',
                                   violation_error_message='Greutatea instrumentului trebuie să fie între 0.01 kg și 500 kg!'),
            models.CheckConstraint(condition=Q(garantie_luni__gte=12) & Q(garantie_luni__lte=120), name='produs_garantie_valida',
                                   violation_error_message='Perioada de garanție trebuie să fie între 12 și 120 de luni!'),
        ]

    def __str__(self):
        return f"{self.nume} ({self.brand.nume}) - {self.pret} RON"

    def get_absolute_url(self):
        return reverse('magazin_muzica:produs', kwargs={'id': self.pk})


class Departament(models.Model):
    nume = models.CharField(max_length=80, unique=True)
    cod = models.SlugField(max_length=80, unique=True,
                           help_text='Identificator folosit în URL-ul /mesaje și ca nume de folder pentru mesaje.')
    descriere = models.TextField(null=True, blank=True)
    sef = models.ForeignKey('Angajat', on_delete=models.SET_NULL, null=True, blank=True,
                            related_name='departamente_conduse')

    class Meta:
        ordering = ['nume']
        verbose_name = 'Departament'
        verbose_name_plural = 'Departamente'

    def __str__(self):
        return self.nume


class TipMesaj(models.Model):
    cod = models.SlugField(max_length=30, unique=True)
    nume = models.CharField(max_length=50, unique=True)
    min_zile_asteptare = models.PositiveIntegerField(
        default=2, help_text='Numărul minim de zile de așteptare pe care îl poate alege utilizatorul.')
    culoare = models.CharField(max_length=20, default='#457b9d')
    departamente = models.ManyToManyField(Departament, related_name='tipuri_mesaje')

    class Meta:
        ordering = ['nume']
        verbose_name = 'Tip mesaj'
        verbose_name_plural = 'Tipuri mesaje'

    def __str__(self):
        return f"{self.nume} (min. {self.min_zile_asteptare} zile)"


class Utilizator(AbstractUser):
    telefon = models.CharField(max_length=15, blank=True, default='', validators=[valideaza_telefon])
    tara = models.CharField(max_length=60, blank=True, default='România', validators=[valideaza_text_majuscula])
    judet = models.CharField(max_length=60, blank=True, default='', validators=[valideaza_text_majuscula])
    oras = models.CharField(max_length=60, blank=True, default='', validators=[valideaza_text_majuscula])
    strada = models.CharField(max_length=120, blank=True, default='', validators=[valideaza_strada])

    cod = models.CharField(max_length=100, null=True, blank=True)
    email_confirmat = models.BooleanField(default=False)
    cod_generat_la = models.DateTimeField(null=True, blank=True)

    suspendat_pana_la = models.DateTimeField(null=True, blank=True)
    cod_deblocare = models.CharField(max_length=100, null=True, blank=True)

    blocat = models.BooleanField(default=False)
    data_blocarii = models.DateTimeField(null=True, blank=True)

    notificare_profil = models.BooleanField(default=False)
    data_ultimei_notificari = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Utilizator'
        verbose_name_plural = 'Utilizatori'

    def __str__(self):
        return f"{self.username} ({self.get_full_name() or self.email})"

    def cod_confirmare_expirat(self):
        return timezone.now() > self.cod_generat_la + timedelta(hours=settings.ORE_VALABILITATE_COD_CONFIRMARE)

    def ridica_suspendarea(self):
        self.suspendat_pana_la = None
        self.cod_deblocare = None
        self.save()
        IncercareLogare.objects.filter(username=self.username).delete()


class Profil(models.Model):
    class NivelExperienta(models.TextChoices):
        INCEPATOR = 'incepator', 'Începător'
        AMATOR = 'amator', 'Amator'
        PROFESIONIST = 'profesionist', 'Profesionist'

    utilizator = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profil')
    data_nasterii = models.DateField(null=True, blank=True)
    instrument_preferat = models.CharField(max_length=60, blank=True, default='')
    nivel_experienta = models.CharField(max_length=20, choices=NivelExperienta.choices, blank=True, default='')
    despre_mine = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = 'Profil'
        verbose_name_plural = 'Profiluri'

    def __str__(self):
        return f"Profil {self.utilizator.username}"


class Angajat(models.Model):
    utilizator = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='angajat')
    departament = models.ForeignKey(Departament, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='angajati')
    functie = models.CharField(max_length=80)
    data_angajare = models.DateField(default=timezone.now)
    salariu = models.DecimalField(max_digits=9, decimal_places=2)

    class Meta:
        ordering = ['utilizator__last_name']
        verbose_name = 'Angajat'
        verbose_name_plural = 'Angajați'
        constraints = [models.CheckConstraint(condition=Q(salariu__gt=0), name='angajat_salariu_pozitiv',
                                              violation_error_message='Salariul trebuie să fie pozitiv!')]

    def __str__(self):
        return f"{self.utilizator.get_full_name() or self.utilizator.username} - {self.functie}"


class Comanda(models.Model):
    class Status(models.TextChoices):
        PLASATA = 'plasata', 'Plasată'
        PROCESARE = 'procesare', 'În procesare'
        EXPEDIATA = 'expediata', 'Expediată'
        LIVRATA = 'livrata', 'Livrată'
        ANULATA = 'anulata', 'Anulată'

    utilizator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='comenzi')
    produse = models.ManyToManyField(Produs, through='ProdusComanda', related_name='comenzi')
    data_inregistrare = models.DateTimeField(auto_now_add=True)
    livrare_curier = models.BooleanField(default=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLASATA)
    adresa_livrare = models.CharField(max_length=200)

    class Meta:
        ordering = ['-data_inregistrare']
        verbose_name = 'Comandă'
        verbose_name_plural = 'Comenzi'

    def __str__(self):
        return f"Comanda #{self.pk} - {self.utilizator.username} ({self.get_status_display()})"


class ProdusComanda(models.Model):
    comanda = models.ForeignKey(Comanda, on_delete=models.CASCADE, related_name='linii')
    produs = models.ForeignKey(Produs, on_delete=models.PROTECT, related_name='linii_comenzi')
    cantitate = models.PositiveIntegerField(default=1)
    pret_unitar = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Produs din comandă'
        verbose_name_plural = 'Produse din comenzi'
        constraints = [
            models.UniqueConstraint(fields=['comanda', 'produs'], name='produs_unic_in_comanda'),
            models.CheckConstraint(condition=Q(cantitate__gte=1), name='cantitate_minim_1',
                                   violation_error_message='Cantitatea trebuie să fie cel puțin 1!'),
        ]

    def __str__(self):
        return f"{self.cantitate} x {self.produs.nume}"


class Review(models.Model):
    utilizator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviewuri')
    produs = models.ForeignKey(Produs, on_delete=models.CASCADE, related_name='reviewuri')
    rating = models.PositiveSmallIntegerField()
    comentariu = models.TextField(blank=True, default='')
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-data']
        verbose_name = 'Review'
        verbose_name_plural = 'Review-uri'
        constraints = [
            models.UniqueConstraint(fields=['utilizator', 'produs'], name='review_unic_per_produs'),
            models.CheckConstraint(condition=Q(rating__gte=1) & Q(rating__lte=5), name='review_rating_1_5',
                                   violation_error_message='Rating-ul trebuie să fie între 1 și 5!'),
        ]

    def __str__(self):
        return f"{self.produs.nume} - {self.rating}/5 ({self.utilizator.username})"


class ListaFavorite(models.Model):
    utilizator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='liste_favorite')
    nume = models.CharField(max_length=60, default='Favorite')
    produse = models.ManyToManyField(Produs, blank=True, related_name='in_liste_favorite')
    data_creare = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Listă favorite'
        verbose_name_plural = 'Liste favorite'

    def __str__(self):
        return f"{self.nume} ({self.utilizator.username})"


class Voucher(models.Model):
    cod = models.CharField(max_length=30, unique=True)
    procent_reducere = models.PositiveSmallIntegerField(default=10)
    data_expirare = models.DateTimeField()
    folosit = models.BooleanField(default=False)
    utilizator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='vouchere')

    class Meta:
        verbose_name = 'Voucher'
        verbose_name_plural = 'Vouchere'
        constraints = [models.CheckConstraint(
            condition=Q(procent_reducere__gte=1) & Q(procent_reducere__lte=90), name='voucher_procent_valid',
            violation_error_message='Reducerea trebuie să fie între 1% și 90%!')]

    def __str__(self):
        return f"{self.cod} (-{self.procent_reducere}%)"


class Vizualizare(models.Model):
    utilizator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='vizualizari')
    produs = models.ForeignKey(Produs, on_delete=models.CASCADE, related_name='vizualizari')
    data_vizualizare = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-data_vizualizare']
        verbose_name = 'Vizualizare'
        verbose_name_plural = 'Vizualizări'

    def __str__(self):
        return f"{self.utilizator.username} -> {self.produs.nume}"


class Promotie(models.Model):
    nume = models.CharField(max_length=100)
    subiect = models.CharField(max_length=150)
    mesaj = models.TextField()
    data_creare = models.DateTimeField(auto_now_add=True)
    data_expirare = models.DateTimeField()
    procent_reducere = models.PositiveSmallIntegerField(default=10)
    cod_promotional = models.CharField(max_length=30, blank=True, default='')
    categorii = models.ManyToManyField(Categorie, related_name='promotii')

    class Meta:
        ordering = ['-data_creare']
        verbose_name = 'Promoție'
        verbose_name_plural = 'Promoții'

    def __str__(self):
        return f"{self.nume} (-{self.procent_reducere}%)"


class IncercareLogare(models.Model):
    username = models.CharField(max_length=150)
    ip = models.GenericIPAddressField(null=True, blank=True)
    data = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-data']
        verbose_name = 'Încercare de logare eșuată'
        verbose_name_plural = 'Încercări de logare eșuate'
        indexes = [models.Index(fields=['username', 'data'], name='incercare_user_data_idx')]

    def __str__(self):
        return f"{self.username} de la {self.ip}"


ZILE = ['Luni', 'Marți', 'Miercuri', 'Joi', 'Vineri', 'Sâmbătă', 'Duminică']
LUNI = ['Ianuarie', 'Februarie', 'Martie', 'Aprilie', 'Mai', 'Iunie', 'Iulie',
        'August', 'Septembrie', 'Octombrie', 'Noiembrie', 'Decembrie']


def data_romana(data, format="%A, %d %B %Y"):
    format = format.replace('%A', ZILE[data.weekday()]).replace('%B', LUNI[data.month - 1])
    return data.strftime(format.replace('%d', str(data.day)))


class Accesare(models.Model):
    utilizator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name='accesari')
    ip_client = models.GenericIPAddressField(null=True)
    url = models.CharField(max_length=500)
    parametri = models.JSONField(default=dict, blank=True)
    data = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['id']
        verbose_name = 'Accesare'
        verbose_name_plural = 'Accesări'

    def lista_parametri(self):
        return [(nume, ','.join(valori) or None) for nume, valori in self.parametri.items()]

    def string_url(self):
        return self.url

    def pagina(self):
        cale = self.url.split('?')[0].removeprefix('/magazin_muzica')
        return cale.rstrip('/') or '/'

    def calculeaza_data(self, format="%A, %d %B %Y", tip=""):
        data = timezone.localtime(self.data)
        if tip == "":
            return data_romana(data, format)
        if tip == "zi":
            text = data_romana(data, format)
        elif tip == "timp":
            text = data.strftime("%H:%M:%S")
        else:
            text = data_romana(data, format + ", ora %H:%M:%S")
        return f"<section><h2>Data și ora</h2><p>{text}</p></section>"

    def __str__(self):
        return (f"id: {self.id} | ip_client: {self.ip_client} | string_url: {self.string_url()} | "
                f"pagina: {self.pagina()} | calculeaza_data: {self.calculeaza_data()} | "
                f"lista_parametri: {self.lista_parametri()}")
