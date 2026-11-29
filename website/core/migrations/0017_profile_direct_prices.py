from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0016_profile_display_choices"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="direct_prices",
            field=models.BooleanField(default=False),
        ),
    ]
