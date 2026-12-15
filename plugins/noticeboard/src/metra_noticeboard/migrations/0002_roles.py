from django.db import migrations

from apps.plugins import api


def perms(*names):
    return [f"metra_noticeboard.{name}" for name in names]


class Migration(migrations.Migration):
    dependencies = [("metra_noticeboard", "0001_initial"), ("accounts", "0001_roles")]
    operations = [
        api.grant_to_roles(
            {
                # Admins also edit, pin and delete anyone's posts and replies.
                "Admin": perms(
                    "view_post",
                    "add_post",
                    "change_post",
                    "delete_post",
                    "view_reply",
                    "add_reply",
                    "change_reply",
                    "delete_reply",
                ),
                # Everyone else writes, and edits or deletes only their own.
                "Board": perms("view_post", "add_post", "view_reply", "add_reply"),
                "Treasurer": perms("view_post", "add_post", "view_reply", "add_reply"),
                # Read-only users read and get email, but do not write.
                "Read-only": perms("view_post", "view_reply"),
            }
        ),
    ]
