"""
Enhanced Transaction Parser for Bank Statements and Financial Documents
Extracts: date, time, amount, merchant, transaction_id, UTR, type (debit/credit)
"""

import re
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, time
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ParsedTransaction:
    """Standardized transaction data structure."""
    date: Optional[datetime.date]
    time: Optional[time]
    amount: float
    type: str  # 'debit' or 'credit'
    merchant: str
    description: str
    transaction_id: Optional[str]
    utr: Optional[str]
    raw_text: str


class TransactionParser:
    """
    Advanced parser for extracting transaction details from various bank statement formats.
    Supports: PhonePe, Google Pay, Bank statements (HDFC, ICICI, SBI, etc.)
    """
    
    # Date patterns
    DATE_PATTERNS = [
        # Feb 19, 2026
        (r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})', '%b %d %Y'),
        # 19 Feb 2026
        (r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4})', '%d %b %Y'),
        # 19/02/2026 or 19-02-2026
        (r'(\d{1,2}[/-]\d{1,2}[/-]\d{4})', '%d/%m/%Y'),
        # 2026-02-19
        (r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})', '%Y/%m/%d'),
    ]
    
    # Time patterns
    TIME_PATTERNS = [
        # 14:30 or 14:30:00
        (r'(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(AM|PM|am|pm)?', '24h'),
        # 2:30 PM
        (r'(\d{1,2}):(\d{2})\s*(AM|PM)', '12h'),
    ]
    
    # Transaction ID patterns
    TXN_ID_PATTERNS = [
        r'(?:Txn\s*ID|Transaction\s*ID|Ref\s*No|Reference)[:\s]+([A-Z0-9]{10,25})',
        r'(?:Txn|Transaction)\s*#?[:\s]+([A-Z0-9]{8,20})',
        r'(?:Ref|Reference)[:\s#]+([A-Z0-9]{10,20})',
    ]
    
    # UTR patterns (Unique Transaction Reference - India specific)
    UTR_PATTERNS = [
        r'(?:UTR|utr)[:\s]+([A-Z0-9]{16,22})',
        r'(?:UPI\s*Ref|UPI\s*Reference)[:\s]+([A-Z0-9]{12,20})',
        r'(?:RRN|rrn)[:\s]+([0-9]{12})',
    ]
    
    # Amount patterns
    AMOUNT_PATTERNS = [
        # ₹1,234.56 or Rs. 1,234.56
        r'[₹Rs\.\s]*([0-9,]+\.?\d{0,2})',
        # Amount with debit/credit indicator
        r'(?:Amount|Amt)[:\s]+[₹Rs\.\s]*([0-9,]+\.?\d{0,2})',
    ]
    
    # Merchant/Description patterns
    MERCHANT_KEYWORDS = [
        'Paid to', 'Received from', 'Transferred to', 'Payment to',
        'UPI to', 'UPI from', 'To:', 'From:', 'Merchant:', 'Payee:',
        'Sent to', 'Money sent to', 'Money received from'
    ]
    
    # Transaction type indicators
    DEBIT_INDICATORS = [
        'paid', 'debit', 'dr', 'sent', 'payment to', 'purchase',
        'withdrawal', 'spent', 'deducted', 'charged'
    ]
    
    CREDIT_INDICATORS = [
        'received', 'credit', 'cr', 'refund', 'cashback', 'incoming',
        'deposited', 'added', 'credited'
    ]
    
    def __init__(self):
        self.compiled_patterns = self._compile_patterns()
    
    def _compile_patterns(self) -> Dict:
        """Compile regex patterns for performance."""
        return {
            'txn_ids': [re.compile(p, re.IGNORECASE) for p in self.TXN_ID_PATTERNS],
            'utrs': [re.compile(p, re.IGNORECASE) for p in self.UTR_PATTERNS],
            'amounts': [re.compile(p, re.IGNORECASE) for p in self.AMOUNT_PATTERNS],
        }
    
    def parse_phonepe_statement(self, text: str) -> List[ParsedTransaction]:
        """
        Parse PhonePe statement text and extract transactions.
        Handles multiple PhonePe PDF formats including tabular data.
        """
        transactions = []
        lines = text.split('\n')
        
        # PhonePe statements often have transactions in these formats:
        # Format 1: "Feb 19, 2026 | Paid to Merchant | ₹500.00 | DEBIT"
        # Format 2: Date on one line, details on following lines
        # Format 3: Tabular format with columns
        
        # First, try to find all amounts with their context
        all_amounts = self._extract_all_amounts_from_text(text)
        logger.info(f"Found {len(all_amounts)} potential transaction amounts")
        
        # Method 1: Pattern-based extraction for PhonePe specific formats
        # Look for patterns like "Paid to X" followed by amount
        # NOTE: Updated to handle corrupted currency symbols (₹ → ■ or other chars)
        phonepe_patterns = [
            # "Paid to MERCHANT_NAME ... ₹AMOUNT" (with possible symbol corruption)
            r'(?:Paid to|Payment to|Sent to|UPI to)\s+(.+?)[\s\n]*[₹♦■\W]\s*([\d,]+(?:\.\d{2})?)',
            # "Received from MERCHANT_NAME ... ₹AMOUNT" (with possible symbol corruption)
            r'(?:Received from|Money from|UPI from)\s+(.+?)[\s\n]*[₹♦■\W]\s*([\d,]+(?:\.\d{2})?)',
            # "MERCHANT_NAME DEBIT/CREDIT ₹AMOUNT" (with possible symbol corruption)
            r'([A-Za-z][A-Za-z\s&\-\.]+?)\s+(?:DEBIT|CREDIT)\s+[₹♦■\W]\s*([\d,]+(?:\.\d{2})?)',
            # "MERCHANT_NAME AMOUNT DEBIT/CREDIT" (amount before type)
            r'([A-Za-z][A-Za-z\s&\-\.]+?)[₹♦■\W]\s*([\d,]+(?:\.\d{2})?)\s+(?:DEBIT|CREDIT)',
        ]
        
        for pattern in phonepe_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                merchant = match.group(1).strip()
                amount_str = match.group(2).replace(',', '')
                try:
                    amount = float(amount_str)
                    if 1 <= amount <= 999999999:
                        # Determine transaction type
                        context = text[max(0, match.start()-50):min(len(text), match.end()+50)].lower()
                        is_credit = any(word in context for word in ['received', 'credit', 'cr', 'refund', 'cashback'])
                        txn_type = 'credit' if is_credit else 'debit'
                        
                        # Extract date from nearby context
                        date_match = self._extract_date(context)
                        
                        txn = ParsedTransaction(
                            date=date_match,
                            time=self._extract_time(context),
                            amount=amount,
                            type=txn_type,
                            merchant=self._clean_merchant_name(merchant) or merchant,
                            description=merchant,
                            transaction_id=self._extract_transaction_id(context),
                            utr=self._extract_utr(context),
                            raw_text=match.group(0)
                        )
                        transactions.append(txn)
                except ValueError:
                    continue
        
        # Method 2: Line-by-line analysis for tabular formats
        if len(transactions) < 2:
            transactions = self._parse_phonepe_tabular(lines)
        
        # Method 3: Block-based parsing as fallback
        if len(transactions) < 2:
            transactions = self._parse_phonepe_blocks(lines)
        
        # Deduplicate transactions based on amount and merchant
        transactions = self._deduplicate_transactions(transactions)
        
        logger.info(f"Parsed {len(transactions)} transactions from PhonePe statement")
        return transactions
    
    def _extract_all_amounts_from_text(self, text: str) -> List[Dict]:
        """Extract all potential transaction amounts from text with context."""
        amounts = []
        
        # Multiple patterns to handle currency symbol corruption/encoding issues:
        # 1. Rupee symbol (various encodings) followed by amount
        # 2. "Rs" followed by amount
        # 3. Just numeric pattern preceded by currency indicators or in specific contexts
        
        amount_patterns = [
            # Standard: ₹1,234.56
            r'[₹♦■]\s*([\d,]+\.?\d{0,2})',
            # Any corrupted symbol before digits
            r'[\s\W]\s*([\d,]+\.?\d{0,2})(?:\s*(?:DEBIT|CREDIT|debit|credit|Type))',
            # Rs. or RS followed by amount
            r'(?:Rs\.?|RS\.?)\s*([\d,]+\.?\d{0,2})',
            # Amount with K suffix (e.g., 1.5K = 1500)
            r'([\d,]+\.?\d{0,2})\s*K(?:\s|$|[^\d])',
        ]
        
        for pattern in amount_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                try:
                    amount_str = match.group(1).replace(',', '').strip()
                    if not amount_str or amount_str.count('.') > 1:
                        continue
                    
                    amount = float(amount_str)
                    
                    # Handle K suffix (e.g., 1.5K)
                    if 'K' in match.group(0).upper():
                        amount = amount * 1000
                    
                    # Filter reasonable transaction amounts (₹1 to ₹50 lakh)
                    if 1 <= amount <= 5000000:
                        context_start = max(0, match.start() - 100)
                        context_end = min(len(text), match.end() + 50)
                        context = text[context_start:context_end]
                        
                        # Avoid duplicates
                        is_duplicate = any(
                            abs(a['amount'] - amount) < 0.01 and 
                            abs(a['position'] - match.start()) < 20
                            for a in amounts
                        )
                        
                        if not is_duplicate:
                            amounts.append({
                                'amount': amount,
                                'position': match.start(),
                                'context': context,
                                'pattern': pattern
                            })
                except (ValueError, IndexError, AttributeError):
                    continue
        
        # Sort by position to maintain order
        amounts = sorted(amounts, key=lambda x: x['position'])
        return amounts
    
    def _parse_phonepe_tabular(self, lines: List[str]) -> List[ParsedTransaction]:
        """Parse PhonePe statement in tabular format."""
        transactions = []
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip empty lines
            if not line:
                i += 1
                continue
            
            # Look for date patterns that might start a transaction
            date_match = self._extract_date(line)
            
            if date_match:
                # Found a potential transaction start
                # Gather the next few lines to build context
                context_lines = [line]
                j = i + 1
                while j < len(lines) and j < i + 5:
                    next_line = lines[j].strip()
                    if next_line:
                        context_lines.append(next_line)
                        # Stop if we hit another date (next transaction)
                        if j > i and self._extract_date(next_line):
                            context_lines.pop()  # Remove the next date
                            break
                    j += 1
                
                context = ' '.join(context_lines)
                
                # Extract transaction details from context
                amount_info = self._extract_amount_with_type(context)
                
                if amount_info and amount_info['amount'] >= 1:
                    merchant = self._extract_merchant(context) or self._extract_description_from_context(context)
                    
                    txn = ParsedTransaction(
                        date=date_match,
                        time=self._extract_time(context),
                        amount=amount_info['amount'],
                        type=amount_info['type'],
                        merchant=merchant or 'Unknown',
                        description=merchant or context[:100],
                        transaction_id=self._extract_transaction_id(context),
                        utr=self._extract_utr(context),
                        raw_text=context
                    )
                    transactions.append(txn)
                    i = j  # Skip processed lines
                    continue
            
            i += 1
        
        return transactions
    
    def _parse_phonepe_blocks(self, lines: List[str]) -> List[ParsedTransaction]:
        """Parse PhonePe statement using block-based approach.
        Handles tabular formats where dates mark transaction boundaries.
        """
        transactions = []
        current_txn = {}
        prev_date = None
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            if not line:
                # Blank line - potential end of transaction block
                if current_txn and current_txn.get('amount', 0) >= 1:
                    txn = self._build_transaction(current_txn, '')
                    if txn:
                        transactions.append(txn)
                    current_txn = {}
                continue
            
            # Check for date - new transaction might be starting
            date_match = self._extract_date(line)
            
            if date_match:
                # If we have a different date than before, save previous transaction
                if prev_date and prev_date != date_match and current_txn.get('amount', 0) >= 1:
                    txn = self._build_transaction(current_txn, '')
                    if txn:
                        transactions.append(txn)
                    current_txn = {}
                
                prev_date = date_match
                
                # Initialize new transaction block
                if not current_txn:
                    current_txn = {'raw_lines': [], 'date': date_match}
                else:
                    current_txn['date'] = date_match
            
            if not current_txn:
                current_txn = {'raw_lines': []}
            
            current_txn['raw_lines'].append(line)
            
            # Extract merchant (look for "Paid to", "Received from", etc.)
            merchant = self._extract_merchant(line)
            if merchant and 'merchant' not in current_txn:
                current_txn['merchant'] = merchant
            
            # Extract description (comprehensive)
            if not current_txn.get('description'):
                if 'paid to' in line.lower() or 'received from' in line.lower() or 'payment to' in line.lower():
                    current_txn['description'] = line
            
            # Extract amount & type (with symbol corruption handling)
            amount_info = self._extract_amount_with_type(line)
            if amount_info and 'amount' not in current_txn:
                current_txn['amount'] = amount_info['amount']
                current_txn['type'] = amount_info['type']
            
            # Check  for DEBIT/CREDIT indicators  
            if 'debit' in line.lower() and 'type' not in current_txn:
                current_txn['type'] = 'debit'
            elif 'credit' in line.lower() and 'type' not in current_txn:
                current_txn['type'] = 'credit'
            
            # Extract transaction ID
            txn_id = self._extract_transaction_id(line)
            if txn_id and 'transaction_id' not in current_txn:
                current_txn['transaction_id'] = txn_id
            
            # Extract UTR
            utr = self._extract_utr(line)
            if utr and 'utr' not in current_txn:
                current_txn['utr'] = utr
            
            # Extract time
            time_match = self._extract_time(line)
            if time_match and 'time' not in current_txn:
                current_txn['time'] = time_match
            
            # Check if this line has all elements - likely end of transaction
            if current_txn.get('amount') and current_txn.get('type') and (current_txn.get('merchant') or current_txn.get('description')):
                # Look ahead to see if next line is a date (indicating new transaction)
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    next_date = self._extract_date(next_line)
                    if next_date and next_date != current_txn.get('date'):
                        # Next line is a new transaction
                        txn = self._build_transaction(current_txn, '')
                        if txn:
                            transactions.append(txn)
                        current_txn = {}
        
        # Don't forget the last transaction
        if current_txn and current_txn.get('amount', 0) >= 1:
            txn = self._build_transaction(current_txn, '')
            if txn:
                transactions.append(txn)
        
        return transactions
    
    def _extract_description_from_context(self, context: str) -> Optional[str]:
        """Extract meaningful description from transaction context."""
        # Remove amounts and dates first
        cleaned = re.sub(r'(?:₹|Rs\.?)\s*[\d,]+(?:\.\d{2})?', '', context)
        cleaned = re.sub(r'\d{1,2}[/-]\d{1,2}[/-]\d{4}', '', cleaned)
        cleaned = re.sub(r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}', '', cleaned, flags=re.IGNORECASE)
        
        # Look for merchant/description indicators
        desc_patterns = [
            r'(?:to|from)\s+([A-Za-z][A-Za-z0-9\s]+)',
            r'([A-Za-z][A-Za-z\s]{3,30})',
        ]
        
        for pattern in desc_patterns:
            match = re.search(pattern, cleaned, re.IGNORECASE)
            if match:
                desc = match.group(1).strip()
                if len(desc) > 3:
                    return desc
        
        return None
    
    def _deduplicate_transactions(self, transactions: List[ParsedTransaction]) -> List[ParsedTransaction]:
        """Remove duplicate transactions based on amount, merchant, and date."""
        seen = set()
        unique = []
        
        for txn in transactions:
            key = (txn.amount, txn.merchant[:20] if txn.merchant else '', str(txn.date))
            if key not in seen:
                seen.add(key)
                unique.append(txn)
        
        return unique
    
    def parse_bank_statement(self, text: str, bank_type: str = 'generic') -> List[ParsedTransaction]:
        """
        Parse generic bank statement format.
        Supports table-like formats with columns.
        """
        transactions = []
        lines = text.split('\n')
        
        # Try to detect table structure
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Look for lines with multiple data points
            txn = self._parse_transaction_line(line)
            if txn and txn.amount > 0:
                transactions.append(txn)
        
        logger.info(f"Parsed {len(transactions)} transactions from {bank_type} statement")
        return transactions
    
    def _parse_transaction_line(self, line: str) -> Optional[ParsedTransaction]:
        """Parse a single line that may contain a complete transaction."""
        # Extract date
        date_match = self._extract_date(line)
        if not date_match:
            return None
        
        # Extract amount and type
        amount_info = self._extract_amount_with_type(line)
        if not amount_info or amount_info['amount'] <= 0:
            return None
        
        # Extract other fields
        time_match = self._extract_time(line)
        merchant = self._extract_merchant(line) or "Unknown"
        txn_id = self._extract_transaction_id(line)
        utr = self._extract_utr(line)
        
        return ParsedTransaction(
            date=date_match,
            time=time_match,
            amount=amount_info['amount'],
            type=amount_info['type'],
            merchant=merchant,
            description=merchant,
            transaction_id=txn_id,
            utr=utr,
            raw_text=line
        )
    
    def _extract_date(self, text: str) -> Optional[datetime.date]:
        """Extract date from text using multiple patterns."""
        for pattern, fmt in self.DATE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    date_str = match.group(1).replace(',', '')
                    # Normalize separators
                    date_str = date_str.replace('-', '/')
                    fmt = fmt.replace('-', '/')
                    parsed = datetime.strptime(date_str, fmt)
                    return parsed.date()
                except ValueError:
                    continue
        return None
    
    def _extract_time(self, text: str) -> Optional[time]:
        """Extract time from text."""
        for pattern, time_format in self.TIME_PATTERNS:
            match = re.search(pattern, text)
            if match:
                try:
                    groups = match.groups()
                    hour = int(groups[0])
                    minute = int(groups[1])
                    second = int(groups[2]) if len(groups) > 2 and groups[2] else 0
                    
                    # Handle AM/PM
                    if len(groups) > 2 and groups[-1]:
                        ampm = groups[-1].upper()
                        if ampm == 'PM' and hour != 12:
                            hour += 12
                        elif ampm == 'AM' and hour == 12:
                            hour = 0
                    
                    return time(hour, minute, second)
                except (ValueError, IndexError):
                    continue
        return None
    
    def _extract_amount_with_type(self, text: str) -> Optional[Dict]:
        """Extract amount and determine if it's debit or credit."""
        text_lower = text.lower()
        
        # Determine type from context
        is_debit = any(ind in text_lower for ind in self.DEBIT_INDICATORS)
        is_credit = any(ind in text_lower for ind in self.CREDIT_INDICATORS)
        
        # Default to expense/debit if unclear
        txn_type = 'credit' if is_credit and not is_debit else 'debit'
        
        # Better amount patterns - prioritize currency symbols
        amount_patterns = [
            # ₹1,234.56 or ₹1234.56 or ₹1,234 (most reliable)
            r'₹\s*([\d,]+(?:\.\d{2})?)',
            # Rs. 1,234.56 or Rs 1234
            r'Rs\.?\s*([\d,]+(?:\.\d{2})?)',
            # "Amount: 1234.56" or "Amount ₹1234"
            r'(?:Amount|Total|Amt)[:\s]+(?:₹|Rs\.?)?\s*([\d,]+(?:\.\d{2})?)',
            # "Debited 1234" or "Credited ₹1234"
            r'(?:Debited|Credited|Paid|Received)[:\s]+(?:₹|Rs\.?)?\s*([\d,]+(?:\.\d{2})?)',
        ]
        
        best_amount = None
        
        for pattern in amount_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    # Clean amount string
                    amount_str = match.replace(',', '').strip()
                    amount = float(amount_str)
                    
                    # Validate reasonable transaction amount range (₹1 to ₹10 lakh)
                    if 1 <= amount <= 1000000:
                        # Prefer larger amounts as they're more likely to be transaction amounts
                        # (avoid picking up dates like "2026" or small reference numbers)
                        if best_amount is None or amount > best_amount:
                            best_amount = amount
                except ValueError:
                    continue
        
        if best_amount:
            return {'amount': best_amount, 'type': txn_type}
        
        return None
    
    def _extract_transaction_id(self, text: str) -> Optional[str]:
        """Extract transaction ID from text."""
        for pattern in self.compiled_patterns['txn_ids']:
            match = pattern.search(text)
            if match:
                return match.group(1).strip()
        return None
    
    def _extract_utr(self, text: str) -> Optional[str]:
        """Extract UTR (Unique Transaction Reference) from text."""
        for pattern in self.compiled_patterns['utrs']:
            match = pattern.search(text)
            if match:
                return match.group(1).strip()
        return None
    
    def _extract_merchant(self, text: str) -> Optional[str]:
        """Extract merchant/payee name from text."""
        text_lower = text.lower()
        
        # Words to exclude from merchant names
        exclude_words = ['debit', 'credit', 'upi', 'ref', 'txn', 'transaction', 'paid', 'received', 'payment', 'transfer']
        
        # First, try to extract full "Paid to MERCHANT" or similar patterns
        full_patterns = [
            r'(?:Paid to|Payment to|Sent to|UPI to)\s+([A-Za-z][A-Za-z0-9\s\.\-\']+?)(?:\s*(?:₹|Rs\.?|DEBIT|CREDIT|\d{2}[:\-]\d{2}|$))',
            r'(?:Received from|Money from|UPI from)\s+([A-Za-z][A-Za-z0-9\s\.\-\']+?)(?:\s*(?:₹|Rs\.?|DEBIT|CREDIT|\d{2}[:\-]\d{2}|$))',
        ]
        
        for pattern in full_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                merchant = match.group(1).strip()
                # Skip if merchant is just a transaction type word
                if merchant.lower() in exclude_words or len(merchant) < 3:
                    continue
                cleaned = self._clean_merchant_name(merchant)
                if cleaned and len(cleaned) > 2 and cleaned.lower() not in exclude_words:
                    return cleaned
        
        for keyword in self.MERCHANT_KEYWORDS:
            if keyword.lower() in text_lower:
                # Split on keyword and take what comes after
                parts = re.split(re.escape(keyword), text, flags=re.IGNORECASE)
                if len(parts) > 1:
                    merchant = parts[-1].strip()
                    # Clean up merchant name
                    merchant = self._clean_merchant_name(merchant)
                    if merchant and len(merchant) > 2 and merchant.lower() not in exclude_words:
                        return merchant
        
        # Try to extract from "Description:" pattern
        desc_match = re.search(r'Description[:\s]+([A-Za-z][A-Za-z0-9\s]+)', text, re.IGNORECASE)
        if desc_match:
            merchant = self._clean_merchant_name(desc_match.group(1))
            if merchant and len(merchant) > 2 and merchant.lower() not in exclude_words:
                return merchant
        
        # Extract any capitalized words that look like a merchant name
        cap_match = re.search(r'\b([A-Z][A-Z\s]+[A-Z])\b', text)
        if cap_match:
            merchant = cap_match.group(1).strip()
            if len(merchant) > 3 and merchant.lower() not in exclude_words:
                return merchant
        
        return None
    
    def _clean_merchant_name(self, name: str) -> str:
        """Clean and normalize merchant name."""
        # Remove amount patterns
        name = re.sub(r'[₹Rs\.]\s*[\d,]+\.?\d*', '', name)  # Amounts like ₹450.00
        
        # Remove dates in various formats
        name = re.sub(r'\d{1,2}[/-]\d{1,2}[/-]\d{4}', '', name)  # 19/02/2026
        name = re.sub(r'\d{4}[/-]\d{1,2}[/-]\d{1,2}', '', name)  # 2026-02-19
        name = re.sub(r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4}', '', name, flags=re.IGNORECASE)  # Feb 19, 2026
        name = re.sub(r'\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}', '', name, flags=re.IGNORECASE)  # 19 Feb 2026
        
        # Remove times
        name = re.sub(r'\d{1,2}:\d{2}(?::\d{2})?', '', name)  # Times
        
        # Remove UPI IDs, phone numbers, emails
        name = re.sub(r'[\w.-]+@[\w.-]+', '', name)  # Email
        name = re.sub(r'[\+\d]{10,}', '', name)  # Phone numbers
        name = re.sub(r'\b[a-zA-Z0-9]+@[a-zA-Z]+\b', '', name)  # UPI IDs
        name = re.sub(r'\b[A-Z]{3,}\d{5,}\b', '', name)  # Account numbers
        
        # Remove common noise words and phrases
        noise_patterns = [
            r'\bupi\b', r'\bref\b', r'\btxn\b', r'\btransaction\b',
            r'\bid\b', r'\bno\b', r'\bnumber\b', r'\bon\b',
            r'\bat\b', r'\bto\b', r'\bfrom\b', r'\bpaid\b',
            r'\breceived\b', r'\btransfer\b', r'\butr\b'
        ]
        for pattern in noise_patterns:
            name = re.sub(pattern, '', name, flags=re.IGNORECASE)
        
        # Clean up extra spaces and punctuation
        name = re.sub(r'[\s,]+', ' ', name).strip()
        name = name.strip(' -:,.')
        
        return name if name and len(name) > 1 else None
    
    def _build_transaction(self, txn_data: Dict, raw_text: str) -> Optional[ParsedTransaction]:
        """Build a ParsedTransaction from extracted data."""
        if 'amount' not in txn_data:
            return None
        
        merchant = txn_data.get('merchant', 'Unknown')
        
        return ParsedTransaction(
            date=txn_data.get('date'),
            time=txn_data.get('time'),
            amount=txn_data['amount'],
            type=txn_data.get('type', 'debit'),
            merchant=merchant,
            description=merchant,
            transaction_id=txn_data.get('transaction_id'),
            utr=txn_data.get('utr'),
            raw_text='\n'.join(txn_data.get('raw_lines', []))
        )
    
    def detect_statement_type(self, text: str) -> str:
        """Detect the type of financial document."""
        text_lower = text.lower()
        
        if 'phonepe' in text_lower:
            return 'phonepe'
        elif 'google pay' in text_lower or 'gpay' in text_lower:
            return 'gpay'
        elif 'paytm' in text_lower:
            return 'paytm'
        elif 'hdfc' in text_lower:
            return 'hdfc'
        elif 'icici' in text_lower:
            return 'icici'
        elif 'sbi' in text_lower or 'state bank' in text_lower:
            return 'sbi'
        elif 'axis' in text_lower:
            return 'axis'
        else:
            return 'generic'


# Global parser instance
_parser = TransactionParser()


def parse_statement(text: str, statement_type: str = None) -> List[ParsedTransaction]:
    """
    Parse a financial statement and extract transactions.
    
    Args:
        text: Raw text extracted from PDF/image
        statement_type: Optional hint ('phonepe', 'gpay', 'hdfc', etc.)
    
    Returns:
        List of ParsedTransaction objects
    """
    parser = TransactionParser()
    
    if not statement_type:
        statement_type = parser.detect_statement_type(text)
    
    if statement_type == 'phonepe':
        return parser.parse_phonepe_statement(text)
    else:
        return parser.parse_bank_statement(text, statement_type)


def extract_transaction_details(text: str) -> Dict:
    """
    Extract all transaction details from a text snippet.
    Useful for single transaction extraction.
    
    Returns:
        Dictionary with extracted fields
    """
    parser = TransactionParser()
    
    return {
        'date': parser._extract_date(text),
        'time': parser._extract_time(text),
        'amount_info': parser._extract_amount_with_type(text),
        'merchant': parser._extract_merchant(text),
        'transaction_id': parser._extract_transaction_id(text),
        'utr': parser._extract_utr(text),
        'statement_type': parser.detect_statement_type(text)
    }
