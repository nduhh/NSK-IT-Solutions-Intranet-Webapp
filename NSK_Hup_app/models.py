from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.text import slugify
from django.utils import timezone


# In your models.py, update the Profile class:
class Profile(models.Model):
    ROLE_CHOICES = [
        ('end-user', 'End User'),
        ('admin', 'Admin'),
        ('hr-personnel', 'HR Personnel'),
        ('content-publisher', 'Content Publisher'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    department = models.CharField(max_length=100, blank=True, null=True)
    role = models.CharField(
        max_length=30, 
        choices=ROLE_CHOICES, 
        default='end-user'
    )
    
    def __str__(self):
        return f"{self.user.get_full_name()} - {self.role}"
    
    def get_user_role(self):
        return self.role
    
    def get_user_role_display(self):  # ADD THIS METHOD
        """Get the human-readable role name"""
        return dict(self.ROLE_CHOICES).get(self.role, self.role)
    
    def get_user_department(self):
        return self.department
    
    def is_hr_personnel(self):
        return self.role == 'hr-personnel'
    
    def is_content_publisher(self):
        return self.role == 'content-publisher'
    
    def is_admin(self):
        return self.role == 'admin'

# Signal to automatically create Profile when User is created
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Create profile when a new User is created"""
    if created:
        Profile.objects.get_or_create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Save profile when User is saved"""
    try:
        instance.profile.save()
    except Profile.DoesNotExist:
        # This shouldn't happen with the create_user_profile signal
        Profile.objects.create(user=instance)

# Content Management Models
class Category(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name_plural = "Categories"

class Content(models.Model):
    CONTENT_TYPES = [
        ('news', 'News'),
        ('announcement', 'Announcement'),
        ('article', 'Article'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]
    
    title = models.CharField(max_length=200)
    content = models.TextField(max_length=10000)
    content_type = models.CharField(max_length=20, choices=CONTENT_TYPES, default='news')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    published_date = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    views = models.PositiveIntegerField(default=0)
    
    # SEO fields
    slug = models.SlugField(unique=True, blank=True)
    meta_description = models.TextField(blank=True)
    
    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            slug = base_slug
            counter = 1
            while Content.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        
        if self.status == 'published' and not self.published_date:
            self.published_date = timezone.now()
        
        super().save(*args, **kwargs)
    
    # Add these methods for announcement read tracking
    def is_read_by(self, user):
        """Check if a user has read this content (for announcements)"""
        if self.content_type == 'announcement':
            return self.contentread_set.filter(user=user).exists()
        return True  # For other content types, assume read
    
    def mark_as_read(self, user):
        """Mark content as read by a user (for announcements)"""
        if self.content_type == 'announcement':
            ContentRead.objects.get_or_create(content=self, user=user)
    
    def get_read_count(self):
        """Get number of users who have read this announcement"""
        if self.content_type == 'announcement':
            return self.contentread_set.count()
        return 0
    
    def get_read_users(self):
        """Get users who have read this announcement"""
        if self.content_type == 'announcement':
            return User.objects.filter(contentread__content=self)
        return User.objects.none()
    
    class Meta:
        ordering = ['-created_at']


# Add this after your Content model but before MediaFile model
class ContentRead(models.Model):
    """Track which users have read which content items (for announcements)"""
    content = models.ForeignKey(Content, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    read_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('content', 'user')
        verbose_name = "Content Read"
        verbose_name_plural = "Content Reads"
    
    def __str__(self):
        return f"{self.user.username} read {self.content.title}"


import os
from django.utils import timezone
from django.conf import settings

def static_images_upload_path(instance, filename):

    today = timezone.now().date()
    
    # Create unique filename to avoid collisions
    name, ext = os.path.splitext(filename)
    unique_name = f"{name}_{today.strftime('%Y%m%d_%H%M%S')}{ext}"
    
    # Return path relative to STATIC_ROOT
    return f"content_media/{today.year}/{today.month:02d}/{today.day:02d}/{unique_name}"

class MediaFile(models.Model):
    MEDIA_TYPES = [
        ('image', 'Image'),
        ('video', 'Video'),
        ('document', 'Document'),
    ]
    
    content = models.ForeignKey(Content, on_delete=models.CASCADE, related_name='media_files')
    file = models.FileField(upload_to=static_images_upload_path)  # Changed here
    file_type = models.CharField(max_length=20, choices=MEDIA_TYPES)
    caption = models.CharField(max_length=200, blank=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.file_type} - {self.file.name}"
    
    def get_file_extension(self):
        return self.file.name.split('.')[-1].lower()

class HRDocument(models.Model):
    DOCUMENT_TYPES = [
        ('policy', 'Policy'),
        ('procedure', 'Procedure'),
        ('form', 'Form'),
        ('report', 'Report'),
        ('sop', 'Standard Operating Procedure'),
        ('other', 'Other'),
    ]
    
    title = models.CharField(max_length=200)
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPES, default='policy')
    department = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='hr_documents/%Y/%m/%d/')
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.title
    
    def get_file_extension(self):
        return os.path.splitext(self.file.name)[1].lower()
    
def get_file_icon(self):
    """Get Font Awesome icon class based on file extension"""
    ext = self.get_file_extension()
    if ext in ['pdf']:
        return 'fas fa-file-pdf text-red-500'
    elif ext in ['doc', 'docx']:
        return 'fas fa-file-word text-blue-500'
    elif ext in ['xls', 'xlsx']:
        return 'fas fa-file-excel text-green-500'
    elif ext in ['jpg', 'jpeg', 'png', 'gif']:
        return 'fas fa-file-image text-purple-500'
    elif ext in ['zip', 'rar']:
        return 'fas fa-file-archive text-yellow-500'
    else:
        return 'fas fa-file-alt text-gray-500'
    
    def get_file_size(self):
        if self.file and hasattr(self.file, 'size'):
            size_kb = self.file.size / 1024
            if size_kb < 1024:
                return f"{size_kb:.1f} KB"
            else:
                size_mb = size_kb / 1024
                return f"{size_mb:.1f} MB"
        return "Unknown"

class HREvent(models.Model):
    EVENT_TYPES = [
        ('training', 'Training Session'),
        ('meeting', 'Meeting'),
        ('workshop', 'Workshop'),
        ('seminar', 'Seminar'),
        ('holiday', 'Company Holiday'),
        ('celebration', 'Celebration/Party'),
        ('interview', 'Interview Session'),
        ('other', 'Other'),
    ]
    
    PRIORITY_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    title = models.CharField(max_length=200)
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES, default='meeting')
    description = models.TextField()
    location = models.CharField(max_length=200)
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    organizer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organized_events')
    attendees = models.ManyToManyField(User, related_name='attended_events', blank=True)
    priority = models.CharField(max_length=20, choices=PRIORITY_LEVELS, default='medium')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['start_datetime']
    
    def __str__(self):
        return self.title
    
    def is_upcoming(self):
        return self.start_datetime > timezone.now()
    
    def is_ongoing(self):
        now = timezone.now()
        return self.start_datetime <= now <= self.end_datetime
    
    def duration_hours(self):
        duration = self.end_datetime - self.start_datetime
        return duration.total_seconds() / 3600
    
    def get_color_class(self):
        color_map = {
            'training': 'bg-blue-100 border-blue-300 text-blue-800',
            'meeting': 'bg-green-100 border-green-300 text-green-800',
            'workshop': 'bg-purple-100 border-purple-300 text-purple-800',
            'seminar': 'bg-orange-100 border-orange-300 text-orange-800',
            'holiday': 'bg-red-100 border-red-300 text-red-800',
            'celebration': 'bg-pink-100 border-pink-300 text-pink-800',
            'interview': 'bg-indigo-100 border-indigo-300 text-indigo-800',
            'other': 'bg-gray-100 border-gray-300 text-gray-800',
        }
        return color_map.get(self.event_type, 'bg-gray-100 border-gray-300 text-gray-800')
    
    def get_event_color(self):
        """Get color for calendar display based on event type"""
        color_map = {
            'training': '#3b82f6',      # Blue
            'meeting': '#10b981',       # Green
            'workshop': '#8b5cf6',      # Purple
            'seminar': '#f97316',       # Orange
            'holiday': '#ef4444',       # Red
            'celebration': '#ec4899',   # Pink
            'interview': '#6366f1',     # Indigo
            'other': '#6b7280',         # Gray
        }
        return color_map.get(self.event_type, '#6b7280')
    
    def get_priority_badge_color(self):
        """Get badge color based on priority"""
        color_map = {
            'low': 'bg-gray-100 text-gray-800',
            'medium': 'bg-yellow-100 text-yellow-800',
            'high': 'bg-orange-100 text-orange-800',
            'critical': 'bg-red-100 text-red-800',
        }
        return color_map.get(self.priority, 'bg-gray-100 text-gray-800')
    
    def get_event_type_badge_color(self):
        """Get badge color based on event type"""
        color_map = {
            'training': 'bg-blue-100 text-blue-800',
            'meeting': 'bg-green-100 text-green-800',
            'workshop': 'bg-purple-100 text-purple-800',
            'seminar': 'bg-orange-100 text-orange-800',
            'holiday': 'bg-red-100 text-red-800',
            'celebration': 'bg-pink-100 text-pink-800',
            'interview': 'bg-indigo-100 text-indigo-800',
            'other': 'bg-gray-100 text-gray-800',
        }
        return color_map.get(self.event_type, 'bg-gray-100 text-gray-800')
    
    def get_event_type_border_color(self):
        """Get border color based on event type"""
        color_map = {
            'training': 'border-blue-500',
            'meeting': 'border-green-500',
            'workshop': 'border-purple-500',
            'seminar': 'border-orange-500',
            'holiday': 'border-red-500',
            'celebration': 'border-pink-500',
            'interview': 'border-indigo-500',
            'other': 'border-gray-500',
        }
        return color_map.get(self.event_type, 'border-gray-500')
    
    def get_event_time_range(self):
        """Format time range for display"""
        start_time = self.start_datetime.strftime('%I:%M %p').lstrip('0')
        end_time = self.end_datetime.strftime('%I:%M %p').lstrip('0')
        return f"{start_time} - {end_time}"
    
    def get_event_date(self):
        """Format date for display"""
        return self.start_datetime.strftime('%B %d, %Y')

    def get_priority_color(self):
        color_map = {
            'low': 'bg-gray-100 text-gray-800',
            'medium': 'bg-yellow-100 text-yellow-800',
            'high': 'bg-orange-100 text-orange-800',
            'critical': 'bg-red-100 text-red-800',
        }
        return color_map.get(self.priority, 'bg-gray-100 text-gray-800')
    
    def get_event_time_range(self):
        """Format time range for display"""
        start_time = self.start_datetime.strftime('%I:%M %p').lstrip('0')
        end_time = self.end_datetime.strftime('%I:%M %p').lstrip('0')
        return f"{start_time} - {end_time}"
    
    def get_event_date(self):
        """Format date for display"""
        return self.start_datetime.strftime('%B %d, %Y')   

class Inspiration(models.Model):
    """Model for storing inspirational quotes (single record that can be edited)"""
    
    # Basic information
    subtitle = models.CharField(
        max_length=200,
        default="Words to power your day",
        help_text="Subtitle for the inspiration section"
    )
    
    quote_content = models.TextField(
        help_text="The inspirational quote text"
    )
    
    # Author information
    author_first_name = models.CharField(
        max_length=100,
        default="Steve",
        help_text="Author's first name"
    )
    
    author_last_name = models.CharField(
        max_length=100,
        default="Jobs",
        help_text="Author's last name"
    )
    
    author_title = models.CharField(
        max_length=100,
        default="Technology Visionary",
        help_text="Author's title or description"
    )
    
    # Author icon options
    ICON_CHOICES = [
        ('user', 'User Icon (fas fa-user)'),
        ('quote-left', 'Quote Icon (fas fa-quote-left)'),
        ('lightbulb', 'Lightbulb (fas fa-lightbulb)'),
        ('star', 'Star (fas fa-star)'),
        ('fire', 'Fire (fas fa-fire)'),
        ('heart', 'Heart (fas fa-heart)'),
        ('rocket', 'Rocket (fas fa-rocket)'),
        ('trophy', 'Trophy (fas fa-trophy)'),
        ('crown', 'Crown (fas fa-crown)'),
        ('medal', 'Medal (fas fa-medal)'),
    ]
    
    author_icon = models.CharField(
        max_length=50,
        choices=ICON_CHOICES,
        default='user',
        help_text="Icon to display for the author"
    )
    
    # Settings
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this inspiration is currently displayed"
    )
    
    # Meta information
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_inspirations'
    )
    
    last_updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='updated_inspirations'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Company name (can be customized)
    company_name = models.CharField(
        max_length=100,
        default="NSK IT Solutions",
        help_text="Company name to include in the quote"
    )
    
    class Meta:
        verbose_name = "Inspiration"
        verbose_name_plural = "Inspiration"
        
    def __str__(self):
        return f"Inspiration by {self.author_full_name}"
    
    @property
    def author_full_name(self):
        """Get author's full name"""
        return f"{self.author_first_name} {self.author_last_name}"
    
    @property
    def icon_class(self):
        """Get the FontAwesome icon class"""
        icon_map = {
            'user': 'fas fa-user',
            'quote-left': 'fas fa-quote-left',
            'lightbulb': 'fas fa-lightbulb',
            'star': 'fas fa-star',
            'fire': 'fas fa-fire',
            'heart': 'fas fa-heart',
            'rocket': 'fas fa-rocket',
            'trophy': 'fas fa-trophy',
            'crown': 'fas fa-crown',
            'medal': 'fas fa-medal',
        }
        return icon_map.get(self.author_icon, 'fas fa-user')
    
    @property
    def formatted_quote(self):
        """Format the quote with company name if placeholder exists"""
        company_placeholder = "<span class=\"font-bold text-white\">NSK IT Solutions</span>"
        return self.quote_content.replace("{company}", company_placeholder)
    
    @classmethod
    def get_current(cls):
        """Get the current active inspiration, create default if none exists"""
        try:
            inspiration = cls.objects.filter(is_active=True).first()
            if not inspiration:
                # Create default inspiration
                inspiration = cls.create_default()
            return inspiration
        except:
            # In case of database issues, return a default instance
            return cls.create_default()
    
    @classmethod
    def create_default(cls):
        """Create a default inspiration instance"""
        default_data = {
            'subtitle': 'Words to power your day',
            'quote_content': 'At {company}, we don\'t just build technology—we build bridges between innovation and reliability. Your dedication turns complex challenges into seamless solutions.',
            'author_first_name': 'Steve',
            'author_last_name': 'Jobs',
            'author_title': 'Technology Visionary',
            'author_icon': 'user',
            'company_name': 'NSK IT Solutions',
            'is_active': True,
        }
        
        # Try to get first user as creator
        from django.contrib.auth.models import User
        try:
            user = User.objects.first()
            if user:
                default_data['created_by'] = user
                default_data['last_updated_by'] = user
        except:
            pass
        
        return cls(**default_data)        
            