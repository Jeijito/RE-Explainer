from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import F, Q
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.utils.text import slugify
from django.utils import timezone
import json
import re
from collections import defaultdict
from urllib.parse import urlparse
from .models import ViewedTopic, BookmarkedTopic, UserProfile, Definition, Container, CountySelection, UnseenDefinition, CountyPolygon
from .forms import UserRegistrationForm, UserLoginForm, UserProfileForm, SearchForm
from .simulation import SIMULATABLE_FEATURES, get_provider

# Color mapping for badges
COLOR_HEX_MAP = {
    'primary': '#0d6efd',
    'secondary': '#6c757d',
    'success': '#198754',
    'danger': '#dc3545',
    'warning': '#ffc107',
    'info': '#0dcaf0',
    'light': '#f8f9fa',
    'dark': '#212529',
    'pink': '#d63384',
    'indigo': '#6610f2',
    'purple': '#6f42c1',
    'orange': '#fd7e14',
    'lime': '#32dd1c',
    'teal': '#20c997',
    'cyan': '#17a2b8',
    'navy': '#001f3f',
    'maroon': '#800000',
    'olive': '#808000',
    'brown': '#a52a2a',
    'rose': '#e91e63',
}

VALID_BADGE_COLORS = {code for code, _ in Container.BADGE_COLOR_CHOICES}


def home(request):
    """Render the home page"""
    from django.db.models import Sum
    
    featured_containers = Container.objects.select_related('parent').filter(
        parent__isnull=False,
        definitions__isnull=False
    ).annotate(
        total_views=Sum('definitions__view_count')
    ).order_by('-total_views')[:3]
    
    for container in featured_containers:
        container.display_color = container.get_display_color()
    
    county_phrases = {
        'Alameda': 'Innovation Meets the Bay',
        'Alpine': "California's Untamed Peak",
        'Amador': 'Gold Country, Timeless Spirit',
        'Butte': 'Where Rivers, Ridges, and Resilience Meet',
        'Calaveras': 'Jump Into Gold Country',
        'Colusa': 'Fields of Plenty, Skies of Peace',
        'Contra Costa': 'Bridges to Opportunity',
        'Del Norte': 'Where the Redwoods Meet the Sea',
        'El Dorado': 'The Gold Rush Lives On',
        'Fresno': "The Heart of California's Harvest",
        'Glenn': 'Simple, Strong, and Growing',
        'Humboldt': 'Rooted in the Redwoods',
        'Imperial': 'Sun, Soil, and Strength',
        'Inyo': 'Edge of Extremes',
        'Kern': 'Energy for California',
        'Kings': 'Grounded in Agriculture',
        'Lake': "Nature's Quiet Escape",
        'Lassen': 'Wild by Nature',
        'Madera': 'Gateway to the Sierra',
        'Marin': 'Nature at the Golden Gate',
        'Mariposa': 'Gateway to Yosemite',
        'Mendocino': 'Untamed Coast, Unwind Here',
        'Merced': 'Where Opportunity Grows',
        'Modoc': 'Far From Ordinary',
        'Mono': 'Adventure Above All',
        'Monterey': 'Coast of Stories',
        'Napa': 'Sip Life Slowly',
        'Nevada': 'Gold Roots, Mountain Soul',
        'Placer': 'From Gold to Greatness',
        'Plumas': 'Mountains of Serenity',
        'Sacramento': 'Capital of Possibility',
        'San Benito': 'Wide Open and Welcoming',
        'San Bernardino': 'So Big. So Bold.',
        'San Diego': 'Endless Summer Lives Here',
        'San Francisco': 'Iconic by Nature',
        'San Joaquin': 'Feeding the Future',
        'San Luis Obispo': 'Life at Your Pace',
        'San Mateo': 'Between Silicon and Sea',
        'Santa Barbara': 'The American Riviera',
        'Santa Clara': 'Where Innovation Happens',
        'Santa Cruz': 'Keep It Coastal, Keep It Weird',
        'Shasta': 'Adventure Starts Here',
        'Sierra': 'Small County, Big Wilderness',
        'Siskiyou': 'Where Legends Rise',
        'Solano': 'Where Land Meets Opportunity',
        'Sonoma': 'More Than Wine Country',
        'Stanislaus': 'Growing Strong Together',
        'Sutter': 'Rich Soil, Rich Heritage',
        'Tehama': "Northern California's Crossroads",
        'Trinity': 'Pure Wild California',
        'Tulare': 'Land of Giants',
        'Tuolumne': 'Gold Country Adventure',
        'Ventura': 'Coastal Calm, Country Charm',
        'Yolo': 'Farm Fresh Forward',
        'Yuba': 'Where Rivers Run Strong',
        'Los Angeles': 'City of Angels, Endless Possibilities',
        'Orange': 'Where Tradition Meets Progress',
        'Riverside': 'Inland Dreams, Desert Skies',
    }
    
    all_counties = list(county_phrases.keys())
    
    county_views = []
    viewed_counties = CountySelection.objects.all()
    viewed_dict = {c.county: c.view_count for c in viewed_counties}
    
    for county in all_counties:
        county_views.append({
            'county': county,
            'phrase': county_phrases.get(county, ''),
            'view_count': viewed_dict.get(county, 0)
        })
    
    county_views.sort(key=lambda x: x['view_count'], reverse=True)
    
    context = {
        'featured_containers': featured_containers,
        'most_viewed_counties': county_views[:3],
    }
    return render(request, 'index.html', context)

