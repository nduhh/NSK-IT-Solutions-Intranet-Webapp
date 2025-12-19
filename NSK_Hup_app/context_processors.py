# context_processors.py
from django.utils import timezone
from datetime import timedelta
from django.db.models import Count, Q
from .models import Content, ContentRead

def unread_counts(request):
    """
    Add unread counts to ALL templates
    """
    if request.user.is_authenticated:
        try:
            # Get unread news count (items not marked as read by current user)
            unread_news_count = Content.objects.filter(
                content_type='news',
                status='published',
                published_date__gte=timezone.now() - timedelta(days=30)
            ).exclude(
                contentread__user=request.user
            ).count()
            
            # Get unread announcements count
            unread_announcements_count = Content.objects.filter(
                content_type='announcement',
                status='published',
                published_date__gte=timezone.now() - timedelta(days=30)
            ).exclude(
                contentread__user=request.user
            ).count()
            
            return {
                'unread_news_count': unread_news_count,
                'unread_announcements_count': unread_announcements_count,
            }
        except Exception as e:
            # Log error for debugging
            print(f"Error in unread_counts context processor: {e}")
            # Return test values for debugging
            return {
                'unread_news_count': 5,  # Test with 5 unread news
                'unread_announcements_count': 3,  # Test with 3 unread announcements
            }
    
    return {
        'unread_news_count': 0,
        'unread_announcements_count': 0,
    }