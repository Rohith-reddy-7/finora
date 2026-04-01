from fastapi import APIRouter, UploadFile, Depends, HTTPException, Body
import pandas as pd
import logging
import re
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.ai_advisor import categorize_text, extract_amount_from_text, get_category_suggestions, learn_from_user_category
from app.models.expense import Expense
from app.services.auth_service import get_current_user
from app.services.ocr_engine import extract_text
from app.services.transaction_parser import parse_statement, ParsedTransaction
from datetime import date, datetime, time
from typing import Optional, List

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/upload", tags=["Upload"])


def parse_phonepe_statement(text: str) -> list:
    """
    Parse PhonePe statement text and extract individual transactions.
    Flexible parser that handles various PhonePe PDF formats.
    Returns list of transaction dictionaries with fallback parsing.
    """
    transactions = []
    lines = text.split('\n')
    
    current_txn = {}
    merchant_keywords = ['Paid to', 'Received from', 'Transferred to', 'Received', 'Payment to', 'UPI to']
    
    for i, line in enumerate(lines):
        line = line.strip()
        
        if not line:
            continue
        
        # Try to detect date patterns (multiple formats)
        # Format 1: "Feb 19, 2026" or "19 Feb 2026"
        # Format 2: "2026-02-19" or "02/19/2026"
        date_pattern = r'(\d{1,2}[-/]\d{1,2}[-/]\d{4}|\d{4}[-/]\d{1,2}[-/]\d{1,2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})'
        if re.search(date_pattern, line):
            # Save previous transaction if valid
            if current_txn and 'amount' in current_txn:
                if 'description' not in current_txn:
                    current_txn['description'] = 'PhonePe Transaction'
                transactions.append(current_txn)
            current_txn = {'date': line}
            continue
        
        # Try to find merchant/description from various patterns
        for keyword in merchant_keywords:
            if keyword.lower() in line.lower():
                # Extract merchant name
                parts = re.split(re.escape(keyword), line, flags=re.IGNORECASE)
                if len(parts) > 1:
                    merchant = parts[-1].strip()
                    # Remove extra noise (UPI IDs, phone numbers, etc)
                    merchant = re.sub(r'[\+\d]{10,}', '', merchant).strip()
                    if merchant and len(merchant) > 2 and len(merchant) < 100:
                        current_txn['description'] = merchant
                        if 'Received' in keyword:
                            current_txn['type'] = 'income'
                        else:
                            current_txn['type'] = 'expense'
                break
        
        # Extract amount - very flexible matching
        # Look for rupee symbol, dollar sign, or just numbers that might be amounts
        amount_patterns = [
            r'[₹]\s*(\d+(?:,\d{3})*(?:\.\d{2})?)',  # ₹1,234.56
            r'\$\s*(\d+(?:,\d{3})*(?:\.\d{2})?)',   # $1,234.56
            r'(?:amount|debit|credit|paid|spent)[:\s]*(?:Rs\.?|₹)?\s*(\d+(?:,\d{3})*(?:\.\d{2})?)',  # amount: ₹500
        ]
        
        for pattern in amount_patterns:
            matches = re.findall(pattern, line, re.IGNORECASE)
            if matches:
                for amount_str in matches:
                    try:
                        # Clean up amount string (remove commas)
                        amount_clean = amount_str.replace(',', '').strip()
                        amount = float(amount_clean)
                        
                        # Validate: 1 to 999,999,999 (flexible range)
                        if 1 <= amount <= 999999999 and amount not in [current_txn.get('amount')]:
                            current_txn['amount'] = amount
                            break  # Use first valid amount found
                    except (ValueError, IndexError):
                        pass
    
    # Add last transaction if valid
    if current_txn and 'amount' in current_txn:
        if 'description' not in current_txn:
            current_txn['description'] = 'PhonePe Transaction'
        if 'type' not in current_txn:
            current_txn['type'] = 'expense'
        transactions.append(current_txn)
    
    return transactions


