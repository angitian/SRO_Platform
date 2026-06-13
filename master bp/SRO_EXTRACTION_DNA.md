# SRO Extraction DNA Documentation

## Overview
This document captures the core intelligence of the SRO extraction system, including prompt templates, regex patterns, scoring logic, and statistical extraction methods. This "DNA" will be preserved and enhanced in v.2 for immediate use in the plugin architecture.

## Current v.1 Extraction Intelligence

### 1. Core Prompt Templates

#### SRO Extraction Prompt
```python
SRO_EXTRACT_PROMPT = """
[ROLE: RESEARCH ARCHITECT]
Extract Subject-Relationship-Object triples from research text.

FORMAT:
{
  "sros": [
    {
      "subject": "Specific entity/concept",
      "relationship": "Action/relationship type",
      "object": "Target entity/concept",
      "context": "Supporting evidence",
      "confidence": 0.95,
      "section": "Abstract/Methods/Results"
    }
  ]
}

RULES:
- Extract causal relationships (X causes Y, X leads to Y)
- Extract mechanistic relationships (X inhibits/activates Y)
- Extract comparative relationships (X > Y, X < Y)
- Include statistical significance when available
- Minimum confidence: 0.7
- Maximum 10 SROs per chunk

TEXT: {chunk_text}
"""
```

#### Metadata Extraction Prompt
```python
METADATA_PROMPT = """
[ROLE: RESEARCH ARCHITECT]
Extract complete research paper metadata.

FIELDS: 
{
  "title": "Full title",
  "authors": ["Name 1", "Name 2"],
  "publication_year": integer,
  "journal_name": "Publication name",
  "doi": "DOI",
  "volume": "string or null",
  "issue": "string or null",
  "pages": "string or null",
  "abstract": "Abstract text",
  "keywords": ["keyword1", "keyword2"],
  "paper_type": "research_paper|review|conference|thesis",
  "quality_score": 0.85,
  "extraction_metadata": {"confidence": 0.9, "sections_found": ["abstract", "methodology"]}
}

RULES:
- Extract all available fields
- Use null for missing information
- Estimate confidence based on clarity
- Identify paper type from content

TEXT: {first_page_text}
"""
```

#### Bibliography Extraction Prompt
```python
BIBLIOGRAPHY_PROMPT = """
[ROLE: RESEARCH LIBRARIAN]
Extract bibliography entries in JSON format.

FORMAT:
{
  "references": [
    {
      "authors": ["Author1", "Author2"],
      "title": "Paper title",
      "journal": "Journal name",
      "year": 2023,
      "doi": "10.xxxx/xxxxxx",
      "volume": "15",
      "issue": "3",
      "pages": "123-145"
    }
  ]
}

RULES:
- Extract all references from references section
- Standardize author names
- Include DOI when available
- Validate year format

TEXT: {references_text}
"""
```

### 2. JSON Repair and Validation Patterns

#### JSON Repair Regex Patterns
```python
class JSONRepairPatterns:
    # Common JSON issues and fixes
    PATTERNS = {
        # Fix trailing commas
        r',\s*}': '}',
        r',\s*]': ']',
        
        # Fix quotes around numbers
        r'"(\d+(?:\.\d+)?)":': r'\1:',
        
        # Fix single quotes
        r"'([^']*)'": r'"\1"',
        
        # Fix missing quotes around keys
        r'(\w+):': r'"\1":',
        
        # Fix escaped quotes
        r'\\"': '"',
        
        # Fix newlines in strings
        r'\n': '\\n',
        
        # Fix tabs in strings
        r'\t': '\\t',
        
        # Fix control characters
        r'[\x00-\x1f\x7f-\x9f]': '',
    }
    
    @staticmethod
    def repair_json_string(json_str: str) -> str:
        """Apply all repair patterns to JSON string"""
        repaired = json_str
        for pattern, replacement in JSONRepairPatterns.PATTERNS.items():
            repaired = re.sub(pattern, replacement, repaired)
        return repaired
```

