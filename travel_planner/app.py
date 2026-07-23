import hashlib
import io
import json
import os
import re
import sqlite3
import sys
from datetime import datetime
from urllib.parse import quote

import pandas as pd
import streamlit as st

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from graph import create_travel_graph
from models import UserPreferences, Preference
try:
    from travel_features import (
        analyze_review_sentiment,
        build_admin_dashboard_summary,
        build_collaboration_summary,
        build_local_guide,
        build_mood_board_prompt,
        build_packing_list,
        build_payment_checkout_summary,
        build_social_share_message,
        get_exchange_rate,
        get_weather_context,
        get_weather_snapshot,
        optimize_activity_order,
        parse_nlp_trip_request,
    )
except ImportError:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "travel_features",
        os.path.join(ROOT_DIR, "travel_features.py"),
    )
    travel_features = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(travel_features)

    analyze_review_sentiment = travel_features.analyze_review_sentiment
    build_admin_dashboard_summary = travel_features.build_admin_dashboard_summary
    build_collaboration_summary = travel_features.build_collaboration_summary
    build_local_guide = travel_features.build_local_guide
    build_mood_board_prompt = travel_features.build_mood_board_prompt
    build_packing_list = travel_features.build_packing_list
    build_payment_checkout_summary = travel_features.build_payment_checkout_summary
    build_social_share_message = travel_features.build_social_share_message
    get_exchange_rate = travel_features.get_exchange_rate
    get_weather_context = travel_features.get_weather_context
    get_weather_snapshot = travel_features.get_weather_snapshot
    optimize_activity_order = travel_features.optimize_activity_order
    parse_nlp_trip_request = travel_features.parse_nlp_trip_request

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    REPORTLAB_AVAILABLE = True
except ImportError:  # pragma: no cover - optional dependency
    colors = None
    letter = None
    getSampleStyleSheet = None
    Paragraph = None
    SimpleDocTemplate = None
    Spacer = None
    Table = None
    TableStyle = None
    REPORTLAB_AVAILABLE = False

try:
    import folium
    from streamlit_folium import st_folium
    FOLIUM_AVAILABLE = True
except ImportError:  # pragma: no cover - optional dependency
    folium = None
    st_folium = None
    FOLIUM_AVAILABLE = False

