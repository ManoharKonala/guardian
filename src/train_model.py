import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
import joblib
import os

# --- Configuration ---
INPUT_FILE = os.path.join('src', 'baseline_transactions.csv')
MODEL_FILE = os.path.join('src', 'anomaly_model.pkl')
WINDOW_SIZE = '5min' 

def calculate_features(df):
    """Calculates statistical features (mean, std, completeness) over a time window."""
    print(f"Calculating rolling features over {WINDOW_SIZE} windows...")
    
    # Ensure timestamp is the index and calculate the windowed features
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.set_index('timestamp')
    
    # Group by the time window and aggregate statistics
    features_df = df.resample(WINDOW_SIZE).agg(
        price_mean=('purchase_price', 'mean'),
        price_std=('purchase_price', 'std'),
        user_id_completeness=('user_id', lambda x: x.notna().sum() / len(x)),
        transaction_count=('user_id', 'count')
    ).dropna() # Drop any windows with no data
    
    # Select only the features needed for the model
    X_train = features_df[['price_mean', 'price_std', 'user_id_completeness', 'transaction_count']]
    print(f"Generated {len(X_train)} feature vectors for training.")
    return X_train

def train_isolation_forest(X_train):
    """Trains the Isolation Forest model."""
    print("Training Isolation Forest...")
    
    # contamination='auto' allows the model to estimate the proportion of anomalies
    model = IsolationForest(random_state=42, contamination='auto')
    model.fit(X_train)
    
    # Save the trained model
    joblib.dump(model, MODEL_FILE)
    print(f"Model saved successfully to {MODEL_FILE}")
    return model

def validate_model(model, X_train):
    """Validates the model by scoring the training data and a synthetic anomaly."""
    print("\n--- Model Validation ---")
    
    # Predict scores and labels on the training data
    predictions = model.predict(X_train)
    
    num_normal = np.sum(predictions == 1)
    num_anomalies = np.sum(predictions == -1)
    
    print(f"Total feature vectors tested: {len(X_train)}")
    print(f"Predicted as NORMAL (+1) (Expected >95%): {num_normal}")
    print(f"Predicted as ANOMALY (-1): {num_anomalies}")
    
    # 2. Test with a clear synthetic anomaly (mean price is 100x too high)
    print("\n--- Testing a known anomaly (100x price error) ---")
    
    # Get the average of normal features for comparison
    avg_normal_price_mean = X_train['price_mean'].mean()
    
    # Create an anomaly vector: price_mean is 100x the normal average, others are normal
    anomaly_vector = X_train.iloc[0].copy() 
    anomaly_vector['price_mean'] = avg_normal_price_mean * 100 
    
    # Reshape for the model (it expects a 2D array)
    anomaly_vector_reshaped = anomaly_vector.values.reshape(1, -1)
    
    anomaly_prediction = model.predict(anomaly_vector_reshaped)[0]
    
    print(f"Synthesized Anomalous Price Mean: {anomaly_vector['price_mean']:.2f}")
    anomaly_score = model.decision_function(anomaly_vector_reshaped)[0]
    print(f"Model Prediction on Anomaly: {'ANOMALY (-1)' if anomaly_prediction == -1 else 'NORMAL (+1)'}")
    print(f"Raw Anomaly Score: {anomaly_score:.4f} (Negative scores indicate anomalies)")

    if anomaly_prediction == -1:
        print("SUCCESS: The model correctly identified the massive price spike as an anomaly.")
    else:
        print("FAILURE: The model failed to detect the massive anomaly.")

if __name__ == '__main__':
    if not os.path.exists(INPUT_FILE):
        print(f"Error: Baseline data not found at {INPUT_FILE}. Run generate_baseline.py first.")
    else:
        df = pd.read_csv(INPUT_FILE)
        X_train = calculate_features(df)
        
        # Train and save the model
        model = train_isolation_forest(X_train)
        
        # Validate the model's performance
        validate_model(model, X_train)

        # --- NEW: Advanced Metrics Calculation ---
        from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score

        def evaluate_model_metrics(model, X_normal):
            """
            Generates a synthetic labeled test set to calculate supervised metrics.
            Since we only have 'normal' training data, we create synthetic anomalies.
            """
            print("\n--- Calculating Advanced Model Metrics ---")
            
            # 1. Prepare Normal Data (Label = 0 for sklearn metrics, though IF uses 1)
            # We use a subset of the training data as "test normal"
            X_test_normal = X_normal.sample(n=1000, random_state=42)
            y_test_normal = np.zeros(len(X_test_normal)) # 0 = Normal
            
            # 2. Prepare Anomaly Data (Label = 1)
            # We synthesize anomalies by taking normal data and multiplying price by 10-100x
            X_test_anomaly = X_test_normal.copy()
            X_test_anomaly['price_mean'] = X_test_anomaly['price_mean'] * np.random.uniform(10, 100, size=len(X_test_anomaly))
            y_test_anomaly = np.ones(len(X_test_anomaly)) # 1 = Anomaly
            
            # 3. Combine
            X_test = pd.concat([X_test_normal, X_test_anomaly])
            y_test = np.concatenate([y_test_normal, y_test_anomaly])
            
            # 4. Predict
            # Isolation Forest returns 1 for Normal, -1 for Anomaly.
            # We need to map this to: 0 for Normal, 1 for Anomaly to match y_test.
            if_predictions = model.predict(X_test)
            y_pred = np.where(if_predictions == 1, 0, 1)
            
            # 5. Calculate Metrics
            acc = accuracy_score(y_test, y_pred)
            prec = precision_score(y_test, y_pred)
            rec = recall_score(y_test, y_pred)
            f1 = f1_score(y_test, y_pred)
            try:
                # Decision function: lower is more anomalous. 
                # We negate it so higher score = more anomalous (for ROC AUC)
                y_scores = -model.decision_function(X_test)
                roc = roc_auc_score(y_test, y_scores)
            except:
                roc = 0.0
            
            metrics_output = (
                f"Accuracy: {acc:.4f}\n"
                f"Precision: {prec:.4f}\n"
                f"Recall: {rec:.4f}\n"
                f"F1 Score: {f1:.4f}\n"
                f"ROC AUC: {roc:.4f}\n"
            )
            
            print(metrics_output)
            
            # Save to file
            with open('model_metrics.txt', 'w') as f:
                f.write(metrics_output)
            print("Metrics saved to model_metrics.txt")

        evaluate_model_metrics(model, X_train)