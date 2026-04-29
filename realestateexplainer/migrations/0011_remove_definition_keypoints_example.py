# Generated migration for removing key_points and example fields

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('realestateexplainer', '0010_remove_definition_title'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='definition',
            name='example',
        ),
        migrations.RemoveField(
            model_name='definition',
            name='key_points',
        ),
        migrations.AlterField(
            model_name='definition',
            name='definition',
            field=models.TextField(help_text='Use - for bullet points, /b text /b for bold, [text] for italic'),
        ),
    ]
