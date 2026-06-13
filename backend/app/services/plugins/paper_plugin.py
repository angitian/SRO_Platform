"""
Paper Plugin Extractor for SRO App V2

Plugin extractor for Research Paper analysis
"""

import os
from app.services.plugins.base import PluginExtractor


class PaperPluginExtractor(PluginExtractor):
    """Paper-specific plugin extractor"""
    
    def get_prompt(self) -> str:
        """
        Get the prompt template for Paper SRO extraction from file
        
        Returns:
            Prompt template string
        """
        # Try to load from file first
        prompt_file = os.path.join(os.path.dirname(__file__), "paper_prompt.txt")
        if os.path.exists(prompt_file):
            with open(prompt_file, "r", encoding="utf-8") as f:
                return f.read()
        
        # Fallback to hardcoded prompt
        return """From the research paper text, extract Subject-Relationship-Object (SRO) triples:
- Subject = concept/entity/methodology/hypothesis/finding
- Relationship = causes/inhibits/activates/regulates/increases/decreases/correlates_with/binds_to/affects
- Object = concept/entity/result/finding/mechanism/pathway

Output as JSON array only with confidence score (0-1) and entity types:
[
  {
    "subject": "...",
    "relationship_type": "causes|inhibits|activates|regulates|increases|decreases|correlates_with|binds_to|affects",
    "object": "...",
    "context": "...",
    "confidence": 0.8,
    "subject_type": "concept|entity|methodology|hypothesis|finding",
    "object_type": "concept|entity|result|finding|mechanism|pathway"
  }
]

Text:
{text}"""
    
    def post_process(self, raw_sros: list) -> list:
        """
        Post-process raw SROs from LLM output for Paper
        
        Args:
            raw_sros: Raw SROs from LLM
        
        Returns:
            Processed SROs
        """
        # TODO: Implement Paper-specific post-processing
        # This is a stub implementation for Step 3
        return raw_sros

