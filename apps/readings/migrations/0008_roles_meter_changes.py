"""Give the roles the meter change permissions: Admin everything, the Board
enters and corrects meter changes, Treasurer and Read-only can look. Removing
one is for Admin only, as with readings."""

from django.db import migrations

ROLES = {
    "Admin": ["view", "add", "change", "delete"],
    "Board": ["view", "add", "change"],
    "Treasurer": ["view"],
    "Read-only": ["view"],
}


def grant(apps, schema_editor):
    from django.contrib.auth.management import create_permissions

    for app_config in apps.get_app_configs():
        app_config.models_module = True
        create_permissions(app_config, apps=apps, verbosity=0)
        app_config.models_module = None
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    for name, actions in ROLES.items():
        if group := Group.objects.filter(name=name).first():
            group.permissions.add(
                *Permission.objects.filter(
                    content_type__app_label="readings",
                    codename__in=[f"{action}_meterchange" for action in actions],
                )
            )


def revoke(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    permissions = Permission.objects.filter(
        content_type__app_label="readings", codename__endswith="_meterchange"
    )
    for group in Group.objects.filter(name__in=ROLES):
        group.permissions.remove(*permissions)


class Migration(migrations.Migration):
    dependencies = [
        ("readings", "0007_meterchange"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
