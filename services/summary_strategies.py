#!/usr/bin/env python3
"""
Summary Generation Strategies - Strategy Pattern Implementation
Each strategy handles specific type of summary generation
"""

import asyncio
import json
import logging
from typing import Dict, Optional, Any
import aiohttp
from interfaces import SummaryStrategy

logger = logging.getLogger(__name__)

class BaseSummaryStrategy(SummaryStrategy):
    """Base class with common AI integration functionality"""
    
    def __init__(self, openai_api_key: Optional[str] = None):
        self.openai_api_key = openai_api_key
        self.base_url = "https://api.openai.com/v1/chat/completions"
        
        # Common headers
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.openai_api_key}' if self.openai_api_key else ''
        }
    
    async def _make_ai_request(self, messages: list, max_tokens: int = 300) -> str:
        """Make request to AI service"""
        if not self.openai_api_key:
            raise Exception("OpenAI API key not configured")
        
        payload = {
            'model': 'gpt-3.5-turbo',
            'messages': messages,
            'max_tokens': max_tokens,
            'temperature': 0.7,
            'top_p': 1.0,
            'frequency_penalty': 0.0,
            'presence_penalty': 0.0
        }
        
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(self.base_url, headers=self.headers, 
                                  json=payload) as response:
                if response.status != 200:
                    raise Exception(f"AI API request failed: {response.status}")
                
                data = await response.json()
                
                if 'choices' not in data or not data['choices']:
                    raise Exception("No choices in AI response")
                
                return data['choices'][0]['message']['content'].strip()

class VietnameseCulturalSummaryStrategy(BaseSummaryStrategy):
    """Strategy for Vietnamese cultural content summaries"""
    
    def get_prompt_type(self) -> str:
        return 'vietnamese_cultural'
    
    async def generate_summary(self, content: str, title: str, 
                             metadata: Optional[Dict[str, Any]] = None) -> str:
        """Generate culturally-aware Vietnamese summary"""
        
        system_prompt = """You are an expert ethnomusicologist specializing in Vietnamese cultural traditions. 
        Create a comprehensive summary that captures the cultural significance, historical context, 
        and ethnomusicological importance of Vietnamese lullaby traditions. Focus on cultural transmission, 
        regional variations, and the role of these traditions in Vietnamese family structures."""
        
        user_prompt = f"""Analyze and summarize this Vietnamese cultural content:

Title: {title}
Content: {content}

Provide a 250-300 word summary that:
1. Captures the cultural and historical significance
2. Highlights regional or traditional variations mentioned
3. Explains the ethnomusicological importance
4. Discusses cultural transmission aspects
5. Uses appropriate academic tone for cultural research

Focus on the cultural context and scholarly analysis of Vietnamese traditions."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        return await self._make_ai_request(messages, max_tokens=350)
    
    def get_fallback_summary(self, content: str, title: str) -> str:
        """Generate rule-based cultural summary"""
        words = content.split()
        word_count = len(words)
        
        # Extract cultural elements
        cultural_elements = []
        cultural_keywords = ['vietnamese', 'lullaby', 'traditional', 'cultural', 'heritage', 'regional']
        
        for keyword in cultural_keywords:
            if keyword in content.lower():
                cultural_elements.append(keyword.title())
        
        # Build cultural summary
        if cultural_elements:
            elements_text = ", ".join(cultural_elements[:4])
            summary = f"This cultural analysis of '{title}' examines Vietnamese lullaby traditions, focusing on {elements_text.lower()}. "
        else:
            summary = f"This analysis of '{title}' explores Vietnamese cultural traditions. "
        
        summary += f"The {word_count:,}-word study provides insights into the cultural significance and transmission of traditional Vietnamese musical practices across generations. "
        
        # Add ethnomusicological context
        summary += "The research contributes to understanding how Vietnamese lullabies serve both as soothing mechanisms for children and as vehicles for cultural knowledge preservation. "
        
        # Regional context if detected
        if any(region in content.lower() for region in ['northern', 'southern', 'central']):
            summary += "Regional variations are examined to highlight the diversity within Vietnamese lullaby traditions. "
        
        summary += "This work advances ethnomusicological understanding of Vietnamese cultural heritage."
        
        return summary

class TechnicalMethodologySummaryStrategy(BaseSummaryStrategy):
    """Strategy for technical/methodological content summaries"""
    
    def get_prompt_type(self) -> str:
        return 'technical_methodology'
    
    async def generate_summary(self, content: str, title: str, 
                             metadata: Optional[Dict[str, Any]] = None) -> str:
        """Generate technical methodology summary"""
        
        system_prompt = """You are a technical writer specializing in methodology documentation. 
        Create clear, structured summaries that capture the systematic approach, key processes, 
        and implementation details of technical content."""
        
        user_prompt = f"""Analyze and summarize this technical content:

Title: {title}
Content: {content}

Provide a 250-300 word summary that:
1. Outlines the main methodology or approach
2. Highlights key processes or techniques
3. Explains implementation details
4. Discusses technical outcomes or results
5. Uses clear, professional technical language

