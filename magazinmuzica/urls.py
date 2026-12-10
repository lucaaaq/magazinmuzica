from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from django.views.generic import RedirectView

from magazin_muzica.sitemaps import sitemaps

urlpatterns = [
    path('admin/', admin.site.urls),
    path('magazin_muzica/', include('magazin_muzica.urls')),
    path('', RedirectView.as_view(url='/magazin_muzica/')),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler403 = 'magazin_muzica.views.handler_403'
