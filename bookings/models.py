from django.db import models
from django.conf import settings
from restaurants.models import Table
from django.db.models import Q
from django.core.exceptions import ValidationError

class Booking(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('arrived', 'Arrived'),
        ('cancelled', 'Cancelled'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bookings')
    table = models.ForeignKey(Table, on_delete=models.CASCADE, related_name='bookings')
    number_of_guests = models.IntegerField(default=1)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # Check constraint to ensure start_time is before end_time
            models.CheckConstraint(
                check=models.Q(start_time__lt=models.F('end_time')),
                name='start_time_before_end_time'
            ),
        ]

    def clean(self):
        super().clean()
        if self.table and self.number_of_guests > self.table.capacity:
            raise ValidationError("The selected table does not have enough capacity for this number of guests.")

        # Ensure the selected table has enough capacity if a number of guests field were added
        # Overlapping time span double booking validation is critical
        overlapping_bookings = Booking.objects.filter(
            table=self.table,
            date=self.date,
            status__in=['pending', 'confirmed', 'arrived']
        ).filter(
            start_time__lt=self.end_time,
            end_time__gt=self.start_time
        ).exclude(pk=self.pk)

        if overlapping_bookings.exists():
            raise ValidationError("This table is already booked for the specified time slot.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} - {self.table} on {self.date} ({self.start_time} - {self.end_time}) [{self.status}]"

class Order(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='order')
    items_description = models.TextField(help_text="Description of items ordered")
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_billed = models.BooleanField(default=False)
    is_paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order for Booking #{self.booking.id}"
