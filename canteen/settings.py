import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-canteen-default-key-change-in-production')
DEBUG = os.environ.get('DEBUG', 'True') == 'True'
CAFE_HOST = os.environ.get('CAFE_HOST', '127.0.0.1')

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'menu',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'canteen.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.i18n',
            ],
        },
    },
]

WSGI_APPLICATION = 'canteen.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en'
TIME_ZONE = 'Asia/Kathmandu'
USE_I18N = True
USE_L10N = True
USE_TZ = True

from django.utils.translation import gettext_lazy as _
LANGUAGES = [
    ('en', _('English')),
    ('ne', _('Nepali')),
]

LOCALE_PATHS = [BASE_DIR / 'locale']

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Auth
LOGIN_URL = '/admin/login/'

# ── Khalti Payment Gateway ──────────────────────────────────
KHALTI_SECRET_KEY = os.environ.get('KHALTI_SECRET_KEY', '')
KHALTI_PUBLIC_KEY = os.environ.get('KHALTI_PUBLIC_KEY', '')
# Sandbox: https://dev.khalti.com/api/v2   Production: https://khalti.com/api/v2
KHALTI_BASE_URL   = os.environ.get('KHALTI_BASE_URL', 'https://dev.khalti.com/api/v2')

# ── eSewa Payment Gateway ────────────────────────────────────
# Sandbox merchant code: EPAYTEST  |  secret: 8gBm/:&EnhH.1/q
# Production: replace with your merchant credentials from eSewa dashboard
ESEWA_PRODUCT_CODE = os.environ.get('ESEWA_PRODUCT_CODE', 'EPAYTEST')
ESEWA_SECRET_KEY   = os.environ.get('ESEWA_SECRET_KEY', '8gBm/:&EnhH.1/q')
# Sandbox: https://rc-epay.esewa.com.np   Production: https://epay.esewa.com.np
ESEWA_BASE_URL     = os.environ.get('ESEWA_BASE_URL', 'https://rc-epay.esewa.com.np')

# ── FonePay Payment Gateway ──────────────────────────────────
# Get your PID and secret key from https://fonepay.com/merchant
FONEPAY_PID        = os.environ.get('FONEPAY_PID', 'NCIT')
FONEPAY_SECRET_KEY = os.environ.get('FONEPAY_SECRET_KEY', 'fonepay_secret_here')
# Sandbox: https://dev-clientapi.fonepay.com   Production: https://clientapi.fonepay.com
FONEPAY_BASE_URL   = os.environ.get('FONEPAY_BASE_URL', 'https://dev-clientapi.fonepay.com')

