from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0007_application_is_accepted"),
        ("core", "0007_application_status"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="application",
            name="is_accepted",
        ),
    ]