def _bump_county_view(county):
    """Atomically increment a county's view counter (creating it on first view)."""
    updated = CountySelection.objects.filter(county=county).update(
        view_count=F('view_count') + 1, last_viewed=timezone.now()
    )
    if not updated:
        _, created = CountySelection.objects.get_or_create(county=county, defaults={'view_count': 1})
        if not created:  # lost a creation race; count this view on the existing row
            CountySelection.objects.filter(county=county).update(
                view_count=F('view_count') + 1, last_viewed=timezone.now()
            )
    return CountySelection.objects.get(county=county)


def simulator(request):
    """Render the property value simulator page (map + scenario form)"""
    selected_county = request.GET.get('county')
    
    if selected_county:
        _bump_county_view(selected_county)
    
    # Get all counties from multiple sources
    counties = set()
    
    # Add all counties from CountyPolygon (drawn areas)
    from realestateexplainer.models import CountyPolygon
    counties.update(CountyPolygon.objects.values_list('county', flat=True))
    
    # Add all counties from CountySelection (previously viewed)
    counties.update(CountySelection.objects.values_list('county', flat=True))
    
    # Add default counties
    default_counties = [
        'Los Angeles', 'San Francisco', 'San Diego', 'Riverside', 'Fresno',
        'Orange', 'Kern', 'Ventura', 'Sacramento', 'Stanislaus'
    ]
    counties.update(default_counties)
    
    # Add counties from the simulation data provider
    provider = get_provider()
    counties.update(provider.get_counties())

    # Sort and convert to list
    counties = sorted(list(counties))

    context = {
        'counties': counties,
        # Rendered into the page as a JavaScript object literal (json is valid JS)
        'feature_ranges': json.dumps(provider.get_feature_ranges()),
        'selected_county': selected_county,
    }

    return render(request, 'simulator.html', context)


def track_county_view(request):
    """API endpoint to track county views in simulator"""
    if request.method != 'POST':
        return JsonResponse({"error": "POST required"}, status=400)
    
    try:
        data = json.loads(request.body)
        county = data.get('county')
        
        if not county:
            return JsonResponse({"error": "County required"}, status=400)
        
        # Strip whitespace from county name
        county = county.strip()
        
        county_obj = _bump_county_view(county)
        
        return JsonResponse({"success": True, "view_count": county_obj.view_count})
    except Exception as e:
        import traceback
        print(f"Error in track_county_view: {str(e)}")
        traceback.print_exc()
        return JsonResponse({"error": f"Server error: {str(e)}"}, status=500)


def get_available_dates(request):
    """API endpoint to get available dates for a county"""
    if request.method != 'GET':
        return JsonResponse({"error": "GET required"}, status=400)
    
    county = request.GET.get('county')
    if not county:
        return JsonResponse({"error": "County required"}, status=400)
    
    return JsonResponse({"dates": get_provider().get_available_dates(county)})


def get_county_ranges(request):
    """API endpoint to get feature ranges specific to a county"""
    if request.method != 'GET':
        return JsonResponse({"error": "GET required"}, status=400)
    
    county = request.GET.get('county')
    if not county:
        return JsonResponse({"error": "County required"}, status=400)
    
    return JsonResponse({"ranges": get_provider().get_county_ranges(county)})


def get_county_polygons(request):
    """API endpoint to get all stored county polygons"""
    if request.method != 'GET':
        return JsonResponse({"error": "GET required"}, status=400)
    
    try:
        polygons = CountyPolygon.objects.all().values('county', 'points')
        polygon_dict = {p['county']: p['points'] for p in polygons}
        return JsonResponse({"polygons": polygon_dict})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@csrf_protect
