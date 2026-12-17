from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class Container(models.Model):
    """
    Represents a page/section in the definitions hierarchy
    Examples: Estates, Deeds, Freehold, etc.
    """
    CATEGORY_CHOICES = [
        ('estates', 'Estates'),
        ('deeds', 'Deeds'),
        ('encumbrances', 'Encumbrances'),
        ('acquisitions', 'Acquisitions & Transfers'),
        ('title', 'Title & Ownership'),
        ('recording', 'Recording & Acknowledgment'),
        ('other', 'Other'),
    ]
    
    BADGE_COLOR_CHOICES = [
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
    ]
    
    title = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=255, unique=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='other')
    badge_color = models.CharField(max_length=20, choices=BADGE_COLOR_CHOICES, default='success')
    description = models.TextField(blank=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, related_name='sub_containers', null=True, blank=True)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', 'title']

    def __str__(self):
        if self.parent:
            return f"{self.parent.title} > {self.title}"
        return self.title
    
    def get_display_color(self):
        """Get the badge color to display"""
        # If this container uses the default color and has a parent, inherit from parent
        # Walk up via the (cacheable) parent relation instead of re-fetching
        # each ancestor by id; callers can select_related('parent') to avoid
        # extra queries.
        node = self
        while node.badge_color == 'success' and node.parent_id:
            node = node.parent
        return node.badge_color
    
    def get_definitions(self):
        """Get all definitions in this container"""
        return self.definitions.all().order_by('slug')
    
    def get_sub_containers(self):
        """Get all sub-containers"""
        return self.sub_containers.all().order_by('order', 'title')


class Definition(models.Model):
    """Model for real estate definitions"""
    container = models.ForeignKey(Container, on_delete=models.CASCADE, related_name='definitions', null=True, blank=True)
    slug = models.SlugField(max_length=255)
    definition = models.TextField(help_text="Use - for bullet points, /b text /b for bold, [text] for italic")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    view_count = models.IntegerField(default=0, help_text="Number of times this definition has been viewed")

    class Meta:
        ordering = ['slug']

    def __str__(self):
        return self.container.title if self.container_id else 'Unknown'
    
    def get_display_color(self):
        """Get the badge color to display from container"""
        # Definitions inherit color from their container
        if self.container:
            return self.container.get_display_color()
        # Fallback to default if no container
        return 'success'


class PropertyListing(models.Model):
    """Model for example properties in simulator"""
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=2, default='CA')
    zip_code = models.CharField(max_length=10)
    
    # Property details
    property_type = models.CharField(
        max_length=50,
        choices=[
            ('single', 'Single Family'),
            ('condo', 'Condo'),
            ('multi', 'Multi-Family'),
        ]
    )
    square_feet = models.IntegerField()
    bedrooms = models.IntegerField()
    bathrooms = models.FloatField()
    year_built = models.IntegerField()
    
    # Valuation
    estimated_value = models.DecimalField(max_digits=12, decimal_places=2)
    last_sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    last_sale_date = models.DateField(null=True, blank=True)
    
    # Market data
    neighborhood_quality = models.CharField(
        max_length=50,
        choices=[
            ('average', 'Average'),
            ('good', 'Good'),
            ('excellent', 'Excellent'),
            ('up_and_coming', 'Up and Coming'),
        ]
    )
    school_district_rating = models.CharField(
        max_length=50,
        choices=[
            ('below_average', 'Below Average'),
            ('average', 'Average'),
            ('good', 'Good'),
            ('excellent', 'Excellent'),
        ]
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['city', 'address']

    def __str__(self):
        return f"{self.address}, {self.city}"


class CountySelection(models.Model):
    """Track county selections in the simulator"""
    county = models.CharField(max_length=100)
    view_count = models.IntegerField(default=1)
    last_viewed = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-view_count', '-last_viewed']
        unique_together = ('county',)

    def __str__(self):
        return f"{self.county} - {self.view_count} views"


class SimulationResult(models.Model):
    """Model to store simulation results for analysis"""
    # Input parameters
    property_type = models.CharField(max_length=50)
    square_feet = models.IntegerField()
    bedrooms = models.IntegerField()
    year_built = models.IntegerField()
    condition = models.CharField(max_length=50)
    
    # Market factors
    interest_rate = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(100)])
    job_growth_rate = models.FloatField()
    inflation_rate = models.FloatField()
    market_inventory = models.CharField(max_length=50)
    
    # Location
    neighborhood_quality = models.CharField(max_length=50)
    school_district = models.CharField(max_length=50)
    proximity_transit = models.CharField(max_length=50)
    
    # Results
    predicted_value = models.DecimalField(max_digits=12, decimal_places=2)
    base_value = models.DecimalField(max_digits=12, decimal_places=2)
    confidence_score = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(1)])
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Simulation {self.id} - {self.predicted_value}"


