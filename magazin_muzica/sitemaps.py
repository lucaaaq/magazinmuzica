from django.contrib.sitemaps import GenericSitemap, Sitemap
from django.urls import reverse

from .models import Brand, Categorie, MagazinFizic, Produs


class ProdusSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.9

    def items(self):
        return Produs.objects.all()

    def lastmod(self, obj):
        return obj.data_adaugare


class PaginiStaticeSitemap(Sitemap):
    changefreq = 'monthly'
    priority = 0.5

    def items(self):
        return ['index', 'despre', 'istoric', 'produse', 'contact', 'cos_virtual']

    def location(self, item):
        return reverse('magazin_muzica:' + item)


sitemaps = {
    'statice': PaginiStaticeSitemap,
    'produse': ProdusSitemap,
    'categorii': GenericSitemap({'queryset': Categorie.objects.all()}, priority=0.8, changefreq='weekly'),
    'branduri': GenericSitemap({'queryset': Brand.objects.all()}, priority=0.6, changefreq='monthly'),
    'magazine': GenericSitemap({'queryset': MagazinFizic.objects.all()}, priority=0.6, changefreq='monthly'),
}
