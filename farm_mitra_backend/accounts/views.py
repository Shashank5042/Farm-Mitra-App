from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from accounts.serializers import SignupSerializer
from rest_framework.permissions import IsAuthenticated
from .services import fetch_and_save_weather,get_7_day_forecast,crop_weather_advisory ,generate_weather_alerts
from .models import UserCrop



from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import SignupSerializer

class SignupView(APIView):

    def post(self, request):
        serializer = SignupSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response({
                "success": True,
                "message": "User registered successfully"
            }, status=status.HTTP_201_CREATED)

        return Response({
            "success": False,
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User


class LoginJWTView(APIView):

    def post(self, request):
        mobile_number = request.data.get('mobile_number')
        password = request.data.get('password')

        if not mobile_number or not password:
            return Response(
                {"error": "Mobile number and password required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(mobile_number=mobile_number)
        except User.DoesNotExist:
            return Response(
                {"error": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.check_password(password):
            return Response(
                {"error": "Invalid credentials"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # ✅ Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        access = refresh.access_token

        # ✅ PRINT TOKENS (console)
        print("ACCESS TOKEN:", access)
        print("REFRESH TOKEN:", refresh)

        return Response({
            "success": True,
            "access": str(access),
            "refresh": str(refresh),
            "user_id": user.id,
            "mobile_number": user.mobile_number
        }, status=status.HTTP_200_OK)



from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from .serializers import CropSelectionSerializer
from .models import UserCrop

class SaveUserCropsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CropSelectionSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        user = request.user
        crops = serializer.validated_data['crops']

        # OPTIONAL: clear old selections
        UserCrop.objects.filter(user=user).delete()

        # Save new crops
        for crop in crops:
            UserCrop.objects.create(
                user=user,
                crop=crop
            )

        return Response({
            "success": True,
            "message": "Crops saved successfully"
        }, status=status.HTTP_200_OK)


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from accounts.services import get_weather_by_name


class WeatherByNameView(APIView):

    def post(self, request):
        name = request.data.get("name")

        if not name:
            return Response(
                {"error": "Place name is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        weather = get_weather_by_name(name)

        if not weather:
            return Response(
                {"error": "Unable to fetch weather data"},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response({
            "success": True,
            "data": weather
        }, status=status.HTTP_200_OK)

class SaveWeatherView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        location = request.data.get("name")

        if not location:
            return Response({"error": "Location required"}, status=400)

        weather = fetch_and_save_weather(request.user, location)

        if not weather:
            return Response({"error": "Weather fetch failed"}, status=400)

        return Response({
            "success": True,
            "message": "Weather saved",
            "temperature": weather.temperature
        })

class Forecast7DayView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        location = request.data.get("name")

        forecast = get_7_day_forecast(location)

        if not forecast:
            return Response({"error": "Forecast unavailable"}, status=400)

        return Response({
            "success": True,
            "forecast": forecast
        })


class CropWeatherAdvisoryView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        location = request.data.get("name")

        weather = fetch_and_save_weather(request.user, location)

        crops = UserCrop.objects.filter(user=request.user)

        advisories = []

        for c in crops:
            advisories.append({
                "crop": c.crop,
                "advice": crop_weather_advisory(
                    c.crop,
                    weather.temperature,
                    weather.humidity
                )
            })

        return Response({
            "success": True,
            "advisories": advisories
        })


class WeatherAlertView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        location = request.data.get("name")

        weather = fetch_and_save_weather(request.user, location)

        alerts = generate_weather_alerts(weather)

        return Response({
            "success": True,
            "alerts": alerts
        })

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import UserCrop
from .services import fetch_and_save_weather, pest_risk_by_weather_and_user_crops
class PestPredictionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        location = request.data.get("name")

        if not location:
            return Response({"error": "Location is required"}, status=400)

        # 1️⃣ Fetch weather
        weather = fetch_and_save_weather(request.user, location)

        # 2️⃣ Get user-selected crops
        user_crops_qs = UserCrop.objects.filter(user=request.user)
        user_crops = [uc.crop for uc in user_crops_qs]

        # 3️⃣ Apply pest rules ONLY to selected crops
        pest_data = pest_risk_by_weather_and_user_crops(
            user_crops=user_crops,
            temperature=weather.temperature,
            humidity=weather.humidity
        )

        # 4️⃣ Overall risk calculation
        avg_risk = sum(p["risk_percent"] for p in pest_data) // len(pest_data)
        overall_risk = (
            "High" if avg_risk >= 70 else
            "Medium" if avg_risk >= 40 else
            "Low"
        )

        return Response({
            "success": True,
            "overall_risk_level": overall_risk,
            "overall_risk_percent": avg_risk,
            "pests": pest_data
        })


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from accounts.services import get_crop_price_from_dataset


class CropPriceView(APIView):

    def post(self, request):
        district = request.data.get("district")
        village = request.data.get("village")
        crop = request.data.get("crop")

        if not district or not village or not crop:
            return Response(
                {"error": "district, village and crop are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        data = get_crop_price_from_dataset(district, village, crop)

        if not data:
            return Response(
                {"error": "No matching data found in dataset"},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response({
            "success": True,
            "data": data
        })
