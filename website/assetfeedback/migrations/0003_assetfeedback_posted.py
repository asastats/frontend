from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("assetfeedback", "0002_assetfeedback_kind_staking")]

    operations = [
        migrations.AddField(
            model_name="assetfeedback",
            name="posted",
            field=models.BooleanField(default=False),
        ),
    ]
