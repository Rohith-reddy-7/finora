"""
Financial Intelligence Engine
Generates real, actionable, non-templated financial insights.
Uses advanced analysis, not templates.
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session
from app.models.expense import Expense
import statistics


class FinancialIntelligence:
    """Advanced financial analysis and insights"""

    def __init__(self):
        pass

    def analyze_spending_patterns(
        self, user_id: int, db: Session, start_date: date, end_date: date
    ) -> Dict:
        """
        Deep analysis of spending patterns - not just totals.
        Returns: habits, anomalies, trends, risks
        """
        # CRITICAL FIX: Only get EXPENSES (type='expense'), not income
        expenses = db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.type == 'expense',  # Only expenses, not income
            Expense.created_at >= datetime.combine(start_date, datetime.min.time()),
            Expense.created_at <= datetime.combine(end_date, datetime.max.time()),
        ).all()

        if not expenses:
            return {"found_data": False}

        # Core metrics
        by_category = {}
        daily_spending = {}
        transaction_amounts = []

        for exp in expenses:
            # Category breakdown
            cat = exp.category or "Uncategorized"
            by_category[cat] = by_category.get(cat, 0) + exp.amount
            
            # Daily patterns
            day = exp.created_at.date()
            daily_spending[day] = daily_spending.get(day, 0) + exp.amount
            
            # Transaction amounts for stats
            transaction_amounts.append(exp.amount)

        total_spending = sum(by_category.values())
        num_days = (end_date - start_date).days + 1
        active_days = len(daily_spending)
        num_transactions = len(expenses)

        # === PATTERN ANALYSIS ===
        patterns = {}

        # 1. Daily spending velocity
        avg_daily = total_spending / active_days if active_days > 0 else 0
        patterns["daily_average"] = round(avg_daily, 2)
        
        # 2. Spending consistency (coefficient of variation)
        if len(transaction_amounts) > 1:
            std_dev = statistics.stdev(transaction_amounts)
            mean = statistics.mean(transaction_amounts)
            cv = (std_dev / mean) if mean > 0 else 0
            
            if cv < 0.5:
                patterns["consistency"] = "very_stable"
                patterns["consistency_desc"] = "Your spending is very consistent - good control"
            elif cv < 1.0:
                patterns["consistency"] = "stable"
                patterns["consistency_desc"] = "Spending is relatively stable with some variation"
            elif cv < 2.0:
                patterns["consistency"] = "variable"
                patterns["consistency_desc"] = "Spending varies significantly"
            else:
                patterns["consistency"] = "unpredictable"
                patterns["consistency_desc"] = "Highly unpredictable spending pattern"
        else:
            patterns["consistency"] = "insufficient_data"
            patterns["consistency_desc"] = "Not enough data to assess consistency"

        # 3. Category concentration
        top_category = max(by_category.items(), key=lambda x: x[1])
        concentration = (top_category[1] / total_spending) * 100
        patterns["top_category"] = top_category[0]
        patterns["top_category_pct"] = round(concentration, 1)

        if concentration > 50:
            patterns["concentration"] = "high"
            patterns["concentration_desc"] = f"Spending is heavily concentrated in {top_category[0]}"
        elif concentration > 35:
            patterns["concentration"] = "moderate"
            patterns["concentration_desc"] = f"{top_category[0]} is your main expense area"
        else:
            patterns["concentration"] = "balanced"
            patterns["concentration_desc"] = "Spending is well-distributed across categories"

        # 4. Transaction frequency
        avg_tx_size = total_spending / num_transactions if num_transactions > 0 else 0
        patterns["avg_transaction_size"] = round(avg_tx_size, 2)
        patterns["total_transactions"] = num_transactions
        patterns["spending_frequency"] = num_transactions / num_days if num_days > 0 else 0

        if patterns["spending_frequency"] > 1:
            patterns["frequency_desc"] = "Multiple transactions per day - high activity"
        elif patterns["spending_frequency"] > 0.5:
            patterns["frequency_desc"] = "About one transaction every 1-2 days"
        else:
            patterns["frequency_desc"] = "Spaced out transactions - less frequent spending"

        # 5. Peak and low days
        daily_values = list(daily_spending.values())
        if daily_values:
            peak_day = max(daily_spending.items(), key=lambda x: x[1])
            low_day = min(daily_spending.items(), key=lambda x: x[1])
            avg_daily_spending = statistics.mean(daily_values)
            
            patterns["peak_day"] = {
                "date": peak_day[0],
                "amount": round(peak_day[1], 2),
                "vs_average": round((peak_day[1] / avg_daily_spending - 1) * 100, 0)
            }
            patterns["low_day"] = {
                "date": low_day[0],
                "amount": round(low_day[1], 2),
            }

        return {
            "found_data": True,
            "total_spending": round(total_spending, 2),
            "by_category": {k: round(v, 2) for k, v in by_category.items()},
            "num_transactions": num_transactions,
            "active_days": active_days,
            "period_days": num_days,
            "patterns": patterns,
        }

    def generate_personalized_insights(
        self, user_id: int, db: Session, period_analysis: Dict
    ) -> List[str]:
        """
        Generate truly personalized insights based on actual spending patterns.
        NOT templated - unique to this user's data.
        """
        insights = []

        if not period_analysis.get("found_data"):
            return ["No spending data available for analysis."]

        patterns = period_analysis["patterns"]
        by_category = period_analysis["by_category"]
        total_spending = period_analysis["total_spending"]
        num_tx = period_analysis["num_transactions"]

        # Insight 1: Consistency insight
        consistency = patterns.get("consistency")
        if consistency == "very_stable":
            insights.append(
                f"💎 Your spending is remarkably consistent. "
                f"This level of control suggests good financial discipline."
            )
        elif consistency == "unpredictable":
            insights.append(
                f"⚠️ Your spending is highly unpredictable "
                f"(variation coefficient: {patterns['consistency_desc']}). "
                f"Consider using budgets to stabilize."
            )
        elif consistency == "variable":
            insights.append(
                f"📊 Your spending varies week to week. "
                f"This is normal, but tracking helps identify patterns."
            )

        # Insight 2: Concentration insight
        concentration = patterns["concentration"]
        top_cat = patterns["top_category"]
        top_pct = patterns["top_category_pct"]

        if concentration == "high":
            insights.append(
                f"🎯 {top_cat} dominates your spending ({top_pct}%). "
                f"This is your primary financial lever for improving budget health. "
                f"Even a 10% reduction here would have significant impact."
            )
        elif concentration == "moderate":
            insights.append(
                f"📍 {top_cat} accounts for {top_pct}% of your spending. "
                f"It's your biggest category but not dominating."
            )

        # Insight 3: Frequency insight
        freq = patterns["spending_frequency"]
        if freq > 1:
            insights.append(
                f"🛍️ You make {round(num_tx/period_analysis['active_days'], 1)} transactions per day on average. "
                f"This high frequency can add up quickly - batch your purchases to reduce impulse spending."
            )
        elif freq < 0.2:
            insights.append(
                f"📌 Your spending is well-spaced with only {num_tx} transactions total. "
                f"This suggests planned, intentional purchases."
            )

        # Insight 4: Peak day analysis
        peak = patterns.get("peak_day")
        if peak and peak.get("vs_average", 0) > 100:
            insights.append(
                f"📈 Your peak spending day ({peak['date']}) was {peak['vs_average']:.0f}% above average "
                f"at ₹{peak['amount']:,.0f}. Investigate what drove this spike."
            )

        # Insight 5: Category recommendation
        sorted_cats = sorted(by_category.items(), key=lambda x: x[1], reverse=True)
        second_highest = sorted_cats[1] if len(sorted_cats) > 1 else None
        
        if second_highest:
            category_skew = (sorted_cats[0][1] / second_highest[1]) - 1
            if category_skew > 1:  # Top is more than 2x second
                insights.append(
                    f"💡 {sorted_cats[0][0]} is {category_skew:.1f}x more expensive than "
                    f"{second_highest[0]}. Focus optimization efforts here first."
                )

        # Insight 6: Monthly projection
        if period_analysis["period_days"] >= 7:
            monthly_projection = (total_spending / period_analysis["period_days"]) * 30
            insights.append(
                f"📅 At your current rate, monthly spending would be ~₹{monthly_projection:,.0f}. "
                f"Use this as a benchmark for budget planning."
            )

        return insights

    def identify_optimization_opportunities(
        self, user_id: int, db: Session, period_analysis: Dict
    ) -> List[Dict]:
        """
        Identify specific, quantified opportunities to reduce spending.
        Returns high-impact, actionable recommendations.
        """
        opportunities = []

        if not period_analysis.get("found_data"):
            return []

        by_category = period_analysis["by_category"]
        total_spending = period_analysis["total_spending"]
        patterns = period_analysis["patterns"]

        # Find high-spending categories
        for category, amount in sorted(by_category.items(), key=lambda x: x[1], reverse=True):
            pct = (amount / total_spending) * 100
            
            if pct > 25:  # Categories above 25% of budget
                potential_savings = amount * 0.15  # 15% reduction target
                
                opportunities.append({
                    "category": category,
                    "current_spending": round(amount, 2),
                    "percentage": round(pct, 1),
                    "potential_savings": round(potential_savings, 2),
                    "action": f"Reduce {category} by 15% → save ₹{potential_savings:,.0f}",
                    "impact": "high" if pct > 40 else "medium"
                })

        # High-frequency optimization
        if patterns["spending_frequency"] > 1:
            estimated_savings = period_analysis["total_spending"] * 0.1  # 10% from batching
            opportunities.append({
                "category": "Shopping Frequency",
                "current_spending": round(period_analysis["total_spending"], 2),
                "percentage": 100,
                "potential_savings": round(estimated_savings, 2),
                "action": f"Batch purchases to reduce frequency → save ₹{estimated_savings:,.0f}",
                "impact": "medium"
            })

        return sorted(opportunities, key=lambda x: x["potential_savings"], reverse=True)

    def compare_periods(
        self, user_id: int, db: Session, period1_start: date, period1_end: date,
        period2_start: date, period2_end: date
    ) -> Dict:
        """
        Compare spending between two periods.
        Returns trend analysis and direction.
        """
        analysis1 = self.analyze_spending_patterns(user_id, db, period1_start, period1_end)
        analysis2 = self.analyze_spending_patterns(user_id, db, period2_start, period2_end)

        if not analysis1.get("found_data") or not analysis2.get("found_data"):
            return {"can_compare": False}

        total1 = analysis1["total_spending"]
        total2 = analysis2["total_spending"]
        change = ((total2 - total1) / total1) * 100 if total1 > 0 else 0

        return {
            "can_compare": True,
            "period1_total": round(total1, 2),
            "period2_total": round(total2, 2),
            "change_percent": round(change, 1),
            "change_amount": round(total2 - total1, 2),
            "direction": "up" if change > 0 else "down" if change < 0 else "stable",
            "magnitude": "significant" if abs(change) > 20 else "moderate" if abs(change) > 5 else "minor",
        }
