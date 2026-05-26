from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from pool.models import Match, Prediction, ScoreRule, Team
from pool.world_cup_schedule import load_world_cup_schedule


DEMO_FIRST_NAMES = [
    "Sara",
    "Lina",
    "Cami",
    "Diana",
    "Laura",
    "Paula",
    "Sofia",
    "Valentina",
    "Juliana",
    "Daniela",
    "Melissa",
    "Andrea",
    "Natalia",
    "Manuela",
    "Luisa",
    "Carolina",
    "Isabella",
    "Mariana",
    "Tatiana",
    "Alejandra",
]


class Command(BaseCommand):
    help = "Carga datos de prueba para Polla Valquirias 2026."

    def handle(self, *args, **options):
        rule, _ = ScoreRule.objects.get_or_create(active=True)
        rule.participation_points = 1
        rule.outcome_points = 2
        rule.exact_score_points = 4
        rule.save(update_fields=["participation_points", "outcome_points", "exact_score_points"])

        schedule = load_world_cup_schedule(Team, Match)
        matches = schedule["matches"]

        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={"is_staff": True, "is_superuser": True},
        )
        admin.email = "admin@valquiriasfc.com"
        admin.first_name = "Admin"
        admin.last_name = "Valquirias"
        admin.is_staff = True
        admin.is_superuser = True
        if created:
            admin.set_password("admin12345")
        admin.save()

        for participant_index, first_name in enumerate(DEMO_FIRST_NAMES, start=1):
            username = f"participante{participant_index:02d}"
            email = f"{username}@valquiriasfc.com"
            phone_number = f"+57310{participant_index:07d}"
            participant_type = "player" if participant_index <= 18 else "guest"
            user, created = User.objects.get_or_create(username=username)
            user.email = email
            user.first_name = first_name
            user.last_name = "Prueba"
            if created:
                user.set_password("valquiria123")
            user.save()
            display_name = f"{first_name} {user.last_name}"
            user.profile.display_name = display_name
            user.profile.phone_number = phone_number
            user.profile.participant_type = participant_type
            user.profile.save()

            for index, match in enumerate(matches[:4]):
                prediction, _ = Prediction.objects.update_or_create(
                    participant=user,
                    match=match,
                    defaults={
                        "predicted_home_score": (index + participant_index) % 3,
                        "predicted_away_score": index % 2,
                    },
                )
                prediction.calculate_points()

        self.stdout.write(self.style.SUCCESS("Datos de prueba cargados."))
        self.stdout.write("Admin app: admin@valquiriasfc.com / admin12345")
        self.stdout.write("Admin Django: admin / admin12345")
        self.stdout.write("Participantes: participante01@valquiriasfc.com a participante20@valquiriasfc.com")
        self.stdout.write("Contrasena de participantes: valquiria123")
