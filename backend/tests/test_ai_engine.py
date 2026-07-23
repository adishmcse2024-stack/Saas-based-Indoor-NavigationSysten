import pytest
from app.services.ai_engine import AIEngineService

def test_eta_training_and_prediction():
    # Trigger model training
    AIEngineService.train_eta_model()
    
    # Predict short, low-congestion route
    eta_short = AIEngineService.predict_eta(
        distance=50.0, floor_changes=0, avg_congestion=1.0, hour_of_day=10
    )
    
    # Predict long, high-congestion route
    eta_long = AIEngineService.predict_eta(
        distance=200.0, floor_changes=2, avg_congestion=2.5, hour_of_day=10
    )
    
    # Assert logical predictions
    assert eta_short > 0.0
    assert eta_long > eta_short
    # Average walking speed is ~1.2m/s, so 50 meters with no delays should take around 40-50 seconds
    assert 30.0 < eta_short < 70.0

def test_congestion_factor_prediction():
    # Peak hour weekday (9 AM)
    cf_peak = AIEngineService.predict_congestion_factor(building_id=1, floor_id=1, hour=9, day_of_week=0)
    # Off-peak hour weekday (3 PM)
    cf_off = AIEngineService.predict_congestion_factor(building_id=1, floor_id=1, hour=15, day_of_week=0)
    # Weekend (9 AM)
    cf_weekend = AIEngineService.predict_congestion_factor(building_id=1, floor_id=1, hour=9, day_of_week=6)
    
    assert cf_peak == 2.2
    assert cf_off == 1.0
    assert cf_weekend == 1.0

def test_natural_language_command_parsing():
    nodes = [
        {"id": "B1_F0_N_ROOM101", "name": "Room 101 (Dean Office)"},
        {"id": "B1_F1_N_SEMINAR", "name": "Seminar Hall A"},
        {"id": "B1_F0_N_ELEVATOR", "name": "Elevator G"}
    ]
    
    # 1. Navigation intent
    res_nav = AIEngineService.parse_natural_language_command("Take me to room 101", nodes)
    assert res_nav["intent"] == "navigate"
    assert res_nav["matched_node"]["id"] == "B1_F0_N_ROOM101"
    
    # 2. Accessibility intent
    res_acc = AIEngineService.parse_natural_language_command("Is there a wheelchair accessible route?", nodes)
    assert res_acc["intent"] == "accessibility_query"
    
    # 3. Fuzzy search match
    res_fuzzy = AIEngineService.parse_natural_language_command("seminar", nodes)
    assert res_fuzzy["intent"] == "navigate"
    assert res_fuzzy["matched_node"]["id"] == "B1_F1_N_SEMINAR"
    
    # 4. Unknown intent
    res_unknown = AIEngineService.parse_natural_language_command("Hello, what can you do?", nodes)
    assert res_unknown["intent"] == "chat"
