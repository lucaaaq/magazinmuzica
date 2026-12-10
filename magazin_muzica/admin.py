import csv
import logging

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.http import HttpResponse
from django.utils import timezone
from django.utils.html import format_html

from .models import (Accesare, Angajat, Brand, Categorie, Comanda, Departament, Furnizor, IncercareLogare,
                     ListaFavorite, MagazinFizic, Produs, Promotie, RaionAcustic, Review, ServiciuAditional,
                     TipMesaj, Utilizator, Vizualizare, Voucher)
from .utils import trimite_mail

logger = logging.getLogger('magazin_muzica')

admin.site.site_title = 'Admin Symphonia Music'
admin.site.site_header = 'Panou de Administrare - Symphonia Music Store'
admin.site.index_title = 'Administrare catalog și showroom-uri'
admin.site.site_url = '/magazin_muzica/'


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ('nume', 'culoare_formatata', 'sigla', 'ordine_afisare')
    search_fields = ('nume', 'descriere')
    search_help_text = 'Caută după nume sau descriere.'

    @admin.display(description='Culoare', ordering='culoare')
    def culoare_formatata(self, obj):
        return format_html('<b style="color: {};"><i>{}</i></b>', obj.culoare, obj.culoare)


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('nume', 'tara_origine', 'an_infiintare', 'website')
    list_filter = ('tara_origine',)
    search_fields = ('nume', 'tara_origine')
    search_help_text = 'Caută după nume sau țara de origine.'


@admin.register(Furnizor)
class FurnizorAdmin(admin.ModelAdmin):
    list_display = ('nume', 'email', 'oras', 'activ')
    search_fields = ('nume', 'email')
    search_help_text = 'Caută după nume sau e-mail.'


@admin.register(ServiciuAditional)
class ServiciuAditionalAdmin(admin.ModelAdmin):
    list_display = ('nume', 'tip_serviciu', 'pret_serviciu')
    search_fields = ('nume', 'descriere')
    search_help_text = 'Caută după nume sau descriere.'


@admin.register(MagazinFizic)
class MagazinFizicAdmin(admin.ModelAdmin):
    list_display = ('nume', 'oras', 'adresa', 'status')
    search_fields = ('nume', 'adresa')
    search_help_text = 'Caută după nume sau adresă.'


@admin.register(RaionAcustic)
class RaionAcusticAdmin(admin.ModelAdmin):
    list_display = ('cod_raion', 'nume_zona', 'adresa_magazin', 'izolat_fonic')
    search_fields = ('cod_raion', 'nume_zona')
    search_help_text = 'Caută după codul raionului sau numele zonei.'

    @admin.display(description='Magazin (one-to-many)')
    def adresa_magazin(self, obj):
        return f'{obj.magazin.nume} - {obj.magazin.adresa}'


@admin.register(Produs)
class ProdusAdmin(admin.ModelAdmin):
    list_display = ('pret', 'nume', 'categorie', 'brand_si_tara', 'stoc')
    list_display_links = ('nume',)
    list_filter = ('categorie', 'brand', 'nivel_recomandat', 'acustic')
    list_per_page = 5
    ordering = ('-pret',)
    search_fields = ('nume', 'descriere')
    search_help_text = 'Caută după nume sau după cuvinte din descriere.'
    actions = ['exporta_csv', 'stoc_10']
    fieldsets = (
        ('Date principale', {'fields': ('nume', 'slug', 'categorie', 'brand', 'pret', 'stoc',
                                        'nivel_recomandat', 'acustic')}),
        ('Detalii opționale', {'classes': ('collapse',),
                               'fields': ('descriere', 'material_principal', 'greutate_kg', 'garantie_luni',
                                          'furnizor', 'taguri', 'imagine', 'servicii_aditionale')}),
    )

    @admin.display(description='Brand (țara)')
    def brand_si_tara(self, obj):
        return f'{obj.brand.nume} ({obj.brand.tara_origine})'

    @admin.action(description='Exportă produsele selectate în CSV')
    def exporta_csv(self, request, queryset):
        raspuns = HttpResponse(content_type='text/csv')
        raspuns['Content-Disposition'] = 'attachment; filename="produse.csv"'
        writer = csv.writer(raspuns)
        writer.writerow(['id', 'nume', 'pret', 'stoc'])
        for p in queryset:
            writer.writerow([p.id, p.nume, p.pret, p.stoc])
        return raspuns

    @admin.action(description='Setează stocul la 10 bucăți')
    def stoc_10(self, request, queryset):
        self.message_user(request, f'Stoc actualizat pentru {queryset.update(stoc=10)} produse.')


