"""Posts on the notice board, their replies, and who wants them by email.

Posts are written by users (staff), not by members, and every user who may
read the board sees every post. A user's subscription says which of them
also come by email, in the language the user chose when subscribing.
"""

from auditlog.registry import auditlog
from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


def user_name(user):
    """How the author of a post or reply is shown."""
    if user is None:
        return _("A removed user")
    return user.get_full_name() or user.get_username()


class Post(models.Model):
    title = models.CharField(_("title"), max_length=200)
    body = models.TextField(_("text"))
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("author"),
        on_delete=models.SET_NULL,
        null=True,
        related_name="noticeboard_posts",
    )
    pinned = models.BooleanField(
        _("pinned"), default=False, help_text=_("Pinned posts stay at the top of the board.")
    )
    created_at = models.DateTimeField(_("posted"), auto_now_add=True)
    edited_at = models.DateTimeField(_("edited"), null=True, blank=True)
    # The time of the latest post or reply, which orders the board.
    last_activity = models.DateTimeField(_("latest activity"), auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = _("post")
        verbose_name_plural = _("posts")
        ordering = ["-pinned", "-last_activity", "-pk"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("metra_noticeboard:post_detail", args=[self.pk])

    @property
    def author_name(self):
        return user_name(self.author)

    def can_edit(self, user):
        """Authors edit their own posts; moderators (change_post) any."""
        if user.has_perm("metra_noticeboard.change_post"):
            return True
        return self.author_id == user.pk and user.has_perm("metra_noticeboard.add_post")

    def can_delete(self, user):
        if user.has_perm("metra_noticeboard.delete_post"):
            return True
        return self.author_id == user.pk and user.has_perm("metra_noticeboard.add_post")


class Reply(models.Model):
    post = models.ForeignKey(
        Post, verbose_name=_("post"), on_delete=models.CASCADE, related_name="replies"
    )
    body = models.TextField(_("reply"))
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("author"),
        on_delete=models.SET_NULL,
        null=True,
        related_name="noticeboard_replies",
    )
    created_at = models.DateTimeField(_("posted"), auto_now_add=True)
    edited_at = models.DateTimeField(_("edited"), null=True, blank=True)

    class Meta:
        verbose_name = _("reply")
        verbose_name_plural = _("replies")
        ordering = ["created_at", "pk"]

    def __str__(self):
        return f"{self.post} #{self.pk}"

    def get_absolute_url(self):
        return f"{self.post.get_absolute_url()}#reply-{self.pk}"

    @property
    def author_name(self):
        return user_name(self.author)

    def can_edit(self, user):
        if user.has_perm("metra_noticeboard.change_reply"):
            return True
        return self.author_id == user.pk and user.has_perm("metra_noticeboard.add_reply")

    def can_delete(self, user):
        if user.has_perm("metra_noticeboard.delete_reply"):
            return True
        return self.author_id == user.pk and user.has_perm("metra_noticeboard.add_reply")


class Subscription(models.Model):
    """Which posts a user gets by email. No row means none."""

    class Level(models.TextChoices):
        NONE = "none", _("No email")
        POSTS = "posts", _("New posts")
        ALL = "all", _("New posts and replies")

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name=_("user"),
        on_delete=models.CASCADE,
        related_name="noticeboard_subscription",
    )
    level = models.CharField(
        _("email me"), max_length=10, choices=Level.choices, default=Level.NONE
    )
    language = models.CharField(_("language"), max_length=10, blank=True)
    updated_at = models.DateTimeField(_("changed"), auto_now=True)

    class Meta:
        verbose_name = _("email subscription")
        verbose_name_plural = _("email subscriptions")
        # Each user manages their own; no permission is needed for that.
        default_permissions = ()

    def __str__(self):
        return f"{self.user}: {self.get_level_display()}"

    @classmethod
    def level_for(cls, user):
        subscription = cls.objects.filter(user=user).first()
        return subscription.level if subscription else cls.Level.NONE


auditlog.register(Post)
auditlog.register(Reply)
auditlog.register(Subscription)
