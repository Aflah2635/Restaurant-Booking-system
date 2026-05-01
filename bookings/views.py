from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from accounts.mixins import RoleRequiredMixin
from accounts.decorators import role_required
from django.views.generic import ListView
from .models import Booking
from .forms import BookingRequestForm
from restaurants.models import Table
from django.db.models import Exists, OuterRef, Subquery

class StaffBookingListView(RoleRequiredMixin, ListView):
    allowed_roles = ['Staff', 'Admin']
    template_name = 'bookings/staff_booking_list.html'
    context_object_name = 'bookings'

    def get_queryset(self):
        # Staff see bookings only for their restaurants
        # Hide bookings that have already been paid for
        return Booking.objects.filter(
            table__restaurant__owner=self.request.user
        ).exclude(
            order__is_paid=True
        ).order_by('date', 'start_time')

class CustomerBookingListView(RoleRequiredMixin, ListView):
    allowed_roles = ['Customer']
    template_name = 'bookings/customer_booking_list.html'
    context_object_name = 'bookings'

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user).order_by('-date')

@role_required(allowed_roles=['Customer'])
def create_booking(request):
    if request.method == 'POST':
        form = BookingRequestForm(request.POST)
        if form.is_valid():
            restaurant = form.cleaned_data['restaurant']
            guests = form.cleaned_data['number_of_guests']
            date = form.cleaned_data['date']
            start = form.cleaned_data['start_time']
            end = form.cleaned_data['end_time']

            # Overlapping bookings subquery
            overlapping = Booking.objects.filter(
                table=OuterRef('pk'),
                date=date,
                status__in=['pending', 'confirmed', 'arrived']
            ).filter(
                start_time__lt=end,
                end_time__gt=start
            )

            # Find available tables in the restaurant with capacity >= guests
            # that DO NOT have an overlapping booking
            available_tables = Table.objects.filter(
                restaurant=restaurant,
                capacity__gte=guests
            ).annotate(
                has_overlap=Exists(overlapping)
            ).filter(
                has_overlap=False
            ).order_by('capacity') # Order by capacity ascending to get best fit

            best_fit_table = available_tables.first()

            if not best_fit_table:
                messages.error(request, "No available tables found for the selected time slot and party size.")
            else:
                # Create the booking
                booking = Booking.objects.create(
                    user=request.user,
                    table=best_fit_table,
                    number_of_guests=guests,
                    date=date,
                    start_time=start,
                    end_time=end,
                    status='pending'
                )
                messages.success(request, f"Booking successful! You are seated at Table {best_fit_table.table_number}.")
                return redirect('customer_booking_list')
    else:
        form = BookingRequestForm()

    return render(request, 'bookings/create_booking.html', {'form': form})

@role_required(allowed_roles=['Staff', 'Admin', 'Customer'])
def change_booking_status(request, booking_id, new_status):
    booking = get_object_or_404(Booking, id=booking_id)

    # Permission check: If customer, they can only cancel THEIR booking.
    if request.user.role == 'Customer':
        if booking.user != request.user:
            messages.error(request, "Permission denied.")
            return redirect('customer_booking_list')
        if new_status != 'cancelled':
            messages.error(request, "Customers can only cancel bookings.")
            return redirect('customer_booking_list')
    
    # Permission check: If staff, they can confirm/cancel bookings for their restaurant.
    if request.user.role == 'Staff':
        if booking.table.restaurant.owner != request.user:
            messages.error(request, "Permission denied.")
            return redirect('staff_booking_list')

    # Update status
    if new_status in dict(Booking.STATUS_CHOICES):
        booking.status = new_status
        booking.save()
        messages.success(request, f"Booking status updated to {new_status}.")
    else:
        messages.error(request, "Invalid status.")

    if request.user.role == 'Customer':
        return redirect('customer_booking_list')
    return redirect('staff_booking_list')

from django.http import JsonResponse
from datetime import datetime, timedelta
from restaurants.models import Restaurant

