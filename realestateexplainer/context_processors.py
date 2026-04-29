from django.db.models import Sum
from .models import Container


def popular_containers(request):
    """Add most-viewed containers to context for menu display"""
    try:
        popular = Container.objects.filter(
            parent__isnull=False,
            definitions__isnull=False
        ).annotate(
            total_views=Sum('definitions__view_count')
        ).filter(total_views__gt=0).order_by('-total_views')[:5]
    except:
        popular = []
    
    return {'popular_containers': popular}
