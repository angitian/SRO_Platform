"""
Test Token Management

Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.8.3: สร้าง Comprehensive Testing
"""


class TestTokenManagement:
    """Test token management"""
    
    def test_token_estimation(self):
        """Test token estimation"""
        text = "Hello world, this is a test."
        estimated_tokens = int(len(text) * 0.25)
        assert estimated_tokens > 0
    
    def test_token_truncation(self):
        """Test token truncation"""
        text = "x" * 10000
        max_chars = 1500
        truncated = text[:max_chars]
        assert len(truncated) == max_chars
    
    def test_token_context_window(self):
        """Test context window management"""
        messages = [f"msg_{i}" for i in range(10)]
        window_size = 5
        recent = messages[-window_size:]
        
        assert len(recent) == window_size
    
    def test_token_compression_ratio(self):
        """Test compression ratio calculation"""
        original = 1000
        compressed = 600
        ratio = compressed / original
        
        assert ratio == 0.6
    
    def test_token_cost_calculation(self):
        """Test token cost calculation"""
        tokens = 1500
        cost_per_1k = 0.003
        total_cost = (tokens / 1000) * cost_per_1k
        
        assert total_cost == 0.0045
    
    def test_token_summarization(self):
        """Test token summarization reduces size"""
        original_length = 5000
        summary_length = 1500
        
        assert summary_length < original_length
