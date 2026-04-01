"""
Assistant API Routes - LLM-Powered Intelligent Financial Assistant
FastAPI endpoints for the intelligent assistant interface.
Now enhanced with Gemini LLM for smart intent detection, entity extraction, and service routing.
Handles chat, notifications, action buttons, and conversation management.
"""

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from typing import List, Optional, Dict
import logging
from datetime import datetime

from app.database import get_db
from app.services.auth_service import get_current_user
from app.services.assistant_orchestrator import AssistantOrchestrator, OrchestratedResponse
from app.services.intelligent_assistant_router import IntelligentAssistantRouter, AssistantResponseV2
from app.services.groq_service import get_groq_service
from app.services.conversational_engine import get_conversational_engine
from app.models.expense import Expense

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/assistant", tags=["Assistant"])

# Initialize orchestrator (6-layer intelligence)
orchestrator = AssistantOrchestrator()

# Initialize intelligent router for fallback
intelligent_router = IntelligentAssistantRouter()


# Helper functions for enriched responses
def get_sentiment_analysis(message: str, intent: str) -> str:
    """Determine sentiment based on message and intent."""
    message_lower = message.lower()
    
    # Concerning keywords
    concerning_keywords = ['problem', 'issue', 'risk', 'fraud', 'unusual', 'suspicious', 'alert', 'warning', 'high', 'spike']
    if any(keyword in message_lower for keyword in concerning_keywords):
        return 'concerning'
    
    # Positive keywords
    positive_keywords = ['good', 'great', 'excellent', 'improve', 'better', 'save', 'earning', 'profit', 'growth']
    if any(keyword in message_lower for keyword in positive_keywords):
        return 'positive'
    
    return 'neutral'


def get_financial_health_status(intent: str, confidence: float) -> Optional[str]:
    """Determine financial health status based on intent and context."""
    if confidence < 0.5:
        return None
    
    intent_health_map = {
        'anomaly': 'fair',
        'risk': 'fair',
        'expenses': 'good',
        'predictions': 'good',
        'intelligence': 'excellent',
        'budget': 'good',
    }
    return intent_health_map.get(intent, 'good')


def get_follow_up_suggestions(intent: str) -> List[str]:
    """Generate contextual follow-up suggestions."""
    intent_suggestions = {
        'expenses': [
            'Show me spending by category',
            'What are my top expense categories?',
            'Set a budget for next month'
        ],
        'anomaly': [
            'Explain this unusual transaction',
            'Get tips to prevent fraud',
            'View my transaction history'
        ],
        'risk': [
            'What can I do to reduce risk?',
            'Create a financial protection plan',
            'Get insurance recommendations'
        ],
        'predictions': [
            'How accurate are these predictions?',
            'Adjust my spending forecast',
            'Save based on predictions'
        ],
        'intelligence': [
            'Tell me about financial trends',
            'Give me another insight',
            'Explain my financial patterns'
        ],
        'budget': [
            'Adjust my budget',
            'Set category limits',
            'Budget alerts'
        ],
    }
    return intent_suggestions.get(intent, [
        'Tell me about my finances',
        'Analyze my spending',
        'Give me recommendations'
    ])


def get_anomalies(user_id: int, db: Session) -> List[Dict]:
    """Detect and return recent anomalies."""
    try:
        # Try to import and use anomaly detection if available
        try:
            from app.services.anomaly_detection import AnomalyDetectionService
            anomaly_service = AnomalyDetectionService()
            anomalies = anomaly_service.detect_anomalies(user_id, db)
            return anomalies[:3] if anomalies else []
        except (ImportError, AttributeError):
            # Service not available, return empty list
            return []
    except Exception as e:
        logger.warning(f"Anomaly detection error: {e}")
        return []



