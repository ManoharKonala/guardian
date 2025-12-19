import pandas as pd
import numpy as np
import requests
import json
import time
import os
from datetime import datetime, timedelta

# --- Configuration ---
API_ENDPOINT = "http://127.0.0.1:8000/predict_anomaly"
ALERT_FILE = os.path.join('agent', 'alert_trigger.json')
WINDOW_SIZE_MINUTES = 0.1 # 6 seconds for test
DATA_INTERVAL_SECONDS = 0.1 # Fast data generation
ANOMALY_START_TIME = 0.1 # Trigger anomaly quickly

# --- ML Features Mapping (Must match the training script) ---
MODEL_FEATURES = ['price_mean', 'price_std', 'user_id_completeness', 'transaction_count']


def generate_record(is_anomalous=False):
    """Generates a single simulated transaction record."""
    
    # Base price distribution
    price = np.random.normal(loc=450.00, scale=50.00)
    
    # --- ANOMALY INJECTION LOGIC ---
    if is_anomalous:
        # Simulate a 100x price factor error (e.g., USD to cents)
        price = price / 100 # New Generic Fix
        price = price / 100 # Auto-remediated by Guardian
        # Inject an integrity issue (30% null user_ids)
        user_id = np.nan if np.random.rand() < 0.3 else np.random.randint(1000, 11000)
    else:
        # Normal data
        price = price
        user_id = np.random.randint(1000, 11000)

    price = np.round(np.clip(price, a_min=10, a_max=None), 2)
    
    return {
        'timestamp': datetime.now(),
        'user_id': user_id,
        'purchase_price': price
    }


def calculate_features(window_data):
    """Calculates the statistical features from the window's data."""
    if not window_data:
        # Return a neutral vector if the window is empty
        return None
        
    df = pd.DataFrame(window_data)
    
    # Calculate features required by the ML model
    features = {
        'price_mean': df['purchase_price'].mean(),
        'price_std': df['purchase_price'].std() if len(df) > 1 else 0.0,
        'user_id_completeness': df['user_id'].count() / len(df),
        'transaction_count': len(df)
    }
    
    # Ensure all values are correctly typed for Pydantic/API
    features['transaction_count'] = int(features['transaction_count'])
    
    return features


def trigger_alert(prediction_data, features):
    """Generates the structured JSON alert file."""
    print("🚨 ANOMALY DETECTED! Generating alert file...")
    
    # Build a simple, structured alert
    alert = {
        "alert_id": f"AD-{int(time.time())}",
        "anomaly_type": "Data Drift / Scale Error",
        "affected_column": "purchase_price",
        "metric_failed": "Mean",
        "timestamp": datetime.now().isoformat(),
        "current_mean": features['price_mean'],
        "expected_hint": "Likely missing division (e.g., currency conversion).",
        "pipeline_code_path": "src/etl_simulator.py" # Simulation of the code repository path
    }
    
    with open(ALERT_FILE, 'w') as f:
        json.dump(alert, f, indent=4)
    
    print(f"✅ Alert JSON written to {ALERT_FILE}. Agent system should now trigger.")


def simulate_stream():
    """Main function to run the stream simulation."""
    print("--- Starting ETL Stream Simulator ---")
    
    current_window = []
    window_start_time = datetime.now()
    total_runtime_minutes = 0

    while True:
        # Determine if we should inject the error
        is_anomalous = total_runtime_minutes >= ANOMALY_START_TIME
        
        # 1. Generate new record
        record = generate_record(is_anomalous)
        current_window.append(record)

        # 2. Check if the window is closed (5 minutes passed)
        if (datetime.now() - window_start_time).total_seconds() >= (WINDOW_SIZE_MINUTES * 60):
            print(f"\n--- Processing Window (Runtime: {total_runtime_minutes} mins) ---")
            
            # Calculate features for the just-closed window
            features = calculate_features(current_window)
            
            # 3. Call the FastAPI Endpoint
            try:
                response = requests.post(API_ENDPOINT, json=features)
                response.raise_for_status() # Raise an exception for bad status codes (4xx or 5xx)
                
                prediction_data = response.json()
                
                print(f"Prediction: {prediction_data['score_message']} (Price Mean: {features['price_mean']:.2f})")
                
                # 4. Check for Anomaly (Prediction == -1)
                if prediction_data['prediction'] == -1:
                    trigger_alert(prediction_data, features)
                    print("\n--- SIMULATION HALTED: Anomaly fix required. ---\n")
                    break # Stop the simulation once the alert is triggered
                
            except requests.exceptions.RequestException as e:
                print(f"❌ API Error: Could not connect to FastAPI server. Ensure it is running on port 8000. Error: {e}")
                break

            # Reset the window for the next interval
            current_window = []
            window_start_time = datetime.now()
            total_runtime_minutes += WINDOW_SIZE_MINUTES
        
        # Pause to simulate real-time data arrival
        time.sleep(DATA_INTERVAL_SECONDS)


if __name__ == '__main__':
    # Create the agent directory if it doesn't exist
    os.makedirs('agent', exist_ok=True)
    
    # Run the simulation
    simulate_stream()