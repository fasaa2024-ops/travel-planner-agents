import unittest

from travel_features import (
    analyze_review_sentiment,
    build_packing_list,
    normalize_exchange_rate,
    normalize_weather_summary,
    optimize_activity_order,
    parse_nlp_trip_request,
)


class TravelFeaturesTests(unittest.TestCase):
    def test_normalize_weather_summary_includes_destination_and_temperature(self):
        weather_payload = {
            "daily": {
                "temperature_2m_max": [28],
                "temperature_2m_min": [20],
                "precipitation_sum": [0.2],
                "weathercode": [2],
            }
        }
        summary = normalize_weather_summary(weather_payload, "Paris")
        self.assertIn("Paris", summary)
        self.assertIn("28", summary)
        self.assertIn("20", summary)

    def test_normalize_exchange_rate_formats_rate_summary(self):
        rate_payload = {"rates": {"EUR": 0.92}}
        summary = normalize_exchange_rate(rate_payload, "USD", "EUR")
        self.assertIn("EUR", summary)
        self.assertIn("0.92", summary)

    def test_parse_nlp_trip_request_detects_budget_destination_and_style(self):
        request = "I want a beach vacation for $3000 to Santorini with luxury vibes"
        parsed = parse_nlp_trip_request(request)
        self.assertEqual(parsed["budget"], 3000.0)
        self.assertEqual(parsed["destination"], "Santorini")
        self.assertIn("Luxury", parsed["styles"])

    def test_analyze_review_sentiment_detects_positive_feedback(self):
        result = analyze_review_sentiment("I absolutely loved the food and the beach")
        self.assertEqual(result["label"], "positive")

    def test_optimize_activity_order_prioritizes_style(self):
        activities = [
            {"name": "Museum of Art", "category": "Museum"},
            {"name": "Beach Club", "category": "Beach"},
        ]
        ordered = optimize_activity_order(activities, ["Adventure"])
        self.assertEqual(ordered[0]["name"], "Beach Club")

    def test_build_packing_list_uses_temperature_and_destination(self):
        items = build_packing_list("Santorini", None, None, 2, temperature_c=30, weather_condition="sunny")
        self.assertTrue(any("swimwear" in item.lower() for item in items))
        self.assertTrue(any("sunglasses" in item.lower() for item in items))

        cold_items = build_packing_list("Paris", None, None, 2, temperature_c=8, weather_condition="rainy")
        self.assertTrue(any("umbrella" in item.lower() for item in cold_items))
        self.assertTrue(any("warm jacket" in item.lower() for item in cold_items))


if __name__ == "__main__":
    unittest.main()
