"""
Assistant Orchestrator - Master Controller for Intelligent Financial Assistant
Integrates all 6 intelligence layers to produce optimal responses.
Production-grade orchestration without ML.
"""

from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field
from datetime import date
from sqlalchemy.orm import Session
import logging

from app.services.intent_engine import IntentEngine, IntentMatch
from app.services.prediction_engine import PredictiveEngine
from app.services.insight_prioritization_engine import InsightPrioritizationEngine, Insight, InsightType
from app.services.smart_recommendation_engine import SmartRecommendationEngine
from app.services.behavioral_intelligence_engine import BehavioralIntelligenceEngine
from app.services.intelligent_assistant_router import IntelligentAssistantRouter
from app.services.financial_intelligence import FinancialIntelligence
from app.services.financial_advisor import financial_advisor

logger = logging.getLogger(__name__)

@dataclass
class OrchestratedResponse:
    """Complete response with all intelligence layers integrated"""
    primary_message: str  # Main answer to user's question
    key_insights: List[Dict] = field(default_factory=list)  # Top 3-5 prioritized insights
    recommendations: List[Dict] = field(default_factory=list)  # Quantified recommendations
    predictions: Dict = field(default_factory=dict)  # Forecasts and probabilities
    behavioral_notes: Optional[str] = None  # Personalized note based on user patterns
    suggested_actions: List[str] = field(default_factory=list)  # Specific next steps
    tone_adjustment: str = "neutral"  # "supportive", "cautious", "encouraging"
    confidence_score: float = 0.5  # Overall confidence in response


