import unittest

from travel_features import normalize_exchange_rate, normalize_weather_summary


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


if __name__ == "__main__":
    unittest.main()
