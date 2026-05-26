from datetime import timedelta

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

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

        self.assertEqual(prediction.points_for_score(self.match.home_score, self.match.away_score), 5)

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
        self.assertEqual(response.json()["ranking"][0]["live_points"], 5)
        self.assertEqual(len(response.json()["live_matches"]), 1)

    def test_live_ranking_payload_is_cached_briefly(self):
        Prediction.objects.create(
            participant=self.user,
            match=self.match,
            predicted_home_score=1,
            predicted_away_score=0,
        )
        self.client.force_login(self.user)
        first_response = self.client.get(reverse("ranking_live_data"))
        self.match.home_score = 2
        self.match.save(update_fields=["home_score"])

        cached_response = self.client.get(reverse("ranking_live_data"))

        self.assertEqual(first_response.json()["live_matches"][0]["score"], "1 - 0")
        self.assertEqual(cached_response.json()["live_matches"][0]["score"], "1 - 0")

    def test_active_score_rule_is_loaded_once_from_database(self):
        ScoreRule.objects.create(active=True)
        cache.clear()

        with self.assertNumQueries(1):
            ScoreRule.current()
        with self.assertNumQueries(0):
            ScoreRule.current()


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
        self.assertEqual(finished_rows[0]["points"], 5)
        self.assertTrue(finished_rows[0]["show_points"])


class PrizePageTests(TestCase):
    def test_landing_links_to_public_prizes_page(self):
        landing_response = self.client.get(reverse("landing"))
        prizes_response = self.client.get(reverse("prizes"))

        self.assertContains(landing_response, reverse("prizes"))
        self.assertEqual(prizes_response.status_code, 200)
        self.assertContains(prizes_response, "$1.000.000")
        self.assertContains(prizes_response, "4 entrenamientos gratis")
        self.assertContains(prizes_response, "puedes transferirle este premio")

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
