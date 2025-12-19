# views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpRequest, JsonResponse
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db import transaction
from django.utils.text import slugify
from django.shortcuts import render
from .models import Content
from django.db.models import Q, Count 
from django.utils import timezone
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import mimetypes
import os 
from datetime import datetime, timedelta
from django.http import JsonResponse,FileResponse
from django.views.decorators.http import require_POST
# views.py - Add this import
from django.template.loader import render_to_string
from .forms import HREventForm
# Import your models
from .models import Profile, Content, Category, MediaFile, ContentRead,HREvent,Inspiration
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from .forms import InspirationForm 


def index(request: HttpRequest):
    return redirect('login')

def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            login(request, user)
            # Get user role from profile
            user_role = user.profile.get_user_role()

            redirect_url = f"dashboard_{user_role.replace('-', '_')}"
            print(f"DEBUG: Redirecting to: {redirect_url}")
            
            return redirect(redirect_url)
        else:
            messages.error(request, "Invalid email or password")
    
    return render(request, 'pages/Auth/login.html')

def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully!")
    return redirect('login')

def signup_view(request):
    if request.method == "POST":
        name = request.POST.get("name")
        surname = request.POST.get("surname")
        department = request.POST.get("department")
        email = request.POST.get("email")
        password = request.POST.get("password")
        confirmPassword = request.POST.get("confirmPassword")
        
        # Check if passwords match
        if password != confirmPassword:
            messages.error(request, "Passwords do not match")
            return render(request, 'pages/Auth/signup.html')
        
        # Check if user already exists
        if User.objects.filter(username=email).exists():
            messages.error(request, "Email already registered.")
            return render(request, 'pages/Auth/signup.html')
        
        try:
            # Create user - profile will be created automatically by signal
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=name,
                last_name=surname
            )
            
            # Update the profile's department (profile exists due to signal)
            user.profile.department = department
            user.profile.save()
            
            messages.success(request, "Account created successfully! Please log in.")
            return redirect("login")
            
        except Exception as e:
            messages.error(request, f"Error creating account: {str(e)}")
            # Clean up user if creation failed
            if 'user' in locals():
                user.delete()
            return render(request, 'pages/Auth/signup.html')
    
    return render(request, 'pages/Auth/signup.html')

# Dashboard views for different roles
@login_required
def dashboard_end_user_news(request):
    # Get recent content for end users
    recent_content = Content.objects.filter(
        status='published'
    ).order_by('-published_date')[:10]
    
    return render(request, 'pages/Dashboard/end_user.html', {
        'user': request.user,
        'role': 'end-user',
        'recent_content': recent_content
    })



# Admin required decorator
def admin_required(function=None):
    """Decorator for views that checks if the user is an admin"""
    def check_admin(user):
        return hasattr(user, 'profile') and user.profile.is_admin()
    
    actual_decorator = user_passes_test(
        check_admin,
        login_url='/login/',
        redirect_field_name=None
    )
    if function:
        return actual_decorator(function)
    return actual_decorator

# Content Publisher required decorator
def content_publisher_required(function=None):
    """Decorator for views that checks if the user is a content publisher"""
    def check_content_publisher(user):
        return hasattr(user, 'profile') and user.profile.is_content_publisher()
    
    actual_decorator = user_passes_test(
        check_content_publisher,
        login_url='/login/',
        redirect_field_name=None
    )
    if function:
        return actual_decorator(function)
    return actual_decorator

# Admin Dashboard with Full User Management
@login_required
@admin_required
def dashboard_admin(request):
    # Get all users with their profiles
    users = User.objects.select_related('profile').all().order_by('-date_joined')
    
    # Get filter parameters
    role_filter = request.GET.get('role', '')
    search_query = request.GET.get('search', '')
    
    # Apply filters
    if role_filter:
        users = users.filter(profile__role=role_filter)
    
    if search_query:
        users = users.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(profile__department__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'pages/Dashboard/admin.html', {
        'user': request.user,
        'role': 'admin',
        'page_obj': page_obj,
        'ROLE_CHOICES': Profile.ROLE_CHOICES,
        'current_role_filter': role_filter,
        'search_query': search_query
    })

# Create User with Full Control
@login_required
@admin_required
def admin_create_user(request):
    if request.method == "POST":
        try:
            email = request.POST.get('email')
            first_name = request.POST.get('first_name')
            last_name = request.POST.get('last_name')
            department = request.POST.get('department')
            role = request.POST.get('role', 'end-user')
            password = request.POST.get('password')
            
            # Check if user already exists
            if User.objects.filter(username=email).exists():
                messages.error(request, "User with this email already exists!")
                return redirect('admin_create_user')
            
            # Create user - profile will be created automatically by signal
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                is_staff=False,
                is_superuser=False
            )
            
            # Update profile (created by signal)
            user.profile.department = department
            user.profile.role = role
            user.profile.save()
            
            messages.success(request, f"User {user.get_full_name()} created successfully!")
            return redirect('dashboard_admin')
            
        except Exception as e:
            messages.error(request, f"Error creating user: {str(e)}")
    
    return render(request, 'pages/Admin/create_user.html', {
        'user': request.user,
        'ROLE_CHOICES': Profile.ROLE_CHOICES
    })

# Edit User with Full Control
@login_required
@admin_required
def admin_edit_user(request, user_id):
    user_to_edit = get_object_or_404(User, id=user_id)
    
    if request.method == "POST":
        try:
            # Update user basic info
            user_to_edit.first_name = request.POST.get('first_name', user_to_edit.first_name)
            user_to_edit.last_name = request.POST.get('last_name', user_to_edit.last_name)
            user_to_edit.email = request.POST.get('email', user_to_edit.email)
            user_to_edit.username = request.POST.get('email', user_to_edit.username)
            user_to_edit.is_active = 'is_active' in request.POST  # Activate/deactivate users
            user_to_edit.save()
            
            # Update profile
            profile = user_to_edit.profile
            profile.department = request.POST.get('department', profile.department)
            profile.role = request.POST.get('role', profile.role)
            profile.save()
            
            messages.success(request, f"User {user_to_edit.get_full_name()} updated successfully!")
            return redirect('dashboard_admin')
            
        except Exception as e:
            messages.error(request, f"Error updating user: {str(e)}")
    
    return render(request, 'pages/Admin/edit_user.html', {
        'user': request.user,
        'edit_user': user_to_edit,
        'ROLE_CHOICES': Profile.ROLE_CHOICES
    })

# Delete User
@login_required
@admin_required
def admin_delete_user(request, user_id):
    if request.method == "POST":
        try:
            user_to_delete = get_object_or_404(User, id=user_id)
            
            # Prevent admin from deleting themselves
            if user_to_delete == request.user:
                messages.error(request, "You cannot delete your own account!")
                return redirect('dashboard_admin')
            
            user_name = user_to_delete.get_full_name()
            user_to_delete.delete()
            
            messages.success(request, f"User {user_name} deleted successfully!")
            return redirect('dashboard_admin')
            
        except Exception as e:
            messages.error(request, f"Error deleting user: {str(e)}")
    
    return redirect('dashboard_admin')

# Reset Password
@login_required
@admin_required
def admin_reset_password(request, user_id):
    if request.method == "POST":
        try:
            user = get_object_or_404(User, id=user_id)
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')
            
            if new_password != confirm_password:
                messages.error(request, "Passwords do not match!")
                return redirect('admin_edit_user', user_id=user_id)
            
            if len(new_password) < 8:
                messages.error(request, "Password must be at least 8 characters long!")
                return redirect('admin_edit_user', user_id=user_id)
            
            user.set_password(new_password)
            user.save()
            
            messages.success(request, f"Password for {user.get_full_name()} reset successfully!")
            return redirect('dashboard_admin')
            
        except Exception as e:
            messages.error(request, f"Error resetting password: {str(e)}")
    
    return redirect('dashboard_admin')

