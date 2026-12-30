from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("feedback", "0009_event_context"),
    ]

    operations = [
        migrations.AddField(
            model_name="savedrepository",
            name="issue_ids",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
