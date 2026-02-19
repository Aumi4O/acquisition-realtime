#!/usr/bin/env python3
"""
Lead Agents Studio - Automated Scrape & Send
Scrapes Google Maps for medspas → sends cold emails

Run manually or via Launch Agent
"""
import os
import sys
import json
import csv
import time
import requests
from datetime import datetime, timedelta
from pathlib import Path

# ============== CONFIGURATION ==============

# BrightData SERP API
SERP_API_KEY = os.getenv("BRIGHTDATA_API_KEY", "")
SERP_API_HOST = os.getenv("BRIGHTDATA_HOST", "brd.superproxy.io")
SERP_API_PORT = os.getenv("BRIGHTDATA_PORT", "33335")
SERP_API_USERNAME = os.getenv("BRIGHTDATA_USERNAME", "")
SERP_API_PASSWORD = os.getenv("BRIGHTDATA_PASSWORD", "")

# Mailgun
MAILGUN_API_KEY = os.getenv("MAILGUN_API_KEY", "")
MAILGUN_DOMAIN = os.getenv("MAILGUN_DOMAIN", "leadagentsstudio.com")
MAILGUN_API_BASE = "https://api.mailgun.net/v3"
FROM_EMAIL = os.getenv("EMAIL_FROM_ADDRESS", "support@leadagentsstudio.com")
FROM_NAME = os.getenv("EMAIL_FROM_NAME", "Lead Agents Studio")

# Paths
BASE_DIR = Path("/Users/olgavasilevsky/Desktop/client/acquisition-agent")
DATA_DIR = BASE_DIR / "data"
SENT_LOG = DATA_DIR / "sent_emails.json"
LEADS_DIR = DATA_DIR / "leads"

# Limits
MAX_EMAILS_PER_RUN = 20
DELAY_BETWEEN_EMAILS = 120  # 2 minutes between emails

# Search queries (rotate through these)
SEARCH_QUERIES = [
    "medspa Los Angeles",
    "medspa Miami",
    "medspa Beverly Hills",
    "medspa Scottsdale",
    "medspa New York",
    "medspa Houston",
    "medspa Dallas",
    "medical spa Boca Raton",
    "botox clinic San Diego",
    "aesthetic clinic Atlanta",
]

# Email template
EMAIL_TEMPLATE = {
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
}


# ============== SETUP ==============

def setup_dirs():
    """Create necessary directories"""
    DATA_DIR.mkdir(exist_ok=True)
    LEADS_DIR.mkdir(exist_ok=True)
    
    if not SENT_LOG.exists():
        with open(SENT_LOG, 'w') as f:
            json.dump([], f)


def load_sent_emails() -> set:
    """Load set of already-sent email addresses"""
    if SENT_LOG.exists():
        with open(SENT_LOG, 'r') as f:
            return set(json.load(f))
    return set()


def save_sent_email(email: str):
    """Add email to sent log"""
    sent = load_sent_emails()
    sent.add(email.lower())
    with open(SENT_LOG, 'w') as f:
        json.dump(list(sent), f, indent=2)


# ============== SCRAPING ==============

def scrape_google_maps(query: str) -> list:
    """Scrape Google Maps for medspas using BrightData SERP API"""
    
    print(f"🔍 Scraping: {query}")
    
    # BrightData SERP API endpoint
    url = f"https://www.google.com/maps/search/{requests.utils.quote(query)}"
    
    proxy = f"http://{SERP_API_USERNAME}:{SERP_API_PASSWORD}@{SERP_API_HOST}:{SERP_API_PORT}"
    
    try:
        response = requests.get(
            url,
            proxies={"http": proxy, "https": proxy},
            timeout=60,
            verify=False,
        )
        
        # Parse results (simplified - in production use proper HTML parsing)
        # For now, return mock data structure
        # You'd integrate with BrightData's structured SERP API here
        
        print(f"   Response: {response.status_code}")
        return []
        
    except Exception as e:
        print(f"   Error: {e}")
        return []


def enrich_lead(business: dict) -> dict:
    """Enrich business data to lead format"""
    
    name = business.get('name', '')
    
    # Extract first name from business name or use generic
    first_name = "there"
    
    # Try to find owner name from website or social
    # For now, use generic greeting
    
    return {
        'email': business.get('email', ''),
        'first_name': first_name,
        'company_name': name,
        'city': business.get('city', ''),
        'google_rating': str(business.get('rating', '4.5+')),
        'google_review_count': str(business.get('reviews', 'many')),
        'phone': business.get('phone', ''),
        'website': business.get('website', ''),
        'source': 'google_maps',
        'scraped_at': datetime.utcnow().isoformat(),
    }


