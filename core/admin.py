from django.contrib import admin
from .models import Room, Reservation

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'price_per_night', 'total_rooms', 'available_rooms', 'inner_phone')

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('reservation_code', 'guest_name', 'room', 'check_in', 'check_out', 'status')
    list_filter = ('status', 'room')