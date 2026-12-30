from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("repositories", "0014_contributing_url"),
    ]

    operations = [
        migrations.AddField(
            model_name="repository",
            name="issue_pull_requests",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
