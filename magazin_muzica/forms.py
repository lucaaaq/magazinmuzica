from datetime import date
from decimal import Decimal

from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError

from .models import (Brand, Categorie, Departament, Furnizor, Produs, Profil, Promotie, ServiciuAditional,
                     TipMesaj, Utilizator)
from .utils import calculeaza_varsta, cod_cerere_valid, genereaza_cod_cerere
from .validators import (data_din_cnp, extrage_cuvinte, valideaza_caractere_produs, valideaza_cnp,
                         valideaza_email_netemporar, valideaza_fara_linkuri, valideaza_incepe_cu_majuscula,
                         valideaza_majuscula_dupa_separator, valideaza_numar_cuvinte, valideaza_text_majuscula)


class FiltruProduseForm(forms.Form):
    nume = forms.CharField(required=False, max_length=120, label='Numele conține')
    descriere = forms.CharField(required=False, max_length=200, label='Descrierea conține')
    pret_min = forms.DecimalField(required=False, min_value=0, label='Preț minim',
                                  error_messages={'min_value': 'Prețul minim nu poate fi negativ.'})
    pret_max = forms.DecimalField(required=False, min_value=0, label='Preț maxim',
                                  error_messages={'min_value': 'Prețul maxim nu poate fi negativ.'})
    stoc_min = forms.IntegerField(required=False, min_value=0, label='Stoc minim',
                                  error_messages={'min_value': 'Stocul minim nu poate fi negativ.'})
    nivel_recomandat = forms.ChoiceField(required=False, label='Nivel',
                                         choices=[('', 'Oricare')] + Produs.NivelRecomandat.choices)
    material_principal = forms.CharField(required=False, max_length=80, label='Material')
    greutate_max = forms.FloatField(required=False, label='Greutate maximă (kg)')
    acustic = forms.NullBooleanField(required=False, label='Acustic',
                                     widget=forms.Select(choices=[('', 'Oricare'), ('true', 'Da'), ('false', 'Nu')]))
    garantie_min = forms.IntegerField(required=False, min_value=0, label='Garanție minimă (luni)')
    adaugat_dupa = forms.DateField(required=False, label='Adăugat după',
                                   widget=forms.DateInput(attrs={'type': 'date'}))
    categorie = forms.ModelChoiceField(Categorie.objects.all(), required=False, empty_label='Toate')
    brand = forms.ModelChoiceField(Brand.objects.all(), required=False, empty_label='Toate')
    furnizor = forms.ModelChoiceField(Furnizor.objects.all(), required=False, empty_label='Toți')
    serviciu = forms.ModelChoiceField(ServiciuAditional.objects.all(), required=False, empty_label='Oricare',
                                      label='Serviciu adițional')
    cuvant_cheie = forms.CharField(required=False, max_length=40, label='Tag')
    doar_cu_imagine = forms.BooleanField(required=False, label='Doar cu imagine')
    prod_per_pag = forms.TypedChoiceField(coerce=int, label='Produse pe pagină',
                                          choices=[(n, n) for n in settings.OPTIUNI_PROD_PER_PAG],
                                          error_messages={'invalid_choice': 'Număr de produse pe pagină nepermis.'})
    nr_coloane = forms.TypedChoiceField(coerce=int, label='Coloane', choices=[(1, 1), (2, 2), (3, 3)],
                                        error_messages={'invalid_choice': 'Se pot alege doar 1, 2 sau 3 coloane.'})
    col = forms.ChoiceField(required=False, label='Sortează după', choices=[
        ('pret', 'Preț'), ('nume', 'Nume'), ('stoc', 'Stoc'), ('data_adaugare', 'Data adăugării')])
    sort = forms.ChoiceField(required=False, label='Ordine', choices=[
        ('', 'Implicită'), ('a', 'Ascendentă'), ('d', 'Descendentă')])

    def __init__(self, *args, categorie_fixa=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.categorie_fixa = categorie_fixa
        if categorie_fixa:
            self.fields['categorie'].widget = forms.HiddenInput(attrs={'readonly': True})

    def clean_nume(self):
        nume = self.cleaned_data['nume']
        if len(nume) == 1:
            raise ValidationError('Introduceți cel puțin 2 caractere pentru căutarea după nume.')
        return nume

    def clean_greutate_max(self):
        greutate = self.cleaned_data['greutate_max']
        if greutate is not None and greutate <= 0:
            raise ValidationError('Greutatea maximă trebuie să fie strict pozitivă.')
        return greutate

    def clean_adaugat_dupa(self):
        data = self.cleaned_data['adaugat_dupa']
        if data and data > date.today():
            raise ValidationError('Data adăugării nu poate fi în viitor.')
        return data

    def clean_categorie(self):
        categorie = self.cleaned_data['categorie']
        if self.categorie_fixa and categorie != self.categorie_fixa:
            raise ValidationError('Categoria nu poate fi modificată pe pagina unei categorii!')
        return categorie

    def clean(self):
        cd = super().clean()
        if cd.get('pret_min') and cd.get('pret_max') and cd['pret_min'] > cd['pret_max']:
            raise ValidationError('Prețul minim nu poate fi mai mare decât prețul maxim.')
        return cd


class ContactForm(forms.Form):
    nume = forms.CharField(max_length=10,
                           validators=[valideaza_text_majuscula, valideaza_majuscula_dupa_separator],
                           error_messages={'max_length': 'Numele poate avea maxim 10 caractere.'})
    prenume = forms.CharField(required=False, max_length=30,
                              help_text='Prenumele pot fi separate prin spațiu sau cratimă (ex: Ana-Maria).',
                              validators=[valideaza_text_majuscula, valideaza_majuscula_dupa_separator])
    cnp = forms.CharField(required=False, min_length=13, max_length=13, label='CNP', validators=[valideaza_cnp],
                          error_messages={'min_length': 'CNP-ul trebuie să aibă exact 13 caractere.',
                                          'max_length': 'CNP-ul trebuie să aibă exact 13 caractere.'})
    data_nasterii = forms.DateField(label='Data nașterii', widget=forms.DateInput(attrs={'type': 'date'}))
    email = forms.EmailField(label='E-mail', validators=[valideaza_email_netemporar])
    confirmare_email = forms.EmailField(label='Confirmare e-mail')
    telefon = forms.CharField(required=False, max_length=15, help_text='Format: 07xxxxxxxx sau +407xxxxxxxx.')
    tip_mesaj = forms.ChoiceField(label='Tip mesaj',
                                  error_messages={'invalid_choice': 'Tipul de mesaj nu există în baza de date.'})
    departament = forms.ChoiceField(label='Departament destinație',
                                    error_messages={'invalid_choice': 'Departamentul nu există în baza de date.'})
    subiect = forms.CharField(max_length=100, validators=[valideaza_text_majuscula, valideaza_fara_linkuri])
    minim_zile_asteptare = forms.IntegerField(
        min_value=1, max_value=30,
        label='Pentru review-uri/cereri minimul de zile de așteptare trebuie setat de la 4 încolo '
              'iar pentru cereri/întrebări de la 2 încolo. Maximul e 30.',
        error_messages={'max_value': 'Maximul de zile de așteptare este 30.'})
    mesaj = forms.CharField(label='Mesaj (vă rugăm să vă semnați la final cu numele)', widget=forms.Textarea,
                            validators=[valideaza_fara_linkuri, valideaza_numar_cuvinte])
    imagine1 = forms.ImageField(required=False, label='Imagine 1')
    imagine2 = forms.ImageField(required=False, label='Imagine 2')
    imagine3 = forms.ImageField(required=False, label='Imagine 3')
    gdpr = forms.BooleanField(label='Sunt de acord cu prelucrarea datelor personale (GDPR)',
                              error_messages={'required': 'Trebuie să vă dați acordul pentru prelucrarea datelor.'})
    cod_cerere = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        neselectat = [('neselectat', 'neselectat')]
        self.fields['tip_mesaj'].choices = neselectat + list(TipMesaj.objects.values_list('cod', 'nume'))
        self.fields['departament'].choices = neselectat + list(Departament.objects.values_list('cod', 'nume'))
        self.fields['cod_cerere'].initial = genereaza_cod_cerere()

    def clean_data_nasterii(self):
        ani, luni = calculeaza_varsta(self.cleaned_data['data_nasterii'])
        if ani < 18:
            raise ValidationError('Expeditorul trebuie să fie major (minim 18 ani).')
        return self.cleaned_data['data_nasterii']

    def clean_tip_mesaj(self):
        if self.cleaned_data['tip_mesaj'] == 'neselectat':
            raise ValidationError('Selectați un tip de mesaj.')
        return self.cleaned_data['tip_mesaj']

    def clean_departament(self):
        if self.cleaned_data['departament'] == 'neselectat':
            raise ValidationError('Selectați un departament.')
        return self.cleaned_data['departament']

    def clean_gdpr(self):
        if not self.cleaned_data['gdpr']:
            raise ValidationError('Fără acordul GDPR mesajul nu poate fi trimis.')
        return True

    def clean_cod_cerere(self):
        if not cod_cerere_valid(self.cleaned_data['cod_cerere']):
            raise ValidationError('Codul cererii este invalid - cererea nu a fost generată de site.')
        return self.cleaned_data['cod_cerere']

    def clean(self):
        cd = super().clean()
        if cd.get('email') and cd.get('confirmare_email') and cd['email'] != cd['confirmare_email']:
            self.add_error('confirmare_email', 'Adresa de e-mail și confirmarea ei nu coincid.')

        if cd.get('nume') and cd.get('mesaj'):
            if extrage_cuvinte(cd['mesaj'])[-1] != extrage_cuvinte(cd['nume'])[-1]:
                self.add_error('mesaj', f'Mesajul trebuie semnat: ultimul cuvânt trebuie să fie „{cd["nume"]}”.')

        if cd.get('cnp') and cd.get('data_nasterii') and data_din_cnp(cd['cnp']) != cd['data_nasterii']:
            self.add_error('cnp', 'CNP-ul nu corespunde cu data nașterii.')

        tip = TipMesaj.objects.filter(cod=cd.get('tip_mesaj')).first()
        if tip and cd.get('minim_zile_asteptare') and cd['minim_zile_asteptare'] < tip.min_zile_asteptare:
            self.add_error('minim_zile_asteptare',
                           f'Pentru „{tip.nume}” trebuie cel puțin {tip.min_zile_asteptare} zile de așteptare.')
        if tip and cd.get('departament') and not tip.departamente.filter(cod=cd['departament']).exists():
            self.add_error('departament', f'Departamentul ales nu primește mesaje de tip „{tip.nume}”.')
        return cd


class ProdusForm(forms.ModelForm):
    nume = forms.CharField(max_length=120, label='Denumirea instrumentului',
                           validators=[valideaza_incepe_cu_majuscula, valideaza_caractere_produs],
                           error_messages={'required': 'Denumirea instrumentului este obligatorie.'})
    material_principal = forms.CharField(required=False, max_length=80, label='Material principal',
                                         validators=[valideaza_incepe_cu_majuscula])
    pret_achizitie = forms.DecimalField(max_digits=10, decimal_places=2, label='Preț de achiziție (RON)',
                                        help_text='Prețul cu care magazinul cumpără instrumentul.',
                                        error_messages={'required': 'Prețul de achiziție este obligatoriu.'})
    procent_adaos = forms.IntegerField(label='Adaos comercial (%)',
                                       help_text='Prețul final = preț achiziție × (1 + adaos / 100).',
                                       error_messages={'required': 'Adaosul comercial este obligatoriu.'})

    class Meta:
        model = Produs
        fields = ['nume', 'descriere', 'categorie', 'brand', 'furnizor', 'stoc', 'nivel_recomandat',
                  'material_principal', 'greutate_kg', 'acustic', 'garantie_luni', 'taguri', 'imagine']
        labels = {'stoc': 'Bucăți în depozit', 'garantie_luni': 'Garanție (luni)'}
        error_messages = {
            'categorie': {'required': 'Alegeți categoria.'},
            'brand': {'required': 'Alegeți brandul.'},
            'stoc': {'required': 'Stocul este obligatoriu.', 'invalid': 'Stocul trebuie să fie un număr întreg.'},
            'imagine': {'invalid_image': 'Fișierul încărcat nu este o imagine validă.'},
        }

    def clean_nume(self):
        if Produs.objects.filter(nume__iexact=self.cleaned_data['nume']).exists():
            raise ValidationError('Există deja un instrument cu această denumire.')
        return self.cleaned_data['nume']

    def clean_stoc(self):
        if self.cleaned_data['stoc'] > 1000:
            raise ValidationError('Nu se pot recepționa mai mult de 1000 de bucăți odată.')
        return self.cleaned_data['stoc']

    def clean_pret_achizitie(self):
        if self.cleaned_data['pret_achizitie'] <= 0:
            raise ValidationError('Prețul de achiziție trebuie să fie strict pozitiv.')
        return self.cleaned_data['pret_achizitie']

    def clean_procent_adaos(self):
        if not 0 <= self.cleaned_data['procent_adaos'] <= 300:
            raise ValidationError('Adaosul comercial trebuie să fie între 0% și 300%.')
        return self.cleaned_data['procent_adaos']

    def clean(self):
        cd = super().clean()
        if cd.get('pret_achizitie') and cd.get('procent_adaos') is not None:
            cd['pret'] = (cd['pret_achizitie'] * (100 + cd['procent_adaos']) / 100).quantize(Decimal('0.01'))
            if cd.get('nivel_recomandat') == 'incepator' and cd['pret'] > 5000:
                raise ValidationError(f'Un instrument pentru începători nu poate costa peste 5000 RON '
                                      f'(prețul calculat este {cd["pret"]} RON).')
        return cd


CAMPURI_UTILIZATOR = ['first_name', 'last_name', 'email', 'telefon', 'tara', 'judet', 'oras', 'strada']
ETICHETE_UTILIZATOR = {'first_name': 'Prenume', 'last_name': 'Nume', 'tara': 'Țară', 'judet': 'Județ', 'oras': 'Oraș'}


class InregistrareForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Utilizator
        fields = ['username'] + CAMPURI_UTILIZATOR
        labels = ETICHETE_UTILIZATOR

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for camp in CAMPURI_UTILIZATOR:
            self.fields[camp].required = True

    def clean_username(self):
        if self.cleaned_data['username'].lower() == 'admin':
            raise ValidationError('Nu puteți folosi acest username.')
        return super().clean_username()


class UtilizatorForm(forms.ModelForm):
    class Meta:
        model = Utilizator
        fields = CAMPURI_UTILIZATOR
        labels = ETICHETE_UTILIZATOR

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for camp in CAMPURI_UTILIZATOR:
            self.fields[camp].required = True


class ProfilForm(forms.ModelForm):
    class Meta:
        model = Profil
        fields = ['data_nasterii', 'instrument_preferat', 'nivel_experienta', 'despre_mine']
        labels = {'data_nasterii': 'Data nașterii', 'instrument_preferat': 'Instrument preferat',
                  'nivel_experienta': 'Nivel de experiență', 'despre_mine': 'Despre mine'}
        widgets = {'data_nasterii': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
                   'despre_mine': forms.Textarea(attrs={'rows': 3})}


class LoginForm(AuthenticationForm):
    ramane_logat = forms.BooleanField(required=False, label='Ține-mă minte (o zi)')

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.blocat:
            raise ValidationError('Contul tău a fost blocat de un moderator.', code='blocat')
        if not user.email_confirmat and not user.is_superuser:
            raise ValidationError('Trebuie să îți confirmi adresa de e-mail înainte de a te loga.',
                                  code='email_neconfirmat')


class PromotieForm(forms.ModelForm):
    durata_zile = forms.IntegerField(min_value=1, max_value=90, initial=7, label='Timp promoție (zile)')

    class Meta:
        model = Promotie
        fields = ['nume', 'subiect', 'mesaj', 'durata_zile', 'procent_reducere', 'cod_promotional', 'categorii']
        widgets = {'categorii': forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        categorii = Categorie.objects.filter(slug__in=settings.TEMPLATE_PROMOTII)
        self.fields['categorii'].queryset = categorii
        self.fields['categorii'].initial = categorii
