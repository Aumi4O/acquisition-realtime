"""
Lead Agents Studio - Email Templates
Cold outreach sequences for medspa/aesthetic clinic owners

Sender: support@leadagentsstudio.com
Domain: leadagentsstudio.com
"""
from typing import Dict, Any, List
from dataclasses import dataclass, field


# ============== SENDER CONFIGURATION ==============

SENDER_CONFIG = {
    "email": "support@leadagentsstudio.com",
    "name": "Lead Agents Studio",
    "domain": "leadagentsstudio.com",
    "website": "https://leadagentsstudio.com",
    "demo_link": "https://leadagentsstudio.com/#demo",
    "reply_to": "support@leadagentsstudio.com",
}


@dataclass
class EmailTemplate:
    """Email template definition"""
    id: str
    name: str
    subject: str
    body_plain: str
    body_html: str
    sequence_step: int = 1
    days_after_previous: int = 0
    variants: List[Dict[str, str]] = field(default_factory=list)


# ============== HTML EMAIL WRAPPER ==============

def wrap_html_email(content: str, include_footer: bool = True) -> str:
    """Wrap email content in HTML template"""
    
    footer = ""
    if include_footer:
        footer = """
    <tr>
      <td style="padding: 30px 0 0 0; border-top: 1px solid #e5e5e5; margin-top: 30px;">
        <p style="font-size: 13px; color: #666; margin: 0 0 10px 0;">
          <a href="https://leadagentsstudio.com" style="color: #2563eb; text-decoration: none;">Lead Agents Studio</a><br>
          AI Video Ads + AI Follow-Up That Books Consults
        </p>
        <p style="font-size: 12px; color: #999; margin: 0 0 5px 0;">
          <a href="%unsubscribe_url%" style="color: #999; text-decoration: underline;">Unsubscribe</a> · 
          <a href="%mailing_list_unsubscribe_url%" style="color: #999; text-decoration: underline;">Manage preferences</a>
        </p>
        <p style="font-size: 11px; color: #bbb; margin: 0;">
          Lead Agents Studio · support@leadagentsstudio.com
        </p>
      </td>
    </tr>"""
    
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
    {footer}
  </table>
</body>
</html>"""


# ============== COLD EMAIL SEQUENCES ==============

TEMPLATES = {
    
    # ============== SEQUENCE 1: Running Ads (Highest Intent) ==============
    
    "las_running_ads_1": EmailTemplate(
        id="las_running_ads_1",
        name="Running Ads - Email 1",
        subject="{{company_name}} ads + a quick question",
        body_plain="""Hi {{first_name}},