# Quick Update Role
@login_required
@admin_required
def admin_quick_update_role(request, user_id):
    if request.method == "POST":
        try:
            user = get_object_or_404(User, id=user_id)
            new_role = request.POST.get('role')
            
            if new_role in dict(Profile.ROLE_CHOICES):
                user.profile.role = new_role
                user.profile.save()
                messages.success(request, f"Role updated successfully for {user.get_full_name()}!")
            else:
                messages.error(request, "Invalid role selected!")
                
        except Exception as e:
            messages.error(request, f"Error updating role: {str(e)}")
    
    return redirect('dashboard_admin')

# Bulk Actions
@login_required
@admin_required
def admin_bulk_action(request):
    if request.method == "POST":
        try:
            user_ids = request.POST.getlist('user_ids')
            action = request.POST.get('bulk_action')
            
            if not user_ids:
                messages.error(request, "No users selected!")
                return redirect('dashboard_admin')
            
            users = User.objects.filter(id__in=user_ids)
            
            if action == 'delete':
                # Don't allow deleting yourself
                users = users.exclude(id=request.user.id)
                count = users.count()
                users.delete()
                messages.success(request, f"Successfully deleted {count} users!")
                
            elif action == 'deactivate':
                users.update(is_active=False)
                messages.success(request, f"Successfully deactivated {users.count()} users!")
                
            elif action == 'activate':
                users.update(is_active=True)
                messages.success(request, f"Successfully activated {users.count()} users!")
                
            elif action.startswith('role_'):
                role = action.replace('role_', '')
                for user in users:
                    user.profile.role = role
                    user.profile.save()
                messages.success(request, f"Successfully updated roles for {users.count()} users!")
            
        except Exception as e:
            messages.error(request, f"Error performing bulk action: {str(e)}")
    
    return redirect('dashboard_admin')

# Content Publisher Dashboard
@login_required
@content_publisher_required
def dashboard_content_publisher(request):
    # Get content statistics
    total_content = Content.objects.filter(author=request.user).count()
    published_content = Content.objects.filter(author=request.user, status='published').count()
    draft_content = Content.objects.filter(author=request.user, status='draft').count()
    
    # Get recent content
    recent_content = Content.objects.filter(author=request.user).order_by('-created_at')[:5]
    
    return render(request, 'pages/Dashboard/content_publisher.html', {
        'user': request.user,
        'role': 'content-publisher',
        'total_content': total_content,
        'published_content': published_content,
        'draft_content': draft_content,
        'recent_content': recent_content
    })

