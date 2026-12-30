from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("recommendations", "0010_search_incomplete"),
    ]

    operations = [
        migrations.AddField(
            model_name="keywordsearchresult",
            name="issue_ids",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