# ============== EMAIL SENDING ==============

def send_email(to_email: str, subject: str, body: str) -> dict:
    """Send email via Mailgun"""
    
    data = {
        "from": f"{FROM_NAME} <{FROM_EMAIL}>",
        "to": to_email,
        "subject": subject,
        "text": body,
        "o:tracking": "yes",
        "o:tracking-clicks": "yes",
        "o:tracking-opens": "yes",
        "o:tag": ["lead-agents-studio", "medspa", "automated"],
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


def personalize_and_send(lead: dict) -> bool:
    """Personalize template and send email"""
    
    subject = EMAIL_TEMPLATE["subject"].format(**lead)
    body = EMAIL_TEMPLATE["body"].format(**lead)
    
    result = send_email(lead['email'], subject, body)
    
    if result['success']:
        save_sent_email(lead['email'])
        return True
    else:
        print(f"   ❌ Failed: {result['error']}")
        return False


# ============== MAIN PIPELINE ==============

def load_leads_from_csv(csv_path: str) -> list:
    """Load leads from a CSV file"""
    leads = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get('email'):
                leads.append({
                    'email': row.get('email', '').strip(),
                    'first_name': row.get('first_name', 'there').strip(),
                    'company_name': row.get('company_name', 'your clinic').strip(),
                    'city': row.get('city', '').strip(),
                    'google_rating': row.get('google_rating', '4.5+').strip(),
                    'google_review_count': row.get('google_review_count', 'many').strip(),
                })
    return leads


def run_pipeline(csv_path: str = None):
    """Run the full scrape → enrich → send pipeline"""
    
    print(f"\n{'='*60}")
    print(f"LEAD AGENTS STUDIO - AUTOMATED PIPELINE")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    setup_dirs()
    sent_emails = load_sent_emails()
    print(f"📧 Previously sent: {len(sent_emails)} emails")
    
    leads = []
    
    # Option 1: Load from CSV
    if csv_path and os.path.exists(csv_path):
        print(f"\n📁 Loading leads from: {csv_path}")
        leads = load_leads_from_csv(csv_path)
        print(f"   Found: {len(leads)} leads")
    
    # Option 2: Scrape (if no CSV provided)
    else:
        print(f"\n🔍 Scraping Google Maps...")
        query = SEARCH_QUERIES[datetime.now().hour % len(SEARCH_QUERIES)]
        businesses = scrape_google_maps(query)
        leads = [enrich_lead(b) for b in businesses if b.get('email')]
        print(f"   Found: {len(leads)} leads with emails")
    
    # Filter out already-sent
    new_leads = [l for l in leads if l['email'].lower() not in sent_emails]
    print(f"   New leads: {len(new_leads)}")
    
    # Limit per run
    to_send = new_leads[:MAX_EMAILS_PER_RUN]
    print(f"   Will send: {len(to_send)} (max {MAX_EMAILS_PER_RUN} per run)")
    
    # Send emails
    sent = 0
    failed = 0
    
    for i, lead in enumerate(to_send):
        print(f"\n[{i+1}/{len(to_send)}] {lead['email']}")
        print(f"    Company: {lead['company_name']}")
        
        if personalize_and_send(lead):
            print(f"    ✅ Sent!")
            sent += 1
        else:
            failed += 1
        
        # Rate limiting
        if i < len(to_send) - 1:
            print(f"    ⏳ Waiting {DELAY_BETWEEN_EMAILS}s...")
            time.sleep(DELAY_BETWEEN_EMAILS)
    
    # Summary
    print(f"\n{'='*60}")
    print(f"SUMMARY")
    print(f"{'='*60}")
    print(f"Processed: {len(to_send)}")
    print(f"Sent: {sent}")
    print(f"Failed: {failed}")
    print(f"Total sent (all time): {len(sent_emails) + sent}")
    print(f"{'='*60}\n")
    
    # Log run
    log_file = DATA_DIR / "run_log.txt"
    with open(log_file, 'a') as f:
        f.write(f"{datetime.now().isoformat()} - Sent: {sent}, Failed: {failed}\n")


# ============== MAIN ==============

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", "-c", help="Path to CSV file with leads")
    args = parser.parse_args()
    
    run_pipeline(csv_path=args.csv)
