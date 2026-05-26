from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from pool.models import Match, Prediction


class Command(BaseCommand):
    help = "Crea participantes aislados para pruebas de carga. Usar solo en staging o una copia local."

    def add_arguments(self, parser):
        parser.add_argument("--users", type=int, default=40)
        parser.add_argument("--password", default="CargaValquirias2026!")
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Elimina cuentas carga*@loadtest.local y sus pronosticos antes de recrearlas.",
        )
        parser.add_argument(
            "--live-ranking",
            action="store_true",
            help="Prepara 2 partidos en juego, 8 finalizados y pronosticos para estresar el ranking.",
        )

    def handle(self, *args, **options):
        total_users = options["users"]
        password = options["password"]

        if total_users < 1 or total_users > 500:
            self.stderr.write(self.style.ERROR("--users debe estar entre 1 y 500."))
            return

        if options["reset"]:
            deleted, _ = User.objects.filter(email__endswith="@loadtest.local").delete()
            self.stdout.write(f"Registros de carga eliminados: {deleted}.")

        test_users = []
        for index in range(1, total_users + 1):
            email = f"carga{index:02d}@loadtest.local"
            user, _ = User.objects.get_or_create(username=email)
            user.email = email
            user.first_name = f"Carga{index:02d}"
            user.last_name = "Prueba"
            user.is_active = True
            user.set_password(password)
            user.save()
            user.profile.display_name = f"Carga{index:02d} Prueba"
            user.profile.phone_number = f"+57311{index:07d}"
            user.profile.participant_type = "guest"
            user.profile.save(
                update_fields=["display_name", "phone_number", "participant_type"]
            )
            test_users.append(user)

        if options["live_ranking"]:
            matches = list(Match.objects.order_by("starts_at", "id")[:10])
            if len(matches) < 10:
                self.stderr.write(self.style.ERROR("Se requieren al menos 10 partidos cargados."))
                return

            for index, match in enumerate(matches):
                match.status = Match.STATUS_LIVE if index < 2 else Match.STATUS_FINISHED
                match.home_score = (index + 1) % 4
                match.away_score = index % 3
                match.save(update_fields=["status", "home_score", "away_score"])

            for user_index, user in enumerate(test_users):
                for match_index, match in enumerate(matches):
                    Prediction.objects.update_or_create(
                        participant=user,
                        match=match,
                        defaults={
                            "predicted_home_score": (user_index + match_index) % 4,
                            "predicted_away_score": match_index % 3,
                        },
                    )

            self.stdout.write(
                self.style.WARNING(
                    "Escenario en vivo preparado: 2 partidos en juego y 8 finalizados."
                )
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"{total_users} usuarios de carga disponibles: "
                f"carga01@loadtest.local a carga{total_users:02d}@loadtest.local."
            )
        )
        self.stdout.write(f"Contrasena de carga: {password}")
