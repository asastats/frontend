from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0023_exportreport_continues"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="jwt_valid_from",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
