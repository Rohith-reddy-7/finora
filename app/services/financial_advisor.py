"""
Financial Advisor Service - Expert Financial Guidance Generator
Provides comprehensive financial analysis and personalized advice
based on user's transaction patterns and financial profile.
"""

from typing import Dict, List, Optional, Any
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
import statistics

from app.models.expense import Expense


class FinancialAdvisor:
    """
    Expert financial advisor that analyzes transactions and provides
    detailed financial guidance and recommendations.
    """
    
    def __init__(self):
        self.emergency_fund_months = 3
        self.savings_rate_target = 0.20  # 20% of income
        self.debt_ratio_threshold = 0.30  # 30% of income
        
    def generate_comprehensive_analysis(
        self,
        user_id: int,
        db: Session,
        start_date: date,
        end_date: date
    ) -> Dict[str, Any]:
        """
        Generate comprehensive financial analysis for a user.
        
        Args:
            user_id: User ID
            db: Database session
            start_date: Start date for analysis
            end_date: End date for analysis
        
        Returns:
            Dictionary with complete financial analysis
        """
        
        # Get expenses for the period
        expenses = db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.created_at >= datetime.combine(start_date, datetime.min.time()),
            Expense.created_at <= datetime.combine(end_date, datetime.max.time()),
        ).all()
        
        if not expenses:
            return {
                "status": "no_data",
                "message": "No transaction data available for analysis"
            }
        
        # Separate income and expenses
        income = [e for e in expenses if e.type == 'income']
        spending = [e for e in expenses if e.type == 'expense']
        
        total_income = sum(e.amount for e in income)
        total_spending = sum(e.amount for e in spending)
        
        # Calculate key metrics
        net_savings = total_income - total_spending
        days_in_period = (end_date - start_date).days + 1
        
        analysis = {
            "period": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "days": days_in_period
            },
            "summary": {
                "total_income": round(total_income, 2),
                "total_expenses": round(total_spending, 2),
                "net_savings": round(net_savings, 2),
                "savings_rate": round((net_savings / total_income * 100) if total_income > 0 else 0, 2),
                "transaction_count": len(expenses),
                "daily_average_spending": round(total_spending / days_in_period, 2)
            },
            "category_analysis": self._analyze_by_category(spending),
            "spending_patterns": self._identify_spending_patterns(spending),
            "financial_health": self._assess_financial_health(total_income, total_spending, net_savings),
            "recommendations": self._generate_financial_advice(spending, total_income, net_savings),
            "alerts": self._identify_financial_alerts(spending, total_income, net_savings)
        }
        
        return analysis
    
    def _analyze_by_category(self, expenses: List[Expense]) -> Dict[str, Any]:
        """Analyze spending by category."""
        categories = {}
        
        for exp in expenses:
            cat = exp.category or "Uncategorized"
            if cat not in categories:
                categories[cat] = {
                    "amount": 0,
                    "count": 0,
                    "average": 0
                }
            categories[cat]["amount"] += exp.amount
            categories[cat]["count"] += 1
        
        # Calculate averages and percentages
        total = sum(cat["amount"] for cat in categories.values())
        for cat in categories.values():
            cat["average"] = round(cat["amount"] / cat["count"], 2)
            cat["percentage"] = round((cat["amount"] / total * 100) if total > 0 else 0, 2)
            cat["amount"] = round(cat["amount"], 2)
        
        # Sort by amount
        sorted_categories = dict(sorted(
            categories.items(),
            key=lambda x: x[1]["amount"],
            reverse=True
        ))
        
        return sorted_categories
    
    def _identify_spending_patterns(self, expenses: List[Expense]) -> Dict[str, Any]:
        """Identify spending patterns and trends."""
        if not expenses:
            return {}
        
        daily_spending = {}
        for exp in expenses:
            day = exp.created_at.date() if hasattr(exp.created_at, 'date') else exp.date
            daily_spending[day] = daily_spending.get(day, 0) + exp.amount
        
        amounts = list(daily_spending.values())
        
        patterns = {
            "highest_spending_day": max(amounts) if amounts else 0,
            "lowest_spending_day": min(amounts) if amounts else 0,
            "average_daily": round(sum(amounts) / len(amounts) if amounts else 0, 2),
            "variance": round(statistics.variance(amounts) if len(amounts) > 1 else 0, 2),
            "high_spend_days": len([a for a in amounts if a > statistics.mean(amounts) * 1.5]) if amounts else 0
        }
        
        return patterns
    
    def _assess_financial_health(
        self,
        income: float,
        spending: float,
        savings: float
    ) -> Dict[str, Any]:
        """Assess overall financial health."""
        
        if income == 0:
            health_score = 0
            status = "No income data"
        else:
            savings_rate = (savings / income) * 100
            spending_ratio = (spending / income) * 100
            
            # Calculate health score (0-100)
            health_score = 0
            if savings_rate >= 20:
                health_score += 40
            elif savings_rate >= 10:
                health_score += 30
            elif savings_rate >= 0:
                health_score += 20
            else:
                health_score += 5
            
            if spending_ratio <= 80:
                health_score += 30
            elif spending_ratio <= 90:
                health_score += 20
            else:
                health_score += 10
            
            health_score += 30  # Base wellness score
            
            if savings_rate >= 20:
                status = "Excellent"
            elif savings_rate >= 10:
                status = "Good"
            elif savings_rate >= 0:
                status = "Fair"
            else:
                status = "Needs Improvement"
        
        return {
            "status": status,
            "score": round(health_score, 0),
            "savings_rate_percent": round((savings / income * 100) if income > 0 else 0, 2),
            "spending_ratio_percent": round((spending / income * 100) if income > 0 else 0, 2)
        }
    
    def _generate_financial_advice(
        self,
        expenses: List[Expense],
        income: float,
        savings: float
    ) -> List[Dict[str, Any]]:
        """Generate personalized financial recommendations."""
        
        advice = []
        
        if income == 0:
            return advice
        
        categories_data = self._analyze_by_category(expenses)
        total_spending = sum(cat["amount"] for cat in categories_data.values())
        
        # Analyze each category for improvement
        for category, data in categories_data.items():
            percentage = data["percentage"]
            amount = data["amount"]
            
            # Set ideal percentages for different categories
            ideal_percentages = {
                "Food & Dining": 12,
                "Groceries": 10,
                "Utilities": 8,
                "Transport": 10,
                "Entertainment": 8,
                "Shopping": 8,
                "Subscriptions": 5,
                "Health": 5,
                "Education": 5,
                "Other": 10
            }
            
            ideal = ideal_percentages.get(category, 8)
            
            if percentage > ideal:
                potential_savings = amount - (income * (ideal / 100))
                
                if potential_savings > 100:  # Only suggest if savings > 100
                    advice.append({
                        "category": category,
                        "current_spending": round(amount, 2),
                        "current_percentage": round(percentage, 2),
                        "ideal_percentage": ideal,
                        "potential_monthly_savings": round(max(0, potential_savings), 2),
                        "potential_yearly_savings": round(max(0, potential_savings) * 12, 2),
                        "priority": "high" if percentage > ideal * 1.5 else "medium",
                        "actions": self._get_reduction_actions(category)
                    })
        
        # Sort by potential savings
        advice.sort(key=lambda x: x["potential_monthly_savings"], reverse=True)
        
        return advice[:5]  # Return top 5 recommendations
    
    def _get_reduction_actions(self, category: str) -> List[str]:
        """Get specific actions to reduce spending in a category."""
        
        actions = {
            "Food & Dining": [
                "Cook at home instead of eating out",
                "Plan meals and avoid impulse purchases",
                "Use cashback apps and discounts",
                "Reduce dining frequency by 1-2 times per week"
            ],
            "Groceries": [
                "Buy generic/store brands instead of premium",
                "Plan shopping with a list",
                "Buy seasonal produce",
                "Reduce food waste"
            ],
            "Utilities": [
                "Use energy-efficient appliances",
                "Switch to LED lighting",
                "Reduce AC usage by 2-3 degrees",
                "Unplug devices when not in use"
            ],
            "Transport": [
                "Use public transport more often",
                "Carpool to save fuel",
                "Reduce taxi/cab usage",
                "Walk or cycle for short distances"
            ],
            "Entertainment": [
                "Cancel unused subscriptions",
                "Look for free entertainment options",
                "Reduce frequency of paid activities",
                "Use free trials instead of paid services"
            ],
            "Shopping": [
                "Create shopping lists and stick to them",
                "Avoid impulse purchases",
                "Wait 48 hours before non-essential buys",
                "Use cash instead of cards for better control"
            ],
            "Subscriptions": [
                "Cancel unused subscriptions",
                "Share subscriptions with family",
                "Switch to free alternatives",
                "Reduce subscription count"
            ]
        }
        
        return actions.get(category, [
            "Review recent purchases",
            "Identify and eliminate unnecessary expenses",
            "Set a monthly budget for this category",
            "Track spending weekly"
        ])
    
    def _identify_financial_alerts(
        self,
        expenses: List[Expense],
        income: float,
        savings: float
    ) -> List[Dict[str, Any]]:
        """Identify important financial alerts."""
        
        alerts = []
        total_spending = sum(e.amount for e in expenses)
        
        # Alert 1: Negative savings
        if savings < 0:
            alerts.append({
                "severity": "critical",
                "title": "Spending Exceeds Income",
                "message": f"You're spending ₹{abs(savings):.0f} more than you earn monthly. This is unsustainable.",
                "recommendation": "Reduce spending immediately or explore additional income sources"
            })
        
        # Alert 2: Low savings rate
        elif income > 0 and (savings / income) < 0.05:
            alerts.append({
                "severity": "high",
                "title": "Low Savings Rate",
                "message": f"You're saving less than 5% of your income. Target at least 20%.",
                "recommendation": "Review and reduce discretionary spending"
            })
        
        # Alert 3: High spending in specific category
        categories = self._analyze_by_category(expenses)
        for cat, data in categories.items():
            if data["percentage"] > 25:
                alerts.append({
                    "severity": "medium",
                    "title": f"High {cat} Spending",
                    "message": f"{cat} represents {data['percentage']:.1f}% of spending - consider reducing",
                    "recommendation": self._get_reduction_actions(cat)[0]
                })
        
        return alerts[:5]  # Return top 5 alerts


# Singleton instance
financial_advisor = FinancialAdvisor()
