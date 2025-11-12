#!/usr/bin/env python3
"""
SOLID-Compliant AI Summary Service
Single responsibility: Generate AI-powered summaries
"""

import asyncio
import json
import logging
from typing import Dict, Optional, List
import aiohttp
from interfaces import SummaryService, SummaryRequest, SummaryStrategy
from services.summary_strategies import (
    VietnameseCulturalSummaryStrategy,
    TechnicalMethodologySummaryStrategy,
    ResearchAnalysisSummaryStrategy,
    GeneralSummaryStrategy
)

logger = logging.getLogger(__name__)

class AISummarizer(SummaryService):
    """
    AI-powered summary generation service.
    
    Single Responsibility: Summary generation only
    Open/Closed: Extensible via strategy pattern
    Dependency Inversion: Depends on SummaryStrategy abstraction
    """
    
    def __init__(self, 
                 openai_api_key: Optional[str] = None,
                 strategies: Optional[List[SummaryStrategy]] = None):
        """
        Initialize AI summarizer with strategies.
        
        Args:
            openai_api_key: OpenAI API key for AI features
            strategies: List of summary strategies. If None, uses defaults.
        """
        self.openai_api_key = openai_api_key
        
        if strategies is None:
            self._strategies = [
                VietnameseCulturalSummaryStrategy(openai_api_key),
                TechnicalMethodologySummaryStrategy(openai_api_key),
                ResearchAnalysisSummaryStrategy(openai_api_key),
                GeneralSummaryStrategy(openai_api_key)
            ]
        else:
            self._strategies = strategies
        
        # Build strategy lookup for performance
        self._strategy_map: Dict[str, SummaryStrategy] = {
            strategy.get_prompt_type(): strategy 
            for strategy in self._strategies
        }
        
        logger.info(f"AISummarizer initialized with {len(self._strategies)} strategies")
        logger.info(f"Available strategies: {list(self._strategy_map.keys())}")
    
    async def generate_summary(self, request: SummaryRequest) -> str:
        """
        Generate AI-powered summary using appropriate strategy.
        
        Args:
            request: Summary generation request
            
        Returns:
            Generated summary text
            
        Raises:
            ValueError: If prompt type not supported
            Exception: If summary generation fails
        """
        if not request.content.strip():
            raise ValueError("Content cannot be empty")
        
        if request.prompt_type not in self._strategy_map:
            raise ValueError(f"Unsupported prompt type: {request.prompt_type}. "
                           f"Available: {list(self._strategy_map.keys())}")
        
        strategy = self._strategy_map[request.prompt_type]
        
        logger.info(f"Generating {request.prompt_type} summary for '{request.title}' "
                   f"({len(request.content)} chars)")
        
        try:
            # Try AI generation first
            if self.openai_api_key:
                summary = await strategy.generate_summary(
                    request.content, request.title, request.metadata
                )
                
                if summary and len(summary.strip()) > 50:
                    logger.info(f"AI summary generated successfully ({len(summary)} chars)")
                    return summary
                else:
                    logger.warning("AI summary too short or empty, using fallback")
            else:
                logger.info("No OpenAI API key configured, using fallback")
            
            # Fallback to rule-based summary
            fallback_summary = strategy.get_fallback_summary(request.content, request.title)
            logger.info(f"Fallback summary generated ({len(fallback_summary)} chars)")
            return fallback_summary
            
        except Exception as e:
            logger.error(f"Summary generation failed for {request.prompt_type}: {e}")
            
            # Emergency fallback
            fallback_summary = strategy.get_fallback_summary(request.content, request.title)
            logger.info(f"Emergency fallback summary used ({len(fallback_summary)} chars)")
            return fallback_summary
    
    def add_strategy(self, strategy: SummaryStrategy) -> None:
        """
        Add a new summary strategy (Open/Closed Principle).
        
        Args:
            strategy: New summary strategy to add
        """
        self._strategies.append(strategy)
        self._strategy_map[strategy.get_prompt_type()] = strategy
        logger.info(f"Added new summary strategy: {strategy.get_prompt_type()}")
    
    def get_supported_prompt_types(self) -> List[str]:
        """
        Get list of supported prompt types.
        
        Returns:
            List of supported prompt type names
        """
        return list(self._strategy_map.keys())
    
    async def test_ai_connectivity(self) -> bool:
        """
        Test if AI service is available.
        
        Returns:
            True if AI service is accessible, False otherwise
        """
        if not self.openai_api_key:
            return False
        
        try:
            test_request = SummaryRequest(
                content="Test content for connectivity check.",
                prompt_type="general_summary",
                title="Test"
            )
            
            strategy = self._strategy_map.get("general_summary")
            if not strategy:
                return False
            
            # Use a shorter timeout for connectivity test
            result = await asyncio.wait_for(
                strategy.generate_summary(test_request.content, test_request.title),
                timeout=10.0
            )
            
            return len(result.strip()) > 10
            
        except Exception as e:
            logger.warning(f"AI connectivity test failed: {e}")
            return False