import random
import string
from django.db import models
from django.core.exceptions import ValidationError
from datetime import date

def generate_reservation_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))


class Room(models.Model):
    name = models.CharField(max_length=100, verbose_name="Room Type Name") 
    description = models.TextField()

    price_per_night = models.DecimalField(max_digits=12, decimal_places=2)
    total_rooms = models.PositiveIntegerField()
    available_rooms = models.PositiveIntegerField()
    max_guests = models.PositiveIntegerField(default=2)  # How many adults
    
    room_size = models.CharField(max_length=50, blank=True, help_text="e.g., 32 m²")
    bed_type = models.CharField(max_length=100, blank=True, help_text="e.g., 1 extra-large double bed")
    floor_level = models.CharField(max_length=50, blank=True, help_text="e.g., High floor, Ground floor")
    
    view_type = models.CharField(max_length=200, blank=True, help_text="e.g., Garden view, Mountain view, City view")
    has_balcony = models.BooleanField(default=False)
    has_patio = models.BooleanField(default=False)
    
    amenities = models.TextField(blank=True, help_text="List amenities: Air conditioning, Soundproofing, Minibar, Free WiFi, etc.")
    
    free_cancellation = models.BooleanField(default=True)
    free_breakfast = models.BooleanField(default=False)
    free_airport_shuttle = models.BooleanField(default=False)
    free_parking = models.BooleanField(default=False)
    
    inner_phone = models.CharField(max_length=20, blank=True, help_text="Extension or phone number")
    
    image = models.ImageField(upload_to='room_images/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if self.pk:  # Editing an existing room
            # Get the old values from the database
            old = Room.objects.get(pk=self.pk)
            # If total_rooms changed, adjust available_rooms
            if old.total_rooms != self.total_rooms:
                diff = self.total_rooms - old.total_rooms
                self.available_rooms += diff
                # Ensure available_rooms stays within valid range
                if self.available_rooms < 0:
                    self.available_rooms = 0
                if self.available_rooms > self.total_rooms:
                    self.available_rooms = self.total_rooms
        else:  # New room
            self.available_rooms = self.total_rooms
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} (${self.price_per_night}/night) - {self.bed_type or ''} {self.room_size or ''}".strip()

class Reservation(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]
    reservation_code = models.CharField(max_length=10, unique=True, default=generate_reservation_code)
    guest_name = models.CharField(max_length=100)
    guest_email = models.EmailField()
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='reservations')
    check_in = models.DateField()
    check_out = models.DateField()
    num_rooms = models.PositiveIntegerField()
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.check_in >= self.check_out:
            raise ValidationError('Check-out must be after check-in.')
        if self.num_rooms > self.room.available_rooms:
            raise ValidationError(f'Only {self.room.available_rooms} rooms available.')

    def save(self, *args, **kwargs):
        if self.pk:
            # This is an update to an existing reservation
            old = Reservation.objects.get(pk=self.pk)
            
            # If room changed, restore old room's availability and deduct new room's
            if old.room_id != self.room_id:
                old.room.available_rooms += old.num_rooms
                old.room.save()
                if self.room.available_rooms < self.num_rooms:
                    raise ValidationError(f'Not enough rooms in {self.room.name}')
                self.room.available_rooms -= self.num_rooms
                self.room.save()
            
            # If num_rooms changed
            elif old.num_rooms != self.num_rooms:
                diff = self.num_rooms - old.num_rooms
                if diff > 0 and self.room.available_rooms < diff:
                    raise ValidationError(f'Only {self.room.available_rooms} additional rooms available')
                self.room.available_rooms -= diff
                self.room.save()
            
            # If status changed from active to cancelled (or vice versa)
            elif old.status == 'active' and self.status == 'cancelled':
                self.room.available_rooms += self.num_rooms
                self.room.save()
            elif old.status == 'cancelled' and self.status == 'active':
                if self.room.available_rooms < self.num_rooms:
                    raise ValidationError(f'Not enough rooms available')
                self.room.available_rooms -= self.num_rooms
                self.room.save()
        else:
            # New reservation
            if self.room.available_rooms < self.num_rooms:
                raise ValidationError(f'Only {self.room.available_rooms} rooms available')
            self.room.available_rooms -= self.num_rooms
            self.room.save()
        
        super().save(*args, **kwargs)
    def checkout(self):
        if self.status == 'active':
            self.status = 'completed'
            # When guest checks out, the room becomes available again
            self.room.available_rooms += self.num_rooms
            self.room.save()
            self.save()

    def delete(self, *args, **kwargs):
        # Restore rooms when reservation is deleted
        if self.status == 'active':
            self.room.available_rooms += self.num_rooms
            self.room.save()
        super().delete(*args, **kwargs)

    def cancel(self):
        if self.status == 'active':
            self.status = 'cancelled'
            self.room.available_rooms += self.num_rooms
            self.room.save()
            self.save()

    def __str__(self):
        return f"{self.reservation_code} - {self.guest_name}"