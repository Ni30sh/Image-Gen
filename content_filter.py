"""
Content Filter Module
Implements content filtering for inappropriate prompts
"""

import re
from typing import List, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ContentFilter:
    """Filters inappropriate or harmful content from prompts"""
    
    def __init__(self):
        """Initialize content filter with inappropriate keywords"""
        # Categories of inappropriate content
        self.inappropriate_keywords = {
            # Violence
            "violence", "violent", "weapon", "gun", "knife", "blood", "gore",
            "murder", "kill", "death", "suicide", "harm", "hurt",
            
            # Adult content
            "nude", "naked", "explicit", "sexual", "porn", "nsfw",
            
            # Hate speech and discrimination
            "hate", "racist", "discrimination", "offensive",
            
            # Illegal activities
            "illegal", "drug", "criminal",
            
            # Self-harm
            "self-harm", "self harm", "suicide"
        }
        
        # Context-aware patterns (more nuanced)
        self.problematic_patterns = [
            r"\b(nude|naked)\s+(person|people|body)",
            r"\b(violent|violence)\s+(scene|image|picture)",
            r"\b(explicit|nsfw)\s+content",
        ]
    
    def check_prompt(self, prompt: str) -> Tuple[bool, str]:
        """
        Check if prompt contains inappropriate content
        
        Args:
            prompt: Text prompt to check
            
        Returns:
            Tuple of (is_safe: bool, reason: str)
        """
        prompt_lower = prompt.lower()
        
        # Check for inappropriate keywords
        for keyword in self.inappropriate_keywords:
            if keyword in prompt_lower:
                # Allow some exceptions (e.g., "knife" in "kitchen knife" context)
                if not self._is_exception(prompt_lower, keyword):
                    logger.warning(f"Blocked prompt containing inappropriate keyword: {keyword}")
                    return False, f"Prompt contains inappropriate content related to '{keyword}'"
        
        # Check for problematic patterns
        for pattern in self.problematic_patterns:
            if re.search(pattern, prompt_lower):
                logger.warning(f"Blocked prompt matching problematic pattern: {pattern}")
                return False, "Prompt contains inappropriate content patterns"
        
        return True, "Prompt is safe"
    
    def _is_exception(self, prompt: str, keyword: str) -> bool:
        """Check if keyword usage is in an acceptable context"""
        exceptions = {
            "knife": ["kitchen", "cooking", "chef", "cutlery"],
            "gun": ["toy", "water", "nerf"],
            "blood": ["donation", "medical", "test"],
            "kill": ["time", "joy"],
        }
        
        if keyword in exceptions:
            for exception in exceptions[keyword]:
                if exception in prompt:
                    return True
        
        return False
    
    def sanitize_prompt(self, prompt: str) -> str:
        """
        Attempt to sanitize prompt by removing inappropriate parts
        Note: This is a basic implementation. In production, blocked prompts
        should be rejected rather than sanitized.
        
        Args:
            prompt: Original prompt
            
        Returns:
            Sanitized prompt
        """
        words = prompt.split()
        sanitized = []
        
        for word in words:
            word_lower = word.lower().strip(".,!?")
            if word_lower not in self.inappropriate_keywords:
                sanitized.append(word)
        
        return " ".join(sanitized)
    
    def get_filter_stats(self) -> dict:
        """Get statistics about the content filter"""
        return {
            "total_keywords": len(self.inappropriate_keywords),
            "total_patterns": len(self.problematic_patterns),
            "categories": ["violence", "adult_content", "hate_speech", "illegal_activities", "self_harm"]
        }




