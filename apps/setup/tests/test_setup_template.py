import io
import json
import sys
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.invoicing.models import FeePlan
from apps.plugins import api
from apps.readings.models import ReadingType
from apps.register.models import CustomField, Tag, UnitType

TEMPLATE = {
    "version": 1,
    "unit_types": [{"name": "Fastighet", "name_plural": "Fastigheter"}],
    "fields": [
        {"unit_type": "Fastighet", "label": "Fastighetsbeteckning", "required": True},
        {
            "unit_type": "Fastighet",
            "label": "Anslutning",
            "type": "choice",
            "choices": ["Året runt", "Sommar"],
        },
        {"label": "Medlemsnummer", "type": "number"},
    ],
    "reading_types": [
        {"name": "Vattenmätare", "unit_type": "Fastighet", "unit_label": "m³", "cumulative": True}
    ],
    "tags": ["Styrelse"],
    "fee_plans": [
        {
            "name": "Vattenavgift",
            "unit_type": "Fastighet",
            "lines": [
                {"kind": "fixed", "description": "Grundavgift {period}", "unit_price": "120"},
                {
                    "kind": "usage",
                    "description": "Vatten {period}",
                    "unit_price": "2,5",
                    "unit_label": "m³",
                    "reading_type": "Vattenmätare",
                },
            ],
        }
    ],
}


def run(data):
    out = io.StringIO()
    stdin = io.StringIO(json.dumps(data))

    old, sys.stdin = sys.stdin, stdin
    try:
        call_command("apply_setup_template", stdout=out)
    finally:
        sys.stdin = old
    return json.loads(out.getvalue())


@pytest.mark.django_db
def test_apply_creates_the_setup():
    result = run(TEMPLATE)

    assert result["added"] == {
        "unit_types": 1,
        "fields": 3,
        "reading_types": 1,
        "tags": 1,
        "fee_plans": 1,
    }
    property_type = UnitType.objects.get(name="Fastighet")
    assert property_type.name_plural == "Fastigheter"
    keys = set(CustomField.objects.filter(unit_type=property_type).values_list("key", flat=True))
    assert keys == {"fastighetsbeteckning", "anslutning"}
    assert CustomField.objects.get(key="anslutning").choice_list == ["Året runt", "Sommar"]
    assert CustomField.objects.get(key="medlemsnummer").target == CustomField.Target.PERSON
    assert ReadingType.objects.get(name="Vattenmätare").cumulative
    assert Tag.objects.filter(name="Styrelse").exists()
    plan = FeePlan.objects.get(name="Vattenavgift")
    assert not plan.active  # turned on by the admin once the prices are right
    usage = plan.lines.get(kind="usage")
    assert usage.unit_price == Decimal("2.5")
    assert usage.reading_type.name == "Vattenmätare"


@pytest.mark.django_db
def test_apply_twice_adds_nothing_new():
    run(TEMPLATE)
    result = run(TEMPLATE)

    assert set(result["added"].values()) == {0}
    assert FeePlan.objects.get().lines.count() == 2


@pytest.mark.django_db
def test_empty_template_adds_nothing():
    assert set(run({})["added"].values()) == {0}


def test_clean_lists_every_problem():
    data = {
        "unit_types": [{"name": "Båtplats"}],
        "fields": [
            {"unit_type": "Bryggplats", "label": "Längd"},
            {"unit_type": "Båtplats", "label": "Storlek", "type": "choice"},
        ],
        "fee_plans": [
            {
                "name": "Säsong",
                "unit_type": "Båtplats",
                "lines": [{"kind": "usage", "description": "El", "reading_type": "El"}],
            }
        ],
    }
    with pytest.raises(ValidationError) as error:
        api.clean_setup_template(data)

    assert len(error.value.messages) == 3


def test_clean_refuses_another_version():
    with pytest.raises(ValidationError):
        api.clean_setup_template({"version": 2})


@pytest.mark.django_db
def test_command_reports_a_bad_template():
    with pytest.raises(CommandError):
        run({"unit_types": [{"name": ""}]})
