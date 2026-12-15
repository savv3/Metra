"""The notice board comes with Metra but starts turned off, so an admin
turns it on under Settings > Add-ons when the organisation wants it. An
installation that lists it in METRA_PLUGINS asked for it, so it stays on."""

import os

from django.db import migrations


def listed():
    names = os.environ.get("METRA_PLUGINS", "")
    return "noticeboard" in {name.strip() for name in names.split(",")}


def start_off(apps, schema_editor):
    if listed():
        return
    PluginState = apps.get_model("plugins", "PluginState")
    PluginState.objects.get_or_create(name="noticeboard", defaults={"enabled": False})


class Migration(migrations.Migration):
    dependencies = [("metra_noticeboard", "0002_roles"), ("plugins", "0001_initial")]
    operations = [migrations.RunPython(start_off, migrations.RunPython.noop)]
