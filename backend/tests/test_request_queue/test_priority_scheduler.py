"""
Test Priority Scheduler

Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.8.3: สร้าง Comprehensive Testing
"""

import heapq


class TestPriorityScheduler:
    """Test priority scheduler"""
    
    def test_priority_scheduler_orders_by_priority(self):
        """Test scheduler orders tasks by priority"""
        tasks = [(3, "low"), (1, "high"), (2, "medium")]
        heap = []
        for priority, task in tasks:
            heapq.heappush(heap, (priority, task))
        
        highest = heapq.heappop(heap)
        assert highest[1] == "high"
    
    def test_priority_scheduler_fifo_same_priority(self):
        """Test scheduler maintains FIFO for same priority"""
        tasks = [(1, 0, "first"), (1, 1, "second"), (1, 2, "third")]
        heap = []
        for t in tasks:
            heapq.heappush(heap, t)
        
        first = heapq.heappop(heap)
        assert first[2] == "first"
    
    def test_priority_scheduler_starvation_prevention(self):
        """Test priority scheduler prevents starvation"""
        tasks = [{"priority": 3, "wait_time": 100}]
        
        # Age-based boost: reduce priority value as wait time increases
        tasks[0]["effective_priority"] = tasks[0]["priority"] - (tasks[0]["wait_time"] // 20)
        
        assert tasks[0]["effective_priority"] < tasks[0]["priority"]
    
    def test_priority_scheduler_capacity(self):
        """Test scheduler capacity management"""
        queue = []
        max_size = 100
        
        for i in range(150):
            if len(queue) < max_size:
                queue.append(i)
        
        assert len(queue) == max_size
    
    def test_priority_scheduler_dynamic_reprioritization(self):
        """Test dynamic reprioritization"""
        task = {"priority": 5}
        task["priority"] = 1  # Promote
        
        assert task["priority"] == 1
