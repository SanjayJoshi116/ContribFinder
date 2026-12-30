from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("feedback", "0006_list_change_index"),
    ]

    operations = [
        migrations.AddField(
            model_name="savedrepository",
            name="match_label",
            field=models.CharField(
                blank=True,
                choices=[("strong", "Strong"), ("good", "Good"), ("partial", "Partial")],
                default="",
                max_length=10,
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="savedrepository",
            name="match_reasons",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="savedrepository",
            name="matched_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
