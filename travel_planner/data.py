from models import Flight, Hotel, Activity

MOCK_DB = {
    "Paris": {
        "flights": [
            Flight(airline="Air France", departure_time="08:00", arrival_time="11:00", price=450, duration_hours=3.0, stops=0),
            Flight(airline="EasyJet", departure_time="14:00", arrival_time="17:30", price=280, duration_hours=3.5, stops=0),
            Flight(airline="Lufthansa", departure_time="06:30", arrival_time="12:00", price=390, duration_hours=5.5, stops=1),
            Flight(airline="Delta", departure_time="20:00", arrival_time="23:15", price=610, duration_hours=3.0, stops=0),
        ],
        "hotels": [
            Hotel(name="Hotel de Crillon", address="10 Place de la Concorde", rating=4.9, price_per_night=850, amenities=["Spa", "Pool", "Michelin Star"], distance_to_center_km=0.5),
            Hotel(name="Ibis Paris Centre", address="38 Rue du Faubourg", rating=4.0, price_per_night=180, amenities=["Free WiFi", "Bar"], distance_to_center_km=1.2),
            Hotel(name="The Hoxton", address="30 Rue du Mail", rating=4.5, price_per_night=320, amenities=["Restaurant", "Pet Friendly"], distance_to_center_km=0.8),
            Hotel(name="Hostel Le Village", address="20 Rue des Dames", rating=3.8, price_per_night=75, amenities=["Shared Kitchen", "Laundry"], distance_to_center_km=2.5),
        ],
        "activities": [
            Activity(name="Louvre Museum", description="Skip-the-line access to Mona Lisa", price=25, duration_hours=3, category="Culture", rating=4.8),
            Activity(name="Seine River Cruise", description="Evening dinner cruise with champagne", price=120, duration_hours=2.5, category="Foodie", rating=4.7),
            Activity(name="Eiffel Tower Summit", description="Access to the top floor", price=30, duration_hours=1.5, category="Adventure", rating=4.6),
            Activity(name="French Cooking Class", description="Learn to make croissants", price=90, duration_hours=3, category="Foodie", rating=4.9),
            Activity(name="Montmartre Walking Tour", description="Explore the artist district", price=15, duration_hours=2, category="Culture", rating=4.4),
        ]
    },
    "Tokyo": {
        "flights": [
            Flight(airline="Japan Airlines", departure_time="09:00", arrival_time="16:00", price=720, duration_hours=7.0, stops=0),
            Flight(airline="ANA", departure_time="12:00", arrival_time="19:30", price=680, duration_hours=7.5, stops=0),
            Flight(airline="China Eastern", departure_time="22:00", arrival_time="05:00", price=490, duration_hours=9.0, stops=1),
        ],
        "hotels": [
            Hotel(name="Aman Tokyo", address="1-1-1 Otemachi", rating=4.9, price_per_night=1100, amenities=["Spa", "Indoor Pool", "Sky Lobby"], distance_to_center_km=0.1),
            Hotel(name="Citadines Shinjuku", address="1-28-13 Shinjuku", rating=4.2, price_per_night=250, amenities=["Kitchenette", "Gym"], distance_to_center_km=0.5),
            Hotel(name="Hotel Gracery", address="1-19-1 Kabukicho", rating=4.1, price_per_night=190, amenities=["Themed Rooms", "Restaurant"], distance_to_center_km=0.3),
        ],
        "activities": [
            Activity(name="Shibuya Crossing", description="Visit the iconic scramble", price=0, duration_hours=0.5, category="Culture", rating=4.5),
            Activity(name="Sushi Making Class", description="With a Michelin-starred chef", price=150, duration_hours=2, category="Foodie", rating=4.9),
            Activity(name="Senso-ji Temple", description="Ancient temple in Asakusa", price=5, duration_hours=1.5, category="Culture", rating=4.6),
            Activity(name="Robot Restaurant", description="High-tech spectacle", price=80, duration_hours=1.5, category="Adventure", rating=4.0),
            Activity(name="Mt. Fuji Day Trip", description="Bus tour to the mountain", price=110, duration_hours=10, category="Adventure", rating=4.7),
        ]
    },
    "New York": {
        "flights": [
            Flight(airline="United", departure_time="07:00", arrival_time="10:00", price=520, duration_hours=3.0, stops=0),
            Flight(airline="JetBlue", departure_time="15:00", arrival_time="18:00", price=380, duration_hours=3.0, stops=0),
            Flight(airline="American", departure_time="19:00", arrival_time="22:30", price=490, duration_hours=3.5, stops=0),
        ],
        "hotels": [
            Hotel(name="The Plaza", address="5th Ave", rating=4.8, price_per_night=950, amenities=["Spa", "Concierge", "Fine Dining"], distance_to_center_km=0.0),
            Hotel(name="Pod 51", address="51st St", rating=4.0, price_per_night=180, amenities=["Rooftop", "Free WiFi"], distance_to_center_km=1.0),
            Hotel(name="Moxy NYC", address="45th St", rating=4.3, price_per_night=270, amenities=["Bar", "Co-working"], distance_to_center_km=0.4),
        ],
        "activities": [
            Activity(name="Statue of Liberty", description="Includes Ellis Island", price=35, duration_hours=4, category="Culture", rating=4.7),
            Activity(name="Broadway Show", description="Top musical tickets", price=150, duration_hours=2.5, category="Culture", rating=4.8),
            Activity(name="Central Park Bike", description="Full day bike hire", price=25, duration_hours=3, category="Adventure", rating=4.3),
            Activity(name="NYC Food Tour", description="Taste pizza and bagels", price=85, duration_hours=3, category="Foodie", rating=4.6),
            Activity(name="Empire State Building", description="Observation deck at sunset", price=45, duration_hours=1, category="Adventure", rating=4.5),
        ]
    }
}