def save_county_polygon(request):
    """API endpoint to save or update a county polygon"""
    if request.method != 'POST':
        return JsonResponse({"error": "POST required"}, status=400)
    
    if not request.user.is_staff:
        return JsonResponse({"error": "Admin access required"}, status=403)
    
    try:
        data = json.loads(request.body)
        county = data.get('county')
        points = data.get('points')
        
        if not county or not points:
            return JsonResponse({"error": "County and points required"}, status=400)
        
        polygon, created = CountyPolygon.objects.update_or_create(
            county=county,
            defaults={'points': points}
        )
        
        return JsonResponse({
            "success": True,
            "created": created,
            "county": county,
            "points": points
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@csrf_protect
def delete_county_polygon(request):
    """API endpoint to delete a county polygon"""
    if request.method != 'POST':
        return JsonResponse({"error": "POST required"}, status=400)
    
    if not request.user.is_staff:
        return JsonResponse({"error": "Admin access required"}, status=403)
    
    try:
        data = json.loads(request.body)
        county = data.get('county')
        
        if not county:
            return JsonResponse({"error": "County required"}, status=400)
        
        polygon = CountyPolygon.objects.filter(county=county).delete()
        
        return JsonResponse({
            "success": True,
            "deleted": polygon[0] > 0,
            "county": county
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@csrf_protect
def predict_api(request):
    """API endpoint for making predictions or fetching baseline values"""
    if request.method != 'POST':
        return JsonResponse({"error": "POST required"}, status=400)
    
    try:
        data = json.loads(request.body)
        county = data.get('county')
        date = data.get('date')
        get_baseline = data.get('get_baseline', False)
        
        if not county or not date:
            return JsonResponse({"error": "Missing county or date"}, status=400)
        
        provider = get_provider()
        
        # Handle baseline values request
        if get_baseline:
            baseline = provider.get_baseline(county, date)
            if baseline is None:
                return JsonResponse({"error": f"No data for {county} on {date}"}, status=404)
            return JsonResponse({"baseline_values": baseline})
        
        # Handle prediction request: collect the features the user changed
        changes = {}
        for key in SIMULATABLE_FEATURES:
            if key in data and data[key] is not None:
                try:
                    changes[key] = float(data[key])
                except (ValueError, TypeError):
                    pass
        
        if not changes:
            return JsonResponse({"error": "No feature changes provided"}, status=400)
        
        try:
            result = provider.predict(county, date, **changes)
        except ValueError as e:
            return JsonResponse({"error": str(e)}, status=400)
        return JsonResponse(result)
    
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

# ============ DYNAMIC DEFINITIONS & CONTAINERS (Wikipedia-style) ============

def definitions(request):
    """Render the main definitions page with all top-level containers"""
    # Get all top-level containers (no parent)
    containers = Container.objects.filter(parent__isnull=True).order_by('order', 'title')
    
    context = {
        'containers': containers,
        'page_title': 'Real Estate Definitions',
    }
    
    return render(request, 'definitions.html', context)


def container_detail(request, slug):
    """
    DYNAMIC VIEW: Render any container and its content
    This replaces all the hardcoded individual page views
    """
    container = get_object_or_404(Container.objects.select_related('parent__parent'), slug=slug)
    
    # Ensure container has a badge_color (default to success if not set)
    if not container.badge_color or container.badge_color == '':
        container.badge_color = 'success'
        container.save(update_fields=['badge_color'])
    
    # Get child containers (sub-containers)
    children = container.sub_containers.all().order_by('order', 'title')
    
    # Get the single definition for this container
    definition = container.definitions.first()
    
    # Determine page display color based on container hierarchy
    # Sub-containers use parent container's color; root containers use their own
    if container.parent:
        page_display_color = container.parent.get_display_color()
    else:
        page_display_color = container.get_display_color()
    
    # Build children list - all sub-containers use this container's color
    children_data = []
    for child in children:
        children_data.append({
            'object': child,
            'display_color': container.get_display_color(),
        })
    
    # Increment definition view count if it exists
    if definition:
        Definition.objects.filter(pk=definition.pk).update(view_count=F('view_count') + 1)
    
    # Get breadcrumb path
    breadcrumb = []
    current = container
    while current:
        breadcrumb.insert(0, current)
        current = current.parent
    
    # Check if container is seen (but don't automatically mark it)
    is_container_viewed = False
    is_bookmarked = False
    if request.user.is_authenticated:
        is_container_viewed = ViewedTopic.objects.filter(
            user=request.user,
            container=container
        ).exists()
        # Check if user has bookmarked this container
        is_bookmarked = BookmarkedTopic.objects.filter(
            user=request.user,
            container=container
        ).exists()
    
    context = {
        'container': container,
        'children': children_data,
        'definition': definition,
        'breadcrumb': breadcrumb,
        'page_title': container.title,
        'page_display_color': page_display_color,
        'is_container_viewed': is_container_viewed,
        'is_bookmarked': is_bookmarked,
    }
    
    return render(request, 'containers/container_detail.html', context)









# ============ AUTHENTICATION VIEWS ============

def register(request):
    """User registration view"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Account created successfully! Please log in.')
            return redirect('login')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = UserRegistrationForm()
    
    return render(request, 'auth/register.html', {'form': form})


def user_login(request):
    """User login view"""
    if request.user.is_authenticated:
        return redirect('home')
    
    # Get referrer from GET parameter or HTTP_REFERER
    referrer = request.GET.get('referrer', request.META.get('HTTP_REFERER', ''))
    # Extract only the path from full URL (e.g., http://localhost:8000/definitions/ -> /definitions/)
    if referrer.startswith('http'):
        referrer = urlparse(referrer).path
    
    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            remember_me = form.cleaned_data.get('remember_me', False)
            referrer_from_form = form.cleaned_data.get('referrer', '')
            
            # Try to authenticate with username or email
            user = authenticate(request, username=username, password=password)
            if user is None:
                # Try with email as username
                try:
                    user_obj = User.objects.get(email=username)
                    user = authenticate(request, username=user_obj.username, password=password)
                except User.DoesNotExist:
                    pass
            
            if user is not None:
                login(request, user)
                
                # Set session expiry based on remember_me
                if remember_me:
                    request.session.set_expiry(30 * 24 * 60 * 60)  # 30 days
                else:
                    request.session.set_expiry(0)  # Browser session
                
                messages.success(request, f'Welcome back, {user.first_name or user.username}!')
                
                # Redirect to referrer or next page or home
                next_page = referrer_from_form or request.GET.get('next') or ''
                if not url_has_allowed_host_and_scheme(
                    next_page,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    next_page = 'home'
                return redirect(next_page)
            else:
                messages.error(request, 'Invalid username/email or password.')
    else:
        form = UserLoginForm(initial={'referrer': referrer})
    
    return render(request, 'auth/login.html', {'form': form})


@require_POST
def user_logout(request):
    """User logout view"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    
    # Get referrer page
    referrer = request.META.get('HTTP_REFERER', 'home')
    
    # If referrer is an admin/edit page, redirect to home instead
    admin_edit_paths = ['/edit/', '/admin/', '/container/']
    is_admin_page = any(path in referrer for path in admin_edit_paths)
    
    if is_admin_page:
        return redirect('home')
    
    if not url_has_allowed_host_and_scheme(
        referrer,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        referrer = 'home'
    return redirect(referrer)


@login_required(login_url='login')
def profile(request):
    """User profile view"""
    try:
        user_profile = request.user.profile
    except UserProfile.DoesNotExist:
        user_profile = UserProfile.objects.create(user=request.user)
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=user_profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=user_profile)
    
    # Get user statistics
    viewed_count = ViewedTopic.objects.filter(user=request.user).count()
    bookmarked_count = BookmarkedTopic.objects.filter(user=request.user).count()
    
    context = {
        'form': form,
        'profile': user_profile,
        'viewed_count': viewed_count,
        'bookmarked_count': bookmarked_count,
    }
    
    return render(request, 'auth/profile.html', context)


def _load_progress_data(user):
    """
    Load everything the progress tree needs in four queries, instead of several
    queries per container/definition.
    """
    children = defaultdict(list)  # parent_id -> [Container] (Meta ordering: order, title)
    containers = {}
    for c in Container.objects.only('id', 'title', 'slug', 'parent_id', 'order'):
        containers[c.id] = c
        children[c.parent_id].append(c)

    definitions = defaultdict(list)  # container_id -> [(id, slug)] ordered by slug
    for def_id, slug, container_id in (
        Definition.objects.filter(container__isnull=False)
        .order_by('slug').values_list('id', 'slug', 'container_id')
    ):
        definitions[container_id].append((def_id, slug))

    viewed = set(
        ViewedTopic.objects.filter(user=user, container__isnull=False)
        .values_list('container_id', flat=True)
    )
    unseen = set(UnseenDefinition.objects.filter(user=user).values_list('container_id', flat=True))
    return {'containers': containers, 'children': children, 'definitions': definitions,
            'viewed': viewed, 'unseen': unseen}


def _build_node(container, data):
    # A definition is seen if its container was visited and not marked unseen.
    container_viewed = container.id in data['viewed']
    def_seen = container_viewed and container.id not in data['unseen']
    def_list = [{
        'id': f'def-{def_id}',
        'title': def_slug,
        'type': 'definition',
        'definition_id': def_id,
        'container_slug': container.slug,
        'definition_slug': def_slug,
        'self_seen': def_seen,
        'is_complete': def_seen,
    } for def_id, def_slug in data['definitions'].get(container.id, [])]

    sub_container_list = [_build_node(sub, data) for sub in data['children'].get(container.id, [])]

    all_defs_complete = all(d['is_complete'] for d in def_list) if def_list else True
    all_children_complete = all(c['is_complete'] for c in sub_container_list) if sub_container_list else True
    is_complete = container_viewed and all_defs_complete and all_children_complete

    pending_count = (
        sum(1 for d in def_list if not d['is_complete']) +
        sum(c['pending_count'] for c in sub_container_list)
    )

    return {
        'id': f'container-{container.id}',
        'title': container.title,
        'type': 'container',
        'container_id': container.id,
        'container_slug': container.slug,
        'definitions': def_list,
        'sub_containers': sub_container_list,
        'pending_count': pending_count,
        'self_seen': container_viewed,
        'is_complete': is_complete,
    }


def build_raw_tree(user, container=None):
    """Build raw tree structure without applying display statuses."""
    data = _load_progress_data(user)
    if container is None:
        return [_build_node(c, data) for c in data['children'].get(None, [])]
    return _build_node(data['containers'].get(container.id, container), data)


def apply_display_status(node, ancestor_chain_complete=True):
    """Apply display status (unseen/partial/seen) based on ancestor context."""
    if node['type'] == 'definition':
        if not node['self_seen']:
            node['status'] = 'unseen'
        elif ancestor_chain_complete:
            node['status'] = 'seen'
        else:
            node['status'] = 'partial'
        return node

    if not node['self_seen']:
        node['status'] = 'unseen'
    elif node['is_complete'] and ancestor_chain_complete:
        node['status'] = 'seen'
    else:
        node['status'] = 'partial'

    child_chain_complete = ancestor_chain_complete and node['is_complete']

    node['definitions'] = [apply_display_status(d, child_chain_complete) for d in node['definitions']]
    node['sub_containers'] = [apply_display_status(c, child_chain_complete) for c in node['sub_containers']]
    return node


def build_container_tree(user, container=None):
    """
    Build tree where each node is independent:
    - unseen (gray): this node itself is unseen
    - partial (white): this node is seen but cannot be gold (incomplete subtree or ancestor chain)
    - seen (gold): this node is seen, entire subtree is complete, and all ancestors are complete
    """
    if container is None:
        roots = build_raw_tree(user, None)
        return [apply_display_status(root, True) for root in roots]

    return apply_display_status(build_raw_tree(user, container), True)


@login_required(login_url='login')
def learning_progress(request):
    """View user's learning progress with expandable tree"""
    # Build the tree structure
    tree = build_container_tree(request.user)
    
    context = {
        'tree': tree,
    }
    
    return render(request, 'auth/learning_progress.html', context)


def mark_definition_unseen_recursive(user, definition):
    """Mark a definition's container as unseen."""
    if definition.container_id:
        UnseenDefinition.objects.get_or_create(user=user, container_id=definition.container_id)


def mark_container_unseen_recursive(user, container):
    """
    Mark this container and its entire subtree as unseen.
    - remove ViewedTopic for every container in the subtree
    - mark every container in the subtree that holds definitions as unseen
    Done with a fixed number of queries regardless of subtree size.
    """
    children = defaultdict(list)
    for cid, parent_id in Container.objects.values_list('id', 'parent_id'):
        children[parent_id].append(cid)

    subtree, stack = [], [container.id]
    while stack:
        cid = stack.pop()
        subtree.append(cid)
        stack.extend(children.get(cid, []))

    ViewedTopic.objects.filter(user=user, container_id__in=subtree).delete()

    with_definitions = Definition.objects.filter(container_id__in=subtree).order_by().values_list('container_id', flat=True).distinct()
    UnseenDefinition.objects.bulk_create(
        [UnseenDefinition(user=user, container_id=cid) for cid in with_definitions],
        ignore_conflicts=True,
    )


@login_required(login_url='login')
@csrf_protect
def mark_unseen_api(request):
    """API endpoint to mark a definition or container as unseen"""
    if request.method != 'POST':
        return JsonResponse({"error": "POST required"}, status=400)
    
    try:
        data = json.loads(request.body)
        item_type = data.get('type')  # 'definition' or 'container'
        item_id = data.get('id')
        
        if not item_type or not item_id:
            return JsonResponse({"error": "Missing type or id"}, status=400)
        
        if item_type == 'definition':
            definition = Definition.objects.get(id=item_id)
            mark_definition_unseen_recursive(request.user, definition)
            return JsonResponse({"success": True, "message": f"Marked '{definition.slug}' as unseen"})
        
        elif item_type == 'container':
            container = Container.objects.get(id=item_id)
            mark_container_unseen_recursive(request.user, container)
            return JsonResponse({"success": True, "message": f"Marked '{container.title}' and all children as unseen"})
        
        else:
            return JsonResponse({"error": "Invalid type"}, status=400)
    
    except Definition.DoesNotExist:
        return JsonResponse({"error": "Definition not found"}, status=404)
    except Container.DoesNotExist:
        return JsonResponse({"error": "Container not found"}, status=404)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@login_required(login_url='login')
def reset_progress_api(request):
    """API endpoint to reset all learning progress (mark everything as unseen)"""
    if request.method != 'POST':
        return JsonResponse({"error": "POST required"}, status=400)
    
    try:
        # Delete ALL ViewedTopic records for this user
        ViewedTopic.objects.filter(user=request.user).delete()
        
        # Delete ALL existing UnseenDefinition records for this user
        UnseenDefinition.objects.filter(user=request.user).delete()
        
        # Create UnseenDefinition for ALL containers (mark all as unseen)
        UnseenDefinition.objects.bulk_create(
            [UnseenDefinition(user=request.user, container_id=cid)
             for cid in Container.objects.values_list('id', flat=True)],
            ignore_conflicts=True,
        )
        
        unseen_count = UnseenDefinition.objects.filter(user=request.user).count()
        
        return JsonResponse({
            "success": True, 
            "message": f"All learning progress has been reset ({unseen_count} containers marked unseen)"
        })
    
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@login_required(login_url='login')
def toggle_container_status_api(request):
    """API endpoint to toggle a container between seen and unseen"""
    if request.method != 'POST':
        return JsonResponse({"error": "POST required"}, status=400)
    
    try:
        data = json.loads(request.body)
        container_slug = data.get('container_slug')
        
        if not container_slug:
            return JsonResponse({"error": "Missing container_slug"}, status=400)
        
        container = Container.objects.get(slug=container_slug)
        
        # Check if currently viewed
        is_currently_viewed = ViewedTopic.objects.filter(
            user=request.user,
            container=container
        ).exists()
        
        if is_currently_viewed:
            # Mark as unseen
            ViewedTopic.objects.filter(user=request.user, topic_slug=container_slug).delete()
            UnseenDefinition.objects.get_or_create(user=request.user, container=container)
            new_status = 'unseen'
        else:
            # Mark as seen
            ViewedTopic.objects.get_or_create(
                user=request.user,
                topic_slug=container_slug,
                defaults={'topic_title': container.title, 'container': container}
            )
            UnseenDefinition.objects.filter(user=request.user, container=container).delete()
            new_status = 'seen'
        
        return JsonResponse({
            "success": True,
            "new_status": new_status,
            "message": f"Container marked as {new_status}"
        })
    
    except Container.DoesNotExist:
        return JsonResponse({"error": "Container not found"}, status=404)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@login_required(login_url='login')
def my_bookmarks(request):
    """View user's bookmarked topics"""
    all_bookmarks = BookmarkedTopic.objects.filter(user=request.user).order_by('-bookmarked_at')
    
    # Separate bookmarks into containers and definitions
    container_bookmarks = []
    definition_bookmarks = []
    
    for bookmark in all_bookmarks:
        # Container bookmarks carry a real container link
        if bookmark.container_id:
            container_bookmarks.append(bookmark)
        else:
            definition_bookmarks.append(bookmark)
    
    context = {
        'all_bookmarks': all_bookmarks,
        'container_bookmarks': container_bookmarks,
        'definition_bookmarks': definition_bookmarks,
        'bookmarks': all_bookmarks,  # For backward compatibility
    }
    
    return render(request, 'auth/my_bookmarks.html', context)


@login_required(login_url='login')
def toggle_bookmark(request, topic_slug):
    """Toggle bookmark for a topic"""
    if request.method == 'POST':
        try:
            # Get topic_title from POST body
            topic_title = ''
            if request.content_type == 'application/json':
                try:
                    data = json.loads(request.body)
                    topic_title = data.get('topic_title', '')
                except json.JSONDecodeError:
                    topic_title = request.POST.get('topic_title', '')
            else:
                topic_title = request.POST.get('topic_title', '')
            
            if not topic_title:
                # Try to get from topic_slug if no title provided
                topic_title = topic_slug.replace('-', ' ').title()
            
            bookmark, created = BookmarkedTopic.objects.get_or_create(
                user=request.user,
                topic_slug=topic_slug,
                defaults={
                    'topic_title': topic_title[:200],
                    'notes': ''  # Database requires notes field (from migration)
                }
            )
            
            if not created:
                # Already exists, delete it
                bookmark.delete()
                is_bookmarked = False
                message = 'Topic removed from bookmarks.'
            else:
                is_bookmarked = True
                message = 'Topic added to bookmarks!'
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'is_bookmarked': is_bookmarked,
                    'message': message
                })
            else:
                messages.success(request, message)
                return redirect(request.META.get('HTTP_REFERER', 'home'))
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'error': str(e)
                }, status=400)
            else:
                messages.error(request, f'Error: {str(e)}')
                return redirect(request.META.get('HTTP_REFERER', 'home'))
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)