@router.post("/statement")
async def upload_statement(file: UploadFile, db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    """Upload CSV statement with transactions."""
    try:
        logger.info(f"📥 Uploading statement file: {file.filename}")
        
        # Validate file type
        if not file.filename.lower().endswith('.csv'):
            raise HTTPException(400, "Invalid file format. Please upload a CSV file.")
        
        df = pd.read_csv(file.file)
        logger.info(f"📊 CSV loaded with {len(df)} rows and columns: {list(df.columns)}")
        
        # Normalize column names (lowercase)
        df.columns = [col.lower().strip() for col in df.columns]
        
        saved = []
        uncategorized = []
        batch_size = 50  # Batch commit every 50 rows

        for idx, row in df.iterrows():
            try:
                # Extract values with flexible column handling
                description = None
                amount = None
                date_val = None
                
                # Try different column name variations
                for col in ['description', 'desc', 'memo', 'detail', 'transaction']:
                    if col in df.columns:
                        description = str(row[col]).strip() if pd.notna(row[col]) else None
                        if description:
                            break
                
                for col in ['amount', 'value', 'sum', 'total']:
                    if col in df.columns and pd.notna(row[col]):
                        try:
                            amount = float(str(row[col]).replace(',', '').strip())
                            break
                        except:
                            pass
                
                for col in ['date', 'transaction_date', 'txn_date']:
                    if col in df.columns:
                        date_val = row[col]
                        break
                
                # Validate required fields
                if not description or description == 'nan':
                    logger.warning(f"Skipping row {idx}: no description")
                    continue
                
                if amount is None or amount <= 0:
                    logger.warning(f"Skipping row {idx}: invalid amount {amount}")
                    continue
                
                # Parse date
                try:
                    if date_val and pd.notna(date_val):
                        parsed_date = pd.to_datetime(date_val).date()
                    else:
                        parsed_date = date.today()
                except:
                    parsed_date = date.today()
                
                category = categorize_text(description)
                is_uncategorized = (category == 'Uncategorized')
                
                txn = Expense(
                    user_id=current_user,
                    amount=amount,
                    category=category,
                    description=description,
                    type="expense",
                    source="csv_upload",
                    date=parsed_date,
                    is_flagged=is_uncategorized,
                    user_confirmed=False
                )
                db.add(txn)
                saved.append(txn)
                
                logger.info(f"✅ Row {idx}: {description} - {amount} ({category})")
                
                if is_uncategorized:
                    uncategorized.append({
                        'description': description,
                        'amount': amount,
                        'date': str(parsed_date)
                    })
                
                # Batch commit every N rows for performance
                if len(saved) % batch_size == 0:
                    db.commit()
                    logger.info(f"💾 Batch committed: {len(saved)} transactions so far")
                    
            except Exception as e:
                logger.error(f"Error processing row {idx}: {str(e)}", exc_info=True)
                continue

        # Final commit for remaining rows
        db.commit()
        logger.info(f"✅ Imported {len(saved)} transactions from statement ({len(uncategorized)} need review)")
        return {
            "inserted": len(saved), 
            "message": f"Successfully imported {len(saved)} transactions",
            "total_rows": len(df),
            "skipped": len(df) - len(saved),
            "uncategorized_count": len(uncategorized),
            "next_action": f"📋 {len(uncategorized)} transactions need categorization - please review with AI Assistant" if uncategorized else "✅ All transactions categorized successfully!"
        }
    except pd.errors.ParserError as e:
        logger.error(f"❌ CSV parsing error: {str(e)}")
        raise HTTPException(400, f"Invalid CSV format: {str(e)}")
    except Exception as e:
        logger.error(f"❌ Error uploading statement: {str(e)}")
        raise HTTPException(400, f"Failed to upload statement: {str(e)}")

@router.post("/receipt")
async def upload_receipt(
    file: UploadFile, 
    amount: Optional[float] = None,
    category: Optional[str] = "Shopping",
    description: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
):
    """Upload receipt PDF or image and extract transaction details."""
    try:
        logger.info(f"📥 Uploading receipt: {file.filename}")
        
        # Save file for processing
        content = await file.read()
        
        # Extract text from image/PDF
        text = extract_text(content)
        logger.info(f"📖 Extracted text: {text[:200]}...")
        
        # Try to extract amount from text if not provided
        extracted_amount = amount or extract_amount_from_text(text)
        
        # Create expense from extracted data
        expense_category = category or categorize_text(description or text)
        is_uncategorized = (expense_category == 'Uncategorized')
        
        expense_obj = Expense(
            user_id=current_user,
            amount=extracted_amount or 0.0,
            category=expense_category,
            description=description or text[:200] if text else "Receipt uploaded",
            type="expense",
            source="receipt_upload",
            date=date.today(),
            is_flagged=is_uncategorized,
            user_confirmed=False
        )
        
        db.add(expense_obj)
        db.commit()
        db.refresh(expense_obj)
        
        logger.info(f"✅ Receipt processed and saved as expense ID {expense_obj.id}")
        return {
            "extracted_text": text[:500] if text else "No text extracted",
            "expense_id": expense_obj.id,
            "message": "Receipt processed successfully",
            "category": expense_category,
            "amount": extracted_amount or 0.0,
            "needs_review": is_uncategorized,
            "next_action": "Please review and confirm the category through AI Assistant" if is_uncategorized else "Category confirmed automatically"
        }
    except Exception as e:
        logger.error(f"❌ Error uploading receipt: {str(e)}")
        raise HTTPException(400, f"Failed to process receipt: {str(e)}")

@router.post("/pdf")
async def upload_pdf(
    file: UploadFile,
    amount: Optional[float] = None,
    category: Optional[str] = None,
    description: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
):
    """Upload PDF (statement, invoice, receipt) and extract transaction details."""
    try:
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(400, "File must be a PDF")
        
        logger.info(f"📥 Uploading PDF: {file.filename}")
        
        # Read file content
        content = await file.read()
        
        # Extract text from PDF
        text = extract_text(content)
        logger.info(f"📖 Extracted {len(text)} chars from PDF")
        
        # Auto-detect document type
        text_lower = text.lower()
        
        # ✅ CHECK: Validate text extraction succeeded
        if "unable to extract" in text_lower or "permission" in text_lower or len(text.strip()) < 100:
            logger.warning(f"⚠️  Poor text extraction: {text[:200]}")
            raise HTTPException(400, f"Could not extract text from PDF properly. Error: {text[:200]}. Please ensure the PDF is not encrypted and has readable text.")
        
        logger.info(f"✅ Text extraction successful: {len(text)} chars extracted")
        
        # ✅ IMPORTANT: If PhonePe detected, use PhonePe transaction parser
        if "phonepe" in text_lower or "upi" in text_lower:
            logger.info("🔍 Detected PhonePe statement - parsing individual transactions")
            logger.info(f"📄 Full extracted text length: {len(text)} chars")
            logger.info(f"📄 Text preview: {text[:500]}...")
            
            parsed_transactions: List[ParsedTransaction] = parse_statement(text, 'phonepe')
            logger.info(f"💳 Found {len(parsed_transactions)} transactions in PhonePe statement")
            
            if not parsed_transactions or len(parsed_transactions) == 0:
                logger.error("❌ No transactions found in PhonePe statement after parsing")
                logger.error(f"Extracted text was: {text[:1000]}")
                raise HTTPException(400, f"⚠️  Could not parse any transactions from PhonePe statement.\n\nText extracted:\n{text[:500]}\n\nPlease ensure the PDF contains transaction data and try uploading again.")
            
            # Process transactions
            saved = []
            uncategorized = []
            details = []
            
            for txn in parsed_transactions:
                try:
                    merchant_name = (txn.merchant or '').strip()
                    merchant_clean = merchant_name
                    
                    # Clean merchant name
                    prefixes_to_remove = ['Paid to', 'paid to', 'Received from', 'received from', 'Payment to', 'Sent to', 'UPI to']
                    for prefix in prefixes_to_remove:
                        if merchant_clean.lower().startswith(prefix.lower()):
                            merchant_clean = merchant_clean[len(prefix):].strip()
                            break
                    
                    noise_words = ['debit', 'credit', 'upi', 'payment', 'transfer']
                    if not merchant_clean or len(merchant_clean) < 3 or merchant_clean.lower() in noise_words:
                        merchant_clean = ''
                    
                    # Create descriptive text
                    if merchant_clean and len(merchant_clean) > 2:
                        if txn.type == 'credit':
                            description_text = f"Received from {merchant_clean}"
                        else:
                            description_text = f"Paid to {merchant_clean}"
                        merchant_name = merchant_clean
                    else:
                        raw_desc = (txn.description or '').strip()
                        for prefix in prefixes_to_remove:
                            if raw_desc.lower().startswith(prefix.lower()):
                                raw_desc = raw_desc[len(prefix):].strip()
                                break
                        
                        if raw_desc and len(raw_desc) > 3 and raw_desc.lower() not in noise_words:
                            description_text = f"Paid to {raw_desc}" if txn.type != 'credit' else f"Received from {raw_desc}"
                            merchant_name = raw_desc
                        else:
                            description_text = 'PhonePe Transaction'
                            merchant_name = 'Unknown'
                    
                    amount_val = txn.amount
                    
                    if amount_val <= 0:
                        logger.warning(f"Skipping transaction with invalid amount: {amount_val}")
                        continue
                    
                    txn_type = 'income' if txn.type == 'credit' else 'expense'
                    
                    # Auto-categorize
                    if txn_type == 'income':
                        category_val = 'Salary'
                        confidence = 0.95
                    else:
                        category_val = categorize_text(description_text)
                        confidence = 0.7
                    
                    is_uncategorized = (category_val == 'Uncategorized')
                    
                    # Create expense entry
                    expense_obj = Expense(
                        user_id=current_user,
                        amount=amount_val,
                        category=category_val,
                        description=description_text,
                        type=txn_type,
                        source="phonepe_upload",
                        date=txn.date or date.today(),
                        is_flagged=is_uncategorized,
                        user_confirmed=False
                    )
                    
                    db.add(expense_obj)
                    saved.append(expense_obj)
                    
                    logger.info(f"✅ Transaction: {description_text} - ₹{amount_val} ({category_val})")
                    
                    if is_uncategorized:
                        uncategorized.append({
                            'description': description_text,
                            'amount': amount_val,
                            'date': str(txn.date) if txn.date else str(date.today())
                        })
                    
                    details.append({
                        'description': description_text,
                        'amount': amount_val,
                        'category': category_val,
                        'date': str(txn.date) if txn.date else str(date.today())
                    })
                
                except Exception as e:
                    logger.error(f"Error processing transaction: {str(e)}")
                    continue
            
            db.commit()
            logger.info(f"✅ Imported {len(saved)} transactions from PhonePe statement")
            
            return {
                "success": True,
                "document_type": "PhonePe Statement",
                "inserted": len(saved),
                "message": f"✅ Successfully imported {len(saved)} transactions from PhonePe statement",
                "total_transactions": len(parsed_transactions),
                "uncategorized_count": len(uncategorized),
                "transactions": details,
                "next_action": f"📋 {len(uncategorized)} transactions need categorization - please review with AI Assistant" if uncategorized else "✅ All transactions categorized successfully!"
            }
        
        # For non-PhonePe PDFs, create single expense entry
        if "statement" in text_lower or "bank" in text_lower:
            default_category = "Finance"
            doc_type = "Bank Statement"
        elif "invoice" in text_lower or "bill" in text_lower:
            default_category = "Utilities"
            doc_type = "Invoice"
        else:
            default_category = "Shopping"
            doc_type = "Receipt"
        
        expense_category = category or categorize_text(description or text) or default_category
        is_uncategorized = (expense_category == 'Uncategorized')
        final_description = description or f"{doc_type}: {text[:150]}"
        
        # Create expense entry
        expense_obj = Expense(
            user_id=current_user,
            amount=amount or 0.0,
            category=expense_category,
            description=final_description,
            type="expense",
            source="pdf_upload",
            date=date.today(),
            is_flagged=is_uncategorized,
            user_confirmed=False
        )
        
        db.add(expense_obj)
        db.commit()
        db.refresh(expense_obj)
        
        logger.info(f"✅ PDF processed as {doc_type} and saved as expense ID {expense_obj.id}")
        return {
            "extracted_text": text[:500] if text else "No text found in PDF",
            "expense_id": expense_obj.id,
            "message": f"PDF processed successfully as {doc_type}",
            "document_type": doc_type,
            "category": expense_category,
            "amount": amount or 0.0,
            "needs_review": is_uncategorized,
            "next_action": "Please review and confirm the category through AI Assistant" if is_uncategorized else "Category confirmed automatically"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error processing PDF: {str(e)}")
        raise HTTPException(400, f"Failed to process PDF: {str(e)}")


@router.post("/pdf/phonepe")
async def upload_phonepe_statement(
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
):
    """
    Upload PhonePe statement PDF and parse individual transactions.
    Automatically classifies transactions as INCOME (CREDIT) or EXPENSE (DEBIT).
    Extracts: date, time, amount, merchant, transaction_id, UTR
    """
    try:
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(400, "File must be a PDF")
        
        logger.info(f"📥 Uploading PhonePe statement: {file.filename}")
        
        # Read and extract text from PDF
        content = await file.read()
        text = extract_text(content)
        
        if not text or len(text.strip()) < 50:
            logger.warning("Could not extract readable text from PDF")
            raise HTTPException(400, "Could not read the PDF file. Please upload a clearer file or check if the PDF contains text (not just images).")
        
        logger.info(f"📖 Extracted {len(text)} chars from PhonePe statement")
        
        # Use enhanced transaction parser
        parsed_transactions: List[ParsedTransaction] = parse_statement(text, 'phonepe')
        logger.info(f"🔍 Found {len(parsed_transactions)} transactions in statement")
        
        if not parsed_transactions:
            # Fallback: try to extract as CSV format (alternate format)
            try:
                import io
                df = pd.read_csv(io.StringIO(text))
                transactions = df.to_dict('records')
                if transactions:
                    logger.info(f"Fallback: Parsed {len(transactions)} transactions as CSV")
            except:
                raise HTTPException(400, "Could not parse transactions from statement. Please ensure it's a valid PhonePe statement with transaction details.")
        
        saved = []
        details = []
        uncategorized = []
        
        for txn in parsed_transactions:
            try:
                # Build a proper description that includes transaction context
                merchant_name = (txn.merchant or '').strip()
                
                # Clean merchant name - remove prefixes if already present
                merchant_clean = merchant_name
                prefixes_to_remove = ['Paid to', 'paid to', 'Received from', 'received from', 'Payment to', 'Sent to', 'UPI to']
                for prefix in prefixes_to_remove:
                    if merchant_clean.lower().startswith(prefix.lower()):
                        merchant_clean = merchant_clean[len(prefix):].strip()
                        break
                
                # Skip if merchant_clean is empty or just transaction noise
                noise_words = ['debit', 'credit', 'upi', 'payment', 'transfer']
                if not merchant_clean or len(merchant_clean) < 3 or merchant_clean.lower() in noise_words:
                    # Try to get a better description from raw text
                    merchant_clean = ''
                
                # Create descriptive text based on transaction type
                if merchant_clean and len(merchant_clean) > 2:
                    if txn.type == 'credit':
                        description = f"Received from {merchant_clean}"
                    else:
                        description = f"Paid to {merchant_clean}"
                    merchant_name = merchant_clean  # Use clean name for merchant field
                else:
                    # Fallback - use raw description or generic text
                    raw_desc = (txn.description or '').strip()
                    # Clean the raw description too
                    for prefix in prefixes_to_remove:
                        if raw_desc.lower().startswith(prefix.lower()):
                            raw_desc = raw_desc[len(prefix):].strip()
                            break
                    
                    if raw_desc and len(raw_desc) > 3 and raw_desc.lower() not in noise_words:
                        description = f"Paid to {raw_desc}" if txn.type != 'credit' else f"Received from {raw_desc}"
                        merchant_name = raw_desc
                    else:
                        description = 'PhonePe Transaction'
                        merchant_name = 'Unknown'
                
                amount = txn.amount
                
                # Validate amount
                if amount <= 0:
                    logger.warning(f"Skipping transaction with invalid amount: {amount}")
                    continue
                
                # Map debit/credit to expense/income
                txn_type = 'income' if txn.type == 'credit' else 'expense'
                
                # Auto-categorize based on transaction type and description
                if txn_type == 'income':
                    category = 'Salary'
                    confidence = 0.95
                    suggestions = [('Salary', 0.95), ('Other Income', 0.5)]
                    is_uncategorized = False
                else:
                    # Use AI to categorize expense with suggestions
                    category = categorize_text(description)
                    suggestions = get_category_suggestions(description)
                    confidence = suggestions[0][1] if suggestions else 0.5
                    # Use 75% confidence threshold as specified
                    is_uncategorized = (category == 'Uncategorized' or confidence < 0.75)
                
                # Use parsed date or today
                parsed_date = txn.date or date.today()
                
                # Create expense entry with enhanced fields
                expense_obj = Expense(
                    user_id=current_user,
                    amount=float(amount),
                    category=category,
                    description=description,
                    type=txn_type,
                    source="phonepe_statement",
                    date=parsed_date,
                    transaction_time=txn.time,
                    transaction_id=txn.transaction_id,
                    utr=txn.utr,
                    merchant=txn.merchant,
                    ai_suggested_category=category if not is_uncategorized else None,
                    ai_confidence=confidence,
                    is_flagged=is_uncategorized,
                    user_confirmed=False
                )
                
                db.add(expense_obj)
                saved.append(expense_obj)
                
                # Add to details with full transaction info
                detail_item = {
                    'id': None,
                    'description': description,
                    'amount': amount,
                    'type': txn_type,
                    'category': category,
                    'date': str(parsed_date),
                    'time': txn.time.isoformat() if txn.time else None,
                    'transaction_id': txn.transaction_id,
                    'utr': txn.utr,
                    'merchant': txn.merchant,
                    'confidence': confidence,
                    'is_uncategorized': is_uncategorized,
                    'suggestions': [{'category': cat, 'confidence': conf} for cat, conf in suggestions]
                }
                details.append(detail_item)
                
                if is_uncategorized:
                    uncategorized.append(detail_item)
                
            except Exception as e:
                logger.error(f"Error processing transaction: {str(e)}")
                continue
        
        db.commit()
        
        # Update transaction details with their new IDs
        for i, obj in enumerate(saved):
            if i < len(details):
                details[i]['id'] = obj.id
        
        logger.info(f"✅ Imported {len(saved)} transactions from PhonePe statement ({len(uncategorized)} need review)")
        
        return {
            "message": f"Successfully imported {len(saved)} transactions from PhonePe statement",
            "total_transactions": len(parsed_transactions),
            "imported": len(saved),
            "skipped": len(parsed_transactions) - len(saved),
            "uncategorized_count": len(uncategorized),
            "transactions": details,
            "uncategorized_transactions": uncategorized,
            "next_action": f"📋 {len(uncategorized)} transactions need categorization - please review with AI Assistant" if uncategorized else "✅ All transactions categorized successfully!",
            "breakdown": {
                "income": sum(1 for d in details if d['type'] == 'income'),
                "expenses": sum(1 for d in details if d['type'] == 'expense'),
                "uncategorized": len(uncategorized),
                "total_amount": sum(d['amount'] for d in details)
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error processing PhonePe statement: {str(e)}")
        raise HTTPException(400, f"Failed to process PhonePe statement: {str(e)}")


@router.get("/uncategorized")
async def get_uncategorized_transactions(db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    """
    Fetch all uncategorized transactions for the user.
    These are transactions flagged during import that need manual review.
    """
    try:
        # Get uncategorized transactions (flagged or with Uncategorized category)
        uncategorized = db.query(Expense).filter(
            Expense.user_id == current_user,
            (Expense.is_flagged == True) | (Expense.category == 'Uncategorized'),
            Expense.user_confirmed == False
        ).order_by(Expense.created_at.desc()).all()
        
        logger.info(f"📋 Found {len(uncategorized)} uncategorized transactions for user {current_user}")
        
        return {
            "count": len(uncategorized),
            "transactions": [{
                "id": txn.id,
                "description": txn.description,
                "amount": txn.amount,
                "type": txn.type,
                "category": txn.category,
                "date": str(txn.date),
                "source": txn.source,
                "confidence": txn.ai_confidence or 0.0,
                "created_at": txn.created_at.isoformat()
            } for txn in uncategorized]
        }
    except Exception as e:
        logger.error(f"❌ Error fetching uncategorized transactions: {str(e)}")
        raise HTTPException(400, f"Failed to fetch uncategorized transactions: {str(e)}")


@router.post("/confirm-category/{transaction_id}")
async def confirm_transaction_category(
    transaction_id: int,
    body: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user)
):
    """
    User confirms or updates the category for a transaction.
    This teaches the AI assistant what the correct category is.
    
    Expected body: { "category": "Category Name" }
    """
    try:
        # Extract category from request body
        category = body.get('category', '').strip()
        
        if not category:
            raise HTTPException(400, "Category is required")
        
        # Find the transaction
        txn = db.query(Expense).filter(
            Expense.id == transaction_id,
            Expense.user_id == current_user
        ).first()
        
        if not txn:
            raise HTTPException(404, "Transaction not found")
        
        # Learn from this confirmation to improve future categorization
        learn_from_user_category(txn.description, category)
        
        # Update with user-confirmed category
        old_category = txn.category
        txn.category = category
        txn.user_confirmed = True
        txn.is_flagged = False
        txn.ai_suggested_category = category
        
        db.commit()
        db.refresh(txn)
        
        logger.info(f"✅ Transaction {transaction_id} categorized: {old_category} → {category} (learned for future)")
        
        return {
            "message": f"Transaction categorized as '{category}'",
            "transaction_id": txn.id,
            "category": txn.category,
            "user_confirmed": txn.user_confirmed,
            "previous_category": old_category,
            "learning_status": "AI will use this to improve future categorizations"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error confirming transaction category: {str(e)}")
        raise HTTPException(400, f"Failed to confirm category: {str(e)}")


@router.get("/uncategorized/count")
async def get_uncategorized_count(db: Session = Depends(get_db), current_user: int = Depends(get_current_user)):
    """Get count of uncategorized transactions requiring review"""
    try:
        count = db.query(Expense).filter(
            Expense.user_id == current_user,
            (Expense.is_flagged == True) | (Expense.category == 'Uncategorized'),
            Expense.user_confirmed == False
        ).count()
        
        return {"uncategorized_count": count}
    except Exception as e:
        logger.error(f"❌ Error getting uncategorized count: {str(e)}")
        raise HTTPException(400, f"Failed to get count: {str(e)}")
