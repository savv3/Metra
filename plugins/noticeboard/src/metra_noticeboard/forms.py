from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Post, Reply, Subscription


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ["title", "body", "pinned"]
        widgets = {"body": forms.Textarea(attrs={"rows": 10})}
        help_texts = {
            "body": _("Plain text. Web addresses become links."),
        }

    def __init__(self, *args, can_pin=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not can_pin:
            del self.fields["pinned"]


class ReplyForm(forms.ModelForm):
    class Meta:
        model = Reply
        fields = ["body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 4})}
        labels = {"body": _("Your reply")}


class SubscriptionForm(forms.ModelForm):
    class Meta:
        model = Subscription
        fields = ["level"]
        widgets = {"level": forms.RadioSelect}