# Content Management Views
@login_required
@content_publisher_required
def content_list(request):
    content_type_filter = request.GET.get('type', '')
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    
    # Start with user's content
    content_list = Content.objects.filter(author=request.user)
    
    # Apply filters
    if content_type_filter:
        content_list = content_list.filter(content_type=content_type_filter)
    
    if status_filter:
        content_list = content_list.filter(status=status_filter)
    
    if search_query:
        content_list = content_list.filter(
            Q(title__icontains=search_query) |
            Q(content__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(content_list.order_by('-created_at'), 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'pages/Content/content_list.html', {
        'user': request.user,
        'page_obj': page_obj,
        'content_types': Content.CONTENT_TYPES,
        'status_choices': Content.STATUS_CHOICES,
        'current_type_filter': content_type_filter,
        'current_status_filter': status_filter,
        'search_query': search_query
    })

@login_required
@content_publisher_required
def content_create(request):
    if request.method == "POST":
        try:
            title = request.POST.get('title')
            content_text = request.POST.get('content')
            content_type = request.POST.get('content_type', 'news')
            category_id = request.POST.get('category')
            status = request.POST.get('status', 'draft')
            meta_description = request.POST.get('meta_description', '')
            
            # Create content
            content = Content.objects.create(
                title=title,
                content=content_text,
                content_type=content_type,
                author=request.user,
                status=status,
                meta_description=meta_description
            )
            
            # Handle category
            if category_id:
                try:
                    category = Category.objects.get(id=category_id)
                    content.category = category
                    content.save()
                except Category.DoesNotExist:
                    pass
            
            # Handle file uploads
            files = request.FILES.getlist('media_files')
            for file in files:
                # Determine file type
                file_extension = file.name.split('.')[-1].lower()
                if file_extension in ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg']:
                    file_type = 'image'
                elif file_extension in ['mp4', 'avi', 'mov', 'wmv', 'mkv', 'flv']:
                    file_type = 'video'
                elif file_extension in ['pdf', 'doc', 'docx', 'txt', 'xls', 'xlsx', 'ppt', 'pptx']:
                    file_type = 'document'
                else:
                    file_type = 'document'
                
                MediaFile.objects.create(
                    content=content,
                    file=file,
                    file_type=file_type,
                    uploaded_by=request.user
                )
            
            messages.success(request, f"Content '{title}' created successfully!")
            return redirect('content_list')
            
        except Exception as e:
            messages.error(request, f"Error creating content: {str(e)}")
    
    categories = Category.objects.all()
    return render(request, 'pages/Content/content_create.html', {
        'user': request.user,
        'categories': categories,
        'content_types': Content.CONTENT_TYPES,
        'status_choices': Content.STATUS_CHOICES
    })

@login_required
@content_publisher_required
def content_edit(request, content_id):
    content = get_object_or_404(Content, id=content_id)

    
    if request.method == "POST":
        try:
            content.title = request.POST.get('title', content.title)
            content.content = request.POST.get('content', content.content)
            content.content_type = request.POST.get('content_type', content.content_type)
            content.status = request.POST.get('status', content.status)
            content.meta_description = request.POST.get('meta_description', content.meta_description)
            
            # Handle category
            category_id = request.POST.get('category')
            if category_id:
                try:
                    category = Category.objects.get(id=category_id)
                    content.category = category
                except Category.DoesNotExist:
                    content.category = None
            else:
                content.category = None
            
            content.save()
            
            # Handle new file uploads
            files = request.FILES.getlist('media_files')
            for file in files:
                file_extension = file.name.split('.')[-1].lower()
                if file_extension in ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg']:
                    file_type = 'image'
                elif file_extension in ['mp4', 'avi', 'mov', 'wmv', 'mkv', 'flv']:
                    file_type = 'video'
                elif file_extension in ['pdf', 'doc', 'docx', 'txt', 'xls', 'xlsx', 'ppt', 'pptx']:
                    file_type = 'document'
                else:
                    file_type = 'document'
                
                MediaFile.objects.create(
                    content=content,
                    file=file,
                    file_type=file_type,
                    uploaded_by=request.user
                )
            
            messages.success(request, f"Content '{content.title}' updated successfully!")
            return redirect('content_list')
            
        except Exception as e:
            messages.error(request, f"Error updating content: {str(e)}")
    
    categories = Category.objects.all()
    return render(request, 'pages/Content/content_edit.html', {
        'user': request.user,
        'content': content,
        'categories': categories,
        'content_types': Content.CONTENT_TYPES,
        'status_choices': Content.STATUS_CHOICES
    })

@login_required
@content_publisher_required
def content_delete(request, content_id):
    if request.method == "POST":
        try:
            content = get_object_or_404(Content, id=content_id, author=request.user)
            title = content.title
            content.delete()
            
            messages.success(request, f"Content '{title}' deleted successfully!")
            return redirect('content_list')
            
        except Exception as e:
            messages.error(request, f"Error deleting content: {str(e)}")
    
    return redirect('content_list')

@login_required
@content_publisher_required
def content_publish(request, content_id):
    if request.method == "POST":
        try:
            content = get_object_or_404(Content, id=content_id, author=request.user)
            content.status = 'published'
            content.save()
            
            messages.success(request, f"Content '{content.title}' published successfully!")
            return redirect('content_list')
            
        except Exception as e:
            messages.error(request, f"Error publishing content: {str(e)}")
    
    return redirect('content_list')

@login_required
@content_publisher_required
def media_delete(request, media_id):
    if request.method == "POST":
        try:
            media_file = get_object_or_404(MediaFile, id=media_id)
            # Check if the user owns the content that this media belongs to
            if media_file.content.author == request.user:
                content_id = media_file.content.id
                media_file.delete()
                messages.success(request, "Media file deleted successfully!")
                return redirect('content_edit', content_id=content_id)
            else:
                messages.error(request, "You don't have permission to delete this media file.")
                
        except Exception as e:
            messages.error(request, f"Error deleting media file: {str(e)}")
    
    return redirect('content_list')

@login_required
@content_publisher_required
def category_manage(request):
    if request.method == "POST":
        try:
            if 'add_category' in request.POST:
                name = request.POST.get('name')
                description = request.POST.get('description', '')
                
                if name:
                    Category.objects.create(name=name, description=description)
                    messages.success(request, f"Category '{name}' created successfully!")
                
            elif 'delete_category' in request.POST:
                category_id = request.POST.get('category_id')
                category = get_object_or_404(Category, id=category_id)
                category_name = category.name
                category.delete()
                messages.success(request, f"Category '{category_name}' deleted successfully!")
                
        except Exception as e:
            messages.error(request, f"Error managing categories: {str(e)}")
    
    categories = Category.objects.all()
    return render(request, 'pages/Content/category_manage.html', {
        'user': request.user,
        'categories': categories
    })

@login_required
def dashboard_end_user(request):
    # Get ONLY news content from database
    news_content = Content.objects.filter(
        content_type='news',
        status='published'
    ).order_by('-published_date')[:5]
    
    # Get inspiration data - FIXED: Use the helper function properly
    inspiration_context = get_inspiration_context()  # This returns a dict
    
    # Attach first image URL to each news item
    for news in news_content:
        first_image = news.media_files.filter(file_type='image').first()
        news.image_url = first_image.file.url if first_image else None

    # Create context dictionary
    context = {
        'user': request.user,
        'role': 'end-user',
        'news_content': news_content,
    }
    
    # Merge inspiration context with main context
    context.update(inspiration_context)
    
    return render(request, 'pages/Dashboard/end_user.html', context)

@login_required
def news_page(request):
    """Display news in a split-pane layout with master-detail view"""
    
    # Get all published news
    news_articles = Content.objects.filter(
        content_type='news',
        status='published'
    ).order_by('-published_date')

    # Get read news IDs for current user
    read_news_ids = ContentRead.objects.filter(
        user=request.user,
        content__content_type='news',
        content__status='published'
    ).values_list('content_id', flat=True)
    
    # Get unique categories for news
    categories = Category.objects.filter(
        content__content_type='news',
        content__status='published'
    ).distinct()
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        # Split search query into individual words
        search_terms = search_query.split()
        
        # Start with an empty Q object
        search_filter = Q()
        
        # Add filters for each search term (OR logic for better matching)
        for term in search_terms:
            if term:  # Skip empty terms
                search_filter |= (
                    Q(title__icontains=term) |
                    Q(content__icontains=term) |
                    Q(author__first_name__icontains=term) |
                    Q(author__last_name__icontains=term) |
                    Q(category__name__icontains=term)
                )
        
        news_articles = news_articles.filter(search_filter)
    
    # Get statistics
    total_news = Content.objects.filter(
        content_type='news',
        status='published'
    ).count()
    
    # Calculate this month's news
    today = timezone.now()
    first_day_of_month = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    this_month_news = Content.objects.filter(
        content_type='news',
        status='published',
        published_date__gte=first_day_of_month
    ).count()
    
    active_authors_count = User.objects.filter(
        content__content_type='news',
        content__status='published'
    ).distinct().count()
    
    categories_count = categories.count()
    
    # Calculate unread news count
    unread_news_count = news_articles.exclude(id__in=read_news_ids).count()
    
    # Get selected news for detail view
    selected_news_id = request.GET.get('selected')
    selected_news = None
    related_news = []
    
    if selected_news_id:
        try:
            selected_news = Content.objects.get(
                id=selected_news_id,
                content_type='news',
                status='published'
            )
            
            # Get all media for selected news
            selected_news.images = selected_news.media_files.filter(file_type='image')
            selected_news.documents = selected_news.media_files.filter(file_type='document')
            
            # Get first image URL
            first_image = selected_news.images.first()
            selected_news.clean_url = first_image.file.url.replace("/NSK_Hup_app", "") if first_image else None

            
            # Get related news (same category, excluding current)
            if selected_news.category:
                related_news = Content.objects.filter(
                    content_type='news',
                    status='published',
                    category=selected_news.category
                ).exclude(id=selected_news.id).order_by('-published_date')[:2]
                
                # Attach first image to related news
                for related in related_news:
                    first_image = related.media_files.filter(file_type='image').first()
                    related.image_url = first_image.file.url if first_image else None

            
            # Mark as read when viewing detail
            if selected_news.id not in read_news_ids:
                ContentRead.objects.get_or_create(
                    content=selected_news,
                    user=request.user
                )
            
        except Content.DoesNotExist:
            selected_news = None
    
    # Attach first image URL to each news item in list
    for news in news_articles:
        news.is_read_by_current_user = news.id in read_news_ids
        first_image = news.media_files.filter(file_type='image').first()
        news.image_url = first_image.file.url if first_image else None

    
    # Check if it's an AJAX request for search
    if request.GET.get('ajax') == '1':
        # For AJAX search, we need to return HTML with filtered results
        # We'll create a paginator with all filtered results for AJAX
        context = {
            'page_obj': news_articles,  # Pass all filtered articles
            'selected_news': selected_news,
            'search_query': search_query,
            'total_news': total_news,
            'unread_news_count': unread_news_count,
        }
        return render(request, 'pages/News/news_list_partial.html', context)
    
    # Regular pagination for non-AJAX requests
    paginator = Paginator(news_articles, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'pages/News/news_page.html', {
        'page_obj': page_obj,
        'selected_news': selected_news,
        'related_news': related_news,
        'categories': categories,
        'total_news': total_news,
        'this_month_news': this_month_news,
        'active_authors_count': active_authors_count,
        'categories_count': categories_count,
        'user': request.user,
        'search_query': search_query,
        'unread_news_count': unread_news_count,
    })

@login_required
def announcement_page(request):
    """Display announcements in a split-pane layout with master-detail view"""
    
    # Get all published announcements
    announcements = Content.objects.filter(
        content_type='announcement',
        status='published'
    ).order_by('-published_date')
    
    # Get recent news for sidebar
    recent_news = Content.objects.filter(
        content_type='news',
        status='published'
    ).order_by('-published_date')[:10]
    
    # Get categories for announcements
    categories = Category.objects.filter(
        content__content_type='announcement',
        content__status='published'
    ).distinct()
    
    # Annotate each announcement with read status and get first image
    for announcement in announcements:
        # Check if user has read this announcement
        is_read = ContentRead.objects.filter(
            content=announcement,
            user=request.user
        ).exists()
        announcement.is_read_by_current_user = is_read
        announcement.read_count = announcement.contentread_set.count()
        
        first_image = announcement.media_files.filter(file_type='image').first()
        if first_image and hasattr(first_image, 'file') and first_image.file:
            announcement.clean_url = first_image.file.url.replace("/NSK_Hup_app", "") 
        else:
            announcement.clean_url = None
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        announcements = announcements.filter(
            Q(title__icontains=search_query) |
            Q(content__icontains=search_query) |
            Q(author__first_name__icontains=search_query) |
            Q(author__last_name__icontains=search_query)
        )
    
    # Category filter
    category_filter = request.GET.get('category', '')
    if category_filter:
        announcements = announcements.filter(category__name=category_filter)
    
    # Status filter (read/unread)
    status_filter = request.GET.get('status', '')
    if status_filter == 'unread':
        read_announcements = ContentRead.objects.filter(
            user=request.user,
            content__in=announcements
        ).values_list('content_id', flat=True)
        announcements = announcements.exclude(id__in=read_announcements)
    elif status_filter == 'read':
        read_announcements = ContentRead.objects.filter(
            user=request.user,
            content__in=announcements
        ).values_list('content_id', flat=True)
        announcements = announcements.filter(id__in=read_announcements)
    
    # Get statistics
    total_announcements = Content.objects.filter(
        content_type='announcement',
        status='published'
    ).count()
    
    read_count = ContentRead.objects.filter(
        content__content_type='announcement',
        content__status='published',
        user=request.user
    ).count()
    
    unread_count = total_announcements - read_count
    unread_announcements_count = total_announcements - read_count
    # Get today's announcements
    today = timezone.now().date()
    today_announcements = announcements.filter(
        published_date__date=today
    ).count()
    
    # Get selected announcement for detail view - ONLY if explicitly selected
    selected_announcement_id = request.GET.get('selected')
    selected_announcement = None
    
    if selected_announcement_id:
        try:
            selected_announcement = Content.objects.get(
                id=selected_announcement_id,
                content_type='announcement',
                status='published'
            )
            # Get all media for selected announcement
            selected_announcement.all_images = selected_announcement.media_files.filter(file_type='image')
            selected_announcement.all_documents = selected_announcement.media_files.filter(file_type='document')
            selected_announcement.is_read_by_current_user = ContentRead.objects.filter(
                content=selected_announcement,
                user=request.user
            ).exists()
            
            # Mark selected announcement as read when viewing
            if not selected_announcement.is_read_by_current_user:
                ContentRead.objects.get_or_create(
                    content=selected_announcement,
                    user=request.user
                )
        except Content.DoesNotExist:
            selected_announcement = None
    
    # Get active authors
    active_authors = User.objects.filter(
        content__content_type='announcement',
        content__status='published'
    ).annotate(
        announcement_count=Count('content')
    ).order_by('-announcement_count')[:5]
    
    # Pagination
    paginator = Paginator(announcements, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'pages/Announcement/announcement_page.html', {
        'announcements': announcements,
        'recent_news': recent_news,
        'selected_announcement': selected_announcement,
        'categories': categories,
        'total_announcements': total_announcements,
        'read_count': read_count,
        'unread_count': unread_count,
        'today_announcements': today_announcements,
        'active_authors': active_authors,
        'search_query': search_query,
        'category_filter': category_filter,
        'status_filter': status_filter,
        'user': request.user,
        'unread_announcements_count': unread_announcements_count,
        'has_selected_announcement': bool(selected_announcement_id)
    })

@login_required
def mark_announcement_read(request, content_id):
    """Mark a specific announcement as read via AJAX or regular POST"""
    if request.method == 'POST':
        try:
            announcement = get_object_or_404(Content, 
                id=content_id,
                content_type='announcement',
                status='published'
            )
            
            # Mark as read
            ContentRead.objects.get_or_create(
                content=announcement,
                user=request.user
            )
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': 'Announcement marked as read',
                    'read_count': announcement.contentread_set.count()
                })
            
            
            return redirect('announcement_page')
            
        except Content.DoesNotExist:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Announcement not found'
                }, status=404)
            
            messages.error(request, "Announcement not found!")
            return redirect('announcement_page')
    
    return redirect('announcement_page')

