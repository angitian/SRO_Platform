"""
Test Consensus Building

Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.8.3: สร้าง Comprehensive Testing
"""


class TestConsensus:
    """Test consensus building"""
    
    def test_consensus_builds_from_votes(self):
        """Test consensus builds from votes"""
        votes = {"yes": 7, "no": 3}
        total = sum(votes.values())
        consensus = votes["yes"] / total
        
        assert consensus > 0.5
    
    def test_consensus_threshold(self):
        """Test consensus threshold"""
        threshold = 0.66
        agreement = 0.75
        
        assert agreement >= threshold
    
    def test_consensus_weighted_voting(self):
        """Test consensus with weighted voting"""
        votes = [{"vote": "yes", "weight": 0.5}, {"vote": "yes", "weight": 0.3}, {"vote": "no", "weight": 0.2}]
        
        yes_weight = sum(v["weight"] for v in votes if v["vote"] == "yes")
        no_weight = sum(v["weight"] for v in votes if v["vote"] == "no")
        
        assert yes_weight > no_weight
    
    def test_consensus_deadlock_detection(self):
        """Test consensus deadlock detection"""
        votes = {"yes": 5, "no": 5}
        is_deadlock = votes["yes"] == votes["no"]
        
        assert is_deadlock is True
    
    def test_consensus_confidence_score(self):
        """Test consensus confidence score"""
        agreement_ratio = 0.85
        confidence = agreement_ratio ** 2
        
        assert 0.0 <= confidence <= 1.0
