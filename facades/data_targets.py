from datetime import datetime, timedelta

from adapters.database import DatabaseAdapter
from adapters.macros import MacrosAdapter, MacrosAPIError
from models.const import LIFESTYLE_ACTIVITY, ACTIVITY_FOR_API


class DataTargetFacade:

    def __init__(self):
        self.database = DatabaseAdapter()
        self.macros = MacrosAdapter()

    def get_targets(self, period):

        now = datetime.now()

        if period == "day":
            start = now - timedelta(days=1)
        elif period == "week":
            start = now - timedelta(days=7)
        elif period == "month":
            start = now - timedelta(days=30)
        else:
            return {"error": "period must be day, week or month"}, 400

        try:
            user = self.database.read("data/user.json")
        except Exception:
            return {"error": "user is not saved"}, 400

        if user is None:
            return {"error": "user is not saved"}, 400

        if (
            "age" not in user
            or "gender" not in user
            or "weight_kg" not in user
            or "height_cm" not in user
            or "goal" not in user
        ):
            return {"error": "saved user is missing details"}, 400

        gender = user["gender"]
        if gender not in ("male", "female"):
            return {"error": "saved user gender is not supported"}, 400

        try:
            logs = self.database.read("data/logs.json")
        except Exception:
            logs = []
        

        activities = self.database.read("data/activities.json")

        total = 0

        for item in logs:
            when = datetime.strptime(item["logged_at"], "%Y-%m-%dT%H:%M:%S")

            if when < start or when > now:
                continue

            per_hour = None

            for row in activities:
                if row["name"] == item["type"]:
                    per_hour = row["calories_per_60_min"]
                    break

            if per_hour is None:
                continue

            burned = int(round(per_hour * float(item["minutes"]) / 60))
            total = total + burned

        if period == "day":
            weekly_calories = total * 7
        elif period == "week":
            weekly_calories = total
        else:
            weekly_calories = int(round(total * 7 / 30))

        level = "not active"

        for name in (
            "not active",
            "little activity",
            "moderate",
            "active",
            "very active"
        ):
            band = LIFESTYLE_ACTIVITY[name][gender]

            if weekly_calories >= band["min_calories_per_week"]:
                level = name

        try:
            payload = self.macros.get_daily_targets(user, level)
        except MacrosAPIError:
            return {"error": "could not load daily targets"}, 502

        return {
            "period": period,
            "calories_burned": total,
            "weekly_calories": weekly_calories,
            "activity_level": level,
            "activity": ACTIVITY_FOR_API[level],
            "daily_targets": payload.get("daily_targets"),
            "bmr": payload.get("bmr"),
            "tdee": payload.get("tdee"),
        }, 200