@login_required
def mark_all_announcements_read(request):
    """Mark all announcements as read for current user"""
    if request.method == 'POST':
        announcements = Content.objects.filter(
            content_type='announcement',
            status='published'
        )
        read_count = 0
        for announcement in announcements:
            if not ContentRead.objects.filter(content=announcement, user=request.user).exists():
                ContentRead.objects.get_or_create(
                    content=announcement,
                    user=request.user
                )
                read_count += 1
        
        messages.success(request, f"Marked {read_count} announcements as read!")
    
    return redirect('announcement_page')

@login_required
def toggle_read_status(request, announcement_id):
    """Toggle read/unread status for an announcement"""
    if request.method == 'POST':
        announcement = get_object_or_404(Content, 
            id=announcement_id,
            content_type='announcement',
            status='published'
        )
        
        if ContentRead.objects.filter(content=announcement, user=request.user).exists():
            # Mark as unread
            ContentRead.objects.filter(content=announcement, user=request.user).delete()
            messages.success(request, f"'{announcement.title}' marked as unread!")
        else:
            # Mark as read
            ContentRead.objects.get_or_create(
                content=announcement,
                user=request.user
            )
            messages.success(request, f"'{announcement.title}' marked as read!")
    
    return redirect('announcement_page')

# AJAX search endpoint for news
@login_required
def ajax_news_search(request):
    """AJAX endpoint for real-time news search"""
    if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        return JsonResponse({'error': 'Invalid request'}, status=400)
    
    search_query = request.GET.get('search', '')
    page = request.GET.get('page', 1)
    
    # Get filtered news
    news_articles = Content.objects.filter(
        content_type='news',
        status='published'
    ).order_by('-published_date')
    
    if search_query:
        search_terms = search_query.split()
        search_filter = Q()
        for term in search_terms:
            if term:
                search_filter |= (
                    Q(title__icontains=term) |
                    Q(content__icontains=term) |
                    Q(author__first_name__icontains=term) |
                    Q(author__last_name__icontains=term) |
                    Q(category__name__icontains=term)
                )
        news_articles = news_articles.filter(search_filter)
    
    # Attach first image URL to each news item
    for news in news_articles:
        first_image = news.media_files.filter(file_type='image').first()
        news.clean_url = first_image.file.url.replace("/NSK_Hup_app", "") if first_image else None
    
    # Pagination
    paginator = Paginator(news_articles, 15)
    try:
        page_obj = paginator.page(page)
    except:
        page_obj = paginator.page(1)
    
    # Render the partial template
    html = render_to_string('pages/News/news_list_partial.html', {
        'page_obj': page_obj,
        'search_query': search_query,
    })
    
    return JsonResponse({
        'html': html,
        'count': news_articles.count(),
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
        'current_page': page_obj.number,
        'total_pages': page_obj.paginator.num_pages
    })

@login_required
def get_unread_count(request):
    """Get unread announcement count for current user"""
    if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        return JsonResponse({'error': 'Invalid request'}, status=400)
    
    total_announcements = Content.objects.filter(
        content_type='announcement',
        status='published'
    ).count()
    
    read_count = ContentRead.objects.filter(
        content__content_type='announcement',
        content__status='published',
        user=request.user
    ).count()
    
    unread_count = total_announcements - read_count
    
    return JsonResponse({'unread_count': unread_count})

@login_required
def ajax_announcement_search(request):
    """AJAX endpoint for real-time announcement search"""
    if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        return JsonResponse({'error': 'Invalid request'}, status=400)
    
    search_query = request.GET.get('search', '').strip()
    selected_id = request.GET.get('selected')
    status_filter = request.GET.get('status')
    category_filter = request.GET.get('category')
    
    # Get all published announcements
    announcements = Content.objects.filter(
        content_type='announcement',
        status='published'
    ).order_by('-published_date')
    
    # Apply search filter if any
    if search_query:
        # Split search query into individual words
        search_terms = search_query.split()
        
        # Start with an empty Q object
        search_filter = Q()
        
        # Add filters for each search term (OR logic for better matching)
        for term in search_terms:
            if term:  # Skip empty terms
                search_filter |= (
                    Q(title__icontains=term) |
                    Q(content__icontains=term) |
                    Q(author__first_name__icontains=term) |
                    Q(author__last_name__icontains=term) |
                    Q(category__name__icontains=term)
                )
        
        announcements = announcements.filter(search_filter)
    
    # Apply additional filters if any
    if status_filter == 'unread':
        # Get announcements not read by current user
        read_announcements = ContentRead.objects.filter(
            user=request.user,
            content__in=announcements
        ).values_list('content_id', flat=True)
        announcements = announcements.exclude(id__in=read_announcements)
    elif status_filter == 'read':
        # Get announcements read by current user
        read_announcements = ContentRead.objects.filter(
            user=request.user,
            content__in=announcements
        ).values_list('content_id', flat=True)
        announcements = announcements.filter(id__in=read_announcements)
    
    if category_filter:
        announcements = announcements.filter(category__name=category_filter)
    
    # Get selected announcement
    selected_announcement = None
    if selected_id:
        try:
            selected_announcement = announcements.get(id=selected_id)
        except Content.DoesNotExist:
            pass
    
    # Add read status and read count to each announcement
    for announcement in announcements:
        announcement.is_read_by_current_user = ContentRead.objects.filter(
            content=announcement,
            user=request.user
        ).exists()
        announcement.read_count = ContentRead.objects.filter(content=announcement).count()
    
    # Calculate stats
    total_announcements = announcements.count()
    
    # Count unread announcements
    unread_count = 0
    for announcement in announcements:
        if not announcement.is_read_by_current_user:
            unread_count += 1
    
    # Render the announcement list HTML
    html = render_to_string('pages/Announcement/partials/announcement_list.html', {
        'announcements': announcements,
        'selected_announcement': selected_announcement,
        'search_query': search_query,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'request': request,
    })
    
    return JsonResponse({
        'html': html,
        'stats': {
            'total': total_announcements,
            'unread': unread_count,
        },
        'count': total_announcements
    })   


