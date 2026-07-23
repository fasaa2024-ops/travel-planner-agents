from pydantic import BaseModel
from typing import List, Optional
from enum import Enum

class Preference(str, Enum):
    BUDGET = "budget"
    MODERATE = "moderate"
    LUXURY = "luxury"
    ADVENTURE = "adventure"
    CULTURE = "culture"
    FOODIE = "foodie"

class UserPreferences(BaseModel):
    destination: str
    start_date: str
    end_date: str
    total_budget: float
    travelers: int = 1
    preferences: List[Preference] = [Preference.MODERATE]

class Flight(BaseModel):
    airline: str
    departure_time: str
    arrival_time: str
    price: float
    duration_hours: float
    stops: int

class Hotel(BaseModel):
    name: str
    address: str
    rating: float
    price_per_night: float
    amenities: List[str]
    distance_to_center_km: float

class Activity(BaseModel):
    name: str
    description: str
    price: float
    duration_hours: float
    category: str
    rating: float

class BudgetAnalysis(BaseModel):
    flight_allocation: float
    hotel_allocation: float
    activity_allocation: float
    total_estimated: float
    is_over_budget: bool
    overage_amount: float = 0.0
    message: str

class Itinerary(BaseModel):
    user_prefs: UserPreferences
    selected_flight: Optional[Flight] = None
    selected_hotel: Optional[Hotel] = None
    selected_activities: List[Activity] = []
    daily_schedule: dict
    budget_analysis: Optional[BudgetAnalysis] = None
    total_cost: float = 0.0