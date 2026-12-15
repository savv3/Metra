import datetime
from decimal import Decimal as D

import pytest
from django.urls import reverse
from django.utils import translation

from apps.readings.models import MeterChange, Reading
from apps.readings.usage import assess, meter_changes


def change(meter, unit, on, old_final, new_start):
    return MeterChange.objects.create(
        unit=unit,
        reading_type=meter,
        changed_on=on,
        old_final=None if old_final is None else D(old_final),
        new_start=D(new_start),
    )


def test_usage_adds_up_what_both_meters_counted(meter, unit):
    swap = change(meter, unit, datetime.date(2026, 5, 1), "130", "0")

    result = assess(meter, D(20), [D(100)], [swap])

    # 30 on the old meter after the last reading, 20 on the new one.
    assert (result.previous, result.usage, result.warnings) == (D(0), D(50), [])
    assert result.changes == [swap]


def test_a_start_reading_gives_the_first_round_a_usage(meter, unit):
    start = change(meter, unit, datetime.date(2025, 12, 1), None, "1234")

    result = assess(meter, D(1300), [], [start])

    assert (result.previous, result.usage, result.warnings) == (D(1234), D(66), [])


def test_a_missing_final_reading_gives_no_usage(meter, unit):
    swap = change(meter, unit, datetime.date(2026, 5, 1), None, "0")

    with translation.override("en"):
        result = assess(meter, D(20), [D(100)], [swap])

    assert result.usage is None
    assert "no final reading" in result.warnings[0]


def test_non_cumulative_types_ignore_meter_changes(household, unit, meter):
    swap = change(meter, unit, datetime.date(2026, 5, 1), "130", "0")
    meter.cumulative = False

    assert assess(meter, D(20), [D(100)], [swap]).usage == D(20)


def test_a_change_counts_for_the_round_it_falls_before(make_round, meter, unit):
    r2025, r2026 = make_round(2025), make_round(2026)
    Reading.objects.create(round=r2025, unit=unit, value=100)
    early = change(meter, unit, datetime.date(2025, 6, 1), "50", "0")
    late = change(meter, unit, datetime.date(2026, 6, 1), "140", "0")

    assert meter_changes(r2025, [unit.pk]) == {unit.pk: [early]}
    assert meter_changes(r2026, [unit.pk]) == {unit.pk: [late]}


def test_changes_since_a_missing_round_still_count(make_round, meter, unit):
    r2024, _r2025, r2026 = make_round(2024), make_round(2025), make_round(2026)
    Reading.objects.create(round=r2024, unit=unit, value=100)
    swap = change(meter, unit, datetime.date(2025, 6, 1), "140", "0")

    assert meter_changes(r2026, [unit.pk]) == {unit.pk: [swap]}


def test_round_and_unit_pages_count_usage_over_the_change(board_client, make_round, meter, unit):
    r2025, r2026 = make_round(2025), make_round(2026)
    Reading.objects.create(round=r2025, unit=unit, value=100)
    Reading.objects.create(round=r2026, unit=unit, value=20)
    change(meter, unit, datetime.date(2026, 5, 1), "130", "0")

    round_page = board_client.get(r2026.get_absolute_url(), HTTP_ACCEPT_LANGUAGE="en")
    unit_page = board_client.get(unit.get_absolute_url(), HTTP_ACCEPT_LANGUAGE="en")

    for page in (round_page.content.decode(), unit_page.content.decode()):
        assert "50 m³" in page
        assert "Includes a meter change" in page
    assert "Meter changes" in unit_page.content.decode()


def test_board_enters_a_meter_change(board_client, meter, unit):
    url = reverse("readings:meter_change_create", args=[unit.pk])
    assert url in board_client.get(unit.get_absolute_url()).content.decode()

    response = board_client.post(
        url,
        {
            "reading_type": meter.pk,
            "changed_on": "2026-05-01",
            "old_final": "130,5",
            "new_start": "0",
        },
    )

    saved = MeterChange.objects.get()
    assert response.url == f"{unit.get_absolute_url()}#meter-changes"
    assert (saved.unit, saved.old_final, saved.new_start) == (unit, D("130.5"), 0)


def test_one_change_per_day(board_client, meter, unit):
    change(meter, unit, datetime.date(2026, 5, 1), "130", "0")

    response = board_client.post(
        reverse("readings:meter_change_create", args=[unit.pk]),
        {"reading_type": meter.pk, "changed_on": "2026-05-01", "new_start": "0"},
    )

    assert response.status_code == 200
    assert MeterChange.objects.count() == 1


def test_only_meter_types_of_the_units_type_are_offered(board_client, household, meter, unit):
    from apps.readings.models import ReadingType

    ReadingType.objects.create(name="Sample", unit_type=household)

    form = board_client.get(reverse("readings:meter_change_create", args=[unit.pk])).context["form"]

    assert list(form.fields["reading_type"].queryset) == [meter]


@pytest.mark.parametrize("role", ["Treasurer", "Read-only"])
def test_viewing_roles_cannot_enter_meter_changes(role_client, meter, unit, role):
    client = role_client(role)

    assert client.get(reverse("readings:meter_change_create", args=[unit.pk])).status_code == 403
    assert reverse("readings:meter_change_create", args=[unit.pk]) not in (
        client.get(unit.get_absolute_url()).content.decode()
    )


def test_only_admin_removes_a_meter_change_after_confirming(role_client, meter, unit):
    swap = change(meter, unit, datetime.date(2026, 5, 1), "130", "0")
    url = reverse("readings:meter_change_delete", args=[swap.pk])

    assert role_client("Board").post(url).status_code == 403
    admin = role_client("Admin")
    page = admin.get(url, HTTP_ACCEPT_LANGUAGE="en").content.decode()
    assert "Risks" in page and MeterChange.objects.exists()

    response = admin.post(url)

    assert response.url == unit.get_absolute_url()
    assert not MeterChange.objects.exists()
