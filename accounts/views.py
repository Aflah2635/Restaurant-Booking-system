from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from .forms import CustomUserCreationForm

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = CustomUserCreationForm()
    return render(request, 'registration/register.html', {'form': form})

class CustomLoginView(LoginView):
    template_name = 'registration/login.html'

class CustomLogoutView(LogoutView):
    next_page = 'login'

from django.contrib.auth import get_user_model
from bookings.models import Booking
from .decorators import role_required

@role_required(allowed_roles=['Admin'])
def admin_dashboard(request):
    User = get_user_model()
    total_users = User.objects.count()
    total_bookings = Booking.objects.count()
    
    cancelled_bookings = Booking.objects.filter(status='cancelled').count()
    if total_bookings > 0:
        cancellation_rate = round((cancelled_bookings / total_bookings) * 100, 2)
    else:
        cancellation_rate = 0.0

    context = {
        'total_users': total_users,
        'total_bookings': total_bookings,
        'cancellation_rate': cancellation_rate,
    }
    return render(request, 'dashboards/admin_dashboard.html', context)
