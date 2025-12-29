import requests
from django.conf import settings


def get_weather_by_name(name):
    """
    Fetch current weather using place name
    """

    url = "https://api.openweathermap.org/data/2.5/weather"

    params = {
        "q": name,
        "appid": settings.WEATHER_API_KEY,
        "units": "metric"
    }

    response = requests.get(url, params=params, timeout=10)

    if response.status_code != 200:
        return None

    data = response.json()

    return {
        "location": data.get("name"),
        "temperature": data["main"]["temp"],
        "humidity": data["main"]["humidity"],
        "weather": data["weather"][0]["description"],
        "wind_speed": data["wind"]["speed"]
    }


import requests
from django.conf import settings
from .models import WeatherRecord

def fetch_and_save_weather(user, location):
    url = "https://api.openweathermap.org/data/2.5/weather"

    params = {
        "q": location,
        "appid": settings.WEATHER_API_KEY,
        "units": "metric"
    }

    response = requests.get(url, params=params, timeout=10)

    if response.status_code != 200:
        return None

    data = response.json()

    weather_obj = WeatherRecord.objects.create(
        user=user,
        location=location,
        temperature=data["main"]["temp"],
        humidity=data["main"]["humidity"],
        weather=data["weather"][0]["description"],
        wind_speed=data["wind"]["speed"]
    )

    return weather_obj


def get_7_day_forecast(location):
    geo_url = "https://api.openweathermap.org/geo/1.0/direct"
    forecast_url = "https://api.openweathermap.org/data/2.5/forecast"

    geo_res = requests.get(geo_url, params={
        "q": location,
        "limit": 1,
        "appid": settings.WEATHER_API_KEY
    })

    if geo_res.status_code != 200 or not geo_res.json():
        return None

    lat = geo_res.json()[0]["lat"]
    lon = geo_res.json()[0]["lon"]

    forecast_res = requests.get(forecast_url, params={
        "lat": lat,
        "lon": lon,
        "appid": settings.WEATHER_API_KEY,
        "units": "metric"
    })

    data = forecast_res.json()["list"]

    forecast = []
    for item in data[::8]:  # daily
        forecast.append({
            "date": item["dt_txt"],
            "temp": item["main"]["temp"],
            "weather": item["weather"][0]["description"]
        })

    return forecast

def crop_weather_advisory(crop, temperature, humidity):
    advice = []

    if crop in ['wheat', 'rice'] and temperature > 35:
        advice.append("High temperature – irrigate and avoid fertilizer")

    if crop == 'cotton' and humidity > 80:
        advice.append("High pest risk – monitor bollworms")

    if crop == 'vegetables' and humidity > 75:
        advice.append("Fungal risk – avoid overhead irrigation")

    if not advice:
        advice.append("Weather is suitable")

    return advice


def generate_weather_alerts(weather):
    alerts = []

    if weather.temperature > 40:
        alerts.append("🔥 Heatwave alert – irrigate crops immediately")

    if weather.wind_speed > 15:
        alerts.append("🌪️ Strong wind – secure crops")

    if weather.humidity > 85:
        alerts.append("⚠️ High humidity – disease risk")

    return alerts

def pest_risk_by_weather_and_user_crops(user_crops, temperature, humidity):
    """
    user_crops: list of crop names selected by user
    temperature: float (°C)
    humidity: int (%)
    """

    pest_results = []

    # 🐛 APHIDS → WHEAT
    if "wheat" in user_crops:
        if temperature > 28 and humidity > 60:
            risk_percent = 75
            risk_level = "High Risk"
            reason = "High temperature and humidity favor aphid outbreak"
        else:
            risk_percent = 30
            risk_level = "Low Risk"
            reason = "Weather conditions not favorable"

        pest_results.append({
            "pest_name": "Aphids",
            "crop": "Wheat",
            "risk_level": risk_level,
            "risk_percent": risk_percent,
            "reason": reason
        })

    # 🐛 STEM BORER → RICE
    if "rice" in user_crops:
        if 25 <= temperature <= 35:
            risk_percent = 45
            risk_level = "Medium Risk"
            reason = "Temperature suitable for stem borer activity"
        else:
            risk_percent = 20
            risk_level = "Low Risk"
            reason = "Temperature outside risk range"

        pest_results.append({
            "pest_name": "Stem Borer",
            "crop": "Rice",
            "risk_level": risk_level,
            "risk_percent": risk_percent,
            "reason": reason
        })

    # 🐛 BOLLWORM → COTTON
    if "cotton" in user_crops:
        if temperature > 30 and humidity < 70:
            risk_percent = 25
            risk_level = "Medium Risk"
            reason = "Warm and dry conditions favor bollworm"
        else:
            risk_percent = 15
            risk_level = "Low Risk"
            reason = "Weather not favorable for bollworm"

        pest_results.append({
            "pest_name": "Bollworm",
            "crop": "Cotton",
            "risk_level": risk_level,
            "risk_percent": risk_percent,
            "reason": reason
        })

    # 🚫 NO PEST RULES YET (SAFE CROPS)
    safe_crops = ["sugarcane", "vegetables", "fruits", "pulses", "oilseeds"]
    for crop in safe_crops:
        if crop in user_crops:
            pest_results.append({
                "pest_name": "No Major Pest Risk",
                "crop": crop.capitalize(),
                "risk_level": "Low Risk",
                "risk_percent": 10,
                "reason": "No major pest risk rules defined for current weather"
            })

    return pest_results

import pandas as pd
import os

# ===============================
# SAFE ABSOLUTE PATH
# ===============================

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(CURRENT_DIR, "datasets", "commodity_price.csv")

print("📂 LOOKING FOR DATASET AT:", DATASET_PATH)

if not os.path.exists(DATASET_PATH):
    raise FileNotFoundError(f"❌ CSV NOT FOUND AT: {DATASET_PATH}")

# ===============================
# LOAD & NORMALIZE DATASET
# ===============================

DF = pd.read_csv(DATASET_PATH)

# Normalize column names
DF.columns = DF.columns.str.lower().str.strip()

# Rename dataset columns to standard names
DF.rename(columns={
    "state": "state",
    "district": "district",
    "village": "village",
    "crop": "crop",
    "modal_x0020_price": "price"
}, inplace=True)

# Normalize text values
for col in ["state", "district", "village", "crop"]:
    DF[col] = DF[col].astype(str).str.lower().str.strip()


# ===============================
# PRICE FETCH FUNCTION
# ===============================

def get_crop_price_from_dataset(district, village, crop):
    district = district.lower().strip()
    village = village.lower().strip()
    crop = crop.lower().strip()

    base = DF[
        (DF["district"].str.contains(district, na=False)) &
        (DF["crop"].str.contains(crop, na=False))
    ]

    if base.empty:
        return None

    village_match = base[base["village"].str.contains(village, na=False)]

    if not village_match.empty:
        row = village_match.iloc[0]
    else:
        row = base.sort_values("price", ascending=False).iloc[0]

    return {
        "state": row["state"].title(),
        "district": row["district"].title(),
        "village": row["village"].title(),
        "crop": row["crop"],
        "price_per_quintal": int(row["price"])
    }



