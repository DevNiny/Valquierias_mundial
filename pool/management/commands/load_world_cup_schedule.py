from django.core.management.base import BaseCommand

from pool.models import Match, Team
from pool.world_cup_schedule import load_world_cup_schedule


class Command(BaseCommand):
    help = "Carga los partidos base faltantes del Mundial 2026."

    def handle(self, *args, **options):
        result = load_world_cup_schedule(Team, Match)
        self.stdout.write(
            self.style.SUCCESS(
                "Calendario Mundial 2026 listo: "
                f"{result['created_matches']} partido(s) y "
                f"{result['created_teams']} equipo(s) creados."
            )
        )
