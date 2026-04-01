"""
Enhanced Context Manager v2
Tracks full conversation state to prevent loops and enable intelligent inference.
Remembers what questions were asked and what parameters are missing.
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime, date, timedelta
from dataclasses import dataclass, field
from enum import Enum


class ParamType(str, Enum):
    """Parameter types the assistant needs"""
    PERIOD = "period"
    CATEGORY = "category"
    AMOUNT = "amount"
    MERCHANT = "merchant"


@dataclass
class Message:
    """Single message in conversation"""
    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime
    entities: Dict = field(default_factory=dict)
    intent: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat(),
            "entities": self.entities,
            "intent": self.intent,
        }


@dataclass
class ConversationState:
    """Complete state of a conversation"""
    user_id: int
    session_id: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    # Message history
    messages: List[Message] = field(default_factory=list)
    
    # Extracted context
    current_period: Optional[Dict] = None  # {"start": date, "end": date}
    current_category: Optional[str] = None
    current_amount: Optional[float] = None
    current_merchant: Optional[str] = None
    current_intent: Optional[str] = None
    
    # Loop prevention
    last_question_asked: Optional[ParamType] = None
    last_question_content: Optional[str] = None
    questions_asked_in_turn: List[ParamType] = field(default_factory=list)
    
    # Conversation metadata
    user_has_replied_to_question: bool = False
    clarification_needed: Optional[ParamType] = None
    
    def to_dict(self) -> Dict:
        return {
            "user_id": self.user_id,
            "session_id": self.session_id,
            "created_at": self.created_at.isoformat(),
            "messages_count": len(self.messages),
            "current_period": self.current_period,
            "current_category": self.current_category,
            "current_amount": self.current_amount,
            "current_intent": self.current_intent,
            "last_question_asked": self.last_question_asked,
            "clarification_needed": self.clarification_needed,
        }


class ConversationManager:
    """
    Enhanced conversation manager with state tracking.
    Prevents loops, infers parameters, remembers context.
    """

    def __init__(self):
        # In-memory storage (would be database in production)
        self.conversations: Dict[Tuple[int, str], ConversationState] = {}

    def get_or_create_conversation(
        self, user_id: int, session_id: str
    ) -> ConversationState:
        """Get existing or create new conversation"""
        key = (user_id, session_id)
        if key not in self.conversations:
            self.conversations[key] = ConversationState(
                user_id=user_id, session_id=session_id
            )
        return self.conversations[key]

    def add_user_message(
        self, user_id: int, session_id: str, content: str, entities: Dict = None, intent: str = None
    ) -> Message:
        """Add user message to conversation"""
        state = self.get_or_create_conversation(user_id, session_id)
        
        message = Message(
            role="user",
            content=content,
            timestamp=datetime.utcnow(),
            entities=entities or {},
            intent=intent,
        )
        
        state.messages.append(message)
        state.user_has_replied_to_question = True
        
        return message

    def add_assistant_message(
        self, user_id: int, session_id: str, content: str, asked_question: ParamType = None
    ) -> Message:
        """Add assistant message to conversation"""
        state = self.get_or_create_conversation(user_id, session_id)
        
        message = Message(
            role="assistant",
            content=content,
            timestamp=datetime.utcnow(),
        )
        
        state.messages.append(message)
        
        # Track question asked
        if asked_question:
            state.last_question_asked = asked_question
            state.questions_asked_in_turn.append(asked_question)
            state.user_has_replied_to_question = False
        else:
            state.questions_asked_in_turn = []  # Reset after answering
        
        return message

    def update_context(
        self, user_id: int, session_id: str, **kwargs
    ) -> ConversationState:
        """Update conversation context with extracted parameters"""
        state = self.get_or_create_conversation(user_id, session_id)
        
        if "period" in kwargs and kwargs["period"]:
            state.current_period = kwargs["period"]
        if "category" in kwargs and kwargs["category"]:
            state.current_category = kwargs["category"]
        if "amount" in kwargs and kwargs["amount"]:
            state.current_amount = kwargs["amount"]
        if "merchant" in kwargs and kwargs["merchant"]:
            state.current_merchant = kwargs["merchant"]
        if "intent" in kwargs and kwargs["intent"]:
            state.current_intent = kwargs["intent"]
        
        return state

    def should_ask_for_clarification(
        self, user_id: int, session_id: str, required_params: List[ParamType]
    ) -> Tuple[bool, Optional[ParamType]]:
        """
        Determine if clarification is needed.
        Does NOT ask again for a parameter if user just replied to that question.
        """
        state = self.get_or_create_conversation(user_id, session_id)
        
        for param in required_params:
            # Get current value of this parameter
            value = None
            if param == ParamType.PERIOD:
                value = state.current_period
            elif param == ParamType.CATEGORY:
                value = state.current_category
            elif param == ParamType.AMOUNT:
                value = state.current_amount
            elif param == ParamType.MERCHANT:
                value = state.current_merchant
            
            # If missing
            if not value:
                # But we just asked for this and user replied? Don't ask again!
                if state.last_question_asked == param and state.user_has_replied_to_question:
                    # User replied but we couldn't extract it - don't ask again
                    # Instead, proceed with best guess or fallback
                    continue
                
                # Only ask if we haven't asked for this yet in this turn
                if param not in state.questions_asked_in_turn:
                    return True, param
        
        return False, None

    def get_last_user_message(self, user_id: int, session_id: str) -> Optional[Message]:
        """Get the last message from the user"""
        state = self.get_or_create_conversation(user_id, session_id)
        
        for msg in reversed(state.messages):
            if msg.role == "user":
                return msg
        
        return None

    def get_conversation_context_summary(self, user_id: int, session_id: str) -> Dict:
        """Get summary of conversation context for debugging/logging"""
        state = self.get_or_create_conversation(user_id, session_id)
        
        return {
            "total_messages": len(state.messages),
            "current_period": state.current_period,
            "current_category": state.current_category,
            "current_amount": state.current_amount,
            "current_intent": state.current_intent,
            "last_question": state.last_question_asked,
            "clarification_needed": state.clarification_needed,
        }

    def reset_turn(self, user_id: int, session_id: str):
        """Reset turn state (questions asked in this turn)"""
        state = self.get_or_create_conversation(user_id, session_id)
        state.questions_asked_in_turn = []
        state.clarification_needed = None

    def clear_session(self, user_id: int, session_id: str):
        """Clear conversation session"""
        key = (user_id, session_id)
        if key in self.conversations:
            del self.conversations[key]

