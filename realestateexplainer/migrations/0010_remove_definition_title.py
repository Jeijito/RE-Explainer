# Generated migration to remove title field from Definition model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('realestateexplainer', '0009_remove_definition_badge_color'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='definition',
            name='title',
        ),
        migrations.AlterModelOptions(
            name='definition',
            options={'ordering': ['slug']},
        ),
    ]
