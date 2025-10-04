"""Streamlit dashboard for ScenarioGraph coverage analysis."""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Set

import streamlit as st
import pandas as pd

# Add the parent directory to the path so we can import scenariograph modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from scenariograph.models import CoverageReport


def load_report(report_path: Path) -> Dict[str, Any]:
    """Load the JSON report."""
    with open(report_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def main():
    """Main Streamlit app."""
    st.set_page_config(
        page_title="ScenarioGraph Dashboard",
        page_icon="🚗",
        layout="wide"
    )
    
    # Parse command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == '--report':
        report_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("reports/report.json")
    else:
        report_path = Path("reports/report.json")
    
    # Check if report exists
    if not report_path.exists():
        st.error(f"Report file not found: {report_path}")
        st.info("Please run `scenariograph validate` first to generate a report.")
        return
    
    # Load report
    try:
        report = load_report(report_path)
    except Exception as e:
        st.error(f"Failed to load report: {e}")
        return
    
    # Header
    st.title("🚗 ScenarioGraph Dashboard")
    st.markdown("**Autonomous Driving Scenario Coverage Analysis**")
    
    # Sidebar filters
    st.sidebar.header("Filters")
    
    # Risk filter
    risk_options = ["All"] + ["high", "medium", "low"]
    selected_risks = st.sidebar.multiselect(
        "Risk Level",
        risk_options,
        default=["All"]
    )
    
    # Likelihood filter
    likelihood_options = ["All"] + ["common", "occasional", "rare"]
    selected_likelihoods = st.sidebar.multiselect(
        "Likelihood",
        likelihood_options,
        default=["All"]
    )
    
    # Tags filter
    all_tags = set()
    for node in report["nodes"]:
        all_tags.update(node["tags"])
    tag_options = ["All"] + sorted(all_tags)
    selected_tags = st.sidebar.multiselect(
        "Tags",
        tag_options,
        default=["All"]
    )
    
    # Coverage filters
    coverage_filter = st.sidebar.selectbox(
        "Coverage Status",
        ["All", "Covered Only", "Missing Only", "Required Only"]
    )
    
    # Search
    search_term = st.sidebar.text_input("Search", placeholder="Search by ID or tags...")
    
    # Main content
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Nodes",
            report["counts"]["total_nodes"]
        )
    
    with col2:
        st.metric(
            "Required Nodes",
            report["counts"]["required_nodes"]
        )
    
    with col3:
        st.metric(
            "Covered Nodes",
            report["counts"]["covered_nodes"]
        )
    
    with col4:
        st.metric(
            "Coverage %",
            f"{report['counts']['coverage_percentage']:.1f}%"
        )
    
    # High-risk coverage
    st.metric(
        "High-Risk Coverage",
        f"{report['counts']['high_risk_coverage_percentage']:.1f}%"
    )
    
    # Filter nodes
    filtered_nodes = []
    for node in report["nodes"]:
        # Risk filter
        if "All" not in selected_risks and node["risk"] not in selected_risks:
            continue
        
        # Likelihood filter
        if "All" not in selected_likelihoods and node["likelihood"] not in selected_likelihoods:
            continue
        
        # Tags filter
        if "All" not in selected_tags and not any(tag in selected_tags for tag in node["tags"]):
            continue
        
        # Coverage filter
        if coverage_filter == "Covered Only" and not node["covered"]:
            continue
        elif coverage_filter == "Missing Only" and not (node["required"] and not node["covered"]):
            continue
        elif coverage_filter == "Required Only" and not node["required"]:
            continue
        
        # Search filter
        if search_term:
            search_lower = search_term.lower()
            if not (search_lower in node["id"].lower() or 
                   any(search_lower in tag.lower() for tag in node["tags"])):
                continue
        
        filtered_nodes.append(node)
    
    # Create DataFrame
    df_data = []
    for node in filtered_nodes:
        df_data.append({
            "ID": node["id"],
            "Risk": node["risk"],
            "Likelihood": node["likelihood"],
            "Tags": ", ".join(node["tags"]),
            "Required": "Yes" if node["required"] else "No",
            "Covered": "Yes" if node["covered"] else "No",
            "Covered By": ", ".join(node["covered_by"]) if node["covered_by"] else "-"
        })
    
    df = pd.DataFrame(df_data)
    
    # Display table
    if not df.empty:
        st.subheader(f"Scenario Nodes ({len(df)} shown)")
        
        # Add styling
        def highlight_missing(row):
            if row["Required"] == "Yes" and row["Covered"] == "No":
                return ['background-color: #ffebee'] * len(row)
            elif row["Covered"] == "Yes":
                return ['background-color: #e8f5e8'] * len(row)
            else:
                return [''] * len(row)
        
        styled_df = df.style.apply(highlight_missing, axis=1)
        st.dataframe(styled_df, use_container_width=True)
    else:
        st.info("No nodes match the current filters.")
    
    # Policy violations
    if report["policy_violations"]:
        st.subheader("Policy Violations")
        for policy, violations in report["policy_violations"].items():
            with st.expander(f"{policy} ({len(violations)} violations)"):
                for violation in violations:
                    st.write(f"**{violation.get('node_id', 'Unknown')}**: {violation}")
    
    # ODD Summary
    with st.expander("ODD Summary"):
        odd_summary = report["odd_summary"]
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Road Types:**", ", ".join(odd_summary["road_types"]))
            st.write("**Speed Limit Max:**", odd_summary["speed_limit_max"])
        
        with col2:
            st.write("**Times of Day:**", ", ".join(odd_summary["times_of_day"]))
            st.write("**Weather:**", ", ".join(odd_summary["weather_conditions"]))
            st.write("**Actors:**", ", ".join(odd_summary["actors"]))
    
    # Footer
    st.markdown("---")
    st.markdown(f"*Generated on {report['metadata']['timestamp']}*")


if __name__ == "__main__":
    main()
