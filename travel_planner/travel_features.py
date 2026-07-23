import re
from collections import Counter
from datetime import datetime
from urllib.parse import quote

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


KNOWN_DESTINATIONS = [
    "Paris",
    "Tokyo",
    "New York",
    "Dubai",
    "Santorini",
    "Cape Town",
    "London",
    "Singapore",
    "Lagos",
    "Toronto",
]

STYLE_KEYWORDS = {
    "Luxury": ["luxury", "premium", "splurge", "opulent"],
    "Budget": ["budget", "cheap", "affordable", "value"],
    "Adventure": ["adventure", "beach", "outdoor", "active", "hiking", "nature"],
    "Culture": ["culture", "museum", "history", "art", "heritage"],
    "Foodie": ["food", "foodie", "culinary", "restaurant", "dining", "wine"],
}

LOCAL_GUIDE_TIPS = {
    "Paris": [
        "Book museum entry at the start of the day to avoid crowds.",
        "Enjoy a sunset walk along the Seine for classic city views.",
    ],
    "Tokyo": [
        "Carry cash for smaller cafés and local markets.",
        "Plan your train routes in advance to save time.",
    ],
    "Dubai": [
        "Keep lightweight layers for the indoor climate.",
        "Try a desert evening experience for a memorable finale.",
    ],
    "Santorini": [
        "Watch sunset from Oia with a reservation if possible.",
        "Choose a hotel with a caldera view for the best experience.",
    ],
    "Cape Town": [
        "Allow extra time for scenic coastal drives.",
        "Pack a light jacket for cooler evenings.",
    ],
    "New York": [
        "Use subway planning to maximize your day.",
        "Reserve popular restaurants early for a smoother trip.",
    ],
}


def parse_nlp_trip_request(text: str) -> dict:
    if not text:
        return {"budget": None, "destination": None, "styles": [], "duration_days": None}

    normalized = text.casefold()
    budget = None
    match = re.search(r"\$(\d+(?:,\d{3})*(?:\.\d+)?)", text)
    if match:
        budget = float(match.group(1).replace(",", ""))
    else:
        fallback = re.search(r"\b(\d{3,4})\b", text)
        if fallback:
            budget = float(fallback.group(1))

    destination = None
    for name in KNOWN_DESTINATIONS:
        if name.casefold() in normalized:
            destination = name
            break

    styles = []
    for style, keywords in STYLE_KEYWORDS.items():
        if any(keyword in normalized for keyword in keywords):
            styles.append(style)

    if not styles and "beach" in normalized:
        styles.append("Adventure")
    if not styles and "luxury" in normalized:
        styles.append("Luxury")

    duration_days = None
    duration_match = re.search(r"(\d+)\s*(day|days|night|nights)", text, re.I)
    if duration_match:
        duration_days = int(duration_match.group(1))

    return {"budget": budget, "destination": destination, "styles": styles, "duration_days": duration_days}


def analyze_review_sentiment(review: str) -> dict:
    if not review:
        return {"label": "neutral", "score": 0, "summary": "No review provided."}

    normalized = review.casefold()
    positive_hits = sum(1 for keyword in ["love", "loved", "amazing", "great", "excellent", "beautiful", "enjoyed", "perfect"] if keyword in normalized)
    negative_hits = sum(1 for keyword in ["bad", "terrible", "awful", "hate", "hated", "poor", "disappointing", "overpriced"] if keyword in normalized)
    score = positive_hits - negative_hits

    if score > 0:
        label = "positive"
        summary = "The review reads as upbeat and encouraging."
    elif score < 0:
        label = "negative"
        summary = "The review points to some concerns that are worth addressing."
    else:
        label = "neutral"
        summary = "The review is balanced and does not clearly lean positive or negative."

    return {"label": label, "score": score, "summary": summary}


def build_mood_board_prompt(destination: str, styles: list[str] | None = None) -> str:
    style_text = ", ".join(styles or ["modern", "elegant"])
    return (
        f"Create an editorial travel mood board for {destination} with {style_text} energy, "
        "warm lighting, premium textures, coastal or urban atmosphere, and a cinematic composition."
    )


def optimize_activity_order(activities: list[dict], preferences: list[str] | None = None) -> list[dict]:
    preferences = [pref.lower() for pref in preferences or []]
    ranked = []
    for activity in activities:
        name = str(activity.get("name", "")).lower()
        category = str(activity.get("category", "")).lower()
        score = 0
        if "adventure" in preferences and any(keyword in name or keyword in category for keyword in ["beach", "outdoor", "adventure", "nature", "hike"]):
            score -= 1
        if "culture" in preferences and any(keyword in name or keyword in category for keyword in ["museum", "history", "art", "gallery", "cultural"]):
            score -= 1
        if "foodie" in preferences and any(keyword in name or keyword in category for keyword in ["food", "dining", "culinary", "restaurant"]):
            score -= 1
        if "luxury" in preferences and any(keyword in name or keyword in category for keyword in ["spa", "luxury", "suite", "dining"]):
            score -= 1
        ranked.append((score, activity))

    ranked.sort(key=lambda item: item[0])
    return [activity for _, activity in ranked]


