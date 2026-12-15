"""Deleting readings and people is for Admin only (the maintainer's choice,
2026-12-15): take back the permission 0005 gave the Board. An admin can still
give it to someone in Django's group settings."""

from django.db import migrations

def revoke(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    if board := Group.objects.filter(name="Board").first():
        board.permissions.remove(
            *Permission.objects.filter(
                content_type__app_label="readings", codename="delete_reading"
            )
        )

def grant(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    permission = Permission.objects.filter(
        content_type__app_label="readings", codename="delete_reading"
    ).first()
    if permission and (board := Group.objects.filter(name="Board").first()):
        board.permissions.add(permission)

class Migration(migrations.Migration):
    dependencies = [
        ("readings", "0005_board_can_remove_readings"),
    ]

    operations = [migrations.RunPython(revoke, grant)]
