import numpy as np
import pickle
from pathlib import Path
from typing import Any
from sklearn.model_selection import train_test_split
from src.lib.config import get_settings

class ModelTrainer:
    """Train ensemble models for property prediction."""

    def __init__(self):
        self._model_dir = Path(get_settings().ML_MODEL_DIR)
        self._model_dir.mkdir(parents=True, exist_ok=True)

    def train_ensemble(
        self,
        X: np.ndarray,
        y: np.ndarray,
        property_type: str,
        n_models: int = 5,
    ) -> dict[str, Any]:
        """Train an ensemble of gradient-boosted models with bootstrap sampling."""
        try:
            from xgboost import XGBRegressor
        except ImportError:
            from sklearn.ensemble import GradientBoostingRegressor as XGBRegressor

        X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)

        models = []
        val_scores = []
        for i in range(n_models):
            # Bootstrap sample
            indices = np.random.choice(len(X_train), size=len(X_train), replace=True)
            X_boot, y_boot = X_train[indices], y_train[indices]

            model = XGBRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=42 + i,
            )
            model.fit(X_boot, y_boot)
            score = model.score(X_val, y_val)
            models.append(model)
            val_scores.append(score)

        # Save ensemble
        model_path = self._model_dir / f"{property_type}_ensemble.pkl"
        with open(model_path, "wb") as f:
            pickle.dump(models, f)

        return {
            "property_type": property_type,
            "n_models": n_models,
            "mean_val_r2": float(np.mean(val_scores)),
            "model_path": str(model_path),
        }

    def retrain_with_feedback(
        self, property_type: str, X_new: np.ndarray, y_new: np.ndarray
    ) -> dict[str, Any]:
        """Incrementally update model with new feedback data."""
        # For now, retrain from scratch with augmented data
        return self.train_ensemble(X_new, y_new, property_type)
