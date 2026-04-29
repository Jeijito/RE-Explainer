# Generated migration to remove badge_color from Definition model

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('realestateexplainer', '0008_definition_view_count'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='definition',
            name='badge_color',
        ),
    ]
