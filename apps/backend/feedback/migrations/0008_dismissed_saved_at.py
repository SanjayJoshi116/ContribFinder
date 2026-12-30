import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("feedback", "0007_saved_match"),
    ]

    operations = [
        migrations.AddField(
            model_name="dismissedrepository",
            name="saved_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="savedrepository",
            name="saved_at",
            field=models.DateTimeField(default=django.utils.timezone.now),
        ),
    ]
