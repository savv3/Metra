import io
import json

import pytest
from django.core.management import CommandError, call_command

from apps.messaging import email_config
from apps.messaging.models import EmailSettings
from apps.plugins.models import PluginSetting, PluginState
from apps.plugins.plugin_settings import PluginSettings

VALUES = {
    "domain": "mg.example.fi",
    "api_key": "key-123",
    "region": "eu",
    "from_email": '"Föreningen" <foreningen@mg.example.fi>',
    "reply_to": "styrelsen@example.fi",
}


@pytest.fixture(autouse=True)
def page_decides(settings, monkeypatch):
    settings.MESSAGING = {**settings.MESSAGING, "email_provider": None}
    for variable in [
        *email_config.ENVIRONMENT.values(),
        *email_config.SECURITY_ENVIRONMENT,
        "METRA_MAILGUN_DOMAIN",
        "METRA_MAILGUN_API_KEY",
        "METRA_MAILGUN_REGION",
    ]:
        monkeypatch.delenv(variable, raising=False)


def configure(monkeypatch, values=VALUES):
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(values)))
    out = io.StringIO()
    call_command("configure_email", stdout=out)
    return json.loads(out.getvalue())


def test_sets_up_mailgun_in_the_database(db, monkeypatch):
    result = configure(monkeypatch)

    assert result["provider"] == "mailgun" and result["environment"] == []
    mailgun = PluginSettings("mailgun")
    assert (mailgun.get("domain"), mailgun.get("api_key")) == ("mg.example.fi", "key-123")
    assert "key-123" not in PluginSetting.objects.get(key="api_key").value
    saved = EmailSettings.objects.get()
    assert saved.from_email == "Föreningen <foreningen@mg.example.fi>"
    assert saved.reply_to == "styrelsen@example.fi"
    config = email_config.current()
    assert config.provider == "mailgun" and not config.locked


def test_turns_the_mailgun_add_on_on(db, monkeypatch):
    PluginState.objects.create(name="mailgun", enabled=False)

    configure(monkeypatch)

    assert PluginState.objects.get(name="mailgun").enabled


def test_running_again_updates_the_key_and_keeps_the_admins_choices(db, monkeypatch):
    configure(monkeypatch)
    EmailSettings.objects.update(
        from_email="Vattenlaget <vatten@mg.example.fi>", reply_to="kassor@example.fi"
    )

    configure(monkeypatch, {**VALUES, "api_key": "key-new"})

    assert PluginSettings("mailgun").get("api_key") == "key-new"
    saved = EmailSettings.objects.get()
    assert (saved.from_email, saved.reply_to) == (
        "Vattenlaget <vatten@mg.example.fi>",
        "kassor@example.fi",
    )


def test_a_from_address_mailgun_cannot_send_is_replaced(db, monkeypatch):
    EmailSettings.objects.create(provider="mailgun", from_email="register@old.example.fi")

    configure(monkeypatch)

    assert EmailSettings.objects.get().from_email.endswith("@mg.example.fi>")


def test_keeps_an_install_that_sends_another_way(db, monkeypatch):
    EmailSettings.objects.create(provider="smtp", from_email="styrelsen@example.fi")

    result = configure(monkeypatch)

    assert result["kept"] and result["provider"] == "smtp"
    assert EmailSettings.objects.get().provider == "smtp"
    assert PluginSettings("mailgun").get("domain") == "mg.example.fi"


def test_reports_environment_that_still_wins(db, monkeypatch):
    monkeypatch.setenv("METRA_MAILGUN_API_KEY", "old")

    assert configure(monkeypatch)["environment"] == ["METRA_MAILGUN_API_KEY"]


@pytest.mark.parametrize(
    "values",
    [
        {**VALUES, "api_key": ""},
        {**VALUES, "region": "asia"},
        {**VALUES, "from_email": "a@other.example.fi"},
        {**VALUES, "reply_to": "not an address"},
    ],
)
def test_refuses_bad_input(db, monkeypatch, values):
    with pytest.raises(CommandError):
        configure(monkeypatch, values)
