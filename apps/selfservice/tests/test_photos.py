from decimal import Decimal as D

import pytest

from apps.readings.models import Reading, ReadingType
from apps.readings.tests.test_photos import jpeg
from apps.selfservice.models import SelfServiceLink


@pytest.fixture
def asks_for_photo(meter):
    def set_to(choice):
        meter.photo = choice
        meter.save()

    return set_to


def test_no_photo_field_when_the_type_does_not_ask(client, issued):
    _link, _token, url = issued

    body = client.get(url, HTTP_ACCEPT_LANGUAGE="en").content.decode()

    assert 'name="photo"' not in body


def test_member_may_add_a_photo(client, issued, unit, owner, asks_for_photo):
    asks_for_photo(ReadingType.Photo.OPTIONAL)
    _link, token, url = issued
    body = client.get(url, HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert 'name="photo"' in body and 'enctype="multipart/form-data"' in body

    client.post(url, {"action": "reading", "value": "1234", "photo": jpeg()})

    reading = Reading.objects.get(unit=unit)
    assert reading.photo and reading.submitted_by_person == owner
    body = client.get(url, HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert f"/m/{token}/photo/" in body
    response = client.get(f"/m/{token}/photo/")
    assert response.status_code == 200
    assert response["Content-Type"] == "image/jpeg"
    assert "no-store" in response["Cache-Control"]


def test_optional_photo_can_be_left_out(client, issued, unit, asks_for_photo):
    asks_for_photo(ReadingType.Photo.OPTIONAL)
    _link, _token, url = issued

    client.post(url, {"action": "reading", "value": "1234"})

    assert not Reading.objects.get(unit=unit).photo


def test_required_photo(client, issued, unit, asks_for_photo):
    asks_for_photo(ReadingType.Photo.REQUIRED)
    _link, _token, url = issued

    response = client.post(url, {"action": "reading", "value": "1234"}, HTTP_ACCEPT_LANGUAGE="en")
    assert "Add a photo of the meter" in response.content.decode()
    assert not Reading.objects.filter(unit=unit).exists()

    client.post(url, {"action": "reading", "value": "1234", "photo": jpeg()})
    reading = Reading.objects.get(unit=unit)
    first = reading.photo.name

    # Saving the same value again keeps the photo; a new value needs a new one.
    client.post(url, {"action": "reading", "value": "1234"})
    response = client.post(url, {"action": "reading", "value": "1240"}, HTTP_ACCEPT_LANGUAGE="en")
    assert "Add a photo of the meter" in response.content.decode()
    reading.refresh_from_db()
    assert (reading.value, reading.photo.name) == (D(1234), first)

    client.post(url, {"action": "reading", "value": "1240", "photo": jpeg()})
    reading.refresh_from_db()
    assert reading.value == D(1240) and reading.photo.name != first


def test_a_bad_file_is_refused(client, issued, unit, asks_for_photo):
    from django.core.files.uploadedfile import SimpleUploadedFile

    asks_for_photo(ReadingType.Photo.OPTIONAL)
    _link, _token, url = issued
    bad = SimpleUploadedFile("meter.jpg", b"<script>", content_type="image/jpeg")

    response = client.post(url, {"action": "reading", "value": "1", "photo": bad})

    assert response.status_code == 200
    assert not Reading.objects.filter(unit=unit).exists()


def test_photo_only_through_the_households_own_link(
    client, issued, unit, owner, open_round, household, asks_for_photo
):
    from apps.register.models import Unit

    asks_for_photo(ReadingType.Photo.OPTIONAL)
    link, token, url = issued
    client.post(url, {"action": "reading", "value": "1", "photo": jpeg()})
    neighbour = Unit.objects.create(name="Next door", unit_type=household)
    _other, other_token = SelfServiceLink.create_for(neighbour, owner, open_round)

    assert client.get(f"/m/{other_token}/photo/").status_code == 404
    assert client.get("/m/not-a-token/photo/").status_code == 404
    link.revoked = True
    link.save()
    assert client.get(f"/m/{token}/photo/").status_code == 404
