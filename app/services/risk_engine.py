import logging
from typing import Dict, List
import statistics

logger = logging.getLogger(__name__)


def calculate_risk_score(
    income: float,
    total_spent: float,
    category_spend: Dict[str, float],
    monthly_spend: List[float]
) -> float:
    """
    Calculate comprehensive financial risk score (0-100).
    
    Factors:
    - Savings rate (30 points)
    - Category concentration (25 points)
    - Spending volatility (20 points)
    - Expense ratio (15 points)
    - Behavioral trends (10 points)
    
    Args:
        income: Monthly income
        total_spent: Total spending amount
        category_spend: Dictionary of spending by category
        monthly_spend: List of monthly spending amounts
        
    Returns:
        Risk score 0-100 (higher = riskier)
    """
    if income <= 0:
        return 0
    
    score = 0
    
    # ========== 1. SAVINGS RATE (30 points) ==========
    savings_rate = (income - total_spent) / income
    
    if savings_rate < 0:
        score += 30  # Overspending
    elif savings_rate < 0.1:
        score += 28  # Critical: Less than 10% savings
    elif savings_rate < 0.2:
        score += 25  # Very high: 10-20% savings
    elif savings_rate < 0.35:
        score += 15  # High: 20-35% savings
    elif savings_rate < 0.5:
        score += 5   # Moderate: 35-50% savings
    # else: score += 0  # Healthy >50% savings
    
    # ========== 2. CATEGORY CONCENTRATION (25 points) ==========
    if total_spent > 0 and category_spend:
        concentrations = [amt / total_spent for amt in category_spend.values()]
        max_concentration = max(concentrations) if concentrations else 0
        
        if max_concentration > 0.6:
            score += 25  # Critical concentration
        elif max_concentration > 0.5:
            score += 20  # High concentration
        elif max_concentration > 0.4:
            score += 10  # Moderate concentration
    
    # ========== 3. SPENDING VOLATILITY (20 points) ==========
    if len(monthly_spend) >= 3:
        try:
            avg_spend = sum(monthly_spend) / len(monthly_spend)
            if avg_spend > 0:
                variance = sum((x - avg_spend) ** 2 for x in monthly_spend) / len(monthly_spend)
                std_dev = variance ** 0.5
                coefficient_of_variation = std_dev / avg_spend
                
                if coefficient_of_variation > 1.0:
                    score += 20  # Extreme volatility
                elif coefficient_of_variation > 0.7:
                    score += 15  # High volatility
                elif coefficient_of_variation > 0.5:
                    score += 8   # Moderate volatility
        except Exception as e:
            logger.error(f"Error calculating volatility: {str(e)}")
    
    # ========== 4. EXPENSE RATIO (15 points) ==========
    expense_ratio = total_spent / income if income > 0 else 0
    
    if expense_ratio > 1.0:
        score += 15  # Overspending
    elif expense_ratio > 0.9:
        score += 12  # Critical ratio
    elif expense_ratio > 0.75:
        score += 8   # High ratio
    elif expense_ratio > 0.6:
        score += 4   # Moderate ratio
    
    # ========== 5. BEHAVIORAL TRENDS (10 points) ==========
    if len(monthly_spend) >= 2:
        recent_trend = monthly_spend[-1] - monthly_spend[-2]
        recent_avg = sum(monthly_spend[-3:]) / min(3, len(monthly_spend))
        
        if recent_trend > recent_avg * 0.2:
            score += 8  # Increasing trend
        elif recent_trend > recent_avg * 0.1:
            score += 4  # Slight increase
    
    return min(score, 100)


def get_risk_level(score: float) -> str:
    """Get risk level label."""
    if score >= 75:
        return "Critical"
    elif score >= 60:
        return "High"
    elif score >= 40:
        return "Moderate"
    elif score >= 25:
        return "Low"
    else:
        return "Healthy"


