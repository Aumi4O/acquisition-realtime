"""
Mailgun Email Provider
Full integration with sending, tracking, and webhooks
"""
import hashlib
import hmac
import time
from datetime import datetime
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
import httpx

from shared.utils.config import get_settings
from shared.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class MailgunSendResult:
    """Result of Mailgun send operation"""
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None


class MailgunClient:
    """
    Mailgun API Client
    
    Features:
    - Send emails with tracking
    - Automatic open/click tracking
    - Tag-based organization
    - Batch sending support
    """
    
    def __init__(
        self,
        api_key: str,
        domain: str,
        region: str = "us",  # "us" or "eu"
    ):
        self.api_key = api_key
        self.domain = domain
        
        # Set base URL based on region
        if region == "eu":
            self.base_url = "https://api.eu.mailgun.net/v3"
        else:
            self.base_url = "https://api.mailgun.net/v3"
        
        self.client = httpx.AsyncClient(
            auth=("api", api_key),
            timeout=30.0,
        )
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
    
    async def send(
        self,
        to_email: str,
        subject: str,
        body: str,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        reply_to: Optional[str] = None,
        tags: List[str] = None,
        tracking: bool = True,
        tracking_clicks: bool = True,
        tracking_opens: bool = True,
        variables: Dict[str, Any] = None,
        headers: Dict[str, str] = None,
        campaign_id: Optional[str] = None,
        lead_id: Optional[str] = None,
    ) -> MailgunSendResult:
        """
        Send an email via Mailgun
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            body: Email body (HTML or plain text)
            from_email: Sender email (defaults to configured)
            from_name: Sender name (defaults to configured)
            reply_to: Reply-to address
            tags: Tags for tracking/filtering
            tracking: Enable all tracking
            tracking_clicks: Track link clicks
            tracking_opens: Track email opens
            variables: Custom variables (stored with message)
            headers: Custom email headers
            campaign_id: Campaign identifier for grouping
            lead_id: Lead ID for attribution
            
        Returns:
            MailgunSendResult with message_id or error
        """
        # Build from address
        from_email = from_email or f"outreach@{self.domain}"
        from_name = from_name or settings.email_from_name or "Outreach"
        from_address = f"{from_name} <{from_email}>"
        
        # Build request data
        data = {
            "from": from_address,
            "to": to_email,
            "subject": subject,
            "o:tracking": "yes" if tracking else "no",
            "o:tracking-clicks": "yes" if tracking_clicks else "no",
            "o:tracking-opens": "yes" if tracking_opens else "no",
        }
        
        # Determine if HTML or plain text
        if "<html" in body.lower() or "<p>" in body.lower() or "<div" in body.lower():
            data["html"] = body
        else:
            data["text"] = body
        
        # Add reply-to
        if reply_to:
            data["h:Reply-To"] = reply_to
        
        # Add tags (up to 3 allowed by Mailgun)
        if tags:
            for i, tag in enumerate(tags[:3]):
                data[f"o:tag"] = tag
        
        # Add custom variables (for webhook attribution)
        if variables:
            for key, value in variables.items():
                data[f"v:{key}"] = str(value)
        
        # Always add lead_id and campaign_id as variables
        if lead_id:
            data["v:lead_id"] = lead_id
        if campaign_id:
            data["v:campaign_id"] = campaign_id
        
        # Add custom headers
        if headers:
            for key, value in headers.items():
                data[f"h:{key}"] = value
        
        try:
            response = await self.client.post(
                f"{self.base_url}/{self.domain}/messages",
                data=data,
            )
            
            if response.status_code == 200:
                result = response.json()
                message_id = result.get("id", "").strip("<>")
                
                logger.info(
                    f"Email sent via Mailgun to {to_email}",
                    extra={
                        "message_id": message_id,
                        "subject": subject,
                        "lead_id": lead_id,
                    }
                )
                
                return MailgunSendResult(
                    success=True,
                    message_id=message_id,
                )
            else:
                error = response.text
                logger.error(
                    f"Mailgun send failed: {response.status_code} - {error}"
                )
                return MailgunSendResult(
                    success=False,
                    error=f"HTTP {response.status_code}: {error}",
                )
                
        except Exception as e:
            logger.error(f"Mailgun send exception: {e}")
            return MailgunSendResult(
                success=False,
                error=str(e),
            )
    
    async def send_batch(
        self,
        recipients: List[Dict[str, Any]],
        subject: str,
        body: str,
        from_email: Optional[str] = None,
        from_name: Optional[str] = None,
        tags: List[str] = None,
    ) -> List[MailgunSendResult]:
        """
        Send batch emails with recipient variables
        
        Args:
            recipients: List of dicts with 'email' and optional variables
            subject: Email subject (can use %recipient.variable%)
            body: Email body (can use %recipient.variable%)
            from_email: Sender email
            from_name: Sender name
            tags: Tags for tracking
            
        Returns:
            List of MailgunSendResult
        """
        from_email = from_email or f"outreach@{self.domain}"
        from_name = from_name or settings.email_from_name or "Outreach"
        from_address = f"{from_name} <{from_email}>"
        
        # Build recipient variables JSON
        recipient_vars = {}
        to_list = []
        
        for r in recipients:
            email = r.get("email")
            if email:
                to_list.append(email)
                # Store variables for this recipient
                vars_for_recipient = {k: v for k, v in r.items() if k != "email"}
                if vars_for_recipient:
                    recipient_vars[email] = vars_for_recipient
        
        if not to_list:
            return []
        
        data = {
            "from": from_address,
            "to": to_list,
            "subject": subject,
            "o:tracking": "yes",
            "o:tracking-clicks": "yes",
            "o:tracking-opens": "yes",
        }
        
        if "<html" in body.lower() or "<p>" in body.lower():
            data["html"] = body
        else:
            data["text"] = body
        
        if recipient_vars:
            import json
            data["recipient-variables"] = json.dumps(recipient_vars)
        
        if tags:
            for tag in tags[:3]:
                data["o:tag"] = tag
        
        try:
            response = await self.client.post(
                f"{self.base_url}/{self.domain}/messages",
                data=data,
            )
            
            if response.status_code == 200:
                result = response.json()
                message_id = result.get("id", "").strip("<>")
                
                logger.info(f"Batch email sent via Mailgun to {len(to_list)} recipients")
                
                return [
                    MailgunSendResult(success=True, message_id=message_id)
                    for _ in to_list
                ]
            else:
                error = response.text
                logger.error(f"Mailgun batch send failed: {error}")
                return [
                    MailgunSendResult(success=False, error=error)
                    for _ in to_list
                ]
                
        except Exception as e:
            logger.error(f"Mailgun batch send exception: {e}")
            return [
                MailgunSendResult(success=False, error=str(e))
                for _ in to_list
            ]
    
    async def get_message_events(
        self,
        message_id: str,
    ) -> List[Dict[str, Any]]:
        """Get events for a specific message"""
        try:
            response = await self.client.get(
                f"{self.base_url}/{self.domain}/events",
                params={"message-id": message_id},
            )
            
            if response.status_code == 200:
                return response.json().get("items", [])
            return []
            
        except Exception as e:
            logger.error(f"Failed to get message events: {e}")
            return []
    
    async def get_domain_stats(
        self,
        event: str = "delivered",
        duration: str = "1d",
    ) -> Dict[str, Any]:
        """Get domain statistics"""
        try:
            response = await self.client.get(
                f"{self.base_url}/{self.domain}/stats/total",
                params={
                    "event": event,
                    "duration": duration,
                },
            )
            
            if response.status_code == 200:
                return response.json()
            return {}
            
        except Exception as e:
            logger.error(f"Failed to get domain stats: {e}")
            return {}
    
    async def add_to_unsubscribe_list(self, email: str, tag: str = "*") -> bool:
        """Add email to unsubscribe list"""
        try:
            response = await self.client.post(
                f"{self.base_url}/{self.domain}/unsubscribes",
                data={"address": email, "tag": tag},
            )
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Failed to add to unsubscribe list: {e}")
            return False
    
    async def check_unsubscribed(self, email: str) -> bool:
        """Check if email is unsubscribed"""
        try:
            response = await self.client.get(
                f"{self.base_url}/{self.domain}/unsubscribes/{email}",
            )
            return response.status_code == 200
        except:
            return False


