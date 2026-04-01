"""
Intent Engine - Semantic Intent Detection
Production-grade semantic analysis without ML libraries.
Detects user financial intent from natural language.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import re
from collections import defaultdict


class FinancialIntent(str, Enum):
    """Core financial intents the system understands"""
    # Status queries
    FINANCIAL_STATUS = "financial_status"  # "how am I doing?"
    SPENDING_SUMMARY = "spending_summary"  # "where did my money go?"
    
    # Risk analysis
    OVERSPENDING_CHECK = "overspending_check"  # "am I overspending?"
    BUDGET_STATUS = "budget_status"  # "am I over budget?"
    ANOMALY_EXPLANATION = "anomaly_explanation"  # "why is this high?"
    
    # Predictions
    FORECAST_REQUEST = "forecast_request"  # "will I run out?"
    TREND_ANALYSIS = "trend_analysis"  # "how is my spending trending?"
    
    # Category focus
    CATEGORY_BREAKDOWN = "category_breakdown"  # "breakdown by category"
    CATEGORY_ANALYSIS = "category_analysis"  # "focus on one category"
    
    # Risk focus
    RISK_ANALYSIS = "risk_analysis"  # "what are my risks?"
    OPTIMIZATION = "optimization"  # "how can I save?"
    
    # Clarification
    CLARIFICATION = "clarification"  # user asking clarifying question


@dataclass
class IntentMatch:
    """Result of intent detection"""
    intent: FinancialIntent
    confidence: float  # 0-1
    reasoning: str  # Why we think this is the intent
    entities: Dict = None  # Extracted entities (category, period, etc)
    
    def __post_init__(self):
        if self.entities is None:
            self.entities = {}


class IntentEngine:
    """
    Semantic intent detection engine.
    Analyzes user queries to understand financial intent.
    Uses semantic similarity, contextual analysis, and pattern matching.
    """

    def __init__(self):
        """Initialize intent detection patterns and semantic vectors"""
        
        # Intent semantic signatures - groups of related words/concepts
        self.intent_signatures: Dict[FinancialIntent, Dict] = {
            FinancialIntent.FINANCIAL_STATUS: {
                "keywords": ["status", "how", "doing", "position", "state", "overall", "standing", "snapshot", "health"],
                "patterns": [
                    r"(?:what.*?)?(?:is|are)\s+(?:my\s+)?(?:financial\s+)?(?:status|health|position|doing)",
                    r"how\s+(?:am\s+)?i\s+(?:doing|standing|positioned)",
                    r"(?:overall|general|my)\s+(?:financial\s+)?(?:status|snapshot|health)",
                    r"what.*?my\s+(?:finances|financial|situation)",
                    r"spending\s+status",
                ],
                "weight": 1.0,
                "requires_external_metrics": True,
            },
            
            FinancialIntent.SPENDING_SUMMARY: {
                "keywords": ["spending", "spent", "money", "where", "went", "expenses", "breakdown", "total", "how much", "much"],
                "patterns": [
                    r"where\s+(?:did|has)\s+my?\s+money\s+(?:go|went)",
                    r"show.*?spending",
                    r"(?:total|total\s+)?spending.*?(?:this|last|month)",
                    r"expense\s+(?:breakdown|details)",
                    r"how\s+(?:much|many).*?(?:spent|spending)",
                    r"breakdown\s+(?:by|of).*?(?:spending|expenses|category)",
                    r"(?:what|where).*?(?:money|spending)",
                ],
                "weight": 0.95,
                "requires_external_metrics": True,
            },
            
            FinancialIntent.OVERSPENDING_CHECK: {
                "keywords": ["overspend", "spending", "too much", "excessive", "control", "excessive"],
                "patterns": [
                    r"(?:am\s+)?i\s+(?:overspending|spending\s+too\s+much)",
                    r"(?:is\s+)?my\s+spending.*?(?:high|excessive|out\s+of\s+control)",
                    r"spending\s+(?:control|check)",
                ],
                "weight": 0.90,
                "requires_external_metrics": True,
            },
            
            FinancialIntent.BUDGET_STATUS: {
                "keywords": ["budget", "limit", "over", "remaining", "left", "exceeded"],
                "patterns": [
                    r"(?:am\s+)?i\s+over\s+budget",
                    r"budget\s+(?:status|check)",
                    r"how\s+much\s+(?:left|remaining).*?budget",
                ],
                "weight": 0.85,
                "requires_external_metrics": True,
            },
            
            FinancialIntent.ANOMALY_EXPLANATION: {
                "keywords": ["why", "high", "unusual", "spike", "increased", "strange", "normal"],
                "patterns": [
                    r"why\s+(?:is|are|was|were).*?(?:high|low|spike)",
                    r"(?:is\s+)?.*?unusual.*?\?",
                    r"what\s+(?:caused|caused).*?spike",
                ],
                "weight": 0.88,
                "requires_external_metrics": True,
            },
            
            FinancialIntent.FORECAST_REQUEST: {
                "keywords": ["forecast", "predict", "will", "future", "end", "month", "run out", "last"],
                "patterns": [
                    r"will\s+i\s+(?:run\s+out|have\s+enough|make\s+it)",
                    r"(?:how\s+)?(?:long|many\s+days).*?(?:last|will\s+i\s+survive)",
                    r"forecast.*?(?:spending|balance)",
                ],
                "weight": 0.82,
                "requires_external_metrics": True,
            },
            
            FinancialIntent.TREND_ANALYSIS: {
                "keywords": ["trend", "pattern", "increase", "decrease", "compared", "vs", "last", "trending", "going"],
                "patterns": [
                    r"(?:what\s+)?(?:is|am|are).*?(?:trend|trending)",
                    r"(?:compare|compared).*?(?:last|previous|month|week)",
                    r"how.*?(?:spending|pattern).*?(?:changed|trending|going)",
                    r"spending\s+trend",
                ],
                "weight": 0.86,
                "requires_external_metrics": True,
            },
            
            FinancialIntent.CATEGORY_BREAKDOWN: {
                "keywords": ["category", "categories", "breakdown", "by", "each", "food", "transport"],
                "patterns": [
                    r"breakdown.*?(?:by\s+)?(?:category|categories)",
                    r"(?:spending\s+)?by\s+(?:category|categories)",
                    r"each\s+(?:category|spending\s+area)",
                ],
                "weight": 0.88,
                "requires_external_metrics": True,
            },
            
            FinancialIntent.CATEGORY_ANALYSIS: {
                "keywords": ["food", "transport", "entertainment", "shopping", "focus", "on", "category"],
                "patterns": [
                    r"(?:tell|show).*?(?:food|transport|entertainment|shopping)",
                    r"(?:analyze|focus\s+on).*?(?:food|transport|entertainment)"
                ],
                "weight": 0.84,
                "requires_external_metrics": True,
            },
            
            FinancialIntent.RISK_ANALYSIS: {
                "keywords": ["risk", "danger", "warning", "alert", "vulnerable", "exposed"],
                "patterns": [
                    r"what\s+(?:are\s+)?my\s+(?:risks|vulnerabilities)",
                    r"(?:am\s+)?i.*?(?:at\s+)?risk",
                    r"financial\s+(?:risks|alerts)",
                ],
                "weight": 0.85,
                "requires_external_metrics": True,
            },
            
            FinancialIntent.OPTIMIZATION: {
                "keywords": ["save", "reduce", "cut", "optimize", "improve", "efficiency", "how"],
                "patterns": [
                    r"how\s+(?:can\s+)?i\s+(?:save|reduce|cut)",
                    r"(?:optimization|efficiency)\s+opportunity",
                    r"where\s+(?:can|should).*?(?:save|reduce)",
                ],
                "weight": 0.87,
                "requires_external_metrics": True,
            },
        }
        
        # Extracted entity types
        self.entity_patterns = {
            "period": [
                (r"\b(?:last\s+)?(month|week|day|year)\b", "period"),
                (r"\b(?:this|last)\s+(month|week)\b", "period"),
            ],
            "category": [
                (r"\b(?:food|transport|entertainment|shopping|utilities|health)\b", "category"),
            ],
        }

    def detect_intent(self, user_message: str, context: Dict = None) -> IntentMatch:
        """
        Detect user intent from natural language.
        Uses semantic similarity, pattern matching, and contextual analysis.
        """
        message_lower = user_message.lower().strip()
        
        # === SCORING PHASE ===
        # Score each intent based on multiple factors
        intent_scores: Dict[FinancialIntent, Tuple[float, str]] = {}
        
        for intent, signature in self.intent_signatures.items():
            score = 0.0
            reasoning_parts = []
            
            # === PATTERN MATCHING (highest weight) ===
            pattern_matched = False
            for pattern in signature.get("patterns", []):
                if re.search(pattern, message_lower, re.IGNORECASE):
                    score += 0.50  # INCREASED: Explicit pattern match is most reliable
                    reasoning_parts.append(f"matched pattern")
                    pattern_matched = True
                    break
            
            # === KEYWORD RELEVANCE (semantic similarity) ===
            # More lenient keyword matching
            message_words = set(re.findall(r'\b\w+\b', message_lower))
            intent_keywords = set(signature.get("keywords", []))
            
            keyword_overlap = 0
            for keyword in intent_keywords:
                # Check for exact matches or partial matches
                for word in message_words:
                    if keyword in word or word in keyword:
                        keyword_overlap += 1
                        break
            
            max_keywords = len(intent_keywords)
            
            if max_keywords > 0:
                # More generous keyword scoring (even 1 match gives reasonable score)
                keyword_score = min(0.35, (keyword_overlap / max_keywords) * 0.40)
                score += keyword_score
                
                if keyword_overlap > 0:
                    reasoning_parts.append(f"{keyword_overlap} keyword matches")
            
            # === CONTEXTUAL RELEVANCE ===
            # If previous intent was spending, follow-up about reduction implies optimization
            if context:
                previous_intent = context.get("previous_intent")
                if previous_intent == FinancialIntent.SPENDING_SUMMARY and \
                   intent in [FinancialIntent.OPTIMIZATION, FinancialIntent.CATEGORY_ANALYSIS]:
                    score += 0.20
                    reasoning_parts.append("contextual follow-up")
            
            # === BOOST FOR PATTERN MATCHES ===
            # If we found a pattern match, boost confidence significantly
            if pattern_matched:
                score = min(1.0, score * 1.5)  # Boost pattern-matched intents
            
            if score > 0.01:  # Only consider if there's some signal
                intent_scores[intent] = (score, " | ".join(reasoning_parts))
        
        # === SELECTION PHASE ===
        if not intent_scores:
            # If no intent matched, return FINANCIAL_STATUS as default
            return IntentMatch(
                intent=FinancialIntent.FINANCIAL_STATUS,
                confidence=0.3,
                reasoning="no strong match, assuming general financial query"
            )
        
        # Get highest scoring intent
        best_intent, (best_score, reasoning) = max(intent_scores.items(), key=lambda x: x[1][0])
        
        # Normalize confidence to 0-1 range
        confidence = min(1.0, best_score)
        
        # === ENTITY EXTRACTION ===
        entities = self._extract_entities(message_lower)
        
        return IntentMatch(
            intent=best_intent,
            confidence=confidence,
            reasoning=reasoning,
            entities=entities
        )

    def _extract_entities(self, message: str) -> Dict:
        """Extract named entities from message"""
        entities = {}
        
        for entity_type, patterns in self.entity_patterns.items():
            for pattern, label in patterns:
                match = re.search(pattern, message, re.IGNORECASE)
                if match:
                    entities[entity_type] = match.group(1)
                    break
        
        return entities

    def detect_clarification_intent(self, message: str) -> bool:
        """Detect if user is asking a clarifying question"""
        clarification_patterns = [
            r"^(?:what|which|please|can you|how)",
            r"^\?",
            r"do you mean",
            r"more details",
        ]
        
        for pattern in clarification_patterns:
            if re.match(pattern, message.lower().strip()):
                return True
        
        return False

    def understand_conversation_flow(
        self, 
        message_history: List[str], 
        intent_history: List[FinancialIntent]
    ) -> FinancialIntent:
        """
        Understand conversation flow to infer intent from context.
        
        Example:
        - User asks: "How much do I spend?"
        - Assistant asks: "Which category?"
        - User responds: "Food"
        → Intent: category_analysis (not just a category mention)
        """
        
        if len(intent_history) < 2:
            return intent_history[-1] if intent_history else FinancialIntent.FINANCIAL_STATUS
        
        # Look at conversation arc
        prev_intent = intent_history[-2]
        current_intent = intent_history[-1]
        
        # Context-aware refinement
        if prev_intent == FinancialIntent.SPENDING_SUMMARY:
            if current_intent in [FinancialIntent.CATEGORY_BREAKDOWN]:
                return FinancialIntent.CATEGORY_ANALYSIS
        
        return current_intent