from django.template.loader import render_to_string

@login_required
def ajax_announcement_search(request):
    """AJAX endpoint for real-time announcement search"""
    if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        return JsonResponse({'error': 'Invalid request'}, status=400)
    
    search_query = request.GET.get('search', '').strip()
    selected_id = request.GET.get('selected')
    status_filter = request.GET.get('status')
    category_filter = request.GET.get('category')
    
    # Get all published announcements
    announcements = Content.objects.filter(
        content_type='announcement',
        status='published'
    ).order_by('-published_date')
    
    # Apply search filter if any
    if search_query:
        # Split search query into individual words
        search_terms = search_query.split()
        
        # Start with an empty Q object
        search_filter = Q()
        
        # Add filters for each search term (OR logic for better matching)
        for term in search_terms:
            if term:  # Skip empty terms
                search_filter |= (
                    Q(title__icontains=term) |
                    Q(content__icontains=term) |
                    Q(author__first_name__icontains=term) |
                    Q(author__last_name__icontains=term) |
                    Q(category__name__icontains=term)
                )
        
        announcements = announcements.filter(search_filter)
    
    # Apply additional filters if any
    if status_filter == 'unread':
        # Get announcements not read by current user
        read_announcements = ContentRead.objects.filter(
            user=request.user,
            content__in=announcements
        ).values_list('content_id', flat=True)
        announcements = announcements.exclude(id__in=read_announcements)
    elif status_filter == 'read':
        # Get announcements read by current user
        read_announcements = ContentRead.objects.filter(
            user=request.user,
            content__in=announcements
        ).values_list('content_id', flat=True)
        announcements = announcements.filter(id__in=read_announcements)
    
    if category_filter:
        announcements = announcements.filter(category__name=category_filter)
    
    # Get selected announcement
    selected_announcement = None
    if selected_id:
        try:
            selected_announcement = announcements.get(id=selected_id)
        except Content.DoesNotExist:
            pass
    
    # Add read status and read count to each announcement
    for announcement in announcements:
        announcement.is_read_by_current_user = ContentRead.objects.filter(
            content=announcement,
            user=request.user
        ).exists()
        announcement.read_count = ContentRead.objects.filter(content=announcement).count()
    
    # Calculate stats
    total_announcements = announcements.count()
    
    # Count unread announcements
    unread_count = 0
    for announcement in announcements:
        if not announcement.is_read_by_current_user:
            unread_count += 1
    
    # Render the announcement list HTML
    html = render_to_string('pages/Announcement/partials/announcement_list.html', {
        'announcements': announcements,
        'selected_announcement': selected_announcement,
        'search_query': search_query,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'request': request,
    })
    
    return JsonResponse({
        'html': html,
        'stats': {
            'total': total_announcements,
            'unread': unread_count,
        },
        'count': total_announcements
    })

@login_required
def mark_all_announcements_read(request):
    """Mark all announcements as read for current user"""
    if request.method == 'POST':
        try:
            announcements = Content.objects.filter(
                content_type='announcement',
                status='published'
            )
            read_count = 0
            for announcement in announcements:
                if not ContentRead.objects.filter(content=announcement, user=request.user).exists():
                    ContentRead.objects.get_or_create(
                        content=announcement,
                        user=request.user
                    )
                    read_count += 1
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': f'Marked {read_count} announcements as read!',
                    'read_count': read_count
                })
            
            messages.success(request, f"Marked {read_count} announcements as read!")
            return redirect('announcement_page')
            
        except Exception as e:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'error': str(e)}, status=500)
            
            messages.error(request, f"Error marking all as read: {str(e)}")
            return redirect('announcement_page')
    
    return redirect('announcement_page')

@login_required
def mark_news_read(request, content_id):
    """Mark a specific news article as read"""
    if request.method == 'POST':
        try:
            news = get_object_or_404(Content, 
                id=content_id,
                content_type='news',
                status='published'
            )
            
            # Mark as read
            ContentRead.objects.get_or_create(
                content=news,
                user=request.user
            )
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'message': 'News marked as read',
                    'read_count': news.contentread_set.count()
                })
            
            return JsonResponse({'success': True})
            
        except Content.DoesNotExist:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'News not found'
                }, status=404)
            
            return JsonResponse({'success': False})
    
    return JsonResponse({'success': False}) 

def view_full_calendar(request):
    return render(request, 'pages/HR_Personnel/view_full_calendar.html')




    
# views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import HRDocument, Profile
from django.utils import timezone

def is_hr_personnel(user):
    """Check if user is HR Personnel"""
    try:
        return user.profile.is_hr_personnel()
    except Profile.DoesNotExist:
        return False
@login_required
def dashboard_hr_personnel(request):
    """HR Personnel Dashboard View"""
    hr_documents = HRDocument.objects.all().order_by('-uploaded_at')
    
    # Get upcoming events (next 30 days)
    from datetime import datetime, timedelta
    from django.utils import timezone
    
    today = timezone.now()
    thirty_days_later = today + timedelta(days=30)
    
    upcoming_events = HREvent.objects.filter(
        start_datetime__gte=today,
        start_datetime__lte=thirty_days_later
    ).order_by('start_datetime')
    
    context = {
        'hr_documents': hr_documents,
        'upcoming_events': upcoming_events,
        'today': today.date(),
        'user': request.user,
    }
    return render(request, 'pages/Dashboard/hr_personnel.html', context)

# Add this function to handle event deletion
@login_required
@user_passes_test(is_hr_personnel, login_url='login')
@require_POST
def delete_event_from_dashboard(request, event_id):
    """Delete event from dashboard (AJAX)"""
    try:
        event = get_object_or_404(HREvent, id=event_id)
        
        # Check if user is the organizer or admin
        if event.organizer != request.user and not request.user.profile.is_admin():
            return JsonResponse({
                'success': False,
                'message': 'You are not authorized to delete this event.'
            })
        
        event_title = event.title
        event.delete()
        
        return JsonResponse({
            'success': True,
            'message': f'Event "{event_title}" deleted successfully!'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error deleting event: {str(e)}'
        })



@login_required
@user_passes_test(is_hr_personnel, login_url='login')
def upload_hr_document(request):
    """Handle HR Document Upload"""
    if request.method == 'POST':
        try:
            # Get form data
            title = request.POST.get('title')
            document_type = request.POST.get('document_type')
            department = request.POST.get('department')
            description = request.POST.get('description')
            uploaded_file = request.FILES.get('file')
            
            # Validate required fields
            if not all([title, document_type, department, uploaded_file]):
                messages.error(request, 'Please fill in all required fields.')
                return redirect('dashboard_hr_personnel')
            
            # Create HR Document
            hr_document = HRDocument(
                title=title,
                document_type=document_type,
                department=department,
                description=description,
                file=uploaded_file,
                uploaded_by=request.user
            )
            hr_document.save()
            
            messages.success(request, f'Document "{title}" uploaded successfully!')
            return redirect('dashboard_hr_personnel')
            
        except Exception as e:
            messages.error(request, f'Error uploading document: {str(e)}')
            return redirect('dashboard_hr_personnel')
    
    return redirect('dashboard_hr_personnel')

