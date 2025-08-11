from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("materiel", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="materiel",
            name="risque_panne",
            field=models.FloatField(null=True, blank=True),
        ),
        migrations.AddField(
            model_name="materiel",
            name="date_prochaine_maintenance",
            field=models.DateField(null=True, blank=True),
        ),
    ]