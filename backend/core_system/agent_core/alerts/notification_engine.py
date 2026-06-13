"""
Notification Engine for Phase 3 - Advanced Agent System Implementation

Reference: AI_DEBATE_SYSTEM_ARCHITECTURE.md - Notification Engine
Reference: PHASE_3_COMMANDS.md - คำสั่งที่ 3.5.3: สร้าง Alert System
"""

import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class NotificationFormat(Enum):
    """Notification format types"""
    HTML = "html"
    PLAIN_TEXT = "plain_text"
    MARKDOWN = "markdown"
    JSON = "json"


class NotificationStatus(Enum):
    """Notification delivery status"""
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    DELIVERED = "delivered"


@dataclass
class NotificationTemplate:
    """Notification template definition"""
    template_id: str
    name: str
    subject_template: str
    body_template: str
    format: NotificationFormat
    variables: List[str] = field(default_factory=list)


@dataclass
class DeliveryRecord:
    """Delivery record for tracking"""
    record_id: str
    notification_id: str
    channel: str
    recipient: str
    status: NotificationStatus
    timestamp: float
    error_message: Optional[str] = None


@dataclass
class UserPreferences:
    """User notification preferences"""
    user_id: str
    preferred_channels: List[str]
    preferred_format: NotificationFormat
    quiet_hours: Optional[Dict[str, Any]] = None
    min_priority: str = "low"


