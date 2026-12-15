"""Email for new posts and replies, to the users who subscribe.

Each subscriber gets their own email, so nobody sees who else gets them, in
the language they subscribed in. Sending happens in the background (Huey),
after the post or reply is saved.
"""

import logging

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import transaction
from django.urls import reverse
from django.utils import translation
from django.utils.translation import gettext as _
from huey.contrib.djhuey import db_task

from apps.plugins import api

from .models import Post, Reply, Subscription

logger = logging.getLogger(__name__)


def _organisation_name():
    organisation = api.Organisation.current()
    return organisation.public_name if organisation else _("Metra")


def subscribers(levels, exclude_user_id):
    """Users who get these emails: subscribed at one of ``levels``, active,
    with an email address, still allowed to read the board, and not the
    one who wrote it."""
    for subscription in (
        Subscription.objects.filter(level__in=levels, user__is_active=True)
        .exclude(user__email="")
        .exclude(user_id=exclude_user_id)
        .select_related("user")
    ):
        if subscription.user.has_perm("metra_noticeboard.view_post"):
            yield subscription


def _send(subscription, subject, body):
    settings_url = settings.BASE_URL + reverse("metra_noticeboard:subscription")
    message = EmailMessage(
        subject=subject,
        body=body,
        to=[subscription.user.email],
        headers={"List-Unsubscribe": f"<{settings_url}>"},
    )
    # The app's mail backend adds the From and Reply-To of Settings > Email.
    try:
        return bool(message.send())
    except Exception:  # one failed address must not stop the others
        logger.exception("Could not email notice board news to user %s", subscription.user_id)
        return False


def _footer():
    settings_url = settings.BASE_URL + reverse("metra_noticeboard:subscription")
    return _(
        "You get this email because you subscribe to the notice board. "
        "Change or stop it here:\n%(link)s"
    ) % {"link": settings_url}


def post_email(post):
    """(subject, body) for a new post, in the active language."""
    values = {
        "author": post.author_name,
        "organisation": _organisation_name(),
        "title": post.title,
        "link": settings.BASE_URL + post.get_absolute_url(),
    }
    subject = _("Notice board: %(title)s") % values
    body = "\n\n".join(
        [
            _("%(author)s posted on the notice board of %(organisation)s:") % values,
            post.title,
            post.body,
            _("Read and reply:\n%(link)s") % values,
            "-- ",
            _footer(),
        ]
    )
    return subject, body


def reply_email(reply):
    values = {
        "author": reply.author_name,
        "title": reply.post.title,
        "link": settings.BASE_URL + reply.get_absolute_url(),
    }
    subject = _("Notice board: reply to %(title)s") % values
    body = "\n\n".join(
        [
            _("%(author)s replied to %(title)s:") % values,
            reply.body,
            _("Read the whole conversation and reply:\n%(link)s") % values,
            "-- ",
            _footer(),
        ]
    )
    return subject, body


def _send_all(subscriptions, make):
    sent = 0
    for subscription in subscriptions:
        with translation.override(subscription.language or settings.LANGUAGE_CODE):
            subject, body = make()
            sent += _send(subscription, subject, body)
    return sent


@db_task()
def send_post(post_id):
    if not api.plugin_enabled("noticeboard"):
        return 0
    post = Post.objects.select_related("author").filter(pk=post_id).first()
    if post is None:  # deleted before the email went out
        return 0
    levels = [Subscription.Level.POSTS, Subscription.Level.ALL]
    return _send_all(subscribers(levels, post.author_id), lambda: post_email(post))


@db_task()
def send_reply(reply_id):
    if not api.plugin_enabled("noticeboard"):
        return 0
    reply = Reply.objects.select_related("author", "post").filter(pk=reply_id).first()
    if reply is None:
        return 0
    levels = [Subscription.Level.ALL]
    return _send_all(subscribers(levels, reply.author_id), lambda: reply_email(reply))


def readers(exclude_user_id):
    """Active users who may read the board, but not the author: they get the
    bell notification (unless they turned it off)."""
    from django.contrib.auth import get_user_model

    return [
        user
        for user in get_user_model().objects.filter(is_active=True).exclude(pk=exclude_user_id)
        if user.has_perm("metra_noticeboard.view_post")
    ]


def announce_post(post):
    """After a new post: the bell for readers, email for subscribers."""
    api.notify(
        "noticeboard_post",
        {"count": 1},
        link=reverse("metra_noticeboard:post_list"),
        users=readers(post.author_id),
        group="noticeboard",
    )
    transaction.on_commit(lambda: send_post(post.pk))


def announce_reply(reply):
    transaction.on_commit(lambda: send_reply(reply.pk))
