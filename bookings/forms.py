from django import forms
from restaurants.models import Restaurant
from .models import Booking

class BookingRequestForm(forms.Form):
    restaurant = forms.ModelChoiceField(queryset=Restaurant.objects.all(), required=True)
    number_of_guests = forms.IntegerField(min_value=1, required=True)
    date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}), required=True)
    start_time = forms.TimeField(widget=forms.TimeInput(attrs={'type': 'time'}), required=True)
    end_time = forms.TimeField(widget=forms.TimeInput(attrs={'type': 'time'}), required=True)

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('start_time')
        end = cleaned_data.get('end_time')

        if start and end and start >= end:
            raise forms.ValidationError("End time must be after start time.")
        
        return cleaned_data

class OrderForm(forms.ModelForm):
    class Meta:
        from .models import Order
        model = Order
        fields = ['items_description', 'total_price']
        widgets = {
            'items_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'total_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
        }
