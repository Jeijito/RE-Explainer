from django.contrib import admin
from .models import Definition, Container, UserProfile, ViewedTopic, BookmarkedTopic


@admin.register(Container)
class ContainerAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'badge_color', 'children_count', 'created_at')
    list_filter = ('category', 'badge_color', 'created_at')
    search_fields = ('title', 'description')
    prepopulated_fields = {'slug': ('title',)}
    fieldsets = (
        ('Basic Information', {
            'fields': ('parent', 'title', 'slug', 'category', 'badge_color', 'order')
        }),
        ('Content', {
            'fields': ('description',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    # `category` mirrors the root container's title and is maintained by
    # edit_definitions_page; shown here, but not editable from this form.
    readonly_fields = ('category', 'created_at', 'updated_at')
    
    def children_count(self, obj):
        """Display number of sub-containers"""
        count = obj.sub_containers.count()
        return f'{count} sub-container(s)'
    children_count.short_description = 'Sub-containers'


@admin.register(Definition)
class DefinitionAdmin(admin.ModelAdmin):
    list_display = ('get_container_display', 'slug', 'created_at')
    list_filter = ('container', 'created_at')
    search_fields = ('definition', 'container__title')
    ordering = ('container__title',)
    fieldsets = (
        ('Basic Information', {
            'fields': ('container', 'slug')
        }),
        ('Content', {
            'fields': ('definition',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('created_at', 'updated_at')
    
    def get_container_display(self, obj):
        """Show which container holds this definition"""
        if obj.container:
            return obj.container.title
        return '(not in any container)'
    get_container_display.short_description = 'Container'


# ============ AUTHENTICATION ADMIN ============

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'created_at')
    list_filter = ('role', 'created_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)


@admin.register(ViewedTopic)
class ViewedTopicAdmin(admin.ModelAdmin):
    list_display = ('user', 'topic_title', 'view_count', 'last_viewed')
    list_filter = ('viewed_at', 'last_viewed')
    search_fields = ('user__username', 'topic_title', 'topic_slug')
    readonly_fields = ('viewed_at', 'last_viewed')
    ordering = ('-last_viewed',)
    
    def has_add_permission(self, request):
        return False  # Disable manual adding since it's tracked automatically


@admin.register(BookmarkedTopic)
class BookmarkedTopicAdmin(admin.ModelAdmin):
    list_display = ('user', 'topic_title', 'category', 'bookmarked_at')
    list_filter = ('bookmarked_at', 'category')
    search_fields = ('user__username', 'topic_title', 'topic_slug')
    readonly_fields = ('bookmarked_at',)
    ordering = ('-bookmarked_at',)
