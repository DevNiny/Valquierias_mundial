from django.conf import settings
from django.core.cache import cache
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.utils import timezone


class Profile(models.Model):
    PARTICIPANT_PLAYER = "player"
    PARTICIPANT_GUEST = "guest"
    PARTICIPANT_TYPE_CHOICES = [
        (PARTICIPANT_PLAYER, "Jugadora de Valquirias FC"),
        (PARTICIPANT_GUEST, "Invitada o conocida de una jugadora"),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    display_name = models.CharField(max_length=80)
    phone_number = models.CharField(max_length=20, blank=True)
    participant_type = models.CharField(
        max_length=12,
        choices=PARTICIPANT_TYPE_CHOICES,
        default=PARTICIPANT_GUEST,
    )
    payment_receipt = models.FileField(
        upload_to="payment_receipts/",
        blank=True,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "pdf"])],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_name"]

    def __str__(self):
        return self.display_name


class Team(models.Model):
    name = models.CharField(max_length=80, unique=True)
    short_name = models.CharField(max_length=20, blank=True)
    flag_emoji = models.CharField(max_length=8, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.short_name or self.name


class Match(models.Model):
    STATUS_SCHEDULED = "scheduled"
    STATUS_LIVE = "live"
    STATUS_FINISHED = "finished"

    STAGE_CHOICES = [
        ("group", "Fase de grupos"),
        ("round_32", "Dieciseisavos"),
        ("round_16", "Octavos"),
        ("quarter", "Cuartos"),
        ("semi", "Semifinal"),
        ("third", "Tercer puesto"),
        ("final", "Final"),
    ]
    STATUS_CHOICES = [
        (STATUS_SCHEDULED, "Programado"),
        (STATUS_LIVE, "En juego"),
        (STATUS_FINISHED, "Finalizado"),
    ]

    home_team = models.ForeignKey(Team, related_name="home_matches", on_delete=models.CASCADE)
    away_team = models.ForeignKey(Team, related_name="away_matches", on_delete=models.CASCADE)
    starts_at = models.DateTimeField()
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_SCHEDULED)
    stage = models.CharField(max_length=20, choices=STAGE_CHOICES, default="group")
    venue = models.CharField(max_length=120, blank=True)
    home_score = models.PositiveSmallIntegerField(null=True, blank=True)
    away_score = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["starts_at", "home_team__name"]

    def __str__(self):
        return f"{self.home_team} vs {self.away_team}"

    @property
    def has_started(self):
        return self.status in {self.STATUS_LIVE, self.STATUS_FINISHED} or timezone.now() >= self.starts_at

    @property
    def is_live(self):
        return self.status == self.STATUS_LIVE

    @property
    def is_finished(self):
        return self.status == self.STATUS_FINISHED

    @property
    def has_score(self):
        return self.home_score is not None and self.away_score is not None

    @property
    def has_result(self):
        return self.is_finished and self.has_score


class ScoreRule(models.Model):
    CACHE_KEY = "pool.active_score_rule"
    CACHE_TIMEOUT = 300

    exact_score_points = models.PositiveSmallIntegerField(default=5)
    outcome_points = models.PositiveSmallIntegerField(default=3)
    goal_difference_points = models.PositiveSmallIntegerField(default=2)
    participation_points = models.PositiveSmallIntegerField(default=1)
    active = models.BooleanField(default=True)

    def __str__(self):
        return "Reglas activas" if self.active else "Reglas inactivas"

    @classmethod
    def current(cls):
        cached_rule = cache.get(cls.CACHE_KEY)
        if cached_rule is not None:
            return cached_rule

        rule, _ = cls.objects.get_or_create(active=True)
        cache.set(cls.CACHE_KEY, rule, cls.CACHE_TIMEOUT)
        return rule


class Prediction(models.Model):
    participant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="predictions",
        on_delete=models.CASCADE,
    )
    match = models.ForeignKey(Match, related_name="predictions", on_delete=models.CASCADE)
    predicted_home_score = models.PositiveSmallIntegerField()
    predicted_away_score = models.PositiveSmallIntegerField()
    points = models.PositiveSmallIntegerField(default=0)
    calculated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["participant", "match"],
                name="unique_prediction_per_match",
            )
        ]
        ordering = ["match__starts_at"]

    def __str__(self):
        return f"{self.participant.username}: {self.match}"

    def points_for_score(self, home_score, away_score, rule=None):
        rule = rule or ScoreRule.current()
        if home_score is None or away_score is None:
            return 0

        points = rule.participation_points

        exact_score = (
            self.predicted_home_score == home_score
            and self.predicted_away_score == away_score
        )
        predicted_diff = self.predicted_home_score - self.predicted_away_score
        real_diff = home_score - away_score
        same_outcome = (
            (predicted_diff > 0 and real_diff > 0)
            or (predicted_diff < 0 and real_diff < 0)
            or (predicted_diff == 0 and real_diff == 0)
        )

        if exact_score:
            points = rule.exact_score_points
        elif same_outcome:
            points = rule.outcome_points
            if predicted_diff == real_diff:
                points += rule.goal_difference_points
        elif predicted_diff == real_diff:
            points = rule.goal_difference_points

        return points

    def calculate_points(self, save=True, rule=None):
        if not self.match.has_result:
            return self.points

        points = self.points_for_score(self.match.home_score, self.match.away_score, rule=rule)
        self.points = points
        self.calculated_at = timezone.now()
        if save:
            self.save(update_fields=["points", "calculated_at"])
        return points


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(
            user=instance,
            display_name=instance.get_full_name() or instance.username,
        )

@receiver([post_save, post_delete], sender=ScoreRule)
def clear_score_rule_cache(sender, **kwargs):
    cache.delete(ScoreRule.CACHE_KEY)
