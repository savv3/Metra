from decimal import Decimal

from django import forms
from django.utils.translation import gettext_lazy as _

from apps.register.forms import DATE_WIDGET

from . import photos
from .models import MeterChange, Reading, ReadingRound, ReadingType
from .photos import PhotoField


class RoundForm(forms.ModelForm):
    class Meta:
        model = ReadingRound
        fields = ["reading_type", "period_label", "opens_on", "closes_on", "is_draft"]
        widgets = {"opens_on": DATE_WIDGET, "closes_on": DATE_WIDGET}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        types = ReadingType.objects.active()
        if self.instance.pk:
            # A round keeps its type: its readings were taken for that type.
            types = ReadingType.objects.filter(pk=self.instance.reading_type_id)
            self.fields["reading_type"].disabled = True
        self.fields["reading_type"].queryset = types
        if types.count() == 1:
            self.fields["reading_type"].initial = types.first()


class ReadingValueField(forms.DecimalField):
    """Shows a saved value with the field's decimals: 17 rather than 17,000."""

    def prepare_value(self, value):
        if isinstance(value, Decimal) and value.is_finite() and self.decimal_places is not None:
            value = value.quantize(Decimal(1).scaleb(-self.decimal_places))
        return super().prepare_value(value)


def value_field(reading_type, **kwargs):
    """A number field with the reading type's decimals; accepts 12,5 as well as 12.5."""
    label = _("Reading")
    if reading_type.unit_label:
        label = f"{label} ({reading_type.unit_label})"
    return ReadingValueField(
        label=label,
        min_value=0,
        max_digits=15,
        decimal_places=reading_type.decimals,
        localize=True,
        widget=forms.TextInput(attrs={"inputmode": "decimal", "autocomplete": "off"}),
        **kwargs,
    )


class ReadingForm(forms.ModelForm):
    """Staff enter or correct one unit's reading in a round."""

    class Meta:
        model = Reading
        fields = ["value", "note"]
        widgets = {"note": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, round_, unit, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.round = round_
        self.instance.unit = unit
        self.fields["value"] = value_field(round_.reading_type)
        has_photo = bool(self.instance.photo)
        self.fields["photo"] = PhotoField(
            required=False,
            help_text=_("Adding a photo replaces the one already there.") if has_photo else "",
        )
        if has_photo:
            self.fields["remove_photo"] = forms.BooleanField(
                label=_("Remove the photo"), required=False
            )

    def without_photo(self):
        """For the round's table, which only has the value."""
        for name in ("note", "photo", "remove_photo"):
            self.fields.pop(name, None)

    def save(self, commit=True):
        reading = super().save(commit=False)
        if photo := self.cleaned_data.get("photo"):
            photos.replace(reading, photo)
        elif self.cleaned_data.get("remove_photo"):
            photos.remove(reading)
        if commit:
            reading.save()
        return reading


def _meter_value_field(model_field, **kwargs):
    return ReadingValueField(
        label=model_field.verbose_name.capitalize(),
        help_text=model_field.help_text,
        min_value=0,
        max_digits=15,
        decimal_places=3,
        localize=True,
        widget=forms.TextInput(attrs={"inputmode": "decimal", "autocomplete": "off"}),
        **kwargs,
    )


class MeterChangeForm(forms.ModelForm):
    """Staff note a unit's meter change, or its meter position when setting up."""

    class Meta:
        model = MeterChange
        fields = ["reading_type", "changed_on", "old_final", "new_start", "note"]
        widgets = {"changed_on": DATE_WIDGET, "note": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, unit, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.unit = unit
        types = ReadingType.objects.active().filter(unit_type_id=unit.unit_type_id, cumulative=True)
        if self.instance.pk:
            types = ReadingType.objects.filter(pk=self.instance.reading_type_id)
            self.fields["reading_type"].disabled = True
        self.fields["reading_type"].queryset = types
        if types.count() == 1:
            self.fields["reading_type"].initial = types.first()
        self.fields["old_final"] = _meter_value_field(
            MeterChange._meta.get_field("old_final"), required=False
        )
        self.fields["new_start"] = _meter_value_field(
            MeterChange._meta.get_field("new_start"), initial=0
        )

    def clean(self):
        cleaned = super().clean()
        reading_type, changed_on = cleaned.get("reading_type"), cleaned.get("changed_on")
        if reading_type and changed_on:
            clash = MeterChange.objects.filter(
                unit=self.instance.unit, reading_type=reading_type, changed_on=changed_on
            ).exclude(pk=self.instance.pk)
            if clash.exists():
                self.add_error(
                    "changed_on", _("There is already a meter change on this day for this unit.")
                )
        return cleaned
