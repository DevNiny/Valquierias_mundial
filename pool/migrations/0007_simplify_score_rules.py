from django.db import migrations, models
from django.utils import timezone


def apply_three_level_scoring(apps, schema_editor):
    ScoreRule = apps.get_model("pool", "ScoreRule")
    Prediction = apps.get_model("pool", "Prediction")

    ScoreRule.objects.update(
        exact_score_points=4,
        outcome_points=2,
        participation_points=1,
    )

    predictions = Prediction.objects.filter(
        match__status="finished",
        match__home_score__isnull=False,
        match__away_score__isnull=False,
    ).select_related("match")

    calculated_at = timezone.now()
    for prediction in predictions:
        match = prediction.match
        predicted_difference = prediction.predicted_home_score - prediction.predicted_away_score
        actual_difference = match.home_score - match.away_score
        same_outcome = (
            (predicted_difference > 0 and actual_difference > 0)
            or (predicted_difference < 0 and actual_difference < 0)
            or (predicted_difference == 0 and actual_difference == 0)
        )

        points = 1
        if (
            prediction.predicted_home_score == match.home_score
            and prediction.predicted_away_score == match.away_score
        ):
            points = 4
        elif same_outcome:
            points = 2

        prediction.points = points
        prediction.calculated_at = calculated_at
        prediction.save(update_fields=["points", "calculated_at"])


class Migration(migrations.Migration):

    dependencies = [
        ("pool", "0006_load_world_cup_2026_schedule"),
    ]

    operations = [
        migrations.RunPython(apply_three_level_scoring, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="scorerule",
            name="exact_score_points",
            field=models.PositiveSmallIntegerField(default=4),
        ),
        migrations.AlterField(
            model_name="scorerule",
            name="outcome_points",
            field=models.PositiveSmallIntegerField(default=2),
        ),
        migrations.RemoveField(
            model_name="scorerule",
            name="goal_difference_points",
        ),
    ]
