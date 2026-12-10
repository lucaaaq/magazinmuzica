import os
import threading

from django.apps import AppConfig


class MagazinMuzicaConfig(AppConfig):
    name = 'magazin_muzica'
    verbose_name = 'Magazin Muzică'

    def ready(self):
        from django.db.models.signals import post_migrate
        from . import signals
        post_migrate.connect(signals.creeaza_grupuri, sender=self)

        if os.environ.get('RUN_MAIN') == 'true':
            import ruleaza_taskuri
            threading.Thread(target=ruleaza_taskuri.run_scheduler, daemon=True).start()
