from fastapi import FastAPI, HTTPException
import joblib
import os
import pandas as pd
from src.schema import FeatureVector

# --- Configuration ---
MODEL_FILE = os.path.join('src', 'anomaly_model.pkl')

# --- Initialization ---
app = FastAPI(
    title="Anomaly Detection Endpoint",
    description="Hosts the Isolation Forest model for real-time feature vector scoring."
)
model = None
MODEL_FEATURES = ['price_mean', 'price_std', 'user_id_completeness', 'transaction_count']

@app.on_event("startup")
async def load_model():
    """Load the ML model when the FastAPI application starts."""
    global model
    try:
        model = joblib.load(MODEL_FILE)
        print("✅ Model loaded successfully from anomaly_model.pkl")
    except FileNotFoundError:
        print(f"❌ ERROR: Model file not found at {MODEL_FILE}. Please run train_model.py first.")
        # Raise an exception to prevent the server from starting without the model
        raise RuntimeError("ML Model not found.")

@app.post("/predict_anomaly")
def predict_anomaly(vector: FeatureVector):
    """
    Accepts a feature vector and returns an anomaly prediction.
    Output: -1 for Anomaly, 1 for Normal.
    """
    if model is None:
        raise HTTPException(status_code=500, detail="Model is not loaded.")
    
    # Convert the incoming Pydantic model data into the DataFrame format the model expects
    data = vector.model_dump()
    df = pd.DataFrame([data], columns=MODEL_FEATURES)
    
    # Predict: Isolation Forest returns -1 (anomaly) or 1 (normal)
    prediction = model.predict(df)[0]
    
    # Return the prediction and the raw features for logging
    return {
        "prediction": int(prediction),
        "score_message": "ANOMALY DETECTED" if prediction == -1 else "NORMAL",
        "features": data
    }

@app.get("/health")
def health_check():
    """Simple endpoint to check if the server is running."""
    return {"status": "OK", "model_ready": model is not None}