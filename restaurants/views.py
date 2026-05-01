from django.shortcuts import render
from django.views.generic import ListView
from accounts.mixins import RoleRequiredMixin
from accounts.decorators import role_required
from .models import Restaurant, Table

# CUSTOMER & PUBLIC VIEWS
class RestaurantListView(ListView):
    model = Restaurant
    template_name = 'restaurants/restaurant_list.html'
    context_object_name = 'restaurants'
    # By default, accessible to any authenticated user or we can restrict fully:
    # We will assume anyone can view.

# STAFF VIEWS
class StaffManageRestaurantView(RoleRequiredMixin, ListView):
    allowed_roles = ['Staff', 'Admin']
    model = Restaurant
    template_name = 'restaurants/staff_restaurant.html'

    def get_queryset(self):
        # Staff can only manage their OWN restaurant
        return Restaurant.objects.filter(owner=self.request.user)

@role_required(allowed_roles=['Staff', 'Admin'])
def staff_manage_tables(request):
    # Retrieve only the tables that belong to the restaurants owned by the current staff
    tables = Table.objects.filter(restaurant__owner=request.user)
    return render(request, 'restaurants/staff_tables.html', {'tables': tables})

from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.views.generic import DetailView
from bookings.models import Booking
from .forms import ReviewForm
from .models import Review

class RestaurantDetailView(DetailView):
    model = Restaurant
    template_name = 'restaurants/restaurant_detail.html'
    context_object_name = 'restaurant'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['reviews'] = self.object.reviews.all().order_by('-created_at')
        return context

@role_required(allowed_roles=['Customer'])
def leave_review(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)

    if booking.user != request.user:
        messages.error(request, "You can only review your own bookings.")
        return redirect('customer_booking_list')

    # Proxy for completed/honored booking. In real world, dates would be rigorously checked against today.
    if booking.status not in ['confirmed', 'arrived']:
        messages.error(request, "You can only review confirmed or arrived bookings.")
        return redirect('customer_booking_list')

    if hasattr(booking, 'review'):
        messages.warning(request, "You have already left a review for this booking.")
        return redirect('customer_booking_list')

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.booking = booking
            review.restaurant = booking.table.restaurant
            review.save()
            messages.success(request, "Thank you for your review!")
            return redirect('restaurant_detail', pk=review.restaurant.pk)
    else:
        form = ReviewForm()

    return render(request, 'restaurants/leave_review.html', {'form': form, 'booking': booking})
