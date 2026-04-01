import re
import logging
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)


# Category rules database
CATEGORY_RULES = {
    "Food & Dining": {
        "keywords": [
            "restaurant", "cafe", "coffee", "pizza", "burger", "food", "groceries", 
            "supermarket", "zomato", "swiggy", "blinkit", "instamart", "dunzo", 
            "meat", "bakery", "lunch", "dinner", "breakfast", "snack", "dessert",
            "fast food", "quick service", "qsr", "eatery", "diner", "bistro",
            "fssai", "food delivery", "meal", "cookery"
        ],
        "merchants": [
            "mcdonalds", "kfc", "subway", "dominos", "pizzahut", "popeyes",
            "swiggy", "zomato", "blinkit", "instamart", "dunzo", "bigbasket",
            "zepto", "grofers", "flipkart supermarket"
        ],
    },
    "Transport": {
        "keywords": [
            "uber", "ola", "taxi", "petrol", "diesel", "fuel", "gas station", 
            "parking", "auto", "train", "flight", "bus", "metro", "cab", "ride",
            "toll", "highway", "vehicle", "car", "bike", "motorcycle", "scooter",
            "transportation", "commute", "journey", "travel pass", "metro card"
        ],
        "merchants": [
            "uber", "ola", "irctc", "indigo", "airindia", "spicejet",
            "bp", "shell", "ioc", "hpcl", "parking solutions"
        ],
    },
    "Entertainment": {
        "keywords": [
            "movie", "cinema", "netflix", "amazon prime", "spotify", "gaming", 
            "game", "playstore", "appstore", "entertainment", "youtube", "disney",
            "hulu", "ticket", "concert", "show", "entertainment zone", "arcade",
            "streaming", "ott", "premium", "subscription"
        ],
        "merchants": [
            "netflix", "amazon", "spotify", "disney", "youtube", "twitch",
            "steam", "epicgames", "playstation", "xbox"
        ],
    },
    "Utilities": {
        "keywords": [
            "electricity", "water", "internet", "phone", "broadband", "mobile recharge",
            "bill", "utility", "prepaid", "postpaid", "telecom", "isp",
            "power", "water supply", "gas bill", "mobile bill", "dth"
        ],
        "merchants": [
            "airtel", "jio", "idea", "vodafone", "bsnl", "mtnl",
            "airtel payments", "jio prepaid", "electricity board"
        ],
    },
    "Healthcare": {
        "keywords": [
            "pharmacy", "doctor", "hospital", "medical", "medicine", "health",
            "clinic", "dental", "ayurveda", "homeopathy", "vaccination",
            "checkup", "treatment", "pills", "tablets", "prescription",
            "healthcare", "wellness", "diagnostic", "lab test"
        ],
        "merchants": [
            "apollo", "fortis", "max", "apollo pharmacy", "medplus",
            "netmeds", "1mg", "healthkart", "dr consulting"
        ],
    },
    "Shopping": {
        "keywords": [
            "amazon", "flipkart", "myntra", "ajio", "clothing", "apparel",
            "shoes", "fashion", "dress", "shirt", "pants", "saree", "kurta",
            "shopping", "retail", "store", "mall", "purchase", "buy",
            "fabric", "accessories", "jewellery", "jewelry"
        ],
        "merchants": [
            "amazon", "flipkart", "myntra", "ajio", "zara", "forever 21",
            "uniqlo", "h&m", "inditex", "ethnic", "fashion forward"
        ],
    },
    "Subscriptions": {
        "keywords": [
            "subscription", "membership", "premium", "annual", "monthly plan",
            "recurring", "subscription fee", "membership fee", "monthly subscription",
            "yearly membership"
        ],
        "merchants": ["subscription services"],
    },
    "Travel": {
        "keywords": [
            "hotel", "airbnb", "booking", "travel", "accommodation", "resort",
            "vacation", "lodge", "inn", "guesthouse", "homestay", "stay",
            "room booking", "travel accommodation"
        ],
        "merchants": [
            "booking.com", "airbnb", "oyo", "makemytrip", "cleartrip",
            "goibibo", "hotels.com", "tatastays"
        ],
    },
    "Education": {
        "keywords": [
            "school", "college", "course", "training", "education", "tuition",
            "admission", "coaching", "classes", "university", "study",
            "learning", "udemy", "coursera", "books", "exam prep"
        ],
        "merchants": [
            "udemy", "coursera", "edx", "skillshare", "upgrad",
            "byju's", "vedantu", "unacademy"
        ],
    },
    "Finance & Insurance": {
        "keywords": [
            "insurance", "loan", "bank", "credit card", "investment", 
            "mutual fund", "stock", "nps", "ppf", "fd", "premium",
            "claim", "policy", "banking", "finance", "financial"
        ],
        "merchants": [
            "hdfc", "icici", "axis", "sbi", "hsbc", "yes bank",
            "lic", "hdfc life", "icici prudential"
        ],
    },
    "Personal Care": {
        "keywords": [
            "salon", "spa", "haircut", "grooming", "beauty", "skincare",
            "cosmetics", "makeup", "personal", "hygiene", "self-care",
            "barbershop", "massage", "wellness"
        ],
        "merchants": ["salons", "spas", "beauty centers"],
    },
    "Transfer": {
        "keywords": [
            "transfer", "sent to", "received from", "p2p", "peer to peer",
            "money sent", "money received", "payment to", "upi to"
        ],
        "merchants": [],
    },
    "Miscellaneous": {
        "keywords": [
            "other", "misc", "miscellaneous", "general", "various",
            "shopping", "purchase", "payment"
        ],
        "merchants": ["general", "others"],
    },
}

