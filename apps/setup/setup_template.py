"""Setup templates: a ready-made register setup as JSON (unit types, custom
fields, reading types, tags and fee plans), written once and applied to new
installs by hosting tools such as metra-admin (``manage.py
apply_setup_template``).

Things are matched by name: what an install already has is left as it is,
so applying a template twice adds nothing new. The format, version 1::

    {
      "version": 1,
      "unit_types": [{"name": "Fastighet", "name_plural": "Fastigheter",
                      "description": ""}],
      "fields": [{"unit_type": "Fastighet", "label": "Fastighetsbeteckning",
                  "key": "property_id", "type": "text", "choices": [],
                  "required": true, "help_text": ""}],
      "reading_types": [{"name": "Vattenmätare", "unit_type": "Fastighet",
                         "unit_label": "m³", "decimals": 0, "cumulative": true}],
      "tags": ["Styrelse"],
      "fee_plans": [{"name": "Årsavgift", "unit_type": "Fastighet",
                     "description": "", "active": false,
                     "lines": [{"kind": "fixed", "description": "Årsavgift {period}",
                                "unit_price": "0", "unit_label": "",
                                "reading_type": ""}]}]
    }

A field with no ``unit_type`` is a person field. ``key`` may be left out; it
is then made from the label. Fee lines get the install's default VAT rate.
"""

from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.text import slugify
from django.utils.translation import gettext as _

VERSION = 1
FIELD_TYPES = ("text", "number", "date", "choice", "boolean")
LINE_KINDS = ("fixed", "usage")


def _text(value, limit):
    return " ".join(str(value or "").split())[:limit]


def _list(data, key):
    value = data.get(key) or []
    if not isinstance(value, list):
        raise ValidationError(_("%(key)s must be a list.") % {"key": key})
    return value


def field_key(label):
    """The key a field gets when the template leaves it out."""
    return slugify(label).replace("-", "_")[:50] or "field"


def clean(data):
    """Check a template and return it tidied. Raises ValidationError with
    every problem found, in words an admin understands."""
    if not isinstance(data, dict):
        raise ValidationError(_("A setup template is a JSON object."))
    if data.get("version", VERSION) != VERSION:
        raise ValidationError(
            _("This Metra reads setup templates of version %(version)s.") % {"version": VERSION}
        )
    errors = []
    unit_types, fields, reading_types, plans = [], [], [], []

    for item in _list(data, "unit_types"):
        name = _text(item.get("name"), 100)
        if not name:
            errors.append(_("Every unit type needs a name."))
            continue
        if name in (u["name"] for u in unit_types):
            errors.append(_("The unit type %(name)s is there twice.") % {"name": name})
            continue
        unit_types.append(
            {
                "name": name,
                "name_plural": _text(item.get("name_plural"), 100),
                "description": str(item.get("description") or "").strip(),
            }
        )
    type_names = {u["name"] for u in unit_types}

    def known_type(name, what):
        if name not in type_names:
            errors.append(
                _("%(what)s: there is no unit type %(name)s in the template.")
                % {"what": what, "name": name or "–"}
            )
            return False
        return True

    for item in _list(data, "fields"):
        label = _text(item.get("label"), 100)
        if not label:
            errors.append(_("Every field needs a label."))
            continue
        unit_type = _text(item.get("unit_type"), 100)
        if unit_type and not known_type(unit_type, label):
            continue
        field_type = str(item.get("type") or "text")
        if field_type not in FIELD_TYPES:
            errors.append(_("%(label)s: unknown field type.") % {"label": label})
            continue
        choices = [_text(c, 100) for c in (item.get("choices") or []) if _text(c, 100)]
        if field_type == "choice" and not choices:
            errors.append(_("%(label)s: a choice field needs options.") % {"label": label})
            continue
        key = slugify(str(item.get("key") or "")).replace("-", "_")[:50] or field_key(label)
        if any(f["key"] == key and f["unit_type"] == unit_type for f in fields):
            errors.append(
                _("%(label)s: two fields have the key %(key)s.") % {"label": label, "key": key}
            )
            continue
        fields.append(
            {
                "unit_type": unit_type,
                "label": label,
                "key": key,
                "type": field_type,
                "choices": choices if field_type == "choice" else [],
                "required": bool(item.get("required")),
                "help_text": _text(item.get("help_text"), 200),
            }
        )

    for item in _list(data, "reading_types"):
        name = _text(item.get("name"), 100)
        if not name:
            errors.append(_("Every reading type needs a name."))
            continue
        unit_type = _text(item.get("unit_type"), 100)
        if not known_type(unit_type, name):
            continue
        try:
            decimals = int(item.get("decimals") or 0)
        except (TypeError, ValueError):
            decimals = -1
        if not 0 <= decimals <= 3:
            errors.append(_("%(name)s: decimals must be 0 to 3.") % {"name": name})
            continue
        reading_types.append(
            {
                "name": name,
                "unit_type": unit_type,
                "unit_label": _text(item.get("unit_label"), 20),
                "decimals": decimals,
                "cumulative": bool(item.get("cumulative")),
                "description": str(item.get("description") or "").strip(),
            }
        )
    reading_names = {r["name"] for r in reading_types}

    tags = []
    for tag in _list(data, "tags"):
        tag = _text(tag, 100)
        if tag and tag not in tags:
            tags.append(tag)

    for item in _list(data, "fee_plans"):
        name = _text(item.get("name"), 100)
        if not name:
            errors.append(_("Every fee plan needs a name."))
            continue
        unit_type = _text(item.get("unit_type"), 100)
        if not known_type(unit_type, name):
            continue
        tag = _text(item.get("tag"), 100)
        if tag and tag not in tags:
            tags.append(tag)
        lines = []
        for line in item.get("lines") or []:
            description = _text(line.get("description"), 200)
            kind = str(line.get("kind") or "fixed")
            if not description or kind not in LINE_KINDS:
                errors.append(_("%(name)s: every line needs a text and a kind.") % {"name": name})
                continue
            try:
                price = Decimal(str(line.get("unit_price") or "0").replace(",", "."))
            except InvalidOperation:
                errors.append(
                    _("%(name)s: %(line)s has no valid price.")
                    % {"name": name, "line": description}
                )
                continue
            reading = _text(line.get("reading_type"), 100)
            if kind == "usage" and reading not in reading_names:
                errors.append(
                    _("%(name)s: %(line)s needs one of the template's reading types.")
                    % {"name": name, "line": description}
                )
                continue
            lines.append(
                {
                    "kind": kind,
                    "description": description,
                    "unit_price": str(price),
                    "unit_label": _text(line.get("unit_label"), 20),
                    "reading_type": reading if kind == "usage" else "",
                }
            )
        plans.append(
            {
                "name": name,
                "unit_type": unit_type,
                "tag": tag,
                "description": str(item.get("description") or "").strip(),
                "active": bool(item.get("active")),
                "lines": lines,
            }
        )

    if errors:
        raise ValidationError(errors)
    return {
        "version": VERSION,
        "unit_types": unit_types,
        "fields": fields,
        "reading_types": reading_types,
        "tags": tags,
        "fee_plans": plans,
    }


