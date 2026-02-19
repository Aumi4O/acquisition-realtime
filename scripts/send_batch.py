#!/usr/bin/env python3
"""
Batch Email Sender for Lead Agents Studio
Send cold emails to a list of medspa leads

Usage:
    python send_batch.py leads.csv --template las_general_1 --dry-run
    python send_batch.py leads.csv --template las_general_1 --send
"""
import csv
import sys
import time
import argparse
import requests
from datetime import datetime

# ============== CONFIGURATION ==============

import os

MAILGUN_API_KEY = os.getenv("MAILGUN_API_KEY", "")
MAILGUN_DOMAIN = os.getenv("MAILGUN_DOMAIN", "leadagentsstudio.com")
MAILGUN_API_BASE = "https://api.mailgun.net/v3"

FROM_EMAIL = os.getenv("EMAIL_FROM_ADDRESS", "support@leadagentsstudio.com")
FROM_NAME = os.getenv("EMAIL_FROM_NAME", "Lead Agents Studio")

# Rate limiting
EMAILS_PER_HOUR = 50
DELAY_BETWEEN_EMAILS = 72  # seconds (50 emails/hour = 1 email per 72 seconds)


# ============== EMAIL TEMPLATES ==============

TEMPLATES = {
    "las_general_1": {
        "subject": "quick question for {company_name}",
        "body": """Hi {first_name},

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

Unsubscribe: %unsubscribe_url%""",
    },
    
    "las_running_ads_1": {
        "subject": "{company_name} ads + a quick question",
        "body": """Hi {first_name},

I noticed {company_name} is running video ads on Meta — looks like you're serious about growth.

Quick question: what happens in the 15 minutes after a lead comes in?

Most clinics lose the lead right there. Admin is busy, it's after hours, or someone replies "later." The lead messages the next clinic and books whoever answers first.

We built a system that:
• Replies instantly (WhatsApp/SMS) — day, night, weekends
• Qualifies politely (interest, timing, readiness)
• Books consultations automatically

No back-and-forth. No missed leads.

Want to see it work on your own phone? Takes 60 seconds:
https://leadagentsstudio.com

P.S. The system also generates fresh video ad creatives on demand — so you don't have to keep filming.

—
Lead Agents Studio
support@leadagentsstudio.com

Unsubscribe: %unsubscribe_url%""",
    },
    
    "las_hiring_1": {
        "subject": "saw you're hiring at {company_name}",
        "body": """Hi {first_name},

Noticed {company_name} is hiring — congrats on the growth.

Quick thought: before you add more staff to handle patient inquiries, there's a faster fix.

What if every lead got an instant reply (WhatsApp/SMS) — and got qualified and booked automatically?

No more missed calls. No more "I'll call them back later." No more leads booking with the clinic that replied first.

The system handles it 24/7, then hands off to your team with full context.

Takes 60 seconds to see it live on your own phone:
https://leadagentsstudio.com

Want me to send the demo?

P.S. We also generate fresh video ad creatives on demand — so your marketing never gets stale.

—
Lead Agents Studio
support@leadagentsstudio.com

Unsubscribe: %unsubscribe_url%""",
    },
    
    "las_high_reviews_1": {
        "subject": "{google_review_count} reviews → one question",
        "body": """Hi {first_name},

{company_name} has {google_review_count} Google reviews at {google_rating} stars — clearly you're doing something right.

One question: are you capturing every lead that finds you?

Here's what we see with successful clinics: the marketing works, the leads come in... but the follow-up gap loses 30-40% of them.

Admin is busy. It's after hours. Someone replies "later." The lead messages the next clinic.

We built a system that replies instantly (WhatsApp/SMS), qualifies politely, and books consultations — automatically.

No back-and-forth. No missed leads. Your team gets a handoff with full context.

Want to see it work live? 60 seconds on your phone:
https://leadagentsstudio.com

—
Lead Agents Studio
support@leadagentsstudio.com

Unsubscribe: %unsubscribe_url%""",
    },
}


# ============== FUNCTIONS ==============

def load_leads(csv_path: str) -> list:
    """Load leads from CSV file"""
    leads = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Clean up data
            lead = {
                'email': row.get('email', '').strip(),
                'first_name': row.get('first_name', 'there').strip(),
                'company_name': row.get('company_name', 'your clinic').strip(),
                'city': row.get('city', '').strip(),
                'google_rating': row.get('google_rating', '4.5+').strip(),
                'google_review_count': row.get('google_review_count', 'many').strip(),
            }
            if lead['email']:
                leads.append(lead)
    return leads


