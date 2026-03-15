import numpy as np
import pickle
from pathlib import Path
from typing import Any
from src.lib.config import get_settings

class PropertyPredictor:
    """Ensemble predictor: XGBoost/LightGBM for tabular property prediction."""

    def __init__(self):
        self.models: dict[str, list[Any]] = {}  # property_type -> list of models
        self._model_dir = Path(get_settings().ML_MODEL_DIR)
        self._model_dir.mkdir(parents=True, exist_ok=True)

    def load_models(self, property_type: str) -> bool:
        model_path = self._model_dir / f"{property_type}_ensemble.pkl"
        if model_path.exists():
            with open(model_path, "rb") as f:
                self.models[property_type] = pickle.load(f)
            return True
        return False

    def predict(
        self, composition_features: np.ndarray, property_type: str
    ) -> dict[str, float]:
        """Predict property with uncertainty via model disagreement."""
        if property_type not in self.models:
            if not self.load_models(property_type):
                return {
                    "predicted_value": 0.0,
                    "confidence_low": 0.0,
                    "confidence_high": 0.0,
                    "prediction_method": "ml_model",
                    "error": "No trained model available",
                }

        models = self.models[property_type]
        predictions = []
        for model in models:
            pred = model.predict(composition_features.reshape(1, -1))[0]
            predictions.append(pred)

        mean_pred = np.mean(predictions)
        std_pred = np.std(predictions)

        return {
            "predicted_value": float(mean_pred),
            "confidence_low": float(mean_pred - 2 * std_pred),
            "confidence_high": float(mean_pred + 2 * std_pred),
            "prediction_method": "ml_model",
        }

    def predict_batch(
        self, compositions: np.ndarray, property_types: list[str]
    ) -> list[dict]:
        results = []
        for comp in compositions:
            props = {}
            for pt in property_types:
                props[pt] = self.predict(comp, pt)
            results.append(props)
        return results
