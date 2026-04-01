"""
Finora Test Suite
Comprehensive tests for all services and endpoints
"""

import pytest
from datetime import date, datetime, timedelta
from app.services.ml_engine import SpendingPredictor, get_predictor
from app.services.ai_advisor import (
    categorize_text,
    get_category_suggestions,
    generate_advice,
    CATEGORY_RULES
)
from app.services.feedback_engine import (
    CategoryFeedback,
    TransactionValidator,
    flag_anomaly,
    validate_expense
)
from app.services.anomaly_detection import (
    AnomalyDetector,
    detect_spike,
    detect_category_outlier,
    detect_budget_risk
)
from app.services.risk_engine import (
    calculate_risk_score,
    get_risk_level,
    get_risk_factors,
    estimate_monthly_budget
)
from app.services.data_ingestion import (
    DataIngestionEngine,
    validate_transactions
)
from app.utils import (
    EmailValidator,
    AmountValidator,
    DateValidator,
    CategoryValidator,
    StatisticsHelper
)


class TestMLEngine:
    """Test ML spending prediction engine"""
    
    def test_spending_predictor_creation(self):
        """Test predictor instance creation"""
        predictor = SpendingPredictor()
        assert predictor.is_trained == False
        assert predictor.training_size == 0
    
    def test_training_insufficient_data(self):
        """Test training with insufficient data"""
        predictor = SpendingPredictor()
        result = predictor.train([1000, 2000, 3000])
        assert result == False
    
    def test_training_sufficient_data(self):
        """Test training with sufficient data"""
        predictor = SpendingPredictor()
        monthly_spend = [5000, 5100, 5200, 5300, 5400]
        result = predictor.train(monthly_spend)
        assert result == True
        assert predictor.is_trained == True
    
    def test_prediction_without_training(self):
        """Test prediction before training"""
        predictor = SpendingPredictor()
        monthly_spend = [5000, 5100, 5200]
        result = predictor.predict(monthly_spend)
        assert result == monthly_spend[-1]
    
    def test_prediction_with_training(self):
        """Test prediction after training"""
        predictor = SpendingPredictor()
        monthly_spend = [5000, 5100, 5200, 5300, 5400]
        predictor.train(monthly_spend)
        prediction = predictor.predict(monthly_spend)
        
        assert isinstance(prediction, float)
        assert prediction > 0
        # Should be near 5500 (expected next value)
        assert abs(prediction - 5400) < 1000
    
    def test_model_stats(self):
        """Test model statistics retrieval"""
        predictor = SpendingPredictor()
        stats = predictor.get_model_stats()
        
        assert "is_trained" in stats
        assert "training_size" in stats
        assert stats["model_type"] == "LinearRegression"
        assert len(stats["features"]) == 3


class TestCategorization:
    """Test AI categorization system"""
    
    def test_categorize_food(self):
        """Test food category detection"""
        result = categorize_text("Starbucks Coffee")
        assert result == "Food & Dining"
    
    def test_categorize_transport(self):
        """Test transport category detection"""
        result = categorize_text("Uber Ride")
        assert result == "Transport"
    
    def test_categorize_shopping(self):
        """Test shopping category detection"""
        result = categorize_text("Amazon Purchase")
        assert result == "Shopping"
    
    def test_categorize_unknown(self):
        """Test unknown category"""
        result = categorize_text("XYZ Unknown Store 123")
        assert result == "Uncategorized"
    
    def test_category_suggestions(self):
        """Test category suggestions"""
        suggestions = get_category_suggestions("Restaurant ABC")
        assert len(suggestions) > 0
        assert suggestions[0][0] in ["Food & Dining", "Uncategorized"]
    
    def test_generate_advice(self):
        """Test advice generation"""
        category_spend = {"Food & Dining": 3000, "Transport": 1500}
        advice = generate_advice(35.0, "✅ Spending is under control.", category_spend, 10000)
        
        assert isinstance(advice, list)
        assert len(advice) > 0
    
    def test_all_categories_defined(self):
        """Test that all required categories are defined"""
        required = ["Food & Dining", "Transport", "Entertainment"]
        for cat in required:
            assert cat in CATEGORY_RULES


