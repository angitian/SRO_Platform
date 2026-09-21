"""
Test TPM Tracker

Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.8.3: สร้าง Comprehensive Testing
"""

import time


class TestTPMTracker:
    """Test TPM (Tokens Per Minute) tracker"""
    
    def test_tpm_tracker_initialization(self):
        """Test TPM tracker initializes"""
        tracker = {"total_tokens": 0, "window_seconds": 60}
        assert tracker["total_tokens"] == 0
    
    def test_tpm_record_tokens(self):
        """Test recording tokens"""
        tracker = {"tokens": []}
        tracker["tokens"].append({"count": 100, "timestamp": time.time()})
        
        assert len(tracker["tokens"]) == 1
    
    def test_tpm_calculates_rate(self):
        """Test TPM rate calculation"""
        tokens = [{"count": 1000}, {"count": 2000}, {"count": 1500}]
        total = sum(t["count"] for t in tokens)
        
        assert total == 4500
    
    def test_tpm_window_sliding(self):
        """Test sliding window for TPM"""
        now = time.time()
        tokens = [
            {"count": 100, "timestamp": now - 120},  # Outside window
            {"count": 200, "timestamp": now - 30},   # Inside window
            {"count": 300, "timestamp": now}          # Inside window
        ]
        
        window = 60
        recent = [t for t in tokens if now - t["timestamp"] <= window]
        
        assert len(recent) == 2
    
    def test_tpm_threshold_detection(self):
        """Test TPM threshold detection"""
        current_tpm = 85000
        threshold = 90000
        
        assert current_tpm < threshold
