from django.urls import path
from .views import *

urlpatterns = [
    path('login-jwt/', LoginJWTView.as_view(), name='login-jwt'),
    path('signup/', SignupView.as_view(), name='signup'),
    path('weather-by-name/', WeatherByNameView.as_view(), name='weather-by-name'),
    path('save-weather/', SaveWeatherView.as_view()),
    path('forecast-7days/', Forecast7DayView.as_view()),
    path('crop-advisory/', CropWeatherAdvisoryView.as_view()),
    path('weather-alerts/', WeatherAlertView.as_view()),
    path('pest-prediction/', PestPredictionView.as_view()),
    path("mandi-price/", CropPriceView.as_view()),


]
