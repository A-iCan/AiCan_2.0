#!/usr/bin/env python3
"""
Content Type Strategies - Open/Closed Principle Implementation
Each strategy handles specific content type analysis
"""

import re
from typing import List

from interfaces import ContentTypeStrategy


class CulturalContentStrategy(ContentTypeStrategy):
    """Strategy for analyzing Vietnamese cultural content"""

    def __init__(self):
        self.cultural_keywords = [
            "lullaby",
            "vietnamese",
            "traditional",
            "cultural",
            "folklore",
            "heritage",
            "ethnomusicology",
            "music",
            "song",
            "melody",
            "rhythm",
            "regional",
            "northern",
            "southern",
            "central",
            "vietnam",
            "ru",
            "hát",
            "ca",
            "ancestral",
            "generational",
            "oral tradition",
            "folk music",
        ]

    def get_content_type(self) -> str:
        return "cultural"

    def calculate_complexity_score(self, content: str, title: str) -> float:
        """Calculate cultural content complexity"""
        content_lower = content.lower()
        title_lower = title.lower()

        # Score based on cultural keywords (increased weight)
        cultural_score = sum(
            2
            for keyword in self.cultural_keywords
            if keyword in content_lower or keyword in title_lower
        )

        # Additional complexity factors for cultural content
        complexity_factors = 0

        # Check for regional mentions
        regions = ["northern", "southern", "central", "hanoi", "saigon", "hue"]
        region_mentions = sum(1 for region in regions if region in content_lower)
        complexity_factors += region_mentions * 0.1

        # Check for musical terminology
        music_terms = ["scale", "rhythm", "melody", "harmony", "tempo", "pitch"]
        music_score = sum(1 for term in music_terms if term in content_lower)
        complexity_factors += music_score * 0.05

        # Check for academic/research language
        academic_terms = [
            "analysis",
            "study",
            "research",
            "examination",
            "investigation",
        ]
        academic_score = sum(1 for term in academic_terms if term in content_lower)
        complexity_factors += academic_score * 0.03

        # Sentence complexity (longer sentences = more complex)
        sentences = content.split(".")
        avg_sentence_length = len(content.split()) / len(sentences) if sentences else 0
        sentence_complexity = min(0.3, avg_sentence_length / 30)

        total_score = cultural_score + complexity_factors + sentence_complexity
        return min(1.0, total_score / 10)  # Normalize to 0-1

    def get_summary_prompt_type(self) -> str:
        return "vietnamese_cultural"

    def extract_key_topics(self, content: str, title: str) -> List[str]:
        """Extract cultural content key topics"""
        topics = []

        # Add title as primary topic if it contains cultural keywords
        title_words = title.lower().split()
        if any(keyword in " ".join(title_words) for keyword in self.cultural_keywords):
            topics.append(title)

        # Extract topics from headers
        headers = re.findall(r"#+\s+([^\n]+)", content)
        for header in headers[:5]:  # Limit to first 5 headers
            topics.append(header.strip())

        # Add detected cultural aspects
        if "lullaby" in content.lower():
            topics.append("Vietnamese Lullaby")
        if any(
            region in content.lower() for region in ["northern", "southern", "central"]
        ):
            topics.append("Regional Variations")
        if any(
            term in content.lower() for term in ["traditional", "heritage", "ancestral"]
        ):
            topics.append("Cultural Heritage")

        return topics[:6]  # Limit to 6 topics


class TechnicalContentStrategy(ContentTypeStrategy):
    """Strategy for analyzing technical/methodological content"""

    def __init__(self):
        self.technical_keywords = [
            "analysis",
            "methodology",
            "algorithm",
            "framework",
            "implementation",
            "system",
            "process",
            "technique",
            "approach",
            "model",
            "structure",
            "method",
            "procedure",
            "protocol",
            "specification",
            "architecture",
        ]

    def get_content_type(self) -> str:
        return "technical"

    def calculate_complexity_score(self, content: str, title: str) -> float:
        """Calculate technical content complexity"""
        content_lower = content.lower()
        title_lower = title.lower()

        # Score based on technical keywords
        technical_score = sum(
            1
            for keyword in self.technical_keywords
            if keyword in content_lower or keyword in title_lower
        )

        # Additional technical complexity factors
        complexity_factors = 0

        # Check for code blocks or technical notation
        code_patterns = [
            r"```",
            r"`[^`]+`",
            r"\$[^$]+\$",
        ]  # Code blocks, inline code, math
        for pattern in code_patterns:
            complexity_factors += len(re.findall(pattern, content)) * 0.1

        # Check for numbered procedures/steps
        step_patterns = [r"^\d+\.", r"Step \d+", r"Phase \d+"]
        for pattern in step_patterns:
            complexity_factors += len(re.findall(pattern, content, re.MULTILINE)) * 0.05

        # Check for technical terminology density
        tech_density = technical_score / len(content.split()) if content.split() else 0
        complexity_factors += tech_density * 10

        total_score = technical_score + complexity_factors
        return min(1.0, total_score / 8)  # Normalize to 0-1

    def get_summary_prompt_type(self) -> str:
        return "technical_methodology"

    def extract_key_topics(self, content: str, title: str) -> List[str]:
        """Extract technical content key topics"""
        topics = []

        # Add title if technical
        if any(keyword in title.lower() for keyword in self.technical_keywords):
            topics.append(title)

        # Extract methodology sections
        method_headers = re.findall(
            r"#+\s+([^\\n]*(?:method|approach|technique|process)[^\\n]*)",
            content,
            re.IGNORECASE,
        )
        topics.extend(method_headers[:3])

        # Extract step-based topics
        steps = re.findall(
            r"(?:Step|Phase)\s+\d+[:\-]\s*([^\\n]+)", content, re.IGNORECASE
        )
        if steps:
            topics.append(f"Methodology ({len(steps)} steps)")

        return topics[:5]


