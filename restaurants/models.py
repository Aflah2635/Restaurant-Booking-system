from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator

import datetime

class Restaurant(models.Model):
    name = models.CharField(max_length=255)
    location = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(blank=True, null=True)
    # The owner would typically be a user with a "Staff" or "Admin" role.
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='restaurants_owned')

    # Time slot operational settings
    opening_time = models.TimeField(default=datetime.time(17, 0))
    closing_time = models.TimeField(default=datetime.time(23, 0))
    slot_duration_minutes = models.IntegerField(default=120)
    buffer_minutes = models.IntegerField(default=15)

    def average_rating(self):
        avg = self.reviews.aggregate(models.Avg('rating'))['rating__avg']
        return round(avg, 1) if avg else 0.0

    def __str__(self):
        return self.name

class Table(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='tables')
    table_number = models.CharField(max_length=50)
    capacity = models.IntegerField(validators=[MinValueValidator(1)])

    class Meta:
        # A table number should be unique within a particular restaurant
        unique_together = ('restaurant', 'table_number')

    def __str__(self):
        return f"{self.restaurant.name} - Table {self.table_number} (Capacity: {self.capacity})"

class Review(models.Model):
    booking = models.OneToOneField('bookings.Booking', on_delete=models.CASCADE, related_name='review')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review for {self.restaurant.name} (Booking #{self.booking.id})"

class MenuItem(models.Model):
    CATEGORY_CHOICES = (
        ('appetizer', 'Appetizer'),
        ('main', 'Main Course'),
        ('dessert', 'Dessert'),
        ('drink', 'Drink'),
    )
    
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='menu_items')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='main')

    def __str__(self):
        return f"{self.name} - ${self.price} ({self.restaurant.name})"
