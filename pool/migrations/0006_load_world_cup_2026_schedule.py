from django.db import migrations

from pool.world_cup_schedule import load_world_cup_schedule


def add_world_cup_schedule(apps, schema_editor):
    Team = apps.get_model("pool", "Team")
    Match = apps.get_model("pool", "Match")
    load_world_cup_schedule(Team, Match)


class Migration(migrations.Migration):

    dependencies = [
        ("pool", "0005_profile_participant_type_profile_payment_receipt"),
    ]

    operations = [
        migrations.RunPython(add_world_cup_schedule, migrations.RunPython.noop),
    ]
