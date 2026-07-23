from models import UserPreferences, Preference
from graph import create_travel_graph
from datetime import datetime

def get_user_input():
    """Collect travel preferences from the user"""
    print("\n" + "="*60)
    print("🌍 INTELLIGENT TRAVEL PLANNER 🌍")
    print("="*60)
    
    # Get destination
    print("\n📍 Available destinations: Paris, Tokyo, New York")
    destination = input("Where do you want to go? ").strip()
    while destination not in ["Paris", "Tokyo", "New York"]:
        print("❌ Please choose from: Paris, Tokyo, New York")
        destination = input("Where do you want to go? ").strip()
    
    # Get dates
    print("\n📅 Please enter your travel dates (YYYY-MM-DD)")
    start_date = input("Start date: ").strip()
    end_date = input("End date: ").strip()
    
    # Validate dates
    try:
        datetime.strptime(start_date, "%Y-%m-%d")
        datetime.strptime(end_date, "%Y-%m-%d")
    except ValueError:
        print("⚠️ Invalid date format. Using default (2026-07-01 to 2026-07-04)")
        start_date = "2026-07-01"
        end_date = "2026-07-04"
    
    # Get budget
    try:
        budget = float(input("\n💰 What's your total budget in USD? $").strip())
    except ValueError:
        print("⚠️ Invalid budget. Using $2000")
        budget = 2000.00
    
    # Get preferences
    print("\n🎯 What's your travel style?")
    print("  1. Budget (cheapest options)")
    print("  2. Moderate (balanced)")
    print("  3. Luxury (premium experience)")
    print("  4. Adventure (outdoor activities)")
    print("  5. Culture (museums, history)")
    print("  6. Foodie (culinary experiences)")
    
    style_choice = input("Enter number (1-6): ").strip()
    style_map = {
        "1": Preference.BUDGET,
        "2": Preference.MODERATE,
        "3": Preference.LUXURY,
        "4": Preference.ADVENTURE,
        "5": Preference.CULTURE,
        "6": Preference.FOODIE
    }
    preferences = [style_map.get(style_choice, Preference.MODERATE)]
    
    # Ask if they want to add a second preference
    add_more = input("\nAdd another preference? (y/n): ").strip().lower()
    if add_more == 'y':
        print("Choose another style (same numbers):")
        style_choice2 = input("Enter number: ").strip()
        if style_choice2 in style_map:
            preferences.append(style_map[style_choice2])
    
    # Number of travelers
    try:
        travelers = int(input("\n👥 How many travelers? ").strip() or "1")
    except ValueError:
        travelers = 1
    
    return UserPreferences(
        destination=destination,
        start_date=start_date,
        end_date=end_date,
        total_budget=budget,
        travelers=travelers,
        preferences=preferences
    )

def main():
    # Get user input
    user_prefs = get_user_input()
    
    print("\n" + "="*60)
    print("🤖 Agents are analyzing your trip...")
    print("="*60)
    
    # Initialize and run the graph
    app = create_travel_graph()
    result = app.invoke({"user_prefs": user_prefs})
    itinerary = result["final_itinerary"]
    
    # Display the results
    print("\n" + "="*60)
    print("✈️ YOUR PERSONALIZED ITINERARY ✈️")
    print("="*60)
    
    print(f"\n📍 Destination: {itinerary.user_prefs.destination}")
    print(f"👥 Travelers: {itinerary.user_prefs.travelers}")
    print(f"📅 Dates: {itinerary.user_prefs.start_date} to {itinerary.user_prefs.end_date}")
    
    print(f"\n✈️ FLIGHT:")
    print(f"   {itinerary.selected_flight.airline}")
    print(f"   Depart: {itinerary.selected_flight.departure_time} | Arrive: {itinerary.selected_flight.arrival_time}")
    print(f"   Duration: {itinerary.selected_flight.duration_hours}h | Stops: {itinerary.selected_flight.stops}")
    print(f"   Price: ${itinerary.selected_flight.price:.2f}")
    
    print(f"\n🏨 HOTEL:")
    print(f"   {itinerary.selected_hotel.name}")
    print(f"   Rating: ⭐ {itinerary.selected_hotel.rating}")
    print(f"   Price: ${itinerary.selected_hotel.price_per_night:.2f}/night")
    print(f"   Amenities: {', '.join(itinerary.selected_hotel.amenities[:3])}")
    
    print(f"\n🎯 ACTIVITIES:")
    for i, activity in enumerate(itinerary.selected_activities, 1):
        print(f"   {i}. {activity.name} - ${activity.price:.2f} ({activity.duration_hours}h)")
        print(f"      {activity.description[:50]}...")
    
    print("\n📅 DAILY SCHEDULE:")
    for day, activities in itinerary.daily_schedule.items():
        print(f"   {day}:")
        for item in activities:
            print(f"      • {item}")
    
    print("\n" + "="*60)
    print("💰 BUDGET ANALYSIS:")
    print(f"   Total Estimated Cost: ${itinerary.total_cost:.2f}")
    print(f"   {itinerary.budget_analysis.message}")
    print("="*60)

if __name__ == "__main__":
    main()