# Page configuration
st.set_page_config(
    page_title="N & N Travel Planner",
    page_icon="N",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for a polished experience
st.markdown(
    """
    <style>
    :root {
        --accent: #4f46e5;
        --accent-dark: #312e81;
        --surface: #ffffff;
        --text: #111827;
        --muted: #6b7280;
    }
    .appview-container {
        padding-top: 0.5rem;
    }
    .hero-card {
        background: linear-gradient(135deg, #eef2ff 0%, #f8fafc 100%);
        border: 1px solid #e5e7eb;
        border-radius: 20px;
        padding: 2rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 30px rgba(79, 70, 229, 0.08);
    }
    .hero-title {
        font-size: 2.4rem;
        font-weight: 800;
        color: var(--accent-dark);
        margin-bottom: 0.3rem;
    }
    .hero-subtitle {
        font-size: 1rem;
        color: var(--muted);
        margin-bottom: 0.5rem;
    }
    .brand-mark {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 54px;
        height: 54px;
        border-radius: 16px;
        background: linear-gradient(135deg, #0f172a 0%, #4f46e5 45%, #7c3aed 100%);
        color: white;
        font-size: 1.25rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        margin-bottom: 0.8rem;
        box-shadow: 0 12px 24px rgba(79, 70, 229, 0.22);
    }
    .auth-card {
        background: var(--surface);
        border: 1px solid #e5e7eb;
        border-radius: 18px;
        padding: 1.5rem;
        box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
    }
    .section-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: var(--accent-dark);
        margin-bottom: 0.5rem;
    }
    .pill {
        display: inline-block;
        background: #e0e7ff;
        color: var(--accent-dark);
        padding: 0.25rem 0.6rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-right: 0.35rem;
        margin-bottom: 0.35rem;
    }
    .budget-ok { color: #16a34a; font-weight: 700; }
    .budget-warning { color: #d97706; font-weight: 700; }
    .budget-danger { color: #dc2626; font-weight: 700; }
    .stButton > button {
        background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
        color: white;
        border: none;
        border-radius: 10px;
        font-weight: 700;
        padding: 0.6rem 1rem;
    }
    .stButton > button:hover {
        transform: translateY(-1px);
        transition: 0.2s ease-in-out;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

VALID_USERS = {
    "demo@travelplanner.com": {"password": "Travel@2026", "name": "Demo Traveler"},
}

DB_PATH = os.path.join(os.path.dirname(__file__), "trip_history.db")
CURRENCY_RATES = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.79,
    "JPY": 157.0,
    "AED": 3.67,
    "NGN": 1600.0,
    "CAD": 1.36,
    "INR": 83.4,
}
DESTINATION_COORDINATES = {
    "Paris": {"lat": 48.8566, "lon": 2.3522},
    "Tokyo": {"lat": 35.6762, "lon": 139.6503},
    "New York": {"lat": 40.7128, "lon": -74.0060},
    "Dubai": {"lat": 25.2048, "lon": 55.2708},
    "Santorini": {"lat": 36.3932, "lon": 25.4615},
    "Cape Town": {"lat": -33.9249, "lon": 18.4241},
}


def ensure_column(conn: sqlite3.Connection, table_name: str, column_name: str, definition: str) -> None:
    existing_columns = {row[1] for row in conn.execute(f"PRAGMA table_info({table_name})")}
    if column_name not in existing_columns:
        conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}")


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS trip_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_name TEXT NOT NULL,
            departure_city TEXT NOT NULL,
            destination TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            budget REAL NOT NULL,
            travelers INTEGER NOT NULL,
            total_cost REAL NOT NULL,
            display_currency TEXT NOT NULL,
            summary TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    ensure_column(conn, "trip_history", "booking_status", "TEXT DEFAULT 'pending'")
    ensure_column(conn, "trip_history", "payment_method", "TEXT")
    ensure_column(conn, "trip_history", "booking_reference", "TEXT")
    conn.commit()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    ensure_column(conn, "users", "role", "TEXT NOT NULL DEFAULT 'member'")
    conn.commit()

    demo_email = "demo@travelplanner.com"
    cur = conn.execute("SELECT id FROM users WHERE lower(email)=?", (demo_email,))
    if not cur.fetchone():
        demo_hash = hashlib.sha256("Travel@2026".encode("utf-8")).hexdigest()
        conn.execute(
            "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
            ("Demo Traveler", demo_email, demo_hash, "member", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )

    admin_email = "admin@travelplanner.com"
    cur = conn.execute("SELECT id FROM users WHERE lower(email)=?", (admin_email,))
    if not cur.fetchone():
        admin_hash = hashlib.sha256("Admin@2026".encode("utf-8")).hexdigest()
        conn.execute(
            "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
            ("Admin User", admin_email, admin_hash, "admin", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
    conn.commit()
    conn.close()


def format_currency(amount: float, currency: str) -> str:
    rate = CURRENCY_RATES.get(currency, 1.0)
    converted = amount * rate
    return f"{currency} {converted:,.2f}"


def generate_packing_list(destination: str, start_date: datetime, end_date: datetime, travelers: int, temperature_c: float | None = None, weather_condition: str | None = None) -> list[str]:
    return build_packing_list(destination, start_date, end_date, travelers, temperature_c=temperature_c, weather_condition=weather_condition)


def save_trip_to_history(
    itinerary,
    user_name: str,
    departure_city: str,
    start_date: str,
    end_date: str,
    budget: float,
    travelers: int,
    display_currency: str,
    booking_status: str = "pending",
    payment_method: str | None = None,
    booking_reference: str | None = None,
):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    summary = f"{departure_city} to {itinerary.user_prefs.destination} • {itinerary.selected_hotel.name}"
    conn.execute(
        """
        INSERT INTO trip_history (
            user_name, departure_city, destination, start_date, end_date, budget, travelers, total_cost, display_currency, summary, booking_status, payment_method, booking_reference, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_name,
            departure_city,
            itinerary.user_prefs.destination,
            start_date,
            end_date,
            budget,
            travelers,
            itinerary.total_cost,
            display_currency,
            summary,
            booking_status,
            payment_method,
            booking_reference,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ),
    )
    conn.commit()
    conn.close()


def update_trip_booking(user_name: str, booking_status: str, payment_method: str, booking_reference: str) -> None:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT id FROM trip_history WHERE user_name=? ORDER BY id DESC LIMIT 1",
        (user_name,),
    ).fetchone()
    if row:
        conn.execute(
            "UPDATE trip_history SET booking_status=?, payment_method=?, booking_reference=? WHERE id=?",
            (booking_status, payment_method, booking_reference, row[0]),
        )
    conn.commit()
    conn.close()