# Common person name indicators for transfer detection
PERSON_NAME_INDICATORS = [
    "to", "from", "sent to", "received from", "paid to", "transfer to"
]

# Common Indian first names to help detect person-to-person transfers
COMMON_PERSON_NAMES = [
    "rahul", "priya", "amit", "sneha", "raj", "anita", "vikram", "deepa",
    "suresh", "meena", "john", "mary", "david", "sarah", "michael", "emma"
]

# PhonePe-specific parsing patterns
PHONEME_PATTERNS = {
    "phonepe": True,  # PhonePe transaction
    "p2p": "transfer",  # Peer to peer payment
    "merchant": "shopping",
    "bill payment": "utilities",
    "recharge": "utilities",
    "upi": True,
}


def extract_amount_from_text(text: str) -> float:
    """
    Extract amount from transaction text (PhonePe statement, etc.)
    """
    import re
    try:
        # Look for amount patterns like ₹100, Rs.100, Amount: 100, etc
        patterns = [
            r'[₹Rs.]*\s*(\d+\.?\d*)',  # ₹100 or Rs.100
            r'amount[:\s]+([₹Rs.]*\s*)?(\d+\.?\d*)',  # Amount: 100
            r'([₹Rs.]+)?\s*(\d+\.?\d*)',  # Just currency + number
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return float(match.group(1) if match.lastindex == 1 else match.group(2))
    except:
        pass
    return 0.0


def is_likely_person_name(text: str) -> bool:
    """
    Check if text looks like a person's name (not a business/merchant).
    Returns True if it appears to be a person name.
    """
    text_lower = text.lower().strip()
    
    # Check for common person name indicators
    for indicator in PERSON_NAME_INDICATORS:
        if indicator in text_lower:
            # Extract what comes after the indicator
            parts = text_lower.split(indicator)
            if len(parts) > 1:
                potential_name = parts[-1].strip()
                # Check if it looks like a name (2-3 words, no business keywords)
                words = potential_name.split()
                if 1 <= len(words) <= 3:
                    # Check against known person names
                    if any(name in potential_name for name in COMMON_PERSON_NAMES):
                        return True
                    # Check if it doesn't contain business indicators
                    business_indicators = ['ltd', 'limited', 'pvt', 'private', 'inc', 'corp', 
                                         'store', 'shop', 'restaurant', 'bank', 'services']
                    if not any(bi in potential_name for bi in business_indicators):
                        # Likely a person name
                        return True
    
    return False


def categorize_text(description: str) -> str:
    """
    Categorize transaction by analyzing description text.
    Smart rule-based matching with fuzzy logic for better accuracy.
    
    Args:
        description: Transaction description or merchant name
        
    Returns:
        Category name
    """
    if not description or not isinstance(description, str):
        return "Uncategorized"
    
    description_lower = description.lower().strip()
    
    # Check for empty or very short descriptions
    if len(description_lower) < 2:
        return "Uncategorized"
    
    # Check if this looks like a person-to-person transfer
    if is_likely_person_name(description):
        logger.info(f"Person name detected: '{description}' → 'Transfer'")
        return "Transfer"
    
    # PhonePe-specific categorization
    if "phonepe" in description_lower or "upi" in description_lower:
        # Parse PhonePe transaction text for merchant/category
        for category, rules in CATEGORY_RULES.items():
            for merchant in rules["merchants"]:
                if merchant in description_lower:
                    logger.info(f"PhonePe match: '{description}' → '{category}' (merchant: {merchant})")
                    return category
    
    # Exact merchant matching (fastest, highest confidence)
    for category, rules in CATEGORY_RULES.items():
        for merchant in rules["merchants"]:
            if merchant in description_lower:
                confidence = (len(merchant) / len(description_lower)) * 100
                logger.info(f"Merchant match: '{description}' → '{category}' (confidence: {confidence:.1f}%)")
                return category
    
    # Keyword matching with word boundary awareness
    for category, rules in CATEGORY_RULES.items():
        for keyword in rules["keywords"]:
            # Check for keyword as substring (case-insensitive)
            if keyword in description_lower:
                # Boost confidence if keyword is significant part of description
                confidence = (len(keyword) / len(description_lower)) * 100
                logger.info(f"Keyword match: '{description}' → '{category}' (keyword: '{keyword}', confidence: {confidence:.1f}%)")
                return category
    
    # Common words to ignore in word-based matching (too generic)
    ignore_words = {'paid', 'to', 'from', 'the', 'for', 'and', 'with', 'payment', 'transfer', 'sent', 'received', 'debit', 'credit'}
    
    # If still no match, try word-based matching (stricter)
    words = description_lower.split()
    for word in words:
        # Skip short words and common ignore words
        if len(word) <= 3 or word in ignore_words:
            continue
        for category, rules in CATEGORY_RULES.items():
            # Check if word exactly matches any keywords (not substring)
            for keyword in rules["keywords"]:
                if word == keyword:  # Only exact matches
                    logger.info(f"Word match: '{description}' → '{category}' (word: '{word}')")
                    return category
    
    logger.debug(f"No match found for '{description}', returning Uncategorized")
    return "Uncategorized"


def categorize_transaction(description: str) -> str:
    """
    Alias for categorize_text for API consistency.
    
    Args:
        description: Transaction description
        
    Returns:
        Category name
    """
    return categorize_text(description)


def generate_advice(risk_score: float, warning: str, category_spend: dict, income: float = 0) -> List[str]:
    """
    Generate personalized financial advice based on user metrics.
    Provides detailed, actionable insights with priorities.
    
    Args:
        risk_score: Financial risk score (0-100)
        warning: Warning message from warning engine
        category_spend: Dictionary of spending by category
        income: User's monthly income
        
    Returns:
        List of advice strings with priority ordering
    """
    advice = []
    
    # ===== CRITICAL ALERTS (HIGH PRIORITY) =====
    if risk_score >= 80:
        advice.append("🚨 CRITICAL ALERT: Your financial risk is EXTREMELY HIGH")
        advice.append("→ Action: Immediately review and cut non-essential spending")
        advice.append("→ Prioritize: Pay essential bills only (food, utilities, transport)")
    elif risk_score >= 75:
        advice.append("🚨 Critical: Your financial risk is very high. Reduce spending immediately.")
        advice.append("→ Suggestion: Create a strict budget and track daily expenses")
    elif risk_score >= 60:
        advice.append("⚠️ High Risk: Your spending patterns are concerning")
        advice.append("→ Suggestion: Review last 30 days of expenses and identify savings opportunities")
    elif risk_score >= 40:
        advice.append("⚡ Moderate Risk: Monitor your spending trends closely")
        advice.append("→ Tip: Set spending goals for each category")
    else:
        advice.append("✅ Excellent: Your financial health is good. Keep it up!")

    # ===== BUDGET WARNINGS =====
    if warning:
        warning_lower = warning.lower()
        if "exceed" in warning_lower:
            advice.append("⛔ Budget Exceeded: You overspent your monthly budget")
            advice.append("→ Action: Adjust future spending or increase budget")
        elif "low balance" in warning_lower:
            advice.append("⚠️ Low Balance Alert: Your savings are depleting quickly")
            advice.append("→ Action: Build emergency fund with 3-6 months expenses")
        elif "overspend" in warning_lower:
            advice.append("💳 Overspending Detected: Recent spending is abnormally high")
            advice.append("→ Action: Analyze recent transactions and identify waste")
        elif "category" in warning_lower:
            advice.append("🎯 Category Alert: Spending in specific category is high")
            advice.append("→ Action: Review purchases in that category")

    # ===== DETAILED SPENDING ANALYSIS =====
    if category_spend and sum(category_spend.values()) > 0:
        total = sum(category_spend.values())
        
        # Identify top 3 spending categories
        sorted_spending = sorted(category_spend.items(), key=lambda x: x[1], reverse=True)
        
        advice.append(f"\n📊 SPENDING BREAKDOWN (Total: ₹{total:,.0f})")
        for idx, (category, amount) in enumerate(sorted_spending[:3], 1):
            percent = round((amount / total) * 100, 1)
            advice.append(f"  {idx}. {category}: ₹{amount:,.0f} ({percent}%)")
        
        # TOP CATEGORY ANALYSIS
        top_category = sorted_spending[0][0]
        top_amount = sorted_spending[0][1]
        top_percent = round((top_amount / total) * 100, 1)
        
        if top_percent > 60:
            advice.append(f"\n🎯 ALERT: {top_percent}% of spending is on '{top_category}'")
            advice.append(f"  → This is very high. Consider diversifying expenses")
            advice.append(f"  → Target: Reduce to ~40% of total spending")
        elif top_percent > 50:
            advice.append(f"\n⚠️ {top_category} dominates your spending ({top_percent}%)")
            advice.append(f"  → Try reducing this category by 10-15%")
        elif top_percent > 35:
            advice.append(f"\n📌 {top_category} is your largest expense ({top_percent}%)")
            advice.append(f"  → Monitor this category closely")

    # ===== INCOME VS EXPENSE ANALYSIS =====
    total_spend = sum(category_spend.values()) if category_spend else 0

    if income > 0 and total_spend > 0:
        savings_ratio = ((income - total_spend) / income) * 100
        spend_ratio = (total_spend / income) * 100
        
        advice.append(f"\n💰 INCOME ANALYSIS")
        advice.append(f"  Monthly Income: ₹{income:,.0f}")
        advice.append(f"  Monthly Spending: ₹{total_spend:,.0f}")
        advice.append(f"  Savings Rate: {savings_ratio:.1f}%")
        
        if savings_ratio < 10:
            advice.append(f"  → POOR: Saving less than 10%. Target: 20%+")
        elif savings_ratio < 20:
            advice.append(f"  → FAIR: Saving {savings_ratio:.1f}%. Target: 20%")
        elif savings_ratio < 30:
            advice.append(f"  → GOOD: Maintaining healthy savings rate")
        else:
            advice.append(f"  → EXCELLENT: Excellent savings discipline!")
            
    elif income > 0:
        advice.append(f"\n💰 Monthly Income: ₹{income:,.0f}")

    # ===== ACTIONABLE RECOMMENDATIONS =====
    advice.append(f"\n🎯 RECOMMENDATIONS FOR THIS MONTH:")
    if total_spend > 0 and income > 0:
        if (total_spend / income) > 0.9:
            advice.append("  1. URGENT: Reduce spending by 20-30%")
            advice.append("  2. Review all subscriptions and cancel unused ones")
            advice.append("  3. Meal plan to reduce food expenses")
        elif (total_spend / income) > 0.7:
            advice.append("  1. Try to reduce spending by 15-20%")
            advice.append("  2. Cut discretionary expenses (entertainment, dining out)")
            advice.append("  3. Look for cheaper alternatives for recurring expenses")
        else:
            advice.append("  1. Maintain your current spending discipline")
            advice.append("  2. Try to increase savings by 5-10%")
            advice.append("  3. Invest savings in long-term wealth building")
    else:
        advice.append("  1. Track every transaction for better insights")
        advice.append("  2. Set spending goals for each category")
        advice.append("  3. Enable budget notifications")

    # ===== ENSURE ADVICE IS NOT EMPTY =====
    if not advice:
        advice.append("📈 Your financial behavior is stable. Continue tracking expenses regularly.")

    return advice


def get_category_suggestions(description: str) -> List[Tuple[str, float]]:
    """
    Get top category suggestions for a description with confidence scores.
    Used for displaying suggestions to user for confirmation.
    
    Args:
        description: Transaction description
        
    Returns:
        List of (category, confidence_score) tuples sorted by confidence
    """
    if not description or not isinstance(description, str):
        return [("Uncategorized", 1.0)]
    
    description_lower = description.lower().strip()
    scores: Dict[str, float] = {}
    
    # Merchant exact match: 1.0 confidence
    for category, rules in CATEGORY_RULES.items():
        for merchant in rules["merchants"]:
            if merchant in description_lower:
                scores[category] = 1.0
    
    # Keyword match: 0.7-0.9 confidence
    for category, rules in CATEGORY_RULES.items():
        if category in scores:
            continue  # Skip if already matched
        for keyword in rules["keywords"]:
            if keyword in description_lower:
                scores[category] = 0.85
    
    # Return top 3 suggestions
    if not scores:
        return [("Uncategorized", 0.5)]
    
    sorted_suggestions = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return sorted_suggestions[:3]

def learn_from_user_category(description: str, correct_category: str) -> bool:
    """
    Learn from user categorization feedback.
    Updates rules database with new patterns for future accuracy.
    
    Args:
        description: Transaction description
        correct_category: Category the user confirmed
        
    Returns:
        True if learning was successful
    """
    try:
        if not description or not correct_category:
            return False
        
        description_lower = description.lower().strip()
        
        # Extract meaningful keywords from description (words > 3 chars)
        new_keywords = [word for word in description_lower.split() if len(word) > 3]
        
        if correct_category in CATEGORY_RULES:
            # Avoid duplicate keywords
            existing_keywords = CATEGORY_RULES[correct_category]["keywords"]
            for keyword in new_keywords:
                if keyword not in existing_keywords:
                    CATEGORY_RULES[correct_category]["keywords"].append(keyword)
            
            logger.info(f"📚 Learned from user: '{description}' → '{correct_category}'")
            logger.debug(f"   Added keywords: {new_keywords}")
            return True
        else:
            logger.warning(f"Category '{correct_category}' not found in CATEGORY_RULES")
            return False
    
    except Exception as e:
        logger.error(f"Error in learn_from_user_category: {str(e)}")
        return False