@login_required(login_url='login')
def delete_bookmark(request, bookmark_id):
    """Delete a bookmarked topic"""
    bookmark = get_object_or_404(BookmarkedTopic, id=bookmark_id, user=request.user)
    
    if request.method == 'POST':
        bookmark.delete()
        message = f'Bookmark for "{bookmark.topic_title}" has been deleted.'
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'message': message
            })
        else:
            messages.success(request, message)
            return redirect('my_bookmarks')
    
    context = {'bookmark': bookmark}
    return render(request, 'auth/confirm_delete_bookmark.html', context)


def track_topic_view(request, topic_slug, topic_title):
    """Track when a user views a topic (called via AJAX)"""
    if request.user.is_authenticated and request.method == 'POST':
        topic, created = ViewedTopic.objects.get_or_create(
            user=request.user,
            topic_slug=topic_slug,
            defaults={'topic_title': topic_title[:200]}
        )
        
        if not created:
            # Atomic increment; last_viewed (auto_now) is refreshed explicitly
            ViewedTopic.objects.filter(pk=topic.pk).update(
                view_count=F('view_count') + 1, last_viewed=timezone.now()
            )
        
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False})


# ============ DATABASE-DRIVEN DEFINITIONS & SEARCH ============

def search_definitions_api(request):
    """API endpoint for live search - returns JSON results for containers only"""
    import json
    from django.http import JsonResponse
    
    query = request.GET.get('q', '').strip()
    
    if not query or len(query) < 2:
        return JsonResponse({'results': []})
    
    # Search containers by title or description
    containers = Container.objects.filter(
        Q(title__icontains=query) |
        Q(description__icontains=query)
    ).order_by('title')[:20]
    
    results = [
        {
            'title': container.title,
            'description': container.description or '',
            'url': f'/definitions/{container.slug}/'
        }
        for container in containers
    ]
    
    return JsonResponse({'results': results})


