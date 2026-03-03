from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class Definition(models.Model):
    """Model for real estate definitions"""
    title = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(unique=True)
    definition = models.TextField()
    key_points = models.TextField(help_text="Separate points with newlines")
    example = models.TextField()
    category = models.CharField(
        max_length=50,
        choices=[
            ('title', 'Title & Ownership'),
            ('encumbrance', 'Encumbrances'),
            ('lease', 'Leases'),
            ('legal', 'Legal Concepts'),
            ('valuation', 'Valuation'),
        ]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title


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
