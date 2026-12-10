from django.urls import path, re_path

from . import views, views_utilizatori

app_name = 'magazin_muzica'

urlpatterns = [
    path('', views.index, name='index'),
    path('info/', views.info, name='info'),
    path('log/', views.log, name='log'),
    re_path(r'^accesare(?P<id>\d+)/?$', views.accesare, name='accesare'),
    path('despre/', views.despre, name='despre'),
    path('istoric/', views.istoric, name='istoric'),
    path('cos_virtual/', views.cos_virtual, name='cos_virtual'),

    path('produse/', views.produse, name='produse'),
    path('produse/adauga/', views.adauga_produs, name='adauga_produs'),
    path('categorii/<str:nume_categorie>/', views.produse, name='categorie'),
    path('produs/<int:id>/', views.produs, name='produs'),
    path('brand/<int:id>/', views.brand, name='brand'),
    path('magazin/<int:id>/', views.magazin, name='magazin'),

    path('contact/', views.contact, name='contact'),
    path('mesaje/<slug:departament>/', views.mesaje, name='mesaje'),

    path('inregistrare/', views_utilizatori.inregistrare, name='inregistrare'),
    path('login/', views_utilizatori.login_view, name='login'),
    path('logout/', views_utilizatori.logout_view, name='logout'),
    path('profil/', views_utilizatori.profil, name='profil'),
    path('profil/editeaza/', views_utilizatori.editeaza_profil, name='editeaza_profil'),
    path('profil/parola/', views_utilizatori.schimba_parola, name='schimba_parola'),
    path('confirma_mail/<str:cod>/', views_utilizatori.confirma_mail, name='confirma_mail'),
    path('retrimite_confirmare/', views_utilizatori.retrimite_confirmare, name='retrimite_confirmare'),
    path('cere_deblocare/', views_utilizatori.cere_deblocare, name='cere_deblocare'),
    path('deblocare/<str:cod>/', views_utilizatori.deblocare, name='deblocare'),

    path('promotii/', views.promotii, name='promotii'),
    path('interzis/', views.interzis, name='interzis'),
    path('oferta/', views.oferta, name='oferta'),
    path('oferta/activeaza/', views.activeaza_oferta, name='activeaza_oferta'),
]