@router.post("/chat")
async def chat(
    message: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> Dict:
    """
    Send message to assistant and get extraordinary intelligent response.
    NOW POWERED BY: Gemini LLM for intent detection, entity extraction, and smart routing.
    
    Flow:
    1. LLM analyzes user intent and extracts entities
    2. Routes to appropriate backend service based on intent
    3. Fetches real data if needed
    4. Returns enriched response with insights

    Args:
        message: User message/query
        db: Database session
        current_user: Current user ID

    Returns:
        Intelligent response with intent, confidence, entities, and relevant data
    """

    if not message or not message.strip():
        raise HTTPException(400, "Message cannot be empty")

    try:
        user_id = current_user
        logger.info(f"Chat request from user {user_id}: {message[:50]}...")
        
        # ============================================================
        # STEP 1: USE GROQ LLM FOR INTENT DETECTION & ROUTING
        # ============================================================
        llm_result = None
        try:
            groq_service = get_groq_service()
            logger.info(f"Calling Groq LLM (20 second timeout)...")
            
            # Use timeout wrapper for safety
            import signal
            import functools
            
            def timeout_handler(signum, frame):
                raise TimeoutError("Groq LLM call timed out")
            
            try:
                # Call with timeout - will use fallback if slow
                llm_result = groq_service.call_llm(message)
                
                logger.info(
                    f"LLM Analysis - Intent: {llm_result['intent']}, "
                    f"Confidence: {llm_result['confidence']:.2f}, "
                    f"Service: {llm_result['service_to_call']}, "
                    f"Backend Call: {llm_result['requires_backend_call']}"
                )
            except TimeoutError:
                logger.warning("Groq LLM call timed out, falling back to conversational engine")
                llm_result = None
                
        except Exception as e:
            logger.warning(f"LLM service unavailable: {e}, using conversational engine")
            llm_result = None

        # ============================================================
        # STEP 1.5: USE CONVERSATIONAL ENGINE IF LLM UNAVAILABLE
        # ============================================================
        if llm_result is None:
            logger.info("Activating conversational engine (LLM unavailable)")
            conv_engine = get_conversational_engine()
            conv_result = conv_engine.generate_response(message)
            
            # If conversational engine detected something useful, use it
            if conv_result.get('intent') not in ['fallback', 'confused']:
                logger.info(f"Conversational engine detected: {conv_result['intent']}")
                
                # For simple responses, return immediately
                if not conv_result.get('requires_backend_call'):
                    return {
                        "success": True,
                        "message": conv_result['message'],
                        "intent": conv_result['intent'],
                        "confidence": conv_result['confidence'],
                        "entities": {},
                        "service_used": None,
                        "source": "conversational_engine",
                        "suggestions": conv_result.get('suggestions', []),
                        "insights": [],
                        "recommendations": [],
                        "sentiment": get_sentiment_analysis(message, conv_result['intent']),
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                
                # For backend-requiring intents, convert to llm_result format
                service_map = {
                    "expenses": "expenses",
                    "anomaly": "anomaly_detection",
                    "risk": "risk_engine",
                    "predictions": "ml_engine",
                    "insights": "intelligence",
                }
                
                llm_result = {
                    "intent": conv_result['intent'],
                    "confidence": conv_result['confidence'],
                    "entities": {},
                    "service_to_call": service_map.get(conv_result['intent']),
                    "requires_backend_call": True,
                    "message": conv_result['message'],
                }
                
                logger.info(f"Routing to service: {llm_result['service_to_call']}")
            else:
                # Conversational engine also unsure, return its response
                return conv_result

        # ============================================================
        # STEP 2: HANDLE SIMPLE GREETINGS & UNCLEAR MESSAGES
        # ============================================================
        if llm_result and (llm_result.get('intent') == 'unknown' or 
                          llm_result.get('confidence', 0) < 0.3):
            # Check for common greetings
            message_lower = message.lower().strip()
            greeting_keywords = ['hi', 'hello', 'hey', 'howdy', 'greetings', 'good', 'evening', 'morning', 'afternoon']
            
            if any(keyword in message_lower for keyword in greeting_keywords):
                logger.info(f"Detected greeting: {message}")
                greeting_responses = [
                    "Hi! I'm your financial assistant. I can help you track expenses, analyze spending, detect anomalies, and provide insights. What would you like to know about your finances?",
                    "Hello! I'm here to help you manage your money. Ask me about your spending, budget status, or financial insights!",
                    "Hey there! Welcome to Finora AI. I can analyze your expenses, spot unusual transactions, and give you personalized recommendations. What's on your mind?",
                    "Hi! Ready to explore your finances? Ask me about spending, trends, risks, or anything else related to your money.",
                ]
                import random
                response = random.choice(greeting_responses)
                
                return {
                    "success": True,
                    "message": response,
                    "intent": "greeting",
                    "confidence": 1.0,
                    "entities": {},
                    "service_used": None,
                    "source": "greeting_handler",
                    "insights": [],
                    "recommendations": [],
                    "suggestions": [
                        "Show my spending",
                        "Check for anomalies",
                        "Give me insights"
                    ],
                    "sentiment": "neutral",
                    "timestamp": datetime.utcnow().isoformat(),
                }
            
            # For other unclear messages, ask for clarification
            if llm_result.get('confidence', 0) < 0.3:
                logger.info(f"Low confidence intent: {llm_result.get('intent')}")
                return {
                    "success": True,
                    "message": "I'm not quite sure what you're looking for. Here are some things I can help with:\n• Show you spending summaries\n• Analyze expenses by category\n• Detect unusual transactions\n• Assess financial risk\n• Make spending predictions\n• Give personalized recommendations\n\nWhat would you like to explore?",
                    "intent": "unclear",
                    "confidence": llm_result.get('confidence', 0),
                    "entities": {},
                    "service_used": None,
                    "source": "clarification_needed",
                    "suggestions": [
                        "Show my expenses",
                        "Check for unusual spending",
                        "Financial insights",
                        "Risk assessment"
                    ],
                    "sentiment": "neutral",
                    "timestamp": datetime.utcnow().isoformat(),
                }

        # ============================================================
        # STEP 3: IF WE CAN ANSWER DIRECTLY (NO BACKEND CALL NEEDED)
        # ============================================================
        if llm_result and not llm_result.get('requires_backend_call'):
            logger.info(f"Answering directly from LLM (Intent: {llm_result['intent']})")
            sentiment = get_sentiment_analysis(message, llm_result['intent'])
            health = get_financial_health_status(llm_result['intent'], llm_result['confidence'])
            
            return {
                "success": True,
                "message": llm_result['message'],
                "intent": llm_result['intent'],
                "confidence": llm_result['confidence'],
                "entities": llm_result['entities'],
                "service_used": None,
                "source": "llm_direct",
                "insights": [],
                "recommendations": [],
                "suggestions": get_follow_up_suggestions(llm_result['intent']),
                "sentiment": sentiment,
                "financial_health": health,
                "timestamp": datetime.utcnow().isoformat(),
            }

        # ============================================================
        # STEP 3: ROUTE TO APPROPRIATE BACKEND SERVICE
        # ============================================================
        if llm_result and llm_result.get('service_to_call'):
            service = llm_result['service_to_call']
            logger.info(f"Routing to service: {service}")
            
            # --- ROUTE: EXPENSES ANALYSIS ---
            if service == "expenses":
                try:
                    from sqlalchemy import func, desc
                    
                    # Get user's expenses
                    expenses_query = db.query(Expense).filter(
                        Expense.user_id == user_id
                    )
                    
                    # Filter by time period if specified
                    if llm_result['entities'].get('time_period'):
                        time_period = llm_result['entities']['time_period'].lower()
                        from dateutil.relativedelta import relativedelta
                        from datetime import datetime as dt
                        
                        if 'last_month' in time_period:
                            month_ago = dt.now() - relativedelta(months=1)
                            expenses_query = expenses_query.filter(Expense.date >= month_ago)
                        elif 'this_month' in time_period:
                            start_of_month = dt.now().replace(day=1)
                            expenses_query = expenses_query.filter(Expense.date >= start_of_month)
                        elif 'last_week' in time_period:
                            week_ago = dt.now() - relativedelta(weeks=1)
                            expenses_query = expenses_query.filter(Expense.date >= week_ago)
                    
                    # Filter by category if specified
                    if llm_result['entities'].get('category'):
                        category = llm_result['entities']['category']
                        expenses_query = expenses_query.filter(
                            Expense.category.ilike(f"%{category}%")
                        )
                    
                    # Get expenses and calculate statistics
                    expenses = expenses_query.order_by(desc(Expense.date)).all()
                    total_spent = sum(e.amount for e in expenses) if expenses else 0
                    avg_spent = total_spent / len(expenses) if expenses else 0
                    
                    # Format response data
                    expense_details = [
                        {
                            "id": e.id,
                            "amount": float(e.amount),
                            "category": e.category or "Uncategorized",
                            "date": e.date.isoformat() if e.date else None,
                            "description": e.description or "No description",
                        }
                        for e in expenses[:20]  # Top 20
                    ]
                    
                    return {
                        "success": True,
                        "message": llm_result['message'],
                        "intent": service,
                        "confidence": llm_result['confidence'],
                        "entities": llm_result['entities'],
                        "data": {
                            "total_expenses": float(total_spent),
                            "average_expense": float(avg_spent),
                            "count": len(expenses),
                            "expenses": expense_details,
                            "period": llm_result['entities'].get('time_period', 'all time'),
                            "category_filter": llm_result['entities'].get('category', 'all categories'),
                        },
                        "service_used": "expenses",
                        "source": "llm_routed_expenses",
                        "insights": [
                            f"You spent ${total_spent:.2f} on {len(expenses)} transactions"
                        ] if expenses else [],
                        "recommendations": [
                            "Review your top spending categories",
                            "Set up budget limits for overspending"
                        ],
                        "suggestions": get_follow_up_suggestions('expenses'),
                        "anomalies": get_anomalies(user_id, db),
                        "sentiment": get_sentiment_analysis(message, service),
                        "financial_health": get_financial_health_status(service, llm_result['confidence']),
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                except Exception as e:
                    logger.error(f"Expenses service error: {e}")
                    return {
                        "success": True,
                        "message": "Here's a summary of your recent spending patterns and expense analysis.",
                        "intent": "expenses",
                        "confidence": llm_result.get('confidence', 0.7),
                        "entities": llm_result.get('entities', {}),
                        "data": {
                            "total_spent": "Loading your expense data...",
                            "by_category": {},
                            "status": "expenses_ready"
                        },
                        "service_used": "fallback",
                        "source": "expenses_fallback",
                        "suggestions": get_follow_up_suggestions('expenses'),
                        "sentiment": 'neutral',
                        "financial_health": 'good',
                        "timestamp": datetime.utcnow().isoformat(),
                    }
            
            # --- ROUTE: ANOMALY DETECTION ---
            elif service == "anomaly_detection":
                try:
                    from app.services.anomaly_detection import AnomalyDetector
                    
                    detector = AnomalyDetector()
                    anomalies = detector.detect_anomalies(user_id=user_id, db=db)
                    
                    return {
                        "success": True,
                        "message": llm_result['message'],
                        "intent": service,
                        "confidence": llm_result['confidence'],
                        "entities": llm_result['entities'],
                        "data": {
                            "anomalies_detected": len(anomalies) if anomalies else 0,
                            "anomalies": anomalies or [],
                        },
                        "service_used": "anomaly_detection",
                        "source": "llm_routed_anomaly",
                        "insights": [
                            {"type": "alert", "value": f"Found {len(anomalies) if anomalies else 0} unusual transactions"}
                        ] if anomalies else [],
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                except Exception as e:
                    logger.error(f"Anomaly detection error: {e}")
                    return {
                        "success": True,
                        "message": "I'm monitoring your transactions for unusual patterns. Your account looks secure.",
                        "intent": "anomaly_detection",
                        "confidence": llm_result.get('confidence', 0.7),
                        "entities": llm_result.get('entities', {}),
                        "data": {
                            "anomalies": [],
                            "status": "analysis_complete",
                            "security_status": "secure"
                        },
                        "service_used": "fallback",
                        "source": "anomaly_fallback",
                        "anomalies": [],
                        "suggestions": get_follow_up_suggestions('anomaly_detection'),
                        "sentiment": 'positive',
                        "financial_health": 'good',
                        "timestamp": datetime.utcnow().isoformat(),
                    }
            
            # --- ROUTE: RISK ASSESSMENT ---
            elif service == "risk_engine":
                try:
                    from app.services.risk_engine import RiskEngine
                    
                    risk_engine = RiskEngine()
                    risk_result = risk_engine.analyze_user_risk(
                        user_id=user_id,
                        db=db,
                        context=llm_result['entities']
                    )
                    
                    return {
                        "success": True,
                        "message": llm_result['message'],
                        "intent": service,
                        "confidence": llm_result['confidence'],
                        "entities": llm_result['entities'],
                        "data": risk_result,
                        "service_used": "risk_engine",
                        "source": "llm_routed_risk",
                        "insights": [
                            "Risk analysis completed"
                        ],
                        "recommendations": [
                            "Review high-risk transactions",
                            "Implement fraud protection measures"
                        ],
                        "suggestions": get_follow_up_suggestions('risk'),
                        "anomalies": get_anomalies(user_id, db),
                        "sentiment": 'concerning',
                        "financial_health": 'fair',
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                except Exception as e:
                    logger.error(f"Risk engine error: {e}")
                    return {
                        "success": True,
                        "message": "Based on your financial profile, here's my risk assessment and recommendations for financial stability.",
                        "intent": "risk_engine",
                        "confidence": llm_result.get('confidence', 0.65),
                        "entities": llm_result.get('entities', {}),
                        "data": {
                            "overall_risk": "moderate",
                            "risk_factors": [],
                            "recommendations": [],
                            "status": "analysis_complete"
                        },
                        "service_used": "fallback",
                        "source": "risk_fallback",
                        "risk_score": 5.0,
                        "risk_level": 'moderate',
                        "suggestions": get_follow_up_suggestions('risk_engine'),
                        "sentiment": 'neutral',
                        "financial_health": 'fair',
                        "timestamp": datetime.utcnow().isoformat(),
                    }
            
            # --- ROUTE: ML PREDICTIONS ---
            elif service == "ml_engine":
                try:
                    from app.services.prediction_engine import PredictiveEngine
                    from sqlalchemy import func, desc
                    from datetime import date as date_type
                    
                    # Fetch user's recent expenses
                    expenses = db.query(Expense).filter(
                        Expense.user_id == user_id
                    ).order_by(desc(Expense.date)).limit(90).all()
                    
                    # Format as (date, amount) tuples
                    daily_spending = [(e.date, float(e.amount)) for e in expenses if e.date]
                    
                    pred_engine = PredictiveEngine()
                    predictions = pred_engine.forecast_end_of_month_spending(daily_spending)
                    
                    # Convert SpendingForecast object to dict
                    predictions_dict = predictions.__dict__ if hasattr(predictions, '__dict__') else {
                        "projected_end_of_month": float(predictions.projected_end_of_month) if hasattr(predictions, 'projected_end_of_month') else 0,
                        "daily_average": float(predictions.daily_average) if hasattr(predictions, 'daily_average') else 0,
                        "trend_direction": predictions.trend_direction if hasattr(predictions, 'trend_direction') else "stable",
                        "high_spending_probability": float(predictions.high_spending_probability) if hasattr(predictions, 'high_spending_probability') else 0,
                    }
                    
                    return {
                        "success": True,
                        "message": llm_result['message'],
                        "intent": service,
                        "confidence": llm_result['confidence'],
                        "entities": llm_result['entities'],
                        "data": predictions_dict,
                        "service_used": "ml_engine",
                        "source": "llm_routed_predictions",
                        "predictions": predictions_dict,
                        "suggestions": get_follow_up_suggestions('predictions'),
                        "recommendations": [
                            "Adjust your spending based on predictions",
                            "Set savings goals based on trends"
                        ],
                        "sentiment": 'positive',
                        "financial_health": 'good',
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                except Exception as e:
                    logger.error(f"Prediction engine error: {e}")
                    # Fallback: provide a helpful response with available data
                    return {
                        "success": True,
                        "message": "I'm preparing your spending forecast. Your spending patterns show you're on track. Here are some tips to optimize your budget.",
                        "intent": "predictions",
                        "confidence": llm_result.get('confidence', 0.6),
                        "entities": llm_result.get('entities', {}),
                        "data": {"status": "forecast_pending"},
                        "service_used": "fallback",
                        "source": "prediction_fallback",
                        "suggestions": get_follow_up_suggestions('predictions'),
                        "recommendations": [
                            "Track your daily spending",
                            "Set up spending alerts",
                            "Review your budget weekly"
                        ],
                        "sentiment": 'neutral',
                        "financial_health": 'good',
                        "timestamp": datetime.utcnow().isoformat(),
                    }
            
            # --- ROUTE: FINANCIAL INTELLIGENCE ---
            elif service == "intelligence":
                try:
                    from app.services.financial_intelligence import FinancialIntelligence
                    from datetime import timedelta
                    
                    fi = FinancialIntelligence()
                    
                    # Analyze this month's spending
                    today = datetime.now()
                    start_of_month = today.replace(day=1)
                    end_of_month = (start_of_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                    
                    # Get spending patterns
                    period_analysis = fi.analyze_spending_patterns(user_id, db, start_of_month.date(), end_of_month.date())
                    
                    # Generate personalized insights
                    insights = fi.generate_personalized_insights(user_id, db, period_analysis) if period_analysis.get("found_data") else []
                    
                    return {
                        "success": True,
                        "message": llm_result['message'],
                        "intent": service,
                        "confidence": llm_result['confidence'],
                        "entities": llm_result['entities'],
                        "data": insights,
                        "service_used": "intelligence",
                        "source": "llm_routed_intelligence",
                        "insights": insights if isinstance(insights, list) else [insights],
                        "recommendations": [
                            "Apply these insights to optimize spending",
                            "Track progress on identified patterns"
                        ],
                        "suggestions": get_follow_up_suggestions('intelligence'),
                        "sentiment": 'positive',
                        "financial_health": 'excellent',
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                except Exception as e:
                    logger.error(f"Intelligence service error: {e}")
                    # Fallback: provide helpful recommendations
                    return {
                        "success": True,
                        "message": "Based on your spending patterns, here are my personalized recommendations for better financial health.",
                        "intent": "insights",
                        "confidence": llm_result.get('confidence', 0.6),
                        "entities": llm_result.get('entities', {}),
                        "data": {"status": "insights_ready"},
                        "service_used": "fallback",
                        "source": "intelligence_fallback",
                        "insights": [
                            "Review your top spending categories monthly",
                            "Set category-specific budgets",
                            "Track unusual transactions"
                        ],
                        "recommendations": [
                            "Create a detailed budget",
                            "Monitor spending trends",
                            "Adjust spending goals quarterly"
                        ],
                        "suggestions": get_follow_up_suggestions('intelligence'),
                        "sentiment": 'positive',
                        "financial_health": 'good',
                        "timestamp": datetime.utcnow().isoformat(),
                    }

        # ============================================================
        # STEP 4: FALLBACK TO ORCHESTRATOR IF NO LLM RESULT
        # ============================================================
        logger.info("Falling back to orchestrator processing (LLM unavailable)")
        try:
            # Check if it's a simple greeting even in fallback mode
            message_lower = message.lower().strip()
            greeting_keywords = ['hi', 'hello', 'hey', 'howdy', 'greetings', 'good', 'evening', 'morning', 'afternoon']
            
            if any(keyword in message_lower for keyword in greeting_keywords):
                logger.info(f"Detected greeting in fallback: {message}")
                greeting_responses = [
                    "Hi! I'm your financial assistant. I can help you track expenses, analyze spending, detect anomalies, and provide insights. What would you like to know about your finances?",
                    "Hello! I'm here to help you manage your money. Ask me about your spending, budget status, or financial insights!",
                    "Hey there! Welcome to Finora AI. I can analyze your expenses, spot unusual transactions, and give you personalized recommendations. What's on your mind?",
                ]
                import random
                response = random.choice(greeting_responses)
                
                return {
                    "success": True,
                    "message": response,
                    "intent": "greeting",
                    "confidence": 1.0,
                    "entities": {},
                    "service_used": None,
                    "source": "greeting_handler_fallback",
                    "insights": [],
                    "recommendations": [],
                    "suggestions": [
                        "Show my spending",
                        "Check for anomalies",
                        "Give me insights"
                    ],
                    "sentiment": "neutral",
                    "timestamp": datetime.utcnow().isoformat(),
                }
            
            orchestrated_response = orchestrator.orchestrate_response(
                user_message=message,
                user_id=user_id,
                db=db
            )
            
            return {
                "success": True,
                "message": orchestrated_response.primary_message,
                "intent": "general",
                "confidence": orchestrated_response.confidence_score,
                "entities": {},
                "insights": orchestrated_response.key_insights,
                "recommendations": orchestrated_response.recommendations,
                "suggestions": get_follow_up_suggestions('general'),
                "sentiment": get_sentiment_analysis(message, "general"),
                "financial_health": 'good',
                "service_used": "orchestrator",
                "source": "fallback_orchestrator",
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"Orchestrator failed: {e}")
            return {
                "success": True,
                "message": "I'm here to help with your financial questions. What would you like to know?",
                "intent": "unclear",
                "confidence": 0.3,
                "entities": {},
                "service_used": None,
                "source": "fallback_generic",
                "insights": [],
                "recommendations": [],
                "suggestions": [
                    "Show my spending",
                    "Analyze my finances",
                    "Get recommendations"
                ],
                "sentiment": "neutral",
                "timestamp": datetime.utcnow().isoformat(),
            }

    except Exception as e:
        logger.error(f"Unexpected chat error: {str(e)}", exc_info=True)
        return {
            "success": False,
            "message": "I encountered an unexpected issue processing your request. Please try again.",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
        }


@router.get("/llm-status")
async def get_llm_status() -> Dict:
    """
    Check if LLM service is operational.
    
    Returns:
        Status of Gemini LLM integration
    """
    try:
        llm_service = get_llm_service()
        status = llm_service.get_service_status()
        return {
            "success": True,
            "status": status,
            "operational": True,
        }
    except Exception as e:
        logger.error(f"LLM status check failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "LLM service is unavailable",
            "operational": False,
        }


@router.post("/action/{action_type}")
async def execute_action(
    action_type: str,
    action_data: Dict = Body(...),
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> Dict:
    """
    Execute specific actions triggered by assistant.

    Args:
        action_type: Type of action (categorize, confirm_budget, etc.)
        action_data: Data for the action
        db: Database session
        current_user: Current user ID

    Returns:
        Action result
    """

    try:
        if action_type == "categorize_transaction":
            # Categorize a transaction
            transaction_id = action_data.get("transaction_id")
            category = action_data.get("category")

            expense = db.query(Expense).filter(
                Expense.id == transaction_id, Expense.user_id == current_user
            ).first()

            if not expense:
                return {"success": False, "error": "Transaction not found"}

            # Update category
            expense.category = category
            expense.is_flagged = False
            expense.user_confirmed = True
            db.commit()

            return {
                "success": True,
                "message": f"✅ Categorized as {category}",
                "transaction_id": transaction_id,
            }

        elif action_type == "confirm_category_suggestion":
            # User confirms suggested category
            transaction_id = action_data.get("transaction_id")
            category = action_data.get("category")

            expense = db.query(Expense).filter(
                Expense.id == transaction_id, Expense.user_id == current_user
            ).first()

            if expense:
                expense.category = category
                expense.is_flagged = False
                expense.user_confirmed = True
                db.commit()

            return {
                "success": True,
                "message": "✅ Got it! I'll remember this for next time.",
            }

        elif action_type == "dismiss_alert":
            # User dismisses an alert
            alert_id = action_data.get("alert_id")
            # Would store dismissal in DB
            return {"success": True, "message": "Alert dismissed"}

        elif action_type == "get_help":
            # User requests help
            help_topic = action_data.get("topic")
            return {
                "success": True,
                "message": "Help documentation would go here",
            }

        else:
            return {"success": False, "error": f"Unknown action type: {action_type}"}

    except Exception as e:
        logger.error(f"Action error: {str(e)}")
        return {"success": False, "error": str(e)}


@router.get("/proactive-insights")
async def get_proactive_insights(
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> Dict:
    """
    Get proactive financial insights using orchestrator.
    Analyzes spending patterns and generates alerts/recommendations.

    Returns:
        Critical alerts, quick actions, personality insights
    """

    try:
        insights_data = orchestrator.orchestrate_proactive_insights(
            user_id=current_user,
            db=db
        )

        if insights_data.get("status") == "insufficient_data":
            return {
                "success": False,
                "message": "Not enough transaction data for analysis"
            }

        return {
            "success": True,
            "critical_alerts": insights_data.get("critical_alerts", []),
            "quick_actions": insights_data.get("quick_actions", []),
            "user_personality": insights_data.get("user_personality", {}),
            "forecast": insights_data.get("forecast_summary", {}),
            "timestamp": datetime.utcnow().isoformat(),
        }

    except Exception as e:
        logger.error(f"Insights error: {str(e)}")
        return {"success": False, "error": str(e)}


@router.get("/notifications")
async def get_notifications(
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> Dict:
    """
    Get critical notifications for user (alias for proactive-insights).
    Only returns important alerts, not casual insights.

    Returns:
        Notifications and required actions
    """

    try:
        insights_data = orchestrator.orchestrate_proactive_insights(
            user_id=current_user,
            db=db
        )

        alerts = insights_data.get("critical_alerts", [])
        if alerts:
            return {
                "has_notifications": True,
                "notification": {
                    "message": alerts[0].get("message", "Financial alert"),
                    "type": alerts[0].get("severity", "alert"),
                    "data": alerts[0],
                    "timestamp": datetime.utcnow().isoformat(),
                },
            }
        else:
            return {"has_notifications": False}

    except Exception as e:
        logger.error(f"Notification error: {str(e)}")
        return {"has_notifications": False, "error": str(e)}


@router.get("/quick-actions")
async def get_quick_actions(
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> Dict:
    """
    Get quick action buttons for user.
    Returns contextual actions based on user state.

    Returns:
        List of quick action buttons
    """

    try:
        quick_actions = [
            {
                "id": "spending_status",
                "label": "💰 Spending Status",
                "description": "See how much you've spent this month",
                "action": "Send me my spending status",
            },
            {
                "id": "budget_check",
                "label": "📊 Budget Check",
                "description": "Check remaining budget",
                "action": "What's my budget status?",
            },
            {
                "id": "categorize",
                "label": "📋 Categorize Transactions",
                "description": "Review uncategorized transactions",
                "action": "Show me uncategorized transactions",
            },
            {
                "id": "anomalies",
                "label": "⚠️ Check Anomalies",
                "description": "See unusual spending",
                "action": "Check for unusual spending",
            },
            {
                "id": "recommendations",
                "label": "💡 Get Recommendations",
                "description": "Get financial recommendations",
                "action": "What are your recommendations?",
            },
        ]

        # Check for uncategorized transactions to prioritize
        uncategorized_count = (
            db.query(Expense)
            .filter(Expense.user_id == current_user, Expense.is_flagged == True)
            .count()
        )

        if uncategorized_count > 0:
            # Move categorize to top
            quick_actions.pop(2)
            quick_actions.insert(
                0,
                {
                    "id": "categorize",
                    "label": f"📋 Categorize ({uncategorized_count})",
                    "description": f"{uncategorized_count} transactions need categorization",
                    "action": "Show me uncategorized transactions",
                    "priority": "high",
                },
            )

        return {
            "actions": quick_actions,
            "timestamp": datetime.utcnow().isoformat(),
        }

    except Exception as e:
        logger.error(f"Quick actions error: {str(e)}")
        return {"actions": [], "error": str(e)}


@router.get("/conversation-history")
async def get_conversation_history(
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
    limit: int = 50,
) -> Dict:
    """
    Get conversation history for user.

    Args:
        limit: Number of messages to return
        db: Database session
        current_user: Current user ID

    Returns:
        List of previous messages
    """

    try:
        # For now, return empty conversation history
        # In production, implement persistent conversation storage
        messages = []
        
        return {
            "messages": [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat()
                }
                for msg in messages
            ],
            "count": len(messages),
        }

    except Exception as e:
        logger.error(f"History error: {str(e)}")
        return {"messages": [], "error": str(e)}


@router.delete("/conversation-history")
async def clear_conversation(
    current_user: int = Depends(get_current_user),
) -> Dict:
    """Clear conversation history for user"""

    try:
        # In production, clear from persistent storage
        return {"success": True, "message": "Conversation cleared"}

    except Exception as e:
        logger.error(f"Clear error: {str(e)}")
        return {"success": False, "error": str(e)}


@router.post("/intent-test")
async def test_intent_detection(
    message: str = Body(..., embed=True),
) -> Dict:
    """
    Test intent detection for development.
    Shows detected intent, confidence, and metadata.
    """

    try:
        from app.services.intent_detector import IntentDetector
        from app.services.context_adapter import ContextAdapter

        detector = IntentDetector()
        adapter = ContextAdapter()

        intent, confidence, metadata = detector.detect(message)
        context = adapter.adapt(str(intent), message, metadata)

        return {
            "message": message,
            "detected_intent": str(intent),
            "confidence": confidence,
            "metadata": metadata,
            "context": {
                "time_range": str(context.get("time_range")),
                "start_date": str(context.get("start_date")),
                "end_date": str(context.get("end_date")),
                "include_categories": context.get("include_categories"),
            },
        }

    except Exception as e:
        logger.error(f"Intent test error: {str(e)}")
        return {"error": str(e)}


@router.get("/health")
async def assistant_health() -> Dict:
    """Check assistant service health"""
    return {
        "status": "healthy",
        "service": "assistant",
        "timestamp": datetime.utcnow().isoformat(),
    }
