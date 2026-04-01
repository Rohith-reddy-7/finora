"""
Google Gemini LLM Service for Finora v2.0
Handles intent detection, entity extraction, and routing decisions for AI assistant
"""

import json
import logging
import os
from typing import Dict, Any, Optional
from datetime import datetime

try:
    import google.generativeai as genai
except ImportError:
    genai = None

# Configure logging
logger = logging.getLogger(__name__)


class GeminiLLMService:
    """Service for interacting with Google Gemini API"""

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

    def __init__(self):
        """Initialize Gemini LLM Service with API key from environment"""
        self.api_key = os.getenv("GEMINI_API_KEY")
        
        if not self.api_key:
            logger.error("GEMINI_API_KEY not found in environment variables")
            raise ValueError(
                "GEMINI_API_KEY not configured. Set it in .env file: GEMINI_API_KEY=your_key_here"
            )

        if genai is None:
            logger.error("google-generativeai package not installed")
            raise ImportError(
                "google-generativeai package is required. Install with: pip install google-generativeai"
            )

        # Configure Gemini API
        genai.configure(api_key=self.api_key)
        
        # Initialize model
        self.model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            generation_config=genai.types.GenerationConfig(
                temperature=0.2,  # Low temperature for deterministic responses
                max_output_tokens=500,  # Limit output length
                top_p=0.95,
                top_k=40,
            )
        )

        logger.info("Gemini LLM Service initialized successfully")

    def _clean_json_response(self, response_text: str) -> str:
        """
        Clean markdown-wrapped JSON responses from Gemini
        
        Args:
            response_text: Raw response from Gemini API
            
        Returns:
            Cleaned JSON string
        """
        # Remove markdown code blocks if present
        if response_text.startswith("```json"):
            response_text = response_text[7:]  # Remove ```json
        elif response_text.startswith("```"):
            response_text = response_text[3:]  # Remove ```
        
        if response_text.endswith("```"):
            response_text = response_text[:-3]  # Remove trailing ```
        
        # Strip whitespace
        response_text = response_text.strip()
        
        return response_text

    def _validate_response_structure(self, response_dict: Dict[str, Any]) -> bool:
        """
        Validate that response contains all required fields
        
        Args:
            response_dict: Parsed JSON response
            
        Returns:
            True if valid structure, False otherwise
        """
        required_fields = {
            "intent",
            "confidence",
            "entities",
            "service_to_call",
            "requires_backend_call",
            "message"
        }
        
        if not isinstance(response_dict, dict):
            logger.warning("Response is not a dictionary")
            return False
        
        # Check all required fields present
        if not required_fields.issubset(set(response_dict.keys())):
            missing = required_fields - set(response_dict.keys())
            logger.warning(f"Missing required fields: {missing}")
            return False
        
        # Validate field types
        if not isinstance(response_dict.get("intent"), str):
            logger.warning("Intent must be string")
            return False
        
        if not isinstance(response_dict.get("confidence"), (int, float)):
            logger.warning("Confidence must be numeric")
            return False
        
        if not isinstance(response_dict.get("entities"), dict):
            logger.warning("Entities must be dictionary")
            return False
        
        if response_dict.get("service_to_call") not in [
            None, "exceptions", "risk_engine", "ml_engine", "anomaly_detection",
            "expenses", "dashboard", "intelligence"
        ]:
            logger.warning(f"Invalid service: {response_dict.get('service_to_call')}")
            return False
        
        if not isinstance(response_dict.get("requires_backend_call"), bool):
            logger.warning("requires_backend_call must be boolean")
            return False
        
        if not isinstance(response_dict.get("message"), str):
            logger.warning("Message must be string")
            return False
        
        return True

    def call_llm(self, user_input: str) -> Dict[str, Any]:
        """
        Process user input through Gemini LLM
        
        Args:
            user_input: Raw user query
            
        Returns:
            dict with intent, entities, routing info, and response message
            
        Example:
            result = llm_service.call_llm("Show me my expenses last month")
            if result['requires_backend_call']:
                # Route to appropriate service
                pass
            else:
                # Return message directly to user
                return result['message']
        """
        try:
            # Validate input
            if not user_input or not isinstance(user_input, str):
                logger.warning("Invalid user input")
                return self.FALLBACK_RESPONSE.copy()
            
            user_input = user_input.strip()
            if len(user_input) == 0:
                logger.warning("Empty user input after stripping")
                return self.FALLBACK_RESPONSE.copy()

            if len(user_input) > 2000:
                logger.warning("User input exceeds maximum length")
                return self.FALLBACK_RESPONSE.copy()

            # Call Gemini API
            logger.debug(f"Calling Gemini with input: {user_input[:100]}...")
            
            full_prompt = self.SYSTEM_PROMPT + user_input
            response = self.model.generate_content(full_prompt)

            if not response or not response.text:
                logger.error("Empty response from Gemini API")
                return self.FALLBACK_RESPONSE.copy()

            # Clean and parse response
            cleaned_response = self._clean_json_response(response.text)
            logger.debug(f"Cleaned response: {cleaned_response[:200]}...")

            # Parse JSON
            try:
                response_dict = json.loads(cleaned_response)
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON from Gemini: {e}")
                logger.debug(f"Raw response was: {cleaned_response}")
                return self.FALLBACK_RESPONSE.copy()

            # Validate structure
            if not self._validate_response_structure(response_dict):
                logger.warning("Response failed validation, using fallback")
                return self.FALLBACK_RESPONSE.copy()

            # Clamp confidence to valid range
            response_dict["confidence"] = max(0.0, min(1.0, response_dict["confidence"]))

            logger.info(
                f"Successfully processed input - Intent: {response_dict.get('intent')}, "
                f"Confidence: {response_dict.get('confidence'):.2f}, "
                f"Service: {response_dict.get('service_to_call')}"
            )

            return response_dict

        except Exception as e:
            logger.error(f"Unexpected error in call_llm: {type(e).__name__}: {str(e)}")
            return self.FALLBACK_RESPONSE.copy()

    def get_service_status(self) -> Dict[str, str]:
        """
        Get status information about the LLM service
        
        Returns:
            dict with service status details
        """
        return {
            "status": "operational",
            "model": "gemini-1.5-flash",
            "timestamp": datetime.utcnow().isoformat(),
            "temperature": 0.2,
            "max_tokens": 500
        }


# Singleton instance - use this in your services
_llm_service: Optional[GeminiLLMService] = None


def get_llm_service() -> GeminiLLMService:
    """
    Get or create singleton LLM service instance
    
    Returns:
        GeminiLLMService instance
        
    Raises:
        ValueError: If GEMINI_API_KEY not configured
        ImportError: If google-generativeai not installed
    """
    global _llm_service
    
    if _llm_service is None:
        _llm_service = GeminiLLMService()
    
    return _llm_service


# Export public API
__all__ = ["GeminiLLMService", "get_llm_service"]