#### Validation Rules
```python
class SROValidationRules:
    MIN_CONFIDENCE = 0.7
    MAX_SROS_PER_CHUNK = 10
    REQUIRED_FIELDS = ['subject', 'relationship', 'object']
    
    @staticmethod
    def validate_sro(sro: dict) -> bool:
        """Validate individual SRO"""
        # Check required fields
        if not all(field in sro for field in SROValidationRules.REQUIRED_FIELDS):
            return False
        
        # Check confidence
        if sro.get('confidence', 0) < SROValidationRules.MIN_CONFIDENCE:
            return False
        
        # Check non-empty fields
        if not all(sro[field].strip() for field in SROValidationRules.REQUIRED_FIELDS):
            return False
        
        return True
    
    @staticmethod
    def validate_sro_list(sros: list) -> list:
        """Validate and filter SRO list"""
        valid_sros = []
        for sro in sros:
            if SROValidationRules.validate_sro(sro):
                valid_sros.append(sro)
        return valid_sros
```

### 3. Scoring Logic

#### Confidence Scoring Algorithm
```python
class ConfidenceScorer:
    def __init__(self):
        self.confidence_weights = {
            'explicit_causal': 0.95,
            'implicit_causal': 0.85,
            'correlation': 0.75,
            'comparison': 0.80,
            'statistical': 0.90,
            'mechanistic': 0.88
        }
        
        self.context_boosters = {
            'abstract': 0.05,
            'results': 0.10,
            'methods': 0.05,
            'conclusion': 0.08
        }
    
    def calculate_confidence(self, sro: dict, section: str = None) -> float:
        """Calculate confidence score for SRO"""
        base_confidence = 0.7  # Minimum confidence
        
        # Relationship type boost
        rel_type = sro.get('relationship_type', '').lower()
        if rel_type in self.confidence_weights:
            base_confidence = self.confidence_weights[rel_type]
        
        # Context boost
        if section and section.lower() in self.context_boosters:
            base_confidence += self.context_boosters[section.lower()]
        
        # Evidence strength
        context = sro.get('context', '')
        if len(context) > 100:  # Rich context
            base_confidence += 0.05
        
        # Statistical indicators
        if any(indicator in context.lower() for indicator in ['p-value', 'p <', 'significant', 'confidence interval']):
            base_confidence += 0.05
        
        return min(base_confidence, 0.99)  # Cap at 0.99
```

#### Quality Assessment Metrics
```python
class QualityMetrics:
    def __init__(self):
        self.quality_indicators = {
            'specificity': 0.3,  # How specific are the entities
            'completeness': 0.25,  # Are all required fields present
            'evidence_strength': 0.25,  # Quality of supporting evidence
            'consistency': 0.2  # Consistency with other SROs
        }
    
    def assess_sro_quality(self, sro: dict, chunk_sros: list) -> float:
        """Assess quality of individual SRO"""
        scores = {}
        
        # Specificity: Check if entities are specific vs generic
        subject = sro.get('subject', '')
        obj = sro.get('object', '')
        specific_entities = sum(1 for entity in [subject, obj] 
                               if len(entity.split()) > 1 or entity.istitle())
        scores['specificity'] = specific_entities / 2.0
        
        # Completeness: Check optional fields
        optional_fields = ['context', 'confidence', 'section']
        completeness = sum(1 for field in optional_fields if field in sro and sro[field])
        scores['completeness'] = completeness / len(optional_fields)
        
        # Evidence strength: Length and detail of context
        context = sro.get('context', '')
        if len(context) > 50:
            scores['evidence_strength'] = min(len(context) / 200, 1.0)
        else:
            scores['evidence_strength'] = len(context) / 50.0
        
        # Consistency: Check for contradictions
        scores['consistency'] = self._check_consistency(sro, chunk_sros)
        
        # Calculate weighted score
        total_score = sum(scores[key] * self.quality_indicators[key] 
                         for key in self.quality_indicators)
        
        return min(total_score, 1.0)
```

### 4. Statistical Extraction Methods

