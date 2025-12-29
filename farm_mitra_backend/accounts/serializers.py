from rest_framework import serializers
from .models import User

class SignupSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            'full_name',
            'mobile_number',
            'password',
            'confirm_password',
            'village',
            'district',
            'state'
        ]

    def validate_mobile_number(self, value):
        if User.objects.filter(mobile_number=value).exists():
            raise serializers.ValidationError("Mobile number already registered")
        return value

    def validate(self, data):
        if data['password'] != data['confirm_password']:
            raise serializers.ValidationError("Passwords do not match")
        return data

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        password = validated_data.pop('password')

        user = User.objects.create_user(
            password=password,
            **validated_data
        )
        return user


from django.contrib.auth import authenticate
from rest_framework import serializers
from .models import User

class LoginSerializer(serializers.Serializer):
    mobile_number = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        mobile_number = data.get("mobile_number")
        password = data.get("password")

        if not mobile_number or not password:
            raise serializers.ValidationError("Mobile number and password are required")

        try:
            user = User.objects.get(mobile_number=mobile_number)
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid mobile number or password")

        if not user.check_password(password):
            raise serializers.ValidationError("Invalid mobile number or password")

        if not user.is_active:
            raise serializers.ValidationError("User account is inactive")

        data['user'] = user
        return data

from rest_framework import serializers
from .models import UserCrop

class CropSelectionSerializer(serializers.Serializer):
    crops = serializers.ListField(
        child=serializers.ChoiceField(
            choices=[
                'wheat', 'rice', 'cotton', 'sugarcane',
                'vegetables', 'fruits', 'pulses', 'oilseeds'
            ]
        )
    )