I noticed {{company_name}} is running video ads on Meta — looks like you're serious about growth.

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
        body_html=wrap_html_email("""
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
"""),
        sequence_step=1,
    ),
    
    "las_running_ads_2": EmailTemplate(
        id="las_running_ads_2",
        name="Running Ads - Email 2 (Follow-up)",
        subject="Re: {{company_name}} ads",
        body_plain="""{{first_name}} — wanted to make sure this didn't get buried.

You're already spending on ads. The question is: how many leads are you losing in the follow-up gap?

Industry average: 60% of medspa leads never get a response within the first hour.

Those leads don't wait. They book with whoever replies first.

Happy to show you exactly how this works — it's a 60-second live demo on your phone:
https://leadagentsstudio.com

Worth a look?

—
Lead Agents Studio
support@leadagentsstudio.com

Unsubscribe: %unsubscribe_url%""",
        body_html=wrap_html_email("""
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
"""),
        sequence_step=2,
        days_after_previous=3,
    ),
    
    "las_running_ads_3": EmailTemplate(
        id="las_running_ads_3",
        name="Running Ads - Email 3 (Breakup)",
        subject="closing the loop",
        body_plain="""{{first_name}},

I'll keep this short — I've reached out a couple times about the follow-up gap for {{company_name}}.

If now isn't the right time, no worries at all.

But if you're curious how other clinics in {{city}} are booking consultations automatically (without adding staff), the demo takes 60 seconds:
https://leadagentsstudio.com

Either way — wishing you a great {{season}}.

—
Lead Agents Studio
support@leadagentsstudio.com

Unsubscribe: %unsubscribe_url%""",
        body_html=wrap_html_email("""
        <p style="margin: 0 0 15px 0;">{{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;">I'll keep this short — I've reached out a couple times about the follow-up gap for {{company_name}}.</p>
        
        <p style="margin: 0 0 15px 0;">If now isn't the right time, no worries at all.</p>
        
        <p style="margin: 0 0 15px 0;">But if you're curious how other clinics in {{city}} are booking consultations automatically (without adding staff), the demo takes 60 seconds:</p>
        
        <p style="margin: 0 0 20px 0;">
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0;">Either way — wishing you a great {{season}}.</p>
"""),
        sequence_step=3,
        days_after_previous=5,
    ),
    
    # ============== SEQUENCE 2: Hiring Signal ==============
    
    "las_hiring_1": EmailTemplate(
        id="las_hiring_1",
        name="Hiring - Email 1",
        subject="saw you're hiring at {{company_name}}",
        body_plain="""Hi {{first_name}},

Noticed {{company_name}} is hiring — congrats on the growth.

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
        body_html=wrap_html_email("""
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
"""),
        sequence_step=1,
    ),
    
    "las_hiring_2": EmailTemplate(
        id="las_hiring_2",
        name="Hiring - Email 2",
        subject="Re: hiring at {{company_name}}",
        body_plain="""{{first_name}} — quick follow-up.

Hiring takes time. Training takes longer. And even great staff can't reply at midnight.

The medspa follow-up gap is real: most clinics lose 30-40% of their leads before anyone replies.

This system closes that gap — instantly.

60-second live demo, runs on your phone:
https://leadagentsstudio.com

Worth a look?

—
Lead Agents Studio
support@leadagentsstudio.com

Unsubscribe: %unsubscribe_url%""",
        body_html=wrap_html_email("""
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
"""),
        sequence_step=2,
        days_after_previous=4,
    ),
    
    # ============== SEQUENCE 3: High Reviews (Successful Clinic) ==============
    
    "las_high_reviews_1": EmailTemplate(
        id="las_high_reviews_1",
        name="High Reviews - Email 1",
        subject="{{google_review_count}} reviews → one question",
        body_plain="""Hi {{first_name}},

{{company_name}} has {{google_review_count}} Google reviews at {{google_rating}} stars — clearly you're doing something right.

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
        body_html=wrap_html_email("""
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
"""),
        sequence_step=1,
    ),
    
    "las_high_reviews_2": EmailTemplate(
        id="las_high_reviews_2",
        name="High Reviews - Email 2",
        subject="Re: {{company_name}} reviews",
        body_plain="""{{first_name}},

Quick follow-up on my last email.

With {{google_review_count}} reviews, you're clearly converting patients well once they're in the door.

The question is how many never make it through the door because they couldn't get a fast reply.

The demo shows exactly how this works — 60 seconds on your phone:
https://leadagentsstudio.com

Worth a look?

—
Lead Agents Studio
support@leadagentsstudio.com

Unsubscribe: %unsubscribe_url%""",
        body_html=wrap_html_email("""
        <p style="margin: 0 0 15px 0;">{{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;">Quick follow-up on my last email.</p>
        
        <p style="margin: 0 0 15px 0;">With {{google_review_count}} reviews, you're clearly converting patients well once they're in the door.</p>
        
        <p style="margin: 0 0 15px 0;"><strong>The question is how many never make it through the door because they couldn't get a fast reply.</strong></p>
        
        <p style="margin: 0 0 20px 0;">
          The demo shows exactly how this works — 60 seconds on your phone:<br>
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0;">Worth a look?</p>
"""),
        sequence_step=2,
        days_after_previous=4,
    ),
    
    # ============== SEQUENCE 4: General Medspa ==============
    
    "las_general_1": EmailTemplate(
        id="las_general_1",
        name="General Medspa - Email 1",
        subject="quick question for {{company_name}}",
        body_plain="""Hi {{first_name}},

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
        body_html=wrap_html_email("""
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
"""),
        sequence_step=1,
    ),
    
    "las_general_2": EmailTemplate(
        id="las_general_2",
        name="General Medspa - Email 2",
        subject="Re: {{company_name}}",
        body_plain="""{{first_name}},

Wanted to make sure this didn't get lost.

The medspa follow-up gap is expensive: most clinics lose 30-40% of their leads before anyone replies.

This system closes that gap — instantly.

60-second live demo, runs on your phone:
https://leadagentsstudio.com

Worth checking out?

—
Lead Agents Studio
support@leadagentsstudio.com

Unsubscribe: %unsubscribe_url%""",
        body_html=wrap_html_email("""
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
"""),
        sequence_step=2,
        days_after_previous=3,
    ),
    
    "las_general_3": EmailTemplate(
        id="las_general_3",
        name="General Medspa - Email 3",
        subject="last note",
        body_plain="""{{first_name}},

Last email from me on this.

If capturing more leads and booking more consultations isn't a priority right now, totally understand.

But if you're curious how clinics are using AI to respond instantly (day or night) and book automatically — happy to show you in 60 seconds:
https://leadagentsstudio.com

Either way, wishing {{company_name}} continued success.

—
Lead Agents Studio
support@leadagentsstudio.com

Unsubscribe: %unsubscribe_url%""",
        body_html=wrap_html_email("""
        <p style="margin: 0 0 15px 0;">{{first_name}},</p>
        
        <p style="margin: 0 0 15px 0;">Last email from me on this.</p>
        
        <p style="margin: 0 0 15px 0;">If capturing more leads and booking more consultations isn't a priority right now, totally understand.</p>
        
        <p style="margin: 0 0 15px 0;">But if you're curious how clinics are using AI to respond instantly (day or night) and book automatically — happy to show you in 60 seconds:</p>
        
        <p style="margin: 0 0 20px 0;">
          <a href="https://leadagentsstudio.com/#demo" style="color: #2563eb; text-decoration: none; font-weight: 600;">→ Run the Live Demo</a>
        </p>
        
        <p style="margin: 0;">Either way, wishing {{company_name}} continued success.</p>
"""),
        sequence_step=3,
        days_after_previous=5,
    ),
}


# ============== HELPER FUNCTIONS ==============

def get_template(template_id: str) -> EmailTemplate:
    """Get template by ID"""
    return TEMPLATES.get(template_id)


def get_sequence(sequence_type: str) -> List[EmailTemplate]:
    """Get all templates in a sequence"""
    prefix_map = {
        "running_ads": "las_running_ads_",
        "hiring": "las_hiring_",
        "high_reviews": "las_high_reviews_",
        "general": "las_general_",
    }
    
    prefix = prefix_map.get(sequence_type, "las_general_")
    
    sequence = [
        t for t in TEMPLATES.values()
        if t.id.startswith(prefix)
    ]
    
    return sorted(sequence, key=lambda t: t.sequence_step)


def select_sequence(
    company_data: Dict[str, Any],
    signals: List[Dict[str, Any]],
) -> str:
    """Select best sequence based on available signals"""
    
    # Running ads = highest intent
    if company_data.get("running_meta_ads"):
        return "running_ads"
    
    # Hiring = growing
    hiring_signals = [s for s in signals if s.get("type") == "job_posting"]
    if hiring_signals:
        return "hiring"
    
    # High reviews = successful
    review_count = company_data.get("google_review_count", 0)
    if review_count >= 100:
        return "high_reviews"
    
    # Default
    return "general"


def personalize_template(
    template: EmailTemplate,
    lead_data: Dict[str, Any],
    company_data: Dict[str, Any],
    use_html: bool = True,
) -> Dict[str, str]:
    """
    Personalize template with lead/company data
    
    Returns dict with 'subject', 'body', 'from_email', 'from_name', 'reply_to'
    """
    from datetime import datetime
    
    # Get current season
    month = datetime.now().month
    if month in [3, 4, 5]:
        season = "spring"
    elif month in [6, 7, 8]:
        season = "summer"
    elif month in [9, 10, 11]:
        season = "fall"
    else:
        season = "winter"
    
    # Build context
    context = {
        "first_name": lead_data.get("first_name") or "there",
        "last_name": lead_data.get("last_name", ""),
        "full_name": lead_data.get("full_name", ""),
        "title": lead_data.get("title", ""),
        "company_name": company_data.get("name") or "your clinic",
        "city": company_data.get("city") or "your area",
        "google_rating": str(company_data.get("google_rating", "4.5+")),
        "google_review_count": str(company_data.get("google_review_count", "many")),
        "season": season,
        "unsubscribe_link": "{{unsubscribe_link}}",  # Mailgun will replace this
    }
    
    # Get body (HTML or plain)
    body = template.body_html if use_html else template.body_plain
    subject = template.subject
    
    # Replace placeholders
    for key, value in context.items():
        placeholder = "{{" + key + "}}"
        subject = subject.replace(placeholder, str(value))
        body = body.replace(placeholder, str(value))
    
    return {
        "subject": subject,
        "body": body,
        "from_email": SENDER_CONFIG["email"],
        "from_name": SENDER_CONFIG["name"],
        "reply_to": SENDER_CONFIG["reply_to"],
    }


def get_sender_config() -> Dict[str, str]:
    """Get sender configuration"""
    return SENDER_CONFIG.copy()
