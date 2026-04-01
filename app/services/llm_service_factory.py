"""
LLM Service Factory - Easy switching between different LLM backends
Supports: Groq API, Gemini API, and Rule-Based Fallback
"""

import os
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


def get_llm_service_factory(service_type: Optional[str] = None):
    """
    Factory function to get the appropriate LLM service
    
    Args:
        service_type: 'groq', 'gemini', 'rule_based', or auto-detect
    
    Returns:
        LLM service instance
    """
    
    # Auto-detect from environment or config
    if service_type is None:
        service_type = os.getenv('LLM_SERVICE', 'groq_if_available')
    
    service_type = service_type.lower().strip()
    
    logger.info(f"LLM Service Factory - Requesting: {service_type}")
    
    # Try Groq first (if requested or auto)
    if service_type in ['groq', 'groq_if_available', 'auto']:
        try:
            from app.services.groq_service import get_groq_service
            groq = get_groq_service()
            
            # Test if it's running
            status = groq.get_service_status()
            if status.get('status') == 'operational':
                logger.info("Using Groq API LLM")
                return groq
            else:
                logger.warning("Groq API not available")
                if service_type == 'groq':
                    raise Exception("Groq requested but not available")
                # Fall through to next option
        except Exception as e:
            logger.warning(f"Groq unavailable: {e}")
            if service_type == 'groq':
                raise
    
    # Try Gemini (if requested or auto)
    if service_type in ['gemini', 'groq_if_available', 'auto']:
        try:
            from app.services.llm_service import get_llm_service
            gemini = get_llm_service()
            
            logger.info("Using Gemini API LLM")
            return gemini
        except Exception as e:
            logger.warning(f"Gemini unavailable: {e}")
            if service_type == 'gemini':
                raise
    
    # Fall back to rule-based (if requested or auto)
    if service_type in ['rule_based', 'conversational', 'groq_if_available', 'auto']:
        try:
            from app.services.conversational_engine import get_conversational_engine
            
            logger.info("Using Rule-Based Conversational Engine")
            return get_conversational_engine()
        except Exception as e:
            logger.error(f"All LLM services failed: {e}")
            raise
    
    raise ValueError(f"Unknown LLM service type: {service_type}")


# Quick reference - add to .env to control which LLM to use:
"""
LLM_SERVICE configuration options:

1. 'groq' - Use Groq API (fast inference, requires valid GROQ_API_KEY)
            Fallback: raises error if API key missing or quota exceeded
   
2. 'gemini' - Use Gemini API (requires valid GEMINI_API_KEY)
              Fallback: raises error if quota exceeded
   
3. 'rule_based' - Use rule-based conversational engine
                  Fallback: always works, no dependencies
   
4. 'groq_if_available' - Try Groq first, then Gemini, then rule-based
                         (DEFAULT - smart auto-detection)
   
5. 'auto' - Same as 'groq_if_available'

Example .env:
  LLM_SERVICE=groq
  GROQ_API_KEY=gsk_xxxxxxxxxxxxx
  
Then it will use Groq exclusively.
"""