def search_definitions(request):
    """Search containers by title or description"""
    form = SearchForm(request.GET)
    results = []
    query = ''
    
    if form.is_valid():
        query = form.cleaned_data.get('query', '')
        
        if query:
            # Search containers by title or description
            results = Container.objects.filter(
                Q(title__icontains=query) |
                Q(description__icontains=query)
            ).order_by('title')
            
            # Track the search if user is authenticated
            if request.user.is_authenticated:
                ViewedTopic.objects.get_or_create(
                    user=request.user,
                    topic_slug=f'search-{query}'[:200],
                    defaults={'topic_title': f'Search: {query}'[:200]}
                )
    
    context = {
        'form': form,
        'results': results,
        'query': query,
        'result_count': len(results)
    }
    
    return render(request, 'definitions/search_results.html', context)


def definition_detail(request, container_slug, def_slug):
    """View a single definition from the database"""
    # Get container first
    container = get_object_or_404(Container.objects.select_related('parent__parent'), slug=container_slug)
    # Then get definition by container + slug
    definition = get_object_or_404(Definition, container=container, slug=def_slug)
    
    # Increment definition view count
    Definition.objects.filter(pk=definition.pk).update(view_count=F('view_count') + 1)
    
    # Check if container is seen (but don't automatically mark it)
    is_container_viewed = False
    if request.user.is_authenticated:
        is_container_viewed = ViewedTopic.objects.filter(
            user=request.user,
            container=container
        ).exists()
    
    # Check if user has bookmarked this
    is_bookmarked = False
    if request.user.is_authenticated:
        is_bookmarked = BookmarkedTopic.objects.filter(
            user=request.user,
            topic_slug=def_slug
        ).exists()
    
    # Get related definitions
    related = Definition.objects.filter(
        container=container
    ).exclude(slug=def_slug)[:5]
    
    # Get the color to display (from container)
    definition.container = container  # already loaded; avoids a re-fetch
    display_color = definition.get_display_color()
    
    context = {
        'definition': definition,
        'container': container,
        'is_bookmarked': is_bookmarked,
        'related': related,
        'display_color': display_color,
        'is_container_viewed': is_container_viewed,
    }
    
    return render(request, 'definitions/definition_detail.html', context)


