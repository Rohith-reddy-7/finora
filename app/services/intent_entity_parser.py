"""
Enhanced Intent & Entity Parser v2
Structured parsing with intelligent inference.
Returns intent, period, category, amount, merchant.
"""

import re
from typing import Dict, Optional, List
from datetime import datetime, date, timedelta
from dataclasses import dataclass


@dataclass
class ParsedQuery:
    """Structured output from parser"""
    intent: str  # "spending", "budget", "trend", "affordability", etc.
    period: Optional[Dict] = None  # {"start": date, "end": date, "name": "today"}
    category: Optional[str] = None
    amount: Optional[float] = None
    merchant: Optional[str] = None
    confidence: float = 0.5  # Overall confidence
    needs_clarification: bool = False
    clarification_needed_for: Optional[str] = None  # Which parameter needs clarification
    
    def to_dict(self) -> Dict:
        period_dict = None
        if self.period:
            period_dict = {
                "start": self.period["start"].isoformat() if isinstance(self.period["start"], date) else self.period["start"],
                "end": self.period["end"].isoformat() if isinstance(self.period["end"], date) else self.period["end"],
                "name": self.period.get("name", ""),
            }
        
        return {
            "intent": self.intent,
            "period": period_dict,
            "category": self.category,
            "amount": self.amount,
            "merchant": self.merchant,
            "confidence": self.confidence,
            "needs_clarification": self.needs_clarification,
            "clarification_needed_for": self.clarification_needed_for,
        }


