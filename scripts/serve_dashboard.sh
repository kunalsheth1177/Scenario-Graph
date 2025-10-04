#!/usr/bin/env bash
set -euo pipefail

# ScenarioGraph dashboard script
# This script starts the Streamlit dashboard

echo "🚗 Starting ScenarioGraph dashboard..."

# Check if report exists
if [ ! -f "reports/report.json" ]; then
    echo "❌ Report not found. Please run validation first:"
    echo "   ./scripts/validate.sh"
    exit 1
fi

echo "📊 Loading report: reports/report.json"
echo "🌐 Dashboard will open in your browser..."
echo "   Press Ctrl+C to stop the dashboard"

poetry run streamlit run scenariograph/dashboard_app.py -- --report reports/report.json
