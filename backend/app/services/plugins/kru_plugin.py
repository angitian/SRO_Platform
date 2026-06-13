"""
KRU Plugin Extractor for SRO App V2

Plugin extractor for KRU (Knowledge Representation for Education)
"""

import os
from app.services.plugins.base import PluginExtractor


class KRUPluginExtractor(PluginExtractor):
    """KRU-specific plugin extractor"""
    
    def get_prompt(self) -> str:
        """
        Get the prompt template for KRU SRO extraction from file
        
        Returns:
            Prompt template string
        """
        # Try to load from file first
        prompt_file = os.path.join(os.path.dirname(__file__), "kru_prompt.txt")
        if os.path.exists(prompt_file):
            with open(prompt_file, "r", encoding="utf-8") as f:
                return f.read()
        
        # Fallback to hardcoded prompt
        return """ต่อไปนี้คือแผนการสอน วิเคราะห์เพื่อสกัด Subject-Relationship-Object (SRO) โดย:
- Subject = ผู้สอน/ผู้เรียน/แนวคิด/หัวข้อเรียน/แหล่งเรียนรู้
- Relationship = กิจกรรม/วิธีการ/กระบวนการ/ผลลัพธ์/ส่งผลให้/เชื่อมโยง
- Object = สาระ/ทักษะ/ความรู้/ผลลัพธ์การเรียนรู้/เป้าหมายการเรียนรู้

Output เป็น JSON array เท่านั้น พร้อม confidence score (0-1) และ entity types:
[
  {
    "subject": "...",
    "relationship_type": "teaches|learns|uses|assesses|prepares|facilitates|encourages",
    "object": "...",
    "context": "...",
    "confidence": 0.8,
    "subject_type": "person|concept|skill|knowledge|resource",
    "object_type": "person|concept|skill|knowledge|resource"
  }
]

ข้อความ:
{text}"""
    
    def post_process(self, raw_sros: list) -> list:
        """
        Post-process raw SROs from LLM output for KRU
        
        Args:
            raw_sros: Raw SROs from LLM
        
        Returns:
            Processed SROs
        """
        # TODO: Implement KRU-specific post-processing
        # This is a stub implementation for Step 3
        return raw_sros

