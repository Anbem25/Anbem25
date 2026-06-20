from datetime import date
import unittest
import app

class FinancePlanTest(unittest.TestCase):
    def test_admin_credentials_are_configured(self):
        self.assertEqual(app.ADMIN_USER, "admin")
        self.assertEqual(app.ADMIN_PASSWORD, "admin123")

    def test_week_bounds_start_monday_and_end_sunday(self):
        start, end = app.week_bounds(date(2026, 6, 20))
        self.assertEqual(str(start), "2026-06-15")
        self.assertEqual(str(end), "2026-06-21")

    def test_weekly_plan_status_ok_when_income_covers_payments_and_cushion(self):
        profile = {
            "cushion_goal": 400,
            "incomes": [{"amount": 1000, "date": str(date.today())}],
            "fixed": [],
            "variable": [{"id": "1", "name": "Comida", "amount": 100, "date": str(date.today()), "category": "Variable"}],
            "credits": [],
        }
        plan = app.weekly_plan(profile)
        self.assertEqual(plan["status"], "ok")
        self.assertEqual(plan["available"], 900)

if __name__ == "__main__":
    unittest.main()
