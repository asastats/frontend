"""Add the `staking` kind: a pool or farm the Staking line misses (request #25)."""

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("assetfeedback", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="assetfeedback",
            name="kind",
            field=models.CharField(
                choices=[
                    ("market", "Where it can be sold"),
                    ("about", "What this asset is"),
                    ("no_market", "I know of no market for it"),
                    ("staking", "Where it can be staked or farmed"),
                    ("other", "Other"),
                ],
                max_length=16,
            ),
        ),
    ]