@login_required
@user_passes_test(is_hr_personnel, login_url='login')
def delete_hr_document(request, document_id):
    """Delete HR Document"""
    document = get_object_or_404(HRDocument, id=document_id)
    
    # Check if user is authorized to delete
    if document.uploaded_by != request.user and not request.user.profile.is_admin():
        messages.error(request, 'You are not authorized to delete this document.')
        return redirect('dashboard_hr_personnel')
    
    title = document.title
    document.delete()
    messages.success(request, f'Document "{title}" deleted successfully.')
    
    return redirect('dashboard_hr_personnel')

@login_required
@user_passes_test(is_hr_personnel, login_url='login')
def download_hr_document(request, document_id):
    """Download HR Document"""
    document = get_object_or_404(HRDocument, id=document_id)
    
    # Increment download count if you have that field
    # For now, just serve the file
    response = FileResponse(document.file.open(), as_attachment=True)
    response['Content-Disposition'] = f'attachment; filename="{document.title}{os.path.splitext(document.file.name)[1]}"'
    
    return response  

@login_required
def view_full_calendar(request):
    """Main HR Dashboard view with calendar"""
    # Get current week's events
    today = datetime.now().date()
    week_start = today - timedelta(days=today.weekday())  # Monday
    week_end = week_start + timedelta(days=4)  # Friday
    
    # Get events for the current week (Monday-Friday)
    events = HREvent.objects.filter(
        start_datetime__date__gte=week_start,
        start_datetime__date__lte=week_end
    ).order_by('start_datetime')
    
    # Prepare week days for the calendar header (Monday to Friday)
    week_days = []
    for i in range(5):
        day_date = week_start + timedelta(days=i)
        week_days.append({
            'name': day_date.strftime('%a'),
            'date': day_date.day,
            'full_date': day_date,
            'day_of_week': day_date.weekday()  # Monday=0
        })
    
    # Prepare hours for time labels (24 hours)
    hours = [''] + [f'{i}:00' for i in range(24)]
    
    # Prepare calendar events for display
    calendar_events = []
    for event in events:
        event_date = event.start_datetime.date()
        event_weekday = event_date.weekday()  # Monday=0, Sunday=6
        
        # Only show Monday-Friday events
        if event_weekday < 5:
            # Calculate top position based on start time (0-100%)
            start_hour = event.start_datetime.hour + event.start_datetime.minute / 60
            top_position = (start_hour / 24) * 100
            
            # Calculate height based on duration
            duration = event.end_datetime - event.start_datetime
            duration_hours = duration.total_seconds() / 3600
            height_percent = max((duration_hours / 24) * 100, 4)  # Minimum 4% height
            
            # Calculate left position based on weekday
            left_position = (event_weekday / 5) * 100
            
            # Time range for display
            start_time = event.start_datetime.strftime('%I:%M %p').lstrip('0')
            end_time = start_time
            
            calendar_events.append({
                'id': event.id,
                'title': event.title,
                'time_range': f'{start_time} - {end_time}',
                'location': event.location,
                'color_class': event.get_color_class(),
                'priority_class': event.get_priority_color(),
                'start_position': top_position,
                'duration_percent': height_percent,
                'day_position': left_position,
                'event_type': event.event_type,
                'organizer': event.organizer.get_full_name(),
            })
    
    context = {
        'user': request.user,
        'week_days': week_days,
        'hours': hours[:25],  # 24 hours + empty first cell
        'events': calendar_events,
        'horizontal_lines': [i*4.1666 for i in range(1, 24)],  # 24 horizontal lines
        'all_users': User.objects.all(),
    }
    return render(request, 'pages/HR_Personnel/view_full_calendar.html', context)

@login_required
def create_event(request):
    """Create new event"""
    if request.method == 'POST':
        form = HREventForm(request.POST, request=request)
        if form.is_valid():
            event = form.save(commit=False)
            event.organizer = request.user
            event.save()
            form.save_m2m()  # Save attendees
            
            messages.success(request, f'Event "{event.title}" created successfully!')
            return redirect('view_full_calendar')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = HREventForm(request=request)
        
        # Pre-fill date/time from URL parameters
        date_param = request.GET.get('date')
        time_param = request.GET.get('time')
        
        if date_param and time_param:
            try:
                from datetime import datetime
                date_obj = datetime.strptime(date_param, '%Y-%m-%d').date()
                time_obj = datetime.strptime(time_param, '%H:%M').time()
                
                # Set initial values
                form.initial['start_date'] = date_obj
                form.initial['start_time'] = time_obj
                form.initial['end_date'] = date_obj
                # End time 1 hour later
                from datetime import timedelta
                end_time_obj = (datetime.combine(date_obj, time_obj) + timedelta(hours=1)).time()
                form.initial['end_time'] = end_time_obj
            except:
                pass
    
    return render(request, 'pages/HR_Personnel/create_event.html', {
        'form': form,
        'title': 'Create New Event',
        'all_users': User.objects.exclude(id=request.user.id)
    })

@login_required
def edit_event(request, event_id):
    """Edit existing event"""
    event = get_object_or_404(HREvent, id=event_id)
    
    # Check if user is the organizer
    if request.user != event.organizer:
        messages.error(request, "You don't have permission to edit this event.")
        return redirect('view_full_calendar')
    
    if request.method == 'POST':
        form = HREventForm(request.POST, instance=event, request=request)
        if form.is_valid():
            event = form.save()
            messages.success(request, f'Event "{event.title}" updated successfully!')
            return redirect('view_full_calendar')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        # Pre-fill form with event data
        form = HREventForm(instance=event, request=request)
        
        # Set initial values for date/time fields
        form.initial['start_date'] = event.start_datetime.date()
        form.initial['start_time'] = event.start_datetime.time()
        form.initial['end_date'] = event.end_datetime.date()
        form.initial['end_time'] = event.end_datetime.time()
    
    return render(request, 'pages/HR_Personnel/create_event.html', {
        'form': form,
        'title': 'Edit Event',
        'event': event,
        'all_users': User.objects.exclude(id=request.user.id),
        'is_edit': True,
    })

@login_required
def delete_event(request, event_id):
    """Delete event via AJAX"""
    try:
        event = get_object_or_404(HREvent, id=event_id, organizer=request.user)
        
        if request.method == 'POST':
            event_title = event.title
            event.delete()
            return JsonResponse({'success': True, 'message': f'Event "{event_title}" deleted successfully!'})
        else:
            return JsonResponse({'error': 'Invalid request method'}, status=405)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@login_required
def event_details_json(request, event_id):
    """JSON endpoint for event details (for modal display)"""
    try:
        event = get_object_or_404(HREvent, id=event_id)
        
        # Format date and time
        start_date = event.start_datetime.strftime('%B %d, %Y')
        start_time = event.start_datetime.strftime('%I:%M %p').lstrip('0')  # Fixed typo: evevt -> event
        end_time = event.end_datetime.strftime('%I:%M %p').lstrip('0')
        
        # Get attendees list
        attendees_list = [attendee.get_full_name() for attendee in event.attendees.all()]
        
        data = {
            'id': event.id,
            'title': event.title,
            'date_time': f'{start_date} • {start_time} - {end_time}',
            'location': event.location,
            'organizer': event.organizer.get_full_name(),
            'type': event.get_event_type_display(),
            'type_class': event.get_color_class().split()[0] if event.get_color_class() else 'bg-gray-100',
            'priority': event.get_priority_display(),
            'priority_class': event.get_priority_color().split()[0] if event.get_priority_color() else 'bg-gray-100',
            'description': event.description or 'No description provided.',
            'attendees': ', '.join(attendees_list) if attendees_list else 'No attendees',
            'duration': f'{event.duration_hours():.1f} hours',
            'created_at': event.created_at.strftime('%B %d, %Y at %I:%M %p'),
            'can_edit': request.user == event.organizer,
        }
        
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@login_required
def get_events_json(request):
    """JSON endpoint for calendar events (for AJAX loading)"""
    try:
        start_date = request.GET.get('start')
        end_date = request.GET.get('end')
        
        if start_date and end_date:
            events = HREvent.objects.filter(
                start_datetime__gte=start_date,
                end_datetime__lte=end_date
            )
        else:
            # Default to current week
            today = datetime.now().date()
            week_start = today - timedelta(days=today.weekday())
            week_end = week_start + timedelta(days=6)
            events = HREvent.objects.filter(
                start_datetime__date__gte=week_start,
                start_datetime__date__lte=week_end
            )
        
        events_data = []
        for event in events:
            events_data.append({
                'id': event.id,
                'title': event.title,
                'start': event.start_datetime.isoformat(),
                'end': event.end_datetime.isoformat(),
                'color': event.get_color_class().split()[0],  # Get just the bg color
                'textColor': '#000000',
                'description': event.description[:100] + '...' if len(event.description) > 100 else event.description,
                'location': event.location,
                'type': event.get_event_type_display(),
                'organizer': event.organizer.get_full_name(),
                'className': f'cursor-pointer hover:opacity-90 {event.get_color_class()}',
                'priority': event.priority,
            })
        
        return JsonResponse(events_data, safe=False)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400) 
        
