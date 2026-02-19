#!/usr/bin/env python3
"""
Preview Lead Agents Studio email templates (standalone - no dependencies)
Generates HTML files you can open in browser to see the emails
"""
import os
from datetime import datetime

# ============== SENDER CONFIGURATION ==============

SENDER_CONFIG = {
    "email": "support@leadagentsstudio.com",
    "name": "Lead Agents Studio",
    "domain": "leadagentsstudio.com",
    "website": "https://leadagentsstudio.com",
    "demo_link": "https://leadagentsstudio.com/#demo",
    "reply_to": "support@leadagentsstudio.com",
}

# ============== SAMPLE DATA ==============

SAMPLE_LEAD = {
    "first_name": "Sarah",
    "last_name": "Chen",
    "title": "Owner & Medical Director",
}

SAMPLE_COMPANY = {
    "name": "Glow Medspa Beverly Hills",
    "city": "Beverly Hills",
    "google_rating": "4.9",
    "google_review_count": "287",
}

# Get season
month = datetime.now().month
if month in [3, 4, 5]:
    SEASON = "spring"
elif month in [6, 7, 8]:
    SEASON = "summer"
elif month in [9, 10, 11]:
    SEASON = "fall"
else:
    SEASON = "winter"


def personalize(text: str) -> str:
    """Replace placeholders with sample data"""
    replacements = {
        "{{first_name}}": SAMPLE_LEAD["first_name"],
        "{{last_name}}": SAMPLE_LEAD["last_name"],
        "{{company_name}}": SAMPLE_COMPANY["name"],
        "{{city}}": SAMPLE_COMPANY["city"],
        "{{google_rating}}": SAMPLE_COMPANY["google_rating"],
        "{{google_review_count}}": SAMPLE_COMPANY["google_review_count"],
        "{{season}}": SEASON,
        "{{unsubscribe_link}}": "#unsubscribe",
    }
    
    for placeholder, value in replacements.items():
        text = text.replace(placeholder, value)
    
    return text


# ============== EMAIL TEMPLATES ==============

