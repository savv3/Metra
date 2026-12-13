"""Django settings for Metra.

Every value that differs between installations is read from an environment
variable prefixed with ``METRA_``. See ``.env.example`` for the full list.
"""

import os
import tomllib
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.utils.translation import gettext_lazy as _

from config.plugins import enabled_apps, enabled_names

BASE_DIR = Path(__file__).resolve().parent.parent

# The release version. pyproject.toml is its only source; see docs/releasing.md.
with open(BASE_DIR / "pyproject.toml", "rb") as pyproject:
    METRA_VERSION = tomllib.load(pyproject)["project"]["version"]


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


DEBUG = env_bool("METRA_DEBUG")

# A public demo site: anyone logs in as demo/demo, every page says it is a
# demo, no email or SMS leaves it, and the worker puts the made-up demo data
# back every night (manage.py reset_demo). Never turn it on for real data.
DEMO = env_bool("METRA_DEMO")
DEMO_RESET_TIME = os.environ.get("METRA_DEMO_RESET_TIME") or "03:00"
DEMO_USERNAME = "demo"
DEMO_PASSWORD = "demo"

SECRET_KEY = os.environ.get("METRA_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured(
            "Set METRA_SECRET_KEY, or METRA_DEBUG=true for local development."
        )
    SECRET_KEY = "insecure-development-key"
elif not DEBUG and SECRET_KEY in {"change-me", "insecure-development-key"}:
    # The key signs sessions and password resets; a published one lets anyone forge them.
    raise ImproperlyConfigured("METRA_SECRET_KEY is still the example value; generate a new one.")
# Encrypts secrets saved in the app, such as plugins' API keys. Derived from
# the secret key when not set; keep it when moving to another server.
SETTINGS_KEY = os.environ.get("METRA_SETTINGS_KEY", "")

