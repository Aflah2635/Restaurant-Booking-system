from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('Admin', 'Admin'),
        ('Staff', 'Staff'),
        ('Customer', 'Customer'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='Customer')

    @property
    def is_admin(self):
        return self.role == 'Admin'

    @property
    def is_restaurant_staff(self):
        return self.role in ['Staff', 'Admin']

    @property
    def is_customer(self):
        return self.role == 'Customer'

    def __str__(self):
        return f"{self.username} ({self.role})"