TEMPLATES = [
    # Running Ads Sequence
    {
        "id": "las_running_ads_1",
        "name": "Running Ads - Email 1",
        "sequence": "running_ads",
        "step": 1,
        "delay": "Sent immediately",
        "subject": "{{company_name}} ads + a quick question",
        "body": """
        <p style="margin: 0 0 15px 0;">Hi {{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;">I noticed <strong>{{company_name}}</strong> is running video ads on Meta — looks like you're serious about growth.</p>
        
        <p style="margin: 0 0 15px 0;">Quick question: <strong>what happens in the 15 minutes after a lead comes in?</strong></p>
        
        <p style="margin: 0 0 15px 0;">Most clinics lose the lead right there. Admin is busy, it's after hours, or someone replies "later." The lead messages the next clinic and books whoever answers first.</p>
        
        <p style="margin: 0 0 15px 0;">We built a system that:</p>
        <ul style="margin: 0 0 15px 20px; padding: 0;">
          <li style="margin-bottom: 5px;">Replies instantly (WhatsApp/SMS) — day, night, weekends</li>
          <li style="margin-bottom: 5px;">Qualifies politely (interest, timing, readiness)</li>
          <li style="margin-bottom: 5px;">Books consultations automatically</li>
        </ul>
        
        <p style="margin: 0 0 20px 0;">No back-and-forth. No missed leads.</p>
        
        <p style="margin: 0 0 20px 0;">
          <strong>Want to see it work on your own phone?</strong> Takes 60 seconds:<br>
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0 0 15px 0; font-size: 14px; color: #666;">
          P.S. The system also generates fresh video ad creatives on demand — so you don't have to keep filming.
        </p>
""",
    },
    {
        "id": "las_running_ads_2",
        "name": "Running Ads - Email 2",
        "sequence": "running_ads",
        "step": 2,
        "delay": "3 days later",
        "subject": "Re: {{company_name}} ads",
        "body": """
        <p style="margin: 0 0 15px 0;">{{first_name}} — wanted to make sure this didn't get buried.</p>
        
        <p style="margin: 0 0 15px 0;">You're already spending on ads. The question is: <strong>how many leads are you losing in the follow-up gap?</strong></p>
        
        <p style="margin: 0 0 15px 0; padding: 15px; background: #f8f9fa; border-left: 3px solid #2563eb;">
          Industry average: <strong>60% of medspa leads never get a response within the first hour.</strong>
        </p>
        
        <p style="margin: 0 0 15px 0;">Those leads don't wait. They book with whoever replies first.</p>
        
        <p style="margin: 0 0 20px 0;">
          Happy to show you exactly how this works — it's a 60-second live demo on your phone:<br>
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0;">Worth a look?</p>
""",
    },
    {
        "id": "las_running_ads_3",
        "name": "Running Ads - Email 3 (Breakup)",
        "sequence": "running_ads",
        "step": 3,
        "delay": "5 days later",
        "subject": "closing the loop",
        "body": """
        <p style="margin: 0 0 15px 0;">{{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;">I'll keep this short — I've reached out a couple times about the follow-up gap for {{company_name}}.</p>
        
        <p style="margin: 0 0 15px 0;">If now isn't the right time, no worries at all.</p>
        
        <p style="margin: 0 0 15px 0;">But if you're curious how other clinics in {{city}} are booking consultations automatically (without adding staff), the demo takes 60 seconds:</p>
        
        <p style="margin: 0 0 20px 0;">
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0;">Either way — wishing you a great {{season}}.</p>
""",
    },
    
    # Hiring Sequence
    {
        "id": "las_hiring_1",
        "name": "Hiring - Email 1",
        "sequence": "hiring",
        "step": 1,
        "delay": "Sent immediately",
        "subject": "saw you're hiring at {{company_name}}",
        "body": """
        <p style="margin: 0 0 15px 0;">Hi {{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;">Noticed <strong>{{company_name}}</strong> is hiring — congrats on the growth.</p>
        
        <p style="margin: 0 0 15px 0;">Quick thought: before you add more staff to handle patient inquiries, there's a faster fix.</p>
        
        <p style="margin: 0 0 15px 0;"><strong>What if every lead got an instant reply (WhatsApp/SMS) — and got qualified and booked automatically?</strong></p>
        
        <ul style="margin: 0 0 15px 20px; padding: 0;">
          <li style="margin-bottom: 5px;">No more missed calls</li>
          <li style="margin-bottom: 5px;">No more "I'll call them back later"</li>
          <li style="margin-bottom: 5px;">No more leads booking with the clinic that replied first</li>
        </ul>
        
        <p style="margin: 0 0 15px 0;">The system handles it 24/7, then hands off to your team with full context.</p>
        
        <p style="margin: 0 0 20px 0;">
          Takes 60 seconds to see it live on your own phone:<br>
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0 0 15px 0;">Want me to send the demo?</p>
        
        <p style="margin: 0; font-size: 14px; color: #666;">
          P.S. We also generate fresh video ad creatives on demand — so your marketing never gets stale.
        </p>
""",
    },
    {
        "id": "las_hiring_2",
        "name": "Hiring - Email 2",
        "sequence": "hiring",
        "step": 2,
        "delay": "4 days later",
        "subject": "Re: hiring at {{company_name}}",
        "body": """
        <p style="margin: 0 0 15px 0;">{{first_name}} — quick follow-up.</p>
        
        <p style="margin: 0 0 15px 0;">Hiring takes time. Training takes longer. And even great staff can't reply at midnight.</p>
        
        <p style="margin: 0 0 15px 0; padding: 15px; background: #f8f9fa; border-left: 3px solid #2563eb;">
          The medspa follow-up gap is real: <strong>most clinics lose 30-40% of their leads before anyone replies.</strong>
        </p>
        
        <p style="margin: 0 0 15px 0;">This system closes that gap — instantly.</p>
        
        <p style="margin: 0 0 20px 0;">
          60-second live demo, runs on your phone:<br>
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0;">Worth a look?</p>
""",
    },
    
    # High Reviews Sequence
    {
        "id": "las_high_reviews_1",
        "name": "High Reviews - Email 1",
        "sequence": "high_reviews",
        "step": 1,
        "delay": "Sent immediately",
        "subject": "{{google_review_count}} reviews → one question",
        "body": """
        <p style="margin: 0 0 15px 0;">Hi {{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;"><strong>{{company_name}}</strong> has {{google_review_count}} Google reviews at {{google_rating}} stars — clearly you're doing something right.</p>
        
        <p style="margin: 0 0 15px 0;"><strong>One question: are you capturing every lead that finds you?</strong></p>
        
        <p style="margin: 0 0 15px 0;">Here's what we see with successful clinics: the marketing works, the leads come in... but the follow-up gap loses 30-40% of them.</p>
        
        <p style="margin: 0 0 15px 0;">Admin is busy. It's after hours. Someone replies "later." The lead messages the next clinic.</p>
        
        <p style="margin: 0 0 15px 0;">We built a system that replies instantly (WhatsApp/SMS), qualifies politely, and books consultations — automatically.</p>
        
        <p style="margin: 0 0 15px 0;">No back-and-forth. No missed leads. Your team gets a handoff with full context.</p>
        
        <p style="margin: 0 0 20px 0;">
          Want to see it work live? 60 seconds on your phone:<br>
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
""",
    },
    {
        "id": "las_high_reviews_2",
        "name": "High Reviews - Email 2",
        "sequence": "high_reviews",
        "step": 2,
        "delay": "4 days later",
        "subject": "Re: {{company_name}} reviews",
        "body": """
        <p style="margin: 0 0 15px 0;">{{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;">Quick follow-up on my last email.</p>
        
        <p style="margin: 0 0 15px 0;">With {{google_review_count}} reviews, you're clearly converting patients well once they're in the door.</p>
        
        <p style="margin: 0 0 15px 0;"><strong>The question is how many never make it through the door because they couldn't get a fast reply.</strong></p>
        
        <p style="margin: 0 0 20px 0;">
          The demo shows exactly how this works — 60 seconds on your phone:<br>
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0;">Worth a look?</p>
""",
    },
    
    # General Sequence
    {
        "id": "las_general_1",
        "name": "General - Email 1",
        "sequence": "general",
        "step": 1,
        "delay": "Sent immediately",
        "subject": "quick question for {{company_name}}",
        "body": """
        <p style="margin: 0 0 15px 0;">Hi {{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;">Running a medspa means juggling a lot — especially when it comes to patient inquiries.</p>
        
        <p style="margin: 0 0 15px 0;">Here's a pattern we see: leads come in, but the follow-up isn't instant. Admin is busy, it's after hours, or someone replies "later."</p>
        
        <p style="margin: 0 0 15px 0;"><strong>The lead messages another clinic. They book whoever replies first.</strong></p>
        
        <p style="margin: 0 0 15px 0;">We built a system that fixes this:</p>
        <ul style="margin: 0 0 15px 20px; padding: 0;">
          <li style="margin-bottom: 5px;">Instant reply (WhatsApp/SMS) — 24/7</li>
          <li style="margin-bottom: 5px;">Polite qualification (interest, timing, readiness)</li>
          <li style="margin-bottom: 5px;">Automatic booking (no back-and-forth)</li>
        </ul>
        
        <p style="margin: 0 0 15px 0;">Your team gets a clean handoff with full context.</p>
        
        <p style="margin: 0 0 20px 0;">
          Takes 60 seconds to see it work on your phone:<br>
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0 0 15px 0;">Interested?</p>
        
        <p style="margin: 0; font-size: 14px; color: #666;">
          P.S. The system also generates fresh video ad creatives on demand — so you're never stuck waiting on filming.
        </p>
""",
    },
    {
        "id": "las_general_2",
        "name": "General - Email 2",
        "sequence": "general",
        "step": 2,
        "delay": "3 days later",
        "subject": "Re: {{company_name}}",
        "body": """
        <p style="margin: 0 0 15px 0;">{{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;">Wanted to make sure this didn't get lost.</p>
        
        <p style="margin: 0 0 15px 0; padding: 15px; background: #f8f9fa; border-left: 3px solid #2563eb;">
          The medspa follow-up gap is expensive: <strong>most clinics lose 30-40% of their leads before anyone replies.</strong>
        </p>
        
        <p style="margin: 0 0 15px 0;">This system closes that gap — instantly.</p>
        
        <p style="margin: 0 0 20px 0;">
          60-second live demo, runs on your phone:<br>
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0;">Worth checking out?</p>
""",
    },
    {
        "id": "las_general_3",
        "name": "General - Email 3 (Breakup)",
        "sequence": "general",
        "step": 3,
        "delay": "5 days later",
        "subject": "last note",
        "body": """
        <p style="margin: 0 0 15px 0;">{{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;">Last email from me on this.</p>
        
        <p style="margin: 0 0 15px 0;">If capturing more leads and booking more consultations isn't a priority right now, totally understand.</p>
        
        <p style="margin: 0 0 15px 0;">But if you're curious how clinics are using AI to respond instantly (day or night) and book automatically — happy to show you in 60 seconds:</p>
        
        <p style="margin: 0 0 20px 0;">
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0;">Either way, wishing {{company_name}} continued success.</p>
""",
    },
]


