"""
Enhanced Response Generator v2
Uses real financial intelligence, not templates.
Generates personalized, adaptive responses.
"""

from typing import Dict, List, Optional
from datetime import datetime
from app.services.financial_intelligence import FinancialIntelligence
import random


class ResponseGeneratorV2:
    """
    Generates truly intelligent financial responses.
    - Analyzes actual spending patterns
    - Provides personalized insights
    - Adapts based on user data
    - Never templated
    """

    def __init__(self):
        self.fi = FinancialIntelligence()
        
        # Opening phrases (varied, not repeated)
        self.openings_formal = [
            "Based on your financial data,",
            "Analyzing your transactions,",
            "Your spending profile indicates",
            "Looking at the numbers,",
            "The data shows",
        ]
        
        self.openings_casual = [
            "Here's what I found in your spending:",
            "Your financial snapshot:",
            "The story your money tells:",
            "What stands out in your expenses:",
            "Key findings from your data:",
        ]

    def generate_spending_response(
        self, user_id: int, db, start_date, end_date, period_name: str
    ) -> Dict:
        """
        Generate spending analysis response - NOT templated.
        Uses real financial intelligence.
        """
        # Get deep analysis
        analysis = self.fi.analyze_spending_patterns(user_id, db, start_date, end_date)
        
        if not analysis.get("found_data"):
            return {
                "message": f"No spending data found for {period_name}.",
                "suggestions": ["Upload transactions", "Wait for data accumulation"],
                "data": {},
            }

        # Get personalized insights
        insights = self.fi.generate_personalized_insights(user_id, db, analysis)
        
        # Get optimization opportunities
        opportunities = self.fi.identify_optimization_opportunities(user_id, db, analysis)

        # Build message dynamically based on actual data patterns
        opening = random.choice(self.openings_formal)
        
        message_parts = [
            f"💰 *Spending for {period_name.upper()}*",
            f"\n{opening}",
        ]

        # Add key metrics
        total = analysis["total_spending"]
        num_tx = analysis["num_transactions"]
        active_days = analysis["active_days"]
        patterns = analysis["patterns"]

        message_parts.append(f"\n*Summary:*")
        message_parts.append(f"• Total: ₹{total:,.0f}")
        message_parts.append(f"• Transactions: {num_tx}")
        message_parts.append(f"• Average per day: ₹{patterns['daily_average']:,.0f}")
        message_parts.append(f"• Consistency: {patterns['consistency_desc']}")

        # Add top categories
        by_category = analysis["by_category"]
        sorted_cats = sorted(by_category.items(), key=lambda x: x[1], reverse=True)
        
        message_parts.append(f"\n*Top Spending Areas:*")
        for i, (cat, amount) in enumerate(sorted_cats[:5], 1):
            pct = (amount / total) * 100
            message_parts.append(f"{i}. {cat}: ₹{amount:,.0f} ({pct:.0f}%)")

        # Add real insights
        if insights:
            message_parts.append(f"\n*Key Insights:*")
            for insight in insights[:3]:  # Top 3 most relevant
                message_parts.append(f"• {insight}")

        # Add recommendations
        if opportunities:
            message_parts.append(f"\n*Savings Opportunities:*")
            for opp in opportunities[:2]:  # Top 2
                message_parts.append(f"• {opp['action']}")

        return {
            "message": "\n".join(message_parts),
            "insights": insights,
            "opportunities": opportunities,
            "data": {
                "total_spending": total,
                "by_category": by_category,
                "num_transactions": num_tx,
                "analysis": analysis,
            },
            "suggestions": [
                "Set budget alerts",
                "Review spending regularly",
                "Implement savings opportunities"
            ]
        }

    def generate_trend_response(
        self, user_id: int, db, period1_start, period1_end, period2_start, period2_end,
        period1_name: str, period2_name: str
    ) -> Dict:
        """
        Compare spending between periods.
        Explained with context.
        """
        comparison = self.fi.compare_periods(
            user_id, db, period1_start, period1_end, period2_start, period2_end
        )

        if not comparison.get("can_compare"):
            return {
                "message": f"Not enough data to compare {period1_name} and {period2_name}.",
                "suggestions": [],
                "data": {},
            }

        change = comparison["change_percent"]
        direction = comparison["direction"]
        magnitude = comparison["magnitude"]
        change_amt = comparison["change_amount"]

        # Create responsive message based on actual numbers
        if direction == "up":
            trend_icon = "📈"
            trend_text = "increased"
        elif direction == "down":
            trend_icon = "📉"
            trend_text = "decreased"
        else:
            trend_icon = "➡️"
            trend_text = "stayed the same"

        message_parts = [
            f"{trend_icon} *Spending Trend Analysis*",
            f"\n{period2_name} vs {period1_name}:",
            f"Spending {trend_text} by ₹{abs(change_amt):,.0f} ({abs(change):.1f}%)",
        ]

        # Add context
        if direction == "up" and magnitude == "significant":
            message_parts.append(
                f"\n⚠️ This is a significant increase. "
                f"Investigate what categories drove this change."
            )
        elif direction == "down" and magnitude == "significant":
            message_parts.append(
                f"\n✅ This is a significant improvement! "
                f"Keep up the good budget management."
            )

        message_parts.extend([
            f"\n{period1_name}: ₹{comparison['period1_total']:,.0f}",
            f"{period2_name}: ₹{comparison['period2_total']:,.0f}",
        ])

        return {
            "message": "\n".join(message_parts),
            "data": comparison,
            "suggestions": [
                "Identify what changed" if direction == "up" else "Maintain this trend",
                "Drill into affected categories",
            ]
        }

    def generate_affordability_response(
        self, user_id: int, db, start_date, end_date, proposed_amount: float
    ) -> Dict:
        """
        Analyze if user can afford a purchase based on actual spending patterns.
        """
        analysis = self.fi.analyze_spending_patterns(user_id, db, start_date, end_date)

        if not analysis.get("found_data"):
            return {
                "message": "Need spending data to assess affordability.",
                "suggestions": [],
                "data": {},
            }

        total_spending = analysis["total_spending"]
        num_days = analysis["period_days"]
        daily_average = analysis["patterns"]["daily_average"]
        avg_tx_size = analysis["patterns"]["avg_transaction_size"]

        # Calculate affordability based on actual patterns
        pct_of_period = (proposed_amount / total_spending) * 100 if total_spending > 0 else 0
        pct_of_daily = (proposed_amount / daily_average) * 100 if daily_average > 0 else 0

        message_parts = [
            f"💳 *Affordability Analysis for ₹{proposed_amount:,.0f}*",
        ]

        # Assess based on multiple dimensions
        affordable = True
        
        if pct_of_period > 25:
            message_parts.append(
                f"\n⚠️ This is {pct_of_period:.0f}% of your entire {num_days}-day spending. "
                f"That's a major purchase for this period."
            )
            affordable = False
        elif pct_of_period > 10:
            message_parts.append(
                f"\n📍 This is {pct_of_period:.0f}% of your expected spending for this period. "
                f"Significant but manageable."
            )
        else:
            message_parts.append(
                f"\n✅ This is only {pct_of_period:.0f}% of expected spending. Well within budget."
            )

        # Compare to average transaction
        if proposed_amount > (avg_tx_size * 3):
            pct_of_avg = (proposed_amount / avg_tx_size)
            message_parts.append(
                f"\n📊 This is {pct_of_avg:.1f}x your average transaction size. "
                f"Unusual but not impossible."
            )

        # Final recommendation
        if affordable:
            message_parts.append(
                f"\n✅ *Verdict:* You can likely afford this without straining your budget."
            )
        else:
            message_parts.append(
                f"\n❌ *Verdict:* This would be a significant expense. Consider alternatives or deferring."
            )

        return {
            "message": "\n".join(message_parts),
            "data": {
                "proposed_amount": proposed_amount,
                "pct_of_period": round(pct_of_period, 1),
                "pct_of_daily": round(pct_of_daily, 1),
                "affordable": affordable,
            },
            "suggestions": [
                "Look for discounts",
                "Wait for next period if tight",
                "Check category budget limits"
            ]
        }

    def generate_clarification_response(self, question: str) -> Dict:
        """
        Generate clarification question.
        """
        return {
            "message": f"🤔 {question}",
            "suggestions": [],
            "data": {"needs_clarification": True},
        }

    def generate_error_response(self, context: str = None) -> Dict:
        """
        Generate helpful error message (never "I don't understand").
        """
        helpful_messages = [
            "I couldn't fully parse that. Try: 'How much did I spend on Food?' or 'Show spending vs last month.'",
            "Let me ask: What do you want to know about your spending? (e.g., total, by category, trends, affordability)",
            "That's outside my scope. I can help with: spending analysis, budgets, affordability, trends, and recommendations.",
        ]
        
        import random
        message = random.choice(helpful_messages)
        
        return {
            "message": message,
            "suggestions": [
                "Show my spending",
                "Compare periods",
                "Can I afford...?",
                "Where to save",
            ],
            "data": {"error": True},
        }