def get_risk_factors(
    income: float,
    total_spent: float,
    category_spend: Dict[str, float],
    monthly_spend: List[float]
) -> Dict:
    """
    Get detailed breakdown of risk factors with probability scores.
    
    Returns:
        Dictionary with individual factor scores in 0-100 range and explanations
    """
    factors = {}
    
    # ========== OVERSPENDING RISK (0-100%) ==========
    if income > 0:
        expense_ratio = total_spent / income
        
        # Calculate overspending probability based on expense ratio
        if expense_ratio >= 1.0:
            overspending_prob = 100  # Already overspending
        elif expense_ratio >= 0.9:
            overspending_prob = 85   # Very likely to overspend
        elif expense_ratio >= 0.8:
            overspending_prob = 65   # Likely to overspend
        elif expense_ratio >= 0.7:
            overspending_prob = 45   # Moderate overspending risk
        elif expense_ratio >= 0.6:
            overspending_prob = 25   # Low overspending risk
        else:
            overspending_prob = 5    # Very low risk
        
        factors["overspending"] = {
            "value": round(overspending_prob, 1),
            "threshold": round(income * 0.7, 2),
            "status": "Critical" if overspending_prob >= 75 else "High" if overspending_prob >= 45 else "Low",
            "risk_contribution": "high" if overspending_prob > 50 else "medium" if overspending_prob > 25 else "low",
            "explanation": f"With current spending at ₹{total_spent:.0f}/{income:.0f} monthly"
        }
    
    # ========== ANOMALY DETECTION (0-100%) ==========
    anomaly_prob = calculate_anomaly_probability(monthly_spend, category_spend, total_spent)
    factors["anomaly"] = {
        "value": round(anomaly_prob, 1),
        "threshold": "2 standard deviations",
        "status": "Critical" if anomaly_prob >= 75 else "Medium" if anomaly_prob >= 40 else "Low",
        "risk_contribution": "high" if anomaly_prob > 50 else "medium" if anomaly_prob > 25 else "low",
        "explanation": f"Unusual spending detected in transaction patterns"
    }
    
    # ========== CATEGORY CONCENTRATION RISK (0-100%) ==========
    if total_spent > 0 and category_spend:
        concentrations = [amt / total_spent for amt in category_spend.values()]
        max_concentration = max(concentrations) if concentrations else 0
        
        # Convert concentration to risk percentage
        if max_concentration > 0.7:
            concentration_risk = 90
        elif max_concentration > 0.6:
            concentration_risk = 70
        elif max_concentration > 0.5:
            concentration_risk = 50
        elif max_concentration > 0.4:
            concentration_risk = 30
        else:
            concentration_risk = 10
        
        top_cat = max(category_spend.items(), key=lambda x: x[1])
        factors["category_concentration"] = {
            "value": round(concentration_risk, 1),
            "top_category": top_cat[0],
            "percentage": round((top_cat[1] / total_spent) * 100, 1),
            "threshold": "40%",
            "status": "Critical" if concentration_risk >= 70 else "Medium" if concentration_risk >= 50 else "Low",
            "risk_contribution": "high" if concentration_risk > 50 else "medium" if concentration_risk > 30 else "low",
            "explanation": f"{top_cat[0]} accounts for {(top_cat[1] / total_spent) * 100:.1f}% of spending"
        }
    
    # ========== VOLATILITY RISK (0-100%) ==========
    if len(monthly_spend) >= 3:
        try:
            avg_spend = sum(monthly_spend) / len(monthly_spend)
            if avg_spend > 0:
                variance = sum((x - avg_spend) ** 2 for x in monthly_spend) / len(monthly_spend)
                std_dev = variance ** 0.5
                coefficient_of_variation = std_dev / avg_spend
                
                # Convert CV to risk percentage
                if coefficient_of_variation > 1.0:
                    volatility_risk = 90
                elif coefficient_of_variation > 0.7:
                    volatility_risk = 70
                elif coefficient_of_variation > 0.5:
                    volatility_risk = 50
                elif coefficient_of_variation > 0.3:
                    volatility_risk = 25
                else:
                    volatility_risk = 5
                
                factors["volatility"] = {
                    "value": round(volatility_risk, 1),
                    "coefficient": round(coefficient_of_variation, 2),
                    "std_dev": round(std_dev, 2),
                    "avg_monthly": round(avg_spend, 2),
                    "threshold": "0.5",
                    "status": "Critical" if volatility_risk >= 70 else "Medium" if volatility_risk >= 50 else "Low",
                    "risk_contribution": "high" if volatility_risk > 50 else "medium" if volatility_risk > 25 else "low",
                    "explanation": f"Spending varies with {coefficient_of_variation:.2f}x volatility (high=unpredictable)"
                }
        except Exception as e:
            logger.error(f"Error in volatility: {str(e)}")
    
    return factors


