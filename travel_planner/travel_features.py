import requests

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    95: "Thunderstorm",
}


def normalize_weather_summary(weather_payload: dict, destination: str) -> str:
    try:
        daily = weather_payload.get("daily", {})
        max_temp = daily.get("temperature_2m_max", [None])[0]
        min_temp = daily.get("temperature_2m_min", [None])[0]
        precipitation = daily.get("precipitation_sum", [None])[0]
        code = daily.get("weathercode", [None])[0]
        condition = WEATHER_CODES.get(code, "Mixed conditions")
        return f"{destination}: {condition} • High {max_temp}°C / Low {min_temp}°C • Precipitation {precipitation} mm"
    except Exception:
        return f"{destination}: Weather data unavailable"


def normalize_exchange_rate(rate_payload: dict, base: str, target: str) -> str:
    try:
        rate = rate_payload.get("rates", {}).get(target)
        if rate is None:
            return f"1 {base} = 1 {target}"
        return f"1 {base} = {rate:.2f} {target}"
    except Exception:
        return f"1 {base} = 1 {target}"


def get_weather_snapshot(destination: str, travel_date: str) -> str:
    try:
        geocode_response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": destination, "count": 1, "language": "en", "format": "json"},
            timeout=8,
        )
        geocode_response.raise_for_status()
        geocode_data = geocode_response.json()
        if not geocode_data.get("results"):
            return f"{destination}: Weather data unavailable"

        result = geocode_data["results"][0]
        lat = result["latitude"]
        lon = result["longitude"]

        weather_response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weathercode",
                "timezone": "auto",
                "forecast_days": 3,
            },
            timeout=8,
        )
        weather_response.raise_for_status()
        weather_payload = weather_response.json()
        return normalize_weather_summary(weather_payload, destination)
    except Exception:
        return f"{destination}: Weather data unavailable"


def get_exchange_rate(base: str, target: str) -> str:
    if base == target:
        return f"1 {base} = 1 {target}"

    try:
        response = requests.get(
            f"https://api.frankfurter.app/latest?from={base}&to={target}",
            timeout=8,
        )
        response.raise_for_status()
        payload = response.json()
        return normalize_exchange_rate(payload, base, target)
    except Exception:
        return f"1 {base} = 1 {target}"