@login_required
def week_calendar(request, start_date=None):
    if start_date:
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
    else:
        start_date = date.today()

    # Determine Monday of that week
    monday = start_date - timedelta(days=start_date.weekday())

    # Build week (Monday-Friday)
    week_days = []
    for i in range(5):  # Mon–Fri
        d = monday + timedelta(days=i)
        week_days.append({
            "name": d.strftime("%A"),
            "date": d.day,
            "full_date": d
        })
    
    # Get events for this week
    events = HREvent.objects.filter(
        start_datetime__date__gte=monday,
        start_datetime__date__lte=monday + timedelta(days=4)
    ).order_by('start_datetime')
    
    # Prepare calendar events for display
    calendar_events = []
    for event in events:
        event_date = event.start_datetime.date()
        event_weekday = event_date.weekday()
        
        # Calculate positions
        start_hour = event.start_datetime.hour + event.start_datetime.minute / 60
        top_position = (start_hour / 24) * 100
        
        duration = event.end_datetime - event.start_datetime
        duration_hours = duration.total_seconds() / 3600
        height_percent = max((duration_hours / 24) * 100, 4)
        
        left_position = (event_weekday / 5) * 100
        
        calendar_events.append({
            'id': event.id,
            'title': event.title,
            'time_range': f'{event.start_datetime.strftime("%I:%M %p")} - {event.end_datetime.strftime("%I:%M %p")}',
            'location': event.location,
            'color_class': event.get_color_class(),
            'priority_class': event.get_priority_color(),
            'start_position': top_position,
            'duration_percent': height_percent,
            'day_position': left_position,
            'event_type': event.event_type,
            'organizer': event.organizer.get_full_name(),
        })
    
    context = {
        'week_days': week_days,
        'events': calendar_events,
        'all_users': User.objects.all(),
    }
    return render(request, 'pages/HR_Personnel/view_full_calendar.html', context)



@login_required
def get_upcoming_events(request):
    """Get upcoming events for the dashboard"""
    if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
        return JsonResponse({'error': 'Invalid request'}, status=400)
    
    try:
        # Get today's date
        today = timezone.now().date()
        
        # Get events for the next 30 days
        thirty_days_later = today + timedelta(days=30)
        
        # Query upcoming events
        upcoming_events = HREvent.objects.filter(
            start_datetime__date__gte=today,
            start_datetime__date__lte=thirty_days_later
        ).order_by('start_datetime')[:4]  # Limit to 10 events
        
        events_data = []
        color_map = {
            'meeting': 'blue',
            'training': 'teal',
            'workshop': 'purple',
            'social': 'orange',
            'holiday': 'red',
        }
        
        for event in upcoming_events:
            event_date = event.start_datetime.date()
            is_today = event_date == today
            
            events_data.append({
                'id': event.id,
                'title': event.title,
                'date_display': event_date.strftime('%b %d'),
                'day_number': event_date.day,
                'month_short': event_date.strftime('%b'),
                'full_date': event_date.strftime('%Y-%m-%d'),
                'time': event.start_datetime.strftime('%I:%M %p'),
                'location': event.location or 'TBA',
                'event_type': event.get_event_type_display(),
                'color': color_map.get(event.event_type, 'blue'),
                'is_today': is_today,
                'duration': f'{event.duration_hours():.1f} hours',
                'organizer': event.organizer.get_full_name(),
            })
        
        return JsonResponse({
            'events': events_data,
            'total': len(events_data),
            'today': today.strftime('%Y-%m-%d'),
        })
        
    except Exception as e:
        return JsonResponse({
            'error': str(e),
            'events': []
        }, status=500)


def calendar_view(request):
    """Main calendar view"""
    # Get current date and calculate week start (Monday)
    today = timezone.now().date()
    current_week_start = today - timedelta(days=today.weekday())  # Monday
    
    # Generate week days (Monday to Friday)
    week_days = []
    for i in range(5):  # Monday to Friday
        day_date = current_week_start + timedelta(days=i)
        week_days.append({
            'name': day_date.strftime('%A'),
            'date': day_date.day,
            'full_date': day_date,
            'short_name': day_date.strftime('%a'),
            'month_name': day_date.strftime('%b'),
        })
    
    context = {
        'week_days': week_days,
        'today': today,
        'current_week_start': current_week_start,
    }
    return render(request, 'pages/Calendar/calendar.html', context)

