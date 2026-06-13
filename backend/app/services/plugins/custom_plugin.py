"""
Custom Plugin Extractor for SRO App V2

Plugin extractor for custom use cases
"""

from app.services.plugins.base import PluginExtractor


class CustomPluginExtractor(PluginExtractor):
    """Custom plugin extractor"""
    
    def get_prompt(self) -> str:
        """
        Get the prompt template for Custom SRO extraction
        
        Returns:
            Prompt template string
        """
        return """Extract Subject-Relationship-Object (SRO) triples from the text:
- Subject = concept/entity
- Relationship = verb/connector
- Object = concept/entity

Output as JSON array with confidence score (0-1):
[
  {
    "subject": "...",
    "relationship_type": "...",
    "object": "...",
    "context": "...",
    "confidence": 0.8,
    "subject_type": "concept",
    "object_type": "concept"
  }
]

Text:
{text}"""
    
    def post_process(self, raw_sros: list) -> list:
        """
        Post-process raw SROs from LLM output for Custom
        
        Args:
            raw_sros: Raw SROs from LLM
        
        Returns:
            Processed SROs
        """
        # TODO: Implement Custom-specific post-processing
        # This is a stub implementation for Step 3
        return raw_sros
