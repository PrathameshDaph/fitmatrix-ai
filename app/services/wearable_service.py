"""Adapter interfaces for future wearable & health-platform connectors.

No live OAuth credentials or mobile SDKs are bundled in this local build.
Manual entry and CSV import are implemented; live hardware sync remains explicit and disconnected.
"""
import csv
import io
from datetime import datetime


class WearableAdapter:
    provider = "abstract"
    display_name = "Abstract Wearable"

    def is_available(self):
        return False

    def auth_status(self):
        return {
            "provider": self.provider,
            "display_name": self.display_name,
            "connected": False,
            "status": "Disconnected — requires user OAuth/SDK authorization",
        }

    def connect(self, user_id):
        raise RuntimeError(f"{self.display_name} OAuth/SDK is not configured in this local build. Use manual entry or CSV import.")

    def fetch_daily_metrics(self, user_id, since=None):
        raise RuntimeError(f"No live sync is available for {self.display_name} without authenticated device tokens.")

    def sync(self, device_id):
        return self.fetch_daily_metrics(device_id)


class FitbitAdapter(WearableAdapter):
    provider = "fitbit"
    display_name = "Fitbit Web API"


class GoogleFitAdapter(WearableAdapter):
    provider = "google_fit"
    display_name = "Google Fit / Health Connect"


class AppleHealthAdapter(WearableAdapter):
    provider = "apple_health"
    display_name = "Apple HealthKit (XML/CSV Export)"


class HealthConnectAdapter(GoogleFitAdapter):
    provider = "health_connect"
    display_name = "Health Connect"


ADAPTER_REGISTRY = {
    "fitbit": FitbitAdapter(),
    "google_fit": GoogleFitAdapter(),
    "apple_health": AppleHealthAdapter(),
}


def parse_wearable_csv(raw_text, provider="csv_import", is_adult=True):
    """Parse uploaded CSV activity records with strict validation and clear error reporting."""
    reader = csv.DictReader(io.StringIO(raw_text))
    if not reader.fieldnames:
        raise ValueError("CSV file is empty or missing a header row.")

    rows = []
    for idx, row in enumerate(reader, start=2):
        # Skip sample/blank rows safely
        norm = {k.strip().lower(): (v.strip() if isinstance(v, str) else "") for k, v in row.items() if k}
        if not any(norm.values()):
            continue

        def _int_or_none(key, lo, hi):
            val = norm.get(key, "")
            if not val:
                return None
            num = int(float(val))
            if not (lo <= num <= hi):
                raise ValueError(f"Row {idx}: '{key}' must be between {lo} and {hi}.")
            return num

        def _float_or_none(key, lo, hi):
            val = norm.get(key, "")
            if not val:
                return None
            num = float(val)
            if not (lo <= num <= hi):
                raise ValueError(f"Row {idx}: '{key}' must be between {lo} and {hi}.")
            return num

        steps = _int_or_none("steps", 0, 150000) or 0
        active_min = _int_or_none("active_minutes", 0, 1440) or 0
        hr = _int_or_none("heart_rate", 30, 240)
        hrv = _float_or_none("hrv_ms", 5, 300)
        sleep_min = _int_or_none("sleep_minutes", 0, 1440)
        if sleep_min is None:
            sleep_hrs = _float_or_none("sleep_hours", 0, 24)
            if sleep_hrs is not None:
                sleep_min = int(round(sleep_hrs * 60))
        kcal = _float_or_none("calories_burned", 0, 15000) if is_adult else None
        if kcal is None and is_adult:
            kcal = _float_or_none("estimated_kcal", 0, 15000)

        rec_dt = datetime.utcnow()
        date_str = norm.get("date") or norm.get("recorded_at")
        if date_str:
            try:
                rec_dt = datetime.fromisoformat(date_str[:19])
            except ValueError:
                pass

        rows.append({
            "steps": steps,
            "active_minutes": active_min,
            "heart_rate": hr,
            "hrv_ms": hrv,
            "sleep_minutes": sleep_min,
            "estimated_kcal": kcal,
            "source_label": f"csv:{provider}",
            "recorded_at": rec_dt,
        })

    if not rows:
        raise ValueError("No valid activity rows found in the uploaded CSV.")
    return rows
