"""
Response Planner
Decides what the assistant should do:
- Answer directly if possible
- Ask ONE clarification question if needed
- Provide helpful next steps
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class ResponseAction(str, Enum):
    """What the assistant should do"""
    ANSWER = "answer"  # Answer the question directly
    CLARIFY = "clarify"  # Ask for missing info
    SUGGEST = "suggest"  # Suggest what user might mean
    FALLBACK = "fallback"  # Use best guess with caveat


@dataclass
class ResponsePlan:
    """Plan for what assistant should do"""
    action: ResponseAction
    message: str  # What to say
    parameter_to_ask: Optional[str] = None  # If asking, what parameter
    data: Dict = None  # Any data to include in response
    suggestions: List[str] = None  # Next steps or options
    
    def __post_init__(self):
        if self.data is None:
            self.data = {}
        if self.suggestions is None:
            self.suggestions = []


class ResponsePlanner:
    """
    Plans response based on parsed query and conversation state.
    Smart about when to ask questions.
    """

    def plan_response(
        self,
        intent: str,
        period: Optional[Dict],
        category: Optional[str],
        amount: Optional[float],
        parsed_confidence: float,
        conversation_context: Dict = None
    ) -> ResponsePlan:
        """
        Plan what assistant should do.
        Returns ResponsePlan with action and what to say.
        """
        
        # === SCENARIO 1: Clear intent with low confidence ===
        if parsed_confidence < 0.4 and intent == "unknown":
            return ResponsePlan(
                action=ResponseAction.SUGGEST,
                message="I want to help with your finances. Did you mean to ask about:\n• Spending analysis\n• Budget status\n• Spending trends\n• Affordability check",
                suggestions=["Show my spending", "Check budget", "Analyze trends", "Can I afford...?"]
            )
        
        # === SCENARIO 2: Spending/Budget/Trend intent ===
        if intent in ["spending", "budget", "trend"]:
            # Period can be inferred - use default
            if not period:
                return ResponsePlan(
                    action=ResponseAction.FALLBACK,
                    message="Understood. I'll show you spending for this month (the default).",
                    data={"assume_period": "this_month", "note": "Clarify if you want a different period"}
                )
            else:
                # Ready to answer
                return ResponsePlan(
                    action=ResponseAction.ANSWER,
                    message="",  # Message will be filled by handler
                    data={"intent": intent, "period": period, "category": category}
                )
        
        # === SCENARIO 3: Affordability intent ===
        if intent == "affordability":
            if not amount:
                # Must ask for amount
                return ResponsePlan(
                    action=ResponseAction.CLARIFY,
                    message="What's the amount you want to check affordability for? (e.g., ₹5000)",
                    parameter_to_ask="amount"
                )
            else:
                # Ready to answer
                return ResponsePlan(
                    action=ResponseAction.ANSWER,
                    message="",  # Message will be filled by handler
                    data={"intent": intent, "amount": amount, "period": period or self._default_period()}
                )
        
        # === SCENARIO 4: Uncategorized intent ===
        if intent == "uncategorized":
            return ResponsePlan(
                action=ResponseAction.ANSWER,
                message="",  # Message will be filled by handler
                data={"intent": intent}
            )
        
        # === FALLBACK: Something went wrong ===
        return ResponsePlan(
            action=ResponseAction.FALLBACK,
            message="I'm here to help with your financial questions. What would you like to know?",
            suggestions=["Show my spending", "Check budget", "Analyze trends", "Can I afford...?"]
        )

    def _default_period(self) -> Dict:
        """Get default period (this month)"""
        from datetime import date
        today = date.today()
        start = today.replace(day=1)
        return {"start": start, "end": today, "name": "this month"}

    def should_accept_inference(
        self, intent: str, missing_param: Optional[str], confidence: float
    ) -> bool:
        """
        Decide if we should proceed with inference or ask for clarification.
        """
        
        # High confidence on main intent + missing param can be inferred safely
        if confidence >= 0.7 and missing_param in ["period", "category"]:
            return True
        
        # Low confidence - always ask
        if confidence < 0.3:
            return False
        
        return True