class ResearchContentStrategy(ContentTypeStrategy):
    """Strategy for analyzing research/academic content"""

    def __init__(self):
        self.research_keywords = [
            "research",
            "study",
            "investigation",
            "examination",
            "survey",
            "findings",
            "results",
            "conclusion",
            "hypothesis",
            "theory",
            "data",
            "analysis",
            "evidence",
            "literature",
            "review",
        ]

    def get_content_type(self) -> str:
        return "research"

    def calculate_complexity_score(self, content: str, title: str) -> float:
        """Calculate research content complexity"""
        content_lower = content.lower()
        title_lower = title.lower()

        research_score = sum(
            1
            for keyword in self.research_keywords
            if keyword in content_lower or keyword in title_lower
        )

        # Research-specific complexity factors
        complexity_factors = 0

        # Check for citations/references
        citation_patterns = [r"\([^)]*\d{4}[^)]*\)", r"\[\d+\]", r"et al\."]
        for pattern in citation_patterns:
            complexity_factors += len(re.findall(pattern, content)) * 0.1

        # Check for statistical/numerical content
        number_patterns = [r"\d+%", r"\d+\.\d+", r"p\s*[<>=]\s*\d"]
        for pattern in number_patterns:
            complexity_factors += len(re.findall(pattern, content)) * 0.05

        # Check for research structure (abstract, intro, methods, results, conclusion)
        structure_terms = [
            "abstract",
            "introduction",
            "methodology",
            "results",
            "conclusion",
        ]
        structure_score = sum(1 for term in structure_terms if term in content_lower)
        complexity_factors += structure_score * 0.2

        total_score = research_score + complexity_factors
        return min(1.0, total_score / 12)  # Normalize to 0-1

    def get_summary_prompt_type(self) -> str:
        return "research_analysis"

    def extract_key_topics(self, content: str, title: str) -> List[str]:
        """Extract research content key topics"""
        topics = []

        # Add title if research-focused
        if any(keyword in title.lower() for keyword in self.research_keywords):
            topics.append(title)

        # Extract research sections
        research_headers = re.findall(
            r"#+\s+([^\\n]*(?:findings|results|analysis|conclusion)[^\\n]*)",
            content,
            re.IGNORECASE,
        )
        topics.extend(research_headers[:3])

        # Look for key findings
        findings = re.findall(
            r"(?:finding|result|conclusion):\s*([^\\n]+)", content, re.IGNORECASE
        )
        if findings:
            topics.append(f"Key Findings ({len(findings)})")

        return topics[:5]


class GeneralContentStrategy(ContentTypeStrategy):
    """Default strategy for general content"""

    def get_content_type(self) -> str:
        return "general"

    def calculate_complexity_score(self, content: str, title: str) -> float:
        """Calculate general content complexity"""
        # Basic complexity based on structure
        words = content.split()
        sentences = content.split(".")

        avg_sentence_length = len(words) / len(sentences) if sentences else 0

        # Simple heuristics for general content
        complexity_factors = 0

        # Header structure indicates organization
        headers = re.findall(r"#+\s+[^\\n]+", content)
        complexity_factors += len(headers) * 0.1

        # List structure indicates detail
        lists = re.findall(r"^\s*[-*+]\s+", content, re.MULTILINE)
        complexity_factors += len(lists) * 0.02

        # Sentence length complexity
        sentence_complexity = min(0.5, avg_sentence_length / 25)

        total_score = complexity_factors + sentence_complexity
        return min(1.0, total_score)

    def get_summary_prompt_type(self) -> str:
        return "general_summary"

    def extract_key_topics(self, content: str, title: str) -> List[str]:
        """Extract general content key topics"""
        topics = []

        if title.strip():
            topics.append(title)

        # Extract any headers
        headers = re.findall(r"#+\s+([^\\n]+)", content)
        topics.extend(headers[:4])

        # Extract first sentence as topic if no headers
        if not headers:
            sentences = content.split(".")
            if sentences and len(sentences[0].strip()) > 10:
                topics.append(sentences[0].strip()[:100])

        return topics[:4]