def load_trip_history() -> list[dict]:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM trip_history ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def load_users() -> list[dict]:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT name, email, role FROM users ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def build_pdf(itinerary, departure_city: str, start_date: str, end_date: str, display_currency: str) -> bytes:
    if not REPORTLAB_AVAILABLE:
        return b""

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesizes=letter, title="N & N Travel Itinerary")
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph("N & N Travel Planner", styles["Title"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Route: {departure_city} to {itinerary.user_prefs.destination}", styles["Heading2"]))
    story.append(Paragraph(f"Dates: {start_date} to {end_date}", styles["BodyText"]))
    story.append(Paragraph(f"Budget: {format_currency(itinerary.user_prefs.total_budget, display_currency)}", styles["BodyText"]))
    story.append(Spacer(1, 12))

    rows = [
        ["Flight", f"{itinerary.selected_flight.airline} • {format_currency(itinerary.selected_flight.price, display_currency)}"],
        ["Hotel", f"{itinerary.selected_hotel.name} • {format_currency(itinerary.selected_hotel.price_per_night, display_currency)}/night"],
        ["Activities", ", ".join(activity.name for activity in itinerary.selected_activities)],
        ["Estimated Total", format_currency(itinerary.total_cost, display_currency)],
    ]
    table = Table(rows, colWidths=[90, 430])
    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("Padding", (0, 0), (-1, -1), 6),
        ])
    )
    story.append(table)
    doc.build(story)
    return buffer.getvalue()


def build_trip_map(itinerary, departure_city: str, destination: str):
    if not FOLIUM_AVAILABLE:
        return None

    base = DESTINATION_COORDINATES.get(destination, DESTINATION_COORDINATES["Paris"])
    center_lat = base["lat"]
    center_lon = base["lon"]
    trip_map = folium.Map(location=[center_lat, center_lon], zoom_start=11, tiles="CartoDB positron")

    folium.Marker([center_lat, center_lon], popup=f"Destination: {destination}", icon=folium.Icon(color="purple", icon="flag")).add_to(trip_map)
    folium.Marker([center_lat + 0.02, center_lon + 0.01], popup=f"Hotel: {itinerary.selected_hotel.name}", icon=folium.Icon(color="blue", icon="home")).add_to(trip_map)

    for index, activity in enumerate(itinerary.selected_activities[:3]):
        lat_offset = 0.03 + (index * 0.01)
        lon_offset = 0.02 + (index * 0.01)
        folium.Marker([center_lat + lat_offset, center_lon + lon_offset], popup=f"Activity: {activity.name}", icon=folium.Icon(color="green", icon="info-sign")).add_to(trip_map)

    if departure_city in DESTINATION_COORDINATES:
        departure_coords = DESTINATION_COORDINATES[departure_city]
        folium.Marker([departure_coords["lat"], departure_coords["lon"]], popup=f"Departure: {departure_city}", icon=folium.Icon(color="orange", icon="plane")).add_to(trip_map)

    return trip_map


def initialize_session_state():
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "user_name" not in st.session_state:
        st.session_state.user_name = "Guest"
    if "itinerary" not in st.session_state:
        st.session_state.itinerary = None
    if "auth_error" not in st.session_state:
        st.session_state.auth_error = None
    if "auth_mode" not in st.session_state:
        st.session_state.auth_mode = "signin"
    if "departure_city" not in st.session_state:
        st.session_state.departure_city = "London"
    if "display_currency" not in st.session_state:
        st.session_state.display_currency = "USD"
    if "history_snapshot" not in st.session_state:
        st.session_state.history_snapshot = None
    if "user_role" not in st.session_state:
        st.session_state.user_role = "guest"
    if "payment_summary" not in st.session_state:
        st.session_state.payment_summary = None
    if "payment_method" not in st.session_state:
        st.session_state.payment_method = "Card"
    if "checkout_step" not in st.session_state:
        st.session_state.checkout_step = "plan"
    init_db()


def authenticate(email: str, password: str) -> bool:
    normalized_email = (email or "").strip().casefold()
    cleaned_password = (password or "").strip()

    # Look up user in DB
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM users WHERE lower(email)=?", (normalized_email,)).fetchone()
    conn.close()

    if row:
        stored_hash = row["password_hash"]
        attempt_hash = hashlib.sha256(cleaned_password.encode("utf-8")).hexdigest()
        if stored_hash == attempt_hash:
            st.session_state.authenticated = True
            st.session_state.user_name = row["name"]
            st.session_state.user_role = row.get("role", "member")
            st.session_state.auth_error = None
            st.session_state.auth_mode = "signin"
            return True

    st.session_state.authenticated = False
    st.session_state.auth_error = "The email or password is incorrect."
    return False