ALLOWED_HOSTS = env_list("METRA_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("METRA_CSRF_TRUSTED_ORIGINS")

# All persistent state (databases, uploads) lives in one directory, so a
# backup or a Docker volume only has to cover this path.
DATA_DIR = Path(os.environ.get("METRA_DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "allauth",
    "allauth.account",
    "allauth.mfa",
    "auditlog",
    "huey.contrib.djhuey",
    "apps.core",
    "apps.accounts",
    "apps.register",
    "apps.backups",
    "apps.readings",
    "apps.selfservice",
    "apps.messaging",
    "apps.invoicing",
    "apps.plugins",
    "apps.setup",
    "apps.help",
    "apps.notifications",
]

# Plugins: installed packages that are Django apps, enabled by name (see
# docs/plugins.md). They come last, so they can override templates only by
# their own names and never replace the app's.
PLUGINS = enabled_names(env_list("METRA_PLUGINS"), env_list("METRA_PLUGINS_DISABLED"))
PLUGIN_APPS = enabled_apps(PLUGINS)
INSTALLED_APPS += list(PLUGIN_APPS.values())

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "apps.backups.middleware.MaintenanceMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "apps.plugins.middleware.PluginOffMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "auditlog.middleware.AuditlogMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "apps.accounts.middleware.RequireStaffTwoFactorMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.NoIndexMiddleware",
    "apps.core.middleware.DemoMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.core.context_processors.languages",
                "apps.register.context_processors.unit_words",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Login, two-factor and password pages come from django-allauth. Accounts are
# created by an admin under Settings; nobody can sign up on their own.
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]
LOGIN_URL = "account_login"
LOGIN_REDIRECT_URL = "register:unit_list"
ACCOUNT_LOGOUT_REDIRECT_URL = "account_login"
ACCOUNT_ADAPTER = "apps.accounts.adapter.AccountAdapter"
ACCOUNT_LOGIN_METHODS = {"username"}
ACCOUNT_SIGNUP_FIELDS = ["username*", "password1*", "password2*"]
ACCOUNT_EMAIL_VERIFICATION = "none"
MFA_ADAPTER = "apps.accounts.adapter.MFAAdapter"
MFA_FORMS = {"activate_totp": "apps.accounts.forms.ActivateTOTPForm"}
# Users must use two-factor login. On by default in production and off in
# development (METRA_DEBUG=true); an explicit value wins. A demo site never
# requires it: everyone shares the demo account.
REQUIRE_MFA = env_bool("METRA_REQUIRE_MFA", not DEBUG) and not DEMO
# Who must: "all" (every user; the default, since every role sees members'
# details) or "staff" (only staff and superusers, who can open Settings).
REQUIRE_MFA_FOR = (os.environ.get("METRA_REQUIRE_MFA_FOR") or "all").strip().lower()
if REQUIRE_MFA_FOR not in {"all", "staff"}:
    raise ImproperlyConfigured("METRA_REQUIRE_MFA_FOR must be all or staff.")
MFA_SUPPORTED_TYPES = ["totp", "recovery_codes"]
# A login lasts this many hours (Django's default is two weeks), so a
# computer left logged in does not keep members' details open for long.
SESSION_COOKIE_AGE = int(os.environ.get("METRA_SESSION_HOURS") or 12) * 3600
MFA_TOTP_ISSUER = "Metra"

# The audit log records who changed or viewed register data. Changes are
# stored as JSON so custom field values keep their structure.
AUDITLOG_STORE_JSON_CHANGES = True
# Store the name of a linked record (e.g. the unit type) rather than its id.
AUDITLOG_USE_FK_STRING_REPRESENTATION = True

# SQLite in WAL mode lets the web app and the worker read while one writes.
# IMMEDIATE transactions take the write lock up front, which avoids
# "database is locked" errors when two processes write at once.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "db.sqlite3",
        "OPTIONS": {
            "transaction_mode": "IMMEDIATE",
            "timeout": 20,
            "init_command": (
                "PRAGMA journal_mode=WAL;"
                "PRAGMA synchronous=NORMAL;"
                "PRAGMA foreign_keys=ON;"
                "PRAGMA busy_timeout=5000;"
            ),
        },
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "sv"
LANGUAGES = [
    ("sv", _("Swedish")),
    ("en", _("English")),
    ("fi", _("Finnish (machine translated)")),
]
# Languages whose translation was generated automatically and has not been
# reviewed by a person. Pages in these languages show a notice saying so.
MACHINE_TRANSLATED_LANGUAGES = ["fi"]
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = os.environ.get("METRA_TIME_ZONE", "Europe/Helsinki")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MEDIA_ROOT = DATA_DIR / "media"
MEDIA_URL = "media/"

# Background jobs run in a separate worker process (`manage.py run_huey`)
# and keep their queue in its own SQLite file next to the main database.
HUEY = {
    "huey_class": "huey.SqliteHuey",
    "name": "metra",
    "filename": str(DATA_DIR / "huey.sqlite3"),
    "immediate": env_bool("METRA_HUEY_IMMEDIATE"),
    # Scheduled jobs (like the nightly backup) run at local time, not UTC.
    "utc": False,
}

# Backups: a consistent copy of the database plus media, kept locally and,
# when a remote is set, encrypted and uploaded with rclone. See INSTALL.md.
BACKUP = {
    # Snapshots live here and are also sent offsite when a remote is set.
    "dir": DATA_DIR / "snapshots",
    # Keep every automatic snapshot this many days, then the newest of each
    # week and of each month this long. Snapshots taken by hand stay until deleted.
    "keep_days": int(os.environ.get("METRA_BACKUP_KEEP_DAYS") or 7),
    "keep_weeks": int(os.environ.get("METRA_BACKUP_KEEP_WEEKS") or 4),
    "keep_months": int(os.environ.get("METRA_BACKUP_KEEP_MONTHS") or 12),
    "time": os.environ.get("METRA_BACKUP_TIME") or "02:30",
    "remote_type": os.environ.get("METRA_BACKUP_REMOTE_TYPE", "").strip().lower(),
    "remote_path": os.environ.get("METRA_BACKUP_REMOTE_PATH", ""),
    "encryption_password": os.environ.get("METRA_BACKUP_ENCRYPTION_PASSWORD", ""),
    "s3_provider": os.environ.get("METRA_BACKUP_S3_PROVIDER") or "Other",
    "s3_endpoint": os.environ.get("METRA_BACKUP_S3_ENDPOINT", ""),
    "s3_region": os.environ.get("METRA_BACKUP_S3_REGION", ""),
    "s3_access_key_id": os.environ.get("METRA_BACKUP_S3_ACCESS_KEY_ID", ""),
    "s3_secret_access_key": os.environ.get("METRA_BACKUP_S3_SECRET_ACCESS_KEY", ""),
    "host": os.environ.get("METRA_BACKUP_HOST", ""),
    "port": os.environ.get("METRA_BACKUP_PORT", ""),
    "user": os.environ.get("METRA_BACKUP_USER", ""),
    "password": os.environ.get("METRA_BACKUP_PASSWORD", ""),
    "sftp_key_file": os.environ.get("METRA_BACKUP_SFTP_KEY_FILE", ""),
}

# The address members and staff use, for links in letters, SMS and email.
_domain = os.environ.get("METRA_DOMAIN", "").strip()
BASE_URL = (
    os.environ.get("METRA_BASE_URL")
    or (f"https://{_domain}" if _domain and _domain != "localhost" else "http://localhost:8000")
).rstrip("/")

# Member self-service links: valid until the reading round closes, or this
# many days when the link is not for a round.
# Token a hosting tool sends to read /status. Unset: /status does not exist.
STATUS_TOKEN = os.environ.get("METRA_STATUS_TOKEN", "")

SELF_SERVICE_LINK_DAYS = int(os.environ.get("METRA_SELF_SERVICE_LINK_DAYS") or 30)

# Rate limits and other short-lived counters, shared by all web processes
# through files in the data directory (no cache server needed).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
        "LOCATION": str(DATA_DIR / "cache"),
    }
}

