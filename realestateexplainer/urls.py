from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('simulator/', views.simulator, name='simulator'),
    path('api/predict/', views.predict_api, name='predict_api'),
    path('api/available-dates/', views.get_available_dates, name='get_available_dates'),
    path('api/county-ranges/', views.get_county_ranges, name='get_county_ranges'),
    path('api/track-county/', views.track_county_view, name='track_county_view'),
    path('api/county-polygons/', views.get_county_polygons, name='get_county_polygons'),
    path('api/save-county-polygon/', views.save_county_polygon, name='save_county_polygon'),
    path('api/delete-county-polygon/', views.delete_county_polygon, name='delete_county_polygon'),
    
    # ============ DYNAMIC WIKIPEDIA-STYLE DEFINITIONS ============
    # Main definitions hub (shows all top-level containers)
    path('definitions/', views.definitions, name='definitions'),
    
    # Manage containers (create, edit, delete)
    path('definitions/manage/', views.edit_definitions_page, name='edit_definitions_page'),
    
    # Dynamic container pages (any container slug shows its content)
    path('definitions/<slug:slug>/', views.container_detail, name='container_detail'),
    
    # Edit container (manage definitions and sub-containers)
    path('container/<slug:slug>/edit/', views.edit_container, name='edit_container'),
    
    # ============ AUTHENTICATION & USER MANAGEMENT ============
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('profile/', views.profile, name='profile'),
    path('learning-progress/', views.learning_progress, name='learning_progress'),
    path('my-bookmarks/', views.my_bookmarks, name='my_bookmarks'),
    path('bookmark/<slug:topic_slug>/', views.toggle_bookmark, name='toggle_bookmark'),
    path('bookmark/<int:bookmark_id>/delete/', views.delete_bookmark, name='delete_bookmark'),
    path('api/track-view/<slug:topic_slug>/<str:topic_title>/', views.track_topic_view, name='track_topic_view'),
    path('api/mark-unseen/', views.mark_unseen_api, name='mark_unseen_api'),
    path('api/reset-progress/', views.reset_progress_api, name='reset_progress_api'),
    path('api/toggle-container-status/', views.toggle_container_status_api, name='toggle_container_status_api'),
    path('api/search/', views.search_definitions_api, name='search_api'),
    
    # ============ SEARCH & DEFINITIONS ============
    path('search/', views.search_definitions, name='search_definitions'),
    path('definitions/<container_slug>/<def_slug>/', views.definition_detail, name='definition_detail'),
    path('definitions/<container_slug>/<def_slug>/edit/', views.edit_definition, name='edit_definition'),
]
