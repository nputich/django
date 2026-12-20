from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from api.nc_democratic_parties import create_nc_democratic_parties


class Command(BaseCommand):
    help = "Create a Democratic Party organization for every North Carolina county."

    def add_arguments(self, parser):
        parser.add_argument(
            "--owner",
            required=True,
            help="Username of the user who owns these organizations.",
        )

    def handle(self, *args, **options):
        try:
            owner = User.objects.get(username=options["owner"])
        except User.DoesNotExist as exc:
            raise CommandError(f"No user named {options['owner']}.") from exc
        result = create_nc_democratic_parties(owner=owner)
        for row in result["created"]:
            self.stdout.write(self.style.SUCCESS(f"Created {row['name']} ({row['code']})"))
        for row in result["skipped"]:
            self.stdout.write(f"Already exists: {row['name']}")
        self.stdout.write(
            f"Done. Created {len(result['created'])}, skipped {len(result['skipped'])}."
        )
