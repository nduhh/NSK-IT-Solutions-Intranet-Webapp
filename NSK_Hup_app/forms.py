from django import forms
from .models import HRDocument, HREvent,Inspiration
from django.contrib.auth.models import User
import datetime

class HRDocumentForm(forms.ModelForm):
    class Meta:
        model = HRDocument
        fields = ['title', 'document_type', 'department', 'description', 'file']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-input'}),
            'document_type': forms.Select(attrs={'class': 'form-input'}),
            'department': forms.TextInput(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3}),
            'file': forms.FileInput(attrs={'class': 'hidden'}),
        }

class HREventForm(forms.ModelForm):
    start_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        required=True
    )
    start_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'type': 'time'}),
        required=True
    )
    end_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        required=True
    )
    end_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'type': 'time'}),
        required=True
    )
    
    class Meta:
        model = HREvent
        fields = ['title', 'event_type', 'description', 'location', 'priority', 'attendees']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Enter event title'
            }),
            'event_type': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500'
            }),
            'description': forms.Textarea(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500',
                'rows': 4,
                'placeholder': 'Enter event description'
            }),
            'location': forms.TextInput(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500',
                'placeholder': 'Enter event location'
            }),
            'priority': forms.Select(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500'
            }),
            'attendees': forms.SelectMultiple(attrs={
                'class': 'w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
        
        if self.instance and self.instance.pk:
            # For editing existing event
            self.fields['start_date'].initial = self.instance.start_datetime.date()
            self.fields['start_time'].initial = self.instance.start_datetime.time()
            self.fields['end_date'].initial = self.instance.end_datetime.date()
            self.fields['end_time'].initial = self.instance.end_datetime.time()
        else:
            # For new event - set defaults
            now = datetime.datetime.now()
            start_time = now.replace(minute=0, second=0, microsecond=0)
            end_time = start_time + datetime.timedelta(hours=1)
            
            self.fields['start_date'].initial = start_time.date()
            self.fields['start_time'].initial = start_time.time()
            self.fields['end_date'].initial = end_time.date()
            self.fields['end_time'].initial = end_time.time()
        
        if self.request:
            self.fields['attendees'].queryset = User.objects.exclude(id=self.request.user.id)
    
    def clean(self):
        cleaned_data = super().clean()
        
        # Combine date and time fields
        start_date = cleaned_data.get('start_date')
        start_time = cleaned_data.get('start_time')
        end_date = cleaned_data.get('end_date')
        end_time = cleaned_data.get('end_time')
        
        if start_date and start_time:
            cleaned_data['start_datetime'] = datetime.datetime.combine(start_date, start_time)
        
        if end_date and end_time:
            cleaned_data['end_datetime'] = datetime.datetime.combine(end_date, end_time)
        
        # Validate datetime logic
        if 'start_datetime' in cleaned_data and 'end_datetime' in cleaned_data:
            if cleaned_data['end_datetime'] <= cleaned_data['start_datetime']:
                raise forms.ValidationError("End datetime must be after start datetime.")
            
            duration = cleaned_data['end_datetime'] - cleaned_data['start_datetime']
            if duration.days > 7:
                raise forms.ValidationError("Events cannot span more than 7 days.")
        
        return cleaned_data
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # Set datetime fields from combined date/time
        if 'start_datetime' in self.cleaned_data:
            instance.start_datetime = self.cleaned_data['start_datetime']
        if 'end_datetime' in self.cleaned_data:
            instance.end_datetime = self.cleaned_data['end_datetime']
        
        if commit:
            instance.save()
            self.save_m2m()
        
        return instance

class InspirationForm(forms.ModelForm):
    """Form for managing inspiration content"""
    
    class Meta:
        model = Inspiration
        fields = [
            'subtitle',
            'quote_content',
            'author_first_name',
            'author_last_name',
            'author_title',
            'author_icon',
            'company_name',
            'is_active',
        ]
        widgets = {
            'subtitle': forms.TextInput(attrs={
                'class': 'form-input mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500',
                'placeholder': 'Words to power your day'
            }),
            'quote_content': forms.Textarea(attrs={
                'class': 'form-textarea mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500',
                'rows': 4,
                'placeholder': 'Enter your inspirational quote here. Use {company} to insert company name with styling.'
            }),
            'author_first_name': forms.TextInput(attrs={
                'class': 'form-input mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500',
                'placeholder': 'First Name'
            }),
            'author_last_name': forms.TextInput(attrs={
                'class': 'form-input mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500',
                'placeholder': 'Last Name'
            }),
            'author_title': forms.TextInput(attrs={
                'class': 'form-input mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500',
                'placeholder': 'e.g., Technology Visionary, CEO, etc.'
            }),
            'author_icon': forms.Select(attrs={
                'class': 'form-select mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500'
            }),
            'company_name': forms.TextInput(attrs={
                'class': 'form-input mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500',
                'placeholder': 'Company Name'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-checkbox h-5 w-5 text-blue-600 rounded focus:ring-blue-500'
            }),
        }
        help_texts = {
            'quote_content': 'Use {company} in your text to automatically insert the company name with bold styling.',
            'author_icon': 'Choose an icon to display next to the author name.',
        }
    
    def clean_quote_content(self):
        """Ensure quote content is not empty"""
        quote_content = self.cleaned_data.get('quote_content', '').strip()
        if not quote_content:
            raise forms.ValidationError("Quote content cannot be empty.")
        return quote_content
