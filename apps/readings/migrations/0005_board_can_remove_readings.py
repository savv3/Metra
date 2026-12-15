"""Let the Board remove a reading entered by mistake, as it can enter and
correct them. Admin already has every readings permission."""

from django.db import migrations


def grant(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    permission = Permission.objects.filter(
        content_type__app_label="readings", codename="delete_reading"
    ).first()
    if permission and (board := Group.objects.filter(name="Board").first()):
        board.permissions.add(permission)


def revoke(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    if board := Group.objects.filter(name="Board").first():
        board.permissions.remove(
            *Permission.objects.filter(
                content_type__app_label="readings", codename="delete_reading"
            )
        )


class Migration(migrations.Migration):
    dependencies = [
        ("readings", "0004_readinground_is_draft"),
    ]

    operations = [migrations.RunPython(grant, revoke)]
