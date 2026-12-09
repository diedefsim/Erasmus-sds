from flask import Flask, render_template, request
from planner import load_places, generate_itinerary

app = Flask(__name__)

THEMATIC_OPTIONS = [
    {"value": "art", "label": "Art (Museums, Galleries & Street Art)"},
    {"value": "culture", "label": "Culture"},
    {"value": "historical", "label": "History"},
    {"value": "music", "label": "Music"},
    {"value": "old", "label": "Old Buildings"},
    {"value": "modern", "label": "Modern Buildings"},
]


@app.route("/", methods=["GET", "POST"])
def index():
    itinerary = None
    city = "Poznań"
    days = 2
    selected_preferences = []
    travel_mode = "walking"
    error = None

    if request.method == "POST":
        city = request.form.get("city", "Poznań")
        selected_preferences = request.form.getlist("preferences")
        travel_mode = request.form.get("travel_mode", "walking")
        if travel_mode not in ("walking", "bike"):
            travel_mode = "walking"

        try:
            days = int(request.form.get("days", 2))
            if days < 1 or days > 7:
                error = "Please enter a number of days between 1 and 7."
            else:
                itinerary = generate_itinerary(
                    days=days,
                    preferences=selected_preferences,
                    travel_mode=travel_mode,
                )
        except ValueError:
            error = "Invalid number of days."

    all_places = load_places()
    return render_template(
        "index.html",
        city=city,
        days=days,
        itinerary=itinerary,
        all_places=all_places,
        thematic_options=THEMATIC_OPTIONS,
        selected_preferences=selected_preferences,
        travel_mode=travel_mode,
        error=error,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
