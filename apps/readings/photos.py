"""Photos of meters sent with readings.

A photo is checked to be an image, turned the right way up, made smaller and
saved again as JPEG. Saving it again leaves out everything but the pixels:
location, camera and time data are not kept. Photos are under the data
folder's ``media/readings/`` and are only served through views that check
permissions or a personal link; they go into backups with the rest.
"""

import io

from django import forms
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import FileResponse
from django.template.defaultfilters import filesizeformat
from django.utils.translation import gettext_lazy as _
from PIL import Image, ImageOps, UnidentifiedImageError

# Phone cameras make up to about 50 megapixels and 20 MB.
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 80_000_000
# Large enough to read the digits on a meter.
LONGEST_SIDE = 1600
QUALITY = 82
# Ask phones for formats Pillow reads; iPhones turn HEIC photos into JPEG for this.
ACCEPT = "image/jpeg,image/png,image/webp"


def prepare(upload):
    """The uploaded image as a smaller JPEG without metadata, or ValidationError."""
    if upload.size > MAX_UPLOAD_BYTES:
        raise ValidationError(
            _("The photo is too large. The largest allowed is %(size)s.")
            % {"size": filesizeformat(MAX_UPLOAD_BYTES)}
        )
    invalid = ValidationError(_("This is not a photo we can read. Take a JPEG or PNG photo."))
    try:
        upload.seek(0)
        with Image.open(upload) as image:
            if image.format not in ("JPEG", "PNG", "WEBP", "MPO"):
                raise invalid
            if image.width * image.height > MAX_PIXELS:
                raise invalid
            image = ImageOps.exif_transpose(image)
            image.thumbnail((LONGEST_SIDE, LONGEST_SIDE))
            if image.mode != "RGB":
                image = image.convert("RGB")
            out = io.BytesIO()
            image.save(out, "JPEG", quality=QUALITY, optimize=True)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
        raise invalid from None
    return ContentFile(out.getvalue(), name="photo.jpg")


class PhotoField(forms.FileField):
    """A file field that gives back the prepared JPEG. On a phone it offers
    to take a photo or pick one already taken (no ``capture`` attribute, which
    would allow only the camera)."""

    def __init__(self, **kwargs):
        kwargs.setdefault("label", _("Photo of the meter"))
        kwargs.setdefault("widget", forms.FileInput(attrs={"accept": ACCEPT}))
        super().__init__(**kwargs)

    def clean(self, data, initial=None):
        data = super().clean(data, initial)
        if not data or data is initial:
            return data
        return prepare(data)


def replace(reading, photo):
    """Put ``photo`` (from ``prepare``) on the reading. The old file is
    removed once the reading is saved."""
    _discard_on_commit(reading)
    reading.photo.save("photo.jpg", photo, save=False)


def remove(reading):
    """Take the photo off the reading; the file goes once the reading is saved."""
    _discard_on_commit(reading)
    reading.photo = ""


def _discard_on_commit(reading):
    if reading.photo:
        storage, name = reading.photo.storage, reading.photo.name
        transaction.on_commit(lambda: storage.delete(name))


def response(reading):
    """The photo, shown in the browser; never cached outside it."""
    response = FileResponse(reading.photo.open("rb"), content_type="image/jpeg")
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    response["Content-Security-Policy"] = "default-src 'none'"
    return response
