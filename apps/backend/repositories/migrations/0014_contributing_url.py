from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("repositories", "0013_merged_pr_files"),
    ]

    operations = [
        migrations.AddField(
            model_name="repository",
            name="contributing_url",
            field=models.URLField(blank=True, max_length=500),
        ),
    ]