@login_required
def edit_definition(request, container_slug, def_slug):
    """Edit or delete a definition (staff only)"""
    if not request.user.is_staff:
        return redirect('home')
    
    container = get_object_or_404(Container, slug=container_slug)
    definition = get_object_or_404(Definition, container=container, slug=def_slug)
    
    if request.method == 'POST':
        action = request.POST.get('action', 'save')
        
        if action == 'delete':
            definition.delete()
            return redirect('container_detail', slug=container_slug)
        else:
            definition.definition = request.POST.get('definition', definition.definition)
            definition.save()
            
            return redirect('container_detail', slug=container_slug)
    
    context = {
        'definition': definition,
        'container': container,
        'container_names': list(Container.objects.values_list('title', flat=True)),
    }
    
    return render(request, 'definitions/edit_definition.html', context)


# ============ EDIT MODE FOR DYNAMIC PAGES ============

@login_required
def edit_container(request, slug):
    """Edit a container and its definitions"""
    container = get_object_or_404(Container, slug=slug)
    
    # Color mapping for badges (Bootstrap color codes to hex colors)
    COLOR_HEX_MAP = {
        'primary': '#0d6efd',
        'secondary': '#6c757d',
        'success': '#198754',
        'danger': '#dc3545',
        'warning': '#ffc107',
        'info': '#0dcaf0',
        'light': '#f8f9fa',
        'dark': '#212529',
        'pink': '#d63384',
        'indigo': '#6610f2',
        'purple': '#6f42c1',
        'orange': '#fd7e14',
        'lime': '#32dd1c',
        'teal': '#20c997',
        'cyan': '#17a2b8',
        'navy': '#001f3f',
        'maroon': '#800000',
        'olive': '#808000',
        'brown': '#a52a2a',
        'rose': '#e91e63',
    }
    
    # Check if user is staff
    if not request.user.is_staff:
        messages.error(request, "You don't have permission to edit this page.")
        return redirect('home')
    
    # Get the definition early so it's available for POST handling
    definition = container.definitions.first()
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'edit_container':
            new_title = request.POST.get('title', container.title).strip() or container.title
            if Container.objects.filter(title=new_title).exclude(pk=container.pk).exists():
                messages.error(request, f"A container named '{new_title}' already exists. Please choose a different name.")
            else:
                container.title = new_title
                container.description = request.POST.get('description', container.description)
                badge_color = request.POST.get('badge_color', container.badge_color).strip()
                if badge_color in VALID_BADGE_COLORS:
                    container.badge_color = badge_color
                container.save()
                
                messages.success(request, f"Container '{container.title}' updated successfully!")
        
        elif action == 'add_definition':
            # Check if container already has a definition
            if container.definitions.exists():
                messages.error(request, "This container already has a definition. Please edit the existing one.")
            else:
                def_text = request.POST.get('def_definition', '').strip()
                
                if not def_text:
                    messages.error(request, "Definition is required.")
                else:
                    slug_def = slugify(container.title)
                    Definition.objects.create(
                        container=container,
                        slug=slug_def,
                        definition=def_text
                    )
                    messages.success(request, f"Definition added for '{container.title}' successfully!")
        
        elif action == 'add_container':
            title = request.POST.get('cont_title', '').strip()
            # Sub-container automatically inherits parent's category
            category = container.category
            description = request.POST.get('cont_description', '').strip()
            
            if not title:
                messages.error(request, "Title is required.")
            elif Container.objects.filter(title__iexact=title).exists():
                messages.error(request, f"A container named '{title}' already exists. Please choose a different name.")
            else:
                # For sub-containers, include parent slug to ensure uniqueness
                # Remove special characters and replace spaces with hyphens
                title_slug = re.sub(r'[^a-z0-9\s-]', '', title.lower())
                title_slug = re.sub(r'\s+', '-', title_slug.strip())
                title_slug = re.sub(r'-+', '-', title_slug)  # Replace multiple hyphens with single
                
                if container.parent:
                    slug_cont = f"{container.slug}-{title_slug}"
                else:
                    slug_cont = title_slug
                
                # Ensure slug is unique
                # Leave room for the numeric suffix within Container.slug's max_length
                slug_cont = slug_cont[:240]
                base_slug = slug_cont
                counter = 1
                while Container.objects.filter(slug=slug_cont).exists():
                    slug_cont = f"{base_slug}-{counter}"
                    counter += 1
                
                Container.objects.create(
                    title=title,
                    slug=slug_cont,
                    category=category,
                    description=description,
                    parent=container
                )
                messages.success(request, f"Sub-container '{title}' created successfully!")
        
        elif action == 'delete_definition':
            definition_id = request.POST.get('definition_id')
            try:
                definition = Definition.objects.get(id=definition_id, container=container)
                definition_title = definition.container.title if definition.container else 'Unknown'
                definition.delete()
                messages.success(request, f"Definition for '{definition_title}' deleted successfully!")
            except Definition.DoesNotExist:
                messages.error(request, "Definition not found.")
        
        elif action == 'delete_container':
            container_id = request.POST.get('container_id')
            try:
                sub_container = Container.objects.get(id=container_id, parent=container)
                container_title = sub_container.title
                sub_container.delete()
                messages.success(request, f"Sub-container '{container_title}' deleted successfully!")
            except Container.DoesNotExist:
                messages.error(request, "Sub-container not found.")
        
        return redirect('edit_container', slug=slug)
    
    sub_containers = container.sub_containers.all().order_by('order', 'title')
    
    # Check if this is a sub-container
    is_subcontainer = container.parent is not None
    
    # Prepare container color hex for display
    container.container_color_hex = COLOR_HEX_MAP.get(container.badge_color, '#6c757d')
    
    # Get used colors - exclude this container's color and default 'success'
    used_colors = set()
    available_color_choices = []
    
    if not is_subcontainer:
        used_colors = set(
            Container.objects.filter(parent__isnull=True).exclude(
                id=container.id  # Exclude current container so it can keep its color
            ).exclude(
                badge_color='success'
            ).values_list('badge_color', flat=True).distinct()
        )
        
        # Get available colors
        # Exclude 'success' (green) as it's the default website color
        available_color_choices = [
            (color_code, color_label) 
            for color_code, color_label in Container.BADGE_COLOR_CHOICES 
            if color_code not in used_colors and color_code != 'success'
        ]
    
    context = {
        'container': container,
        'definition': definition,
        'sub_containers': sub_containers,
        'is_subcontainer': is_subcontainer,
        'color_choices': Container.BADGE_COLOR_CHOICES,
        'available_color_choices': available_color_choices,
        'color_hex_map': COLOR_HEX_MAP,
        'container_color_hex': COLOR_HEX_MAP.get(container.badge_color, '#6c757d'),
        'container_names': list(Container.objects.values_list('title', flat=True)),
    }
    return render(request, 'edit_container.html', context)


