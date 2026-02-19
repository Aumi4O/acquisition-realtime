"""
Email Templates - Template management and rendering
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from jinja2 import Environment, BaseLoader, select_autoescape

from shared.schemas.entities import OfferType, QualificationTier
from shared.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class EmailTemplate:
    """Email template definition"""
    id: str
    name: str
    offer_type: OfferType
    tier: QualificationTier
    channel: str  # cold, warm, nurture
    
    subject: str
    body: str
    
    # Variants for A/B testing
    subject_variants: List[str] = None
    body_variants: List[str] = None
    
    # Metadata
    created_at: datetime = None
    updated_at: datetime = None


# Pre-defined email templates
TEMPLATES = {
    # B2B Luxury Ecom - Cold
    "b2b_luxury_cold_intro": EmailTemplate(
        id="b2b_luxury_cold_intro",
        name="B2B Luxury Cold Intro",
        offer_type=OfferType.B2B_LUXURY_ECOM,
        tier=QualificationTier.TIER_1_HOT,
        channel="cold",
        subject="Quick question about {{ company_name }}'s ecommerce",
        body="""Hi {{ first_name }},

{% if signal_hook == 'noticed_hiring' %}
I noticed {{ company_name }} is hiring for {{ signal_data.title }} - congrats on the growth!
{% elif signal_hook == 'congrats_funding' %}
Congratulations on the recent funding round! Exciting times for {{ company_name }}.
{% elif signal_hook == 'saw_looking_for' %}
I came across your post about looking for ecommerce help.
{% else %}
I've been following {{ company_name }}'s journey in the {{ industry }} space.
{% endif %}

We help luxury brands like yours increase AOV by 30-50% through personalized shopping experiences.

Would you be open to a quick 15-minute call to see if we might be a fit?

Best,
{{ sender_name }}

P.S. Here's a quick case study from a similar brand: {{ case_study_link }}""",
        subject_variants=[
            "{{ company_name }} + personalized luxury experiences",
            "Idea for {{ company_name }}'s ecommerce",
        ],
    ),
    
    "b2b_luxury_cold_followup": EmailTemplate(
        id="b2b_luxury_cold_followup",
        name="B2B Luxury Cold Follow-up",
        offer_type=OfferType.B2B_LUXURY_ECOM,
        tier=QualificationTier.TIER_1_HOT,
        channel="cold",
        subject="Re: Quick question about {{ company_name }}'s ecommerce",
        body="""Hi {{ first_name }},

Just wanted to follow up on my previous email.

I understand you're busy, so I'll keep this brief:

We recently helped {{ similar_brand }} increase their conversion rate by 45% in just 3 months.

If you're interested in similar results, I'd love to share how we did it.

Would a 15-minute call work this week?

Best,
{{ sender_name }}""",
    ),
    
    # AI Fashion Artists - Cold
    "ai_artists_cold_intro": EmailTemplate(
        id="ai_artists_cold_intro",
        name="AI Artists Cold Intro",
        offer_type=OfferType.AI_FASHION_ARTISTS,
        tier=QualificationTier.TIER_1_HOT,
        channel="cold",
        subject="AI-generated fashion visuals for {{ company_name }}",
        body="""Hi {{ first_name }},

{% if signal_hook == 'noticed_hiring' %}
I saw {{ company_name }} is looking for creative talent.
{% else %}
I've been admiring {{ company_name }}'s visual identity.
{% endif %}

We create stunning AI-generated fashion visuals that look indistinguishable from professional photography - at a fraction of the cost and time.

Here's a sample pack I put together specifically for brands like yours: {{ sample_pack_link }}

Would you be interested in seeing what we could create for {{ company_name }}?

Best,
{{ sender_name }}""",
    ),
    
    # UGC Robot - Cold
    "ugc_robot_cold_intro": EmailTemplate(
        id="ugc_robot_cold_intro",
        name="UGC Robot Cold Intro",
        offer_type=OfferType.UGC_ROBOT,
        tier=QualificationTier.TIER_1_HOT,
        channel="cold",
        subject="UGC content at scale for {{ company_name }}",
        body="""Hi {{ first_name }},

{% if signal_hook == 'noticed_hiring' %}
I noticed {{ company_name }} is hiring for content/UGC roles.
{% else %}
I've been watching {{ company_name }}'s social presence grow.
{% endif %}

What if you could generate unlimited UGC-style content without hiring creators?

Our AI-powered UGC robot creates authentic-looking content that performs just as well as human-created UGC - at 10x the speed and 1/5 the cost.

Here's a quick demo: {{ demo_link }}

Worth a 10-minute call to explore?

Best,
{{ sender_name }}""",
    ),
    
    # Custom Automation - Cold
    "automation_cold_intro": EmailTemplate(
        id="automation_cold_intro",
        name="Automation Cold Intro",
        offer_type=OfferType.CUSTOM_AUTOMATION,
        tier=QualificationTier.TIER_1_HOT,
        channel="cold",
        subject="Automation opportunity at {{ company_name }}",
        body="""Hi {{ first_name }},

{% if signal_hook == 'noticed_hiring' %}
I noticed {{ company_name }} is scaling up - congrats!
{% else %}
I've been researching companies in the {{ industry }} space.
{% endif %}

Most growing companies have 5-10 manual processes that could be automated, saving 20+ hours per week.

We specialize in building custom automation solutions for companies like {{ company_name }}.

Would you be open to a free 30-minute audit call? I'll identify your top 3 automation opportunities - no strings attached.

Best,
{{ sender_name }}""",
    ),
    
    # Nurture templates
    "nurture_value_add": EmailTemplate(
        id="nurture_value_add",
        name="Nurture Value Add",
        offer_type=OfferType.B2B_LUXURY_ECOM,
        tier=QualificationTier.TIER_3_COLD,
        channel="nurture",
        subject="[Resource] {{ resource_title }}",
        body="""Hi {{ first_name }},

I thought you might find this useful:

{{ resource_title }}
{{ resource_link }}

Key takeaways:
{% for point in key_points %}
• {{ point }}
{% endfor %}

Let me know if you have any questions!

Best,
{{ sender_name }}""",
    ),
}


