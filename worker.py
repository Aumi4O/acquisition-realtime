#!/usr/bin/env python3
"""
Lead Agents Studio - Background Worker
Handles async tasks and scheduled jobs

For Render.com Worker service
"""
import os
import time
import json
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

# Import pipeline
from pipeline import run_pipeline

# ============== CONFIG ==============

# Timezone for scheduling (PST for US West Coast)
TIMEZONE = os.getenv("TIMEZONE", "America/Los_Angeles")


# ============== SCHEDULER ==============

def main():
    """Start the worker with scheduled jobs"""
    
    print(f"\n{'='*60}")
    print(f"LEAD AGENTS STUDIO - WORKER")
    print(f"Starting at: {datetime.utcnow().isoformat()}")
    print(f"Timezone: {TIMEZONE}")
    print(f"{'='*60}\n")
    
    scheduler = BlockingScheduler(timezone=TIMEZONE)
    
    # Schedule pipeline runs at optimal B2B times
    
    # Morning: 9 AM (people checking email)
    scheduler.add_job(
        run_pipeline,
        CronTrigger(hour=9, minute=0),
        id="pipeline_morning",
        name="Morning Pipeline",
    )
    
    # Late morning: 11 AM
    scheduler.add_job(
        run_pipeline,
        CronTrigger(hour=11, minute=0),
        id="pipeline_late_morning",
        name="Late Morning Pipeline",
    )
    
    # After lunch: 2 PM
    scheduler.add_job(
        run_pipeline,
        CronTrigger(hour=14, minute=0),
        id="pipeline_afternoon",
        name="Afternoon Pipeline",
    )
    
    # Late afternoon: 4 PM
    scheduler.add_job(
        run_pipeline,
        CronTrigger(hour=16, minute=0),
        id="pipeline_late_afternoon",
        name="Late Afternoon Pipeline",
    )
    
    print("📅 Scheduled jobs:")
    for job in scheduler.get_jobs():
        print(f"   - {job.name}: {job.trigger}")
    
    print("\n⏳ Worker running... Press Ctrl+C to stop\n")
    
    # Run pipeline immediately on start (optional)
    # run_pipeline()
    
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("\n👋 Worker stopped")


if __name__ == "__main__":
    main()