def calculate_anomaly_probability(
    monthly_spend: List[float],
    category_spend: Dict[str, float],
    total_spent: float
) -> float:
    """
    Calculate probability of anomalous spending (0-100%).
    
    Uses statistical methods to detect unusual patterns:
    - Outliers in amount
    - Unusual category patterns
    - Sudden spikes
    """
    if not monthly_spend:
        return 5.0  # Very low baseline
    
    anomaly_score = 0.0
    
    # ========== OUTLIER DETECTION (0-40 points) ==========
    if len(monthly_spend) >= 3:
        try:
            avg = sum(monthly_spend) / len(monthly_spend)
            variance = sum((x - avg) ** 2 for x in monthly_spend) / len(monthly_spend)
            std = variance ** 0.5
            
            # Count severe outliers (>2 std from mean)
            if std > 0:
                outliers_severe = sum(1 for x in monthly_spend if abs(x - avg) > 2 * std)
                outliers_moderate = sum(1 for x in monthly_spend if abs(x - avg) > 1.5 * std)
                
                outlier_ratio = outliers_severe / len(monthly_spend)
                if outlier_ratio >= 0.4:  # 40%+ are outliers
                    anomaly_score += 40
                elif outlier_ratio >= 0.2:  # 20%+ are outliers
                    anomaly_score += 25
                else:
                    anomaly_score += outlier_ratio * 40
                
                # Additional points for moderate outliers
                if outliers_moderate > outliers_severe:
                    anomaly_score += (outliers_moderate - outliers_severe) * 3
        except:
            pass
    
    # ========== SPENDING SPIKE DETECTION (0-35 points) ==========
    if len(monthly_spend) >= 2:
        try:
            recent_avg = sum(monthly_spend[:-1]) / max(1, len(monthly_spend) - 1)
            current = monthly_spend[-1]
            
            # Check for sudden increases
            if recent_avg > 0:
                spike_ratio = current / recent_avg
                
                if spike_ratio > 2.0:  # 100%+ increase
                    anomaly_score += 35
                elif spike_ratio > 1.5:  # 50%+ increase
                    anomaly_score += 25
                elif spike_ratio > 1.2:  # 20%+ increase
                    anomaly_score += 12
                elif spike_ratio > 1.0:  # Any increase
                    anomaly_score += 5
        except:
            pass
    
    # ========== CATEGORY CONCENTRATION ANOMALY (0-25 points) ==========
    if category_spend and total_spent > 0:
        try:
            concentrations = sorted([amt / total_spent for amt in category_spend.values()], reverse=True)
            if concentrations:
                top_concentration = concentrations[0]
                
                # Unusual if heavily concentrated
                if top_concentration > 0.8:
                    anomaly_score += 25
                elif top_concentration > 0.7:
                    anomaly_score += 20
                elif top_concentration > 0.6:
                    anomaly_score += 15
                elif top_concentration > 0.5:
                    anomaly_score += 10
        except:
            pass
    
    # ========== VOLATILITY ANOMALY (0-20 points) ==========
    if len(monthly_spend) >= 3:
        try:
            avg = sum(monthly_spend) / len(monthly_spend)
            if avg > 0:
                variance = sum((x - avg) ** 2 for x in monthly_spend) / len(monthly_spend)
                std = variance ** 0.5
                cv = std / avg  # Coefficient of variation
                
                if cv > 1.0:  # Extreme volatility
                    anomaly_score += 20
                elif cv > 0.7:  # High volatility
                    anomaly_score += 15
                elif cv > 0.5:  # Moderate volatility
                    anomaly_score += 8
        except:
            pass
    
    return min(anomaly_score, 100.0)