@transaction.atomic
def apply(data):
    """Create what the template has and the install does not. Returns how
    many of each were added."""
    from apps.invoicing.models import BillingSettings, FeeLine, FeePlan
    from apps.readings.models import ReadingType
    from apps.register.models import CustomField, Tag, UnitType

    data = clean(data)
    added = {key: 0 for key in ("unit_types", "fields", "reading_types", "tags", "fee_plans")}
    types = {}
    for order, item in enumerate(data["unit_types"]):
        types[item["name"]], created = UnitType.objects.get_or_create(
            name=item["name"],
            defaults={
                "name_plural": item["name_plural"],
                "description": item["description"],
                "order": order,
            },
        )
        added["unit_types"] += created
    for order, item in enumerate(data["fields"]):
        unit_type = types.get(item["unit_type"])
        _field, created = CustomField.objects.get_or_create(
            target=CustomField.Target.UNIT if unit_type else CustomField.Target.PERSON,
            unit_type=unit_type,
            key=item["key"],
            defaults={
                "label": item["label"],
                "field_type": item["type"],
                "choices": "\n".join(item["choices"]),
                "required": item["required"],
                "help_text": item["help_text"],
                "order": order,
            },
        )
        added["fields"] += created
    readings = {}
    for item in data["reading_types"]:
        readings[item["name"]], created = ReadingType.objects.get_or_create(
            name=item["name"],
            defaults={
                "unit_type": types[item["unit_type"]],
                "unit_label": item["unit_label"],
                "decimals": item["decimals"],
                "cumulative": item["cumulative"],
                "description": item["description"],
            },
        )
        added["reading_types"] += created
    tags = {}
    for name in data["tags"]:
        tags[name], created = Tag.objects.get_or_create(name=name)
        added["tags"] += created
    vat_rate = BillingSettings.current().default_vat_rate
    for item in data["fee_plans"]:
        if FeePlan.objects.filter(name=item["name"]).exists():
            continue
        plan = FeePlan.objects.create(
            name=item["name"],
            unit_type=types[item["unit_type"]],
            tag=tags.get(item["tag"]),
            description=item["description"],
            active=item["active"],
        )
        for order, line in enumerate(item["lines"]):
            FeeLine.objects.create(
                plan=plan,
                kind=line["kind"],
                description=line["description"],
                unit_price=Decimal(line["unit_price"]),
                unit_label=line["unit_label"],
                vat_rate=vat_rate,
                reading_type=readings.get(line["reading_type"]),
                order=order,
            )
        added["fee_plans"] += 1
    return added
