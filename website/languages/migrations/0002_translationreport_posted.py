from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("languages", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name="translationreport",
            name="posted",
            field=models.BooleanField(default=False),
        ),
    ]
