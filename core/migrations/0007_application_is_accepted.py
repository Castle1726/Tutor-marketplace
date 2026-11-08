from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0006_application_comment"),
    ]

    operations = [
        migrations.AddField(
            model_name="application",
            name="is_accepted",
            field=models.BooleanField(default=False),
        ),
    ]