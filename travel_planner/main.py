from models import UserPreferences, Preference
from graph import create_travel_graph

print("🌟 Welcome to the Intelligent Travel Planner! 🌟")
print("Creating a sample trip to Paris for 3 days...")

user = UserPreferences(
    destination="Paris",
    start_date="2026-07-01",
    end_date="2026-07-04",
    total_budget=2000.00,
    travelers=2,
    preferences=[Preference.LUXURY, Preference.FOODIE]
)

app = create_travel_graph()

print("\n🤖 Agents are thinking... (allocating budget, searching flights/hotels/activities)")
result_state = app.invoke({"user_prefs": user})
itinerary = result_state["final_itinerary"]

print("\n" + "="*50)
print("✈️ YOUR FINAL ITINERARY ✈️")
print("="*50)

print(f"\nDestination: {itinerary.user_prefs.destination}")
print(f"Flight: {itinerary.selected_flight.airline} - ${itinerary.selected_flight.price:.2f} ({itinerary.selected_flight.departure_time} -> {itinerary.selected_flight.arrival_time})")
print(f"Hotel: {itinerary.selected_hotel.name} (⭐ {itinerary.selected_hotel.rating}) - ${itinerary.selected_hotel.price_per_night:.2f}/night")
print(f"Activities: {', '.join([a.name for a in itinerary.selected_activities])}")

print("\n📅 DAILY SCHEDULE:")
for day, activities in itinerary.daily_schedule.items():
    print(f"  {day}:")
    for item in activities:
        print(f"    - {item}")

print("\n" + "="*50)
print("💰 BUDGET ANALYSIS (Soft-Guided Result):")
print(f"Total Estimated Cost: ${itinerary.total_cost:.2f}")
print(itinerary.budget_analysis.message)
print("="*50)