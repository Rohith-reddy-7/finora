# Security Policy

## Overview

Finora handles sensitive financial data and requires a comprehensive security approach. This document outlines security considerations, best practices, and incident response procedures.

---

## Security Principles

1. **Defense in Depth**: Multiple layers of security controls
2. **Least Privilege**: Minimal required permissions
3. **Data Minimization**: Only collect necessary data
4. **Encryption**: All sensitive data encrypted in transit and at rest
5. **Audit Logging**: All access logged and monitored
6. **Continuous Improvement**: Regular security updates and assessments

---

## Data Classification

### Tier 1: Highly Sensitive
- Passwords, authentication tokens
- Financial transaction details
- Bank account information
- Income/salary information
- Social Security numbers

**Protection**: Encryption (AES-256), hashing (Argon2), restricted access

### Tier 2: Sensitive
- User profiles, email addresses
- Spending patterns, categories
- Risk scores, financial metrics
- API keys, secure keys

**Protection**: Encryption (TLS), access control, audit logging

### Tier 3: Internal
- API documentation
- System logs, metrics
- Non-sensitive configuration

**Protection**: Access control, basic audit logging

---

## Authentication & Authorization

### Password Security

**Requirements**:
- Minimum 8 characters
- Mix of uppercase, lowercase, numbers, special characters
- No dictionary words
- No previous passwords
- Expire every 90 days for sensitive accounts

**Implementation**:
```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

# Hash password
hashed_password = pwd_context.hash(password)

# Verify password
is_valid = pwd_context.verify(password, hashed_password)
```

**Configuration**:
- Argon2 hashing (industry standard)
- 16-character salt minimum
- Hash iterations: 2
- Memory cost: 65536 KB
- Parallelism: 4

### JWT Tokens

**Configuration**:
```python
ALGORITHM = "HS256"  # or RS256 for production
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7
```

**Best Practices**:
- Store tokens in httpOnly cookies (not localStorage)
- Rotate refresh tokens on use
- Implement token blacklist for logout
- Validate token signature and expiration

### Multi-Factor Authentication (Future)

**Planned for v2.1**:
- Time-based OTP (TOTP) - Google Authenticator
- SMS-based verification
- Email confirmation
- Biometric on mobile

---

## Data Encryption

### In Transit
- **Protocol**: HTTPS/TLS 1.2+ only
- **Certificate**: Let's Encrypt or commercial CA
- **Certificate Pinning**: Implement on mobile apps

```python
# FastAPI HTTPS enforcement
app.add_middleware(
    HTTPSRedirectMiddleware
)
```

### At Rest

**Database Encryption**:
```python
# SQLite - Enable encryption
sqlite3.connect(":memory:", uri=True, 
    uri="file:database.db?key=xxx")

# Production: Use PostgreSQL with PgCrypto extension
# CREATE EXTENSION pgcrypto;
# ALTER TABLE expenses ADD COLUMN encrypted_data BYTEA;
```

**Sensitive Field Encryption**:
```python
from cryptography.fernet import Fernet

class EncryptedField:
    def __init__(self, master_key):
        self.cipher = Fernet(master_key)
    
    def encrypt(self, plaintext):
        return self.cipher.encrypt(plaintext.encode())
    
    def decrypt(self, ciphertext):
        return self.cipher.decrypt(ciphertext).decode()
```

**Key Management**:
- Store encryption keys in secure vault (AWS Secrets Manager, HashiCorp Vault)
- Rotate keys annually
- Never commit keys to version control
- Use environment variables for local development

---

## Input Validation & Sanitization

### Data Validation
```python
from pydantic import BaseModel, EmailStr, validator

class ExpenseInput(BaseModel):
    amount: float
    description: str
    category: str
    date: datetime
    
    @validator('amount')
    def validate_amount(cls, v):
        if v <= 0 or v > 1_000_000:
            raise ValueError('Invalid amount')
        return v
    
    @validator('description')
    def validate_description(cls, v):
        if len(v) > 500 or '<script>' in v.lower():
            raise ValueError('Invalid description')
        return v
```

