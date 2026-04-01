# Finora v2.0 - AI-Powered Financial Intelligence Platform

## Overview

Finora is a next-generation intelligent financial companion that automatically collects, understands, analyzes, and guides your financial behavior in real-time. It combines rule-based logic with machine learning to provide adaptive, personalized financial insights.

## Key Features

### 🤖 Intelligent Categorization
- **Hybrid Approach**: Rule-based + ML-powered categorization
- **Self-Learning Loop**: System learns from user corrections
- **NLP Model**: Advanced text analysis for automatic categorization
- **Confidence Scoring**: Uncertain predictions flagged for review
- **Multi-Source Support**: Categorizes from any input source

### 📊 Dynamic Risk Analysis
- **Comprehensive Scoring**: Considers income, expenses, volatility, concentration
- **Factor Breakdown**: Detailed analysis of contributing risk factors
- **Adaptive Thresholds**: Learns from user behavior patterns
- **Real-time Alerts**: Immediate notification of risk escalation

### 🔮 Predictive Analytics
- **Spending Forecasting**: ML-based prediction of next month's spending
- **Time-Series Analysis**: Detects trends and patterns
- **Anomaly Detection**: Identifies unusual transactions
- **Budget Forecasting**: Recommends budgets based on habits

### 🚨 Anomaly Detection
- **Spending Spikes**: Detects sudden increases in spending
- **Outlier Transactions**: Statistical analysis for unusual amounts
- **Category Anomalies**: Identifies category-specific patterns
- **Duplicate Detection**: Prevents duplicate transaction entries
- **Budget Breaches**: Warns when spending exceeds limits

### 🎯 Adaptive Alerts
- **Smart Notifications**: Context-aware alerts based on user behavior
- **Severity Levels**: Critical, High, Medium, Low
- **Budget Tracking**: Real-time budget monitoring
- **Customizable Thresholds**: User-defined alert triggers

### 📥 Multi-Source Data Ingestion
- **CSV Upload**: Bank statement imports
- **JSON Format**: API-compatible format
- **UPI Exports**: PhonePe, Google Pay integration
- **Automatic Normalization**: Unified transaction schema
- **Batch Validation**: Error handling and data quality checks

### 💡 Personalized Advisory
- **Smart Recommendations**: Contextual financial advice
- **Spending Insights**: Category analysis and optimization
- **Savings Targets**: Goal-based recommendations
- **Subscription Leaks**: Identifies unnecessary recurring charges
- **Budget Reallocation**: Suggests spending adjustments

## New Architecture

### Database Schema Updates

**Users Table**
- `monthly_income`: Track user income
- `monthly_budget`: Budget limits
- `preferred_currency`: Localization support
- `enable_ai_categorization`: Feature toggle
- `enable_notifications`: Alert preferences
- `created_at`, `updated_at`: Timestamps

**Expenses Table**
- `ai_suggested_category`: Original ML suggestion
- `ai_confidence`: Confidence score (0.0-1.0)
- `user_confirmed`: User approval status
- `is_flagged`: Anomaly flag
- `created_at`, `updated_at`: Timestamps

### New Services

#### 1. **ML Engine** (`ml_engine.py`)
- Class-based `SpendingPredictor` (no global state)
- Features: Previous month, 3-month average, time index
- Methods: `train()`, `predict()`, `get_model_stats()`
- Returns confidence levels and fallback handling

#### 2. **Feedback Engine** (`feedback_engine.py`)
- Records user corrections
- Learns correction patterns
- `TransactionValidator` for data validation
- Utility functions for validators

#### 3. **Anomaly Detection** (`anomaly_detection.py`)
- Spending spike detection
- Category outlier identification
- Irregular frequency detection
- Duplicate transaction detection
- Budget breach monitoring

#### 4. **Enhanced Risk Engine** (`risk_engine.py`)
- Multi-factor risk scoring:
  - Savings rate (30 points)
  - Category concentration (25 points)
  - Spending volatility (20 points)
  - Expense ratio (15 points)
  - Behavioral trends (10 points)
- Risk level classification
- Detailed factor breakdown
- Budget estimation

#### 5. **Data Ingestion** (`data_ingestion.py`)
- Multi-format parser (CSV, JSON, UPI)
- Automatic normalization
- Batch validation
- Error handling and reporting

#### 6. **AI Advisor** (`ai_advisor.py`)
- Enhanced categorization with 10+ categories
- Rule-based matching (merchants + keywords)
- Category suggestions with confidence
- Personalized financial advice generation

#### 7. **NLP Categorizer** (`nlp_categorizer.py`)
- Advanced text-based categorization
- Feature extraction and importance
- Batch prediction capability
- Model import/export functionality
- Confidence threshold management

### New API Routes

**Intelligence Endpoints** (`/intelligence`)