class NotificationEngine:
    """
    Notification Engine for multi-format notifications
    
    Implements:
    - Multi-format notifications
    - Delivery tracking
    - Notification templates
    - User preferences
    """
    
    def __init__(self, engine_id: str):
        self._engine_id = engine_id
        
        # Notification templates
        self._templates: Dict[str, NotificationTemplate] = {}
        
        # Delivery records
        self._delivery_records: List[DeliveryRecord] = []
        
        # User preferences
        self._user_preferences: Dict[str, UserPreferences] = {}
        
        # Initialize default templates
        self._initialize_default_templates()
        
        logger.info(f"NotificationEngine '{engine_id}' initialized")
    
    def get_engine_id(self) -> str:
        """Get engine ID"""
        return self._engine_id
    
    def _initialize_default_templates(self) -> None:
        """Initialize default notification templates"""
        default_templates = [
            NotificationTemplate(
                template_id="alert_critical",
                name="Critical Alert",
                subject_template="[CRITICAL] {title}",
                body_template="<h1>{title}</h1><p>{message}</p><p><strong>Priority:</strong> {priority}</p><p><strong>Timestamp:</strong> {timestamp}</p>",
                format=NotificationFormat.HTML,
                variables=["title", "message", "priority", "timestamp"]
            ),
            NotificationTemplate(
                template_id="alert_standard",
                name="Standard Alert",
                subject_template="[ALERT] {title}",
                body_template="## {title}\n\n{message}\n\n**Priority:** {priority}\n**Timestamp:** {timestamp}",
                format=NotificationFormat.MARKDOWN,
                variables=["title", "message", "priority", "timestamp"]
            ),
            NotificationTemplate(
                template_id="alert_low",
                name="Low Priority Alert",
                subject_template="[INFO] {title}",
                body_template="{title}: {message}",
                format=NotificationFormat.PLAIN_TEXT,
                variables=["title", "message"]
            )
        ]
        
        for template in default_templates:
            self._templates[template.template_id] = template
    
    def add_template(self, template: NotificationTemplate) -> None:
        """
        Add a notification template
        
        Args:
            template: Template to add
        """
        self._templates[template.template_id] = template
        logger.debug(f"Added notification template '{template.template_id}'")
    
    def remove_template(self, template_id: str) -> bool:
        """
        Remove a notification template
        
        Args:
            template_id: Template identifier
        
        Returns:
            True if template was removed
        """
        if template_id in self._templates:
            del self._templates[template_id]
            logger.debug(f"Removed notification template '{template_id}'")
            return True
        return False
    
    def render_notification(
        self,
        template_id: str,
        variables: Dict[str, Any],
        format_override: Optional[NotificationFormat] = None
    ) -> Dict[str, Any]:
        """
        Render a notification from template
        
        Args:
            template_id: Template identifier
            variables: Template variables
            format_override: Override format
        
        Returns:
            Rendered notification
        """
        template = self._templates.get(template_id)
        
        if not template:
            return {
                'success': False,
                'error': f"Template '{template_id}' not found"
            }
        
        # Render subject
        subject = template.subject_template
        for var, value in variables.items():
            subject = subject.replace(f"{{{var}}}", str(value))
        
        # Render body
        body = template.body_template
        for var, value in variables.items():
            body = body.replace(f"{{{var}}}", str(value))
        
        # Determine format
        notification_format = format_override or template.format
        
        return {
            'success': True,
            'subject': subject,
            'body': body,
            'format': notification_format.value,
            'template_id': template_id
        }
    
    async def send_notification(
        self,
        recipient: str,
        channel: str,
        notification: Dict[str, Any]
    ) -> DeliveryRecord:
        """
        Send a notification
        
        Args:
            recipient: Recipient identifier
            channel: Notification channel
            notification: Notification data
        
        Returns:
            Delivery record
        """
        notification_id = f"notif_{int(time.time())}"
        
        # Simulate sending
        try:
            # In real implementation, this would send via actual channel
            logger.info(f"Sending notification '{notification_id}' to {recipient} via {channel}")
            
            status = NotificationStatus.SENT
            
            # Simulate delivery for some channels
            if channel in ['in_app', 'slack']:
                status = NotificationStatus.DELIVERED
            
        except Exception as e:
            logger.error(f"Failed to send notification: {str(e)}")
            status = NotificationStatus.FAILED
        
        # Create delivery record
        record = DeliveryRecord(
            record_id=f"record_{int(time.time())}",
            notification_id=notification_id,
            channel=channel,
            recipient=recipient,
            status=status,
            timestamp=time.time(),
            error_message=None if status != NotificationStatus.FAILED else "Send failed"
        )
        
        # Store record
        self._delivery_records.append(record)
        
        # Keep records manageable
        if len(self._delivery_records) > 1000:
            self._delivery_records.pop(0)
        
        return record
    
    async def send_to_user(
        self,
        user_id: str,
        notification: Dict[str, Any],
        channels_override: Optional[List[str]] = None
    ) -> List[DeliveryRecord]:
        """
        Send notification to user based on preferences
        
        Args:
            user_id: User identifier
            notification: Notification data
            channels_override: Override preferred channels
        
        Returns:
            List of delivery records
        """
        preferences = self._user_preferences.get(user_id)
        
        if not preferences:
            # Use default channels
            channels = channels_override or ['email']
        else:
            channels = channels_override or preferences.preferred_channels
        
        records = []
        for channel in channels:
            record = await self.send_notification(user_id, channel, notification)
            records.append(record)
        
        return records
    
    def set_user_preferences(self, preferences: UserPreferences) -> None:
        """
        Set user notification preferences
        
        Args:
            preferences: User preferences to set
        """
        self._user_preferences[preferences.user_id] = preferences
        logger.debug(f"Set preferences for user '{preferences.user_id}'")
    
    def get_user_preferences(self, user_id: str) -> Optional[UserPreferences]:
        """
        Get user preferences
        
        Args:
            user_id: User identifier
        
        Returns:
            User preferences or None if not found
        """
        return self._user_preferences.get(user_id)
    
    def get_delivery_records(
        self,
        notification_id: Optional[str] = None,
        recipient: Optional[str] = None,
        limit: int = 100
    ) -> List[DeliveryRecord]:
        """
        Get delivery records
        
        Args:
            notification_id: Filter by notification ID
            recipient: Filter by recipient
            limit: Maximum number of records
        
        Returns:
            Delivery records
        """
        records = self._delivery_records
        
        if notification_id:
            records = [r for r in records if r.notification_id == notification_id]
        
        if recipient:
            records = [r for r in records if r.recipient == recipient]
        
        return records[-limit:]
    
    def get_delivery_statistics(self) -> Dict[str, Any]:
        """Get delivery statistics"""
        if not self._delivery_records:
            return {
                'total_deliveries': 0,
                'by_status': {},
                'by_channel': {},
                'success_rate': 0.0
            }
        
        total = len(self._delivery_records)
        
        # By status
        by_status = {}
        for record in self._delivery_records:
            status = record.status.value
            by_status[status] = by_status.get(status, 0) + 1
        
        # By channel
        by_channel = {}
        for record in self._delivery_records:
            channel = record.channel
            by_channel[channel] = by_channel.get(channel, 0) + 1
        
        # Success rate
        successful = by_status.get(NotificationStatus.SENT.value, 0) + by_status.get(NotificationStatus.DELIVERED.value, 0)
        success_rate = successful / total if total > 0 else 0.0
        
        return {
            'total_deliveries': total,
            'by_status': by_status,
            'by_channel': by_channel,
            'success_rate': success_rate
        }
    
    def check_quiet_hours(self, user_id: str) -> bool:
        """
        Check if current time is within user's quiet hours
        
        Args:
            user_id: User identifier
        
        Returns:
            True if currently in quiet hours
        """
        preferences = self._user_preferences.get(user_id)
        
        if not preferences or not preferences.quiet_hours:
            return False
        
        quiet_hours = preferences.quiet_hours
        current_hour = time.localtime().tm_hour
        
        start_hour = quiet_hours.get('start', 22)
        end_hour = quiet_hours.get('end', 8)
        
        if start_hour > end_hour:
            # Overnight quiet hours (e.g., 22:00 to 08:00)
            return current_hour >= start_hour or current_hour < end_hour
        else:
            # Same day quiet hours
            return start_hour <= current_hour < end_hour
