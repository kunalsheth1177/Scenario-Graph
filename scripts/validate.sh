#!/usr/bin/env bash
set -euo pipefail

# ScenarioGraph validation script
# This script runs the coverage validation with example data

echo "🚗 Running ScenarioGraph validation..."

poetry run scenariograph validate \
    --taxonomy examples/taxonomy.yaml \
    --odd examples/odd.yaml \
    --tests examples/tests.yaml \
    --outdir reports \
    --risk-threshold medium \
    --min-tests-per-high-risk 1

echo "✅ Report written to ./reports"
echo "📊 View HTML report: open reports/report.html"
echo "🌐 Start dashboard: ./scripts/serve_dashboard.sh"
