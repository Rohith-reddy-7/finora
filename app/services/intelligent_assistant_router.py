"""
Intelligent Assistant Router v2
Orchestrates conversation without loops.
Uses context memory, intelligent inference, and smart response planning.
"""

import logging
from typing import Dict, Optional, List
from datetime import datetime, date
from sqlalchemy.orm import Session

from app.services.conversation_manager import ConversationManager, ParamType
from app.services.intent_entity_parser import IntentEntityParser, ParsedQuery
from app.services.response_planner import ResponsePlanner, ResponseAction
from app.services.financial_intelligence import FinancialIntelligence
from app.services.response_generator_v2 import ResponseGeneratorV2
from app.models.expense import Expense

logger = logging.getLogger(__name__)


class AssistantResponseV2:
    """Response from intelligent assistant"""
    
    def __init__(
        self,
        message: str,
        intent: str,
        data: Dict = None,
        suggestions: List[str] = None,
        requires_action: bool = False,
    ):
        self.message = message
        self.intent = intent
        self.data = data or {}
        self.suggestions = suggestions or []
        self.requires_action = requires_action
    
    def to_dict(self) -> Dict:
        return {
            "message": self.message,
            "intent": self.intent,
            "data": self.data,
            "suggestions": self.suggestions,
            "requires_action": self.requires_action,
        }


