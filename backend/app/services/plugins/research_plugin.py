"""
Research Plugin Extractor for SRO App V2

Plugin extractor for general research analysis
"""

from app.services.plugins.base import PluginExtractor


class ResearchPluginExtractor(PluginExtractor):
    """Research-specific plugin extractor"""
    
    def get_prompt(self) -> str:
        """
        Get the prompt template for Research SRO extraction
        
        Returns:
            Prompt template string
        """
        return """From the research text, extract Subject-Relationship-Object (SRO) triples:
- Subject = concept/entity/methodology
- Relationship = verb/connector/causation
- Object = concept/entity/result/finding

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
        Post-process raw SROs from LLM output for Research
        
        Args:
            raw_sros: Raw SROs from LLM
        
        Returns:
            Processed SROs
        """
        # TODO: Implement Research-specific post-processing
        # This is a stub implementation for Step 3
        return raw_sros
