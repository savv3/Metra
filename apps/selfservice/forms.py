from django import forms
from django.utils.translation import gettext_lazy as _

from apps.readings.forms import value_field
from apps.readings.models import ReadingType
from apps.readings.photos import PhotoField
from apps.register.models import Person

MISSING_PHOTO = _("Add a photo of the meter with the reading.")


class MemberReadingForm(forms.Form):
    """The member's reading and, if the reading type asks for one, a photo of
    the meter. A required photo is needed for a new reading and whenever the
    value changes; changing nothing keeps the photo already sent."""

    def __init__(self, *args, reading_type, reading=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.reading = reading
        self.photo_required = reading_type.photo == ReadingType.Photo.REQUIRED
        self.fields["value"] = value_field(reading_type)
        self.fields["value"].widget.attrs["aria-describedby"] = "value-help"
        if reading_type.photo != ReadingType.Photo.OFF:
            has_photo = bool(reading and reading.photo)
            self.fields["photo"] = PhotoField(
                # With a photo already sent, clean() decides: a new value needs a new one.
                required=self.photo_required and not has_photo,
                error_messages={"required": MISSING_PHOTO},
                help_text=_("Take a photo where the numbers can be read.")
                if not has_photo
                else _("You have sent a photo. Add a new one only to replace it."),
            )

    def clean(self):
        cleaned = super().clean()
        if "photo" not in self.fields or cleaned.get("photo") or "photo" in self.errors:
            return cleaned
        value = cleaned.get("value")
        if self.photo_required and value is not None:
            has_photo = bool(self.reading and self.reading.photo)
            if not has_photo or value != self.reading.value:
                self.add_error("photo", MISSING_PHOTO)
        return cleaned


class MemberContactForm(forms.ModelForm):
    """The contact details members may correct themselves."""

    class Meta:
        model = Person
        fields = ["email", "phone", "street_address", "postal_code", "city"]
        widgets = {
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"}),
            "street_address": forms.TextInput(attrs={"autocomplete": "street-address"}),
            "postal_code": forms.TextInput(attrs={"autocomplete": "postal-code"}),
            "city": forms.TextInput(attrs={"autocomplete": "address-level2"}),
        }

    def clean(self):
        cleaned = super().clean()
        channel = self.instance.preferred_channel
        if channel == Person.Channel.EMAIL and not cleaned.get("email"):
            self.add_error("email", _("We send you messages by email, so it cannot be empty."))
        if channel == Person.Channel.SMS and not cleaned.get("phone"):
            self.add_error("phone", _("We send you messages by SMS, so it cannot be empty."))
        return cleaned