class IntelligentAssistantRouter:
    """
    Intelligent router that handles conversations without loops.
    
    Key features:
    - Conversation memory (never asks same question twice)
    - Intelligent parameter inference
    - Decision-making response planning
    - No multiple questions in one response
    """

    def __init__(self):
        self.conversation_manager = ConversationManager()
        self.intent_parser = IntentEntityParser()
        self.response_planner = ResponsePlanner()
        self.financial_intelligence = FinancialIntelligence()
        self.response_generator = ResponseGeneratorV2()
        self.logger = logging.getLogger(__name__)

    def process_message(
        self, user_message: str, user_id: int, db: Session, session_id: str = "default"
    ) -> AssistantResponseV2:
        """
        Process user message and generate intelligent response.
        
        Flow:
        1. Parse user message
        2. Get conversation context
        3. Update context with parsed entities
        4. Plan response action
        5. Execute action (answer/clarify/suggest)
        """
        
        try:
            # === STEP 1: Parse user message ===
            parsed = self.intent_parser.parse(user_message)
            self.logger.info(f"Parsed: intent={parsed.intent}, period={parsed.period}, confidence={parsed.confidence}")
            
            # === STEP 2: Get conversation context ===
            state = self.conversation_manager.get_or_create_conversation(user_id, session_id)
            
            # === STEP 3: Update context with new information ===
            self.conversation_manager.add_user_message(
                user_id, session_id, user_message,
                entities=parsed.to_dict(),
                intent=parsed.intent
            )
            
            # Update conversation state with parsed entities
            self.conversation_manager.update_context(
                user_id, session_id,
                intent=parsed.intent,
                period=parsed.period or state.current_period,  # Use previous if not in this message
                category=parsed.category or state.current_category,
                amount=parsed.amount or state.current_amount,
                merchant=parsed.merchant or state.current_merchant,
            )
            
            # === STEP 4: Plan response ===
            plan = self.response_planner.plan_response(
                intent=parsed.intent,
                period=state.current_period,  # Use context-aware period
                category=state.current_category,
                amount=state.current_amount,
                parsed_confidence=parsed.confidence,
                conversation_context=state.to_dict()
            )
            
            # === STEP 5: Execute action ===
            if plan.action == ResponseAction.ANSWER:
                response = self._handle_answer(
                    parsed.intent, state.current_period, state.current_category,
                    state.current_amount, user_id, db
                )
            elif plan.action == ResponseAction.CLARIFY:
                response = self._handle_clarification(
                    plan.parameter_to_ask, plan.message, user_id, session_id
                )
            elif plan.action == ResponseAction.SUGGEST:
                response = AssistantResponseV2(
                    message=plan.message,
                    intent="help",
                    suggestions=plan.suggestions,
                    requires_action=True
                )
            else:  # FALLBACK
                response = AssistantResponseV2(
                    message=plan.message,
                    intent="help",
                    suggestions=plan.suggestions,
                )
            
            # Store assistant response in context
            self.conversation_manager.add_assistant_message(
                user_id, session_id, response.message,
                asked_question=ParamType.PERIOD if plan.action == ResponseAction.CLARIFY else None
            )
            
            return response
            
        except Exception as e:
            self.logger.error(f"Assistant error: {str(e)}")
            return AssistantResponseV2(
                message="Something went wrong. Please try again.",
                intent="error",
                data={"error": str(e)}
            )

    def _handle_answer(
        self, intent: str, period: Optional[Dict], category: Optional[str],
        amount: Optional[float], user_id: int, db: Session
    ) -> AssistantResponseV2:
        """Handle answering the user's question directly"""
        
        if not period:
            # Use default period
            today = date.today()
            period = {"start": today.replace(day=1), "end": today, "name": "this month"}
        
        start_date = period["start"]
        end_date = period["end"]
        period_name = period.get("name", "specified period")
        
        # === SPENDING INTENT ===
        if intent == "spending":
            analysis = self.financial_intelligence.analyze_spending_patterns(
                user_id, db, start_date, end_date
            )
            
            if not analysis.get("found_data"):
                return AssistantResponseV2(
                    message=f"📭 No spending data found for {period_name}.",
                    intent="spending"
                )
            
            insights = self.financial_intelligence.generate_personalized_insights(
                user_id, db, analysis
            )
            
            opportunities = self.financial_intelligence.identify_optimization_opportunities(
                user_id, db, analysis
            )
            
            # Build response
            total = analysis["total_spending"]
            by_category = analysis["by_category"]
            top_cats = sorted(by_category.items(), key=lambda x: x[1], reverse=True)
            
            message_parts = [
                f"💰 *Spending for {period_name.upper()}*",
                f"\nTotal: ₹{total:,.0f}",
                f"Transactions: {analysis['num_transactions']}",
            ]
            
            if top_cats:
                message_parts.append("\n*Top Categories:*")
                for i, (cat, amount) in enumerate(top_cats[:5], 1):
                    pct = (amount / total) * 100 if total > 0 else 0
                    message_parts.append(f"{i}. {cat}: ₹{amount:,.0f} ({pct:.0f}%)")
            
            if insights:
                message_parts.append("\n*Insights:*")
                for insight in insights[:2]:
                    message_parts.append(f"• {insight}")
            
            suggestions = []
            if opportunities:
                suggestions.append(f"Save ₹{opportunities[0]['potential_savings']:,.0f} - {opportunities[0]['action']}")
            suggestions.extend(["Analyze trends", "Check budget", "Optimize spending"])
            
            return AssistantResponseV2(
                message="\n".join(message_parts),
                intent="spending",
                data=analysis,
                suggestions=suggestions
            )
        
        # === BUDGET INTENT ===
        elif intent == "budget":
            # Check budget vs spent
            from datetime import datetime
            start_dt = datetime.combine(start_date, datetime.min.time())
            end_dt = datetime.combine(end_date, datetime.max.time())
            
            spent = db.query(Expense).filter(
                Expense.user_id == user_id,
                Expense.created_at >= start_dt,
                Expense.created_at <= end_dt
            ).with_entities(Expense.amount).all()
            
            total_spent = sum(s[0] for s in spent) if spent else 0
            
            message = f"📊 *Budget Status for {period_name}*\n\nSpent so far: ₹{total_spent:,.0f}"
            
            return AssistantResponseV2(
                message=message,
                intent="budget",
                data={"spent": total_spent, "period": period_name}
            )
        
        # === AFFORDABILITY INTENT ===
        elif intent == "affordability":
            if not amount:
                return AssistantResponseV2(
                    message="Please provide an amount to check affordability.",
                    intent="affordability"
                )
            
            response_dict = self.response_generator.generate_affordability_response(
                user_id, db, start_date, end_date, amount
            )
            
            return AssistantResponseV2(
                message=response_dict["message"],
                intent="affordability",
                data=response_dict["data"],
                suggestions=response_dict["suggestions"]
            )
        
        # === TREND INTENT ===
        elif intent == "trend":
            from datetime import timedelta
            period_days = (end_date - start_date).days + 1
            prev_start = start_date - timedelta(days=period_days)
            prev_end = start_date - timedelta(days=1)
            
            response_dict = self.response_generator.generate_trend_response(
                user_id, db, prev_start, prev_end, start_date, end_date,
                f"Previous {period_days} days", period_name
            )
            
            return AssistantResponseV2(
                message=response_dict["message"],
                intent="trend",
                data=response_dict["data"],
                suggestions=response_dict["suggestions"]
            )
        
        # === UNCATEGORIZED INTENT ===
        elif intent == "uncategorized":
            from datetime import datetime
            
            uncategorized = db.query(Expense).filter(
                Expense.user_id == user_id,
                Expense.category.in_([None, "Uncategorized", ""])
            ).order_by(Expense.created_at.desc()).limit(10).all()
            
            if not uncategorized:
                return AssistantResponseV2(
                    message="✨ All transactions are categorized! Great job.",
                    intent="uncategorized"
                )
            
            message_parts = [
                f"📌 *{len(uncategorized)} Uncategorized Transactions*",
                f"\nTotal: ₹{sum(e.amount for e in uncategorized):,.0f}",
                f"\n*Recent:*"
            ]
            
            for i, exp in enumerate(uncategorized[:5], 1):
                date_str = exp.created_at.strftime("%b %d") if exp.created_at else "N/A"
                message_parts.append(f"{i}. {exp.description[:30]} - ₹{exp.amount:,.0f} ({date_str})")
            
            return AssistantResponseV2(
                message="\n".join(message_parts),
                intent="uncategorized",
                data={"count": len(uncategorized)},
                suggestions=["Categorize them", "Set rules", "Skip"]
            )
        
        # === UNKNOWN INTENT ===
        else:
            return AssistantResponseV2(
                message="I'm not sure what you want. Try:\n• Show my spending\n• Check my budget\n• Analyze trends\n• Can I afford...?",
                intent="help",
                suggestions=["Show spending", "Check budget", "Analyze trends"]
            )

    def _handle_clarification(
        self, param: str, message: str, user_id: int, session_id: str
    ) -> AssistantResponseV2:
        """Handle asking for clarification on a parameter"""
        
        return AssistantResponseV2(
            message=message,
            intent="clarification",
            data={"needs": param},
            requires_action=True
        )

