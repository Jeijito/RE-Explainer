from django.contrib import admin
from .models import Definition, PropertyListing, SimulationResult, MarketData


@admin.register(Definition)
class DefinitionAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'created_at')
    list_filter = ('category', 'created_at')
    search_fields = ('title', 'definition')
    prepopulated_fields = {'slug': ('title',)}
    ordering = ('title',)


@admin.register(PropertyListing)
class PropertyListingAdmin(admin.ModelAdmin):
    list_display = ('address', 'city', 'property_type', 'square_feet', 'estimated_value')
    list_filter = ('city', 'property_type', 'neighborhood_quality')
    search_fields = ('address', 'city')
    ordering = ('city', 'address')


@admin.register(SimulationResult)
class SimulationResultAdmin(admin.ModelAdmin):
    list_display = ('id', 'predicted_value', 'confidence_score', 'created_at')
    list_filter = ('created_at', 'market_inventory')
    search_fields = ('id',)
    readonly_fields = ('created_at', 'predicted_value', 'confidence_score')
    ordering = ('-created_at',)


@admin.register(MarketData)
class MarketDataAdmin(admin.ModelAdmin):
    list_display = ('date', 'county', 'median_home_price', 'unemployment_rate')
    list_filter = ('county', 'date')
    search_fields = ('county',)
    ordering = ('-date',)
    readonly_fields = ('created_at',)