class AssistantOrchestrator:
    """
    Master orchestrator combining all 6 intelligence layers.
    
    Architecture:
    Layer 1: Intent Engine -> Understand user's intent
    Layer 2: Predictive Engine -> Forecast future spending/cash flow
    Layer 3: Insight Prioritization -> Rank insights by impact
    Layer 4: Smart Recommendations -> Generate quantified actions
    Layer 5: Behavioral Intelligence -> Learn user patterns
    Layer 6: This orchestrator -> Merge all into coherent response
    
    Plus integration with:
    - FinancialIntelligence: Real data analysis
    - IntelligentAssistantRouter: Conversation management
    """

    def __init__(self):
        """Initialize all intelligence layers"""
        self.intent_engine = IntentEngine()
        self.prediction_engine = PredictiveEngine()
        self.insight_engine = InsightPrioritizationEngine(max_insights=5)
        self.recommendation_engine = SmartRecommendationEngine()
        self.behavioral_engine = BehavioralIntelligenceEngine()
        self.financial_intelligence = FinancialIntelligence()

    def orchestrate_response(
        self,
        user_message: str,
        user_id: str,
        db: Session,
        conversation_history: Optional[List[Dict]] = None
    ) -> OrchestratedResponse:
        """
        Orchestrate complete intelligent response with fallback handling.
        
        Process:
        1. Detect intent (Layer 1)
        2. Gather financial data from DB
        3. Run financial analysis
        4. Generate predictions (Layer 2)
        5. Create insights, rank them (Layer 3)
        6. Generate recommendations (Layer 4)
        7. Build behavioral context (Layer 5)
        8. Merge all into coherent response (Layer 6)
        
        Args:
            user_message: User's input message
            user_id: User identifier
            db: Database session
            conversation_history: Optional previous messages for context
        
        Returns:
            OrchestratedResponse with integrated intelligence
        """
        
        try:
            # === LAYER 1: INTENT DETECTION ===
            intent_match = self.intent_engine.detect_intent(user_message)
            
            # === DATA GATHERING ===
            from app.models.expense import Expense
            
            # CRITICAL: Only get EXPENSES, not income (type mismatch bug fix)
            expenses = db.query(Expense).filter(
                Expense.user_id == user_id,
                Expense.type == 'expense'  # Only expenses, not income
            ).order_by(Expense.date.desc()).limit(100).all()
            
            if not expenses:
                return self._fallback_response(user_message, "No transaction data available")
            
            # === FINANCIAL ANALYSIS ===
            # Calculate date range (current calendar month)
            today = date.today()
            start_of_month = today.replace(day=1)
            
            analysis = self.financial_intelligence.analyze_spending_patterns(
                int(user_id), db, start_of_month, today
            )
            
            # Prepare data for other layers
            daily_spending = [(e.date, e.amount) for e in expenses]
            category_spending = {}
            for e in expenses:
                cat = e.category or "Other"
                category_spending[cat] = category_spending.get(cat, 0) + e.amount
            
            transactions = [(e.date, e.category or "Other", e.amount) for e in expenses]
            
            # === LAYER 2: PREDICTIONS ===
            try:
                forecast = self.prediction_engine.forecast_end_of_month_spending(daily_spending)
            except Exception as e:
                logger.warning(f"Prediction failed, using defaults: {e}")
                # Create a default forecast object
                class DefaultForecast:
                    projected_end_of_month = sum(e.amount for e in expenses if e.type == 'expense')
                    daily_average = sum(e.amount for e in expenses if e.type == 'expense') / max(1, len(set(e.date for e in expenses)))
                    trend_direction = "stable"
                    trend_strength = 0.5
                    high_spending_probability = 0.3
                    anomaly_probability = 0.1
                forecast = DefaultForecast()
            
            # === LAYER 5: BEHAVIORAL INTELLIGENCE ===
            try:
                behavioral_profile = self.behavioral_engine.build_behavioral_profile(
                    user_id, transactions
                )
            except Exception as e:
                logger.warning(f"Behavioral profile failed, using defaults: {e}")
                behavioral_profile = None
            
            # === LAYER 3 & 4: INSIGHTS & RECOMMENDATIONS ===
            # Generate insights based on intent and analysis
            try:
                insights = self._generate_context_aware_insights(
                    intent_match, analysis, forecast, behavioral_profile
                )
                ranked_insights = self.insight_engine.rank_insights(insights) if insights else []
            except Exception as e:
                logger.warning(f"Insight generation failed: {e}")
                ranked_insights = []
            
            # Get enhanced financial analysis and recommendations
            try:
                comprehensive_analysis = financial_advisor.generate_comprehensive_analysis(
                    int(user_id), db, start_of_month, today
                )
            except Exception as e:
                logger.warning(f"Comprehensive analysis failed: {e}")
                comprehensive_analysis = {"recommendations": []}
            
            # Generate recommendations from both sources
            try:
                recommendation_plan = self.recommendation_engine.generate_quantified_recommendations(
                    category_spending
                )
            except Exception as e:
                logger.warning(f"Recommendation generation failed: {e}")
                recommendation_plan = []
            
            # Enhance recommendations with financial advisor insights
            enhanced_recommendations = self._merge_recommendations(
                recommendation_plan if isinstance(recommendation_plan, list) else [], 
                comprehensive_analysis.get("recommendations", [])
            )
            
            # === LAYER 6: ORCHESTRATION ===
            orchestrated = OrchestratedResponse(
                primary_message=self._generate_primary_message_safe(intent_match, analysis, forecast),
                key_insights=self._format_insights(ranked_insights),
                recommendations=enhanced_recommendations,
                predictions=self._format_predictions(forecast),
                behavioral_notes=self._generate_behavioral_note(behavioral_profile),
                tone_adjustment=self._determine_tone(ranked_insights, forecast),
                confidence_score=self._calculate_overall_confidence(intent_match, analysis),
            )
            
            # Add suggested actions based on insights
            orchestrated.suggested_actions = self._generate_suggested_actions(
                ranked_insights, enhanced_recommendations if enhanced_recommendations else {}
            )
            
            return orchestrated
            
        except Exception as e:
            logger.error(f"Orchestration failed completely: {str(e)}", exc_info=True)
            return self._fallback_response(user_message, "unable to process your request fully")

    def orchestrate_proactive_insights(
        self,
        user_id: str,
        db: Session
    ) -> Dict[str, Any]:
        """
        Generate proactive insights about user's financial situation.
        Called periodically to send alerts or suggestions.
        
        Args:
            user_id: User identifier
            db: Database session
        
        Returns:
            Dict with priority alerts, trends, and recommendations
        """
        from app.models.expense import Expense
        
        # CRITICAL FIX: Only get EXPENSES (type='expense'), not income
        expenses = db.query(Expense).filter(
            Expense.user_id == user_id,
            Expense.type == 'expense'  # Only expenses, not income
        ).order_by(Expense.date.desc()).limit(100).all()
        
        if not expenses:
            return {"status": "insufficient_data"}
        
        # Get critical insights only
        # Calculate date range (current calendar month)
        today = date.today()
        start_of_month = today.replace(day=1)
        
        analysis = self.financial_intelligence.analyze_spending_patterns(
            int(user_id), db, start_of_month, today
        )
        
        daily_spending = [(e.date, e.amount) for e in expenses]
        daily_dict = self.prediction_engine._aggregate_daily_spending(
            [(e.date, e.category or "Other", e.amount) for e in expenses]
        )
        
        # Check for alerts
        alerts = []
        
        # Alert 1: Overspending projection
        forecast = self.prediction_engine.forecast_end_of_month_spending(daily_spending)
        if forecast.high_spending_probability > 0.7:
            alerts.append({
                "type": "overspending_alert",
                "severity": "critical",
                "message": f"High probability ({forecast.high_spending_probability*100:.0f}%) of overspending this month",
                "projected_amount": forecast.projected_end_of_month
            })
        
        # Alert 2: Anomaly detection
        if forecast.anomaly_probability > 0.6:
            alerts.append({
                "type": "anomaly_alert",
                "severity": "medium",
                "message": f"Unusual spending patterns detected",
                "anomaly_probability": forecast.anomaly_probability
            })
        
        # Quick wins recommendations
        quick_wins = self.recommendation_engine.identify_quick_wins(
            {e.category or "Other": 0 for e in expenses}
        )
        
        # Behavioral insights
        transactions = [(e.date, e.category or "Other", e.amount) for e in expenses]
        behavioral = self.behavioral_engine.build_behavioral_profile(user_id, transactions)
        personality = self.behavioral_engine.identify_user_personality(behavioral)
        
        return {
            "status": "success",
            "critical_alerts": alerts,
            "quick_actions": [self._format_quick_action(r) for r in quick_wins[:2]],
            "user_personality": personality,
            "forecast_summary": {
                "trend": forecast.trend_direction,
                "daily_average": forecast.daily_average,
                "confidence": forecast.trend_strength
            }
        }

    def _merge_recommendations(
        self,
        quantified_recs: List[Dict],
        financial_advice: List[Dict]
    ) -> List[Dict]:
        """Merge recommendations from multiple sources."""
        merged = []
        
        # Add quantified recommendations from engine
        merged.extend([
            {
                "title": rec.get("title", "Recommendation"),
                "description": rec.get("description", ""),
                "monthly_savings": rec.get("monthly_savings", 0),
                "yearly_savings": rec.get("yearly_savings", 0),
                "difficulty": rec.get("difficulty", "medium"),
                "steps": rec.get("steps", []),
                "source": "engine"
            }
            for rec in quantified_recs[:3]
        ])
        
        # Add financial advisor recommendations
        for advice in financial_advice[:3]:
            merged.append({
                "title": f"Optimize {advice.get('category', 'Spending')}",
                "description": f"Your {advice.get('category', 'Spending')} is {advice.get('current_percentage', 0):.1f}% of income, "
                               f"consider reducing to {advice.get('ideal_percentage', 0)}%",
                "monthly_savings": advice.get("potential_monthly_savings", 0),
                "yearly_savings": advice.get("potential_yearly_savings", 0),
                "difficulty": advice.get("priority", "medium"),
                "steps": advice.get("actions", []),
                "source": "advisor"
            })
        
        # Sort by monthly savings
        merged.sort(key=lambda x: x.get("monthly_savings", 0), reverse=True)
        
        return merged[:5]  # Return top 5

    # === PRIVATE METHODS ===

    def _generate_context_aware_insights(
        self,
        intent_match: IntentMatch,
        analysis: Dict,
        forecast,
        behavioral_profile
    ) -> List[Insight]:
        """Generate insights relevant to user's intent"""
        insights = []
        
        # Analysis insights
        if analysis.get("personalized_insights"):
            for insight_text in analysis["personalized_insights"][:2]:
                insights.append(Insight(
                    type=InsightType.TREND,
                    title="Spending Trend",
                    description=insight_text,
                    confidence=0.8
                ))
        
        # Overspending insight
        if forecast.high_spending_probability > 0.6:
            insights.append(Insight(
                type=InsightType.OVERSPENDING,
                title="Possible Overspending",
                description=f"Current trajectory suggests month-end spending at ₹{forecast.projected_end_of_month:,.0f}",
                affected_amount=max(0, forecast.projected_end_of_month - 50000),
                confidence=forecast.high_spending_probability
            ))
        
        # Anomaly insight
        if forecast.anomaly_probability > 0.5:
            insights.append(Insight(
                type=InsightType.ANOMALY,
                title="Unusual Activity",
                description="Your recent transactions show unusual patterns",
                confidence=forecast.anomaly_probability
            ))
        
        # Optimization opportunities
        if analysis.get("optimization_opportunities"):
            for opp in analysis["optimization_opportunities"][:1]:
                insights.append(Insight(
                    type=InsightType.OPPORTUNITY,
                    title="Optimization Opportunity",
                    description=opp,
                    affected_amount=500,  # Estimated
                    confidence=0.7
                ))
        
        return insights

    def _generate_primary_message(self, intent_match: IntentMatch, analysis: Dict, forecast) -> str:
        """Generate intent-specific primary message"""
        try:
            from app.services.intent_engine import FinancialIntent
            
            intent = intent_match.intent
            total_spending = analysis.get("total_spending", 0) if analysis else 0
            
            # Intent-specific responses (NOT generic templates)
            if intent == FinancialIntent.SPENDING_SUMMARY:
                # WHERE DID MY MONEY GO?
                if analysis and analysis.get("by_category"):
                    top_categories = sorted(analysis["by_category"].items(), key=lambda x: x[1], reverse=True)
                    if top_categories:
                        top = top_categories[0]
                        pct = (top[1]/max(1, total_spending)*100) if total_spending > 0 else 0
                        return f"Your highest spending is in **{top[0]}** at ₹{int(top[1]):,}. This represents {pct:.1f}% of your total spending of ₹{int(total_spending):,}."
            
            elif intent == FinancialIntent.BUDGET_STATUS or intent == FinancialIntent.OVERSPENDING_CHECK:
                # BUDGET/OVERSPENDING CHECK
                if analysis and forecast:
                    trend = forecast.trend_direction if hasattr(forecast, 'trend_direction') else 'stable'
                    strength = forecast.trend_strength if hasattr(forecast, 'trend_strength') else 0.5
                    return f"Your total spending is ₹{int(total_spending):,}. Spending trend: **{trend}** with {strength*100:.0f}% confidence. Risk of overspending: {forecast.high_spending_probability*100:.0f}%." if hasattr(forecast, 'high_spending_probability') else f"Your total spending is ₹{int(total_spending):,}. Trend: **{trend}**."
            
            elif intent == FinancialIntent.CATEGORY_BREAKDOWN or intent == FinancialIntent.CATEGORY_ANALYSIS:
                # CATEGORY BREAKDOWN
                if analysis and analysis.get("by_category"):
                    categories = sorted(analysis["by_category"].items(), key=lambda x: x[1], reverse=True)[:3]
                    breakdown = ", ".join([f"{cat} (₹{int(amt):,})" for cat, amt in categories])
                    return f"Your top spending categories: {breakdown}."
            
            elif intent == FinancialIntent.OPTIMIZATION:
                # OPTIMIZATION/SAVINGS OPPORTUNITIES
                if analysis and analysis.get("by_category"):
                    top_categories = sorted(analysis["by_category"].items(), key=lambda x: x[1], reverse=True)[:3]
                    if top_categories:
                        suggestions = []
                        for cat, amount in top_categories:
                            potential_saving = amount * 0.1  # 10% reduction potential
                            suggestions.append(f"Reduce **{cat}** by 10% to save ₹{int(potential_saving):,}/month")
                        return f"Top savings opportunities: {'. '.join(suggestions)}"
            
            elif intent == FinancialIntent.TREND_ANALYSIS:
                # TREND/PATTERN ANALYSIS
                if forecast:
                    trend = forecast.trend_direction if hasattr(forecast, 'trend_direction') else 'stable'
                    strength = forecast.trend_strength if hasattr(forecast, 'trend_strength') else 0.5
                    daily_avg = forecast.daily_average if hasattr(forecast, 'daily_average') else 0
                    return f"Your spending trend is **{trend}** with {strength*100:.0f}% confidence. Daily average: ₹{int(daily_avg):,}."
            
            elif intent == FinancialIntent.FINANCIAL_STATUS:
                # OVERALL FINANCIAL STATUS
                if analysis:
                    num_tx = analysis.get("num_transactions", 0)
                    consistency = analysis.get("patterns", {}).get("consistency_desc", "stable") if analysis.get("patterns") else "stable"
                    return f"Financial snapshot: You've spent ₹{int(total_spending):,} across {num_tx} transactions. Spending pattern: **{consistency}**."
            
            elif intent == FinancialIntent.FORECAST_REQUEST:
                # FORECAST/PROJECTION - Detailed future prediction
                if forecast and analysis:
                    projected = forecast.projected_end_of_month if hasattr(forecast, 'projected_end_of_month') else 0
                    daily_avg = forecast.daily_average if hasattr(forecast, 'daily_average') else 0
                    trend = forecast.trend_direction if hasattr(forecast, 'trend_direction') else 'stable'
                    
                    # Calculate days remaining in month
                    from datetime import date, timedelta
                    today = date.today()
                    days_left = (today.replace(day=1) + timedelta(days=32)).replace(day=1) - today
                    days_left = days_left.days
                    
                    msg = f"📊 **Month-End Spending Forecast:**\n"
                    msg += f"• **Projected spending**: ₹{int(projected):,}\n"
                    msg += f"• **Current spending**: ₹{int(total_spending):,}\n"
                    msg += f"• **Daily average**: ₹{int(daily_avg):,}/day\n"
                    msg += f"• **Days remaining**: {days_left} days\n"
                    msg += f"• **Spending trend**: **{trend}**"
                    
                    return msg
            
            elif intent == FinancialIntent.RISK_ANALYSIS:
                # RISK ANALYSIS - Comprehensive risk assessment
                if forecast and analysis:
                    high_prob = forecast.high_spending_probability if hasattr(forecast, 'high_spending_probability') else 0
                    anomaly_prob = forecast.anomaly_probability if hasattr(forecast, 'anomaly_probability') else 0
                    trend = forecast.trend_direction if hasattr(forecast, 'trend_direction') else 'stable'
                    trend_strength = forecast.trend_strength if hasattr(forecast, 'trend_strength') else 0
                    
                    # Determine risk level
                    overspend_level = "🔴 **HIGH**" if high_prob > 0.7 else "🟡 **MEDIUM**" if high_prob > 0.4 else "🟢 **LOW**"
                    anomaly_level = "🔴 **HIGH**" if anomaly_prob > 0.7 else "🟡 **MEDIUM**" if anomaly_prob > 0.4 else "🟢 **LOW**"
                    
                    msg = f"⚠️ **Financial Risk Analysis:**\n"
                    msg += f"• **Overspending Risk**: {overspend_level} ({high_prob*100:.0f}%)\n"
                    msg += f"• **Unusual Activity Risk**: {anomaly_level} ({anomaly_prob*100:.0f}%)\n"
                    msg += f"• **Spending Pattern**: {trend} (strength: {trend_strength*100:.0f}%)\n"
                    
                    # Add recommendations based on risk
                    if high_prob > 0.6:
                        msg += f"\n💡 **Recommendation**: Your spending is trending upward. Consider reducing discretionary expenses to avoid overspending."
                    if anomaly_prob > 0.5:
                        msg += f"\n💡 **Alert**: Detected unusual spending pattern. Review recent transactions for unexpected expenses."
                    
                    return msg
            
            elif intent == FinancialIntent.ANOMALY_EXPLANATION:
                # ANOMALY EXPLANATION - Detailed anomaly analysis
                if forecast and analysis:
                    anomaly_prob = forecast.anomaly_probability if hasattr(forecast, 'anomaly_probability') else 0
                    top_categories = sorted(analysis.get("by_category", {}).items(), key=lambda x: x[1], reverse=True)
                    
                    msg = f"🔍 **Anomaly Detection Report:**\n"
                    msg += f"• **Anomaly Probability**: {anomaly_prob*100:.0f}%\n"
                    
                    if top_categories:
                        top = top_categories[0]
                        msg += f"• **Highest Spending Category**: {top[0]} (₹{int(top[1]):,})\n"
                    
                    if anomaly_prob > 0.6:
                        msg += f"\n⚠️ **Alert**: Unusual spending pattern detected. Possible causes:\n"
                        msg += f"- One-time large expense\n"
                        msg += f"- Increased average daily spending\n"
                        msg += f"- Unexpected purchases in new categories"
                    else:
                        msg += f"\n✓ Your spending pattern is within normal range."
                    
                    return msg
            
            # Fallback for unrecognized intents
            if analysis and total_spending > 0:
                top_categories = sorted(analysis.get("by_category", {}).items(), key=lambda x: x[1], reverse=True)
                if top_categories:
                    top = top_categories[0]
                    return f"You've spent ₹{int(total_spending):,}, with your largest category being **{top[0]}** at ₹{int(top[1]):,}."
            
            return f"I'm analyzing your financial data. Total spending so far: ₹{int(total_spending):,}."
            
        except Exception as e:
            logger.warning(f"Message generation failed: {e}")
            return "Let me analyze your financial data and provide insights."
    
    def _generate_primary_message_safe(self, intent_match: IntentMatch, analysis: Dict, forecast) -> str:
        """Generate primary message with comprehensive fallback"""
        return self._generate_primary_message(intent_match, analysis, forecast)

    def _format_insights(self, ranked_insights: List) -> List[Dict]:
        """Format insights for response"""
        formatted = []
        try:
            for ri in ranked_insights[:3]:  # Top 3
                try:
                    if ri and hasattr(ri, 'insight'):
                        insight_data = {
                            "title": getattr(ri.insight, 'title', 'Financial Insight'),
                            "description": getattr(ri.insight, 'description', ''),
                            "severity": getattr(ri, 'impact_label', 'Medium'),
                            "priority_rank": getattr(ri, 'rank', 1),
                            "reasoning": getattr(ri, 'reasoning', '')
                        }
                        formatted.append(insight_data)
                except (AttributeError, TypeError):
                    # Skip malformed insights
                    continue
        except (TypeError, AttributeError):
            # If ranked_insights is not iterable or has issues, return empty list
            pass
        
        return formatted

    def _format_recommendations(self, recommendation_plan) -> List[Dict]:
        """Format recommendations for response"""
        formatted = []
        for rec in recommendation_plan.recommendations[:3]:  # Top 3
            formatted.append({
                "title": rec.title,
                "description": rec.description,
                "monthly_savings": rec.monthly_savings,
                "yearly_savings": rec.yearly_savings,
                "difficulty": rec.difficulty,
                "steps": rec.implementation_steps[:2]
            })
        return formatted

    def _format_predictions(self, forecast) -> Dict:
        """Format predictions for response"""
        return {
            "projected_eom_spending": forecast.projected_end_of_month,
            "daily_average": forecast.daily_average,
            "trend": forecast.trend_direction,
            "overspending_risk": f"{forecast.high_spending_probability * 100:.0f}%",
            "anomaly_risk": f"{forecast.anomaly_probability * 100:.0f}%"
        }

    def _generate_behavioral_note(self, behavioral_profile) -> Optional[str]:
        """Generate personalized behavioral note"""
        try:
            if not behavioral_profile:
                return ""
            
            personality = self.behavioral_engine.identify_user_personality(behavioral_profile)
            
            traits = ", ".join(personality.get("personality_traits", ["savvy"])[:2]) if personality else "careful"
            consistency_desc = {
                "very_stable": "highly consistent",
                "stable": "fairly consistent",
                "variable": "variable",
                "unpredictable": "unpredictable"
            }
            
            consistency_level = "consistent"
            if hasattr(behavioral_profile, 'consistency_level'):
                consistency_val = behavioral_profile.consistency_level
                if hasattr(consistency_val, 'value'):
                    consistency_level = consistency_desc.get(consistency_val.value, 'moderate')
                else:
                    consistency_level = consistency_desc.get(str(consistency_val), 'moderate')
            
            note = f"You're a {traits} spender with {consistency_level} habits."
            return note
        except Exception as e:
            logger.warning(f"Behavioral note generation failed: {e}")
            return ""
        return note

    def _determine_tone(self, ranked_insights: List, forecast) -> str:
        """Determine response tone based on situation"""
        # Critical risk -> cautious tone
        critical_count = sum(1 for ri in ranked_insights if ri.impact_label == "Critical")
        
        if critical_count > 0:
            return "cautious"
        
        # Overspending risk -> supportive tone
        if forecast.high_spending_probability > 0.7:
            return "supportive"
        
        # All good -> encouraging tone
        return "encouraging"

    def _calculate_overall_confidence(self, intent_match: IntentMatch, analysis: Dict) -> float:
        """Calculate overall confidence in response"""
        # Average of intent confidence and data quality
        data_quality = len(analysis.get("by_category", {})) / 10.0  # Normalize
        overall = (intent_match.confidence * 0.6 + min(1.0, data_quality) * 0.4)
        return round(overall, 2)

    def _generate_suggested_actions(self, ranked_insights: List, recommendation_plan) -> List[str]:
        """Generate specific suggested next steps"""
        actions = []
        
        # From top insight
        if ranked_insights and len(ranked_insights) > 0:
            try:
                top_insight = ranked_insights[0]
                if hasattr(top_insight, 'insight') and hasattr(top_insight.insight, 'action_items'):
                    if top_insight.insight.action_items:
                        actions.extend(top_insight.insight.action_items[:2])
            except (AttributeError, IndexError):
                pass
        
        # From recommendations - check if it's a dict or object
        try:
            if isinstance(recommendation_plan, dict):
                if recommendation_plan.get('title'):
                    actions.append(f"Focus on: {recommendation_plan.get('title', 'optimization')}")
            elif hasattr(recommendation_plan, 'recommendations') and recommendation_plan.recommendations:
                top_rec = recommendation_plan.recommendations[0]
                if hasattr(top_rec, 'category') and hasattr(top_rec, 'percentage_reduction'):
                    actions.append(f"Reduce {top_rec.category} by {int(top_rec.percentage_reduction)}%")
        except (AttributeError, IndexError, TypeError):
            pass
        
        # Add generic action
        if not actions:
            actions.append("Review your spending categories")
        
        return actions[:3]

    def _format_quick_action(self, recommendation) -> Dict:
        """Format quick action recommendation"""
        return {
            "action": recommendation.title,
            "savings_monthly": recommendation.monthly_savings,
            "difficulty": recommendation.difficulty
        }

    def _fallback_response(self, user_message: str, reason: str) -> OrchestratedResponse:
        """Return fallback response when data is insufficient"""
        return OrchestratedResponse(
            primary_message=f"I'd like to help with your question about {user_message}, but {reason}. "
                           f"Please provide some expense data first.",
            key_insights=[],
            recommendations=[],
            predictions={},
            tone_adjustment="supportive",
            confidence_score=0.2
        )