class MailgunWebhookHandler:
    """
    Handle Mailgun webhooks for tracking events
    
    Events handled:
    - delivered: Email was delivered
    - opened: Email was opened
    - clicked: Link was clicked
    - unsubscribed: User unsubscribed
    - complained: User marked as spam
    - bounced: Email bounced (hard/soft)
    - dropped: Email was dropped (previous bounce/complaint)
    """
    
    def __init__(self, signing_key: str):
        self.signing_key = signing_key
    
    def verify_signature(
        self,
        timestamp: str,
        token: str,
        signature: str,
    ) -> bool:
        """
        Verify Mailgun webhook signature
        
        Args:
            timestamp: Webhook timestamp
            token: Webhook token
            signature: Webhook signature
            
        Returns:
            True if signature is valid
        """
        # Check timestamp is recent (within 5 minutes)
        try:
            ts = int(timestamp)
            if abs(time.time() - ts) > 300:
                logger.warning("Mailgun webhook timestamp too old")
                return False
        except:
            return False
        
        # Verify signature
        expected = hmac.new(
            self.signing_key.encode(),
            f"{timestamp}{token}".encode(),
            hashlib.sha256,
        ).hexdigest()
        
        return hmac.compare_digest(signature, expected)
    
    def parse_event(self, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Parse Mailgun webhook payload
        
        Args:
            payload: Raw webhook payload
            
        Returns:
            Parsed event data or None
        """
        # Mailgun sends nested structure
        signature_data = payload.get("signature", {})
        event_data = payload.get("event-data", {})
        
        if not event_data:
            return None
        
        # Verify signature if signing key configured
        if self.signing_key:
            if not self.verify_signature(
                signature_data.get("timestamp", ""),
                signature_data.get("token", ""),
                signature_data.get("signature", ""),
            ):
                logger.warning("Invalid Mailgun webhook signature")
                return None
        
        # Extract event info
        event_type = event_data.get("event")
        message = event_data.get("message", {})
        headers = message.get("headers", {})
        
        # Get custom variables (lead_id, campaign_id)
        user_variables = event_data.get("user-variables", {})
        
        parsed = {
            "event_type": event_type,
            "timestamp": datetime.fromtimestamp(
                event_data.get("timestamp", time.time())
            ),
            "message_id": headers.get("message-id", "").strip("<>"),
            "recipient": event_data.get("recipient"),
            "lead_id": user_variables.get("lead_id"),
            "campaign_id": user_variables.get("campaign_id"),
            "tags": event_data.get("tags", []),
        }
        
        # Add event-specific data
        if event_type == "clicked":
            parsed["url"] = event_data.get("url")
        
        if event_type == "bounced":
            delivery_status = event_data.get("delivery-status", {})
            parsed["bounce_code"] = delivery_status.get("code")
            parsed["bounce_message"] = delivery_status.get("message")
            parsed["bounce_type"] = (
                "hard" if delivery_status.get("code", 0) >= 500 else "soft"
            )
        
        if event_type == "complained":
            parsed["complaint_type"] = "spam"
        
        if event_type == "unsubscribed":
            parsed["unsubscribe_type"] = "link"  # vs "list-unsubscribe" header
        
        # Client info for opens/clicks
        client_info = event_data.get("client-info", {})
        if client_info:
            parsed["client"] = {
                "device_type": client_info.get("device-type"),
                "client_type": client_info.get("client-type"),
                "client_name": client_info.get("client-name"),
                "client_os": client_info.get("client-os"),
            }
        
        # Geolocation for opens/clicks
        geolocation = event_data.get("geolocation", {})
        if geolocation:
            parsed["location"] = {
                "city": geolocation.get("city"),
                "region": geolocation.get("region"),
                "country": geolocation.get("country"),
            }
        
        return parsed


# Pre-configured Mailgun client factory
def create_mailgun_client(
    domain: Optional[str] = None,
) -> Optional[MailgunClient]:
    """
    Create Mailgun client from settings
    
    Args:
        domain: Override domain (for multi-domain setups)
        
    Returns:
        MailgunClient or None if not configured
    """
    api_key = settings.mailgun_api_key
    default_domain = settings.mailgun_domain
    region = getattr(settings, "mailgun_region", "us")
    
    if not api_key:
        logger.warning("Mailgun API key not configured")
        return None
    
    use_domain = domain or default_domain
    if not use_domain:
        logger.warning("Mailgun domain not configured")
        return None
    
    return MailgunClient(
        api_key=api_key,
        domain=use_domain,
        region=region,
    )