@admin.register(Departament)
class DepartamentAdmin(admin.ModelAdmin):
    list_display = ('nume', 'cod', 'sef')
    search_fields = ('nume', 'descriere')
    search_help_text = 'Caută după nume sau descriere.'


@admin.register(TipMesaj)
class TipMesajAdmin(admin.ModelAdmin):
    list_display = ('nume', 'cod', 'min_zile_asteptare')
    search_fields = ('nume', 'cod')
    search_help_text = 'Caută după nume sau cod.'


@admin.register(Utilizator)
class UtilizatorAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'email_confirmat', 'stare')
    search_fields = ('username', 'email')
    search_help_text = 'Caută după username sau e-mail.'
    fieldsets = UserAdmin.fieldsets + (
        ('Date suplimentare', {'fields': ('telefon', 'tara', 'judet', 'oras', 'strada', 'email_confirmat')}),
        ('Moderare', {'fields': ('blocat', 'data_blocarii')}),
    )

    @admin.display(description='Stare')
    def stare(self, obj):
        if obj.blocat:
            return format_html('<span class="utilizator-blocat">{}</span>', 'Blocat')
        return 'Activ'

    def get_readonly_fields(self, request, obj=None):
        if obj and not request.user.is_superuser and request.user.groups.filter(name='Moderatori').exists():
            toate = [f.name for f in Utilizator._meta.get_fields() if not f.auto_created]
            return [camp for camp in toate if camp not in ('first_name', 'last_name', 'email', 'blocat')]
        return ['data_blocarii']

    def save_model(self, request, obj, form, change):
        if 'blocat' in form.changed_data:
            obj.data_blocarii = timezone.now() if obj.blocat else None
            stare = 'blocat' if obj.blocat else 'deblocat'
            logger.warning(f"Utilizatorul {obj.username} a fost {stare} de {request.user.username}")
            trimite_mail(f'Contul tău a fost {stare}', 'magazin_muzica/email/stare_cont.html',
                         {'utilizator': obj, 'stare': stare}, obj.email)
        super().save_model(request, obj, form, change)


@admin.register(Angajat)
class AngajatAdmin(admin.ModelAdmin):
    list_display = ('utilizator', 'functie', 'departament')
    search_fields = ('utilizator__username', 'functie')
    search_help_text = 'Caută după username sau funcție.'


@admin.register(Comanda)
class ComandaAdmin(admin.ModelAdmin):
    list_display = ('id', 'utilizator', 'data_inregistrare', 'status')
    search_fields = ('utilizator__username', 'adresa_livrare')
    search_help_text = 'Caută după username sau adresa de livrare.'


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('produs', 'utilizator', 'rating')
    search_fields = ('produs__nume', 'comentariu')
    search_help_text = 'Caută după produs sau comentariu.'


@admin.register(ListaFavorite)
class ListaFavoriteAdmin(admin.ModelAdmin):
    list_display = ('nume', 'utilizator')
    search_fields = ('nume', 'utilizator__username')
    search_help_text = 'Caută după nume sau username.'


@admin.register(Voucher)
class VoucherAdmin(admin.ModelAdmin):
    list_display = ('cod', 'procent_reducere', 'folosit')
    search_fields = ('cod', 'utilizator__username')
    search_help_text = 'Caută după cod sau username.'


@admin.register(Vizualizare)
class VizualizareAdmin(admin.ModelAdmin):
    list_display = ('utilizator', 'produs', 'data_vizualizare')
    search_fields = ('utilizator__username', 'produs__nume')
    search_help_text = 'Caută după username sau produs.'


@admin.register(Promotie)
class PromotieAdmin(admin.ModelAdmin):
    list_display = ('nume', 'procent_reducere', 'data_expirare')
    search_fields = ('nume', 'subiect')
    search_help_text = 'Caută după nume sau subiect.'


@admin.register(IncercareLogare)
class IncercareLogareAdmin(admin.ModelAdmin):
    list_display = ('username', 'ip', 'data')
    search_fields = ('username', 'ip')
    search_help_text = 'Caută după username sau IP.'


@admin.register(Accesare)
class AccesareAdmin(admin.ModelAdmin):
    list_display = ('id', 'url', 'utilizator', 'ip_client', 'data')
    search_fields = ('url', 'ip_client')
    search_help_text = 'Caută după URL sau IP.'