#### P-value and Statistical Significance Detection
```python
class StatisticalExtractor:
    def __init__(self):
        self.p_value_patterns = [
            r'p\s*[<≤=]\s*0\.(\d+)',  # p < 0.05, p ≤ 0.05
            r'p\s*=\s*0\.(\d+)',      # p = 0.05
            r'p\s*value\s*[<≤=]\s*0\.(\d+)',  # p-value < 0.05
            r'significant\s*(?:at\s*)?p\s*[<≤=]\s*0\.(\d+)',  # significant at p < 0.05
        ]
        
        self.effect_size_patterns = [
            r'(?:effect\s*size|d\s*=|cohens?\s*d)\s*=\s*([-\+]?\d*\.?\d+)',
            r'(?:r\s*=|correlation)\s*=\s*([-\+]?\d*\.?\d+)',
            r'(?:or|odds\s*ratio)\s*=\s*([-\+]?\d*\.?\d+)',
        ]
    
    def extract_statistical_measures(self, text: str) -> dict:
        """Extract p-values and effect sizes from text"""
        stats = {
            'p_values': [],
            'effect_sizes': [],
            'significance_statements': []
        }
        
        # Extract p-values
        for pattern in self.p_value_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                p_value = float(f'0.{match.group(1)}')
                stats['p_values'].append({
                    'value': p_value,
                    'text': match.group(0),
                    'significant': p_value < 0.05
                })
        
        # Extract effect sizes
        for pattern in self.effect_size_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                effect_size = float(match.group(1))
                stats['effect_sizes'].append({
                    'value': effect_size,
                    'type': self._detect_effect_type(match.group(0)),
                    'text': match.group(0)
                })
        
        # Extract significance statements
        significance_keywords = [
            'significant', 'significant difference', 'statistically significant',
            'not significant', 'non-significant', 'marginally significant'
        ]
        
        for keyword in significance_keywords:
            if keyword in text.lower():
                # Find context around the keyword
                start = max(0, text.lower().find(keyword) - 50)
                end = min(len(text), text.lower().find(keyword) + 50 + len(keyword))
                context = text[start:end].strip()
                stats['significance_statements'].append({
                    'statement': keyword,
                    'context': context,
                    'significant': 'not' not in keyword.lower()
                })
        
        return stats
    
    def _detect_effect_type(self, text: str) -> str:
        """Detect type of effect size from text"""
        text_lower = text.lower()
        if 'cohens' in text_lower or 'd=' in text_lower:
            return 'cohens_d'
        elif 'correlation' in text_lower or 'r=' in text_lower:
            return 'correlation'
        elif 'odds' in text_lower or 'or=' in text_lower:
            return 'odds_ratio'
        else:
            return 'unknown'
```

### 5. Entity Recognition and Standardization

#### Entity Type Detection
```python
class EntityTypeDetector:
    def __init__(self):
        self.entity_patterns = {
            'gene': [
                r'\b[A-Z]{2,}\d+\b',  # TP53, BRCA1
                r'\b[A-Z][a-z]+[A-Z]\w*\b',  # cMyc, p53
            ],
            'protein': [
                r'\b[A-Z][a-z]+-\d+\b',  # Protein-1
                r'\b\w+\s*protein\b',  # XYZ protein
            ],
            'disease': [
                r'\b\w+(?:\s+\w+)*\s*disease\b',
                r'\b\w+(?:\s+\w+)*\s*cancer\b',
                r'\b\w+(?:\s+\w+)*\s*syndrome\b',
            ],
            'chemical': [
                r'\b[A-Z][a-z]*\d*\b',  # Chemical formulas
                r'\b\d+[A-Za-z]+\b',  # 2,4-D
            ],
            'treatment': [
                r'\b\w+(?:\s+\w+)*\s*therapy\b',
                r'\b\w+(?:\s+\w+)*\s*treatment\b',
                r'\b\w+(?:\s+\w+)*\s*drug\b',
            ]
        }
    
    def detect_entity_type(self, entity: str) -> str:
        """Detect the type of an entity"""
        entity_lower = entity.lower()
        
        for entity_type, patterns in self.entity_patterns.items():
            for pattern in patterns:
                if re.search(pattern, entity, re.IGNORECASE):
                    return entity_type
        
        return 'unknown'
```

