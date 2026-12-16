import pytest
from planner import load_places, generate_itinerary, calculate_transit_minutes


def test_load_places():
    places = load_places()
    assert len(places) >= 15
    first = places[0]
    assert "name" in first
    assert "duration_outside" in first
    assert "duration_inside" in first
    assert "categories" in first
    for place in places:
        assert "lat" in place and isinstance(place["lat"], float)
        assert "lng" in place and isinstance(place["lng"], float)


def test_generate_itinerary_days():
    plan = generate_itinerary(days=2)
    assert len(plan) == 2
    assert plan[0]["day"] == 1
    assert plan[1]["day"] == 2
    assert plan[0]["total_minutes"] <= 360
    assert plan[1]["total_minutes"] <= 360
    assert len(plan[0]["places"]) > 0

    day1_ids = {p["id"] for p in plan[0]["places"]}
    day2_ids = {p["id"] for p in plan[1]["places"]}
    assert day1_ids.isdisjoint(day2_ids)


def test_invalid_days():
    with pytest.raises(ValueError):
        generate_itinerary(days=0)


def test_pbi4_thematic_preference_art():
    plan = generate_itinerary(days=1, preferences=["art"])
    day1_places = plan[0]["places"]
    assert len(day1_places) > 0
    for place in day1_places:
        assert "art" in place["categories"]


def test_pbi4_multiple_preferences():
    plan = generate_itinerary(days=1, preferences=["music", "modern"])
    day1_places = plan[0]["places"]
    assert any("music" in p["categories"] for p in day1_places)
    assert any("modern" in p["categories"] for p in day1_places)


def test_pbi5_sports_preference_includes_stadiums_and_sport_venues():
    plan = generate_itinerary(days=2, preferences=["sport"])
    all_selected = [p for day in plan for p in day["places"]]
    assert any("ENEA Poznań City Stadium" in p["name"] for p in all_selected)
    assert all("sport" in p["categories"] for p in plan[0]["places"])


def test_pbi5_explore_by_bike_prioritizes_parks_and_bike_routes():
    plan = generate_itinerary(days=1, travel_mode="bike")
    day1_places = plan[0]["places"]
    assert len(day1_places) >= 3
    first_place_cats = set(day1_places[0]["categories"])
    assert "bike" in first_place_cats or "park" in first_place_cats


def test_pbi6_family_and_kids_mode_includes_parks_and_interactive_spots():
    plan = generate_itinerary(days=2, traveling_with_children=True)
    for day in plan:
        assert day["total_minutes"] <= 360
        assert any("park" in p["categories"] for p in day["places"])
        assert any("children" in p["categories"] for p in day["places"])
    all_selected = [p for day in plan for p in day["places"]]
    assert any("interactive" in p["categories"] for p in all_selected)


def test_pbi9_transit_time_included_and_under_limit():
    plan = generate_itinerary(days=2, travel_mode="walking")
    for day in plan:
        assert day["total_minutes"] <= 360
        if day["places"]:
            assert day["places"][0]["transit_minutes"] == 0
            for stop in day["places"][1:]:
                assert stop["transit_minutes"] > 0
        computed_total = sum(p["total_duration"] + p["transit_minutes"] for p in day["places"])
        assert day["total_minutes"] == computed_total


def test_pbi9_bike_faster_than_walking():
    places = load_places()
    walk_time = calculate_transit_minutes(places[0], places[12], travel_mode="walking")
    bike_time = calculate_transit_minutes(places[0], places[12], travel_mode="bike")
    assert bike_time < walk_time
