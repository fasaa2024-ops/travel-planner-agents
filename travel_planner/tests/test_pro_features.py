import unittest

from travel_features import (
    build_admin_dashboard_summary,
    build_payment_checkout_summary,
    build_social_share_message,
)


class ProFeaturesTests(unittest.TestCase):
    def test_build_payment_checkout_summary_includes_reference_and_method(self):
        summary = build_payment_checkout_summary(
            destination="Santorini",
            total=3200,
            currency="USD",
            method="Card",
        )
        self.assertEqual(summary["payment_method"], "Card")
        self.assertIn("Santorini", summary["summary"])
        self.assertIn("USD", summary["summary"])
        self.assertTrue(summary["booking_reference"].startswith("NN-"))

    def test_build_social_share_message_contains_trip_highlights(self):
        summary = build_social_share_message(
            destination="Paris",
            departure_city="London",
            traveler_name="Ava",
        )
        self.assertIn("Ava", summary)
        self.assertIn("London", summary)
        self.assertIn("Paris", summary)

    def test_build_admin_dashboard_summary_reports_key_metrics(self):
        summary = build_admin_dashboard_summary(
            trip_history=[
                {"destination": "Paris", "user_name": "Ava"},
                {"destination": "Paris", "user_name": "Ben"},
                {"destination": "Tokyo", "user_name": "Cara"},
            ],
            user_rows=[{"email": "a@example.com"}, {"email": "b@example.com"}],
        )
        self.assertEqual(summary["total_trips"], 3)
        self.assertEqual(summary["total_users"], 2)
        self.assertEqual(summary["top_destination"], "Paris")


if __name__ == "__main__":
    unittest.main()
