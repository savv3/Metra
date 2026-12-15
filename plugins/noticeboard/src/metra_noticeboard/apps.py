from pathlib import Path

from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext_lazy


class NoticeboardConfig(AppConfig):
    name = "metra_noticeboard"
    verbose_name = _("Notice board")
    description = _(
        "A notice board where users, such as the board, share posts and replies, "
        "and can get new posts by email."
    )
    default_auto_field = "django.db.models.BigAutoField"

    # Posts and replies are written by users (staff), never by members, and
    # name their author. A user's email subscription is their own choice.
    personal_data = [
        "User: posts and replies they wrote on the notice board, with their name",
        "User: whether they get notice board posts by email, and in which language",
    ]
    # The plugin API versions (apps.plugins.api.API_VERSION) this plugin works with.
    metra_api = [1]

    def ready(self):
        from apps.plugins import api

        api.add_navigation(
            api.NavItem(
                _("Notice board"),
                "metra_noticeboard:post_list",
                "metra_noticeboard.view_post",
                group="communication",
                icon="list",
            )
        )
        api.add_notification_kind(
            api.NotificationKind(
                "noticeboard_post",
                _("New posts on the notice board"),
                ngettext_lazy(
                    "%(count)s new post on the notice board",
                    "%(count)s new posts on the notice board",
                    "count",
                ),
                roles=["Admin", "Board", "Treasurer", "Read-only"],
                permission="metra_noticeboard.view_post",
            )
        )
        api.add_help_articles(
            api.HelpArticles(
                str(Path(__file__).parent / "help"),
                order=["noticeboard"],
                pages={"metra_noticeboard": "noticeboard"},
            )
        )
