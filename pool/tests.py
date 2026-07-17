from datetime import timedelta
import shutil
import tempfile

from django.contrib import admin
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .admin import MatchAdmin
from .models import Match, Prediction, ScoreRule, Team


class LiveRankingTests(TestCase):
    def setUp(self):
        cache.clear()
        self.home, _ = Team.objects.get_or_create(name="Colombia", defaults={"short_name": "COL"})
        self.away, _ = Team.objects.get_or_create(name="Brasil", defaults={"short_name": "BRA"})
        self.match = Match.objects.create(
            home_team=self.home,
            away_team=self.away,
            starts_at=timezone.now() - timedelta(minutes=30),
            status=Match.STATUS_LIVE,
            home_score=1,
            away_score=0,
        )
        self.user = User.objects.create_user(
            username="sara@valquiriasfc.com",
            email="sara@valquiriasfc.com",
            password="valquiria123",
        )
        self.user.profile.display_name = "Sara Valquiria"
        self.user.profile.save()

    def test_live_prediction_points_are_calculated_from_current_score(self):
        prediction = Prediction.objects.create(
            participant=self.user,
            match=self.match,
            predicted_home_score=1,
            predicted_away_score=0,
        )

        self.assertEqual(prediction.points_for_score(self.match.home_score, self.match.away_score), 4)

    def test_live_ranking_json_includes_live_match(self):
        Prediction.objects.create(
            participant=self.user,
            match=self.match,
            predicted_home_score=1,
            predicted_away_score=0,
        )
        self.client.force_login(self.user)

        response = self.client.get(reverse("ranking_live_data"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["ranking"][0]["live_points"], 4)
        self.assertEqual(len(response.json()["live_matches"]), 1)

    def test_admin_score_change_invalidates_live_payload_and_updates_points_and_tone(self):
        Prediction.objects.create(
            participant=self.user,
            match=self.match,
            predicted_home_score=1,
            predicted_away_score=0,
        )
        self.client.force_login(self.user)
        first_response = self.client.get(reverse("ranking_live_data"))
        first_cell = first_response.json()["ranking"][0]["live_cells"][0]

        self.match.home_score = 1
        self.match.away_score = 1
        self.match.save(update_fields=["home_score", "away_score"])
        refreshed_response = self.client.get(reverse("ranking_live_data"))
        refreshed_row = refreshed_response.json()["ranking"][0]
        refreshed_cell = refreshed_row["live_cells"][0]

        self.assertEqual(first_cell["tone"], "exact")
        self.assertEqual(first_response.json()["ranking"][0]["live_points"], 4)
        self.assertEqual(refreshed_response.json()["live_matches"][0]["score"], "1 - 1")
        self.assertEqual(refreshed_cell["tone"], "participation")
        self.assertEqual(refreshed_row["live_points"], 1)

    def test_live_ranking_assigns_color_tone_for_each_scoring_rule(self):
        self.match.home_score = 2
        self.match.away_score = 1
        self.match.save(update_fields=["home_score", "away_score"])
        participants = [self.user]
        for index in range(1, 5):
            participants.append(
                User.objects.create_user(
                    username=f"tono{index}@valquiriasfc.com",
                    email=f"tono{index}@valquiriasfc.com",
                    password="valquiria123",
                )
            )
        predictions = [(2, 1), (3, 2), (4, 1), (0, 2)]
        for participant, score in zip(participants, predictions):
            Prediction.objects.create(
                participant=participant,
                match=self.match,
                predicted_home_score=score[0],
                predicted_away_score=score[1],
            )
        self.client.force_login(self.user)

        response = self.client.get(reverse("ranking_live_data"))
        rows = {row["id"]: row for row in response.json()["ranking"]}
        cells = {
            participant.id: rows[participant.id]["live_cells"][0]
            for participant in participants
        }

        self.assertEqual((cells[participants[0].id]["tone"], cells[participants[0].id]["points"]), ("exact", 4))
        self.assertEqual((cells[participants[1].id]["tone"], cells[participants[1].id]["points"]), ("outcome", 2))
        self.assertEqual((cells[participants[2].id]["tone"], cells[participants[2].id]["points"]), ("outcome", 2))
        self.assertEqual((cells[participants[3].id]["tone"], cells[participants[3].id]["points"]), ("participation", 1))
        self.assertEqual((cells[participants[4].id]["tone"], cells[participants[4].id]["points"]), ("muted", 0))

        html_response = self.client.get(reverse("ranking"))
        self.assertContains(html_response, "legend-exact")
        self.assertContains(html_response, "legend-outcome")
        self.assertNotContains(html_response, "legend-difference")

    def test_live_prediction_without_score_receives_participation_point(self):
        prediction = Prediction.objects.create(
            participant=self.user,
            match=self.match,
            predicted_home_score=2,
            predicted_away_score=0,
        )
        self.match.home_score = None
        self.match.away_score = None
        self.match.save(update_fields=["home_score", "away_score"])
        self.client.force_login(self.user)

        response = self.client.get(reverse("ranking_live_data"))
        cell = response.json()["ranking"][0]["live_cells"][0]

        self.assertEqual(prediction.points_for_score(None, None), 1)
        self.assertEqual((cell["tone"], cell["points"]), ("participation", 1))

    def test_rules_page_exposes_only_three_fixed_rules(self):
        response = self.client.get(reverse("rules"))

        self.assertContains(response, "Participar con un pronostico")
        self.assertContains(response, "Acertar ganador o empate")
        self.assertContains(response, "Acertar el marcador exacto")
        self.assertNotContains(response, "Diferencia de goles")

    def test_active_score_rule_is_loaded_once_from_database(self):
        rule = ScoreRule.objects.create(active=True)
        cache.clear()

        with self.assertNumQueries(1):
            current_rule = ScoreRule.current()
        with self.assertNumQueries(0):
            ScoreRule.current()

        self.assertEqual(
            (current_rule.participation_points, current_rule.outcome_points, current_rule.exact_score_points),
            (1, 2, 4),
        )
        self.assertEqual(rule.pk, current_rule.pk)


class MatchListTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="partidos@valquiriasfc.com",
            email="partidos@valquiriasfc.com",
            password="valquiria123",
        )
        self.home = Team.objects.create(name="Local Match List")
        self.away = Team.objects.create(name="Visitante Match List")
        self.live_match = Match.objects.create(
            home_team=self.home,
            away_team=self.away,
            starts_at=timezone.now(),
            status=Match.STATUS_LIVE,
        )
        self.scheduled_match = Match.objects.create(
            home_team=self.away,
            away_team=self.home,
            starts_at=timezone.now() + timedelta(days=1),
            status=Match.STATUS_SCHEDULED,
        )
        self.finished_match = Match.objects.create(
            home_team=self.home,
            away_team=self.away,
            starts_at=timezone.now() - timedelta(days=1),
            status=Match.STATUS_FINISHED,
            home_score=2,
            away_score=1,
        )
        Prediction.objects.create(
            participant=self.user,
            match=self.scheduled_match,
            predicted_home_score=1,
            predicted_away_score=0,
        )
        self.client.force_login(self.user)

    def test_matches_are_grouped_live_scheduled_and_finished(self):
        response = self.client.get(reverse("matches"))

        sections = response.context["match_sections"]
        self.assertEqual([section["title"] for section in sections], ["En juego", "Programados", "Finalizados"])
        self.assertIn(self.live_match, sections[0]["matches"])
        self.assertIn(self.scheduled_match, sections[1]["matches"])
        self.assertIn(self.finished_match, sections[2]["matches"])

    def test_prediction_filters_split_pending_and_predicted_matches(self):
        predicted_response = self.client.get(reverse("matches"), {"pronostico": "predicted"})
        pending_response = self.client.get(reverse("matches"), {"pronostico": "pending"})

        predicted_matches = [
            match
            for section in predicted_response.context["match_sections"]
            for match in section["matches"]
        ]
        pending_matches = [
            match
            for section in pending_response.context["match_sections"]
            for match in section["matches"]
        ]

        self.assertEqual(predicted_matches, [self.scheduled_match])
        self.assertNotIn(self.scheduled_match, pending_matches)
        self.assertIn(self.live_match, pending_matches)


