from flask import Blueprint

bp = Blueprint("main", __name__)
from . import (  # noqa: E402, F401
    auth_routes,
    dashboard_routes,
    profile_routes,
    workout_routes,
    nutrition_routes,
    wearable_routes,
    progress_routes,
    roadmap_routes,
    ai_routes,
    mathematics_routes,
    research_routes,
)
