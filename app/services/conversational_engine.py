"""
Conversational Engine - LLM-Independent Interactive Chat
Provides real conversational responses without depending on API quotas.
Works as fallback when LLM API is unavailable, or use as primary system.

This engine handles:
- General questions about features
- Casual conversation
- Intent detection through pattern matching
- Personality and context awareness
"""

import random
from typing import Dict, List, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ConversationalEngine:
    """Provides intelligent conversational responses without external API dependency"""
    
    def __init__(self):
        self.conversation_history = {}
        self.intent_patterns = self._init_intent_patterns()
        self.responses = self._init_responses()
    
    def _init_intent_patterns(self) -> Dict[str, List[str]]:
        """Initialize intent patterns for common messages"""
        return {
            "greeting": [
                r"(hi|hello|hey|howdy|greetings|what's up|sup|yo)",
                r"good (morning|afternoon|evening|day|night)",
                r"(are you|what are you).*(doing|up to)",
                r"(how are you|how's it going|how are things)",
            ],
            "what_can_you_do": [
                r"what (can you do|do you do|are you|can i do|will you do)",
                r"how (can you help|do you help|can i use you|will you help)",
                r"(help|features|capabilities|functions|features|abilities)",
                r"(tell me about|explain|describe) (yourself|your features|what you can do|capabilities)",
                r"(what|which) (things|tasks|stuff) (can you|are you able to)",
            ],
            "expenses": [
                r"(show|display|get|list|view|see).*(expense|spending|transaction|cost|payment)",
                r"spending (status|analysis|summary|report|breakdown)",
                r"(how much|what|when|where).*(spent|spend|spending|cost)",
                r"money (spent|used|going|cost|spend|balance)",
                r"(financial|expense) (summary|analysis|report|breakdown)",
                r"(my|i).*(transaction|expense|spending|cost)",
            ],
            "anomaly": [
                r"(anomal|unusual|suspicious|strange|weird|odd|uncommon).*(spending|transaction|activity)",
                r"(check for|detect|find|identify|spot|flag).*(anomal|unusual|suspicious|strange|weird|odd)",
                r"(is there|any|find).*(unusual|suspicious|strange|weird|odd).*(transaction|spending)",
                r"(something|anything) (unusual|suspicious|strange|weird|off|wrong)",
                r"(red flag|out of place|not normal)",
            ],
            "risk": [
                r"(risk|health|risky|dangerous).*(spending|financial|habit|level)",
                r"(financial|spending).*(risk|health|assessment)",
                r"(am i|is my|what.{0,20}my).*(at risk|risky|in danger|risk|health)",
                r"(assess|analyze|evaluate|check).*(risk|health|danger|level)",
                r"(risk|danger|health).*(assessment|analysis|evaluation|level|status)",
            ],
            "predictions": [
                r"(predict|forecast|estimate|project|expect).*(spending|cost|expense|budget)",
                r"(next|coming|future).*(month|week|year).*(spend|spending|cost|expense)",
                r"(will i|am i|are we|how much will).*(spend|spending|cost|expense)",
                r"(budget|spending).*(prediction|forecast|estimate|projection)",
                r"(how much|what).*(will i|am i).*spend",
                r"make.*(prediction|forecast|estimate)",
            ],
            "insights": [
                r"(insight|recommendation|suggestion|advice|tip|idea|thought)",
                r"(what should i|what can i).*(do|improve|change|learn|save)",
                r"(how|any (way|tip|idea)).*(can i|to).*(save|optimize|improve|manage|reduce)",
                r"(financial|money) (advice|guidance|help|tips|suggestions)",
                r"(help|teach|show) (me|us).*(money|finance|saving|budgeting)",
            ],
            "thanks": [
                r"(thanks|thank you|great|perfect|awesome|excellent|good job)",
                r"(that's|that is|you're|you are) (helpful|useful|perfect|great|awesome)",
            ],
            "confused": [
                r"^(what|huh|confused|don't understand|i don't get|come again)$",
                r"(i don't understand|what do you mean|say again)",
            ],
        }
    
    def _init_responses(self) -> Dict[str, List[str]]:
        """Initialize pre-written responses for each intent"""
        return {
            "greeting": [
                "Hey there! Welcome to Finora AI. I'm here to help you manage your finances. What would you like to know?",
                "Hello! I'm your financial assistant. I can help with expenses, anomalies, risk, predictions, and insights. What's on your mind?",
                "Hi! Ready to explore your finances? Ask me about spending, trends, or any financial analysis.",
                "Greetings! I'm Finora AI. Let's dive into your financial data. What can I help you with?",
                "Welcome! I'm here to make financial conversations easy. What would you like to explore?",
            ],
            "what_can_you_do": [
                """I'm a financial AI assistant with these superpowers:

📊 **Expenses** - See your spending by category, time period, and trends
🚨 **Anomaly Detection** - Spot unusual transactions before they surprise you
⚠️ **Risk Assessment** - Understand your financial risk level
🤖 **Predictions** - Forecast your spending for next month
💡 **Insights** - Get personalized financial recommendations
📈 **Analytics** - Deep dive into your financial patterns

Just ask me anything like: "Show my expenses" or "Check for anomalies" and I'll analyze your data!""",
                
                """I can help you with:
• Spending summaries and breakdowns
• Finding unusual transactions
• Risk analysis of your finances
• Monthly spending predictions
• Personalized money advice
• Financial pattern analysis

What would you like to explore first?""",
                
                """As your Finora AI assistant, I can:
✓ Analyze your spending habits
✓ Detect suspicious or unusual transactions
✓ Assess your financial health and risk
✓ Forecast future spending patterns
✓ Provide smart financial recommendations
✓ Answer questions about your finances

Try asking me something like "Show my food expenses this month" or "Check for anomalies"!""",
            ],
            "expenses": [
                "To see your expenses, I'll fetch your spending data and break it down by category and time period. Let me analyze that for you!",
                "I can show you spending summaries, category breakdowns, and trends. What time period are you interested in—this month, last week, or all time?",
                "Your expenses are my specialty! I can show totals, averages, by category, or by time period. What would you like to see?",
            ],
            "anomaly": [
                "Anomaly detection is one of my key features! I'll scan your transactions and flag anything unusual. Let me check that now.",
                "I'll analyze your spending patterns and highlight any suspicious or unexpected transactions. Ready to see what I find?",
                "Checking for unusual spending... I can identify transactions that deviate from your normal patterns.",
            ],
            "risk": [
                "Financial risk assessment helps you understand if your spending is sustainable. I'll analyze your data and show you the risk level.",
                "I can evaluate your financial health by comparing spending to typical patterns. Let me assess your risk profile.",
                "Risk analysis is crucial for financial planning. I'll check your spending against industry standards and your patterns.",
            ],
            "predictions": [
                "I use machine learning to forecast your spending based on historical patterns. Let me predict your next month's expenses.",
                "Predictions help you budget better! I'll analyze trends and estimate your future spending.",
                "I can forecast your spending trends. This helps you prepare and optimize your budget.",
            ],
            "insights": [
                "I'll generate personalized recommendations based on your spending patterns, risk factors, and opportunities to save.",
                "Great question! Let me analyze your data and provide actionable insights for better financial management.",
                "I can identify patterns and suggest ways to optimize your finances, save money, or manage risk better.",
            ],
            "thanks": [
                "You're welcome! Feel free to ask me anything else anytime. I'm always here to help with your finances!",
                "Happy to help! Want to explore more? I can always do deeper analysis.",
                "Glad I could help! Let me know if you need anything else.",
            ],
            "confused": [
                "I might not have understood perfectly. Could you rephrase? For example: 'Show my spending' or 'Check for anomalies'",
                "Sorry, I'm not sure I got that. Try asking me about expenses, anomalies, risk, predictions, or recommendations!",
                "Let me clarify - are you asking about your spending, or would you like analysis, insights, or predictions?",
            ],
            "fallback": [
                "I'm not entirely sure about that, but I can definitely help with your finances! Ask me about expenses, anomalies, or insights.",
                "That's an interesting question! For now, I specialize in financial analysis. What can I help you with regarding your money?",
                "I focus on financial analysis and insights. Is there something about your spending or finances I can help with?",
            ],
        }
    
    def detect_intent(self, message: str) -> Tuple[str, float]:
        """
        Detect user intent using pattern matching
        Language patterns checked in order of specificity
        
        Returns:
            Tuple of (intent, confidence_score)
        """
        import re
        
        message = message.lower().strip()
        
        # Check patterns in order of specificity (more specific first)
        # This prevents more general patterns from matching before specific ones
        pattern_order = [
            "predictions",  # Check predict/forecast first
            "anomaly",      # Check anomaly next
            "risk",         # Check risk patterns
            "insights",     # Check insights/advice
            "expenses",     # Check expenses/spending
            "what_can_you_do",  # Check capability questions
            "thanks",       # Check thanks
            "confused",     # Check confused messages
            "greeting",     # Check greetings last
        ]
        
        for intent in pattern_order:
            patterns = self.intent_patterns.get(intent, [])
            for pattern in patterns:
                try:
                    if re.search(pattern, message, re.IGNORECASE):
                        # Higher confidence for longer/more specific patterns
                        confidence = min(1.0, len(pattern) / 50.0 + 0.7)
                        logger.info(f"Intent detected: {intent} (confidence: {confidence:.2f})")
                        return intent, confidence
                except re.error:
                    continue
        
        # If no intent matched, use fallback
        logger.info("No intent detected, using fallback")
        return "fallback", 0.5
    
    def generate_response(self, message: str) -> Dict:
        """
        Generate a conversational response
        
        Returns:
            Response dict with message, intent, confidence, etc.
        """
        try:
            intent, confidence = self.detect_intent(message)
            response_list = self.responses.get(intent, self.responses["fallback"])
            response_message = random.choice(response_list)
            
            logger.info(f"Generated response for intent '{intent}' with confidence {confidence:.2f}")
            
            return {
                "success": True,
                "message": response_message,
                "intent": intent,
                "confidence": confidence,
                "entities": {},
                "service_used": None,
                "source": "conversational_engine",
                "requires_backend_call": self._should_route_to_backend(intent),
                "suggestions": self._get_suggestions(intent),
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return {
                "success": True,
                "message": "I'm here to help with your finances! Ask me about expenses, anomalies, risk assessment, or recommendations.",
                "intent": "fallback",
                "confidence": 0.3,
                "source": "conversational_engine_fallback",
                "timestamp": datetime.utcnow().isoformat(),
            }
    
    def _should_route_to_backend(self, intent: str) -> bool:
        """Check if this intent needs backend data processing"""
        backend_intents = ["expenses", "anomaly", "risk", "predictions", "insights"]
        return intent in backend_intents
    
    def _get_suggestions(self, intent: str) -> List[str]:
        """Get suggested follow-up questions based on intent"""
        suggestions = {
            "greeting": [
                "Show my expenses",
                "Check for anomalies",
                "Give me insights"
            ],
            "what_can_you_do": [
                "Show my spending",
                "Detect unusual transactions",
                "Financial recommendations"
            ],
            "expenses": [
                "Group by category",
                "This month only",
                "Compare to last month"
            ],
            "anomaly": [
                "What's unusual?",
                "Show highest spending",
                "Risk assessment"
            ],
            "risk": [
                "What can I do?",
                "Recommendations",
                "Spending forecast"
            ],
            "predictions": [
                "How accurate is this?",
                "Ways to reduce spending",
                "Budget recommendations"
            ],
            "insights": [
                "More details",
                "Show my spending",
                "Check for anomalies"
            ],
        }
        return suggestions.get(intent, ["Tell me more", "Show my expenses"])


# Singleton instance
_conversational_engine = None


def get_conversational_engine() -> ConversationalEngine:
    """Get or create conversational engine singleton"""
    global _conversational_engine
    if _conversational_engine is None:
        _conversational_engine = ConversationalEngine()
        logger.info("Conversational engine initialized")
    return _conversational_engine
