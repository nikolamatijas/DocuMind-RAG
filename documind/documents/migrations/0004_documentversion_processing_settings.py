from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("documents", "0003_chunk"),
    ]

    operations = [
        migrations.AddField(
            model_name="documentversion",
            name="processing_settings",
            # Only for versions that exist already: empty settings never match the current ones,
            # so these versions are processed again.
            field=models.JSONField(default=dict),
            preserve_default=False,
        ),
    ]
