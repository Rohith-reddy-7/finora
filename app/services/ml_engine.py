from sklearn.linear_model import LinearRegression
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


class SpendingPredictor:
    """Production-ready ML engine for spending forecasting with no global state."""
    
    def __init__(self):
        self.model = LinearRegression()
        self.is_trained = False
        self.training_size = 0
    
    def train(self, monthly_spend: List[float]) -> bool:
        """
        Train model on monthly spending data.
        
        Args:
            monthly_spend: List of monthly spending amounts
            
        Returns:
            True if training successful, False otherwise
        """
        try:
            if len(monthly_spend) < 4:
                logger.warning(f"Insufficient training data: {len(monthly_spend)} months")
                return False
            
            X, y = [], []
            for i in range(3, len(monthly_spend)):
                X.append([
                    monthly_spend[i - 1],
                    sum(monthly_spend[i - 3:i]) / 3,  # 3-month rolling average
                    i  # time index
                ])
                y.append(monthly_spend[i])
            
            self.model.fit(X, y)
            self.is_trained = True
            self.training_size = len(monthly_spend)
            logger.info(f"Model trained on {len(y)} data points")
            return True
        except Exception as e:
            logger.error(f"Training failed: {str(e)}")
            return False
    
    def predict(self, monthly_spend: List[float]) -> Optional[float]:
        """
        Predict next month's spending.
        
        Args:
            monthly_spend: List of monthly spending amounts
            
        Returns:
            Predicted spending as float, or None if prediction impossible
        """
        try:
            if not self.is_trained or len(monthly_spend) < 3:
                if not monthly_spend:
                    logger.warning("Empty spending data")
                    return 0.0
                logger.debug("Using fallback: last month's spending")
                return float(monthly_spend[-1])
            
            i = len(monthly_spend)
            X = [[
                monthly_spend[-1],
                sum(monthly_spend[-3:]) / 3,
                i
            ]]
            prediction = float(self.model.predict(X)[0])
            logger.debug(f"Predicted next month spending: {prediction:.2f}")
            return prediction
        except Exception as e:
            logger.error(f"Prediction failed: {str(e)}")
            return monthly_spend[-1] if monthly_spend else 0.0
    
    def get_model_stats(self) -> dict:
        """Get training statistics."""
        return {
            "is_trained": self.is_trained,
            "training_size": self.training_size,
            "model_type": "LinearRegression",
            "features": ["prev_month", "3_month_avg", "time_index"]
        }


# Global instance for backward compatibility
_predictor = SpendingPredictor()


def train(monthly_spend: List[float]) -> bool:
    """Legacy function wrapper for backward compatibility."""
    return _predictor.train(monthly_spend)


def predict_next(monthly_spend: List[float]) -> float:
    """Legacy function wrapper for backward compatibility."""
    result = _predictor.predict(monthly_spend)
    return result if result is not None else 0.0


def get_predictor() -> SpendingPredictor:
    """Get the predictor instance for direct use."""
    return _predictor
