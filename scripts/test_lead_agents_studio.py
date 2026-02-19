#!/usr/bin/env python3
"""
Test script for Lead Agents Studio acquisition
Run this to verify scoring and templates work correctly
"""
import asyncio
from datetime import datetime

# Add parent to path
import sys
sys.path.insert(0, '/Users/olgavasilevsky/Desktop/client/acquisition-agent')

from offers.lead_agents_studio import (
    LeadAgentsStudioConfig,
    MedspaScoringEngine,
    select_sequence,
    get_sequence,
    personalize_template,
)


def test_scoring():
    """Test scoring with sample data"""
    print("=" * 60)
    print("TESTING MEDSPA SCORING ENGINE")
    print("=" * 60)
    
    engine = MedspaScoringEngine()
    
    # Test case 1: Perfect lead (running ads, good reviews, hiring)
    print("\n--- Test Case 1: High-value lead ---")
    company_1 = {
        "name": "Glow Medspa Beverly Hills",
        "industry": "Medical Spa",
        "city": "Beverly Hills",
        "google_rating": 4.9,
        "google_review_count": 287,
        "running_meta_ads": True,
        "meta_ad_count": 8,
        "instagram_followers": 45000,
        "instagram_active": True,
        "technologies": ["Zenoti", "HubSpot", "Klaviyo"],
        "location_count": 2,
    }
    person_1 = {
        "first_name": "Sarah",
        "last_name": "Chen",
        "title": "Owner & Medical Director",
    }
    signals_1 = [
        {"type": "meta_ad", "detected_at": datetime.utcnow().isoformat()},
        {"type": "job_posting", "detected_at": datetime.utcnow().isoformat()},
    ]
    
    score_1 = engine.score(company_1, person_1, signals_1)
    print(f"Company: {company_1['name']}")
    print(f"Total Score: {score_1.total_score:.1f}")
    print(f"Tier: {score_1.tier.value}")
    print(f"Breakdown:")
    for key, value in score_1.breakdown.items():
        print(f"  - {key}: {value}")
    print(f"Reasons:")
    for reason in score_1.reasons:
        print(f"  - {reason}")
    
    # Test case 2: Medium lead (good clinic but no ad signal)
    print("\n--- Test Case 2: Medium-value lead ---")
    company_2 = {
        "name": "Miami Skin & Laser",
        "industry": "Aesthetic Clinic",
        "city": "Miami",
        "google_rating": 4.6,
        "google_review_count": 95,
        "running_meta_ads": False,
        "instagram_followers": 12000,
        "instagram_active": True,
    }
    person_2 = {
        "first_name": "Maria",
        "last_name": "Rodriguez",
        "title": "Practice Manager",
    }
    signals_2 = []
    
    score_2 = engine.score(company_2, person_2, signals_2)
    print(f"Company: {company_2['name']}")
    print(f"Total Score: {score_2.total_score:.1f}")
    print(f"Tier: {score_2.tier.value}")
    
    # Test case 3: Disqualified lead (low rating)
    print("\n--- Test Case 3: Disqualified lead ---")
    company_3 = {
        "name": "Budget Botox Clinic",
        "industry": "Medical Spa",
        "city": "Some City",
        "google_rating": 2.8,
        "google_review_count": 15,
    }
    person_3 = {}
    signals_3 = []
    
    score_3 = engine.score(company_3, person_3, signals_3)
    print(f"Company: {company_3['name']}")
    print(f"Total Score: {score_3.total_score:.1f}")
    print(f"Tier: {score_3.tier.value}")
    print(f"Disqualified: {score_3.disqualified}")
    print(f"Reason: {score_3.disqualify_reason}")


def test_templates():
    """Test email template selection and personalization"""
    print("\n" + "=" * 60)
    print("TESTING EMAIL TEMPLATES")
    print("=" * 60)
    
    # Test sequence selection
    print("\n--- Sequence Selection ---")
    
    # Running ads → use running_ads sequence
    company_ads = {"running_meta_ads": True}
    signals_ads = []
    seq_1 = select_sequence(company_ads, signals_ads)
    print(f"Running ads → Sequence: {seq_1}")
    
    # Hiring → use hiring sequence
    company_hiring = {}
    signals_hiring = [{"type": "job_posting"}]
    seq_2 = select_sequence(company_hiring, signals_hiring)
    print(f"Hiring signal → Sequence: {seq_2}")
    
    # High reviews → use high_reviews sequence
    company_reviews = {"google_review_count": 150}
    signals_reviews = []
    seq_3 = select_sequence(company_reviews, signals_reviews)
    print(f"High reviews → Sequence: {seq_3}")
    
    # Default → general sequence
    company_default = {}
    signals_default = []
    seq_4 = select_sequence(company_default, signals_default)
    print(f"No specific signal → Sequence: {seq_4}")
    
    # Test personalization
    print("\n--- Template Personalization ---")
    
    sequence = get_sequence("running_ads")
    template = sequence[0]  # First email
    
    lead_data = {
        "first_name": "Sarah",
        "last_name": "Chen",
    }
    company_data = {
        "name": "Glow Medspa",
        "city": "Beverly Hills",
        "google_rating": 4.9,
        "google_review_count": 287,
    }
    sender_data = {
        "name": "Alex",
        "company": "Lead Agents Studio",
    }
    
    personalized = personalize_template(
        template,
        lead_data,
        company_data,
        sender_data,
    )
    
    print(f"\nTemplate: {template.name}")
    print(f"\nSubject: {personalized['subject']}")
    print(f"\nBody:\n{personalized['body'][:500]}...")


def test_config():
    """Test offer configuration"""
    print("\n" + "=" * 60)
    print("TESTING OFFER CONFIGURATION")
    print("=" * 60)
    
    config = LeadAgentsStudioConfig()
    
    print(f"\nOffer: {config.offer_name}")
    print(f"Setup Price: ${config.setup_price:,.0f}")
    print(f"Monthly Managed: ${config.monthly_managed:,.0f}")
    
    print(f"\nTarget Industries ({len(config.target_industries)}):")
    for ind in config.target_industries[:5]:
        print(f"  - {ind}")
    print("  ...")
    
    print(f"\nTarget US Metros ({len(config.target_metros_us)}):")
    for metro in config.target_metros_us[:5]:
        print(f"  - {metro}")
    print("  ...")
    
    print(f"\nTarget Roles ({len(config.target_roles)}):")
    for role in config.target_roles[:5]:
        print(f"  - {role}")
    
    print(f"\nPain Points:")
    for pain in config.pain_points[:3]:
        print(f"  - {pain}")


def main():
    """Run all tests"""
    print("\n" + "#" * 60)
    print("# LEAD AGENTS STUDIO - ACQUISITION TEST")
    print("#" * 60)
    
    test_config()
    test_scoring()
    test_templates()
    
    print("\n" + "=" * 60)
    print("ALL TESTS COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()