class ParticipantPredictionDetailTests(TestCase):
    def setUp(self):
        cache.clear()
        self.participant = User.objects.create_user(
            username="carolina@valquiriasfc.com",
            email="carolina@valquiriasfc.com",
            password="valquiria123",
            first_name="Carolina",
            last_name="Prueba",
        )
        self.participant.profile.display_name = "Carolina Prueba"
        self.participant.profile.save()
        self.viewer = User.objects.create_user(
            username="viewer@valquiriasfc.com",
            email="viewer@valquiriasfc.com",
            password="valquiria123",
        )
        self.home = Team.objects.create(name="Detalle Local")
        self.away = Team.objects.create(name="Detalle Visitante")
        self.upcoming_with_prediction = Match.objects.create(
            home_team=self.home,
            away_team=self.away,
            starts_at=timezone.now() + timedelta(hours=1),
            status=Match.STATUS_SCHEDULED,
        )
        self.upcoming_without_prediction = Match.objects.create(
            home_team=self.away,
            away_team=self.home,
            starts_at=timezone.now() + timedelta(hours=2),
            status=Match.STATUS_SCHEDULED,
        )
        self.live_match = Match.objects.create(
            home_team=self.home,
            away_team=self.away,
            starts_at=timezone.now() - timedelta(minutes=20),
            status=Match.STATUS_LIVE,
            home_score=1,
            away_score=1,
        )
        self.finished_match = Match.objects.create(
            home_team=self.away,
            away_team=self.home,
            starts_at=timezone.now() - timedelta(days=1),
            status=Match.STATUS_FINISHED,
            home_score=2,
            away_score=0,
        )
        Prediction.objects.create(
            participant=self.participant,
            match=self.upcoming_with_prediction,
            predicted_home_score=1,
            predicted_away_score=0,
        )
        Prediction.objects.create(
            participant=self.participant,
            match=self.live_match,
            predicted_home_score=1,
            predicted_away_score=1,
        )
        self.finished_prediction = Prediction.objects.create(
            participant=self.participant,
            match=self.finished_match,
            predicted_home_score=2,
            predicted_away_score=0,
        )
        self.client.force_login(self.viewer)

    def test_plain_ranking_name_links_to_participant_detail(self):
        response = self.client.get(reverse("ranking"))

        self.assertContains(response, reverse("participant_predictions", args=[self.participant.id]))

    def test_participant_detail_groups_predictions_and_finished_points(self):
        response = self.client.get(
            reverse("participant_predictions", args=[self.participant.id])
        )

        sections = {section["tone"]: section["rows"] for section in response.context["participant_sections"]}
        upcoming_rows = sections["upcoming"]
        live_rows = sections["live"]
        finished_rows = sections["finished"]
        upcoming_by_id = {row["match"].id: row for row in upcoming_rows}

        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(upcoming_by_id[self.upcoming_with_prediction.id]["prediction"])
        self.assertIsNone(upcoming_by_id[self.upcoming_without_prediction.id]["prediction"])
        self.assertEqual(live_rows[0]["match"], self.live_match)
        self.assertFalse(live_rows[0]["show_points"])
        self.assertEqual(finished_rows[0]["points"], 4)
        self.assertTrue(finished_rows[0]["show_points"])


