from fastapi import APIRouter
from backend.connectors.weather import WeatherConnector

router = APIRouter(prefix="/api/weather", tags=["weather"])
_conn = WeatherConnector()


@router.get("")
async def get_weather():
    weather = await _conn.get_current()
    if "error" in weather:
        return weather
    weather["moto_ok"] = "Motorrad OK" in _conn.motorcycle_recommendation(weather)
    weather["moto_recommendation"] = _conn.motorcycle_recommendation(weather)
    return weather


@router.get("/forecast")
async def get_forecast():
    return await _conn.get_forecast_today()