1. **POST /intelligence/feedback/correction**
   - Submit category corrections
   - Self-learning system

2. **GET /intelligence/learning/insights**
   - View correction patterns learned
   - System improvement metrics

3. **GET /intelligence/anomalies**
   - Detect spending spikes
   - Category anomalies
   - Transaction frequency issues

4. **GET /intelligence/risk/analysis**
   - Detailed risk breakdown
   - Contributing factors
   - Recommended actions

5. **POST /intelligence/ingest/csv**
   - Upload bank statements
   - Automatic categorization
   - Batch storage

6. **POST /intelligence/ingest/json**
   - JSON transaction import
   - Flexible schema mapping

7. **PUT /intelligence/profile/income**
   - Set monthly income
   - Used for risk calculations

8. **PUT /intelligence/profile/budget**
   - Set monthly budget
   - Enables budget alerts

9. **GET /intelligence/profile**
   - View user profile
   - Settings and preferences

## Configuration

### Environment Variables
```env
ENVIRONMENT=production
DATABASE_URL=sqlite:///./finora.db
SECRET_KEY=your-secret-key
LOG_LEVEL=INFO
```

### Settings (`config.py`)
- Feature toggles for ML, anomaly detection, feedback learning
- Risk thresholds for alerts
- File upload limits
- API settings

## Usage Examples

### Train ML Model
```python
from app.services.ml_engine import train, predict_next

monthly_spend = [5000, 5200, 5100, 5300, 5400]
train(monthly_spend)
next_prediction = predict_next(monthly_spend)
```

### Categorize Transaction
```python
from app.services.ai_advisor import categorize_text, get_category_suggestions

category = categorize_text("Starbucks Coffee")
# Returns: "Food & Dining"

suggestions = get_category_suggestions("Unknown Merchant")
# Returns: [("Uncategorized", 0.5), ...]
```

### Detect Anomalies
```python
from app.services.anomaly_detection import detect_spike, detect_budget_risk

is_spike, details = detect_spike([5000, 5100, 7500])
is_breach, details = detect_budget_risk(total_spent=8000, budget=7000)
```

### Ingest Data
```python
from app.services.data_ingestion import ingest_csv, validate_transactions

csv_bytes = file.read()
transactions, errors = ingest_csv(csv_bytes)
valid_txns, validation_errors = validate_transactions(transactions)
```

## File Structure

```
finora/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── utils.py             # Utility functions
│   ├── database.py          # Database setup
│   ├── models/
│   │   ├── user.py          # Enhanced User model
│   │   ├── expense.py       # Enhanced Expense model
│   │   └── expense_schema.py
│   ├── routes/
│   │   ├── auth.py          # Authentication
│   │   ├── dashboard.py     # Dashboard
│   │   ├── expenses.py      # Expense management
│   │   ├── upload.py        # File upload
│   │   └── intelligence.py  # New intelligence endpoints
│   ├── schemas/
│   │   ├── auth.py
│   │   ├── dashboard.py
│   │   └── expenses_schema.py
│   └── services/
│       ├── auth_service.py
│       ├── ml_engine.py     # Enhanced ML
│       ├── ai_advisor.py    # Enhanced advisor
│       ├── risk_engine.py   # Enhanced risk scoring
│       ├── warning_engine.py
│       ├── ocr_engine.py
│       ├── feedback_engine.py     # NEW
│       ├── anomaly_detection.py   # NEW
│       ├── data_ingestion.py      # NEW
│       └── nlp_categorizer.py     # NEW
├── requirements.txt
└── README.md
```

## Performance Considerations

- **ML Training**: Minimum 4 data points, optimized for ~12 months
- **Anomaly Detection**: Real-time analysis using statistical methods
- **Risk Scoring**: Computed on-demand with caching potential
- **Batch Operations**: Supports up to 10,000 transactions per batch

## Security

- JWT-based authentication (Argon2 hashing)
- User-level data isolation
- Input validation on all endpoints
- Sanitized file uploads

## Future Enhancements

1. **Advanced NLP**: Integration with pre-trained models (BERT, GPT)
2. **Bank APIs**: Direct integration with banks
3. **Push Notifications**: Real-time alerts
4. **Mobile App**: Native iOS/Android clients
5. **Dashboard**: Advanced visualization
6. **Blockchain**: Transaction verification
7. **AI Assistant**: Conversational financial advisor
8. **Budget Planning**: AI-generated budgets
9. **Investment Recommendations**: Portfolio analysis
10. **Social Features**: Spending comparisons (anonymized)

## Contributing

See `CONTRIBUTING.md` for development guidelines.

## License

MIT License - See `LICENSE` file

## Support

For issues and feature requests: [GitHub Issues](https://github.com/yourusername/finora)

---

**Version**: 2.0  
**Last Updated**: February 2026