class PrizePageTests(TestCase):
    def test_landing_links_to_public_prizes_page(self):
        landing_response = self.client.get(reverse("landing"))
        prizes_response = self.client.get(reverse("prizes"))

        self.assertContains(landing_response, reverse("prizes"))
        self.assertEqual(prizes_response.status_code, 200)
        self.assertContains(prizes_response, "$1.000.000")
        self.assertContains(prizes_response, "$50.000")
        self.assertContains(prizes_response, "$25.000")
        self.assertNotContains(prizes_response, "entrenamientos")
        self.assertNotContains(prizes_response, "puedes transferirle este premio")

    def test_authenticated_prizes_show_provisional_ranking_positions(self):
        user = User.objects.create_user(
            username="lider@valquiriasfc.com",
            email="lider@valquiriasfc.com",
            password="valquiria123",
        )
        user.profile.display_name = "Lina Lider"
        user.profile.save()
        self.client.force_login(user)

        response = self.client.get(reverse("prizes"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Posici&oacute;n actual")
        self.assertContains(response, "Lina Lider")
        self.assertContains(response, "Los premios se asignan con el ranking final")

    def test_authenticated_prizes_split_award_between_tied_participants(self):
        cache.clear()
        home = Team.objects.create(name="Premios Local")
        away = Team.objects.create(name="Premios Visitante")
        match = Match.objects.create(
            home_team=home,
            away_team=away,
            starts_at=timezone.now() - timedelta(days=1),
            status=Match.STATUS_FINISHED,
            home_score=1,
            away_score=0,
        )
        participant_data = [
            ("Ana Alta", "ana@valquiriasfc.com", (1, 0)),
            ("Ava Alta", "ava@valquiriasfc.com", (1, 0)),
            ("Bea Media", "bea@valquiriasfc.com", (2, 0)),
            ("Cami Baja", "cami@valquiriasfc.com", (0, 0)),
            ("Clara Baja", "clara@valquiriasfc.com", (0, 0)),
        ]
        participants = []
        for display_name, email, score in participant_data:
            participant = User.objects.create_user(
                username=email,
                email=email,
                password="valquiria123",
            )
            participant.profile.display_name = display_name
            participant.profile.save()
            Prediction.objects.create(
                participant=participant,
                match=match,
                predicted_home_score=score[0],
                predicted_away_score=score[1],
            )
            participants.append(participant)
        self.client.force_login(participants[0])

        response = self.client.get(reverse("prizes"))

        prizes = response.context["prizes"]
        self.assertEqual([leader["name"] for leader in prizes[0]["leaders"]], ["Ana Alta", "Ava Alta"])
        self.assertEqual(prizes[0]["tie_count"], 2)
        self.assertEqual(prizes[0]["split_award"], "$500.000")
        self.assertEqual([leader["name"] for leader in prizes[1]["leaders"]], ["Bea Media"])
        self.assertEqual(prizes[1]["split_award"], "$200.000")
        self.assertEqual([leader["name"] for leader in prizes[2]["leaders"]], ["Cami Baja", "Clara Baja"])
        self.assertEqual(prizes[2]["tie_count"], 2)
        self.assertEqual(prizes[2]["split_award"], "$50.000")
        self.assertContains(response, "Premio por persona: $500.000")
        self.assertContains(response, "Premio por persona: $50.000")


class AccountFlowTests(TestCase):
    def setUp(self):
        self.media_root = tempfile.mkdtemp()
        self.media_override = override_settings(MEDIA_ROOT=self.media_root)
        self.media_override.enable()

    def tearDown(self):
        self.media_override.disable()
        shutil.rmtree(self.media_root, ignore_errors=True)

    def test_registration_collects_payment_and_authenticates_participant(self):
        response = self.client.post(
            reverse("register"),
            {
                "first_name": "Laura",
                "last_name": "Valquiria",
                "email": "laura@valquiriasfc.com",
                "phone_number": "+57 300 123 4567",
                "password1": "RegistroSeguro2026!",
                "password2": "RegistroSeguro2026!",
                "payment_receipt": SimpleUploadedFile(
                    "comprobante.png", b"pago", content_type="image/png"
                ),
            },
        )

        user = User.objects.get(email="laura@valquiriasfc.com")
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(user.profile.display_name, "Laura Valquiria")
        self.assertEqual(user.profile.phone_number, "+573001234567")
        self.assertTrue(user.profile.payment_receipt.name.startswith("payment_receipts/"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_registration_does_not_show_participant_type(self):
        response = self.client.get(reverse("register"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Tipo de participante")

    def test_login_uses_email_and_password(self):
        User.objects.create_user(
            username="login@valquiriasfc.com",
            email="login@valquiriasfc.com",
            password="IngresoSeguro2026!",
        )

        response = self.client.post(
            reverse("login"),
            {"username": "login@valquiriasfc.com", "password": "IngresoSeguro2026!"},
        )

        self.assertRedirects(response, reverse("dashboard"))


class PredictionAndAdminFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="pronostico@valquiriasfc.com",
            email="pronostico@valquiriasfc.com",
            password="Pronostico2026!",
        )
        self.home = Team.objects.create(name="Local Flujo")
        self.away = Team.objects.create(name="Visitante Flujo")
        self.match = Match.objects.create(
            home_team=self.home,
            away_team=self.away,
            starts_at=timezone.now() + timedelta(hours=1),
            status=Match.STATUS_SCHEDULED,
        )
        self.client.force_login(self.user)

    def test_prediction_is_created_then_blocked_once_match_is_live(self):
        self.client.post(
            reverse("predict_match", args=[self.match.id]),
            {"predicted_home_score": 2, "predicted_away_score": 1},
        )
        prediction = Prediction.objects.get(participant=self.user, match=self.match)
        self.assertEqual((prediction.predicted_home_score, prediction.predicted_away_score), (2, 1))

        self.match.status = Match.STATUS_LIVE
        self.match.save(update_fields=["status"])
        self.client.post(
            reverse("predict_match", args=[self.match.id]),
            {"predicted_home_score": 0, "predicted_away_score": 0},
        )
        prediction.refresh_from_db()
        self.assertEqual((prediction.predicted_home_score, prediction.predicted_away_score), (2, 1))

    def test_admin_final_result_saves_official_points_with_new_rules(self):
        prediction = Prediction.objects.create(
            participant=self.user,
            match=self.match,
            predicted_home_score=3,
            predicted_away_score=1,
        )
        self.match.status = Match.STATUS_FINISHED
        self.match.home_score = 2
        self.match.away_score = 1

        MatchAdmin(Match, admin.site).save_model(None, self.match, None, True)
        prediction.refresh_from_db()

        self.assertEqual(prediction.points, 2)
        self.assertIsNotNone(prediction.calculated_at)

    def test_match_admin_displays_full_team_names(self):
        self.home.short_name = "LOC"
        self.home.save(update_fields=["short_name"])
        self.away.short_name = "VIS"
        self.away.save(update_fields=["short_name"])
        match_admin = MatchAdmin(Match, admin.site)

        home_field = match_admin.formfield_for_foreignkey(
            Match._meta.get_field("home_team"),
            request=None,
        )
        away_field = match_admin.formfield_for_foreignkey(
            Match._meta.get_field("away_team"),
            request=None,
        )

        self.assertEqual(match_admin.home_team_name(self.match), "Local Flujo")
        self.assertEqual(match_admin.away_team_name(self.match), "Visitante Flujo")
        self.assertEqual(home_field.label_from_instance(self.home), "Local Flujo")
        self.assertEqual(away_field.label_from_instance(self.away), "Visitante Flujo")
