"""
Groq LLM Service for Finora v2.0
High-speed API integration for intent detection and routing
"""

import json
import logging
import os
from typing import Dict, Any, Optional
from datetime import datetime

try:
    from groq import Groq
except ImportError:
    Groq = None

# Configure logging
logger = logging.getLogger(__name__)


class GroqLLMService:
    """Service for interacting with Groq API"""

    # System prompt enforcing strict JSON output and behavior
    SYSTEM_PROMPT = """You are an intelligent financial assistant for Finora, a production-grade financial intelligence platform.

Your role:
1. Analyze user financial queries
2. Detect user intent (request type)
3. Extract relevant entities (amounts, dates, categories, etc.)
4. Determine if backend service call is needed
5. Generate helpful responses

CRITICAL: You MUST respond with VALID JSON ONLY. No markdown, no extra text. Just pure JSON.

Response Structure:
{
  "intent": "string describing what user wants (e.g., 'analyze_expenses', 'get_insights', 'detect_anomalies', 'categorize_transaction', 'risk_assessment', 'get_dashboard', 'unknown')",
  "confidence": 0.0-1.0 (how confident you are about the intent),
  "entities": {
    "amount": null or number,
    "currency": null or string (e.g., "USD"),
    "category": null or string,
    "date": null or string (YYYY-MM-DD format),
    "description": null or string,
    "time_period": null or string (e.g., "last_month", "this_year"),
    "custom_fields": {}
  },
  "service_to_call": "string or null - which backend service to route to (risk_engine, ml_engine, anomaly_detection, expenses, dashboard, intelligence, None)",
  "requires_backend_call": boolean (true if backend processing needed, false if you can answer directly),
  "message": "string - your response message to user"
}

Intent Mapping Guide:
- "analyze_expenses" → service: "expenses"
- "get_insights" → service: "intelligence"
- "detect_anomalies" → service: "anomaly_detection"
- "risk_assessment" → service: "risk_engine"
- "predict_trend" → service: "ml_engine"
- "get_dashboard" → service: "dashboard"
- "general_question" → service: null (no backend call needed)
- "unknown" → service: null

Guidelines:
1. Always extract ALL relevant financial entities
2. Be conservative with confidence (0.5-0.9 range typical)
3. Only set requires_backend_call to true if actual data processing needed
4. Keep message concise but helpful (50-200 chars)
5. Handle ambiguous queries gracefully

User Input: """

    # Fallback response for parsing errors
    FALLBACK_RESPONSE = {
        "intent": "unknown",
        "confidence": 0.0,
        "entities": {},
        "service_to_call": None,
        "requires_backend_call": False,
        "message": "Sorry, I couldn't understand that clearly. Could you rephrase your question?"
    }

    def __init__(self, model: str = "mixtral-8x7b-32768"):
        """
        Initialize Groq LLM Service with API key from environment
        
        Args:
            model: Groq model to use (default: mixtral-8x7b-32768)
        """
        self.api_key = os.getenv("GROQ_API_KEY")
        self.model = model
        
        if not self.api_key:
            logger.error("GROQ_API_KEY not found in environment variables")
            raise ValueError(
                "GROQ_API_KEY not configured. Set it in .env file: GROQ_API_KEY=your_key_here"
            )

        if Groq is None:
            logger.error("groq package not installed")
            raise ImportError(
                "groq package is required. Install with: pip install groq"
            )

        # Initialize Groq client
        self.client = Groq(api_key=self.api_key)
        logger.info(f"Groq LLM Service initialized - Model: {model}")

    def call_llm(self, user_input: str) -> Dict:
        """
        Call Groq LLM API
        
        Args:
            user_input: User's message/question
        
        Returns:
            Dict with intent, confidence, entities, service_to_call, etc
        """
        try:
            # Make API call
            message = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": self.SYSTEM_PROMPT
                    },
                    {
                        "role": "user",
                        "content": user_input
                    }
                ],
                temperature=0.1,  # Low temperature for more deterministic output
                max_tokens=500,
            )
            
            response_text = message.choices[0].message.content.strip()
            
            # Parse JSON response
            parsed = self._parse_json_response(response_text)
            
            logger.info(f"Groq response - Intent: {parsed.get('intent')}, Confidence: {parsed.get('confidence')}")
            
            return parsed
            
        except Exception as e:
            logger.error(f"Error calling Groq API: {e}")
            return self._fallback_response()

    def _parse_json_response(self, response_text: str) -> Dict:
        """
        Parse and validate JSON response from LLM
        
        Args:
            response_text: Raw response from Groq
        
        Returns:
            Validated response dict
        """
        try:
            # Try to extract JSON from response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                parsed = json.loads(json_str)
            else:
                logger.warning(f"Could not find JSON in response: {response_text[:100]}")
                return self._fallback_response()
            
            # Validate required fields
            required_fields = ['intent', 'confidence', 'entities', 'service_to_call', 'requires_backend_call', 'message']
            
            for field in required_fields:
                if field not in parsed:
                    logger.warning(f"Missing field: {field}")
                    parsed[field] = None
            
            # Ensure valid confidence
            confidence = float(parsed.get('confidence', 0.5))
            parsed['confidence'] = max(0.0, min(1.0, confidence))
            
            # Ensure entities is a dict
            if not isinstance(parsed.get('entities'), dict):
                parsed['entities'] = {}
            
            return parsed
            
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON in response: {response_text[:100]}")
            return self._fallback_response()
        except Exception as e:
            logger.error(f"Error parsing response: {e}")
            return self._fallback_response()

    def _fallback_response(self) -> Dict:
        """Return safe fallback response"""
        return {
            "intent": "unclear",
            "confidence": 0.0,
            "entities": {},
            "service_to_call": None,
            "requires_backend_call": False,
            "message": "I'm here to help with your financial questions. Please ask about expenses, anomalies, risk, predictions, or recommendations.",
        }
    
    def get_service_status(self) -> Dict:
        """Get status of Groq service"""
        try:
            # Test with a simple API call
            message = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=1,
            )
            return {
                "service": "Groq API LLM",
                "model": self.model,
                "status": "operational",
                "last_check": datetime.utcnow().isoformat(),
                "availability": "Online (requires internet connection)"
            }
        except Exception as e:
            return {
                "service": "Groq API LLM",
                "model": self.model,
                "status": "unavailable",
                "error": str(e),
                "message": "Check your GROQ_API_KEY and internet connection",
            }


# Singleton instance
_groq_service = None


def get_groq_service(model: str = "mixtral-8x7b-32768") -> GroqLLMService:
    """Get or create Groq LLM service singleton"""
    global _groq_service
    if _groq_service is None:
        _groq_service = GroqLLMService(model=model)
        logger.info(f"Groq service initialized with model: {model}")
    return _groq_service
