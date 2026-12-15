"""Usage from readings, and warnings for values that look wrong.

Warnings never block saving: a meter can be replaced or a household can
fill a pool. They point staff at values worth a second look.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from django.utils.formats import date_format, number_format
from django.utils.translation import gettext as _

from .models import MeterChange, Reading

# A usage more than this many times the unit's usual usage gets a warning.
HIGH_USAGE_FACTOR = 3
# How many earlier usages make up "usual".
USUAL_FROM = 3


@dataclass
class Assessment:
    previous: Decimal | None = None
    usage: Decimal | None = None
    warnings: list = field(default_factory=list)
    # Meter changes since the previous reading, oldest first.
    changes: list = field(default_factory=list)


def earlier_values(round_, unit_ids):
    """{unit_id: [values of earlier rounds, newest first]} for the round's reading type."""
    rounds = list(round_.earlier_rounds().values_list("pk", flat=True))
    order = {pk: index for index, pk in enumerate(rounds)}
    values = {}
    readings = Reading.objects.filter(round_id__in=rounds, unit_id__in=unit_ids).values_list(
        "unit_id", "round_id", "value"
    )
    for unit_id, _round_id, value in sorted(readings, key=lambda r: order[r[1]]):
        values.setdefault(unit_id, []).append(value)
    return values


def changes_between(changes, after, until):
    """The changes dated after ``after`` (None: any time) up to ``until``, oldest first."""
    return [
        change
        for change in changes
        if change.changed_on <= until and (after is None or change.changed_on > after)
    ]


def meter_changes(round_, unit_ids):
    """{unit_id: [meter changes since the unit's previous reading, oldest first]}.

    A change counts before a round's reading when it is dated on or before the
    day the round closes, and after the day the round of the previous reading closed.
    """
    if not round_.reading_type.cumulative:
        return {}
    earlier = list(round_.earlier_rounds().values_list("pk", "closes_on"))
    order = {pk: index for index, (pk, _closes) in enumerate(earlier)}
    closes = dict(earlier)
    previous_round = {}
    for unit_id, round_id in Reading.objects.filter(
        round_id__in=closes, unit_id__in=unit_ids
    ).values_list("unit_id", "round_id"):
        current = previous_round.get(unit_id)
        if current is None or order[round_id] < order[current]:
            previous_round[unit_id] = round_id
    by_unit = {}
    for change in MeterChange.objects.filter(
        reading_type_id=round_.reading_type_id,
        unit_id__in=unit_ids,
        changed_on__lte=round_.closes_on,
    ).order_by("changed_on", "pk"):
        by_unit.setdefault(change.unit_id, []).append(change)
    return {
        unit_id: found
        for unit_id, changes in by_unit.items()
        if (
            found := changes_between(
                changes, closes.get(previous_round.get(unit_id)), round_.closes_on
            )
        )
    }


def assess(reading_type, value, earlier, changes=()):
    """Usage of ``value`` given the unit's earlier values (newest first) and the
    meter changes since the previous reading (oldest first), with warnings."""
    result = Assessment()
    changes = list(changes) if reading_type.cumulative else []
    result.changes = changes
    if changes:
        result.previous = changes[-1].new_start
    elif earlier:
        result.previous = earlier[0]
    if value is None:
        return result
    if changes:
        return _assess_over_changes(reading_type, value, earlier, changes, result)
    if reading_type.cumulative:
        if not earlier:
            return result
        result.previous = earlier[0]
        result.usage = value - earlier[0]
        if result.usage < 0:
            result.warnings.append(
                _("Lower than the previous reading (%(previous)s). Was the meter replaced?")
                % {"previous": _format(reading_type, earlier[0])}
            )
            return result
        history = [newer - older for newer, older in zip(earlier, earlier[1:], strict=False)]
    else:
        result.usage = value
        history = list(earlier)
    usual = [usage for usage in history[:USUAL_FROM] if usage >= 0]
    if usual:
        average = sum(usual) / len(usual)
        if average > 0 and result.usage > average * HIGH_USAGE_FACTOR:
            result.warnings.append(
                _("Much higher than usual (about %(usual)s %(unit)s).")
                % {"usual": _format(reading_type, average), "unit": reading_type.unit_label}
            )
    return result


def _assess_over_changes(reading_type, value, earlier, changes, result):
    """Usage when the meter was changed: what each meter counted, added up."""
    usage = value - changes[-1].new_start
    point = earlier[0] if earlier else None
    for change in changes:
        if point is not None:
            if change.old_final is None:
                # Without it the old meter's usage is unknown: no usage, so no invoice line.
                result.warnings.append(
                    _("The meter change on %(date)s has no final reading for the old meter.")
                    % {"date": date_format(change.changed_on, "SHORT_DATE_FORMAT")}
                )
                return result
            usage += change.old_final - point
        point = change.new_start
    result.usage = usage
    if usage < 0 or value < changes[-1].new_start:
        result.warnings.append(
            _(
                "Lower than the new meter's start reading or the previous reading. "
                "Check the meter change."
            )
        )
    return result


def _format(reading_type, value):
    return number_format(value, decimal_pos=reading_type.decimals)
