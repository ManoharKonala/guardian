from pydantic import BaseModel

class FeatureVector(BaseModel):
    """Defines the input schema for the anomaly prediction endpoint."""
    price_mean: float
    price_std: float
    user_id_completeness: float
    transaction_count: int