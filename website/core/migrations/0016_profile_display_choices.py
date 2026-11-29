from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0015_holdings"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="display_choices",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
