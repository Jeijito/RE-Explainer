from django.db import migrations


def backfill(apps, schema_editor):
    """Link existing ViewedTopic/BookmarkedTopic rows to their Container by slug.

    Non-destructive: only fills the new nullable column. Rows that do not match
    a container (search-activity rows, definition bookmarks) stay NULL.
    """
    Container = apps.get_model('realestateexplainer', 'Container')
    slug_to_id = dict(Container.objects.values_list('slug', 'id'))
    for model_name in ('ViewedTopic', 'BookmarkedTopic'):
        Model = apps.get_model('realestateexplainer', model_name)
        for slug, cid in slug_to_id.items():
            Model.objects.filter(topic_slug=slug, container__isnull=True).update(container_id=cid)


class Migration(migrations.Migration):

    dependencies = [
        ('realestateexplainer', '0019_progress_container_fk'),
    ]

    operations = [
        migrations.RunPython(backfill, migrations.RunPython.noop),
    ]
