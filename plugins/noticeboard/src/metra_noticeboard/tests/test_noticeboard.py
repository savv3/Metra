import pytest
from django.core import mail
from django.test import Client
from django.urls import reverse

from metra_noticeboard.models import Post, Reply, Subscription

LIST = reverse("metra_noticeboard:post_list")
NEW = reverse("metra_noticeboard:post_create")
EMAIL = reverse("metra_noticeboard:subscription")


@pytest.fixture
def login(make_user, settings):
    """A logged-in client for a new user with a role, seeing English pages."""

    def make(username, role=None, email=""):
        client = Client()
        client.cookies[settings.LANGUAGE_COOKIE_NAME] = "en"
        user = make_user(username, role, email=email)
        client.force_login(user)
        client.user = user
        return client

    return make


@pytest.fixture
def committed(django_capture_on_commit_callbacks):
    """Run what waits for the commit (emails, the bell), as after a request."""
    return lambda: django_capture_on_commit_callbacks(execute=True)


@pytest.fixture
def post(make_user):
    author = make_user("author", "Board")
    return Post.objects.create(
        title="Water break on Friday", body="Pipes at the pump.", author=author
    )


def subscribe(user, level, language="en"):
    return Subscription.objects.create(user=user, level=level, language=language)


def test_readers_see_the_board_and_others_do_not(login, post):
    reader = login("reader", "Read-only")
    response = reader.get(LIST)
    assert response.status_code == 200
    assert "Water break on Friday" in response.text
    assert "New post" not in response.text
    assert reader.get(post.get_absolute_url()).status_code == 200
    assert login("nobody").get(LIST).status_code == 403


def test_read_only_cannot_post_or_reply(login, post):
    reader = login("reader", "Read-only")
    assert reader.get(NEW).status_code == 403
    response = reader.post(post.get_absolute_url(), {"body": "Hi"})
    assert response.status_code == 403
    assert not Reply.objects.exists()


def test_new_post_emails_subscribers_but_not_the_author(login, make_user, committed):
    board = login("writer", "Board", email="writer@example.com")
    subscribe(board.user, Subscription.Level.ALL)
    posts_only = make_user("posts", "Treasurer", email="posts@example.com")
    subscribe(posts_only, Subscription.Level.POSTS)
    subscribe(make_user("off", "Board", email="off@example.com"), Subscription.Level.NONE)
    subscribe(make_user("noemail", "Board"), Subscription.Level.ALL)
    # Subscribed once, but no longer allowed to read the board.
    subscribe(make_user("former", None, email="former@example.com"), Subscription.Level.ALL)
    subscribe(
        make_user("gone", "Board", email="gone@example.com", is_active=False),
        Subscription.Level.ALL,
    )
    with committed():
        response = board.post(
            NEW, {"title": "Annual meeting", "body": "See you at 18.\nhttps://x.ax"}
        )
    post = Post.objects.get()
    assert response.status_code == 302
    assert response["Location"] == post.get_absolute_url()
    assert post.author == board.user
    assert [m.to for m in mail.outbox] == [["posts@example.com"]]
    message = mail.outbox[0]
    assert message.subject == "Notice board: Annual meeting"
    assert "See you at 18." in message.body
    assert "https://register.example.com" + post.get_absolute_url() in message.body
    assert "https://register.example.com" + EMAIL in message.body
    assert message.extra_headers["List-Unsubscribe"] == f"<https://register.example.com{EMAIL}>"


def test_email_is_in_the_subscribers_language(login, make_user, committed):
    subscribe(make_user("sv", "Board", email="sv@example.com"), Subscription.Level.POSTS, "sv")
    with committed():
        login("writer", "Board").post(NEW, {"title": "Möte", "body": "Text"})
    assert mail.outbox[0].subject == "Anslagstavlan: Möte"


def test_new_post_rings_the_bell_for_readers_but_not_the_author(login, make_user, committed):
    from apps.notifications.models import Recipient

    reader = make_user("reader", "Read-only")
    board = login("writer", "Board")
    with committed():
        board.post(NEW, {"title": "Hello", "body": "Text"})
    users = set(Recipient.objects.values_list("user__username", flat=True))
    assert "reader" in users
    assert "writer" not in users
    assert reader.username == "reader"


def test_reply_emails_only_those_who_want_replies(login, make_user, post, committed):
    subscribe(make_user("posts", "Board", email="posts@example.com"), Subscription.Level.POSTS)
    subscribe(make_user("all", "Board", email="all@example.com"), Subscription.Level.ALL)
    subscribe(post.author, Subscription.Level.ALL)
    post.author.email = "author@example.com"
    post.author.save()
    board = login("replier", "Treasurer")
    with committed():
        response = board.post(post.get_absolute_url(), {"body": "Thanks, noted."})
    reply = Reply.objects.get()
    assert response["Location"] == reply.get_absolute_url()
    assert sorted(m.to[0] for m in mail.outbox) == ["all@example.com", "author@example.com"]
    assert "Thanks, noted." in mail.outbox[0].body
    post.refresh_from_db()
    assert post.last_activity == reply.created_at


