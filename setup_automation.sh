#!/bin/bash
#
# Lead Agents Studio - Automation Setup
# Run this once to enable scheduled pipeline runs
#

echo "========================================"
echo "LEAD AGENTS STUDIO - SETUP"
echo "========================================"
echo ""

# Create data directory
echo "📁 Creating data directory..."
mkdir -p ~/Desktop/client/acquisition-agent/data

# Install Python dependencies
echo "📦 Installing dependencies..."
pip3 install requests --quiet

# Load the Launch Agent
echo "⏰ Loading Launch Agent..."
launchctl unload ~/Library/LaunchAgents/com.leadagentsstudio.pipeline.plist 2>/dev/null
launchctl load ~/Library/LaunchAgents/com.leadagentsstudio.pipeline.plist

echo ""
echo "========================================"
echo "✅ SETUP COMPLETE"
echo "========================================"
echo ""
echo "The pipeline will run automatically at:"
echo "  • 9:00 AM"
echo "  • 12:00 PM (noon)"  
echo "  • 3:00 PM"
echo "  • 6:00 PM"
echo ""
echo "Each run sends up to 20 emails."
echo ""
echo "Commands:"
echo ""
echo "  RUN NOW (manual batch from CSV):"
echo "  python3 ~/Desktop/client/acquisition-agent/scripts/scrape_and_send.py --csv sample_leads.csv"
echo ""
echo "  RUN NOW (auto-scrape):"
echo "  python3 ~/Desktop/client/acquisition-agent/scripts/scrape_and_send.py"
echo ""
echo "  VIEW LOGS:"
echo "  tail -f ~/Desktop/client/acquisition-agent/data/pipeline.log"
echo ""
echo "  STOP AUTOMATION:"
echo "  launchctl unload ~/Library/LaunchAgents/com.leadagentsstudio.pipeline.plist"
echo ""
echo "  RESTART AUTOMATION:"
echo "  launchctl load ~/Library/LaunchAgents/com.leadagentsstudio.pipeline.plist"
echo ""
