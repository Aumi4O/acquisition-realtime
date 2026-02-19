"""
Outreach Service - Main service orchestrator
With Mailgun webhook handling for opens, clicks, bounces
"""
import asyncio
from datetime import datetime
from typing import Any, Dict, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from shared.schemas.events import EventType, AcquisitionEvent
from shared.schemas.entities import ChannelType, OfferType
from shared.schemas.database import LeadDB, PersonDB, ActionDB, DeliverabilityMetricsDB
from shared.events.bus import RedisEventBus, Streams, ConsumerGroups
from shared.events.publisher import EventPublisher
from shared.events.consumer import EventConsumer, EventHandler, handles
from shared.utils.config import get_settings
from shared.utils.logging import setup_logging, get_logger

from .executor import OutreachExecutor
from .templates import TemplateEngine
from .mailgun import MailgunWebhookHandler

logger = get_logger(__name__)
settings = get_settings()


@handles(EventType.OFFER_ROUTED)
class OutreachHandler(EventHandler):
    """
    Handles routed leads and executes outreach
    """
    
    def __init__(
        self,
        session_factory: async_sessionmaker,
        publisher: EventPublisher,
    ):
        self.session_factory = session_factory
        self.publisher = publisher
        self.template_engine = TemplateEngine()
    
    @property
    def handled_event_types(self):
        return {EventType.OFFER_ROUTED}
    
    async def handle(self, event: AcquisitionEvent) -> None:
        """Process routed lead and execute outreach"""
        payload = event.payload
        lead_id = payload.get("lead_id")
        channels = payload.get("channels", [])
        offer_type = payload.get("offer_type")
        message_strategy = payload.get("message_strategy", {})
        
        if not lead_id or not channels:
            return
        
        logger.info(f"Executing outreach for lead {lead_id} via {channels}")
        
        async with self.session_factory() as session:
            # Load lead data
            lead_data = await self._load_lead_data(session, lead_id)
            
            if not lead_data:
                logger.warning(f"Lead not found: {lead_id}")
                return
            
            # Create executor
            executor = OutreachExecutor(session, self.publisher)
            
            # Execute for each channel
            for channel_str in channels:
                channel = ChannelType(channel_str)
                
                # Only handle email channels for now
                if channel not in [
                    ChannelType.EMAIL_COLD,
                    ChannelType.EMAIL_WARM,
                    ChannelType.EMAIL_NURTURE,
                ]:
                    continue
                
                # Select template
                template_id = self._select_template(
                    OfferType(offer_type),
                    channel,
                )
                
                if not template_id:
                    logger.warning(f"No template for {offer_type} / {channel}")
                    continue
                
                # Execute
                result = await executor.execute_email(
                    lead_id=lead_id,
                    lead_data=lead_data,
                    channel=channel,
                    template_id=template_id,
                    message_strategy=message_strategy,
                )
                
                if result.success:
                    logger.info(
                        f"Outreach sent to lead {lead_id} via {channel.value}"
                    )
                else:
                    logger.warning(
                        f"Outreach failed for lead {lead_id}: "
                        f"{result.error or result.blocked_reason}"
                    )
    
    async def _load_lead_data(
        self,
        session: AsyncSession,
        lead_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Load lead data for personalization"""
        from sqlalchemy.orm import selectinload
        
        query = (
            select(LeadDB)
            .options(
                selectinload(LeadDB.person),
                selectinload(LeadDB.company),
            )
            .where(LeadDB.id == lead_id)
        )
        
        result = await session.execute(query)
        lead = result.scalar_one_or_none()
        
        if not lead:
            return None
        
        data = {
            "lead_id": str(lead.id),
        }
        
        if lead.person:
            data.update({
                "email": lead.person.email,
                "first_name": lead.person.first_name,
                "last_name": lead.person.last_name,
                "full_name": lead.person.full_name,
                "title": lead.person.title,
            })
        
        if lead.company:
            data.update({
                "company_name": lead.company.name,
                "industry": lead.company.industry,
                "company_size": lead.company.company_size,
            })
        
        return data
    
    def _select_template(
        self,
        offer_type: OfferType,
        channel: ChannelType,
    ) -> Optional[str]:
        """Select appropriate template"""
        # Map offer + channel to template
        template_map = {
            (OfferType.B2B_LUXURY_ECOM, ChannelType.EMAIL_COLD): "b2b_luxury_cold_intro",
            (OfferType.AI_FASHION_ARTISTS, ChannelType.EMAIL_COLD): "ai_artists_cold_intro",
            (OfferType.UGC_ROBOT, ChannelType.EMAIL_COLD): "ugc_robot_cold_intro",
            (OfferType.CUSTOM_AUTOMATION, ChannelType.EMAIL_COLD): "automation_cold_intro",
        }
        
        return template_map.get((offer_type, channel))


class OutreachService:
    """
    Main outreach service
    
    Responsibilities:
    - Listen for routed leads
    - Execute outreach via Mailgun
    - Handle Mailgun webhooks (opens, clicks, bounces, complaints)
    - Track delivery and engagement
    """
    
    def __init__(self):
        # Database
        self.engine_db = create_async_engine(
            settings.database_url.replace("postgresql://", "postgresql+asyncpg://"),
            pool_size=settings.database_pool_size,
        )
        self.session_factory = async_sessionmaker(self.engine_db, expire_on_commit=False)
        
        # Event bus
        self.event_bus = RedisEventBus(redis_url=settings.redis_url)
        self.publisher = EventPublisher(self.event_bus, "outreach-service")
        
        # Consumer
        self.consumer = EventConsumer(
            event_bus=self.event_bus,
            service_name="outreach-service",
            consumer_group=ConsumerGroups.OUTREACH,
        )
        
        # Register handlers
        self.consumer.register_handler(
            OutreachHandler(
                self.session_factory,
                self.publisher,
            )
        )
        
        # Mailgun webhook handler
        self.mailgun_webhook = MailgunWebhookHandler(
            signing_key=settings.mailgun_webhook_signing_key or ""
        )
        
        # FastAPI app
        self.app = self._create_app()
    
    def _create_app(self) -> FastAPI:
        """Create FastAPI application"""
        
        @asynccontextmanager
        async def lifespan(app: FastAPI):
            logger.info("Starting Outreach Service")
            await self.event_bus.connect()
            
            asyncio.create_task(
                self.consumer.start([Streams.ROUTING])
            )
            
            yield
            
            logger.info("Shutting down Outreach Service")
            await self.consumer.stop()
            await self.event_bus.disconnect()
            await self.engine_db.dispose()
        
        app = FastAPI(
            title="Acquisition Agent - Outreach Service",
            description="Email execution and deliverability",
            version="1.0.0",
            lifespan=lifespan,
        )
        
        @app.get("/health")
        async def health_check():
            return {
                "status": "healthy",
                "service": "outreach",
                "timestamp": datetime.utcnow().isoformat(),
            }
        
        @app.get("/templates")
        async def list_templates():
            """List available templates"""
            engine = TemplateEngine()
            return {
                "templates": [
                    {
                        "id": t.id,
                        "name": t.name,
                        "offer_type": t.offer_type.value,
                        "channel": t.channel,
                    }
                    for t in engine.templates.values()
                ]
            }
        
        @app.get("/templates/{template_id}/preview")
        async def preview_template(template_id: str):
            """Preview a template"""
            engine = TemplateEngine()
            try:
                return engine.preview(template_id)
            except ValueError as e:
                return {"error": str(e)}
        
        @app.post("/send/{lead_id}")
        async def send_to_lead(
            lead_id: str,
            channel: str = "email_cold",
            template_id: Optional[str] = None,
        ):
            """Manually send to a lead"""
            async with self.session_factory() as session:
                # Load lead
                query = (
                    select(LeadDB)
                    .options(
                        selectinload(LeadDB.person),
                        selectinload(LeadDB.company),
                    )
                    .where(LeadDB.id == lead_id)
                )
                result = await session.execute(query)
                lead = result.scalar_one_or_none()
                
                if not lead:
                    return {"error": "Lead not found"}
                
                # Prepare lead data
                lead_data = {
                    "email": lead.person.email if lead.person else None,
                    "first_name": lead.person.first_name if lead.person else None,
                    "company_name": lead.company.name if lead.company else None,
                    "industry": lead.company.industry if lead.company else None,
                }
                
                # Execute
                executor = OutreachExecutor(session, self.publisher)
                result = await executor.execute_email(
                    lead_id=lead_id,
                    lead_data=lead_data,
                    channel=ChannelType(channel),
                    template_id=template_id or "b2b_luxury_cold_intro",
                    message_strategy={},
                )
                
                return {
                    "success": result.success,
                    "action_id": result.action_id,
                    "error": result.error,
                    "blocked_reason": result.blocked_reason,
                }
        
        @app.get("/actions/{lead_id}")
        async def get_lead_actions(lead_id: str):
            """Get outreach actions for a lead"""
            async with self.session_factory() as session:
                query = (
                    select(ActionDB)
                    .where(ActionDB.lead_id == lead_id)
                    .order_by(ActionDB.created_at.desc())
                )
                result = await session.execute(query)
                actions = result.scalars().all()
                
                return {
                    "lead_id": lead_id,
                    "actions": [
                        {
                            "id": str(a.id),
                            "type": a.action_type,
                            "channel": a.channel.value if a.channel else None,
                            "subject": a.subject,
                            "message_id": a.message_id,
                            "executed_at": a.executed_at.isoformat() if a.executed_at else None,
                            "delivered": a.delivered,
                            "opened": a.opened,
                            "opened_at": a.opened_at.isoformat() if a.opened_at else None,
                            "clicked": a.clicked,
                            "clicked_at": a.clicked_at.isoformat() if a.clicked_at else None,
                            "replied": a.replied,
                            "bounced": a.bounced,
                            "complained": a.complained,
                        }
                        for a in actions
                    ]
                }
        
        # ============== MAILGUN WEBHOOKS ==============
        
        @app.post("/webhooks/mailgun")
        async def mailgun_webhook(request: Request):
            """
            Handle Mailgun webhooks for email tracking
            
            Events:
            - delivered: Email delivered to recipient
            - opened: Recipient opened email
            - clicked: Recipient clicked a link
            - bounced: Email bounced (hard/soft)
            - complained: Recipient marked as spam
            - unsubscribed: Recipient unsubscribed
            """
            try:
                payload = await request.json()
            except:
                raise HTTPException(status_code=400, detail="Invalid JSON")
            
            # Parse and verify webhook
            event = self.mailgun_webhook.parse_event(payload)
            
            if not event:
                logger.warning("Invalid or unverified Mailgun webhook")
                # Return 200 to prevent retries for invalid webhooks
                return {"status": "ignored"}
            
            event_type = event.get("event_type")
            message_id = event.get("message_id")
            lead_id = event.get("lead_id")
            recipient = event.get("recipient")
            
            logger.info(
                f"Mailgun webhook: {event_type} for message {message_id}",
                extra={"lead_id": lead_id, "recipient": recipient}
            )
            
            async with self.session_factory() as session:
                # Find action by message_id
                if message_id:
                    query = select(ActionDB).where(ActionDB.message_id == message_id)
                    result = await session.execute(query)
                    action = result.scalar_one_or_none()
                    
                    if action:
                        # Update action based on event type
                        await self._handle_mailgun_event(
                            session, action, event
                        )
                        await session.commit()
                        
                        # Publish tracking event
                        await self._publish_tracking_event(event, str(action.id))
            
            return {"status": "processed", "event_type": event_type}
        
        @app.post("/webhooks/mailgun/batch")
        async def mailgun_webhook_batch(request: Request):
            """Handle batch Mailgun webhooks (for high volume)"""
            try:
                payload = await request.json()
            except:
                raise HTTPException(status_code=400, detail="Invalid JSON")
            
            # Mailgun can send array of events
            events = payload if isinstance(payload, list) else [payload]
            processed = 0
            
            for event_payload in events:
                event = self.mailgun_webhook.parse_event(event_payload)
                if event:
                    # Process each event
                    message_id = event.get("message_id")
                    if message_id:
                        async with self.session_factory() as session:
                            query = select(ActionDB).where(ActionDB.message_id == message_id)
                            result = await session.execute(query)
                            action = result.scalar_one_or_none()
                            
                            if action:
                                await self._handle_mailgun_event(session, action, event)
                                await session.commit()
                                processed += 1
            
            return {"status": "processed", "count": processed}
        
        return app
    
    async def _handle_mailgun_event(
        self,
        session: AsyncSession,
        action: ActionDB,
        event: Dict[str, Any],
    ) -> None:
        """Update action record based on Mailgun event"""
        event_type = event.get("event_type")
        timestamp = event.get("timestamp", datetime.utcnow())
        
        if event_type == "delivered":
            action.delivered = True
            action.delivered_at = timestamp
        
        elif event_type == "opened":
            action.opened = True
            if not action.opened_at:  # First open
                action.opened_at = timestamp
            action.open_count = (action.open_count or 0) + 1
            
            # Store client info
            if event.get("client"):
                action.metadata = action.metadata or {}
                action.metadata["last_open"] = {
                    "client": event.get("client"),
                    "location": event.get("location"),
                    "timestamp": timestamp.isoformat(),
                }
        
        elif event_type == "clicked":
            action.clicked = True
            if not action.clicked_at:  # First click
                action.clicked_at = timestamp
            action.click_count = (action.click_count or 0) + 1
            
            # Store clicked URL
            action.metadata = action.metadata or {}
            if "clicked_urls" not in action.metadata:
                action.metadata["clicked_urls"] = []
            action.metadata["clicked_urls"].append({
                "url": event.get("url"),
                "timestamp": timestamp.isoformat(),
            })
        
        elif event_type == "bounced":
            action.bounced = True
            action.bounce_type = event.get("bounce_type", "unknown")
            action.delivered = False
            
            # Update deliverability metrics
            domain = action.subject.split("@")[-1] if "@" in (action.subject or "") else None
            if domain:
                await self._record_bounce(session, domain)
        
        elif event_type == "complained":
            action.complained = True
            
            # Update deliverability metrics
            domain = action.subject.split("@")[-1] if "@" in (action.subject or "") else None
            if domain:
                await self._record_complaint(session, domain)
        
        elif event_type == "unsubscribed":
            action.unsubscribed = True
            
            # Mark lead consent as withdrawn
            if action.lead_id:
                from shared.schemas.database import LeadDB
                lead_query = select(LeadDB).where(LeadDB.id == action.lead_id)
                lead_result = await session.execute(lead_query)
                lead = lead_result.scalar_one_or_none()
                if lead:
                    lead.consent_email = False
    
    async def _record_bounce(self, session: AsyncSession, domain: str) -> None:
        """Record bounce for deliverability tracking"""
        today = datetime.utcnow().date()
        
        query = select(DeliverabilityMetricsDB).where(
            DeliverabilityMetricsDB.domain == domain,
            DeliverabilityMetricsDB.date == today,
        )
        result = await session.execute(query)
        metrics = result.scalar_one_or_none()
        
        if metrics:
            metrics.bounces = (metrics.bounces or 0) + 1
        else:
            metrics = DeliverabilityMetricsDB(
                domain=domain,
                date=today,
                bounces=1,
            )
            session.add(metrics)
    
    async def _record_complaint(self, session: AsyncSession, domain: str) -> None:
        """Record complaint for deliverability tracking"""
        today = datetime.utcnow().date()
        
        query = select(DeliverabilityMetricsDB).where(
            DeliverabilityMetricsDB.domain == domain,
            DeliverabilityMetricsDB.date == today,
        )
        result = await session.execute(query)
        metrics = result.scalar_one_or_none()
        
        if metrics:
            metrics.complaints = (metrics.complaints or 0) + 1
        else:
            metrics = DeliverabilityMetricsDB(
                domain=domain,
                date=today,
                complaints=1,
            )
            session.add(metrics)
    
    async def _publish_tracking_event(
        self,
        event: Dict[str, Any],
        action_id: str,
    ) -> None:
        """Publish tracking event to event bus"""
        event_type = event.get("event_type")
        lead_id = event.get("lead_id")
        
        if event_type == "opened":
            await self.publisher.email_opened(
                action_id=action_id,
                lead_id=lead_id,
                opened_at=event.get("timestamp"),
            )
        elif event_type == "clicked":
            await self.publisher.email_clicked(
                action_id=action_id,
                lead_id=lead_id,
                url=event.get("url"),
                clicked_at=event.get("timestamp"),
            )
        elif event_type == "bounced":
            await self.publisher.email_bounced(
                action_id=action_id,
                lead_id=lead_id,
                bounce_type=event.get("bounce_type"),
            )
        elif event_type == "complained":
            await self.publisher.email_complained(
                action_id=action_id,
                lead_id=lead_id,
            )
    
    async def run(self):
        """Run the service"""
        import uvicorn
        
        setup_logging(level=settings.log_level)
        
        config = uvicorn.Config(
            self.app,
            host=settings.api_host,
            port=settings.api_port + 4,
            log_level=settings.log_level.lower(),
        )
        server = uvicorn.Server(config)
        await server.serve()


# Import for type hints
from sqlalchemy.orm import selectinload


def create_app() -> FastAPI:
    """Create FastAPI app for deployment"""
    service = OutreachService()
    return service.app


if __name__ == "__main__":
    service = OutreachService()
    asyncio.run(service.run())
