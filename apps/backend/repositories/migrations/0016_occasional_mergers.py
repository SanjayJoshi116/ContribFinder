from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("repositories", "0015_issue_pull_requests"),
    ]

    operations = [
        migrations.AddField(
            model_name="repositorysnapshot",
            name="occasional_mergers_90d",
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
    ]