class TemplateEngine:
    """
    Renders email templates with personalization
    """
    
    def __init__(self):
        self.env = Environment(
            loader=BaseLoader(),
            autoescape=select_autoescape(['html']),
        )
        self.templates = TEMPLATES
    
    def get_template(
        self,
        template_id: str,
    ) -> Optional[EmailTemplate]:
        """Get template by ID"""
        return self.templates.get(template_id)
    
    def get_templates_for_offer(
        self,
        offer_type: OfferType,
        tier: QualificationTier = None,
        channel: str = None,
    ) -> List[EmailTemplate]:
        """Get templates matching criteria"""
        results = []
        
        for template in self.templates.values():
            if template.offer_type != offer_type:
                continue
            if tier and template.tier != tier:
                continue
            if channel and template.channel != channel:
                continue
            results.append(template)
        
        return results
    
    def render(
        self,
        template_id: str,
        context: Dict[str, Any],
        variant: int = 0,
    ) -> Dict[str, str]:
        """
        Render template with context
        
        Args:
            template_id: Template ID
            context: Variables for rendering
            variant: A/B variant index (0 = control)
            
        Returns:
            Dict with 'subject' and 'body'
        """
        template = self.get_template(template_id)
        if not template:
            raise ValueError(f"Template not found: {template_id}")
        
        # Select subject variant
        subject_template = template.subject
        if variant > 0 and template.subject_variants:
            if variant <= len(template.subject_variants):
                subject_template = template.subject_variants[variant - 1]
        
        # Select body variant
        body_template = template.body
        if variant > 0 and template.body_variants:
            if variant <= len(template.body_variants):
                body_template = template.body_variants[variant - 1]
        
        # Render templates
        subject = self.env.from_string(subject_template).render(**context)
        body = self.env.from_string(body_template).render(**context)
        
        return {
            "subject": subject,
            "body": body,
            "template_id": template_id,
            "variant": variant,
        }
    
    def preview(
        self,
        template_id: str,
        context: Dict[str, Any] = None,
    ) -> Dict[str, str]:
        """Preview template with sample data"""
        sample_context = {
            "first_name": "John",
            "company_name": "Acme Fashion",
            "industry": "luxury fashion",
            "sender_name": "Sarah",
            "signal_hook": "noticed_hiring",
            "signal_data": {"title": "Head of Growth"},
            "case_study_link": "https://example.com/case-study",
            "sample_pack_link": "https://example.com/samples",
            "demo_link": "https://example.com/demo",
            "similar_brand": "LuxBrand Co",
            "resource_title": "2024 Luxury Ecommerce Trends",
            "resource_link": "https://example.com/trends",
            "key_points": [
                "Personalization drives 30% higher AOV",
                "Mobile-first is now table stakes",
                "AI is transforming customer service",
            ],
        }
        
        if context:
            sample_context.update(context)
        
        return self.render(template_id, sample_context)
    
    def create_context(
        self,
        lead_data: Dict[str, Any],
        message_strategy: Dict[str, Any],
        sender_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Create rendering context from lead and strategy"""
        context = {
            # Lead data
            "first_name": lead_data.get("first_name", "there"),
            "last_name": lead_data.get("last_name", ""),
            "full_name": lead_data.get("full_name", ""),
            "title": lead_data.get("title", ""),
            "company_name": lead_data.get("company_name", "your company"),
            "industry": lead_data.get("industry", "your industry"),
            "platform": lead_data.get("platform", ""),
            
            # Sender data
            "sender_name": sender_data.get("name", ""),
            "sender_title": sender_data.get("title", ""),
            "sender_company": sender_data.get("company", ""),
            
            # Strategy data
            "signal_hook": None,
            "signal_data": {},
        }
        
        # Add signal hooks
        hooks = message_strategy.get("signal_hooks", [])
        if hooks:
            context["signal_hook"] = hooks[0]
        
        # Add personalization data
        personalization = message_strategy.get("personalization_data", {})
        context.update(personalization)
        
        return context
