import json
import math
import os

DAILY_LIMIT_MINUTES = 360  # Standard 6-hour daily sightseeing limit
WALKING_SPEED_KMH = 4.5
CYCLING_SPEED_KMH = 15.0
URBAN_DETOUR_FACTOR = 1.25  # Adjusts straight-line distance to street routes


def load_places(filepath=None):
    if filepath is None:
        filepath = os.path.join(os.path.dirname(__file__), "places.json")
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def calculate_transit_minutes(place_a, place_b, travel_mode="walking"):
    """Estimate walking or cycling travel time in minutes between two landmarks."""
    if place_a.get("id") == place_b.get("id"):
        return 0

    if not all(k in place_a and k in place_b for k in ("lat", "lng")):
        return 5 if travel_mode == "bike" else 15

    lat1, lon1 = math.radians(place_a["lat"]), math.radians(place_a["lng"])
    lat2, lon2 = math.radians(place_b["lat"]), math.radians(place_b["lng"])

    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    earth_radius_km = 6371.0

    distance_km = earth_radius_km * c * URBAN_DETOUR_FACTOR
    speed_kmh = CYCLING_SPEED_KMH if travel_mode == "bike" else WALKING_SPEED_KMH
    raw_minutes = (distance_km / speed_kmh) * 60

    min_minutes = 1 if travel_mode == "bike" else 2
    return max(min_minutes, int(round(raw_minutes)))


def _rank_places(places, preferences=None, travel_mode="walking", traveling_with_children=False):
    """Prioritize places by thematic/sports tags, family mode, bike accessibility, and importance."""
    normalized_prefs = {p.strip().lower() for p in (preferences or []) if p.strip()}

    def sort_key(place):
        categories = {c.lower() for c in place.get("categories", [])}

        # PBI-4 & PBI-5: Match selected thematic & sports tags
        pref_matches = len(normalized_prefs.intersection(categories))
        has_pref_match = pref_matches > 0

        # PBI-6: Family & Kids mode prioritizes interactive educational spots and child-friendly places
        kids_score = 0
        if traveling_with_children:
            if "children" in categories and "interactive" in categories:
                kids_score = 2
            elif "children" in categories:
                kids_score = 1

        # PBI-5: Explore by bike prioritizes scenic parks and bike-accessible neighborhoods
        bike_score = 0
        if travel_mode == "bike" and ({"bike", "park"} & categories):
            bike_score = 1

        return (has_pref_match, pref_matches, kids_score, bike_score, place.get("importance", 0))

    return sorted(places, key=sort_key, reverse=True)


def generate_itinerary(
    days,
    places=None,
    preferences=None,
    travel_mode="walking",
    traveling_with_children=False,
):
    if days < 1:
        raise ValueError("Number of days must be at least 1.")
    if places is None:
        places = load_places()
    if travel_mode not in ("walking", "bike"):
        travel_mode = "walking"

    sorted_places = _rank_places(
        places,
        preferences=preferences,
        travel_mode=travel_mode,
        traveling_with_children=traveling_with_children,
    )

    itinerary = []
    used_ids = set()

    for day_num in range(1, days + 1):
        day_places = []
        current_time = 0
        total_visit_minutes = 0
        total_transit_minutes = 0

        # PBI-6: Guarantee at least one park, zoo, or green space per day in Family & Kids mode
        if traveling_with_children:
            park_candidates = [
                p for p in sorted_places
                if p["id"] not in used_ids and "park" in {c.lower() for c in p.get("categories", [])}
            ]
            for park in park_candidates:
                visit_time = park["duration_outside"] + park["duration_inside"]
                if visit_time <= DAILY_LIMIT_MINUTES:
                    park_copy = dict(park)
                    park_copy["total_duration"] = visit_time
                    park_copy["transit_minutes"] = 0
                    day_places.append(park_copy)
                    used_ids.add(park["id"])
                    current_time += visit_time
                    total_visit_minutes += visit_time
                    break

        for place in sorted_places:
            if place["id"] in used_ids:
                continue

            visit_time = place["duration_outside"] + place["duration_inside"]
            transit_time = (
                0
                if not day_places
                else calculate_transit_minutes(day_places[-1], place, travel_mode=travel_mode)
            )
            step_total = visit_time + transit_time

            if current_time + step_total <= DAILY_LIMIT_MINUTES:
                place_copy = dict(place)
                place_copy["total_duration"] = visit_time
                place_copy["transit_minutes"] = transit_time
                day_places.append(place_copy)
                used_ids.add(place["id"])
                current_time += step_total
                total_visit_minutes += visit_time
                total_transit_minutes += transit_time

        itinerary.append({
            "day": day_num,
            "total_minutes": current_time,
            "total_visit_minutes": total_visit_minutes,
            "total_transit_minutes": total_transit_minutes,
            "total_hours_str": f"{current_time // 60}h {current_time % 60:02d}m",
            "places": day_places,
        })

    return itinerary
