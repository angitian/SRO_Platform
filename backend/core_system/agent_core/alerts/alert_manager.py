"""
Alert Manager for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Alert Manager
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.5.3: สร้าง Alert System
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class AlertRoute:
    """Alert route definition"""
    route_id: str
    condition: Dict[str, Any]
    destinations: List[str]
    priority: int = 0


@dataclass
class SuppressionRule:
    """Alert suppression rule"""
    rule_id: str
    condition: Dict[str, Any]
    duration: float  # seconds
    max_occurrences: int


class AlertManager:
    """
    Alert Manager for routing and managing alerts
    
    Implements:
    - Alert routing
    - Alert aggregation
    - Alert suppression
    - Alert history
    """
    
    def __init__(self, manager_id: str):
        self._manager_id = manager_id
        
        # Alert routes
        self._routes: Dict[str, AlertRoute] = {}
        
        # Suppression rules
        self._suppression_rules: Dict[str, SuppressionRule] = {}
        
        # Suppression tracking
        self._suppression_tracking: Dict[str, Dict[str, Any]] = {}
        
        # Alert history
        self._alert_history: List[Dict[str, Any]] = []
        
        # Aggregation buffer
        self._aggregation_buffer: Dict[str, List[Dict[str, Any]]] = {}
        
        # Aggregation timeout
        self._aggregation_timeout = 60.0  # seconds
        
        logger.info(f"AlertManager '{manager_id}' initialized")
    
    def get_manager_id(self) -> str:
        """Get manager ID"""
        return self._manager_id
    
    def add_route(self, route: AlertRoute) -> None:
        """
        Add an alert route
        
        Args:
            route: Route to add
        """
        self._routes[route.route_id] = route
        logger.debug(f"Added alert route '{route.route_id}'")
    
    def remove_route(self, route_id: str) -> bool:
        """
        Remove an alert route
        
        Args:
            route_id: Route identifier
        
        Returns:
            True if route was removed
        """
        if route_id in self._routes:
            del self._routes[route_id]
            logger.debug(f"Removed alert route '{route_id}'")
            return True
        return False
    
    def route_alert(self, alert: Dict[str, Any]) -> List[str]:
        """
        Route an alert based on configured routes
        
        Args:
            alert: Alert data
        
        Returns:
            List of destination IDs
        """
        destinations = []
        
        # Sort routes by priority
        sorted_routes = sorted(
            self._routes.values(),
            key=lambda r: r.priority,
            reverse=True
        )
        
        # Find matching routes
        for route in sorted_routes:
            if self._check_condition(route.condition, alert):
                destinations.extend(route.destinations)
                break  # Stop at first matching route
        
        # Add to history
        self._add_to_history(alert, destinations)
        
        return destinations
    
    def _check_condition(self, condition: Dict[str, Any], data: Dict[str, Any]) -> bool:
        """
        Check if condition matches data
        
        Args:
            condition: Condition to check
            data: Data to check against
        
        Returns:
            True if condition matches
        """
        for key, expected_value in condition.items():
            actual_value = data.get(key)
            
            if actual_value is None:
                return False
            
            if isinstance(expected_value, (int, float)):
                if actual_value < expected_value:
                    return False
            elif isinstance(expected_value, str):
                if actual_value != expected_value:
                    return False
            elif isinstance(expected_value, bool):
                if actual_value != expected_value:
                    return False
        
        return True
    
    def add_suppression_rule(self, rule: SuppressionRule) -> None:
        """
        Add a suppression rule
        
        Args:
            rule: Suppression rule to add
        """
        self._suppression_rules[rule.rule_id] = rule
        logger.debug(f"Added suppression rule '{rule.rule_id}'")
    
    def remove_suppression_rule(self, rule_id: str) -> bool:
        """
        Remove a suppression rule
        
        Args:
            rule_id: Rule identifier
        
        Returns:
            True if rule was removed
        """
        if rule_id in self._suppression_rules:
            del self._suppression_rules[rule_id]
            logger.debug(f"Removed suppression rule '{rule_id}'")
            return True
        return False
    
    def should_suppress(self, alert: Dict[str, Any]) -> Optional[str]:
        """
        Check if an alert should be suppressed
        
        Args:
            alert: Alert data
        
        Returns:
            Rule ID if suppressed, None otherwise
        """
        for rule_id, rule in self._suppression_rules.items():
            if self._check_condition(rule.condition, alert):
                # Check suppression tracking
                tracking = self._suppression_tracking.get(rule_id)
                
                if tracking is None:
                    # First occurrence
                    self._suppression_tracking[rule_id] = {
                        'start_time': time.time(),
                        'occurrences': 1
                    }
                else:
                    # Check duration
                    if time.time() - tracking['start_time'] >= rule.duration:
                        # Reset tracking
                        self._suppression_tracking[rule_id] = {
                            'start_time': time.time(),
                            'occurrences': 1
                        }
                    else:
                        # Increment occurrences
                        tracking['occurrences'] += 1
                        
                        # Check max occurrences
                        if tracking['occurrences'] <= rule.max_occurrences:
                            return rule_id
                        else:
                            # Reset
                            self._suppression_tracking[rule_id] = {
                                'start_time': time.time(),
                                'occurrences': 1
                            }
        
        return None
    
    def aggregate_alert(self, alert: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Aggregate alerts based on similarity
        
        Args:
            alert: Alert to aggregate
        
        Returns:
            Aggregated alert or None if added to buffer
        """
        # Create aggregation key
        aggregation_key = self._create_aggregation_key(alert)
        
        if aggregation_key not in self._aggregation_buffer:
            self._aggregation_buffer[aggregation_key] = []
        
        self._aggregation_buffer[aggregation_key].append(alert)
        
        # Check if aggregation timeout has passed
        if len(self._aggregation_buffer[aggregation_key]) > 1:
            # Return aggregated alert
            aggregated = self._create_aggregated_alert(self._aggregation_buffer[aggregation_key])
            del self._aggregation_buffer[aggregation_key]
            return aggregated
        
        return None
    
    def _create_aggregation_key(self, alert: Dict[str, Any]) -> str:
        """
        Create aggregation key for an alert
        
        Args:
            alert: Alert data
        
        Returns:
            Aggregation key
        """
        # Use alert type and source as key
        alert_type = alert.get('type', 'unknown')
        source = alert.get('source', 'unknown')
        return f"{alert_type}:{source}"
    
    def _create_aggregated_alert(self, alerts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Create aggregated alert from multiple alerts
        
        Args:
            alerts: List of alerts to aggregate
        
        Returns:
            Aggregated alert
        """
        first = alerts[0]
        
        aggregated = {
            'type': first.get('type'),
            'source': first.get('source'),
            'count': len(alerts),
            'first_occurrence': min(a.get('timestamp', 0) for a in alerts),
            'last_occurrence': max(a.get('timestamp', 0) for a in alerts),
            'messages': [a.get('message', '') for a in alerts],
            'original_alerts': alerts
        }
        
        return aggregated
    
    def flush_aggregations(self) -> List[Dict[str, Any]]:
        """
        Flush all buffered aggregations
        
        Returns:
            List of aggregated alerts
        """
        aggregated_alerts = []
        
        for key, alerts in self._aggregation_buffer.items():
            if len(alerts) > 1:
                aggregated = self._create_aggregated_alert(alerts)
                aggregated_alerts.append(aggregated)
            else:
                aggregated_alerts.append(alerts[0])
        
        self._aggregation_buffer.clear()
        
        return aggregated_alerts
    
    def _add_to_history(self, alert: Dict[str, Any], destinations: List[str]) -> None:
        """
        Add alert to history
        
        Args:
            alert: Alert data
            destinations: Routing destinations
        """
        history_entry = {
            'alert': alert,
            'destinations': destinations,
            'timestamp': time.time()
        }
        
        self._alert_history.append(history_entry)
        
        # Keep history manageable
        if len(self._alert_history) > 1000:
            self._alert_history.pop(0)
    
    def get_alert_history(
        self,
        limit: int = 100,
        alert_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get alert history
        
        Args:
            limit: Maximum number of entries
            alert_type: Filter by alert type
        
        Returns:
            Alert history
        """
        history = self._alert_history[-limit:]
        
        if alert_type:
            history = [
                entry for entry in history
                if entry['alert'].get('type') == alert_type
            ]
        
        return history
    
    def get_suppression_status(self) -> Dict[str, Any]:
        """Get suppression status"""
        status = {}
        
        for rule_id, tracking in self._suppression_tracking.items():
            rule = self._suppression_rules.get(rule_id)
            if rule:
                elapsed = time.time() - tracking['start_time']
                remaining = max(0, rule.duration - elapsed)
                
                status[rule_id] = {
                    'occurrences': tracking['occurrences'],
                    'max_occurrences': rule.max_occurrences,
                    'remaining_duration': remaining
                }
        
        return status
    
    def clear_suppression_tracking(self, rule_id: Optional[str] = None) -> None:
        """
        Clear suppression tracking
        
        Args:
            rule_id: Specific rule ID to clear, or None for all
        """
        if rule_id:
            if rule_id in self._suppression_tracking:
                del self._suppression_tracking[rule_id]
                logger.debug(f"Cleared suppression tracking for '{rule_id}'")
        else:
            self._suppression_tracking.clear()
            logger.debug("Cleared all suppression tracking")
