"""
Alert System for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Alert System
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.5.3: สร้าง Alert System
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class AlertPriority(Enum):
    """Alert priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertChannel(Enum):
    """Alert channel types"""
    EMAIL = "email"
    SMS = "sms"
    SLACK = "slack"
    WEBHOOK = "webhook"
    IN_APP = "in_app"


@dataclass
class Alert:
    """Alert definition"""
    alert_id: str
    title: str
    message: str
    priority: AlertPriority
    channels: List[AlertChannel]
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    acknowledged: bool = False
    escalated: bool = False


@dataclass
class EscalationRule:
    """Escalation rule definition"""
    rule_id: str
    priority: AlertPriority
    escalation_time: float  # seconds
    escalation_priority: AlertPriority
    additional_channels: List[AlertChannel]


class AlertSystem:
    """
    Alert System with multi-channel support
    
    Implements:
    - Multi-channel alerting
    - Alert prioritization
    - Alert escalation
    - Alert analytics
    """
    
    def __init__(self, system_id: str):
        self._system_id = system_id
        
        # Alert storage
        self._alerts: Dict[str, Alert] = {}
        
        # Escalation rules
        self._escalation_rules: Dict[str, EscalationRule] = {}
        
        # Channel configurations
        self._channel_configs: Dict[AlertChannel, Dict[str, Any]] = {}
        
        # Alert analytics
        self._analytics = {
            'total_alerts': 0,
            'by_priority': {p.value: 0 for p in AlertPriority},
            'by_channel': {c.value: 0 for c in AlertChannel},
            'acknowledged': 0,
            'escalated': 0
        }
        
        # Initialize default escalation rules
        self._initialize_default_escalation_rules()
        
        logger.info(f"AlertSystem '{system_id}' initialized")
    
    def get_system_id(self) -> str:
        """Get system ID"""
        return self._system_id
    
    def _initialize_default_escalation_rules(self) -> None:
        """Initialize default escalation rules"""
        default_rules = [
            EscalationRule(
                rule_id="high_escalate",
                priority=AlertPriority.HIGH,
                escalation_time=300,  # 5 minutes
                escalation_priority=AlertPriority.CRITICAL,
                additional_channels=[AlertChannel.SMS]
            ),
            EscalationRule(
                rule_id="medium_escalate",
                priority=AlertPriority.MEDIUM,
                escalation_time=600,  # 10 minutes
                escalation_priority=AlertPriority.HIGH,
                additional_channels=[AlertChannel.SLACK]
            )
        ]
        
        for rule in default_rules:
            self._escalation_rules[rule.rule_id] = rule
    
    def create_alert(
        self,
        title: str,
        message: str,
        priority: AlertPriority,
        channels: List[AlertChannel],
        metadata: Optional[Dict[str, Any]] = None
    ) -> Alert:
        """
        Create a new alert
        
        Args:
            title: Alert title
            message: Alert message
            priority: Alert priority
            channels: Channels to send alert to
            metadata: Additional metadata
        
        Returns:
            Created alert
        """
        alert = Alert(
            alert_id=f"alert_{int(time.time())}",
            title=title,
            message=message,
            priority=priority,
            channels=channels,
            metadata=metadata or {},
            timestamp=time.time()
        )
        
        self._alerts[alert.alert_id] = alert
        
        # Update analytics
        self._analytics['total_alerts'] += 1
        self._analytics['by_priority'][priority.value] += 1
        for channel in channels:
            self._analytics['by_channel'][channel.value] += 1
        
        logger.info(f"Created alert '{alert.alert_id}': {title} (priority: {priority.value})")
        
        return alert
    
    def acknowledge_alert(self, alert_id: str) -> bool:
        """
        Acknowledge an alert
        
        Args:
            alert_id: Alert identifier
        
        Returns:
            True if alert was acknowledged
        """
        if alert_id not in self._alerts:
            return False
        
        self._alerts[alert_id].acknowledged = True
        self._analytics['acknowledged'] += 1
        
        logger.info(f"Acknowledged alert '{alert_id}'")
        return True
    
    def escalate_alert(self, alert_id: str) -> Optional[Alert]:
        """
        Escalate an alert based on rules
        
        Args:
            alert_id: Alert identifier
        
        Returns:
            Escalated alert or None if no escalation occurred
        """
        if alert_id not in self._alerts:
            return None
        
        alert = self._alerts[alert_id]
        
        # Find applicable escalation rule
        for rule in self._escalation_rules.values():
            if rule.priority == alert.priority:
                # Check if enough time has passed
                if time.time() - alert.timestamp >= rule.escalation_time:
                    # Escalate
                    alert.priority = rule.escalation_priority
                    alert.channels.extend(rule.additional_channels)
                    alert.escalated = True
                    self._analytics['escalated'] += 1
                    
                    logger.info(f"Escalated alert '{alert_id}' to {rule.escalation_priority.value}")
                    return alert
        
        return None
    
    def check_escalations(self) -> List[Alert]:
        """
        Check all alerts for potential escalation
        
        Returns:
            List of escalated alerts
        """
        escalated = []
        
        for alert_id in self._alerts:
            escalated_alert = self.escalate_alert(alert_id)
            if escalated_alert:
                escalated.append(escalated_alert)
        
        return escalated
    
    def get_alert(self, alert_id: str) -> Optional[Alert]:
        """
        Get an alert by ID
        
        Args:
            alert_id: Alert identifier
        
        Returns:
            Alert or None if not found
        """
        return self._alerts.get(alert_id)
    
    def get_alerts_by_priority(self, priority: AlertPriority) -> List[Alert]:
        """
        Get alerts by priority
        
        Args:
            priority: Priority level
        
        Returns:
            List of alerts with given priority
        """
        return [a for a in self._alerts.values() if a.priority == priority]
    
    def get_unacknowledged_alerts(self) -> List[Alert]:
        """Get all unacknowledged alerts"""
        return [a for a in self._alerts.values() if not a.acknowledged]
    
    def get_alert_history(self, limit: int = 100) -> List[Alert]:
        """
        Get alert history
        
        Args:
            limit: Maximum number of alerts to return
        
        Returns:
            List of alerts sorted by timestamp
        """
        return sorted(self._alerts.values(), key=lambda a: a.timestamp, reverse=True)[:limit]
    
    def configure_channel(self, channel: AlertChannel, config: Dict[str, Any]) -> None:
        """
        Configure an alert channel
        
        Args:
            channel: Channel to configure
            config: Configuration parameters
        """
        self._channel_configs[channel] = config
        logger.debug(f"Configured channel '{channel.value}'")
    
    def get_channel_config(self, channel: AlertChannel) -> Dict[str, Any]:
        """
        Get channel configuration
        
        Args:
            channel: Channel to get config for
        
        Returns:
            Channel configuration
        """
        return self._channel_configs.get(channel, {})
    
    def add_escalation_rule(self, rule: EscalationRule) -> None:
        """
        Add an escalation rule
        
        Args:
            rule: Escalation rule to add
        """
        self._escalation_rules[rule.rule_id] = rule
        logger.debug(f"Added escalation rule '{rule.rule_id}'")
    
    def remove_escalation_rule(self, rule_id: str) -> bool:
        """
        Remove an escalation rule
        
        Args:
            rule_id: Rule identifier
        
        Returns:
            True if rule was removed
        """
        if rule_id in self._escalation_rules:
            del self._escalation_rules[rule_id]
            logger.debug(f"Removed escalation rule '{rule_id}'")
            return True
        return False
    
    def get_analytics(self) -> Dict[str, Any]:
        """Get alert analytics"""
        return self._analytics.copy()
    
    def get_alert_statistics(self) -> Dict[str, Any]:
        """Get detailed alert statistics"""
        total = self._analytics['total_alerts']
        
        if total == 0:
            return {
                'total_alerts': 0,
                'acknowledgment_rate': 0.0,
                'escalation_rate': 0.0
            }
        
        return {
            'total_alerts': total,
            'acknowledgment_rate': self._analytics['acknowledged'] / total,
            'escalation_rate': self._analytics['escalated'] / total,
            'by_priority': self._analytics['by_priority'].copy(),
            'by_channel': self._analytics['by_channel'].copy()
        }
