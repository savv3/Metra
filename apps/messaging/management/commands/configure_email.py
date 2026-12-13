"""Set up this install's email through Mailgun from the command line, for
hosting tools (such as metra-admin) that fill in a shared sending domain.

The settings go into the database, as if an admin saved them under
Settings > Add-ons > Mailgun and Settings > Email, so they show there and
need no restart. Running it again (after a restore, or with a new API key)
brings them up to date. An install whose admin chose another way of sending
(their own SMTP server, say) keeps it; only the Mailgun add-on's settings
change then.

Reads JSON on standard input, so the API key is never on a command line:

    {"domain": "mg.example.fi", "api_key": "...", "region": "eu",
     "from_email": "Föreningen <foreningen@mg.example.fi>",
     "reply_to": "styrelsen@example.fi"}
"""

import json
import os
import sys
from email.utils import parseaddr

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import transaction
from django.utils import timezone

from apps.messaging import email_config
from apps.messaging.models import EmailSettings
from apps.plugins import state
from apps.plugins.models import PluginState
from apps.plugins.plugin_settings import PluginSettings

MAILGUN = "mailgun"
# Providers a hosting tool may replace: nothing chosen yet, or Mailgun itself.
REPLACEABLE = ("", email_config.NONE, MAILGUN)
# Server environment variables that would still win over what this saves.
ENVIRONMENT = (
    "METRA_EMAIL_BACKEND",
    *email_config.ENVIRONMENT.values(),
    *email_config.SECURITY_ENVIRONMENT,
    "METRA_MAILGUN_DOMAIN",
    "METRA_MAILGUN_API_KEY",
    "METRA_MAILGUN_REGION",
)


def _address(text, field):
    """A bare address or "Name <address>", checked; "" stays ""."""
    text = " ".join(str(text or "").replace('"', "").split())
    if not text:
        return ""
    try:
        validate_email(parseaddr(text)[1])
    except ValidationError:
        raise CommandError(f"{field} is not an email address: {text!r}") from None
    return text


def _domain_of(address):
    return parseaddr(address)[1].rpartition("@")[2].lower()


class Command(BaseCommand):
    help = (
        "Set up email through Mailgun from JSON on standard input (domain, api_key, "
        "region, from_email, reply_to). Prints what it did as JSON."
    )

    def handle(self, *args, **options):
        if MAILGUN not in settings.PLUGIN_APPS:
            raise CommandError("The Mailgun add-on is not installed in this Metra.")
        try:
            values = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError as error:
            raise CommandError(f"Standard input is not JSON: {error}") from None
        domain = str(values.get("domain") or "").strip().lower()
        api_key = str(values.get("api_key") or "").strip()
        region = str(values.get("region") or "eu").strip().lower()
        if not domain or not api_key:
            raise CommandError("domain and api_key are needed.")
        if region not in ("eu", "us"):
            raise CommandError("region is eu or us.")
        from_email = _address(values.get("from_email"), "from_email")
        reply_to = _address(values.get("reply_to"), "reply_to")
        if from_email and _domain_of(from_email) != domain:
            raise CommandError(f"from_email must be an address at {domain}.")
        self.stdout.write(json.dumps(self.configure(domain, api_key, region, from_email, reply_to)))

    @transaction.atomic
    def configure(self, domain, api_key, region, from_email, reply_to):
        mailgun = PluginSettings(MAILGUN)
        for key, value in (("domain", domain), ("api_key", api_key), ("region", region)):
            mailgun.save(key, value)
        PluginState.objects.update_or_create(
            name=MAILGUN, defaults={"enabled": True, "changed_at": timezone.now()}
        )
        state.forget()

        saved = EmailSettings.current() or EmailSettings()
        result = {
            "domain": domain,
            "provider": saved.provider or email_config.NONE,
            # Set here, these still win; the hosting tool should remove them.
            "environment": [name for name in ENVIRONMENT if os.environ.get(name, "").strip()],
        }
        if saved.provider not in REPLACEABLE:
            # The install's admin chose another way of sending; theirs to change.
            result["kept"] = True
            return result
        saved.provider = MAILGUN
        # Keep a from address the admin chose (a display name, say) while
        # Mailgun can still send it; otherwise the hosting tool's.
        if from_email and _domain_of(saved.from_email) != domain:
            saved.from_email = from_email
        if reply_to and not saved.reply_to:
            saved.reply_to = reply_to
        saved.save()
        result.update(provider=MAILGUN, from_email=saved.from_email, kept=False)
        return result
