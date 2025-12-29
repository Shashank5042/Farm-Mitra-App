from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin , User
from django.db import models

class UserManager(BaseUserManager):
    def create_user(self, mobile_number, password=None, **extra_fields):
        if not mobile_number:
            raise ValueError("Mobile number is required")

        user = self.model(
            mobile_number=mobile_number,
            **extra_fields
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, mobile_number, password, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(mobile_number, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    full_name = models.CharField(max_length=100)
    mobile_number = models.CharField(max_length=15, unique=True)

    village = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    state = models.CharField(max_length=100)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = 'mobile_number'
    REQUIRED_FIELDS = ['full_name']

    objects = UserManager()

    def __str__(self):
        return self.mobile_number
    
class UserLocation(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="location")

    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    village = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pin_code = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.user.username} - {self.village}, {self.district}"

class UserCrop(models.Model):
    CROP_CHOICES = [
        ('wheat', 'Wheat'),
        ('rice', 'Rice'),
        ('cotton', 'Cotton'),
        ('sugarcane', 'Sugarcane'),
        ('vegetables', 'Vegetables'),
        ('fruits', 'Fruits'),
        ('pulses', 'Pulses'),
        ('oilseeds', 'Oilseeds'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='selected_crops'
    )

    crop = models.CharField(
        max_length=20,
        choices=CROP_CHOICES
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'crop')  # prevent duplicates


class WeatherRecord(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    location = models.CharField(max_length=100)

    temperature = models.FloatField()
    humidity = models.IntegerField()
    weather = models.CharField(max_length=100)
    wind_speed = models.FloatField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.location} - {self.created_at}"


from django.db import models
from django.contrib.auth.models import User


class PestDetection(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    crop = models.CharField(max_length=50)
    crop_stage = models.CharField(max_length=50)
    image = models.ImageField(upload_to="pest_images/")
    pest_name = models.CharField(max_length=100)
    risk_level = models.CharField(max_length=20)
    risk_percent = models.IntegerField()
    severity = models.CharField(max_length=20)
    spread_risk = models.IntegerField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.pest_name} - {self.crop}"


