import logging
import pandas as pd
from typing import List, Dict, Tuple
from datetime import datetime
from io import BytesIO

logger = logging.getLogger(__name__)


class DataIngestionEngine:
    """
    Handles multiple input formats and normalizes them to unified schema.
    Supports: CSV, JSON, Bank statements, UPI exports, etc.
    """
    
    @staticmethod
    def normalize_transaction(raw_txn: Dict) -> Dict:
        """
        Normalize transaction from various formats to standard schema.
        
        Args:
            raw_txn: Raw transaction dictionary
            
        Returns:
            Normalized transaction dict
        """
        return {
            "amount": float(raw_txn.get("amount", 0)),
            "description": str(raw_txn.get("description", "") or raw_txn.get("merchant", "")),
            "category": raw_txn.get("category", "Uncategorized"),
            "date": raw_txn.get("date", datetime.now().date()),
            "type": raw_txn.get("type", "expense"),
            "source": raw_txn.get("source", "unknown"),
        }
    
    @staticmethod
    def parse_csv(file_content: bytes, source: str = "csv") -> Tuple[List[Dict], List[str]]:
        """
        Parse CSV file and extract transactions.
        
        Args:
            file_content: CSV file bytes
            source: Source identifier
            
        Returns:
            Tuple of (transactions, errors)
        """
        transactions = []
        errors = []
        
        try:
            df = pd.read_csv(BytesIO(file_content))
            
            # Expected columns (flexible mapping)
            amount_cols = ["amount", "value", "debit", "credit", "trans_amount"]
            desc_cols = ["description", "merchant", "details", "narration"]
            date_cols = ["date", "transaction_date", "trans_date"]
            
            # Find columns
            amount_col = next((col for col in df.columns if col.lower() in amount_cols), None)
            desc_col = next((col for col in df.columns if col.lower() in desc_cols), None)
            date_col = next((col for col in df.columns if col.lower() in date_cols), None)
            
            if not amount_col:
                return transactions, ["No amount column found in CSV"]
            
            for idx, row in df.iterrows():
                try:
                    amount = float(row.get(amount_col, 0))
                    if amount == 0:
                        continue
                    
                    txn = {
                        "amount": abs(amount),
                        "description": str(row.get(desc_col, "")),
                        "date": pd.to_datetime(row.get(date_col)).date() if date_col else datetime.now().date(),
                        "source": source,
                        "type": "income" if amount > 0 else "expense",
                    }
                    transactions.append(DataIngestionEngine.normalize_transaction(txn))
                except Exception as e:
                    errors.append(f"Row {idx}: {str(e)}")
            
            logger.info(f"Parsed {len(transactions)} transactions from CSV")
        
        except Exception as e:
            logger.error(f"CSV parsing error: {str(e)}")
            errors.append(str(e))
        
        return transactions, errors
    
    @staticmethod
    def parse_json(file_content: bytes, source: str = "json") -> Tuple[List[Dict], List[str]]:
        """
        Parse JSON file with array of transactions.
        
        Args:
            file_content: JSON file bytes
            source: Source identifier
            
        Returns:
            Tuple of (transactions, errors)
        """
        import json
        
        transactions = []
        errors = []
        
        try:
            data = json.loads(file_content.decode())
            
            if isinstance(data, dict) and "transactions" in data:
                data = data["transactions"]
            elif not isinstance(data, list):
                return transactions, ["JSON must be array or contain 'transactions' key"]
            
            for idx, item in enumerate(data):
                try:
                    item["source"] = source
                    txn = DataIngestionEngine.normalize_transaction(item)
                    if txn["amount"] > 0:
                        transactions.append(txn)
                except Exception as e:
                    errors.append(f"Item {idx}: {str(e)}")
            
            logger.info(f"Parsed {len(transactions)} transactions from JSON")
        
        except Exception as e:
            logger.error(f"JSON parsing error: {str(e)}")
            errors.append(str(e))
        
        return transactions, errors
    
    @staticmethod
    def parse_upi_export(file_content: bytes) -> Tuple[List[Dict], List[str]]:
        """
        Parse UPI export from PhonePe/GooglePay.
        Expected format: CSV with columns like date, amount, merchant, status
        
        Args:
            file_content: UPI export file bytes
            
        Returns:
            Tuple of (transactions, errors)
        """
        transactions = []
        errors = []
        
        try:
            df = pd.read_csv(BytesIO(file_content))
            
            for idx, row in df.iterrows():
                try:
                    status = str(row.get("status", "")).lower()
                    if "success" not in status and "completed" not in status:
                        continue
                    
                    txn = {
                        "amount": float(row.get("amount", 0)),
                        "description": str(row.get("merchant", row.get("recipient", ""))),
                        "date": pd.to_datetime(row.get("date")).date(),
                        "source": "upi",
                        "type": "expense",
                    }
                    
                    if txn["amount"] > 0:
                        transactions.append(DataIngestionEngine.normalize_transaction(txn))
                except Exception as e:
                    errors.append(f"Row {idx}: {str(e)}")
            
            logger.info(f"Parsed {len(transactions)} UPI transactions")
        
        except Exception as e:
            logger.error(f"UPI parsing error: {str(e)}")
            errors.append(str(e))
        
        return transactions, errors
    
    @staticmethod
    def validate_batch(transactions: List[Dict]) -> Tuple[List[Dict], List[str]]:
        """
        Validate batch of transactions.
        
        Args:
            transactions: List of transactions
            
        Returns:
            Tuple of (valid_transactions, validation_errors)
        """
        valid = []
        errors = []
        
        for idx, txn in enumerate(transactions):
            try:
                assert txn["amount"] > 0, "Amount must be positive"
                assert len(txn["description"]) > 0, "Description required"
                assert txn["type"] in ["expense", "income"], "Invalid type"
                
                valid.append(txn)
            except AssertionError as e:
                errors.append(f"Transaction {idx}: {str(e)}")
        
        logger.info(f"Validated {len(valid)}/{len(transactions)} transactions")
        return valid, errors


def ingest_csv(file_content: bytes) -> Tuple[List[Dict], List[str]]:
    """Ingest CSV file."""
    return DataIngestionEngine.parse_csv(file_content)


def ingest_json(file_content: bytes) -> Tuple[List[Dict], List[str]]:
    """Ingest JSON file."""
    return DataIngestionEngine.parse_json(file_content)


def ingest_upi(file_content: bytes) -> Tuple[List[Dict], List[str]]:
    """Ingest UPI export."""
    return DataIngestionEngine.parse_upi_export(file_content)


def validate_transactions(transactions: List[Dict]) -> Tuple[List[Dict], List[str]]:
    """Validate transaction batch."""
    return DataIngestionEngine.validate_batch(transactions)