def build_collaboration_summary(itinerary, user_name: str | None = None) -> str:
    if itinerary is None:
        return "No itinerary available yet."

    destination = getattr(getattr(itinerary, "user_prefs", None), "destination", "your destination")
    traveler = user_name or "your group"
    return (
        f"{traveler} is planning a trip to {destination}. "
        "Share this summary with friends so everyone can align on flights, hotel, and activities."
    )


def build_local_guide(destination: str, preferences: list[str] | None = None) -> list[str]:
    tips = LOCAL_GUIDE_TIPS.get(destination, ["Reserve popular attractions early for a smoother experience."])
    if preferences and any(pref.lower() == "foodie" for pref in preferences):
        tips.append("Try a local food market or chef-led tasting experience for a rich cultural angle.")
    if preferences and any(pref.lower() == "adventure" for pref in preferences):
        tips.append("Book one outdoor activity early and keep a backup option for weather changes.")
    return tips


def build_packing_list(destination: str, start_date: datetime | None = None, end_date: datetime | None = None, travelers: int = 1, temperature_c: float | None = None, weather_condition: str | None = None) -> list[str]:
    essentials = [
        "Travel documents",
        "Phone charger",
        "Toiletries",
        f"{max(1, (end_date - start_date).days + 1) if start_date and end_date else 3} days of clothing",
        "Comfortable walking shoes",
    ]

    hot_weather = temperature_c is not None and temperature_c >= 25
    cold_weather = temperature_c is not None and temperature_c <= 15
    destination_hot = destination in {"Dubai", "Santorini", "Cape Town"}
    destination_cold = destination in {"Tokyo", "Paris", "New York"}

    if hot_weather or destination_hot:
        essentials.extend(["Light clothing", "Sunglasses", "Swimwear", "Sunscreen"])
    elif cold_weather or destination_cold:
        essentials.extend(["Layered clothing", "Compact umbrella", "Warm jacket"])
    else:
        essentials.extend(["Light layers", "Water bottle"])

    if weather_condition and "rain" in weather_condition.lower():
        essentials.append("Compact umbrella")
    if temperature_c is not None and temperature_c < 10:
        essentials.append("Warm hat")
    if travelers > 1:
        essentials.append("Shared travel adapter")

    return essentials


def build_payment_checkout_summary(destination: str, total: float, currency: str = "USD", method: str = "Card") -> dict:
    booking_reference = f"NN-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    summary = (
        f"{method} payment reserved for {destination} • Total {currency} {total:,.2f} • "
        f"Booking reference {booking_reference}"
    )
    return {
        "booking_reference": booking_reference,
        "payment_method": method,
        "summary": summary,
        "total": total,
        "currency": currency,
    }


def build_social_share_message(destination: str, departure_city: str, traveler_name: str | None = None) -> str:
    traveler = traveler_name or "A traveler"
    return (
        f"{traveler} is planning a premium escape from {departure_city} to {destination} with N & N Travel Planner. "
        "The itinerary is refined, practical, and ready to book."
    )


def build_admin_dashboard_summary(trip_history: list[dict] | None = None, user_rows: list[dict] | None = None) -> dict:
    trips = trip_history or []
    users = user_rows or []
    destinations = Counter(row.get("destination", "Unknown") for row in trips if row.get("destination"))
    top_destination = destinations.most_common(1)[0][0] if destinations else "No trips yet"
    latest_trip = None
    if trips:
        latest_trip = max(trips, key=lambda row: row.get("created_at") or "")

    return {
        "total_trips": len(trips),
        "total_users": len(users),
        "top_destination": top_destination,
        "latest_trip": latest_trip,
        "share_link": f"https://twitter.com/intent/tweet?text={quote(build_social_share_message(top_destination if top_destination != 'No trips yet' else 'your destination', 'your departure city', 'N & N'))}",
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


def get_weather_context(destination: str, travel_date: str) -> dict:
    try:
        geocode_response = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": destination, "count": 1, "language": "en", "format": "json"},
            timeout=8,
        )
        geocode_response.raise_for_status()
        geocode_data = geocode_response.json()
        if not geocode_data.get("results"):
            return {"destination": destination, "average_temperature_c": None, "condition": None, "summary": f"{destination}: Weather data unavailable"}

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
        daily = weather_payload.get("daily", {})
        max_temp = daily.get("temperature_2m_max", [None])[0]
        min_temp = daily.get("temperature_2m_min", [None])[0]
        code = daily.get("weathercode", [None])[0]
        condition = WEATHER_CODES.get(code, "Mixed conditions")
        average_temp = None
        if max_temp is not None and min_temp is not None:
            average_temp = round((max_temp + min_temp) / 2, 1)
        summary = normalize_weather_summary(weather_payload, destination)
        return {
            "destination": destination,
            "average_temperature_c": average_temp,
            "max_temperature_c": max_temp,
            "min_temperature_c": min_temp,
            "condition": condition,
            "summary": summary,
        }
    except Exception:
        return {"destination": destination, "average_temperature_c": None, "condition": None, "summary": f"{destination}: Weather data unavailable"}


def get_weather_snapshot(destination: str, travel_date: str) -> str:
    return get_weather_context(destination, travel_date).get("summary", f"{destination}: Weather data unavailable")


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