class MarketData(models.Model):
    """Model for storing market data for analysis"""
    date = models.DateField()
    county = models.CharField(max_length=100, default='San Joaquin')
    
    # Market metrics
    median_home_price = models.DecimalField(max_digits=12, decimal_places=2)
    average_price_per_sqft = models.DecimalField(max_digits=8, decimal_places=2)
    inventory_count = models.IntegerField()
    days_on_market = models.IntegerField()
    price_per_sqft_change = models.FloatField(null=True, blank=True)
    
    # Economic indicators
    unemployment_rate = models.FloatField()
    job_growth_rate = models.FloatField()
    inflation_rate = models.FloatField()
    mortgage_rate_30yr = models.FloatField()
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
        unique_together = ['date', 'county']

    def __str__(self):
        return f"{self.county} - {self.date}"


class UserProfile(models.Model):
    """Extended user profile for tracking preferences"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    bio = models.TextField(blank=True)
    role = models.CharField(
        max_length=50,
        choices=[
            ('student', 'Student'),
            ('educator', 'Educator'),
            ('realtor', 'Realtor'),
            ('buyer', 'Homebuyer'),
            ('other', 'Other'),
        ],
        default='student'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self):
        return f"{self.user.username}'s Profile"


def _resolve_container_for_slug(slug):
    """Return the Container whose slug matches, or None (search rows, definition bookmarks)."""
    if not slug or slug.startswith('search-'):
        return None
    return Container.objects.filter(slug=slug).first()


class ViewedTopic(models.Model):
    """Track topics viewed by users for progress tracking"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='viewed_topics')
    # Real link to the content. Null for rows that are not containers (e.g. the
    # "search-<query>" activity rows). topic_slug/topic_title are kept as the
    # original lookup key and display snapshot.
    container = models.ForeignKey(Container, on_delete=models.CASCADE, null=True, blank=True, related_name='viewed_by')
    topic_slug = models.CharField(max_length=200)  # Slug of the viewed page
    topic_title = models.CharField(max_length=200)
    viewed_at = models.DateTimeField(auto_now_add=True)
    last_viewed = models.DateTimeField(auto_now=True)
    view_count = models.IntegerField(default=1)

    class Meta:
        unique_together = ['user', 'topic_slug']
        ordering = ['-last_viewed']
        verbose_name = "Viewed Topic"
        verbose_name_plural = "Viewed Topics"

    def save(self, *args, **kwargs):
        if self.container_id is None:
            self.container = _resolve_container_for_slug(self.topic_slug)
            if self.container_id and 'update_fields' in kwargs and kwargs['update_fields'] is not None:
                kwargs['update_fields'] = list(kwargs['update_fields']) + ['container']
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} viewed {self.topic_title}"


class BookmarkedTopic(models.Model):
    """Allow users to bookmark topics for later reference"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookmarked_topics')
    # Set when the bookmark points at a container; null for definition bookmarks.
    container = models.ForeignKey(Container, on_delete=models.CASCADE, null=True, blank=True, related_name='bookmarked_by')
    topic_slug = models.CharField(max_length=200)
    topic_title = models.CharField(max_length=200)
    category = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True, help_text='Personal notes about this topic')
    bookmarked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'topic_slug']
        ordering = ['-bookmarked_at']
        verbose_name = "Bookmarked Topic"
        verbose_name_plural = "Bookmarked Topics"

    def save(self, *args, **kwargs):
        if self.container_id is None:
            self.container = _resolve_container_for_slug(self.topic_slug)
            if self.container_id and 'update_fields' in kwargs and kwargs['update_fields'] is not None:
                kwargs['update_fields'] = list(kwargs['update_fields']) + ['container']
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} bookmarked {self.topic_title}"


class UnseenDefinition(models.Model):
    """Track containers marked as unseen by users for learning progress"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='unseen_definitions')
    container = models.ForeignKey(Container, on_delete=models.CASCADE, related_name='unseen_by_users')
    marked_unseen_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['user', 'container']
        ordering = ['-marked_unseen_at']
        verbose_name = "Unseen Container"
        verbose_name_plural = "Unseen Definitions"

    def __str__(self):
        return f"{self.user.username} marked {self.container.slug} as unseen"


class CountyPolygon(models.Model):
    """Store SVG polygon coordinates for California counties on the map"""
    county = models.CharField(max_length=100, unique=True)
    points = models.TextField(help_text="SVG polygon points: 'x,y x,y x,y...'")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['county']

    def __str__(self):
        return self.county