def test_no_email_while_the_add_on_is_off(login, make_user, monkeypatch, committed):
    from apps.plugins import api

    subscribe(make_user("all", "Board", email="all@example.com"), Subscription.Level.ALL)
    monkeypatch.setattr(api, "plugin_enabled", lambda name: name != "noticeboard")
    with committed():
        login("writer", "Board").post(NEW, {"title": "Hello", "body": "Text"})
    assert Post.objects.exists()
    assert mail.outbox == []


def test_authors_edit_and_delete_their_own_posts_only(login, post):
    author = Client()
    author.force_login(post.author)
    other = login("other", "Board")
    edit = reverse("metra_noticeboard:post_edit", args=[post.pk])
    delete = reverse("metra_noticeboard:post_delete", args=[post.pk])
    assert other.get(edit).status_code == 403
    assert other.post(delete).status_code == 403
    author.post(edit, {"title": "Water break on Saturday", "body": "Moved."})
    post.refresh_from_db()
    assert post.title == "Water break on Saturday"
    assert post.edited_at is not None
    author.post(delete)
    assert not Post.objects.exists()


def test_admins_moderate_and_pin(login, post):
    admin = login("admin", "Admin")
    Reply.objects.create(post=post, body="Spam", author=post.author)
    pin = reverse("metra_noticeboard:post_pin", args=[post.pk])
    admin.post(pin, {"pinned": "1"})
    post.refresh_from_db()
    assert post.pinned
    # Board members may not pin.
    assert login("board", "Board").post(pin, {"pinned": "0"}).status_code == 403
    reply = post.replies.get()
    admin.post(reverse("metra_noticeboard:reply_delete", args=[post.pk, reply.pk]))
    assert not post.replies.exists()
    admin.post(reverse("metra_noticeboard:post_delete", args=[post.pk]))
    assert not Post.objects.exists()


def test_pinned_posts_come_first(login, make_user):
    author = make_user("author", "Board")
    Post.objects.create(title="Old but pinned", body="x", author=author, pinned=True)
    Post.objects.create(title="Newer", body="x", author=author)
    assert [p.title for p in Post.objects.all()] == ["Old but pinned", "Newer"]


def test_reply_author_edits_own_reply(login, post):
    board = login("replier", "Board")
    reply = Reply.objects.create(post=post, body="First", author=board.user)
    other = Reply.objects.create(post=post, body="Other", author=post.author)
    board.post(reverse("metra_noticeboard:reply_edit", args=[post.pk, reply.pk]), {"body": "Fixed"})
    reply.refresh_from_db()
    assert reply.body == "Fixed" and reply.edited_at
    url = reverse("metra_noticeboard:reply_edit", args=[post.pk, other.pk])
    assert board.get(url).status_code == 403


def test_users_choose_their_own_subscription(login):
    board = login("member", "Read-only", email="me@example.com")
    assert board.get(EMAIL).status_code == 200
    board.post(EMAIL, {"level": "all"}, HTTP_ACCEPT_LANGUAGE="en")
    subscription = Subscription.objects.get(user=board.user)
    assert subscription.level == "all"
    assert subscription.language == "en"
    board.post(EMAIL, {"level": "none"})
    assert Subscription.objects.get(user=board.user).level == "none"


def test_body_is_escaped_and_links_work(login, make_user):
    author = make_user("author", "Board")
    post = Post.objects.create(
        title="T", body="<script>x</script> see https://metra.ax", author=author
    )
    response = login("reader", "Read-only").get(post.get_absolute_url())
    assert "<script>x</script>" not in response.text
    assert 'href="https://metra.ax"' in response.text


def test_starts_off_unless_listed(db, monkeypatch):
    from importlib import import_module

    from django.apps import apps

    from apps.plugins.models import PluginState

    migration = import_module("metra_noticeboard.migrations.0003_start_off")
    PluginState.objects.filter(name="noticeboard").delete()
    monkeypatch.setenv("METRA_PLUGINS", "meetings, noticeboard")
    migration.start_off(apps, None)
    assert not PluginState.objects.filter(name="noticeboard").exists()
    monkeypatch.setenv("METRA_PLUGINS", "meetings")
    migration.start_off(apps, None)
    assert PluginState.objects.get(name="noticeboard").enabled is False
