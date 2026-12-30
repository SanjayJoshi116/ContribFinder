from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("feedback", "0008_dismissed_saved_at"),
    ]

    operations = [
        migrations.AddField(
            model_name="recommendationfeedback",
            name="issue_contribution_type",
            field=models.CharField(blank=True, default="", max_length=20),
        ),
        migrations.AddField(
            model_name="recommendationfeedback",
            name="issue_difficulty",
            field=models.CharField(blank=True, default="", max_length=20),
        ),
        migrations.AddField(
            model_name="recommendationfeedback",
            name="signal_scores",
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
