"""
Outreach Executor - Email sending and tracking
Now with Mailgun integration for open/click tracking
"""
import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
import uuid

from shared.schemas.entities import ChannelType, Lead, Action
from shared.schemas.database import ActionDB
from shared.utils.config import get_settings
from shared.utils.logging import get_logger

from .guards import OutreachGuardrails, GuardrailResult
from .templates import TemplateEngine
from .mailgun import MailgunClient, create_mailgun_client

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class SendResult:
    """Result of send operation"""
    success: bool
    action_id: str
    message_id: Optional[str] = None
    error: Optional[str] = None
    blocked_reason: Optional[str] = None


class EmailSender:
    """
    Handles email sending via Mailgun
    
    Features:
    - Automatic open/click tracking
    - Multiple sending domains
    - Unsubscribe link handling
    - Bounce/complaint tracking via webhooks
    """
    
    def __init__(self):
        self.mailgun_client: Optional[MailgunClient] = None
        self.from_name = settings.email_from_name
        self._initialized = False
    
    async def initialize(self):
        """Initialize Mailgun client"""
        if self._initialized:
            return
        
        self.mailgun_client = create_mailgun_client()
        
        if self.mailgun_client:
            logger.info(f"Email sender initialized with Mailgun domain: {self.mailgun_client.domain}")
        else:
            logger.warning("Mailgun not configured - emails will be mocked")
        
        self._initialized = True
    
    async def close(self):
        """Close connections"""
        if self.mailgun_client:
            await self.mailgun_client.close()
    
    async def send(
        self,
        to_email: str,
        subject: str,
        body: str,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        reply_to: Optional[str] = None,
        headers: Dict[str, str] = None,
        lead_id: Optional[str] = None,
        campaign_id: Optional[str] = None,
        tags: List[str] = None,
    ) -> Dict[str, Any]:
        """
        Send an email via Mailgun
        
        Args:
            to_email: Recipient email
            subject: Email subject
            body: Email body (plain text or HTML)
            from_email: Sender email (optional)
            from_name: Sender name (optional)
            reply_to: Reply-to address (optional)
            headers: Additional headers (optional)
            lead_id: Lead ID for tracking attribution
            campaign_id: Campaign ID for grouping
            tags: Tags for Mailgun filtering
            
        Returns:
            Dict with send result including message_id
        """
        await self.initialize()
        
        # Use Mailgun if configured
        if self.mailgun_client:
            result = await self.mailgun_client.send(
                to_email=to_email,
                subject=subject,
                body=body,
                from_email=from_email,
                from_name=from_name or self.from_name,
                reply_to=reply_to,
                headers=headers,
                lead_id=lead_id,
                campaign_id=campaign_id,
                tags=tags or ["acquisition-agent"],
                tracking=True,
                tracking_opens=True,
                tracking_clicks=True,
            )
            
            return {
                "success": result.success,
                "message_id": result.message_id,
                "to": to_email,
                "subject": subject,
                "error": result.error,
                "provider": "mailgun",
            }
        
        # Mock send for development
        logger.info(f"[MOCK] Email would be sent to {to_email}: {subject}")
        return {
            "success": True,
            "message_id": str(uuid.uuid4()),
            "to": to_email,
            "subject": subject,
            "mock": True,
            "provider": "mock",
        }
    
    async def send_batch(
        self,
        recipients: List[Dict[str, Any]],
        subject: str,
        body: str,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        tags: List[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Send batch emails with personalization
        
        Args:
            recipients: List of dicts with 'email', 'lead_id', and personalization vars
            subject: Subject template (use %recipient.var% for personalization)
            body: Body template
            from_email: Sender email
            from_name: Sender name
            tags: Tags for tracking
            
        Returns:
            List of send results
        """
        await self.initialize()
        
        if self.mailgun_client:
            results = await self.mailgun_client.send_batch(
                recipients=recipients,
                subject=subject,
                body=body,
                from_email=from_email,
                from_name=from_name or self.from_name,
                tags=tags or ["acquisition-agent", "batch"],
            )
            
            return [
                {
                    "success": r.success,
                    "message_id": r.message_id,
                    "error": r.error,
                    "provider": "mailgun",
                }
                for r in results
            ]
        
        # Mock
        return [
            {
                "success": True,
                "message_id": str(uuid.uuid4()),
                "mock": True,
            }
            for _ in recipients
        ]


class OutreachExecutor:
    """
    Orchestrates outreach execution
    
    Responsibilities:
    - Check guardrails before sending
    - Render templates
    - Execute sends via Mailgun
    - Record actions with message_id for tracking
    - Handle failures
    """
    
    def __init__(self, session, publisher):
        self.session = session
        self.publisher = publisher
        self.guardrails = OutreachGuardrails(session)
        self.template_engine = TemplateEngine()
        self.email_sender = EmailSender()
    
    async def execute_email(
        self,
        lead_id: str,
        lead_data: Dict[str, Any],
        channel: ChannelType,
        template_id: str,
        message_strategy: Dict[str, Any],
        experiment_id: Optional[str] = None,
        variant: int = 0,
        campaign_id: Optional[str] = None,
    ) -> SendResult:
        """
        Execute email outreach via Mailgun
        
        Args:
            lead_id: Lead ID
            lead_data: Lead data for personalization
            channel: Channel type
            template_id: Template to use
            message_strategy: Message strategy from router
            experiment_id: A/B experiment ID (optional)
            variant: A/B variant (optional)
            campaign_id: Campaign ID for grouping
            
        Returns:
            SendResult with message_id for tracking
        """
        action_id = str(uuid.uuid4())
        
        # Get sending domain
        sending_domain = self._get_sending_domain(channel)
        
        # Check guardrails
        check = await self.guardrails.check_all(lead_id, channel, sending_domain)
        
        if check.result != GuardrailResult.ALLOWED:
            logger.warning(
                f"Outreach blocked for lead {lead_id}: {check.reason}"
            )
            
            # Publish guardrail event
            await self.publisher.guardrail_triggered(
                guardrail_type=check.result.value,
                lead_id=lead_id,
                action_id=action_id,
                reason=check.reason,
                blocked=True,
            )
            
            return SendResult(
                success=False,
                action_id=action_id,
                blocked_reason=check.reason,
            )
        
        # Render template
        context = self.template_engine.create_context(
            lead_data=lead_data,
            message_strategy=message_strategy,
            sender_data={
                "name": settings.email_from_name,
                "company": "Acquisition Agent",
            },
        )
        
        try:
            rendered = self.template_engine.render(template_id, context, variant)
        except Exception as e:
            logger.error(f"Template rendering failed: {e}")
            return SendResult(
                success=False,
                action_id=action_id,
                error=f"Template error: {e}",
            )
        
        # Send email
        to_email = lead_data.get("email")
        if not to_email:
            return SendResult(
                success=False,
                action_id=action_id,
                error="No email address",
            )
        
        # Build tags for Mailgun tracking
        tags = [
            f"offer:{message_strategy.get('offer_type', 'unknown')}",
            f"channel:{channel.value}",
        ]
        if experiment_id:
            tags.append(f"experiment:{experiment_id}")
        
        # Send via Mailgun
        result = await self.email_sender.send(
            to_email=to_email,
            subject=rendered["subject"],
            body=rendered["body"],
            lead_id=lead_id,
            campaign_id=campaign_id or experiment_id,
            tags=tags,
        )
        
        # Record action with Mailgun message_id
        await self._record_action(
            action_id=action_id,
            lead_id=lead_id,
            channel=channel,
            subject=rendered["subject"],
            body=rendered["body"],
            template_id=template_id,
            experiment_id=experiment_id,
            variant=variant,
            success=result["success"],
            message_id=result.get("message_id"),  # Store Mailgun message ID
        )
        
        # Record send for deliverability tracking
        if result["success"]:
            await self.guardrails.deliverability.record_send(sending_domain)
            
            # Publish sent event with message_id
            await self.publisher.outreach_sent(
                action_id=action_id,
                lead_id=lead_id,
                channel=channel.value,
                subject=rendered["subject"],
                message_id=result.get("message_id"),
            )
        
        await self.session.commit()
        
        return SendResult(
            success=result["success"],
            action_id=action_id,
            message_id=result.get("message_id"),
            error=result.get("error"),
        )
    
    async def schedule_sequence(
        self,
        lead_id: str,
        lead_data: Dict[str, Any],
        sequence: List[Dict[str, Any]],
    ) -> List[str]:
        """
        Schedule a sequence of outreach actions
        
        Args:
            lead_id: Lead ID
            lead_data: Lead data
            sequence: List of sequence steps
            
        Returns:
            List of scheduled action IDs
        """
        action_ids = []
        
        for step in sequence:
            action_id = str(uuid.uuid4())
            
            # Create scheduled action
            action = ActionDB(
                id=action_id,
                lead_id=lead_id,
                action_type="scheduled",
                channel=step.get("channel", ChannelType.EMAIL_COLD),
                template_id=step.get("template_id"),
                scheduled_at=step.get("scheduled_at"),
            )
            
            self.session.add(action)
            action_ids.append(action_id)
            
            # Publish scheduled event
            await self.publisher.outreach_scheduled(
                action_id=action_id,
                lead_id=lead_id,
                channel=step.get("channel", ChannelType.EMAIL_COLD).value,
                scheduled_at=step.get("scheduled_at"),
                template_id=step.get("template_id"),
            )
        
        await self.session.commit()
        
        return action_ids
    
    async def _record_action(
        self,
        action_id: str,
        lead_id: str,
        channel: ChannelType,
        subject: str,
        body: str,
        template_id: str,
        experiment_id: Optional[str],
        variant: int,
        success: bool,
        message_id: Optional[str] = None,
    ) -> None:
        """Record outreach action in database"""
        action = ActionDB(
            id=action_id,
            lead_id=lead_id,
            action_type="email_sent" if success else "email_failed",
            channel=channel,
            subject=subject,
            body=body,
            template_id=template_id,
            experiment_id=experiment_id,
            variant=str(variant) if variant else None,
            executed_at=datetime.utcnow() if success else None,
            delivered=success,
            message_id=message_id,  # Store Mailgun message ID for webhook matching
        )
        
        self.session.add(action)
    
    def _get_sending_domain(self, channel: ChannelType) -> str:
        """Get appropriate sending domain for channel"""
        # Use Mailgun domain if configured
        if settings.mailgun_domain:
            return settings.mailgun_domain
        
        # Use cold email domains for cold outreach
        if channel == ChannelType.EMAIL_COLD:
            if settings.cold_email_domains:
                # Rotate through cold domains
                return settings.cold_email_domains[0]
        
        # Default domain
        if settings.email_from_address:
            return settings.email_from_address.split("@")[1]
        
        return "example.com"
