import io
from decimal import Decimal as D

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.readings import photos
from apps.readings.models import Reading


def jpeg(width=3000, height=2000, orientation=None, name="meter.jpg"):
    """A camera-like JPEG with metadata."""
    image = Image.new("RGB", (width, height), "white")
    exif = Image.Exif()
    exif[0x010F] = "Phone maker"  # Make
    if orientation:
        exif[0x0112] = orientation
    out = io.BytesIO()
    image.save(out, "JPEG", exif=exif)
    return SimpleUploadedFile(name, out.getvalue(), content_type="image/jpeg")


def opened(content):
    content.seek(0)
    return Image.open(io.BytesIO(content.read()))


def test_prepare_shrinks_and_drops_metadata():
    image = opened(photos.prepare(jpeg()))

    assert image.format == "JPEG"
    assert max(image.size) == photos.LONGEST_SIDE
    assert not image.getexif()


def test_prepare_turns_the_photo_the_right_way_up():
    # Orientation 6: the camera was held upright, the pixels are sideways.
    image = opened(photos.prepare(jpeg(3000, 2000, orientation=6)))

    assert image.height > image.width


@pytest.mark.parametrize(
    "upload",
    [
        SimpleUploadedFile("meter.jpg", b"not an image", content_type="image/jpeg"),
        SimpleUploadedFile("meter.gif", b"GIF89a" + b"\0" * 20, content_type="image/gif"),
    ],
)
def test_prepare_refuses_what_is_not_a_photo(upload):
    with pytest.raises(ValidationError):
        photos.prepare(upload)


def test_prepare_refuses_too_large_files(monkeypatch):
    monkeypatch.setattr(photos, "MAX_UPLOAD_BYTES", 100)

    with pytest.raises(ValidationError):
        photos.prepare(jpeg())


def entry_url(round_, unit):
    return reverse("readings:reading_entry", args=[round_.pk, unit.pk])


def photo_url(round_, unit):
    return reverse("readings:reading_photo", args=[round_.pk, unit.pk])


def test_staff_add_view_replace_and_remove_a_photo(board_client, round_, unit):
    board_client.post(entry_url(round_, unit), {"value": "12", "photo": jpeg()})
    reading = Reading.objects.get(round=round_, unit=unit)
    first = reading.photo.name
    assert first.startswith("readings/") and first.endswith(".jpg")
    assert "meter" not in first

    response = board_client.get(photo_url(round_, unit))
    assert response.status_code == 200
    assert response["Content-Type"] == "image/jpeg"
    assert response["X-Content-Type-Options"] == "nosniff"
    page = board_client.get(entry_url(round_, unit)).content.decode()
    assert photo_url(round_, unit) in page
    assert 'enctype="multipart/form-data"' in page

    board_client.post(entry_url(round_, unit), {"value": "12", "photo": jpeg()})
    reading.refresh_from_db()
    assert reading.photo.name != first
    assert reading.photo.storage.exists(reading.photo.name)

    board_client.post(entry_url(round_, unit), {"value": "12", "remove_photo": "on"})
    reading.refresh_from_db()
    assert not reading.photo
    assert board_client.get(photo_url(round_, unit)).status_code == 404


def test_old_photo_file_goes_when_replaced(
    board_client, round_, unit, django_capture_on_commit_callbacks
):
    board_client.post(entry_url(round_, unit), {"value": "12", "photo": jpeg()})
    reading = Reading.objects.get(round=round_, unit=unit)
    storage, first = reading.photo.storage, reading.photo.name

    with django_capture_on_commit_callbacks(execute=True):
        board_client.post(entry_url(round_, unit), {"value": "12", "photo": jpeg()})

    assert not storage.exists(first)


def test_staff_photo_errors_show_on_the_form(board_client, round_, unit):
    bad = SimpleUploadedFile("meter.jpg", b"nope", content_type="image/jpeg")

    response = board_client.post(entry_url(round_, unit), {"value": "12", "photo": bad})

    assert response.status_code == 200
    assert not Reading.objects.filter(round=round_, unit=unit).exists()


def test_photo_needs_permission_to_view(client, round_, unit, role_client):
    reading = Reading.objects.create(round=round_, unit=unit, value=D(5))
    photos.replace(reading, photos.prepare(jpeg()))
    reading.save()

    assert client.get(photo_url(round_, unit)).status_code == 302
    assert role_client("Read-only").get(photo_url(round_, unit)).status_code == 200


def test_removing_a_reading_deletes_its_photo(round_, unit):
    reading = Reading.objects.create(round=round_, unit=unit, value=D(5))
    photos.replace(reading, photos.prepare(jpeg()))
    reading.save()
    storage, name = reading.photo.storage, reading.photo.name

    reading.delete()

    assert not storage.exists(name)


def test_inline_entry_keeps_the_photo(board_client, round_, unit):
    reading = Reading.objects.create(round=round_, unit=unit, value=D(5))
    photos.replace(reading, photos.prepare(jpeg()))
    reading.save()

    board_client.post(
        entry_url(round_, unit), {"value": "6", "inline": "1"}, HTTP_HX_REQUEST="true"
    )

    reading.refresh_from_db()
    assert reading.value == 6 and reading.photo