# Caddy puts the visitor's address in X-Forwarded-For. Only trust it behind
# a proxy that sets it, or anyone could pretend to be someone else.
TRUST_X_FORWARDED_FOR = env_bool("METRA_TRUST_X_FORWARDED_FOR")
# The same for allauth's login and two-factor rate limits: without it every
# visitor shares the proxy's address, so one person's failed logins would lock
# out everyone.
ALLAUTH_TRUSTED_PROXY_COUNT = 1 if TRUST_X_FORWARDED_FOR else 0

# Email is set on the Email settings page (apps.messaging.email_config).
# The METRA_EMAIL_* variables still work and win over the page, field by
# field; METRA_EMAIL_BACKEND or METRA_EMAIL_HOST also decide the provider, as
# before. See INSTALL.md, "Email and SMS".
EMAIL_HOST = os.environ.get("METRA_EMAIL_HOST", "")
EMAIL_TIMEOUT = 30
# The address the app's own mail starts from; the email settings replace it.
DEFAULT_FROM_EMAIL = os.environ.get("METRA_EMAIL_FROM") or "register@localhost"
_email_backend = os.environ.get("METRA_EMAIL_BACKEND", "").strip().lower() or (
    "smtp" if EMAIL_HOST else ""
)


def _email_provider(backend):
    """The email provider METRA_EMAIL_BACKEND names: None lets the Email
    settings page choose, "" is no email, "django" sends with SMTP or the
    console, and anything else is a provider an add-on adds (e.g. mailgun)."""
    if not backend:
        return None
    if backend == "none":
        return ""
    return "django" if backend in ("smtp", "console") else backend


# Routes the app's own mail (login codes, password links) the same way.
EMAIL_BACKEND = "apps.messaging.email_config.ConfiguredBackend"

_reminder_days = os.environ.get("METRA_READING_REMINDER_DAYS", "").strip()
MESSAGING = {
    # Names in apps.messaging.registry; empty means the channel is not set up.
    # Email: None lets the Email settings page choose; the environment
    # decides when it sets METRA_EMAIL_BACKEND or METRA_EMAIL_HOST.
    "email_provider": _email_provider(_email_backend),
    "email_transport": "console" if _email_backend == "console" else "smtp",
    # SMS: a provider's name, "none", or "auto" (the default): the first
    # provider that is configured (the bundled 46elks plugin is when its
    # METRA_ELKS_* settings are set), else the console in development.
    "sms_provider": os.environ.get("METRA_SMS_PROVIDER", "").strip().lower() or "auto",
    "sms_sender": os.environ.get("METRA_SMS_SENDER", "") or "Register",
    "sms_country_code": (os.environ.get("METRA_SMS_COUNTRY_CODE") or "358").lstrip("+"),
    # Automatic reminders to units missing a reading, this many days before a
    # round closes. Off unless set.
    "reminder_days_before_close": int(_reminder_days) if _reminder_days else None,
    # Newsletters go out this many emails at a time, with a pause between.
    "newsletter_batch_size": int(os.environ.get("METRA_NEWSLETTER_BATCH_SIZE") or 50),
    "newsletter_pause_seconds": int(os.environ.get("METRA_NEWSLETTER_PAUSE_SECONDS") or 60),
    # Files attached to messages and newsletters: the largest file, and all of
    # one message's files together, in megabytes. Many mail servers refuse
    # emails over about 20 MB, and attachments grow by a third when sent.
    "attachment_file_mb": int(os.environ.get("METRA_ATTACHMENT_FILE_MB") or 10),
    "attachment_total_mb": int(os.environ.get("METRA_ATTACHMENT_TOTAL_MB") or 15),
}
if MESSAGING["sms_provider"] == "none":
    MESSAGING["sms_provider"] = ""

# Behind Caddy, the original scheme arrives in X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
# Browsers keep to https for this site once they have seen it, so a first
# visit on a hostile network cannot be downgraded to http. In seconds; 0 turns
# it off (for example while trying a new domain).
SECURE_HSTS_SECONDS = 0 if DEBUG else int(os.environ.get("METRA_HSTS_SECONDS") or 31536000)
# Plain http is sent on to https. The health check and the status page stay
# reachable over http, because the containers' and hosts' own checks call
# them on 127.0.0.1 without a proxy in front.
SECURE_SSL_REDIRECT = env_bool("METRA_SSL_REDIRECT", not DEBUG)
SECURE_REDIRECT_EXEMPT = [r"^healthz$", r"^status$"]
