from django import forms
from .models import Reservation, Room

class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ['guest_name', 'guest_email', 'room', 'check_in', 'check_out', 'num_rooms']
        widgets = {
            'check_in': forms.DateInput(attrs={'type': 'date'}),
            'check_out': forms.DateInput(attrs={'type': 'date'}),
        }
    def clean(self):
        cleaned_data = super().clean()
        room = cleaned_data.get('room')
        num_rooms = cleaned_data.get('num_rooms')
        
        if room and num_rooms:
            if num_rooms > room.available_rooms:
                raise forms.ValidationError(
                    f'Only {room.available_rooms} room(s) of type "{room.name}" are currently available. '
                    f'You requested {num_rooms}. Please reduce the number of rooms.'
                )
        return cleaned_data
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['room'].queryset = Room.objects.filter(available_rooms__gt=0)
        # self.fields['room'].label_from_instance = lambda obj: f"{obj.name} - ${obj.price_per_night}/night (Available: {obj.available_rooms})"
        self.fields['room'].label_from_instance = lambda obj: f"{obj.name} - ${obj.price_per_night}/night "

class RoomForm(forms.ModelForm):
    available_rooms_display = forms.IntegerField(label='Available Rooms', required=False, disabled=True, help_text='Automatically calculated based on reservations.')

    class Meta:
        model = Room
        fields = [
            'name', 'description', 'price_per_night', 'total_rooms',
            'max_guests', 'room_size', 'bed_type', 'floor_level',
            'view_type', 'has_balcony', 'has_patio', 'amenities',
            'free_cancellation', 'free_breakfast', 'free_airport_shuttle',
            'free_parking', 'inner_phone', 'image'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'amenities': forms.Textarea(attrs={'rows': 2, 'placeholder': 'e.g., Air conditioning, Free WiFi, Minibar, Soundproofing'}),
            'has_balcony': forms.CheckboxInput(attrs={'class': 'w-4 h-4 mt-1'}),
            'has_patio': forms.CheckboxInput(attrs={'class': 'w-4 h-4 mt-1'}),
            'free_cancellation': forms.CheckboxInput(attrs={'class': 'w-4 h-4 mt-1'}),
            'free_breakfast': forms.CheckboxInput(attrs={'class': 'w-4 h-4 mt-1'}),
            'free_airport_shuttle': forms.CheckboxInput(attrs={'class': 'w-4 h-4 mt-1'}),
            'free_parking': forms.CheckboxInput(attrs={'class': 'w-4 h-4 mt-1'}),
        }
        help_texts = {
            'room_size': 'e.g., 32 m²',
            'bed_type': 'e.g., 1 extra-large double bed',
            'floor_level': 'e.g., High floor, Ground floor',
            'view_type': 'e.g., Garden view, Mountain view, City view',
            'amenities': 'Separate with commas or list each on a new line',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['available_rooms_display'].initial = self.instance.available_rooms

class UserLookupForm(forms.Form):
    email = forms.EmailField()
    code = forms.CharField(max_length=10)