def get_events_json(request):
    """API endpoint to get events in JSON format for the calendar"""
    start_date_str = request.GET.get('start')
    end_date_str = request.GET.get('end')
    
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else None
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str else None
    except ValueError:
        start_date = None
        end_date = None
    
    # Filter events based on date range
    if start_date and end_date:
        events = HREvent.objects.filter(
            start_datetime__date__gte=start_date,
            start_datetime__date__lte=end_date
        ).select_related('organizer').prefetch_related('attendees')
    else:
        # Default to current month
        today = timezone.now().date()
        first_day = today.replace(day=1)
        last_day = (first_day + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        events = HREvent.objects.filter(
            start_datetime__date__gte=first_day,
            start_datetime__date__lte=last_day
        ).select_related('organizer').prefetch_related('attendees')
    
    # Format events for FullCalendar or similar
    events_data = []
    for event in events:
        events_data.append({
            'id': event.id,
            'title': event.title,
            'start': event.start_datetime.isoformat(),
            'end': event.end_datetime.isoformat(),
            'location': event.location,
            'event_type': event.event_type,
            'organizer': event.organizer.get_full_name() or event.organizer.username,
            'description': event.description[:100] + '...' if len(event.description) > 100 else event.description,
            'color': event.get_event_color(),  # Use the method we just added
            'textColor': '#000000',
            'borderColor': '#d1d5db',
            'allDay': False,
            'priority': event.priority,
        })
    
    return JsonResponse(events_data, safe=False)

def event_details_json(request, event_id):
    """Get detailed event information in JSON format"""
    event = get_object_or_404(HREvent, id=event_id)
    
    event_data = {
        'id': event.id,
        'title': event.title,
        'event_type': event.get_event_type_display(),
        'description': event.description,
        'location': event.location,
        'start_datetime': event.start_datetime.isoformat(),
        'end_datetime': event.end_datetime.isoformat(),
        'date_time': f"{event.start_datetime.strftime('%B %d, %Y %I:%M %p')} - {event.end_datetime.strftime('%I:%M %p')}",
        'organizer': event.organizer.get_full_name() or event.organizer.username,
        'organizer_email': event.organizer.email,
        'attendees': ', '.join([user.get_full_name() or user.username for user in event.attendees.all()]),
        'priority': event.get_priority_display(),
        'created_at': event.created_at.strftime('%B %d, %Y %I:%M %p'),
        'updated_at': event.updated_at.strftime('%B %d, %Y %I:%M %p'),
        'duration': f"{event.duration_hours():.1f} hours",
        'status': 'Ongoing' if event.is_ongoing() else 'Upcoming' if event.is_upcoming() else 'Past',
        'can_edit': False,  # View only mode
    }
    
    return JsonResponse(event_data)

def event_list_view(request):
    """Alternative list view of events - default shows upcoming events"""
    # Get filter parameters
    event_type = request.GET.get('type')
    date_filter = request.GET.get('date')
    priority = request.GET.get('priority')
    
    # Start with upcoming events by default
    today = timezone.now().date()
    events = HREvent.objects.filter(
        start_datetime__date__gte=today
    ).select_related('organizer').order_by('start_datetime')
    
    # Apply filters
    if event_type and event_type != 'all':
        events = events.filter(event_type=event_type)
    
    if priority and priority != 'all':
        events = events.filter(priority=priority)
    
    if date_filter:
        if date_filter == 'all':
            # Show all events (including past)
            events = HREvent.objects.all().select_related('organizer').order_by('start_datetime')
            if event_type and event_type != 'all':
                events = events.filter(event_type=event_type)
            if priority and priority != 'all':
                events = events.filter(priority=priority)
        elif date_filter == 'today':
            events = events.filter(start_datetime__date=today)
        elif date_filter == 'week':
            week_start = today - timedelta(days=today.weekday())
            week_end = week_start + timedelta(days=6)
            events = events.filter(start_datetime__date__range=[week_start, week_end])
        elif date_filter == 'month':
            month_start = today.replace(day=1)
            month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            events = events.filter(start_datetime__date__range=[month_start, month_end])
        elif date_filter == 'upcoming':
            # Already filtered by upcoming (default)
            pass
    
    # Group events by date
    events_by_date = {}
    for event in events:
        date_key = event.start_datetime.date()
        if date_key not in events_by_date:
            events_by_date[date_key] = []
        events_by_date[date_key].append(event)
    
    # Convert to list sorted by date
    events_by_date_list = sorted(events_by_date.items(), key=lambda x: x[0])
    
    context = {
        'events_by_date': events_by_date_list,
        'event_types': HREvent.EVENT_TYPES,
        'priority_levels': HREvent.PRIORITY_LEVELS,
        'selected_type': event_type,
        'selected_priority': priority,
        'selected_date_filter': date_filter if date_filter else 'upcoming',
    }
    
    return render(request, 'pages/Calendar/event_list.html', context)

def event_detail_view(request, event_id):
    """Detailed event view page"""
    event = get_object_or_404(HREvent, id=event_id)
    
    context = {
        'event': event,
        'attendees_list': event.attendees.all(),
        'is_upcoming': event.is_upcoming(),
        'is_ongoing': event.is_ongoing(),
    }
    
    return render(request, 'pages/Calendar/event_detail.html', context)

@login_required
def document_list(request):
    # Get all unique departments for filter dropdown
    departments = HRDocument.objects.values_list('department', flat=True).distinct().order_by('department')
    
    # Start with all documents
    queryset = HRDocument.objects.all()
    
    # Apply filters
    search_query = request.GET.get('search', '')
    doc_type = request.GET.get('type', '')
    department = request.GET.get('department', '')
    active_only = request.GET.get('active', 'true')  # Default to showing only active
    
    if search_query:
        queryset = queryset.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(department__icontains=search_query)
        )
    
    if doc_type:
        queryset = queryset.filter(document_type=doc_type)
    
    if department:
        queryset = queryset.filter(department=department)
    
    if active_only == 'true':
        queryset = queryset.filter(is_active=True)
    
    # Order by upload date (newest first)
    queryset = queryset.order_by('-uploaded_at')
    
    # Pagination
    paginator = Paginator(queryset, 12)  # Show 12 documents per page
    page = request.GET.get('page')
    
    try:
        documents = paginator.page(page)
    except PageNotAnInteger:
        documents = paginator.page(1)
    except EmptyPage:
        documents = paginator.page(paginator.num_pages)
    
    context = {
        'documents': documents,  # Paginated documents
        'departments': departments,
        'page_obj': documents,
        'is_paginated': documents.has_other_pages(),
    }
    
    return render(request, 'pages/Document/document.html', context)

@login_required
def download_document(request, document_id):
    document = get_object_or_404(HRDocument, id=document_id)
    # You can add download tracking logic here if needed
    return FileResponse(document.file.open(), as_attachment=True, filename=document.file.name)

@login_required
def upload_document(request):
    if not request.user.is_staff:
        return redirect('document_list')
    
    if request.method == 'POST':
        form = HRDocumentForm(request.POST, request.FILES)
        if form.is_valid():
            document = form.save(commit=False)
            document.uploaded_by = request.user
            document.save()
            return redirect('document_list')
    else:
        form = HRDocumentForm()
    
    return render(request, 'pages/Document/upload_document.html', {'form': form})   

def people_directory(request):
    # Get all users with profiles
    users = User.objects.select_related('profile').all().order_by('first_name', 'last_name')
    
    # Get filter parameters
    selected_department = request.GET.get('department', '')
    selected_role = request.GET.get('role', '')
    
    # Apply filters
    if selected_department:
        users = users.filter(profile__department__icontains=selected_department)
    
    if selected_role:
        users = users.filter(profile__role=selected_role)
    
    # Get unique departments for filter dropdown
    departments = Profile.objects.exclude(
        Q(department__isnull=True) | Q(department__exact='')
    ).values_list('department', flat=True).distinct().order_by('department')
    
    # Role choices
    role_choices = Profile.ROLE_CHOICES
    
    # Statistics
    total_users = users.count()
    admin_count = users.filter(profile__role='admin').count()
    hr_count = users.filter(profile__role='hr-personnel').count()
    publisher_count = users.filter(profile__role='content-publisher').count()
    
    # Pagination
    page = request.GET.get('page', 1)
    paginator = Paginator(users, 12)  # Show 12 users per page
    
    try:
        users = paginator.page(page)
    except PageNotAnInteger:
        users = paginator.page(1)
    except EmptyPage:
        users = paginator.page(paginator.num_pages)
    
    context = {
        'users': users,
        'total_users': total_users,
        'admin_count': admin_count,
        'hr_count': hr_count,
        'publisher_count': publisher_count,
        'departments': departments,
        'role_choices': role_choices,
        'selected_department': selected_department,
        'selected_role': selected_role,
    }
    
    return render(request, 'pages/People/people.html', context)    
     
@login_required
@user_passes_test(lambda u: u.profile.is_hr_personnel or u.profile.is_admin)
def manage_inspiration(request):
    """
    View to manage the inspiration content.
    Only HR personnel and admins can access this.
    """
    # Get the current inspiration or create default
    inspiration = Inspiration.get_current()
    
    if request.method == 'POST':
        form = InspirationForm(request.POST, instance=inspiration)
        if form.is_valid():
            inspiration = form.save(commit=False)
            inspiration.last_updated_by = request.user
            
            # Set created_by if it's a new instance
            if not inspiration.pk:
                inspiration.created_by = request.user
            
            inspiration.save()
            messages.success(request, 'Inspiration updated successfully!')
            return redirect('dashboard_hr_personnel')
    else:
        form = InspirationForm(instance=inspiration)
    
    context = {
        'form': form,
        'inspiration': inspiration,
        'title': 'Manage Inspiration',
    }
    return render(request, 'pages/Inspiration/manage_inspiration.html', context)

@login_required
def get_inspiration_data(request):
    """
    API endpoint to get current inspiration data (for AJAX calls)
    """
    inspiration = Inspiration.get_current()
    
    # Return as JSON
    from django.http import JsonResponse
    
    data = {
        'subtitle': inspiration.subtitle,
        'quote_content': inspiration.formatted_quote,
        'author_full_name': inspiration.author_full_name,
        'author_title': inspiration.author_title,
        'author_icon': inspiration.icon_class,
        'company_name': inspiration.company_name,
        'is_active': inspiration.is_active,
    }
    
    return JsonResponse(data)

# Helper function to add inspiration to dashboard context
def get_inspiration_context():
    """
    Function to get inspiration data for template context
    """
    inspiration = Inspiration.get_current()
    return {
        'inspiration': inspiration,
    }  

# In your views.py or create a management command
def ensure_default_inspiration():
    """Ensure a default inspiration exists"""
    from .models import Inspiration
    
    if not Inspiration.objects.exists():
        Inspiration.create_default().save()
        print("Default inspiration created.")       
