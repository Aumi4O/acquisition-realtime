"""
Lead Agents Studio - Acquisition API
Handles webhooks and API endpoints
"""
import os
import hmac
import hashlib
import json
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import requests

app = FastAPI(title="Lead Agents Studio API", version="1.0.0")

# ============== CONFIG ==============

MAILGUN_API_KEY = os.getenv("MAILGUN_API_KEY", "")
MAILGUN_DOMAIN = os.getenv("MAILGUN_DOMAIN", "leadagentsstudio.com")
MAILGUN_WEBHOOK_SIGNING_KEY = os.getenv("MAILGUN_WEBHOOK_SIGNING_KEY", "")
EMAIL_FROM = os.getenv("EMAIL_FROM_ADDRESS", "support@leadagentsstudio.com")
EMAIL_FROM_NAME = os.getenv("EMAIL_FROM_NAME", "Lead Agents Studio")

# In-memory storage (replace with DB in production)
sent_emails = set()
email_events = []


# ============== MODELS ==============

class LeadRequest(BaseModel):
    email: str
    first_name: Optional[str] = "there"
    company_name: Optional[str] = "your clinic"
    city: Optional[str] = ""


class BatchRequest(BaseModel):
    leads: list[LeadRequest]
    template: Optional[str] = "default"
    dry_run: Optional[bool] = False


# ============== HEALTH ==============

@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.get("/")
async def root():
    return {
        "service": "Lead Agents Studio API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "send": "POST /api/send",
            "batch": "POST /api/batch",
            "webhooks": "POST /webhooks/mailgun",
            "stats": "GET /api/stats",
        }
    }


# ============== EMAIL SENDING ==============

EMAIL_TEMPLATE = """Hi {first_name},

Running a medspa means juggling a lot — especially when it comes to patient inquiries.

Here's a pattern we see: leads come in, but the follow-up isn't instant. Admin is busy, it's after hours, or someone replies "later."

The lead messages another clinic. They book whoever replies first.

We built a system that fixes this:
• Instant reply (WhatsApp/SMS) — 24/7
• Polite qualification (interest, timing, readiness)
• Automatic booking (no back-and-forth)

Your team gets a clean handoff with full context.

Takes 60 seconds to see it work on your phone:
https://leadagentsstudio.com

Interested?

P.S. The system also generates fresh video ad creatives on demand — so you're never stuck waiting on filming.

—
Lead Agents Studio
support@leadagentsstudio.com

Unsubscribe: %unsubscribe_url%"""


def send_email(to_email: str, subject: str, body: str) -> dict:
    """Send email via Mailgun"""
    
    data = {
        "from": f"{EMAIL_FROM_NAME} <{EMAIL_FROM}>",
        "to": to_email,
        "subject": subject,
        "text": body,
        "o:tracking": "yes",
        "o:tracking-clicks": "yes",
        "o:tracking-opens": "yes",
        "o:tag": ["lead-agents-studio", "medspa", "api"],
    }
    
    response = requests.post(
        f"https://api.mailgun.net/v3/{MAILGUN_DOMAIN}/messages",
        auth=("api", MAILGUN_API_KEY),
        data=data,
    )
    
    return {
        "success": response.status_code == 200,
        "status_code": response.status_code,
        "message_id": response.json().get("id") if response.status_code == 200 else None,
        "error": response.text if response.status_code != 200 else None,
    }


@app.post("/api/send")
async def send_single(lead: LeadRequest, background_tasks: BackgroundTasks):
    """Send email to a single lead"""
    
    if lead.email.lower() in sent_emails:
        return {"status": "skipped", "reason": "already_sent"}
    
    subject = f"quick question for {lead.company_name}"
    body = EMAIL_TEMPLATE.format(
        first_name=lead.first_name,
        company_name=lead.company_name,
    )
    
    result = send_email(lead.email, subject, body)
    
    if result["success"]:
        sent_emails.add(lead.email.lower())
    
    return {
        "status": "sent" if result["success"] else "failed",
        "email": lead.email,
        "message_id": result.get("message_id"),
        "error": result.get("error"),
    }