Focus on the systematic approach and technical implementation."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        return await self._make_ai_request(messages, max_tokens=350)
    
    def get_fallback_summary(self, content: str, title: str) -> str:
        """Generate rule-based technical summary"""
        words = content.split()
        word_count = len(words)
        
        # Extract technical elements
        tech_keywords = ['methodology', 'analysis', 'implementation', 'system', 'approach', 'technique']
        found_keywords = [kw for kw in tech_keywords if kw in content.lower()]
        
        if found_keywords:
            tech_focus = ", ".join(found_keywords[:3])
            summary = f"This technical documentation for '{title}' presents a systematic approach involving {tech_focus}. "
        else:
            summary = f"This technical analysis of '{title}' outlines a structured methodology. "
        
        summary += f"The {word_count:,}-word document details implementation procedures, technical specifications, and systematic processes. "
        
        # Look for numbered steps or phases
        import re
        steps = re.findall(r'(?:step|phase)\s+\d+', content.lower())
        if steps:
            summary += f"The methodology includes {len(steps)} structured phases for systematic implementation. "
        
        summary += "This technical resource provides clear guidance for practitioners implementing similar approaches."
        
        return summary

class ResearchAnalysisSummaryStrategy(BaseSummaryStrategy):
    """Strategy for research/academic content summaries"""
    
    def get_prompt_type(self) -> str:
        return 'research_analysis'
    
    async def generate_summary(self, content: str, title: str, 
                             metadata: Optional[Dict[str, Any]] = None) -> str:
        """Generate research-focused summary"""
        
        system_prompt = """You are an academic researcher creating summaries of scholarly work. 
        Focus on research objectives, methodology, key findings, and academic contributions."""
        
        user_prompt = f"""Analyze and summarize this research content:

Title: {title}
Content: {content}

Provide a 250-300 word academic summary that:
1. States the research objective or question
2. Describes the methodology used
3. Highlights key findings or results
4. Discusses implications or contributions
5. Uses appropriate academic tone and structure

Focus on the scholarly aspects and research contributions."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        return await self._make_ai_request(messages, max_tokens=350)
    
    def get_fallback_summary(self, content: str, title: str) -> str:
        """Generate rule-based research summary"""
        words = content.split()
        word_count = len(words)
        
        # Research indicators
        research_keywords = ['study', 'research', 'analysis', 'findings', 'methodology', 'investigation']
        found_research = [kw for kw in research_keywords if kw in content.lower()]
        
        if found_research:
            research_focus = found_research[0].title()
            summary = f"This {research_focus.lower()} titled '{title}' presents a comprehensive investigation. "
        else:
            summary = f"This research on '{title}' conducts a systematic examination. "
        
        summary += f"The {word_count:,}-word analysis employs rigorous methodology to examine key research questions. "
        
        # Look for findings or results
        if 'finding' in content.lower() or 'result' in content.lower():
            summary += "The study presents significant findings that contribute to the academic understanding of the subject matter. "
        
        # Look for implications
        if 'implication' in content.lower() or 'conclusion' in content.lower():
            summary += "The research discusses important implications for future work in this field. "
        
        summary += "This scholarly contribution advances knowledge through systematic investigation and analysis."
        
        return summary

class GeneralSummaryStrategy(BaseSummaryStrategy):
    """Default strategy for general content summaries"""
    
    def get_prompt_type(self) -> str:
        return 'general_summary'
    
    async def generate_summary(self, content: str, title: str, 
                             metadata: Optional[Dict[str, Any]] = None) -> str:
        """Generate general purpose summary"""
        
        system_prompt = """You are a professional content summarizer. Create clear, 
        concise summaries that capture the main points and key information."""
        
        user_prompt = f"""Summarize this content:

Title: {title}
Content: {content}

Provide a 200-250 word summary that:
1. Captures the main topic and key points
2. Highlights important information
3. Maintains the original tone and context
4. Provides a complete overview of the content
5. Uses clear, accessible language

Focus on the essential information and main themes."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        return await self._make_ai_request(messages, max_tokens=300)
    
    def get_fallback_summary(self, content: str, title: str) -> str:
        """Generate rule-based general summary"""
        words = content.split()
        word_count = len(words)
        
        # Extract first few sentences for context
        sentences = content.split('.')[:3]
        first_sentence = sentences[0].strip() if sentences else ""
        
        if first_sentence and len(first_sentence) > 20:
            summary = f"'{title}' {first_sentence.lower()}. "
        else:
            summary = f"This content about '{title}' provides comprehensive information. "
        
        summary += f"The {word_count:,}-word document covers key aspects of the topic with detailed explanations and insights. "
        
        # Add structure information if available
        import re
        headers = re.findall(r'#+\s+([^\n]+)', content)
        if headers:
            summary += f"The content is organized into {len(headers)} main sections covering different aspects of the subject matter. "
        
        summary += "This resource provides valuable information for readers interested in the topic."
        
        return summary