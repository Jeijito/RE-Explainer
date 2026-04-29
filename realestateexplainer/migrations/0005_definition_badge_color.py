# Generated migration for adding badge_color to Definition

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('realestateexplainer', '0004_alter_container_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='definition',
            name='badge_color',
            field=models.CharField(
                choices=[
                    ('primary', 'Blue'),
                    ('secondary', 'Gray'),
                    ('success', 'Green'),
                    ('danger', 'Red'),
                    ('warning', 'Yellow'),
                    ('info', 'Cyan'),
                    ('light', 'Light'),
                    ('dark', 'Dark'),
                    ('pink', 'Pink'),
                    ('indigo', 'Indigo'),
                    ('purple', 'Purple'),
                    ('orange', 'Orange'),
                    ('lime', 'Lime'),
                    ('teal', 'Teal'),
                    ('cyan', 'Cyan Light'),
                    ('navy', 'Navy'),
                    ('maroon', 'Maroon'),
                    ('olive', 'Olive'),
                    ('brown', 'Brown'),
                    ('rose', 'Rose'),
                ],
                default='primary',
                help_text='Color badge for this definition (must be unique)',
                max_length=20,
            ),
        ),
    ]