def get_available_slots(request):
    """
    API Endpoint returning JSON of available mathematically-generated time slots based on rules.
    """
    restaurant_id = request.GET.get('restaurant_id')
    date_str = request.GET.get('date')
    guests = request.GET.get('guests', 1)

    if not restaurant_id or not date_str:
        return JsonResponse({'slots': []})

    try:
        guests = int(guests)
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        restaurant = Restaurant.objects.get(pk=restaurant_id)
    except Exception:
        return JsonResponse({'slots': []})

    slots = []
    current_dt = datetime.combine(target_date, restaurant.opening_time)
    closing_dt = datetime.combine(target_date, restaurant.closing_time)
    
    # Handle closing past midnight
    if closing_dt <= current_dt:
        closing_dt += timedelta(days=1)
        
    duration = timedelta(minutes=restaurant.slot_duration_minutes)
    buffer_spacing = timedelta(minutes=restaurant.buffer_minutes)

    while current_dt + duration <= closing_dt:
        slot_start = current_dt.time()
        slot_end = (current_dt + duration).time()
        
        # Check overlaps
        overlapping = Booking.objects.filter(
            table=OuterRef('pk'),
            date=target_date,
            status__in=['pending', 'confirmed', 'arrived']
        ).filter(
            start_time__lt=slot_end,
            end_time__gt=slot_start
        )

        available = Table.objects.filter(
            restaurant=restaurant,
            capacity__gte=guests
        ).annotate(
            has_overlap=Exists(overlapping)
        ).filter(has_overlap=False).exists()

        slots.append({
            'start_time': slot_start.strftime('%H:%M:%S'),
            'display_time': f"{slot_start.strftime('%I:%M %p')} - {slot_end.strftime('%I:%M %p')}",
            'end_time': slot_end.strftime('%H:%M:%S'),
            'available': available
        })
        
        current_dt += duration + buffer_spacing

    return JsonResponse({'slots': slots})

from django.utils import timezone
from django.db.models import Count

@role_required(allowed_roles=['Staff', 'Admin'])
def staff_dashboard(request):
    base_qs = Booking.objects.filter(table__restaurant__owner=request.user)
    
    total_bookings = base_qs.count()
    
    seven_days_ago = timezone.now().date() - timedelta(days=7)
    daily_stats = base_qs.filter(date__gte=seven_days_ago).values('date').annotate(count=Count('id')).order_by('date')
    
    # JSON serializable format for javascript charts
    daily_labels = [stat['date'].strftime('%Y-%m-%d') for stat in daily_stats]
    daily_data = [stat['count'] for stat in daily_stats]
    
    peak_hours = base_qs.values('start_time').annotate(count=Count('id')).order_by('-count')[:5]

    context = {
        'total_bookings': total_bookings,
        'daily_labels': daily_labels,
        'daily_data': daily_data,
        'peak_hours': peak_hours,
    }
    return render(request, 'dashboards/staff_dashboard.html', context)

from .models import Order
from .forms import OrderForm

@role_required(allowed_roles=['Staff', 'Admin'])
def staff_orders_list(request):
    # Staff see orders for bookings at their restaurants
    orders = Order.objects.filter(booking__table__restaurant__owner=request.user).order_by('-created_at')
    return render(request, 'bookings/staff_orders_list.html', {'orders': orders})

@role_required(allowed_roles=['Staff', 'Admin'])
def create_order(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Ensure staff owns the restaurant
    if booking.table.restaurant.owner != request.user:
        messages.error(request, "Permission denied.")
        return redirect('staff_booking_list')

    # If an order already exists, edit it
    order = getattr(booking, 'order', None)

    if request.method == 'POST':
        form = OrderForm(request.POST, instance=order)
        if form.is_valid():
            new_order = form.save(commit=False)
            new_order.booking = booking
            new_order.save()
            messages.success(request, "Order updated successfully.")
            return redirect('staff_orders_list')
    else:
        form = OrderForm(instance=order)

    menu_items = booking.table.restaurant.menu_items.all().order_by('category', 'name')

    return render(request, 'bookings/create_order.html', {'form': form, 'booking': booking, 'menu_items': menu_items})

@role_required(allowed_roles=['Staff', 'Admin'])
def make_bill(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    
    # Ensure staff owns the restaurant
    if order.booking.table.restaurant.owner != request.user:
        messages.error(request, "Permission denied.")
        return redirect('staff_orders_list')

    order.is_billed = True
    order.save()
    messages.success(request, f"Bill generated for Booking #{order.booking.id}.")
    return redirect('staff_orders_list')

@role_required(allowed_roles=['Staff', 'Admin'])
def mark_paid(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    
    # Ensure staff owns the restaurant
    if order.booking.table.restaurant.owner != request.user:
        messages.error(request, "Permission denied.")
        return redirect('staff_orders_list')

    order.is_paid = True
    order.save()
    messages.success(request, f"Payment recorded for Booking #{order.booking.id}.")
    return redirect('staff_orders_list')

@role_required(allowed_roles=['Customer'])
def customer_view_bill(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    
    # Ensure customer owns the booking
    if order.booking.user != request.user:
        messages.error(request, "Permission denied.")
        return redirect('customer_booking_list')

    if not order.is_billed:
        messages.error(request, "Bill is not yet generated for this order.")
        return redirect('customer_booking_list')

    return render(request, 'bookings/customer_bill.html', {'order': order})
