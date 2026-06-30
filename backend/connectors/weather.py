import httpx
from backend.connectors.base import Connector, SyncResult
from backend.config import settings

OWM_URL = "https://api.openweathermap.org/data/2.5/weather"
OWM_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"


class WeatherConnector(Connector):
    name = "weather"

    def __init__(self):
        self.enabled = settings.enable_weather and bool(settings.openweather_api_key)

    async def health_check(self) -> bool:
        return self.enabled

    async def sync(self) -> SyncResult:
        if not self.enabled:
            return self.disabled_result()
        data = await self.get_current()
        return SyncResult(
            connector=self.name,
            status="ok" if "error" not in data else "error",
            items_synced=1 if "error" not in data else 0,
            error=data.get("error", ""),
        )

    async def get_current(self) -> dict:
        """Aktuelles Wetter für Philipps Heimatort."""
        if not settings.openweather_api_key:
            return {"error": "Kein OpenWeatherMap API-Key konfiguriert"}
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.get(OWM_URL, params={
                    "lat": settings.home_lat,
                    "lon": settings.home_lon,
                    "appid": settings.openweather_api_key,
                    "units": "metric",
                    "lang": "de",
                })
                data = r.json()
                if r.status_code != 200:
                    return {"error": data.get("message", "API-Fehler")}
                return {
                    "city": data["name"],
                    "temp": round(data["main"]["temp"]),
                    "feels_like": round(data["main"]["feels_like"]),
                    "description": data["weather"][0]["description"],
                    "wind_speed": round(data["wind"]["speed"] * 3.6),  # m/s → km/h
                    "rain": data.get("rain", {}).get("1h", 0),
                    "icon": data["weather"][0]["icon"],
                }
        except Exception as e:
            return {"error": str(e)}

    async def get_forecast_today(self) -> list[dict]:
        """Stündliche Vorhersage für heute."""
        if not settings.openweather_api_key:
            return []
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.get(OWM_FORECAST_URL, params={
                    "lat": settings.home_lat,
                    "lon": settings.home_lon,
                    "appid": settings.openweather_api_key,
                    "units": "metric",
                    "lang": "de",
                    "cnt": 8,  # 8 × 3h = 24h
                })
                data = r.json()
                slots = []
                for item in data.get("list", []):
                    slots.append({
                        "time": item["dt_txt"],
                        "temp": round(item["main"]["temp"]),
                        "description": item["weather"][0]["description"],
                        "rain_prob": round(item.get("pop", 0) * 100),
                    })
                return slots
        except Exception:
            return []

    def motorcycle_recommendation(self, weather: dict) -> str:
        """Motorrad oder Zug? Einfache Empfehlung basierend auf Wetter."""
        if "error" in weather:
            return "Wetter nicht verfügbar — prüfe selbst ob Motorrad passt."
        rain = weather.get("rain", 0)
        wind = weather.get("wind_speed", 0)
        temp = weather.get("temp", 15)
        desc = weather.get("description", "").lower()

        if rain > 0.5 or "regen" in desc or "schauer" in desc or "gewitter" in desc:
            return f"Zug empfohlen — Regen ({desc}, {rain:.1f} mm/h)"
        if wind > 50:
            return f"Zug empfohlen — Starker Wind ({wind} km/h)"
        if temp < 5:
            return f"Zug empfohlen — Zu kalt ({temp}°C)"
        return f"Motorrad OK — {weather['description']}, {temp}°C, Wind {wind} km/h"
