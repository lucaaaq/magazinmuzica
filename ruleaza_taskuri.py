import calendar
import datetime
import logging
import os
import sys
import time

import django
import schedule
from django.db import close_old_connections


def month_property(self):
    self.unit = 'days'
    self.unit_custom = 'months'
    return self


def on_day(self, day_number):
    self.ziuaProgramata = day_number
    return self


def ultima_zi_property(self):
    self.ziuaProgramata = -1
    return month_property(self)


def penultima_zi_property(self):
    self.ziuaProgramata = -2
    return month_property(self)


schedule.Job.month = property(month_property)
schedule.Job.on = on_day
schedule.Job.ultima_zi = property(ultima_zi_property)
schedule.Job.penultima_zi = property(penultima_zi_property)


def data_in_luna(an, luna, zi, ora):
    if zi < 0:
        zi = calendar.monthrange(an, luna)[1] + 1 + zi
    return datetime.datetime.combine(datetime.date(an, luna, zi), ora)


def adauga_luni(an, luna, nr_luni):
    luna = luna + nr_luni
    return an + (luna - 1) // 12, (luna - 1) % 12 + 1


schedule_next_run_initial = schedule.Job._schedule_next_run


def schedule_next_run_custom(self):
    if getattr(self, 'unit_custom', None) != 'months':
        return schedule_next_run_initial(self)

    ora = self.at_time or datetime.time(0, 0)
    zi = getattr(self, 'ziuaProgramata', 1)
    if zi > 28:
        raise schedule.ScheduleValueError(f"Nu toate lunile au ziua {zi}")

    if self.last_run is None:
        acum = datetime.datetime.now()
        self.next_run = data_in_luna(acum.year, acum.month, zi, ora)
        if self.next_run > acum:
            return
        an, luna = adauga_luni(acum.year, acum.month, self.interval)
    else:
        an, luna = adauga_luni(self.last_run.year, self.last_run.month, self.interval)
    self.next_run = data_in_luna(an, luna, zi, ora)


schedule.Job._schedule_next_run = schedule_next_run_custom


def ruleaza_sigur(task):
    def wrapper():
        close_old_connections()
        try:
            task()
        except Exception as e:
            logging.getLogger('magazin_muzica').error(f"Taskul {task.__name__} a eșuat: {e!r}")
    return wrapper


def run_scheduler():
    from django.conf import settings
    from magazin_muzica import tasks

    schedule.every(settings.K_MINUTE_STERGERE).minutes.do(ruleaza_sigur(tasks.sterge_utilizatori_neconfirmati))
    getattr(schedule.every(), settings.ZI_NEWSLETTER).at(settings.ORA_NEWSLETTER).do(
        ruleaza_sigur(tasks.newsletter))
    schedule.every(settings.M_MINUTE_CURATARE_LOGARI).minutes.do(ruleaza_sigur(tasks.curata_logari_esuate))
    getattr(schedule.every(), settings.ZI_RAPORT_STOC).at(settings.ORA_RAPORT_STOC).do(
        ruleaza_sigur(tasks.raport_stoc))
    job = schedule.every(settings.K_LUNI_ARHIVARE).ultima_zi.at(settings.ORA_ARHIVARE).do(
        ruleaza_sigur(tasks.arhiveaza_accesari))
    print(f"Arhivarea accesărilor este programată pe {job.next_run}")
    schedule.every().day.at(settings.ORA_NOTIFICARE_PROFIL).do(ruleaza_sigur(tasks.notifica_profil_incomplet))

    while True:
        schedule.run_pending()
        time.sleep(1)


if __name__ == "__main__":
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'magazinmuzica.settings')
    django.setup()
    try:
        run_scheduler()
    except KeyboardInterrupt:
        print("Scheduler oprit manual.")
        sys.exit()