@login_required
def edit_definitions_page(request):
    """Manage top-level containers"""
    if not request.user.is_staff:
        messages.error(request, "You don't have permission to access this page.")
        return redirect('definitions')
    
    # Color mapping for badges (Bootstrap color codes to hex colors)
    COLOR_HEX_MAP = {
        'primary': '#0d6efd',
        'secondary': '#6c757d',
        'success': '#198754',
        'danger': '#dc3545',
        'warning': '#ffc107',
        'info': '#0dcaf0',
        'light': '#f8f9fa',
        'dark': '#212529',
        'pink': '#d63384',
        'indigo': '#6610f2',
        'purple': '#6f42c1',
        'orange': '#fd7e14',
        'lime': '#32dd1c',
        'teal': '#20c997',
        'cyan': '#17a2b8',
        'navy': '#001f3f',
        'maroon': '#800000',
        'olive': '#808000',
        'brown': '#a52a2a',
        'rose': '#e91e63',
    }
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'add_container':
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()
            badge_color = request.POST.get('badge_color', 'success').strip()
            if badge_color not in VALID_BADGE_COLORS:
                badge_color = 'success'
            
            if not title:
                messages.error(request, "Title is required.")
            elif Container.objects.filter(title__iexact=title, parent__isnull=True).exists():
                messages.error(request, f"A container named '{title}' already exists. Please choose a different name.")
            else:
                # Auto-generate slug from title - remove special characters and replace spaces
                title_slug = re.sub(r'[^a-z0-9\s-]', '', title.lower())
                title_slug = re.sub(r'\s+', '-', title_slug.strip())
                title_slug = re.sub(r'-+', '-', title_slug)  # Replace multiple hyphens with single
                slug = title_slug
                
                if Container.objects.filter(slug=slug, parent__isnull=True).exists():
                    messages.error(request, f"A container with slug '{slug}' already exists.")
                else:
                    # Create container with the selected color
                    container_obj = Container.objects.create(
                        title=title,
                        slug=slug,
                        category=title,  # Category equals the title
                        description=description,
                        badge_color=badge_color,
                        parent=None
                    )
                    messages.success(request, f"Container '{title}' created successfully with color assigned!")
        
        elif action == 'edit_container':
            container_id = request.POST.get('container_id')
            try:
                container = Container.objects.get(id=container_id, parent__isnull=True)
                new_title = request.POST.get('title', container.title).strip() or container.title
                if Container.objects.filter(title=new_title).exclude(pk=container.pk).exists():
                    messages.error(request, f"A container named '{new_title}' already exists. Please choose a different name.")
                else:
                    renamed = container.category != new_title
                    container.title = new_title
                    # Category mirrors the root container's title, so keep it in
                    # step with the rename.
                    container.category = new_title
                    container.description = request.POST.get('description', container.description)
                    badge_color = request.POST.get('badge_color', container.badge_color).strip()
                    if badge_color in VALID_BADGE_COLORS:
                        container.badge_color = badge_color
                    container.save()
                    if renamed:
                        # Descendants inherited the old category at creation time;
                        # walk the tree level by level and bring them along.
                        level = [container.pk]
                        while level:
                            level = list(
                                Container.objects.filter(parent_id__in=level)
                                .values_list('pk', flat=True)
                            )
                            if level:
                                Container.objects.filter(pk__in=level).update(category=new_title)
                    messages.success(request, f"Container '{container.title}' updated successfully!")
            except Container.DoesNotExist:
                messages.error(request, "Container not found.")
        
        elif action == 'delete_container':
            container_id = request.POST.get('container_id')
            try:
                container = Container.objects.get(id=container_id, parent__isnull=True)
                title = container.title
                container.delete()
                messages.success(request, f"Container '{title}' deleted successfully!")
            except Container.DoesNotExist:
                messages.error(request, "Container not found.")
        
        elif action == 'reorder_containers':
            # Handle AJAX reorder request
            import json
            try:
                data = json.loads(request.POST.get('order_data', '[]'))
                for index, container_id in enumerate(data):
                    Container.objects.filter(id=container_id).update(order=index)
                return JsonResponse({'success': True, 'message': 'Order updated successfully'})
            except Exception as e:
                return JsonResponse({'success': False, 'message': str(e)}, status=400)
        
        return redirect('edit_definitions_page')
    
    # Check if this is an AJAX reorder request
    if request.method == 'POST' and request.POST.get('action') == 'reorder_containers':
        import json
        try:
            data = json.loads(request.POST.get('order_data', '[]'))
            for index, container_id in enumerate(data):
                Container.objects.filter(id=container_id).update(order=index)
            return JsonResponse({'success': True, 'message': 'Order updated successfully'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)}, status=400)
    
    containers = Container.objects.filter(parent__isnull=True).order_by('order', 'title')
    
    # Prepare containers with color values from the container itself
    for container in containers:
        container_color = container.get_display_color()
        container.definition_color_hex = COLOR_HEX_MAP.get(container_color, '#6c757d')
        container.definition_color_code = container_color
        # Get the display name for the color
        color_label = dict(Container.BADGE_COLOR_CHOICES).get(container_color, 'Success')
        container.definition_color_display = color_label
    
    # Get used colors from Container.badge_color (only top-level containers)
    used_colors = set(
        Container.objects.filter(parent__isnull=True).exclude(
            badge_color='success'  # success is default, can be reused
        ).values_list('badge_color', flat=True).distinct()
    )
    
    # Get available colors - all colors minus those assigned to other containers
    # Exclude 'success' (green) as it's the default website color
    available_color_choices = [
        (color_code, color_label) 
        for color_code, color_label in Container.BADGE_COLOR_CHOICES 
        if color_code not in used_colors and color_code != 'success'
    ]
    
    context = {
        'containers': containers,
        'color_choices': Container.BADGE_COLOR_CHOICES,
        'available_color_choices': available_color_choices,
        'color_hex_map': COLOR_HEX_MAP,
    }
    return render(request, 'edit_definitions_page.html', context)

