import os
import random
import re
from typing import Dict, List, Tuple, Any
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

# Singleton cache for trained models
_ETA_MODEL = None

class AIEngineService:
    @staticmethod
    def generate_mock_navigation_data(num_samples: int = 500) -> pd.DataFrame:
        """
        Generates simulated user navigation logs to bootstrap the AI model.
        Features:
          - distance (meters)
          - floor_changes (int)
          - avg_congestion (float: 1.0 to 3.0)
          - hour_of_day (int)
          - duration_seconds (target)
        """
        data = []
        for _ in range(num_samples):
            distance = random.uniform(10.0, 300.0)
            floor_changes = random.choice([0, 1, 2])
            avg_congestion = random.uniform(1.0, 3.0)
            hour_of_day = random.randint(8, 20)
            
            # Base velocity is 1.2 m/s (average walking speed)
            # Elevator transition adds ~15s per floor change
            # Congestion scales walking speed down
            base_time = distance / (1.2 / avg_congestion)
            elevator_time = floor_changes * 15.0
            
            # Add random human variance (+/- 10%)
            actual_duration = (base_time + elevator_time) * random.uniform(0.9, 1.1)
            
            data.append({
                "distance": distance,
                "floor_changes": floor_changes,
                "avg_congestion": avg_congestion,
                "hour_of_day": hour_of_day,
                "duration_seconds": actual_duration
            })
        return pd.DataFrame(data)

    @classmethod
    def train_eta_model(cls) -> None:
        """
        Trains and caches a RandomForestRegressor model for ETA prediction.
        """
        global _ETA_MODEL
        print("Training ETA Prediction AI model...")
        df = cls.generate_mock_navigation_data()
        
        X = df[["distance", "floor_changes", "avg_congestion", "hour_of_day"]]
        y = df["duration_seconds"]
        
        # Using RandomForest for high prediction robustness
        model = RandomForestRegressor(n_estimators=50, random_state=42)
        model.fit(X, y)
        
        _ETA_MODEL = model
        print("ETA Prediction model trained successfully.")

    @classmethod
    def predict_eta(
        cls,
        distance: float,
        floor_changes: int,
        avg_congestion: float,
        hour_of_day: int
    ) -> float:
        """
        Predicts ETA in seconds using the trained Random Forest model.
        """
        global _ETA_MODEL
        if _ETA_MODEL is None:
            cls.train_eta_model()
            
        features = np.array([[distance, floor_changes, avg_congestion, hour_of_day]])
        prediction = _ETA_MODEL.predict(features)
        return float(prediction[0])

    @staticmethod
    def predict_congestion_factor(building_id: int, floor_id: int, hour: int, day_of_week: int) -> float:
        """
        Predicts traffic/crowd congestion levels on a floor based on time variables.
        Returns a factor (1.0 = clear, 1.5 = moderate, 2.5 = high congestion).
        """
        # Peak academic/work hours (9:00-11:00 AM, 1:00-2:00 PM, 5:00-6:00 PM) on weekdays
        is_weekday = day_of_week < 5  # 0-4 represent Monday-Friday
        
        if not is_weekday:
            return 1.0  # Clear on weekends
            
        if 9 <= hour <= 11 or 17 <= hour <= 18:
            return 2.2  # Heavy class-change/office peak congestion
        elif 13 <= hour <= 14:
            return 1.6  # Lunch hour moderate congestion
        
        return 1.0  # Off-peak hours

    @staticmethod
    def parse_natural_language_command(query: str, available_nodes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        AI NLP Chatbot & Voice Assistant engine. Parses indoor directions queries.
        
        Returns:
            Dict: Action intent and search parameters
        """
        query_clean = query.strip().lower()
        
        # Intent 1: Direct Navigation request
        # Patterns: "take me to room 101", "navigate to seminar hall", "find class 201"
        nav_patterns = [
            r"(?:take me to|navigate to|find|go to|directions to|show way to)\s+(.+)",
            r"(?:where is|where is the)\s+(.+)"
        ]
        
        target_name = None
        for pattern in nav_patterns:
            match = re.search(pattern, query_clean)
            if match:
                target_name = match.group(1).strip()
                break
                
        # Fallback if no command prefix but they typed a node name
        if not target_name:
            target_name = query_clean
            
        # Match target_name against available nodes (fuzzy string matching)
        best_match = None
        best_score = 0.0
        
        for node in available_nodes:
            name = node["name"].lower()
            node_id = node["id"].lower()
            
            # Substring score
            score = 0.0
            if target_name in name:
                score = len(target_name) / len(name)
            elif target_name in node_id:
                score = 0.5
                
            if score > best_score:
                best_score = score
                best_match = node
                
        if best_match and best_score > 0.3:
            return {
                "intent": "navigate",
                "matched_node": best_match,
                "confidence": best_score,
                "response": f"Sure! I've located '{best_match['name']}'. Starting navigation now."
            }
            
        # Intent 2: Accessibility check
        if any(w in query_clean for w in ["wheelchair", "accessible", "lift", "elevator", "escalator"]):
            return {
                "intent": "accessibility_query",
                "response": "Understood. I will automatically prioritize routes with elevator nodes and wheelchair-friendly corridors."
            }
            
        # Intent 3: General Help
        return {
            "intent": "chat",
            "response": "I didn't quite catch that destination. You can say 'Navigate to Room 101' or 'Show me the nearest elevator'."
        }
