from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from . import emails
from .forms import PostForm, ReplyForm, SubscriptionForm
from .models import Post, Reply, Subscription

PREFIX = "metra_noticeboard"
PAGE_SIZE = 25


@login_required
@permission_required(f"{PREFIX}.view_post", raise_exception=True)
def post_list(request):
    posts = Post.objects.select_related("author").annotate(reply_count=Count("replies"))
    posts = posts.order_by(*Post._meta.ordering)
    return render(
        request,
        "metra_noticeboard/post_list.html",
        {
            "page": Paginator(posts, PAGE_SIZE).get_page(request.GET.get("page")),
            "level": Subscription.level_for(request.user),
        },
    )


@login_required
@permission_required(f"{PREFIX}.add_post", raise_exception=True)
def post_create(request):
    can_pin = request.user.has_perm(f"{PREFIX}.change_post")
    form = PostForm(request.POST or None, can_pin=can_pin)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            emails.announce_post(post)
        messages.success(request, _("The post is on the notice board."))
        return redirect(post)
    return render(request, "metra_noticeboard/post_form.html", {"form": form, "post": None})


@login_required
@permission_required(f"{PREFIX}.view_post", raise_exception=True)
def post_detail(request, pk):
    post = get_object_or_404(Post.objects.select_related("author"), pk=pk)
    replies = list(post.replies.select_related("author"))
    for reply in replies:
        reply.editable = reply.can_edit(request.user)
        reply.deletable = reply.can_delete(request.user)
    can_reply = request.user.has_perm(f"{PREFIX}.add_reply")
    form = ReplyForm(request.POST or None) if can_reply else None
    if request.method == "POST":
        if form is None:
            raise PermissionDenied
        if form.is_valid():
            with transaction.atomic():
                reply = form.save(commit=False)
                reply.post = post
                reply.author = request.user
                reply.save()
                Post.objects.filter(pk=post.pk).update(last_activity=reply.created_at)
                emails.announce_reply(reply)
            messages.success(request, _("Your reply was added."))
            return redirect(reply.get_absolute_url())
    return render(
        request,
        "metra_noticeboard/post_detail.html",
        {
            "post": post,
            "replies": replies,
            "form": form,
            "can_edit": post.can_edit(request.user),
            "can_delete": post.can_delete(request.user),
            "can_pin": request.user.has_perm(f"{PREFIX}.change_post"),
        },
    )


@login_required
@permission_required(f"{PREFIX}.view_post", raise_exception=True)
def post_edit(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if not post.can_edit(request.user):
        raise PermissionDenied
    can_pin = request.user.has_perm(f"{PREFIX}.change_post")
    form = PostForm(request.POST or None, instance=post, can_pin=can_pin)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        if {"title", "body"} & set(form.changed_data):
            post.edited_at = timezone.now()
        post.save()
        messages.success(request, _("The post was saved."))
        return redirect(post)
    return render(request, "metra_noticeboard/post_form.html", {"form": form, "post": post})


@login_required
@permission_required(f"{PREFIX}.view_post", raise_exception=True)
def post_delete(request, pk):
    post = get_object_or_404(Post, pk=pk)
    if not post.can_delete(request.user):
        raise PermissionDenied
    if request.method == "POST":
        post.delete()
        messages.success(request, _("The post was deleted."))
        return redirect("metra_noticeboard:post_list")
    return render(request, "metra_noticeboard/post_confirm_delete.html", {"post": post})


@login_required
@require_POST
@permission_required(f"{PREFIX}.change_post", raise_exception=True)
def post_pin(request, pk):
    post = get_object_or_404(Post, pk=pk)
    post.pinned = request.POST.get("pinned") == "1"
    post.save(update_fields=["pinned"])
    if post.pinned:
        messages.success(request, _("The post is pinned to the top of the board."))
    else:
        messages.success(request, _("The post is no longer pinned."))
    return redirect(post)


@login_required
@permission_required(f"{PREFIX}.view_post", raise_exception=True)
def reply_edit(request, pk, reply_pk):
    reply = get_object_or_404(Reply.objects.select_related("post"), pk=reply_pk, post_id=pk)
    if not reply.can_edit(request.user):
        raise PermissionDenied
    form = ReplyForm(request.POST or None, instance=reply)
    if request.method == "POST" and form.is_valid():
        reply = form.save(commit=False)
        if form.has_changed():
            reply.edited_at = timezone.now()
        reply.save()
        messages.success(request, _("The reply was saved."))
        return redirect(reply.get_absolute_url())
    return render(
        request,
        "metra_noticeboard/reply_form.html",
        {"form": form, "reply": reply, "post": reply.post},
    )


@login_required
@permission_required(f"{PREFIX}.view_post", raise_exception=True)
def reply_delete(request, pk, reply_pk):
    reply = get_object_or_404(Reply.objects.select_related("post"), pk=reply_pk, post_id=pk)
    if not reply.can_delete(request.user):
        raise PermissionDenied
    if request.method == "POST":
        reply.delete()
        messages.success(request, _("The reply was deleted."))
        return redirect(reply.post)
    return render(
        request, "metra_noticeboard/reply_confirm_delete.html", {"reply": reply, "post": reply.post}
    )


@login_required
@permission_required(f"{PREFIX}.view_post", raise_exception=True)
def subscription(request):
    """Each user chooses which posts they get by email, for themselves."""
    instance = Subscription.objects.filter(user=request.user).first() or Subscription(
        user=request.user
    )
    form = SubscriptionForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        subscription = form.save(commit=False)
        subscription.language = request.LANGUAGE_CODE
        subscription.save()
        if subscription.level == Subscription.Level.NONE:
            messages.success(request, _("You no longer get notice board email."))
        elif not request.user.email:
            messages.warning(
                request,
                _("Saved, but your account has no email address, so no email can be sent."),
            )
        else:
            messages.success(
                request,
                _("Saved. Notice board email goes to %(email)s.") % {"email": request.user.email},
            )
        return redirect("metra_noticeboard:post_list")
    return render(request, "metra_noticeboard/subscription.html", {"form": form})
