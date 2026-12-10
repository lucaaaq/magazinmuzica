import os
from pathlib import Path

from django.contrib.messages import constants as message_constants

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-magazin-muzica-secret-key-2026'
DEBUG = True
ALLOWED_HOSTS = ['127.0.0.1', 'localhost']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.postgres',
    'django.contrib.sitemaps',
    'magazin_muzica.apps.MagazinMuzicaConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'magazin_muzica.middleware.AccesareMiddleware',
]

ROOT_URLCONF = 'magazinmuzica.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'magazin_muzica.ctx_processors.date_globale_site',
            ],
        },
    },
]

WSGI_APPLICATION = 'magazinmuzica.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'OPTIONS': {'options': '-c search_path=django,public'},
        'NAME': 'magazin_muzica_db',
        'USER': 'luca_muzica',
        'PASSWORD': 'muzica_pass_2026',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'ro-ro'
TIME_ZONE = 'Europe/Bucharest'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

DATE_FIRMA = {
    'nume_firma': 'Symphonia Music Store S.R.L.',
    'an_infiintare': 2014,
    'telefon': '+40 722 456 789',
    'adresa_sediu': 'Str. Academiei nr. 14, Sector 1, București',
    'email_contact': 'contact@symphoniamusic.ro',
    'program_atelier': 'Luni - Vineri: 10:00 - 19:00',
}

STOC_MIN = 3
PROD_PER_PAG = 6
K_PRODUSE_SIMILARE = 3

OPTIUNI_PROD_PER_PAG = [6, 12, 18, 24]
DIR_MESAJE = BASE_DIR / 'magazin_muzica' / 'Mesaje_nerezolvate'
MESSAGE_LEVEL = message_constants.DEBUG

AUTH_USER_MODEL = 'magazin_muzica.Utilizator'
LOGIN_URL = 'magazin_muzica:login'

ORE_VALABILITATE_COD_CONFIRMARE = 24

N_VIZUALIZARI_MAX = 5
K_VIZUALIZARI_PROMOTIE = 2
TEMPLATE_PROMOTII = {
    'chitare': 'magazin_muzica/email/promotie_chitare.txt',
    'claviaturi': 'magazin_muzica/email/promotie_claviaturi.txt',
}

K1_LOGARI_ESUATE = 3
K2_LOGARI_ESUATE = 5
MIN_INTERVAL_LOGARI = 2
T_SUSPENDARE_MINUTE = 10

N_MAX_403 = 5

URL_SITE = 'http://127.0.0.1:8000'
K_MINUTE_STERGERE = 2
T_MINUTE_NECONFIRMAT = 60 * 24
ZI_NEWSLETTER = 'tuesday'
ORA_NEWSLETTER = '10:00'
X_MINUTE_NEWSLETTER = 30
M_MINUTE_CURATARE_LOGARI = 10
ZI_RAPORT_STOC = 'friday'
ORA_RAPORT_STOC = '18:00'

K_LUNI_ARHIVARE = 1
ORA_ARHIVARE = '23:00'
V_ZILE_ARHIVARE = 30
D_MAX_ARHIVA_KB = 100
DIR_ARHIVE = BASE_DIR / 'arhive_accesari'

CAMPURI_PROFIL_IMPORTANTE = ['data_nasterii', 'instrument_preferat']
ORA_NOTIFICARE_PROFIL = '09:00'
NZL_ZILE = 3

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = 'noreply@symphoniamusic.ro'
SERVER_EMAIL = DEFAULT_FROM_EMAIL
EMAIL_SUBJECT_PREFIX = '[Symphonia] '
ADMINS = [
    'Admin Principal <admin.principal@symphoniamusic.ro>',
    'Admin Tehnic <admin.tehnic@symphoniamusic.ro>',
]

os.makedirs(BASE_DIR / 'logs', exist_ok=True)
NIVELE_LOG = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {funcName} linia:{lineno} proces:{process:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'filters': {
        f'doar_{nivel}': {
            '()': 'django.utils.log.CallbackFilter',
            'callback': lambda mesaj, nivel=nivel: mesaj.levelname == nivel,
        }
        for nivel in NIVELE_LOG
    },
    'handlers': {
        'consola': {'level': 'WARNING', 'class': 'logging.StreamHandler', 'formatter': 'simple'},
        **{
            f'fisier_{nivel}': {
                'level': nivel,
                'class': 'logging.FileHandler',
                'filename': BASE_DIR / 'logs' / f'{nivel.lower()}.log',
                'formatter': 'verbose',
                'filters': [f'doar_{nivel}'],
                'encoding': 'utf-8',
            }
            for nivel in NIVELE_LOG
        },
    },
    'loggers': {
        'magazin_muzica': {
            'handlers': ['consola'] + [f'fisier_{nivel}' for nivel in NIVELE_LOG],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}