### SQL Injection Prevention
```python
# ✅ SAFE - Using ORM parameterized queries
expenses = db.query(Expense).filter(
    Expense.user_id == user_id
).all()

# ❌ UNSAFE - String concatenation (NEVER do this)
# query = f"SELECT * FROM expenses WHERE user_id = {user_id}"
```

### XSS Prevention
```python
from html import escape

def sanitize_input(user_input):
    # Remove HTML tags
    safe_input = escape(user_input)
    return safe_input
```

### CSRF Protection
```python
from fastapi_csrf_protect import CsrfProtect

@app.post("/expenses/")
async def create_expense(
    data: ExpenseInput,
    csrf_protect: CsrfProtect = Depends()
):
    await csrf_protect.validate_csrf(request)
    # Process expense
```

---

## Rate Limiting & DDoS Protection

### Implementation
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.get("/expenses/")
@limiter.limit("100/minute")
async def get_expenses(request: Request):
    # Returns 429 (Too Many Requests) if exceeded
    pass
```

### Rate Limits by Endpoint
| Endpoint | Limit | Window |
|----------|-------|--------|
| /auth/login | 5 | 5 minutes |
| /expenses/ | 100 | 1 minute |
| /upload/ | 10 | 1 hour |
| /intelligence/ingest/ | 5 | 1 hour |
| Default | 1000 | 1 hour |

### DDoS Mitigation
- CloudFlare or AWS Shield
- Geographic IP filtering
- Bot detection
- Traffic anomaly alerts

---

## API Security

### Authentication Headers
```bash
curl -H "Authorization: Bearer eyJhbGciOi..." \
  https://finora.com/api/v1/expenses/
```

### CORS Configuration
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://finora.com", "https://app.finora.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization, Content-Type"],
    max_age=600
)
```

### API Versioning
```
/api/v1/expenses/     # Current stable
/api/v2/expenses/     # New features
/api/v-beta/...       # Beta features
```

### Response Security Headers
```python
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000"
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    return response
```

---

## Logging & Monitoring

### What to Log

**Security Events**:
- Login attempts (success/failure)
- Authentication failures
- Authorization denials
- Sensitive data access
- Configuration changes
- API key usage
- Suspicious patterns

**Example**:
```python
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Log authentication attempt
logger.info(f"Login attempt: user={email}, ip={ip}, result={'success'|'failure'}")

# Log sensitive access
logger.warning(f"Risk score accessed: user={user_id}, ip={ip}, timestamp={datetime.now()}")
```

### What NOT to Log

- Passwords or hashed passwords
- API keys or tokens
- Credit card numbers
- Social security numbers
- Full bank account numbers

### Log Retention
- Development: 7 days
- Staging: 30 days
- Production: 90 days (compliance requirement)
- Archive older logs to secure storage

### Monitoring & Alerting
```python
# Alert on multiple failed login attempts
if failed_attempts > 5 in 15_minutes:
    send_alert("Possible brute force attack")
    
# Alert on unusual API access patterns
if requests_per_minute > 1000:
    send_alert("DDoS suspected")
    
# Alert on sensitive data access from new IP
if accessing_sensitive_data and new_ip:
    send_alert(f"Unusual access: user={user_id}, ip={ip}")
```

---

## Vulnerability Management

### Dependency Scanning

**Using Safety**:
```bash
pip install safety
safety check
```

**Using Dependabot** (GitHub):
- Automatic dependency update PRs
- Security vulnerability alerts
- Automated testing on updates

### Code Analysis

**Using Bandit** (Python security scanner):
```bash
pip install bandit
bandit -r app/
```

**Common Issues Detected**:
- SQL injection vulnerabilities
- Hardcoded secrets
- Insecure random number generation
- Use of dangerous functions

### Regular Security Audits

- **Frequency**: Quarterly
- **Scope**: Code review, dependency audit, vulnerability scan
- **Coverage**: 100% of critical components
- **Report**: Document findings and remediation timeline

---

## Compliance & Regulations

### GDPR Compliance

**Right to Access**:
```python
@app.get("/user/data")
async def export_user_data(current_user: User = Depends(get_current_user)):
    """Export all user data in portable format"""
    data = {
        "profile": current_user.to_dict(),
        "expenses": [e.to_dict() for e in current_user.expenses],
        # ... all user data
    }
    return FileResponse("user_data.json")
```