def register_user(name: str, email: str, password: str) -> bool:
    cleaned_name = (name or "").strip()
    normalized_email = (email or "").strip().casefold()
    cleaned_password = (password or "").strip()

    if not cleaned_name or not normalized_email or not cleaned_password:
        st.session_state.auth_error = "Please complete every field before creating an account."
        return False

    conn = sqlite3.connect(DB_PATH)
    try:
        # Ensure unique email
        cur = conn.execute("SELECT id FROM users WHERE lower(email)=?", (normalized_email,))
        if cur.fetchone():
            st.session_state.auth_error = "An account already exists with that email."
            return False

        pw_hash = hashlib.sha256(cleaned_password.encode("utf-8")).hexdigest()
        conn.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (cleaned_name, normalized_email, pw_hash, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
    finally:
        conn.close()

    st.session_state.authenticated = True
    st.session_state.user_name = cleaned_name
    st.session_state.user_role = "member"
    st.session_state.auth_error = None
    st.session_state.auth_mode = "signin"
    return True


def logout():
    st.session_state.authenticated = False
    st.session_state.user_name = "Guest"
    st.session_state.user_role = "guest"
    st.session_state.itinerary = None
    st.session_state.auth_error = None
    st.session_state.auth_mode = "signin"
    st.session_state.payment_summary = None
    st.session_state.checkout_step = "plan"


def render_login_page():
    st.markdown(
        """
        <div class="hero-card">
            <div class="brand-mark">NN</div>
            <div class="hero-title">N & N Travel Planner</div>
            <div class="hero-subtitle">A refined travel planning experience for modern travelers.</div>
            <div>
                <span class="pill">AI itinerary planning</span>
                <span class="pill">Smart budget guidance</span>
                <span class="pill">Luxury, culture, and adventure options</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([1.2, 0.9], gap="large")

    with left_col:
        st.markdown("<div class='section-title'>Why travelers choose N & N</div>", unsafe_allow_html=True)
        st.markdown(
            """
            - Build a complete trip plan in minutes
            - Match flights, hotels, and activities to your budget
            - Explore recommendations tailored to your travel style
            - Review your trip with a clear, executive-style summary
            """
        )
        st.info("Demo access is available with demo@travelplanner.com and Travel@2026")
        st.info("Admin access is available with admin@travelplanner.com and Admin@2026")

    with right_col:
        st.markdown("<div class='auth-card'>", unsafe_allow_html=True)
        st.markdown("<div class='section-title'>Access your planner</div>", unsafe_allow_html=True)

        selected_mode = st.radio(
            "Choose an option",
            ["Sign in", "Create account"],
            horizontal=True,
            key="auth_mode_toggle",
        )
        st.session_state.auth_mode = "signup" if selected_mode == "Create account" else "signin"

        if st.session_state.get("auth_error"):
            st.error(st.session_state.auth_error)

        if st.session_state.auth_mode == "signin":
            with st.form("login_form"):
                email = st.text_input("Email", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                submit = st.form_submit_button("Sign in", use_container_width=True)

            if submit:
                if authenticate(email, password):
                    st.success("Welcome back. Your planner is ready.")
                    st.rerun()
        else:
            with st.form("signup_form"):
                full_name = st.text_input("Full name", placeholder="Taylor Brooks")
                email = st.text_input("Email", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                submit = st.form_submit_button("Create account", use_container_width=True)

            if submit:
                if register_user(full_name, email, password):
                    st.success("Account created successfully.")
                    st.rerun()

        if st.button("Use demo account", use_container_width=True):
            if authenticate("demo@travelplanner.com", "Travel@2026"):
                st.success("Demo account activated.")
                st.rerun()

        st.caption("Your account details are stored locally for this demo experience.")
        st.markdown("</div>", unsafe_allow_html=True)


def render_planner():
    st.markdown(
        """
        <div class="hero-card">
            <div class="hero-title">Your next journey, planned beautifully</div>
            <div class="hero-subtitle">Welcome back. Your travel assistant is ready to craft a tailored itinerary.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.markdown(f"### Welcome, {st.session_state.user_name}")
        st.caption("N & N Travel Planner")
        if st.button("Logout", use_container_width=True):
            logout()
            st.rerun()
        st.markdown("---")
        st.markdown("### Trip Details")

        st.markdown("#### Quick request")
        nlp_request = st.text_area(
            "Describe your ideal trip",
            placeholder="I want a beach vacation for $3000 to Santorini with luxury vibes",
            help="Try a natural-language request such as 'I want a beach vacation for $3000'",
        )
        if st.button("Use request", key="apply_nlp_request", use_container_width=True):
            parsed = parse_nlp_trip_request(nlp_request)
            st.session_state.smart_request = parsed
            if parsed.get("budget"):
                st.session_state.smart_budget = parsed["budget"]
            if parsed.get("destination"):
                st.session_state.smart_destination = parsed["destination"]
            if parsed.get("styles"):
                st.session_state.smart_styles = parsed["styles"]
            st.success("Your request was interpreted. You can adjust the choices below or plan immediately.")

        if st.session_state.get("smart_request"):
            parsed = st.session_state.smart_request
            st.caption(
                f"Detected: budget {parsed.get('budget') or 'n/a'}, destination {parsed.get('destination') or 'n/a'}, styles {', '.join(parsed.get('styles') or []) or 'n/a'}"
            )

        departure_city = st.selectbox(
            "Departure City",
            ["London", "New York", "Dubai", "Singapore", "Lagos", "Toronto"],
            help="Choose where your trip begins",
        )

        destination_options = ["Paris", "Tokyo", "New York", "Dubai", "Santorini", "Cape Town"]
        default_destination = st.session_state.get("smart_destination") or "Paris"
        destination_index = destination_options.index(default_destination) if default_destination in destination_options else 0
        destination = st.selectbox(
            "Destination",
            destination_options,
            index=destination_index,
            help="Choose your dream destination",
        )

        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input(
                "Start Date",
                datetime(2026, 7, 1),
                help="When does your trip start?",
            )
        with col2:
            end_date = st.date_input(
                "End Date",
                datetime(2026, 7, 4),
                help="When does your trip end?",
            )

        default_budget = st.session_state.get("smart_budget", 2000)
        if isinstance(default_budget, float):
            default_budget = int(round(default_budget))

        budget = st.number_input(
            "Total Budget (USD)",
            min_value=100,
            max_value=10000,
            value=default_budget,
            step=100,
            help="Enter your total budget in USD",
        )

        travelers = st.number_input(
            "Number of Travelers",
            min_value=1,
            max_value=10,
            value=1,
            step=1,
        )

        st.markdown("---")
        st.markdown("### Preferences")
        display_currency = st.selectbox(
            "Display Currency",
            list(CURRENCY_RATES.keys()),
            index=list(CURRENCY_RATES.keys()).index(st.session_state.display_currency),
            help="See pricing in your preferred currency",
        )
        st.session_state.display_currency = display_currency

        st.markdown("### Travel Style")
        style_options = {
            "Budget": "Cheapest options",
            "Moderate": "Balanced experience",
            "Luxury": "Premium experience",
            "Adventure": "Outdoor activities",
            "Culture": "Museums and history",
            "Foodie": "Culinary experiences",
        }

        requested_styles = [
            style
            for style in style_options.keys()
            if style in st.session_state.get("smart_request", {}).get("styles", [])
        ]
        selected_styles = st.multiselect(
            "Select your travel style(s)",
            options=list(style_options.keys()),
            default=requested_styles or ["Moderate"],
            help="Choose one or more travel styles",
        )

        preference_map = {
            "Budget": Preference.BUDGET,
            "Moderate": Preference.MODERATE,
            "Luxury": Preference.LUXURY,
            "Adventure": Preference.ADVENTURE,
            "Culture": Preference.CULTURE,
            "Foodie": Preference.FOODIE,
        }
        preferences = [preference_map[s] for s in selected_styles]

        history_rows = load_trip_history()
        if history_rows:
            st.markdown("---")
            st.markdown("### Trip History")
            history_labels = [f"{row['destination']} • {row['start_date']} → {row['end_date']}" for row in history_rows]
            selected_history = st.selectbox("Saved plans", options=history_labels, index=0)
            if st.button("Load saved plan", use_container_width=True):
                row = history_rows[history_labels.index(selected_history)]
                st.session_state.history_snapshot = row
                st.session_state.departure_city = row["departure_city"]
                st.session_state.display_currency = row["display_currency"]
                st.success("Saved itinerary loaded.")

        plan_button = st.button("Plan My Trip", use_container_width=True)

    if plan_button:
        with st.spinner("Our agents are crafting your itinerary..."):
            try:
                user_prefs = UserPreferences(
                    destination=destination,
                    start_date=start_date.strftime("%Y-%m-%d"),
                    end_date=end_date.strftime("%Y-%m-%d"),
                    total_budget=budget,
                    travelers=travelers,
                    preferences=preferences,
                )
                # Keep the planner logic intact while exposing the departure city in the UI
                st.session_state.departure_city = departure_city

                st.session_state.departure_city = departure_city
                app = create_travel_graph()
                result = app.invoke({"user_prefs": user_prefs})
                st.session_state.itinerary = result["final_itinerary"]
                save_trip_to_history(
                    st.session_state.itinerary,
                    st.session_state.user_name,
                    departure_city,
                    start_date.strftime("%Y-%m-%d"),
                    end_date.strftime("%Y-%m-%d"),
                    budget,
                    travelers,
                    st.session_state.display_currency,
                )
            except Exception as e:
                st.error(f"An error occurred: {str(e)}")
                st.session_state.itinerary = None

    if st.session_state.itinerary:
        itinerary = st.session_state.itinerary

        if st.session_state.get("history_snapshot"):
            snapshot = st.session_state.history_snapshot
            st.info(f"Loaded from trip history: {snapshot['departure_city']} to {snapshot['destination']} • {snapshot['summary']}")

        total = itinerary.total_cost
        diff = total - itinerary.user_prefs.total_budget
        if diff <= 0:
            status = "Within Budget"
            color = "budget-ok"
        elif diff < 50:
            status = "Slightly Over"
            color = "budget-warning"
        else:
            status = "Over Budget"
            color = "budget-danger"

        budget_ratio = max(0.0, 1 - (total / max(itinerary.user_prefs.total_budget, 1)))
        trip_score = int(min(100, 70 + (budget_ratio * 20) + (itinerary.selected_hotel.rating * 2) + (5 if itinerary.selected_flight.stops == 0 else 0)))

        st.markdown(
            f"""
            <div class="hero-card">
                <div class="hero-title">Advanced trip profile</div>
                <div class="hero-subtitle">{st.session_state.departure_city} to {itinerary.user_prefs.destination} with a {trip_score}% fit for your travel preferences.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Route", f"{st.session_state.departure_city} → {itinerary.user_prefs.destination}", "Direct planning")
        with col2:
            st.metric("Duration", f"{(end_date - start_date).days} days", f"{itinerary.user_prefs.start_date} to {itinerary.user_prefs.end_date}")
        with col3:
            style_names = ", ".join([p.value.title() for p in itinerary.user_prefs.preferences])
            st.metric("Travel Style", style_names, "Matched to your preferences")
        with col4:
            st.markdown(f"<div class='{color}'>", unsafe_allow_html=True)
            st.metric("Budget Status", format_currency(total, st.session_state.display_currency), f"{status} ({format_currency(diff, st.session_state.display_currency)})")
            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("---")
        st.progress(trip_score / 100)
        st.caption("Planning confidence is based on budget fit, hotel quality, and flight efficiency.")

        overview_tab, itinerary_tab, budget_tab = st.tabs(["Overview", "Itinerary", "Budget"])

        with overview_tab:
            st.markdown("### Planning summary")
            st.markdown(
                f"""
                This itinerary balances comfort, value, and experience for {itinerary.user_prefs.travelers} traveler(s).
                The selected stay and flight are designed to keep your trip aligned with your {style_names.lower()} preference profile while staying close to your budget.
                """
            )
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.info(f"Best value route: {st.session_state.departure_city} to {itinerary.user_prefs.destination}")
            with col_b:
                st.info(f"Recommended stay: {itinerary.selected_hotel.name}")
            with col_c:
                st.info(f"Top experience: {itinerary.selected_activities[0].name if itinerary.selected_activities else 'Tailored activities'}")

            st.markdown("### AI Companion")
            if st.session_state.get("smart_request"):
                parsed = st.session_state.smart_request
                st.success(
                    f"Applied request: budget {parsed.get('budget') or 'n/a'}, destination {parsed.get('destination') or 'n/a'}, styles {', '.join(parsed.get('styles') or []) or 'n/a'}"
                )

            review_text = st.text_area("Review sentiment check", placeholder="I loved the food and beach views")
            if st.button("Analyze review", key="analyze_review"):
                sentiment = analyze_review_sentiment(review_text)
                st.info(f"{sentiment['label'].title()}: {sentiment['summary']}")

            mood_prompt = build_mood_board_prompt(
                itinerary.user_prefs.destination,
                [preference.value.title() for preference in itinerary.user_prefs.preferences],
            )
            st.text_area("Mood board prompt", mood_prompt, key="mood_board_prompt")

            if st.button("Create share brief", key="create_share_brief"):
                st.code(build_collaboration_summary(itinerary, st.session_state.user_name))

            optimized_activities = optimize_activity_order(
                [{"name": activity.name, "category": activity.category} for activity in itinerary.selected_activities],
                [preference.value for preference in itinerary.user_prefs.preferences],
            )
            if optimized_activities:
                st.markdown("### Optimized activity order")
                st.write("\n".join([f"• {activity['name']}" for activity in optimized_activities]))

            st.markdown("### Local guide")
            for tip in build_local_guide(itinerary.user_prefs.destination, [preference.value for preference in itinerary.user_prefs.preferences]):
                st.write(f"• {tip}")

            st.markdown("### Booking & Payment")
            payment_method = st.selectbox(
                "Choose payment method",
                ["Card", "Wallet", "Bank Transfer"],
                index=["Card", "Wallet", "Bank Transfer"].index(st.session_state.get("payment_method", "Card")),
                key="payment_method_selector",
            )
            st.session_state.payment_method = payment_method

            if st.session_state.get("checkout_step") != "checkout":
                st.info("Secure checkout is ready. Continue to enter your card details and complete the booking.")
                if st.button("Proceed to checkout", key="book_and_pay"):
                    st.session_state.checkout_step = "checkout"
                    st.rerun()
            else:
                st.markdown("#### Secure checkout")
                with st.form("secure_checkout_form"):
                    card_holder = st.text_input("Name on card", placeholder="Taylor Brooks")
                    card_number = st.text_input("Card number", placeholder="4242 4242 4242 4242")
                    col1, col2 = st.columns(2)
                    with col1:
                        expiry = st.text_input("Expiry (MM/YY)", placeholder="12/30")
                    with col2:
                        cvv = st.text_input("CVV", type="password", max_chars=4)
                    billing_zip = st.text_input("Billing ZIP", placeholder="10001")
                    submitted = st.form_submit_button("Complete payment", use_container_width=True)

                if submitted:
                    cleaned_card = re.sub(r"\D", "", card_number)
                    cleaned_cvv = re.sub(r"\D", "", cvv)
                    if not card_holder or len(cleaned_card) < 12 or len(cleaned_cvv) < 3 or not expiry or not billing_zip:
                        st.error("Please complete all checkout fields before submitting.")
                    else:
                        payment_summary = build_payment_checkout_summary(
                            itinerary.user_prefs.destination,
                            itinerary.total_cost,
                            st.session_state.display_currency,
                            payment_method,
                        )
                        st.session_state.payment_summary = payment_summary
                        update_trip_booking(
                            st.session_state.user_name,
                            "booked",
                            payment_method,
                            payment_summary["booking_reference"],
                        )
                        st.session_state.checkout_step = "complete"
                        st.success(payment_summary["summary"])

                if st.session_state.get("checkout_step") == "complete":
                    st.caption("Your booking is confirmed. You can continue browsing the itinerary below.")
                elif st.button("Back to itinerary", key="back_to_itinerary"):
                    st.session_state.checkout_step = "plan"
                    st.rerun()

            if st.session_state.get("payment_summary"):
                st.info(st.session_state.payment_summary["summary"])

            st.markdown("### Social Sharing")
            share_message = build_social_share_message(
                itinerary.user_prefs.destination,
                st.session_state.departure_city,
                st.session_state.user_name,
            )
            st.text_area("Share-ready message", share_message, key="share_message_text")
            st.link_button("Share on X", f"https://twitter.com/intent/tweet?text={quote(share_message)}")
            st.link_button("Share on WhatsApp", f"https://wa.me/?text={quote(share_message)}")

            if st.session_state.user_role == "admin":
                st.markdown("### Admin Dashboard")
                dashboard = build_admin_dashboard_summary(load_trip_history(), load_users())
                col_admin_1, col_admin_2, col_admin_3 = st.columns(3)
                with col_admin_1:
                    st.metric("Trips planned", dashboard["total_trips"])
                with col_admin_2:
                    st.metric("Registered users", dashboard["total_users"])
                with col_admin_3:
                    st.metric("Top destination", dashboard["top_destination"])
                st.checkbox("Payments enabled", value=True, key="feature_flag_payments")
                st.checkbox("Social sharing enabled", value=True, key="feature_flag_social")
                st.checkbox("Admin analytics visible", value=True, key="feature_flag_admin")

            st.markdown("### Weather and Currency")
            travel_date = itinerary.user_prefs.start_date
            weather_summary = get_weather_snapshot(itinerary.user_prefs.destination, travel_date)
            exchange_summary = get_exchange_rate("USD", st.session_state.display_currency)

            col_w1, col_w2 = st.columns(2)
            with col_w1:
                st.info(weather_summary)
            with col_w2:
                st.info(exchange_summary)

            st.markdown("### Packing List")
            weather_context = get_weather_context(itinerary.user_prefs.destination, itinerary.user_prefs.start_date)
            packing_items = generate_packing_list(
                itinerary.user_prefs.destination,
                datetime.strptime(itinerary.user_prefs.start_date, "%Y-%m-%d"),
                datetime.strptime(itinerary.user_prefs.end_date, "%Y-%m-%d"),
                itinerary.user_prefs.travelers,
                temperature_c=weather_context.get("average_temperature_c"),
                weather_condition=weather_context.get("condition"),
            )
            st.write("\n".join([f"• {item}" for item in packing_items]))

            if FOLIUM_AVAILABLE:
                st.markdown("### Map Preview")
                trip_map = build_trip_map(itinerary, st.session_state.departure_city, itinerary.user_prefs.destination)
                st_folium(trip_map, width=700, height=420)
            else:
                st.info("Map preview is unavailable in this environment.")
                st.caption("If you recently installed 'folium' or 'streamlit-folium', restart the Streamlit server to enable map rendering.")
                st.caption("Install locally with: pip install folium streamlit-folium")

            if REPORTLAB_AVAILABLE:
                pdf_bytes = build_pdf(itinerary, st.session_state.departure_city, itinerary.user_prefs.start_date, itinerary.user_prefs.end_date, st.session_state.display_currency)
                st.download_button("Export itinerary as PDF", pdf_bytes, file_name=f"{itinerary.user_prefs.destination.lower()}_itinerary.pdf", mime="application/pdf")
            else:
                st.info("PDF export is unavailable because the PDF dependency is not installed.")

        with itinerary_tab:
            left_col, right_col = st.columns([2, 1])
            with left_col:
                st.markdown("### Flight Details")
                st.markdown(
                    f"""
                    **Airline:** {itinerary.selected_flight.airline}  
                    **Departure:** {itinerary.selected_flight.departure_time}  
                    **Arrival:** {itinerary.selected_flight.arrival_time}  
                    **Duration:** {itinerary.selected_flight.duration_hours}h  
                    **Stops:** {itinerary.selected_flight.stops}
                    """
                )
                st.markdown(
                    f"<div style='text-align: right;'><h2 style='color: #4f46e5;'>{format_currency(itinerary.selected_flight.price, st.session_state.display_currency)}</h2><small>per person</small></div>",
                    unsafe_allow_html=True,
                )

                st.markdown("### Accommodation")
                st.markdown(
                    f"""
                    **Name:** {itinerary.selected_hotel.name}  
                    **Rating:** {itinerary.selected_hotel.rating}/5.0  
                    **Location:** {itinerary.selected_hotel.distance_to_center_km} km from center  
                    **Amenities:** {', '.join(itinerary.selected_hotel.amenities[:3])}
                    """
                )
                nights = (end_date - start_date).days
                st.markdown(
                    f"<div style='text-align: right;'><h2 style='color: #2563eb;'>{format_currency(itinerary.selected_hotel.price_per_night, st.session_state.display_currency)}</h2><small>per night</small><br><span style='color: #6b7280;'>{format_currency(itinerary.selected_hotel.price_per_night * nights, st.session_state.display_currency)} total</span></div>",
                    unsafe_allow_html=True,
                )

                st.markdown("### Selected Activities")
                for i, activity in enumerate(itinerary.selected_activities, 1):
                    st.markdown(
                        f"""
                        **{i}. {activity.name}**  
                        *{activity.category}* · {activity.rating}/5.0  
                        {activity.description[:80]}...
                        """
                    )
                    st.markdown(
                        f"<div style='text-align: right;'><h3 style='color: #f59e0b;'>{format_currency(activity.price, st.session_state.display_currency)}</h3><small>{activity.duration_hours}h</small></div>",
                        unsafe_allow_html=True,
                    )

            with right_col:
                st.markdown("### Daily Schedule")
                for day, activities in itinerary.daily_schedule.items():
                    with st.expander(f"{day}", expanded=True):
                        for item in activities:
                            st.markdown(f"• {item}")

        with budget_tab:
            st.markdown("### Budget Breakdown")
            budget_data = {
                "Category": ["Flight", "Hotel", "Activities", "Total"],
                "Allocated": [
                    itinerary.budget_analysis.flight_allocation,
                    itinerary.budget_analysis.hotel_allocation,
                    itinerary.budget_analysis.activity_allocation,
                    sum(
                        [
                            itinerary.budget_analysis.flight_allocation,
                            itinerary.budget_analysis.hotel_allocation,
                            itinerary.budget_analysis.activity_allocation,
                        ]
                    ),
                ],
                "Actual": [
                    itinerary.selected_flight.price,
                    itinerary.selected_hotel.price_per_night * (end_date - start_date).days,
                    sum(a.price for a in itinerary.selected_activities),
                    itinerary.total_cost,
                ],
            }
            df = pd.DataFrame(budget_data)
            st.dataframe(
                df.style.format({"Allocated": lambda value: format_currency(value, st.session_state.display_currency), "Actual": lambda value: format_currency(value, st.session_state.display_currency)}),
                use_container_width=True,
            )

            if itinerary.budget_analysis.is_over_budget:
                st.warning(itinerary.budget_analysis.message)
            else:
                st.success(itinerary.budget_analysis.message)
    else:
        st.markdown(
            """
            <div style='text-align: center; padding: 2rem 0; color: #6b7280;'>
                <h2 style='color: #111827;'>Ready to plan your next trip?</h2>
                <p>Fill in your preferences in the sidebar and let your assistant build a tailored itinerary.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2, col3 = st.columns(3)
        with col1:
            st.info("Smart flight suggestions based on your budget")
        with col2:
            st.info("Premium hotel picks near the city center")
        with col3:
            st.info("Hand-picked activities matched to your travel style")


def main():
    initialize_session_state()

    if not st.session_state.authenticated:
        render_login_page()
    else:
        render_planner()


if __name__ == "__main__":
    main()
