"""Apply a setup template (unit types, fields, reading types, tags and fee
plans) from JSON on standard input, for hosting tools such as metra-admin
that set up a new install for a kind of organisation. What the install
already has, matched by name, is left as it is. The format is described in
apps/setup/setup_template.py."""

import json
import sys

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.setup import setup_template


class Command(BaseCommand):
    help = (
        "Add the unit types, fields, reading types, tags and fee plans of a setup "
        "template read as JSON on standard input. Prints what was added as JSON."
    )

    def handle(self, *args, **options):
        try:
            data = json.loads(sys.stdin.read() or "{}")
        except json.JSONDecodeError as error:
            raise CommandError(f"Standard input is not JSON: {error}") from None
        try:
            added = setup_template.apply(data)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from None
        self.stdout.write(json.dumps({"added": added}))
