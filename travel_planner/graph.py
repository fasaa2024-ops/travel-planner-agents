from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
from models import UserPreferences, Flight, Hotel, Activity, BudgetAnalysis, Itinerary, Preference
from data import MOCK_DB
from datetime import datetime

class PlannerState(TypedDict):
    user_prefs: UserPreferences
    flight_budget: float
    hotel_budget: float
    activity_budget: float
    best_flights: List[Flight]
    best_hotels: List[Hotel]
    best_activities: List[Activity]
    final_itinerary: Optional[Itinerary]

def allocate_budget(state: PlannerState) -> dict:
    prefs = state["user_prefs"]
    total = prefs.total_budget
    
    hotel_weight = 0.35
    activity_weight = 0.25
    flight_weight = 0.40
    
    pref_values = [p.value for p in prefs.preferences]
    if "luxury" in pref_values:
        hotel_weight = 0.50
        activity_weight = 0.20
        flight_weight = 0.30
    elif "budget" in pref_values:
        hotel_weight = 0.25
        activity_weight = 0.20
        flight_weight = 0.55

    return {
        "flight_budget": total * flight_weight,
        "hotel_budget": total * hotel_weight,
        "activity_budget": total * activity_weight,
    }

def fetch_flights(state: PlannerState) -> dict:
    prefs = state["user_prefs"]
    budget = state["flight_budget"]
    city = prefs.destination
    
    if city not in MOCK_DB:
        city = "Paris"
        
    all_flights = MOCK_DB[city]["flights"]
    affordable = [f for f in all_flights if f.price <= budget]
    
    if not affordable:
        best = sorted(all_flights, key=lambda x: x.price)[:2]
    else:
        best = sorted(affordable, key=lambda x: x.price)[:3]
        
    return {"best_flights": best}

def fetch_hotels(state: PlannerState) -> dict:
    prefs = state["user_prefs"]
    budget = state["hotel_budget"]
    city = prefs.destination
    
    if city not in MOCK_DB:
        city = "Paris"
        
    all_hotels = MOCK_DB[city]["hotels"]
    affordable = [h for h in all_hotels if h.price_per_night <= budget]
    
    if not affordable:
        best = sorted(all_hotels, key=lambda x: x.price_per_night)[:2]
    else:
        best = sorted(affordable, key=lambda x: (-x.rating, x.distance_to_center_km))[:3]
        
    return {"best_hotels": best}

def fetch_activities(state: PlannerState) -> dict:
    prefs = state["user_prefs"]
    budget = state["activity_budget"]
    city = prefs.destination
    
    if city not in MOCK_DB:
        city = "Paris"
        
    all_activities = MOCK_DB[city]["activities"]
    preferred_categories = [p.value for p in prefs.preferences]
    
    def score_activity(act):
        score = act.rating
        if act.category in preferred_categories:
            score += 0.5
        if act.price > budget:
            score -= 0.3
        return score
    
    sorted_acts = sorted(all_activities, key=score_activity, reverse=True)[:4]
    return {"best_activities": sorted_acts}

def build_final_plan(state: PlannerState) -> dict:
    prefs = state["user_prefs"]
    
    selected_flight = state["best_flights"][0]
    selected_hotel = state["best_hotels"][0]
    selected_activities = state["best_activities"]
    
    # Calculate nights
    try:
        start = datetime.strptime(prefs.start_date, "%Y-%m-%d")
        end = datetime.strptime(prefs.end_date, "%Y-%m-%d")
        nights = (end - start).days
        if nights <= 0:
            nights = 3
    except:
        nights = 3
    
    flight_cost = selected_flight.price
    hotel_cost = selected_hotel.price_per_night * nights
    activity_cost = sum(a.price for a in selected_activities)
    total = flight_cost + hotel_cost + activity_cost
    
    overage = total - prefs.total_budget
    is_over = overage > 0
    
    if is_over:
        msg = f"⚠️ Your total (${total:.2f}) is ${overage:.2f} over budget. However, we prioritized the highly-rated {selected_hotel.name} and the direct {selected_flight.airline} flight. You can swap to cheaper options to save money."
    else:
        msg = f"✅ Great news! You're ${-overage:.2f} under budget. Splurge on a souvenir!"
        
    budget_analysis = BudgetAnalysis(
        flight_allocation=state["flight_budget"],
        hotel_allocation=state["hotel_budget"],
        activity_allocation=state["activity_budget"],
        total_estimated=total,
        is_over_budget=is_over,
        overage_amount=max(0, overage),
        message=msg
    )
    
    daily_schedule = {}
    days = ["Day 1", "Day 2", "Day 3"]
    for i, day in enumerate(days):
        if i < len(selected_activities):
            daily_schedule[day] = [
                f"Morning: {selected_activities[i].name} (${selected_activities[i].price})",
                "Afternoon: Free time / Lunch"
            ]
        else:
            daily_schedule[day] = ["Relax and explore the city!"]
            
    final_itinerary = Itinerary(
        user_prefs=prefs,
        selected_flight=selected_flight,
        selected_hotel=selected_hotel,
        selected_activities=selected_activities,
        daily_schedule=daily_schedule,
        budget_analysis=budget_analysis,
        total_cost=total
    )
    
    return {"final_itinerary": final_itinerary}

def create_travel_graph():
    workflow = StateGraph(PlannerState)
    
    workflow.add_node("allocator", allocate_budget)
    workflow.add_node("flight_agent", fetch_flights)
    workflow.add_node("hotel_agent", fetch_hotels)
    workflow.add_node("activity_agent", fetch_activities)
    workflow.add_node("reviewer", build_final_plan)
    
    workflow.set_entry_point("allocator")
    workflow.add_edge("allocator", "flight_agent")
    workflow.add_edge("flight_agent", "hotel_agent")
    workflow.add_edge("hotel_agent", "activity_agent")
    workflow.add_edge("activity_agent", "reviewer")
    workflow.add_edge("reviewer", END)
    
    return workflow.compile()