def send_email(to_email: str, subject: str, body: str, tags: list = None) -> dict:
    """Send email via Mailgun"""
    
    data = {
        "from": f"{FROM_NAME} <{FROM_EMAIL}>",
        "to": to_email,
        "subject": subject,
        "text": body,
        "o:tracking": "yes",
        "o:tracking-clicks": "yes",
        "o:tracking-opens": "yes",
        "o:tag": tags or ["lead-agents-studio", "medspa", "batch"],
    }
    
    response = requests.post(
        f"{MAILGUN_API_BASE}/{MAILGUN_DOMAIN}/messages",
        auth=("api", MAILGUN_API_KEY),
        data=data,
    )
    
    return {
        "success": response.status_code == 200,
        "status_code": response.status_code,
        "message_id": response.json().get("id") if response.status_code == 200 else None,
        "error": response.text if response.status_code != 200 else None,
    }


def personalize_template(template: dict, lead: dict) -> tuple:
    """Personalize template with lead data"""
    subject = template["subject"].format(**lead)
    body = template["body"].format(**lead)
    return subject, body


def run_batch(csv_path: str, template_id: str, dry_run: bool = True, limit: int = None):
    """Run batch email send"""
    
    # Load template
    if template_id not in TEMPLATES:
        print(f"❌ Template '{template_id}' not found")
        print(f"Available templates: {', '.join(TEMPLATES.keys())}")
        return
    
    template = TEMPLATES[template_id]
    
    # Load leads
    leads = load_leads(csv_path)
    if limit:
        leads = leads[:limit]
    
    print(f"\n{'='*60}")
    print(f"LEAD AGENTS STUDIO - BATCH EMAIL SENDER")
    print(f"{'='*60}")
    print(f"CSV File: {csv_path}")
    print(f"Template: {template_id}")
    print(f"Leads: {len(leads)}")
    print(f"Mode: {'DRY RUN (no emails sent)' if dry_run else 'LIVE SEND'}")
    print(f"{'='*60}\n")
    
    if not leads:
        print("❌ No leads found in CSV")
        return
    
    # Confirm if live
    if not dry_run:
        confirm = input(f"⚠️  About to send {len(leads)} emails. Type 'yes' to confirm: ")
        if confirm.lower() != 'yes':
            print("Cancelled.")
            return
    
    # Process leads
    sent = 0
    failed = 0
    
    for i, lead in enumerate(leads):
        subject, body = personalize_template(template, lead)
        
        print(f"\n[{i+1}/{len(leads)}] {lead['email']}")
        print(f"    Company: {lead['company_name']}")
        print(f"    Subject: {subject}")
        
        if dry_run:
            print(f"    Status: ⏸️  DRY RUN - not sent")
            sent += 1
        else:
            result = send_email(
                to_email=lead['email'],
                subject=subject,
                body=body,
                tags=["lead-agents-studio", "medspa", template_id],
            )
            
            if result['success']:
                print(f"    Status: ✅ Sent - {result['message_id']}")
                sent += 1
            else:
                print(f"    Status: ❌ Failed - {result['error']}")
                failed += 1
            
            # Rate limiting
            if i < len(leads) - 1:
                print(f"    Waiting {DELAY_BETWEEN_EMAILS}s...")
                time.sleep(DELAY_BETWEEN_EMAILS)
    
    # Summary
    print(f"\n{'='*60}")
    print(f"SUMMARY")
    print(f"{'='*60}")
    print(f"Total: {len(leads)}")
    print(f"Sent: {sent}")
    print(f"Failed: {failed}")
    if dry_run:
        print(f"\n💡 This was a DRY RUN. Run with --send to actually send emails.")
    print(f"{'='*60}\n")


# ============== MAIN ==============

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Batch email sender for Lead Agents Studio")
    parser.add_argument("csv_file", help="Path to CSV file with leads")
    parser.add_argument("--template", "-t", default="las_general_1", 
                        help="Template ID (default: las_general_1)")
    parser.add_argument("--dry-run", "-d", action="store_true", default=True,
                        help="Preview without sending (default)")
    parser.add_argument("--send", "-s", action="store_true",
                        help="Actually send emails")
    parser.add_argument("--limit", "-l", type=int,
                        help="Limit number of emails to send")
    
    args = parser.parse_args()
    
    dry_run = not args.send
    
    run_batch(
        csv_path=args.csv_file,
        template_id=args.template,
        dry_run=dry_run,
        limit=args.limit,
    )
