from fastapi import APIRouter, Depends, HTTPException, UploadFile, Body
from sqlalchemy.orm import Session
from typing import List
import logging

from app.database import get_db
from app.models.expense import Expense
from app.models.user import User
from app.services.auth_service import get_current_user
from app.services.feedback_engine import record_user_correction, get_feedback_insights
from app.services.anomaly_detection import detect_spike, detect_category_outlier
from app.services.risk_engine import get_risk_factors, estimate_monthly_budget, generate_risk_recommendations
from app.services.data_ingestion import ingest_csv, ingest_json, validate_transactions

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/intelligence", tags=["Intelligence"])


@router.post("/feedback/correction")
def submit_correction(
    transaction_id: int,
    original_category: str,
    corrected_category: str,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> dict:
    """
    Submit a category correction for a transaction.
    System learns from user corrections.
    """
    expense = db.query(Expense).filter(
        Expense.id == transaction_id,
        Expense.user_id == current_user
    ).first()
    
    if not expense:
        raise HTTPException(404, "Transaction not found")
    
    success = record_user_correction(
        current_user,
        transaction_id,
        original_category,
        corrected_category,
        expense.description or "",
        db
    )
    
    if success:
        return {
            "message": "Correction recorded",
            "transaction_id": transaction_id,
            "corrected_category": corrected_category
        }
    else:
        raise HTTPException(400, "Failed to record correction")


@router.get("/learning/insights")
def get_learning_insights(
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
) -> dict:
    """Get comprehensive financial insights for the user."""
    MIN_TRANSACTIONS_FOR_INSIGHTS = 5  # Minimum transactions needed for meaningful insights
    
    user = db.query(User).filter(User.id == current_user).first()
    if not user:
        raise HTTPException(404, "User not found")
    
    # CRITICAL FIX: Only get EXPENSES (type='expense'), not income
    expenses = db.query(Expense).filter(
        Expense.user_id == current_user,
        Expense.type == 'expense'  # Only expenses for insights
    ).all()
    
    if not expenses:
        return {
            "insights": "You haven't recorded any transactions yet. Start by adding expenses or income to get personalized insights!",
            "status": "no_data",
            "transactions_count": 0,
            "min_transactions_needed": MIN_TRANSACTIONS_FOR_INSIGHTS
        }
    
    # Check if we have enough data for insights
    if len(expenses) < MIN_TRANSACTIONS_FOR_INSIGHTS:
        return {
            "insights": f"You've recorded {len(expenses)}/{MIN_TRANSACTIONS_FOR_INSIGHTS} transactions. Add {MIN_TRANSACTIONS_FOR_INSIGHTS - len(expenses)} more transactions to unlock detailed AI insights!",
            "status": "insufficient_data",
            "transactions_count": len(expenses),
            "min_transactions_needed": MIN_TRANSACTIONS_FOR_INSIGHTS,
            "progress": (len(expenses) / MIN_TRANSACTIONS_FOR_INSIGHTS) * 100
        }
    
    # Calculate spending insights
    income = user.monthly_income or 10000
    total_spent = sum(e.amount for e in expenses if e.type == "expense")
    total_income = sum(e.amount for e in expenses if e.type == "income") or income
    avg_transaction = total_spent / len([e for e in expenses if e.type == "expense"]) if [e for e in expenses if e.type == "expense"] else 0
    
    # Category breakdown (only expenses)
    category_spend = {}
    category_count = {}
    for e in expenses:
        if e.type == "expense":  # Only count expenses
            category = e.category or "Uncategorized"
            category_spend[category] = category_spend.get(category, 0) + e.amount
            category_count[category] = category_count.get(category, 0) + 1
    
    # Sort categories by spending
    top_categories = sorted(category_spend.items(), key=lambda x: x[1], reverse=True)
    
    # Monthly trends
    monthly_spend = {}
    for e in expenses:
        month = e.date.strftime("%B %Y")
        monthly_spend[month] = monthly_spend.get(month, 0) + e.amount
    
    # Build insights text
    insights_parts = []
    
    # Spending overview
    spent_percentage = (total_spent / income * 100) if income > 0 else 0
    insights_parts.append(f"You've spent Rs.{total_spent:,.0f} across {len(expenses)} transactions (Avg: Rs.{avg_transaction:,.0f}).")
    
    # Income vs spending
    if spent_percentage > 100:
        insights_parts.append(f"⚠️ WARNING: You've spent {spent_percentage:.0f}% of your monthly income! You need to reduce expenses immediately.")
    elif spent_percentage > 80:
        insights_parts.append(f"You're spending {spent_percentage:.0f}% of your monthly income. Consider cutting back on discretionary spending.")
    elif spent_percentage > 50:
        insights_parts.append(f"You're spending {spent_percentage:.0f}% of your income. Good balance, but room to increase savings.")
    else:
        insights_parts.append(f"Excellent! You're only spending {spent_percentage:.0f}% of your income, leaving good savings potential.")
    
    # Top spending categories
    if top_categories:
        insights_parts.append(f"\nTop spending categories:")
        for category, amount in top_categories:
            cat_percentage = (amount / total_spent * 100) if total_spent > 0 else 0
            insights_parts.append(f"  • {category}: Rs.{amount:,.0f} ({cat_percentage:.0f}%)")
    
    # Budget analysis
    if user.monthly_budget:
        budget_percentage = (total_spent / user.monthly_budget * 100)
        if budget_percentage > 100:
            insights_parts.append(f"\n❌ Budget exceeded: You've gone {budget_percentage - 100:.0f}% over your Rs.{user.monthly_budget:,.0f} budget.")
        elif budget_percentage > 80:
            insights_parts.append(f"\n⚠️ Budget Warning: You've used {budget_percentage:.0f}% of your Rs.{user.monthly_budget:,.0f} budget.")
        else:
            insights_parts.append(f"\n✅ Budget Status: You've used {budget_percentage:.0f}% of your Rs.{user.monthly_budget:,.0f} budget.")
    
    # Spending recommendations
    insights_parts.append("\n💡 Recommendations:")
    
    # Find the highest spending category
    if top_categories:
        highest_category = top_categories[0][0]
        highest_amount = top_categories[0][1]
        insights_parts.append(f"  1. {highest_category} is your biggest expense (Rs.{highest_amount:,.0f}). Look for ways to reduce this.")
    
    # Daily average
    expense_count = len([e for e in expenses if e.type == "expense"])
    daily_avg = total_spent / expense_count if expense_count > 0 else 0
    insights_parts.append(f"  2. Average transaction: Rs.{daily_avg:,.0f}. Track smaller purchases to find savings.")
    
    # Savings potential
    if spent_percentage < 100:
        savings = income - total_spent
        insights_parts.append(f"  3. Potential monthly savings: Rs.{savings:,.0f}. Set this as a savings goal!")
    
    insights_text = "\n".join(insights_parts)
    
    return {
        "insights": insights_text,
        "summary": {
            "total_spent": total_spent,
            "income": total_income,
            "spent_percentage": spent_percentage,
            "transaction_count": expense_count,
            "average_transaction": daily_avg,
            "top_categories": [{"name": c, "amount": a} for c, a in top_categories]
        },
        "status": "success"
    }


@router.get("/anomalies")
def detect_anomalies(
    user_id: int = None,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> dict:
    """
    Detect anomalies in user's spending patterns.
    Identifies spikes, unusual categories, budget breaches.
    """
    user_id = user_id or current_user
    
    # CRITICAL FIX: Only get EXPENSES (type='expense'), not income
    expenses = db.query(Expense).filter(
        Expense.user_id == user_id,
        Expense.type == 'expense'  # Only expenses for anomaly detection
    ).all()
    
    if not expenses:
        return {"anomalies": [], "message": "No spending data"}
    
    anomalies = []
    
    # Get monthly spend
    monthly_spend = {}
    for e in expenses:
        month = e.date.strftime("%Y-%m")
        monthly_spend[month] = monthly_spend.get(month, 0) + e.amount
    
    monthly_list = list(monthly_spend.values())
    
    # Check for spending spike
    is_spike, spike_details = detect_spike(monthly_list)
    if is_spike:
        anomalies.append(spike_details)
    
    # Check category anomalies
    category_amounts = {}
    for e in expenses:
        if e.category not in category_amounts:
            category_amounts[e.category] = []
        category_amounts[e.category].append(e.amount)
    
    for category, amounts in category_amounts.items():
        is_anomaly, details = detect_category_outlier(amounts, category)
        if is_anomaly:
            anomalies.append(details)
    
    return {"anomalies": anomalies, "count": len(anomalies)}


@router.get("/risk/analysis")
def analyze_financial_risk(
    user_id: int = None,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> dict:
    """
    Get detailed risk analysis with contributing factors and recommendations.
    """
    user_id = user_id or current_user
    
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    
    # CRITICAL FIX: Only get EXPENSES (type='expense'), not income
    expenses = db.query(Expense).filter(
        Expense.user_id == user_id,
        Expense.type == 'expense'  # Only expenses for risk analysis
    ).all()
    
    if not expenses:
        return {
            "risk_score": 0,
            "factors": {},
            "recommendations": [
                "Start tracking your expenses to get personalized recommendations",
                "Record at least a week of transactions for accurate analysis"
            ]
        }
    
    income = user.monthly_income or 10000
    total_spent = sum(e.amount for e in expenses)
    
    category_spend = {}
    monthly_spend = []
    
    for e in expenses:
        if e.type == "expense":
            category_spend[e.category] = category_spend.get(e.category, 0) + e.amount
            monthly_spend.append(e.amount)
    
    from app.services.risk_engine import calculate_risk_score, get_risk_factors
    risk_score = calculate_risk_score(income, total_spent, category_spend, monthly_spend)
    factors = get_risk_factors(income, total_spent, category_spend, monthly_spend)
    
    # Generate smart recommendations based on risk factors
    recommendations = generate_risk_recommendations(
        income,
        total_spent,
        category_spend,
        monthly_spend,
        factors,
        risk_score
    )
    
    return {
        "risk_score": risk_score,
        "factors": factors,
        "recommendations": recommendations
    }


@router.post("/ingest/csv")
async def ingest_csv_file(
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> dict:
    """
    Upload and ingest CSV file (bank statement, etc).
    Automatically categorizes and stores transactions.
    """
    try:
        content = await file.read()
        transactions, errors = ingest_csv(content)
        
        if errors:
            logger.warning(f"CSV ingestion errors: {errors}")
        
        # Validate and store
        valid_txns, validation_errors = validate_transactions(transactions)
        
        from app.services.ai_advisor import categorize_text
        
        saved = 0
        for txn in valid_txns:
            if not txn.get("category") or txn["category"] == "Uncategorized":
                txn["category"] = categorize_text(txn.get("description", ""))
            
            expense = Expense(
                user_id=current_user,
                amount=txn["amount"],
                category=txn.get("category", "Uncategorized"),
                type=txn.get("type", "expense"),
                description=txn.get("description"),
                source=txn.get("source", "csv"),
                date=txn["date"]
            )
            db.add(expense)
            saved += 1
        
        db.commit()
        
        return {
            "message": "File ingested successfully",
            "transactions_processed": len(transactions),
            "valid_transactions": len(valid_txns),
            "transactions_saved": saved,
            "errors": errors + validation_errors
        }
    
    except Exception as e:
        logger.error(f"CSV ingestion failed: {str(e)}")
        raise HTTPException(400, f"Ingestion failed: {str(e)}")


@router.post("/ingest/json")
async def ingest_json_file(
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> dict:
    """
    Upload and ingest JSON file with transactions.
    """
    try:
        content = await file.read()
        transactions, errors = ingest_json(content)
        
        if errors:
            logger.warning(f"JSON ingestion errors: {errors}")
        
        valid_txns, validation_errors = validate_transactions(transactions)
        
        from app.services.ai_advisor import categorize_text
        
        saved = 0
        for txn in valid_txns:
            if not txn.get("category") or txn["category"] == "Uncategorized":
                txn["category"] = categorize_text(txn.get("description", ""))
            
            expense = Expense(
                user_id=current_user,
                amount=txn["amount"],
                category=txn.get("category", "Uncategorized"),
                type=txn.get("type", "expense"),
                description=txn.get("description"),
                source=txn.get("source", "json"),
                date=txn["date"]
            )
            db.add(expense)
            saved += 1
        
        db.commit()
        
        return {
            "message": "File ingested successfully",
            "transactions_saved": saved,
            "errors": errors + validation_errors
        }
    
    except Exception as e:
        logger.error(f"JSON ingestion failed: {str(e)}")
        raise HTTPException(400, f"Ingestion failed: {str(e)}")


@router.put("/profile/income")
def update_user_income(
    data: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> dict:
    """Update user's monthly income."""
    try:
        logger.info(f"[Profile Income] Received request | User ID: {current_user} | Data: {data}")
        
        # Extract monthly_income from request body
        monthly_income = float(data.get('monthly_income', 0))
            
        if monthly_income < 0:
            raise HTTPException(400, "Income cannot be negative")
        
        # Validate: income should not exceed 50 lakhs per month (reasonable max)
        # This prevents accidental large number inputs or transaction IDs being set as income
        if monthly_income > 5000000:
            raise HTTPException(400, f"Income value too large. Maximum allowed: ₹50,00,000 per month")
        
        # Debug: Log database state
        all_users = db.query(User).all()
        logger.info(f"[Profile Income] Database has {len(all_users)} total users")
        for u in all_users:
            logger.info(f"  - User ID: {u.id}, Email: {u.email}")
        
        user = db.query(User).filter(User.id == current_user).first()
        if not user:
            logger.error(f"[Profile Income] User {current_user} not found in database")
            raise HTTPException(404, f"User {current_user} not found")
        
        logger.info(f"[Profile Income] Found user: {user.email}")
        user.monthly_income = float(monthly_income)
        db.commit()
        db.refresh(user)
        
        logger.info(f"User {current_user} updated income to {monthly_income}")
        return {"message": "Income updated", "monthly_income": user.monthly_income}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating income: {str(e)}", exc_info=True)
        raise HTTPException(400, f"Error: {str(e)}")


@router.put("/profile/budget")
def update_user_budget(
    data: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> dict:
    """Update user's monthly budget."""
    try:
        logger.info(f"[Profile Budget] Received request | User ID: {current_user} | Data: {data}")
        
        # Extract monthly_budget from request body
        monthly_budget = float(data.get('monthly_budget', 0))
        if monthly_budget < 0:
            raise HTTPException(400, "Budget cannot be negative")
        
        # Validate: budget should not exceed 50 lakhs per month (reasonable max)
        # This prevents accidental large number inputs or transaction IDs being set as budget
        if monthly_budget > 5000000:
            raise HTTPException(400, f"Budget value too large. Maximum allowed: ₹50,00,000 per month")
        
        # Debug: Log database state
        all_users = db.query(User).all()
        logger.info(f"[Profile Budget] Database has {len(all_users)} total users")
        for u in all_users:
            logger.info(f"  - User ID: {u.id}, Email: {u.email}")
        
        user = db.query(User).filter(User.id == current_user).first()
        if not user:
            logger.error(f"[Profile Budget] User {current_user} not found in database")
            raise HTTPException(404, f"User {current_user} not found")
        
        logger.info(f"[Profile Budget] Found user: {user.email}")
        user.monthly_budget = float(monthly_budget)
        db.commit()
        db.refresh(user)
        
        logger.info(f"User {current_user} updated budget to {monthly_budget}")
        return {"message": "Budget updated", "monthly_budget": user.monthly_budget}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating budget: {str(e)}", exc_info=True)
        raise HTTPException(400, f"Error: {str(e)}")


@router.get("/profile")
def get_user_profile(
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
) -> dict:
    """Get user's profile and preferences."""
    user = db.query(User).filter(User.id == current_user).first()
    if not user:
        raise HTTPException(404, "User not found")
    
    return {
        "id": user.id,
        "email": user.email,
        "monthly_income": user.monthly_income or 0,
        "monthly_budget": user.monthly_budget or 0,
        "currency": user.preferred_currency or "INR",
        "ai_categorization_enabled": bool(getattr(user, 'enable_ai_categorization', True)),
        "notifications_enabled": bool(getattr(user, 'enable_notifications', True)),
        "created_at": getattr(user, 'created_at', None)
    }