## Proposed v.2 DNA Enhancements

### 1. Dynamic Prompt Templates
```python
class DynamicPromptTemplate:
    def __init__(self):
        self.base_templates = {
            'sro_extraction': SRO_EXTRACT_PROMPT,
            'metadata': METADATA_PROMPT,
            'bibliography': BIBLIOGRAPHY_PROMPT
        }
        
        self.domain_modifiers = {
            'medical': {
                'focus_areas': ['pathways', 'biomarkers', 'treatments'],
                'entity_types': ['genes', 'proteins', 'diseases'],
                'relationship_types': ['inhibits', 'activates', 'regulates']
            },
            'ecology': {
                'focus_areas': ['ecosystems', 'species', 'environmental factors'],
                'entity_types': ['species', 'habitats', 'climate'],
                'relationship_types': ['affects', 'depends on', 'competes with']
            }
        }
    
    def generate_prompt(self, template_type: str, domain: str, context: dict) -> str:
        """Generate domain-specific prompt"""
        base_template = self.base_templates[template_type]
        modifiers = self.domain_modifiers.get(domain, {})
        
        # Customize prompt based on domain
        if domain in modifiers:
            domain_section = f"\nDOMAIN FOCUS: {domain.title()}\n"
            domain_section += f"Priority entities: {', '.join(modifiers.get('entity_types', []))}\n"
            domain_section += f"Key relationships: {', '.join(modifiers.get('relationship_types', []))}\n"
            
            # Insert domain section into template
            base_template = base_template.replace('RULES:', f'{domain_section}\nRULES:')
        
        return base_template.format(**context)
```

### 2. Ensemble Confidence Scoring
```python
class EnsembleConfidenceScorer:
    def __init__(self):
        self.scorers = [
            ConfidenceScorer(),
            MLConfidenceScorer(),  # New ML-based scorer
            StatisticalConfidenceScorer()  # New statistical scorer
        ]
        
        self.weights = [0.4, 0.4, 0.2]  # Weighted average
    
    def calculate_ensemble_confidence(self, sro: dict, context: dict) -> float:
        """Calculate confidence using ensemble of scorers"""
        scores = []
        
        for scorer in self.scorers:
            try:
                score = scorer.calculate_confidence(sro, context)
                scores.append(score)
            except Exception as e:
                logger.warning(f"Scorer failed: {e}")
                scores.append(0.7)  # Default confidence
        
        # Calculate weighted average
        ensemble_score = sum(score * weight for score, weight in zip(scores, self.weights))
        
        # Apply calibration
        calibrated_score = self._calibrate_score(ensemble_score)
        
        return min(calibrated_score, 0.99)
```

## Migration Strategy

### Phase 1: Extract Current DNA
1. Compile all existing prompt templates
2. Document regex patterns and validation rules
3. Extract scoring algorithms
4. Create comprehensive test suite

### Phase 2: Enhance DNA for v.2
1. Implement dynamic prompt generation
2. Add ensemble confidence scoring
3. Enhance entity recognition
4. Add domain-specific adaptations

### Phase 3: Plugin Integration
1. Wrap DNA in plugin-compatible interfaces
2. Create DNA registry for version management
3. Implement DNA update mechanisms
4. Add performance monitoring

## Conclusion

The SRO Extraction DNA represents the core intelligence of the system. By preserving and enhancing this DNA in v.2, we ensure:
- **Continuity**: Existing extraction quality is maintained
- **Enhancement**: New capabilities are built on proven foundations
- **Flexibility**: DNA can be adapted for different domains
- **Evolution**: Continuous improvement through ensemble methods

This DNA will be the foundation for all plugins in the v.2 multi-agent system, ensuring consistent, high-quality extraction across all domains.
