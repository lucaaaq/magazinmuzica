from django.contrib.auth.models import Group, Permission
from django.contrib.auth.signals import user_logged_out
from django.contrib.contenttypes.models import ContentType
from django.dispatch import receiver


def creeaza_grupuri(sender, **kwargs):
    from .models import Promotie
    Permission.objects.get_or_create(
        codename='vizualizeaza_oferta',
        content_type=ContentType.objects.get_for_model(Promotie),
        defaults={'name': 'Poate vizualiza oferta specială cu reducere de 50%'},
    )

    admin_produse, _ = Group.objects.get_or_create(name='Administratori_produse')
    admin_produse.permissions.set(Permission.objects.filter(content_type__model='produs'))

    admin_site, _ = Group.objects.get_or_create(name='Administratori_site')
    admin_site.permissions.set(Permission.objects.all())

    moderatori, _ = Group.objects.get_or_create(name='Moderatori')
    moderatori.permissions.set(Permission.objects.filter(codename__in=['view_utilizator', 'change_utilizator']))


@receiver(user_logged_out)
def sterge_permisiune_oferta(sender, request, user, **kwargs):
    if user:
        user.user_permissions.remove(Permission.objects.get(codename='vizualizeaza_oferta'))
