from django.urls import path
from . import views
from django.db.models import Q

urlpatterns = [
    path('', views.index, name='index'),
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),

    path('dashboard/end-user/', views.dashboard_end_user, name='dashboard_end_user'),
    path('get-upcoming-events/', views.get_upcoming_events, name='get_upcoming_events'),
    path('dashboard/admin/', views.dashboard_admin, name='dashboard_admin'),
    path('dashboard/hr-personnel/', views.dashboard_hr_personnel, name='dashboard_hr_personnel'),
    path('dashboard/content-publisher/', views.dashboard_content_publisher, name='dashboard_content_publisher'),

        # Admin Management URLs
    path('admin/users/create/', views.admin_create_user, name='admin_create_user'),
    path('admin/users/<int:user_id>/edit/', views.admin_edit_user, name='admin_edit_user'),
    path('admin/users/<int:user_id>/delete/', views.admin_delete_user, name='admin_delete_user'),
    path('admin/users/<int:user_id>/reset-password/', views.admin_reset_password, name='admin_reset_password'),
    path('admin/users/<int:user_id>/quick-update-role/', views.admin_quick_update_role, name='admin_quick_update_role'),
    path('admin/bulk-action/', views.admin_bulk_action, name='admin_bulk_action'),

        # Content Publisher URLs
    path('content-publisher/content/', views.content_list, name='content_list'),
    path('content-publisher/content/create/', views.content_create, name='content_create'),
    path('content-publisher/content/<int:content_id>/edit/', views.content_edit, name='content_edit'),
    path('content-publisher/content/<int:content_id>/delete/', views.content_delete, name='content_delete'),
    path('content-publisher/content/<int:content_id>/publish/', views.content_publish, name='content_publish'),
    path('content-publisher/media/<int:media_id>/delete/', views.media_delete, name='media_delete'),
    path('content-publisher/categories/', views.category_manage, name='category_manage'),

        # Announcements URLs
    path('end-user/announcements/', views.announcement_page, name='announcement_page'),
    path('end-user/announcements/mark-read/<int:content_id>/', views.mark_announcement_read, name='mark_announcement_read'),
    path('end-user/announcements/mark-all-read/', views.mark_all_announcements_read, name='mark_all_announcements_read'),
    path('end-user/announcements/toggle-status/<int:announcement_id>/', views.toggle_read_status, name='toggle_read_status'),
    path('end-user/announcements/ajax-search/', views.ajax_announcement_search, name='ajax_announcement_search'),
    path('end-user/announcements/mark-as-read/<int:content_id>/', views.mark_announcement_read, name='mark_announcement_read'),
    path('end-user/announcements/get-unread-count/', views.get_unread_count, name='get_unread_count'),
    path('mark-news-read/<int:content_id>/', views.mark_news_read, name='mark_news_read'),

        # News URLs
    path('end-user/news/', views.news_page, name='news_page'),

        # HR_personnel URLs
    path("hr-personnel/view_full_calendar/", views.view_full_calendar, name="view_full_calendar"),

    path('upload-hr-document/', views.upload_hr_document, name='upload_hr_document'),
    path('delete-hr-document/<int:document_id>/', views.delete_hr_document, name='delete_hr_document'),
    path('download-hr-document/<int:document_id>/', views.download_hr_document, name='download_hr_document'),

    path('hr-personnel/calendar/', views.view_full_calendar, name='view_full_calendar'),
    path('hr-personnel/calendar/week/<str:start_date>/', views.week_calendar, name='week_calendar'),
    path('hr-personnel/event/create/', views.create_event, name='create_event'),
    path('hr-personnel/event/<int:event_id>/edit/', views.edit_event, name='edit_event'),
    path('hr-personnel/event/<int:event_id>/delete/', views.delete_event, name='delete_event'),
    path('hr-personnel/event/<int:event_id>/details/', views.event_details_json, name='event_details_json'),
    path('hr-personnel/events/json/', views.get_events_json, name='get_events_json'),
    path('get-events-json/', views.get_events_json, name='get_events_json'),
    path('hr-personnel/delete-event/<int:event_id>/', views.delete_event_from_dashboard, name='delete_event_dashboard'),

    path('calendar/', views.calendar_view, name='calendar_view'),
    
    # Event API endpoints
    path('events/json/', views.get_events_json, name='get_events_json'),
    path('events/<int:event_id>/json/', views.event_details_json, name='event_details_json'),
    
    # Event list and detail views
    path('events/', views.event_list_view, name='event_list'),
    path('events/<int:event_id>/', views.event_detail_view, name='event_detail'),

    path('documents/', views.document_list, name='document_list'),
    path('documents/upload/', views.upload_document, name='upload_document'),
    path('documents/download/<int:document_id>/', views.download_document, name='download_document'),

    #People URLs
    path('people/', views.people_directory, name='people_directory'),
    
    # Inspiration URLs
    path('hr-personnel/inspiration/manage/', views.manage_inspiration, name='manage_inspiration'),
    path('api/inspiration/', views.get_inspiration_data, name='get_inspiration_data'),    
]