class TestFeedbackEngine:
    """Test self-learning feedback system"""
    
    def test_feedback_creation(self):
        """Test feedback engine creation"""
        feedback = CategoryFeedback()
        assert feedback.feedback_count == 0
    
    def test_pattern_learning(self):
        """Test pattern learning"""
        feedback = CategoryFeedback()
        feedback._learn_pattern("Food", "Shopping", "Amazon Books Store")
        
        assert "Food_to_Shopping" in feedback.correction_patterns
    
    def test_feedback_insights(self):
        """Test feedback insights generation"""
        feedback = CategoryFeedback()
        feedback._learn_pattern("Food", "Shopping", "Amazon Books")
        feedback._learn_pattern("Food", "Shopping", "Amazon Books")
        
        insights = feedback.get_correction_insights()
        assert insights["total_corrections"] == 0  # Still 0 since we didn't use record_feedback
    
    def test_amount_validation(self):
        """Test amount validation"""
        is_valid, msg = validate_expense(1, 5000, "Food & Dining", date.today())
        assert is_valid == True
        
        is_valid, msg = validate_expense(1, -100, "Food & Dining", date.today())
        assert is_valid == False
    
    def test_amount_validator(self):
        """Test amount validator utility"""
        assert AmountValidator.is_valid_amount(100) == True
        assert AmountValidator.is_valid_amount(-100) == False
        assert AmountValidator.is_valid_amount(0) == False
        assert AmountValidator.is_valid_amount(2000000) == False


class TestAnomalyDetection:
    """Test anomaly detection system"""
    
    def test_spending_spike_detection(self):
        """Test spending spike detection"""
        is_spike, details = detect_spike([5000, 5100, 7000])
        assert is_spike == True
        assert details["type"] == "spending_spike"
    
    def test_no_spike(self):
        """Test when there's no spike"""
        is_spike, details = detect_spike([5000, 5100, 5200])
        assert is_spike == False
    
    def test_category_anomaly(self):
        """Test category outlier detection"""
        amounts = [500, 520, 500, 510, 1500]  # Last is outlier
        is_anomaly, details = detect_category_outlier(amounts, "Food")
        assert is_anomaly == True
        assert details["type"] == "category_anomaly"
    
    def test_budget_breach(self):
        """Test budget breach detection"""
        is_breach, details = detect_budget_risk(8000, 7000)
        assert is_breach == True
        assert details["type"] == "budget_breach"
    
    def test_no_budget_breach(self):
        """Test when budget is not breached"""
        is_breach, details = detect_budget_risk(5000, 7000)
        assert is_breach == False


class TestRiskScoring:
    """Test risk scoring system"""
    
    def test_healthy_risk_score(self):
        """Test healthy spending scenario"""
        score = calculate_risk_score(
            income=10000,
            total_spent=3000,
            category_spend={"Food": 1000, "Transport": 2000},
            monthly_spend=[3000, 3100, 3000]
        )
        assert 0 <= score <= 25  # Healthy range
    
    def test_critical_risk_score(self):
        """Test critical spending scenario"""
        score = calculate_risk_score(
            income=10000,
            total_spent=15000,
            category_spend={"Food": 15000},
            monthly_spend=[15000, 16000, 15500]
        )
        assert score >= 75  # Critical range
    
    def test_risk_level_classification(self):
        """Test risk level labels"""
        assert get_risk_level(10) == "Healthy"
        assert get_risk_level(30) == "Low"
        assert get_risk_level(50) == "Moderate"
        assert get_risk_level(70) == "High"
        assert get_risk_level(85) == "Critical"
    
    def test_risk_factors(self):
        """Test risk factor breakdown"""
        factors = get_risk_factors(
            income=10000,
            total_spent=5000,
            category_spend={"Food": 5000},
            monthly_spend=[5000, 5100, 5000]
        )
        assert "savings_rate" in factors
    
    def test_budget_estimation(self):
        """Test budget recommendation"""
        budget = estimate_monthly_budget(10000, 0.3)
        assert budget == 7000
        assert budget > 0


