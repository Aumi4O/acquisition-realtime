#!/usr/bin/env python3
"""
Preview Lead Agents Studio email templates
Generates HTML files you can open in browser to see the emails
"""
import os
import sys

# Add parent to path
sys.path.insert(0, '/Users/olgavasilevsky/Desktop/client/acquisition-agent')

from offers.lead_agents_studio.templates import (
    TEMPLATES,
    SENDER_CONFIG,
    get_sequence,
    personalize_template,
)


def generate_preview_html():
    """Generate HTML preview of all email templates"""
    
    # Sample data for personalization
    lead_data = {
        "first_name": "Sarah",
        "last_name": "Chen",
        "title": "Owner & Medical Director",
    }
    
    company_data = {
        "name": "Glow Medspa Beverly Hills",
        "city": "Beverly Hills",
        "google_rating": 4.9,
        "google_review_count": 287,
    }
    
    # Create output directory
    output_dir = "/Users/olgavasilevsky/Desktop/client/acquisition-agent/email_previews"
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate preview for each template
    for template_id, template in TEMPLATES.items():
        personalized = personalize_template(
            template,
            lead_data,
            company_data,
            use_html=True,
        )
        
        # Create preview HTML
        preview_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Email Preview: {template.name}</title>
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
            <h1>{template.name}</h1>
            <p><span class="label">From:</span> <span class="value">{SENDER_CONFIG['name']} &lt;{SENDER_CONFIG['email']}&gt;</span></p>
            <p><span class="label">To:</span> <span class="value">{lead_data['first_name']} {lead_data['last_name']} &lt;{lead_data['first_name'].lower()}@glowmedspa.com&gt;</span></p>
            <p><span class="label">Reply-To:</span> <span class="value">{SENDER_CONFIG['reply_to']}</span></p>
            <p><span class="label">Sequence:</span> <span class="value">Step {template.sequence_step}</span></p>
            {f'<p><span class="label">Delay:</span> <span class="value">{template.days_after_previous} days after previous</span></p>' if template.days_after_previous > 0 else ''}
        </div>
        
        <div class="subject-line">
            <strong>Subject:</strong> {personalized['subject']}
        </div>
        
        <div class="email-body">
            {personalized['body']}
        </div>
    </div>
</body>
</html>"""
        
        # Save preview
        filename = f"{template_id}.html"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w') as f:
            f.write(preview_html)
        
        print(f"Generated: {filename}")
    
    # Create index page
    index_html = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Lead Agents Studio - Email Templates</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f5f5;
            margin: 0;
            padding: 40px;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
        }
        h1 {
            color: #1a1a1a;
        }
        .sender-info {
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 30px;
        }
        .sender-info h2 {
            margin: 0 0 15px 0;
            font-size: 16px;
            color: #666;
        }
        .sender-info p {
            margin: 5px 0;
        }
        .sequence {
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
        }
        .sequence h2 {
            margin: 0 0 15px 0;
            color: #1a1a1a;
        }
        .sequence ul {
            list-style: none;
            padding: 0;
            margin: 0;
        }
        .sequence li {
            padding: 10px 0;
            border-bottom: 1px solid #eee;
        }
        .sequence li:last-child {
            border-bottom: none;
        }
        .sequence a {
            color: #2563eb;
            text-decoration: none;
            font-weight: 500;
        }
        .sequence a:hover {
            text-decoration: underline;
        }
        .sequence .step {
            color: #666;
            font-size: 14px;
        }
        .sequence .delay {
            color: #999;
            font-size: 13px;
        }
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
            <p><strong>Website:</strong> <a href="https://leadagentsstudio.com" target="_blank">https://leadagentsstudio.com</a></p>
        </div>
        
        <div class="sequence">
            <h2>Sequence 1: Running Ads (Highest Intent)</h2>
            <p class="step">For clinics found in Meta Ad Library - spending on marketing</p>
            <ul>
                <li>
                    <a href="las_running_ads_1.html">Email 1: "{{company_name}} ads + a quick question"</a>
                    <span class="delay">Sent immediately</span>
                </li>
                <li>
                    <a href="las_running_ads_2.html">Email 2: "Re: {{company_name}} ads"</a>
                    <span class="delay">3 days later</span>
                </li>
                <li>
                    <a href="las_running_ads_3.html">Email 3: "closing the loop"</a>
                    <span class="delay">5 days later (breakup)</span>
                </li>
            </ul>
        </div>
        
        <div class="sequence">
            <h2>Sequence 2: Hiring Signal</h2>
            <p class="step">For clinics posting jobs - growing businesses</p>
            <ul>
                <li>
                    <a href="las_hiring_1.html">Email 1: "saw you're hiring at {{company_name}}"</a>
                    <span class="delay">Sent immediately</span>
                </li>
                <li>
                    <a href="las_hiring_2.html">Email 2: "Re: hiring at {{company_name}}"</a>
                    <span class="delay">4 days later</span>
                </li>
            </ul>
        </div>
        
        <div class="sequence">
            <h2>Sequence 3: High Reviews</h2>
            <p class="step">For clinics with 100+ Google reviews - successful businesses</p>
            <ul>
                <li>
                    <a href="las_high_reviews_1.html">Email 1: "{{google_review_count}} reviews → one question"</a>
                    <span class="delay">Sent immediately</span>
                </li>
                <li>
                    <a href="las_high_reviews_2.html">Email 2: "Re: {{company_name}} reviews"</a>
                    <span class="delay">4 days later</span>
                </li>
            </ul>
        </div>
        
        <div class="sequence">
            <h2>Sequence 4: General Medspa</h2>
            <p class="step">Default sequence for all other qualified leads</p>
            <ul>
                <li>
                    <a href="las_general_1.html">Email 1: "quick question for {{company_name}}"</a>
                    <span class="delay">Sent immediately</span>
                </li>
                <li>
                    <a href="las_general_2.html">Email 2: "Re: {{company_name}}"</a>
                    <span class="delay">3 days later</span>
                </li>
                <li>
                    <a href="las_general_3.html">Email 3: "last note"</a>
                    <span class="delay">5 days later (breakup)</span>
                </li>
            </ul>
        </div>
    </div>
</body>
</html>"""
    
    with open(os.path.join(output_dir, "index.html"), 'w') as f:
        f.write(index_html)
    
    print(f"\n✅ All previews generated in: {output_dir}")
    print(f"\nOpen in browser: file://{output_dir}/index.html")


if __name__ == "__main__":
    generate_preview_html()