@app.post("/api/batch")
async def send_batch(batch: BatchRequest):
    """Send emails to multiple leads"""
    
    results = []
    sent = 0
    skipped = 0
    failed = 0
    
    for lead in batch.leads:
        if lead.email.lower() in sent_emails:
            results.append({"email": lead.email, "status": "skipped"})
            skipped += 1
            continue
        
        if batch.dry_run:
            results.append({"email": lead.email, "status": "dry_run"})
            continue
        
        subject = f"quick question for {lead.company_name}"
        body = EMAIL_TEMPLATE.format(
            first_name=lead.first_name,
            company_name=lead.company_name,
        )
        
        result = send_email(lead.email, subject, body)
        
        if result["success"]:
            sent_emails.add(lead.email.lower())
            results.append({"email": lead.email, "status": "sent", "message_id": result["message_id"]})
            sent += 1
        else:
            results.append({"email": lead.email, "status": "failed", "error": result["error"]})
            failed += 1
    
    return {
        "total": len(batch.leads),
        "sent": sent,
        "skipped": skipped,
        "failed": failed,
        "dry_run": batch.dry_run,
        "results": results,
    }


# ============== WEBHOOKS ==============

def verify_mailgun_signature(timestamp: str, token: str, signature: str) -> bool:
    """Verify Mailgun webhook signature"""
    if not MAILGUN_WEBHOOK_SIGNING_KEY:
        return True  # Skip verification if no key configured
    
    hmac_digest = hmac.new(
        key=MAILGUN_WEBHOOK_SIGNING_KEY.encode(),
        msg=f"{timestamp}{token}".encode(),
        digestmod=hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(signature, hmac_digest)


@app.post("/webhooks/mailgun")
async def mailgun_webhook(request: Request):
    """Handle Mailgun tracking webhooks"""
    
    try:
        data = await request.json()
    except:
        data = dict(await request.form())
    
    # Verify signature
    signature = data.get("signature", {})
    if isinstance(signature, dict):
        timestamp = signature.get("timestamp", "")
        token = signature.get("token", "")
        sig = signature.get("signature", "")
        
        if not verify_mailgun_signature(timestamp, token, sig):
            raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Extract event data
    event_data = data.get("event-data", data)
    event_type = event_data.get("event", "unknown")
    
    # Store event
    event_record = {
        "type": event_type,
        "timestamp": datetime.utcnow().isoformat(),
        "recipient": event_data.get("recipient"),
        "message_id": event_data.get("message", {}).get("headers", {}).get("message-id"),
        "data": event_data,
    }
    
    email_events.append(event_record)
    
    # Log important events
    print(f"📧 Mailgun Event: {event_type} - {event_data.get('recipient')}")
    
    # Handle specific events
    if event_type == "opened":
        print(f"   👀 Email opened!")
    elif event_type == "clicked":
        url = event_data.get("url", "")
        print(f"   🔗 Link clicked: {url}")
    elif event_type == "bounced":
        print(f"   ❌ Email bounced!")
    elif event_type == "complained":
        print(f"   ⚠️ Spam complaint!")
    elif event_type == "unsubscribed":
        # Remove from future sends
        recipient = event_data.get("recipient", "")
        if recipient:
            sent_emails.add(recipient.lower())  # Prevents future sends
        print(f"   🚫 Unsubscribed: {recipient}")
    
    return {"status": "ok"}


# ============== STATS ==============

@app.get("/api/stats")
async def get_stats():
    """Get sending statistics"""
    
    opens = len([e for e in email_events if e["type"] == "opened"])
    clicks = len([e for e in email_events if e["type"] == "clicked"])
    bounces = len([e for e in email_events if e["type"] == "bounced"])
    complaints = len([e for e in email_events if e["type"] == "complained"])
    unsubscribes = len([e for e in email_events if e["type"] == "unsubscribed"])
    
    total_sent = len(sent_emails)
    
    return {
        "total_sent": total_sent,
        "events": {
            "opens": opens,
            "clicks": clicks,
            "bounces": bounces,
            "complaints": complaints,
            "unsubscribes": unsubscribes,
        },
        "rates": {
            "open_rate": f"{(opens / total_sent * 100):.1f}%" if total_sent > 0 else "0%",
            "click_rate": f"{(clicks / total_sent * 100):.1f}%" if total_sent > 0 else "0%",
            "bounce_rate": f"{(bounces / total_sent * 100):.1f}%" if total_sent > 0 else "0%",
        },
        "total_events": len(email_events),
    }


@app.get("/api/events")
async def get_events(limit: int = 50):
    """Get recent email events"""
    return {"events": email_events[-limit:]}