class IntentEntityParser:
    """
    Parse user queries into structured intent + entities.
    Intelligent defaults and inference.
    """

    def __init__(self):
        # Intent patterns
        self.spending_indicators = ["spending", "spent", "spend", "expense", "cost", "how much", "show", "tell"]
        self.budget_indicators = ["budget", "remaining", "left", "status", "limit"]
        self.trend_indicators = ["trend", "compare", "vs", "versus", "than", "change", "difference"]
        self.affordability_indicators = ["afford", "can i", "can i buy", "expensive", "price", "too much"]
        self.category_keywords = [
            "food", "dining", "transport", "travel", "entertainment", "utilities", "health",
            "shopping", "education", "finance", "insurance", "personal", "groceries", "rent",
            "fuel", "subscriptions", "transfer", "uncategorized"
        ]
        
        # Time period patterns
        self.period_patterns = {
            "today": {
                "regex": r"\btoday\b",
                "period_fn": lambda: {"start": date.today(), "end": date.today(), "name": "today"}
            },
            "yesterday": {
                "regex": r"\byesterday\b",
                "period_fn": lambda: {
                    "start": date.today() - timedelta(days=1),
                    "end": date.today() - timedelta(days=1),
                    "name": "yesterday"
                }
            },
            "this_week": {
                "regex": r"\bthis\s+week\b",
                "period_fn": self._get_this_week
            },
            "last_week": {
                "regex": r"\blast\s+week\b",
                "period_fn": self._get_last_week
            },
            "this_month": {
                "regex": r"\bthis\s+month\b",
                "period_fn": self._get_this_month
            },
            "last_month": {
                "regex": r"\blast\s+month\b",
                "period_fn": self._get_last_month
            },
            "past_7_days": {
                "regex": r"\bpast\s+7\s+days?\b|\blast\s+7\s+days?\b",
                "period_fn": lambda: {
                    "start": date.today() - timedelta(days=7),
                    "end": date.today(),
                    "name": "past 7 days"
                }
            },
            "past_30_days": {
                "regex": r"\bpast\s+30\s+days?\b|\blast\s+30\s+days?\b",
                "period_fn": lambda: {
                    "start": date.today() - timedelta(days=30),
                    "end": date.today(),
                    "name": "past 30 days"
                }
            },
        }

    @staticmethod
    def _get_this_week():
        today = date.today()
        start = today - timedelta(days=today.weekday())
        return {"start": start, "end": today, "name": "this week"}

    @staticmethod
    def _get_last_week():
        today = date.today()
        end = today - timedelta(days=today.weekday() + 1)
        start = end - timedelta(days=6)
        return {"start": start, "end": end, "name": "last week"}

    @staticmethod
    def _get_this_month():
        today = date.today()
        start = today.replace(day=1)
        return {"start": start, "end": today, "name": "this month"}

    @staticmethod
    def _get_last_month():
        today = date.today()
        first_of_this = today.replace(day=1)
        last_of_last = first_of_this - timedelta(days=1)
        first_of_last = last_of_last.replace(day=1)
        return {"start": first_of_last, "end": last_of_last, "name": "last month"}

    def parse(self, text: str) -> ParsedQuery:
        """
        Parse user query into structured intent + entities.
        Uses intelligent inference for missing parameters.
        """
        text_lower = text.lower().strip()
        
        # Extract intent
        intent = self._detect_intent(text_lower)
        confidence = self._calculate_intent_confidence(text_lower, intent)
        
        # Extract parameters
        period = self._extract_period(text_lower)
        category = self._extract_category(text_lower)
        amount = self._extract_amount(text_lower)
        merchant = self._extract_merchant(text_lower)
        
        # Determine if clarification is needed
        needs_clarification = False
        clarification_for = None
        
        # For spending queries, period is often needed but can be inferred
        if intent in ["spending", "budget", "trend"] and not period:
            # Instead of asking, use default period (this month)
            period = self._get_this_month()
        
        # For affordability, amount is essential
        if intent == "affordability" and not amount:
            needs_clarification = True
            clarification_for = "amount"
        
        return ParsedQuery(
            intent=intent,
            period=period,
            category=category,
            amount=amount,
            merchant=merchant,
            confidence=confidence,
            needs_clarification=needs_clarification,
            clarification_needed_for=clarification_for,
        )

    def _detect_intent(self, text: str) -> str:
        """Detect user intent from text"""
        text_lower = text.lower()
        
        # Check intent keywords
        if any(word in text_lower for word in self.spending_indicators):
            return "spending"
        elif any(word in text_lower for word in self.budget_indicators):
            return "budget"
        elif any(word in text_lower for word in self.trend_indicators):
            return "trend"
        elif any(word in text_lower for word in self.affordability_indicators):
            return "affordability"
        elif "uncategorized" in text_lower:
            return "uncategorized"
        else:
            return "unknown"

    def _calculate_intent_confidence(self, text: str, intent: str) -> float:
        """Calculate confidence of detected intent"""
        # Higher confidence for explicit keywords
        explicit_matches = 0
        
        if intent == "spending" and any(w in text for w in ["how much", "show spending", "expenses"]):
            explicit_matches += 2
        if intent == "budget" and any(w in text for w in ["budget", "remaining"]):
            explicit_matches += 2
        if intent == "trend" and any(w in text for w in ["compare", "vs", "trend"]):
            explicit_matches += 2
        if intent == "affordability" and any(w in text for w in ["afford", "can i buy"]):
            explicit_matches += 2
        
        return min(1.0, 0.5 + (explicit_matches * 0.25))

    def _extract_period(self, text: str) -> Optional[Dict]:
        """Extract time period from text"""
        for period_name, pattern_info in self.period_patterns.items():
            if re.search(pattern_info["regex"], text, re.IGNORECASE):
                return pattern_info["period_fn"]()
        
        # Try to extract date (dd/mm/yyyy, mm/dd/yyyy, etc)
        date_patterns = [
            (r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', 'dmy'),
            (r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})', 'ymd'),
        ]
        
        for pattern, date_format in date_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    if date_format == 'dmy':
                        day, month, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
                        parsed_date = date(year, month, day)
                    else:
                        year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))
                        parsed_date = date(year, month, day)
                    
                    return {
                        "start": parsed_date,
                        "end": parsed_date,
                        "name": parsed_date.strftime("%d %b %Y")
                    }
                except ValueError:
                    continue
        
        return None

    def _extract_amount(self, text: str) -> Optional[float]:
        """Extract monetary amount from text"""
        # Look for ₹ symbol or number patterns
        patterns = [
            r'₹\s*(\d+(?:[.,]\d{2})?(?:\s*[kK])?)',  # ₹5000 or ₹5k
            r'\b(\d+(?:[.,]\d{2})?)\s*(?:rupees?|rs\.?)',  # 5000 rupees
            r'\b(\d+)\s*(?:k|K)\b',  # 5k
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                amount_str = match.group(1).replace(',', '').replace(' ', '')
                
                if amount_str.lower().endswith('k'):
                    return float(amount_str[:-1]) * 1000
                else:
                    return float(amount_str)
        
        return None

    def _extract_category(self, text: str) -> Optional[str]:
        """Extract expense category from text"""
        text_lower = text.lower()
        
        for keyword in self.category_keywords:
            if keyword in text_lower:
                # Map to proper category name
                category_map = {
                    "food": "Food & Dining",
                    "dining": "Food & Dining",
                    "transport": "Transport",
                    "travel": "Transport",
                    "entertainment": "Entertainment",
                    "utilities": "Utilities",
                    "health": "Health & Medical",
                    "shopping": "Shopping",
                    "education": "Education",
                    "finance": "Finance & Insurance",
                    "insurance": "Finance & Insurance",
                    "personal": "Personal Care",
                    "groceries": "Groceries",
                    "rent": "Rent",
                    "fuel": "Fuel",
                    "subscriptions": "Subscriptions",
                    "transfer": "Transfer",
                    "uncategorized": "Uncategorized",
                }
                return category_map.get(keyword, keyword.title())
        
        return None

    def _extract_merchant(self, text: str) -> Optional[str]:
        """Extract merchant/business name from text"""
        # This is complex - for now just look for quoted strings or known merchants
        quoted = re.search(r'"([^"]+)"', text)
        if quoted:
            return quoted.group(1)
        
        return None

