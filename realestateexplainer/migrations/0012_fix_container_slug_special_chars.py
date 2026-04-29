from django.db import migrations
import re


def fix_slugs(apps, schema_editor):
    """Fix container slugs that contain special characters like commas"""
    Container = apps.get_model('realestateexplainer', 'Container')
    
    for container in Container.objects.all():
        # Check if slug has special characters like other than alphanumeric, hyphen, underscore
        if re.search(r'[^a-zA-Z0-9_\-]', container.slug):
            # Regenerate clean slug from title
            title_slug = re.sub(r'[^a-z0-9\s-]', '', container.title.lower())
            title_slug = re.sub(r'\s+', '-', title_slug.strip())
            title_slug = re.sub(r'-+', '-', title_slug)
            
            # If container has parent, prepend parent slug
            if container.parent:
                new_slug = f"{container.parent.slug}-{title_slug}"
            else:
                new_slug = title_slug
            
            # Ensure uniqueness by appending counter if needed
            base_slug = new_slug
            counter = 1
            
            # Check if new slug already exists in case of conflicts
            while Container.objects.filter(slug=new_slug).exclude(id=container.id).exists():
                new_slug = f"{base_slug}-{counter}"
                counter += 1
            
            # Update slug
            container.slug = new_slug
            container.save(update_fields=['slug'])


class Migration(migrations.Migration):

    dependencies = [
        ('realestateexplainer', '0011_remove_definition_keypoints_example'),
    ]

    operations = [
        migrations.RunPython(fix_slugs, None),
    ]