**Right to Deletion**:
```python
@app.delete("/user/data")
async def delete_user_data(current_user: User = Depends(get_current_user)):
    """Permanently delete user and all associated data"""
    # Delete from all tables
    db.delete(current_user)
    db.commit()
    # Log deletion for compliance audit
    logger.info(f"User {current_user.id} deleted on {datetime.now()}")
```

**Data Processing Agreement**: Required with any cloud providers

### PCI DSS (Credit Card Data)

- **Current Status**: No credit card storage
- **If Implemented**:
  - Use tokenization (Stripe, Square)
  - Never store full card numbers
  - Secure transmission only
  - Regular penetration testing

### Financial Data Protection

- Monthly backups (offline)
- Disaster recovery plan
- 99.9% uptime SLA
- Audit trails for all transactions

---

## Incident Response Plan

### Severity Levels

| Level | Impact | Response Time | Example |
|-------|--------|---------------|---------|
| Critical | Service down, data breach | 15 min | Server compromise |
| High | Degraded service, data exposure | 1 hour | API vulnerability |
| Medium | Minor issues, security concern | 4 hours | Weak validation |
| Low | Documentation, cleanup | 24 hours | Typo in logs |

### Incident Response Steps

1. **Detection** (automated alerts)
2. **Containment** (isolate affected systems)
3. **Investigation** (root cause analysis)
4. **Eradication** (fix vulnerability)
5. **Recovery** (restore service)
6. **Lessons Learned** (document & improve)

### Post-Incident

- Update security procedures
- Audit code for similar issues
- Notify users if data exposed
- File incident report
- Track metrics for improvement

---

## Third-Party Security

### Vendor Assessment
- Security questionnaire
- SOC2 compliance verification
- Data processing agreements
- Regular audit updates

### Third-Party Security Tools
- **Monitoring**: New Relic, DataDog
- **Secret Management**: AWS Secrets Manager
- **Code Analysis**: SonarQube
- **Penetration Testing**: BugCrowd, HackerOne
- **Email Security**: Have I Been Pwned API

---

## Security Checklist

### Development
- [ ] Input validation on all endpoints
- [ ] SQL injection prevention (ORM usage)
- [ ] XSS prevention (output encoding)
- [ ] CORS properly configured
- [ ] No sensitive data in logs
- [ ] Error messages don't leak info
- [ ] Secrets in environment variables

### Deployment
- [ ] HTTPS/TLS enabled
- [ ] Security headers configured
- [ ] Rate limiting enabled
- [ ] Database encryption enabled
- [ ] Backups configured
- [ ] Monitoring/alerting active
- [ ] Audit logs enabled

### Runtime
- [ ] Regular dependency updates
- [ ] Security scans automated
- [ ] Log review (daily/weekly)
- [ ] Alert monitoring (24/7)
- [ ] Incident response plan ready
- [ ] Backup restoration tested
- [ ] Disaster recovery tested

---

## Reporting Security Issues

### Responsible Disclosure

**DO NOT** open public GitHub issues for security vulnerabilities.

**Instead**:
1. Email: security@finora.com
2. Include: Vulnerability description, proof of concept, impact
3. Allow: 90 days for remediation before public disclosure
4. Reward: Bug bounty program (TBD)

### Acknowledgments

We thank the security researchers who responsibly disclose vulnerabilities.

---

## Security Resources

### Internal
- Security training (annual)
- Code review guidelines
- Incident playbooks
- Compliance documentation

### External
- OWASP Top 10: owasp.org/www-project-top-ten
- CWE Top 25: cwe.mitre.org
- NIST Cybersecurity Framework: nist.gov
- PCI DSS: pcisecuritystandards.org

---

## Acknowledgments

- OWASP for security guidelines
- FastAPI for secure defaults
- Python security community
- All security researchers

---

**Last Updated**: February 17, 2026
**Version**: 2.0.0
**Review Cycle**: Quarterly
**Next Review**: May 17, 2026

---

## Questions?

For security questions, contact: security@finora.com
