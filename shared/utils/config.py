"""
Configuration management using Pydantic Settings
"""
from functools import lru_cache
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment"""
    
    # Environment
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=False, env="DEBUG")
    
    # Database
    database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/acquisition",
        env="DATABASE_URL"
    )
    database_pool_size: int = Field(default=10, env="DATABASE_POOL_SIZE")
    
    # Redis
    redis_url: str = Field(
        default="redis://localhost:6379",
        env="REDIS_URL"
    )
    
    # BrightData
    brightdata_api_key: str = Field(default="", env="BRIGHTDATA_API_KEY")
    brightdata_zone: str = Field(default="", env="BRIGHTDATA_ZONE")
    brightdata_webhook_secret: str = Field(default="", env="BRIGHTDATA_WEBHOOK_SECRET")
    
    # Enrichment APIs (optional - BrightData can do enrichment too)
    apollo_api_key: str = Field(default="", env="APOLLO_API_KEY")
    clearbit_api_key: str = Field(default="", env="CLEARBIT_API_KEY")
    serpapi_api_key: str = Field(default="", env="SERPAPI_API_KEY")
    
    # Mailgun (Primary email provider - handles sending + tracking)
    mailgun_api_key: str = Field(default="", env="MAILGUN_API_KEY")
    mailgun_domain: str = Field(default="", env="MAILGUN_DOMAIN")
    mailgun_region: str = Field(default="us", env="MAILGUN_REGION")  # "us" or "eu"
    mailgun_webhook_signing_key: str = Field(default="", env="MAILGUN_WEBHOOK_SIGNING_KEY")
    
    # Email settings
    email_from_address: str = Field(default="", env="EMAIL_FROM_ADDRESS")
    email_from_name: str = Field(default="Acquisition Agent", env="EMAIL_FROM_NAME")
    cold_email_domains: List[str] = Field(default=[], env="COLD_EMAIL_DOMAINS")
    
    # Legacy SMTP (fallback if Mailgun not configured)
    smtp_host: str = Field(default="", env="SMTP_HOST")
    smtp_port: int = Field(default=587, env="SMTP_PORT")
    smtp_user: str = Field(default="", env="SMTP_USER")
    smtp_password: str = Field(default="", env="SMTP_PASSWORD")
    
    # ClickFunnels
    clickfunnels_api_key: str = Field(default="", env="CLICKFUNNELS_API_KEY")
    clickfunnels_webhook_secret: str = Field(default="", env="CLICKFUNNELS_WEBHOOK_SECRET")
    
    # Twilio (for calls)
    twilio_account_sid: str = Field(default="", env="TWILIO_ACCOUNT_SID")
    twilio_auth_token: str = Field(default="", env="TWILIO_AUTH_TOKEN")
    twilio_phone_number: str = Field(default="", env="TWILIO_PHONE_NUMBER")
    
    # LLM
    openai_api_key: str = Field(default="", env="OPENAI_API_KEY")
    anthropic_api_key: str = Field(default="", env="ANTHROPIC_API_KEY")
    
    # Deliverability limits
    daily_email_limit_per_domain: int = Field(default=50, env="DAILY_EMAIL_LIMIT_PER_DOMAIN")
    hourly_email_limit_per_domain: int = Field(default=10, env="HOURLY_EMAIL_LIMIT_PER_DOMAIN")
    max_bounce_rate: float = Field(default=0.05, env="MAX_BOUNCE_RATE")
    max_complaint_rate: float = Field(default=0.001, env="MAX_COMPLAINT_RATE")
    
    # Scoring thresholds
    tier_1_threshold: float = Field(default=80.0, env="TIER_1_THRESHOLD")
    tier_2_threshold: float = Field(default=60.0, env="TIER_2_THRESHOLD")
    tier_3_threshold: float = Field(default=40.0, env="TIER_3_THRESHOLD")
    
    # Human review thresholds
    high_value_deal_threshold: float = Field(default=10000.0, env="HIGH_VALUE_DEAL_THRESHOLD")
    
    # API
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    api_secret_key: str = Field(default="change-me-in-production", env="API_SECRET_KEY")
    
    # Observability
    sentry_dsn: Optional[str] = Field(default=None, env="SENTRY_DSN")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