class TestDataIngestion:
    """Test data ingestion system"""
    
    def test_transaction_normalization(self):
        """Test transaction normalization"""
        raw = {
            "amount": 500.50,
            "description": "Coffee",
            "date": date.today(),
            "type": "expense"
        }
        normalized = DataIngestionEngine.normalize_transaction(raw)
        
        assert normalized["amount"] == 500.50
        assert normalized["description"] == "Coffee"
        assert normalized["type"] == "expense"
    
    def test_validate_transactions(self):
        """Test transaction batch validation"""
        transactions = [
            {
                "amount": 500,
                "description": "Coffee",
                "date": date.today(),
                "type": "expense"
            },
            {
                "amount": 0,
                "description": "Invalid",
                "date": date.today(),
                "type": "expense"
            }
        ]
        
        valid, errors = validate_transactions(transactions)
        assert len(valid) == 1
        assert len(errors) == 1


class TestUtilities:
    """Test utility functions"""
    
    def test_email_validator(self):
        """Test email validation"""
        assert EmailValidator.is_valid("user@example.com") == True
        assert EmailValidator.is_valid("invalid-email") == False
        assert EmailValidator.is_valid("user@domain.co.uk") == True
    
    def test_amount_validator(self):
        """Test amount validation"""
        assert AmountValidator.is_valid_amount(100.50) == True
        assert AmountValidator.is_valid_amount(-50) == False
        assert AmountValidator.is_valid_amount(0) == False
    
    def test_date_validator(self):
        """Test date validation"""
        today = date.today()
        assert DateValidator.is_valid_date(today) == True
        assert DateValidator.is_future_date(today) == False
        
        tomorrow = date.today() + timedelta(days=1)
        assert DateValidator.is_future_date(tomorrow) == True
    
    def test_category_validator(self):
        """Test category validation"""
        assert CategoryValidator.is_valid("Food & Dining") == True
        assert CategoryValidator.is_valid("InvalidCategory") == False
        
        match = CategoryValidator.get_closest_match("food & dining")
        assert match == "Food & Dining"
    
    def test_statistics_helper(self):
        """Test statistical calculations"""
        values = [10, 20, 30, 40, 50]
        
        mean = StatisticsHelper.calculate_mean(values)
        assert mean == 30
        
        std = StatisticsHelper.calculate_std_dev(values)
        assert std > 0
        
        z = StatisticsHelper.calculate_z_score(50, 30, std)
        assert z > 0


# Integration tests
class TestIntegration:
    """Integration tests across services"""
    
    def test_end_to_end_categorization(self):
        """Test full categorization workflow"""
        description = "Starbucks Coffee Store"
        category = categorize_text(description)
        suggestions = get_category_suggestions(description)
        
        assert category == "Food & Dining"
        assert len(suggestions) > 0
    
    def test_end_to_end_risk_analysis(self):
        """Test full risk analysis"""
        monthly_spend = [5000, 5100, 5200, 5300]
        score = calculate_risk_score(10000, 5300, {"Food": 3000, "Transport": 2300}, monthly_spend)
        level = get_risk_level(score)
        factors = get_risk_factors(10000, 5300, {"Food": 3000, "Transport": 2300}, monthly_spend)
        
        assert 0 <= score <= 100
        assert level in ["Healthy", "Low", "Moderate", "High", "Critical"]
        assert "savings_rate" in factors


# Performance tests
class TestPerformance:
    """Performance tests"""
    
    def test_categorization_speed(self):
        """Test categorization speed"""
        import time
        start = time.time()
        for _ in range(100):
            categorize_text("Starbucks Coffee")
        elapsed = time.time() - start
        
        # Should complete 100 categorizations in < 1 second
        assert elapsed < 1.0
    
    def test_risk_calculation_speed(self):
        """Test risk score calculation speed"""
        import time
        start = time.time()
        for _ in range(100):
            calculate_risk_score(10000, 5000, {"Food": 5000}, [5000, 5100, 5000])
        elapsed = time.time() - start
        
        # Should complete 100 calculations in < 1 second
        assert elapsed < 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
