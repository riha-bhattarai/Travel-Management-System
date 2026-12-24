from django.db import models
from django.contrib.auth.models import User



class TourPackage(models.Model):

    package_name = models.CharField(
        max_length=100
    )

    destination = models.CharField(
        max_length=100
    )

    description = models.TextField()

    itinerary = models.TextField(
        blank=True
    )

    duration = models.CharField(
        max_length=50
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    available_seats = models.IntegerField()

    start_date = models.DateField()

    transportation = models.CharField(
        max_length=50,
        default='Tourist Bus'
    )

    accommodation = models.CharField(
        max_length=100,
        blank=True
    )

    meals = models.CharField(
        max_length=100,
        blank=True
    )

    sightseeing = models.TextField(
        blank=True
    )

    def __str__(self):
        return self.package_name


class Booking(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    customer_name = models.CharField(
        max_length=100
    )

    customer_email = models.EmailField()

    tour_package = models.ForeignKey(
        TourPackage,
        on_delete=models.CASCADE
    )

    booking_date = models.DateField(
        auto_now_add=True
    )

    number_of_people = models.IntegerField()

    transportation_upgrade = models.CharField(
        max_length=50,
        default='None'
    )

    transportation_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    status = models.CharField(
        max_length=20,
        default='Pending'
    )

    def __str__(self):
        return self.customer_name



class Payment(models.Model):

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    payment_method = models.CharField(
        max_length=50
    )

    payment_date = models.DateField(
        auto_now_add=True
    )

    status = models.CharField(
        max_length=20,
        default='Pending'
    )

    def __str__(self):
        return str(self.booking)
    
class Notification(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    message = models.CharField(max_length=255)

    activity_type = models.CharField(max_length=50)

    created_at = models.DateTimeField(auto_now_add=True)

    is_read = models.BooleanField(default=False)

    def __str__(self):
        return self.message
    class PlaceToVisit(models.Model):

    tour_package = models.ForeignKey(
        TourPackage,
        on_delete=models.CASCADE,
        related_name='places_to_visit'
    )

    name = models.CharField(max_length=100)

    description = models.TextField()

    address = models.CharField(
        max_length=255,
        blank=True
    )

    image_url = models.URLField(
        blank=True
    )

    map_url = models.URLField(
        blank=True
    )

    def __str__(self):
        return self.name




class NearbyPlace(models.Model):

    PLACE_TYPES = [
        ('Hospital', 'Hospital'),
        ('Police Station', 'Police Station'),
        ('ATM', 'ATM'),
        
    ]

    tour_package = models.ForeignKey(
        TourPackage,
        on_delete=models.CASCADE,
        related_name='nearby_places'
    )

    name = models.CharField(max_length=100)

    place_type = models.CharField(
        max_length=30,
        choices=PLACE_TYPES,
        default='Other'
    )

    address = models.CharField(max_length=255)

    distance = models.CharField(
        max_length=50,
        blank=True
    )

    map_url = models.URLField(
        blank=True
    )

    def __str__(self):
        return f"{self.name} - {self.place_type}"