def wrap_email(content: str) -> str:
    """Wrap email content in HTML template"""
    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; font-size: 15px; line-height: 1.6; color: #1a1a1a;">
  <table role="presentation" cellspacing="0" cellpadding="0" border="0" width="100%" style="max-width: 600px; margin: 0 auto;">
    <tr>
      <td style="padding: 30px 20px;">
        {content}
      </td>
    </tr>
    <tr>
      <td style="padding: 30px 0 0 0; border-top: 1px solid #e5e5e5; margin-top: 30px;">
        <p style="font-size: 13px; color: #666; margin: 0 0 10px 0;">
          <a href="https://leadagentsstudio.com" style="color: #2563eb; text-decoration: none;">Lead Agents Studio</a><br>
          AI Video Ads + AI Follow-Up That Books Consults
        </p>
        <p style="font-size: 12px; color: #999; margin: 0;">
          <a href="#unsubscribe" style="color: #999; text-decoration: underline;">Unsubscribe</a>
        </p>
      </td>
    </tr>
  </table>
</body>
</html>"""


def generate_previews():
    """Generate HTML preview files"""
    
    output_dir = "/Users/olgavasilevsky/Desktop/client/acquisition-agent/email_previews"
    os.makedirs(output_dir, exist_ok=True)
    
    for template in TEMPLATES:
        subject = personalize(template["subject"])
        body = personalize(template["body"])
        
        preview_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Email Preview: {template["name"]}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f5f5;
            margin: 0;
            padding: 20px;
        }}
        .preview-container {{
            max-width: 800px;
            margin: 0 auto;
        }}
        .email-info {{
            background: #1a1a1a;
            color: white;
            padding: 20px;
            border-radius: 8px 8px 0 0;
        }}
        .email-info h1 {{
            margin: 0 0 15px 0;
            font-size: 18px;
        }}
        .email-info p {{
            margin: 5px 0;
            font-size: 14px;
            color: #aaa;
        }}
        .email-info .label {{
            color: #666;
            display: inline-block;
            width: 80px;
        }}
        .email-info .value {{
            color: white;
        }}
        .subject-line {{
            background: #333;
            padding: 15px 20px;
            font-size: 16px;
            color: white;
        }}
        .email-body {{
            background: white;
            border: 1px solid #ddd;
            border-radius: 0 0 8px 8px;
        }}
        .sequence-nav {{
            margin-bottom: 20px;
            padding: 15px;
            background: white;
            border-radius: 8px;
        }}
        .sequence-nav a {{
            display: inline-block;
            margin-right: 10px;
            padding: 8px 16px;
            background: #2563eb;
            color: white;
            text-decoration: none;
            border-radius: 4px;
            font-size: 14px;
        }}
        .sequence-nav a:hover {{
            background: #1d4ed8;
        }}
    </style>
</head>
<body>
    <div class="preview-container">
        <div class="sequence-nav">
            <strong>Sequences:</strong>
            <a href="las_running_ads_1.html">Running Ads</a>
            <a href="las_hiring_1.html">Hiring</a>
            <a href="las_high_reviews_1.html">High Reviews</a>
            <a href="las_general_1.html">General</a>
        </div>
        
        <div class="email-info">
            <h1>{template["name"]}</h1>
            <p><span class="label">From:</span> <span class="value">{SENDER_CONFIG['name']} &lt;{SENDER_CONFIG['email']}&gt;</span></p>
            <p><span class="label">To:</span> <span class="value">{SAMPLE_LEAD['first_name']} {SAMPLE_LEAD['last_name']} &lt;sarah@glowmedspa.com&gt;</span></p>
            <p><span class="label">Reply-To:</span> <span class="value">{SENDER_CONFIG['reply_to']}</span></p>
            <p><span class="label">Sequence:</span> <span class="value">Step {template["step"]} - {template["delay"]}</span></p>
        </div>
        
        <div class="subject-line">
            <strong>Subject:</strong> {subject}
        </div>
        
        <div class="email-body">
            {wrap_email(body)}
        </div>
    </div>
</body>
</html>"""
        
        filepath = os.path.join(output_dir, f"{template['id']}.html")
        with open(filepath, 'w') as f:
            f.write(preview_html)
        print(f"Generated: {template['id']}.html")
    
    # Create index
    index_html = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Lead Agents Studio - Email Templates</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: #f5f5f5; margin: 0; padding: 40px; }
        .container { max-width: 800px; margin: 0 auto; }
        h1 { color: #1a1a1a; }
        .sender-info { background: white; padding: 20px; border-radius: 8px; margin-bottom: 30px; }
        .sender-info h2 { margin: 0 0 15px 0; font-size: 16px; color: #666; }
        .sequence { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
        .sequence h2 { margin: 0 0 15px 0; }
        .sequence ul { list-style: none; padding: 0; margin: 0; }
        .sequence li { padding: 10px 0; border-bottom: 1px solid #eee; }
        .sequence a { color: #2563eb; text-decoration: none; font-weight: 500; }
        .delay { color: #999; font-size: 13px; margin-left: 10px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Lead Agents Studio - Email Templates</h1>
        
        <div class="sender-info">
            <h2>SENDER CONFIGURATION</h2>
            <p><strong>From:</strong> Lead Agents Studio &lt;support@leadagentsstudio.com&gt;</p>
            <p><strong>Reply-To:</strong> support@leadagentsstudio.com</p>
            <p><strong>Domain:</strong> leadagentsstudio.com</p>
            <p><strong>Website:</strong> <a href="https://leadagentsstudio.com">https://leadagentsstudio.com</a></p>
        </div>
        
        <div class="sequence">
            <h2>Sequence 1: Running Ads (Highest Intent)</h2>
            <ul>
                <li><a href="las_running_ads_1.html">Email 1: ads + a quick question</a><span class="delay">Immediate</span></li>
                <li><a href="las_running_ads_2.html">Email 2: Re: ads</a><span class="delay">3 days</span></li>
                <li><a href="las_running_ads_3.html">Email 3: closing the loop</a><span class="delay">5 days</span></li>
            </ul>
        </div>
        
        <div class="sequence">
            <h2>Sequence 2: Hiring Signal</h2>
            <ul>
                <li><a href="las_hiring_1.html">Email 1: saw you're hiring</a><span class="delay">Immediate</span></li>
                <li><a href="las_hiring_2.html">Email 2: Re: hiring</a><span class="delay">4 days</span></li>
            </ul>
        </div>
        
        <div class="sequence">
            <h2>Sequence 3: High Reviews</h2>
            <ul>
                <li><a href="las_high_reviews_1.html">Email 1: reviews → one question</a><span class="delay">Immediate</span></li>
                <li><a href="las_high_reviews_2.html">Email 2: Re: reviews</a><span class="delay">4 days</span></li>
            </ul>
        </div>
        
        <div class="sequence">
            <h2>Sequence 4: General Medspa</h2>
            <ul>
                <li><a href="las_general_1.html">Email 1: quick question</a><span class="delay">Immediate</span></li>
                <li><a href="las_general_2.html">Email 2: Re:</a><span class="delay">3 days</span></li>
                <li><a href="las_general_3.html">Email 3: last note</a><span class="delay">5 days</span></li>
            </ul>
        </div>
    </div>
</body>
</html>"""
    
    with open(os.path.join(output_dir, "index.html"), 'w') as f:
        f.write(index_html)
    
    print(f"\n✅ All previews generated!")
    print(f"\nOpen in browser: file://{output_dir}/index.html")


if __name__ == "__main__":
    generate_previews()