def estimate_monthly_budget(income: float, target_savings_rate: float = 0.3) -> float:
    """
    Estimate recommended monthly budget.
    
    Args:
        income: Monthly income
        target_savings_rate: Target savings percentage (default 30%)
        
    Returns:
        Recommended budget amount
    """
    return income * (1 - target_savings_rate)


def generate_risk_recommendations(
    income: float,
    total_spent: float,
    category_spend: Dict[str, float],
    monthly_spend: List[float],
    factors: Dict,
    risk_score: float
) -> List[str]:
    """
    Generate personalized financial recommendations based on risk analysis.
    
    Args:
        income: Monthly income
        total_spent: Total spending
        category_spend: Breakdown by category
        monthly_spend: List of spending amounts
        factors: Risk factors dictionary
        risk_score: Overall risk score
        
    Returns:
        List of actionable recommendations
    """
    recommendations = []
    
    # Priority 1: Overspending risk
    if "overspending" in factors:
        overspend_value = factors["overspending"]["value"]
        if overspend_value >= 75:
            budget = income * 0.6
            recommendations.append(
                f"🚨 CRITICAL: Set a strict budget of ₹{int(budget):,} to avoid exceeding income"
            )
            recommendations.append(
                f"Cut back spending by ₹{int(total_spent - budget):,} immediately"
            )
        elif overspend_value >= 45:
            budget = income * 0.7
            recommendations.append(
                f"⚠️ Review spending: Keep daily expenses under ₹{int(income/30):,} to meet ₹{int(income * 0.7):,} budget"
            )
            recommendations.append(
                f"Reduce monthly spending from ₹{int(total_spent):,} to ₹{int(budget):,}"
            )
        elif overspend_value >= 25:
            recommendations.append(
                f"✓ Current spending at {(total_spent/income)*100:.0f}% of income - maintain discipline"
            )
    
    # Priority 2: Category concentration
    if "category_concentration" in factors:
        concentration = factors["category_concentration"]
        if concentration["value"] >= 70:
            top_cat = concentration.get("top_category", "Top category")
            recommendations.append(
                f"🎯 Reduce {top_cat} spending from {concentration.get('percentage', 0)}% of total - diversify spending"
            )
        elif concentration["value"] >= 50:
            top_cat = concentration.get("top_category", "Top category")
            recommendations.append(
                f"📊 {top_cat} is {concentration.get('percentage', 0)}% of your spending - find alternatives"
            )
    
    # Priority 3: Anomaly detection
    if "anomaly" in factors:
        anomaly_value = factors["anomaly"]["value"]
        if anomaly_value >= 75:
            recommendations.append(
                "🔍 ALERT: Highly unusual spending patterns detected - review recent transactions for fraud"
            )
        elif anomaly_value >= 40:
            recommendations.append(
                "⚠️ Some unusual transactions detected - verify high-value purchases"
            )
    
    # Priority 4: Volatility
    if "volatility" in factors:
        volatility = factors["volatility"]
        if volatility["value"] >= 70:
            recommendations.append(
                f"📈 Spending is highly unpredictable (CV: {volatility.get('coefficient', 0)}) - create a fixed budget plan"
            )
        elif volatility["value"] >= 50:
            recommendations.append(
                "📋 Stabilize your monthly budget by planning fixed expenses in advance"
            )
    
    # General recommendations if risk is low
    if risk_score < 30:
        if not recommendations:
            recommendations = [
                "✓ Great job maintaining healthy spending habits!",
                "💡 Continue monitoring your expenses to stay on track",
                "💰 Consider increasing your savings rate for financial security"
            ]
        else:
            recommendations.append("💡 Continue monitoring to maintain financial health")
    
    # Add generic financial wisdom if recommendations are limited
    if len(recommendations) < 4:
        if "overspending" not in factors or factors["overspending"]["value"] < 50:
            recommendations.append("💵 Track daily expenses to catch overspending early")
        recommendations.append("📱 Review statements weekly for better financial awareness")
    
    return recommendations[:6]  # Return top 6 recommendations
