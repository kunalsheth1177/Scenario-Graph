"""Report generation utilities for JSON and HTML output."""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Set, List

import orjson
from jinja2 import Template

from .models import ODDConfig
from .odd import get_odd_summary
from .coverage import get_coverage_summary


def write_json_report(out_dir: Path, 
                     required_nodes: Set[str],
                     covered_nodes: Set[str], 
                     missing_nodes: Set[str],
                     covered_by: Dict[str, Set[str]],
                     policy_violations: Dict[str, List[Dict[str, Any]]],
                     G,
                     odd: ODDConfig,
                     file_hashes: Dict[str, str]) -> None:
    """Write JSON coverage report.
    
    Args:
        out_dir: Output directory
        required_nodes: Set of required node IDs
        covered_nodes: Set of covered node IDs
        missing_nodes: Set of missing node IDs
        covered_by: Coverage mapping
        policy_violations: Policy violations
        G: Taxonomy graph
        odd: ODD configuration
        file_hashes: File hashes for metadata
    """
    out_dir.mkdir(exist_ok=True)
    
    # Get coverage summary
    summary = get_coverage_summary(required_nodes, covered_nodes, missing_nodes, G)
    
    # Build node records
    nodes = []
    for node_id in G.nodes():
        node_attrs = G.nodes[node_id]
        covered_by_tests = list(covered_by.get(node_id, set()))
        
        nodes.append({
            'id': node_id,
            'risk': node_attrs.get('risk', 'low'),
            'likelihood': node_attrs.get('likelihood', 'rare'),
            'tags': node_attrs.get('tags', []),
            'attrs': node_attrs.get('attrs', {}),
            'in_odd': node_id in required_nodes,
            'required': node_id in required_nodes,
            'covered': node_id in covered_nodes,
            'covered_by': covered_by_tests
        })
    
    # Build report payload
    report = {
        'metadata': {
            'timestamp': datetime.now().isoformat(),
            'version': '0.1.0',
            'file_hashes': file_hashes
        },
        'odd_summary': get_odd_summary(odd),
        'counts': summary,
        'nodes': nodes,
        'policy_violations': policy_violations
    }
    
    # Write JSON report
    json_path = out_dir / 'report.json'
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"JSON report written to {json_path}")


def write_html_report(out_dir: Path, 
                     required_nodes: Set[str],
                     covered_nodes: Set[str], 
                     missing_nodes: Set[str],
                     covered_by: Dict[str, Set[str]],
                     policy_violations: Dict[str, List[Dict[str, Any]]],
                     G,
                     odd: ODDConfig,
                     file_hashes: Dict[str, str]) -> None:
    """Write HTML coverage report.
    
    Args:
        out_dir: Output directory
        required_nodes: Set of required node IDs
        covered_nodes: Set of covered node IDs
        missing_nodes: Set of missing node IDs
        covered_by: Coverage mapping
        policy_violations: Policy violations
        G: Taxonomy graph
        odd: ODD configuration
        file_hashes: File hashes for metadata
    """
    out_dir.mkdir(exist_ok=True)
    
    # Get coverage summary
    summary = get_coverage_summary(required_nodes, covered_nodes, missing_nodes, G)
    
    # Build node records
    nodes = []
    for node_id in G.nodes():
        node_attrs = G.nodes[node_id]
        covered_by_tests = list(covered_by.get(node_id, set()))
        
        nodes.append({
            'id': node_id,
            'risk': node_attrs.get('risk', 'low'),
            'likelihood': node_attrs.get('likelihood', 'rare'),
            'tags': node_attrs.get('tags', []),
            'attrs': node_attrs.get('attrs', {}),
            'in_odd': node_id in required_nodes,
            'required': node_id in required_nodes,
            'covered': node_id in covered_nodes,
            'covered_by': covered_by_tests
        })
    
    # HTML template
    html_template = Template('''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ScenarioGraph Coverage Report</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            overflow: hidden;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        .header h1 {
            margin: 0;
            font-size: 2.5em;
            font-weight: 300;
        }
        .header p {
            margin: 10px 0 0 0;
            opacity: 0.9;
        }
        .summary {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            padding: 30px;
            background: #f8f9fa;
        }
        .summary-card {
            background: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .summary-card h3 {
            margin: 0 0 10px 0;
            color: #666;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        .summary-card .number {
            font-size: 2.5em;
            font-weight: bold;
            margin: 0;
        }
        .summary-card .percentage {
            font-size: 1.2em;
            color: #28a745;
            margin: 5px 0 0 0;
        }
        .badge {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 0.8em;
            font-weight: bold;
            text-transform: uppercase;
        }
        .badge.high { background: #dc3545; color: white; }
        .badge.medium { background: #ffc107; color: #212529; }
        .badge.low { background: #28a745; color: white; }
        .badge.rare { background: #6c757d; color: white; }
        .badge.occasional { background: #17a2b8; color: white; }
        .badge.common { background: #007bff; color: white; }
        .controls {
            padding: 20px 30px;
            background: #f8f9fa;
            border-bottom: 1px solid #dee2e6;
        }
        .controls input, .controls select {
            margin-right: 15px;
            padding: 8px 12px;
            border: 1px solid #ced4da;
            border-radius: 4px;
        }
        .table-container {
            padding: 30px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #dee2e6;
        }
        th {
            background: #f8f9fa;
            font-weight: 600;
            cursor: pointer;
            user-select: none;
        }
        th:hover {
            background: #e9ecef;
        }
        tr:hover {
            background: #f8f9fa;
        }
        .missing {
            background: #fff5f5 !important;
        }
        .covered {
            background: #f0fff4 !important;
        }
        .test-chips {
            display: flex;
            flex-wrap: wrap;
            gap: 4px;
        }
        .test-chip {
            background: #e9ecef;
            color: #495057;
            padding: 2px 6px;
            border-radius: 10px;
            font-size: 0.8em;
        }
        .tags {
            display: flex;
            flex-wrap: wrap;
            gap: 4px;
        }
        .tag {
            background: #e3f2fd;
            color: #1976d2;
            padding: 2px 6px;
            border-radius: 10px;
            font-size: 0.8em;
        }
        .footer {
            padding: 20px 30px;
            background: #f8f9fa;
            text-align: center;
            color: #666;
            border-top: 1px solid #dee2e6;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>ScenarioGraph Coverage Report</h1>
            <p>Generated on {{ timestamp }}</p>
        </div>
        
        <div class="summary">
            <div class="summary-card">
                <h3>Total Nodes</h3>
                <p class="number">{{ counts.total_nodes }}</p>
            </div>
            <div class="summary-card">
                <h3>Required Nodes</h3>
                <p class="number">{{ counts.required_nodes }}</p>
            </div>
            <div class="summary-card">
                <h3>Covered Nodes</h3>
                <p class="number">{{ counts.covered_nodes }}</p>
            </div>
            <div class="summary-card">
                <h3>Missing Nodes</h3>
                <p class="number">{{ counts.missing_nodes }}</p>
            </div>
            <div class="summary-card">
                <h3>Coverage</h3>
                <p class="number">{{ counts.coverage_percentage }}%</p>
            </div>
            <div class="summary-card">
                <h3>High-Risk Coverage</h3>
                <p class="number">{{ counts.high_risk_coverage_percentage }}%</p>
            </div>
        </div>
        
        <div class="controls">
            <input type="text" id="search" placeholder="Search nodes..." style="width: 300px;">
            <select id="riskFilter">
                <option value="">All Risk Levels</option>
                <option value="high">High Risk</option>
                <option value="medium">Medium Risk</option>
                <option value="low">Low Risk</option>
            </select>
            <select id="likelihoodFilter">
                <option value="">All Likelihoods</option>
                <option value="common">Common</option>
                <option value="occasional">Occasional</option>
                <option value="rare">Rare</option>
            </select>
            <select id="coverageFilter">
                <option value="">All Coverage</option>
                <option value="covered">Covered Only</option>
                <option value="missing">Missing Only</option>
                <option value="required">Required Only</option>
            </select>
        </div>
        
        <div class="table-container">
            <table id="nodesTable">
                <thead>
                    <tr>
                        <th onclick="sortTable(0)">ID</th>
                        <th onclick="sortTable(1)">Risk</th>
                        <th onclick="sortTable(2)">Likelihood</th>
                        <th onclick="sortTable(3)">Tags</th>
                        <th onclick="sortTable(4)">Required</th>
                        <th onclick="sortTable(5)">Covered</th>
                        <th onclick="sortTable(6)">Covered By</th>
                    </tr>
                </thead>
                <tbody>
                    {% for node in nodes %}
                    <tr class="{% if node.missing %}missing{% elif node.covered %}covered{% endif %}">
                        <td><strong>{{ node.id }}</strong></td>
                        <td><span class="badge {{ node.risk }}">{{ node.risk }}</span></td>
                        <td><span class="badge {{ node.likelihood }}">{{ node.likelihood }}</span></td>
                        <td>
                            <div class="tags">
                                {% for tag in node.tags %}
                                <span class="tag">{{ tag }}</span>
                                {% endfor %}
                            </div>
                        </td>
                        <td>{{ 'Yes' if node.required else 'No' }}</td>
                        <td>{{ 'Yes' if node.covered else 'No' }}</td>
                        <td>
                            <div class="test-chips">
                                {% for test_id in node.covered_by %}
                                <span class="test-chip">{{ test_id }}</span>
                                {% endfor %}
                            </div>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        
        <div class="footer">
            <p>ScenarioGraph v0.1.0 | Generated on {{ timestamp }}</p>
        </div>
    </div>
    
    <script>
        // Search functionality
        document.getElementById('search').addEventListener('input', filterTable);
        document.getElementById('riskFilter').addEventListener('change', filterTable);
        document.getElementById('likelihoodFilter').addEventListener('change', filterTable);
        document.getElementById('coverageFilter').addEventListener('change', filterTable);
        
        function filterTable() {
            const search = document.getElementById('search').value.toLowerCase();
            const riskFilter = document.getElementById('riskFilter').value;
            const likelihoodFilter = document.getElementById('likelihoodFilter').value;
            const coverageFilter = document.getElementById('coverageFilter').value;
            
            const rows = document.querySelectorAll('#nodesTable tbody tr');
            
            rows.forEach(row => {
                const id = row.cells[0].textContent.toLowerCase();
                const risk = row.cells[1].textContent.toLowerCase();
                const likelihood = row.cells[2].textContent.toLowerCase();
                const required = row.cells[4].textContent;
                const covered = row.cells[5].textContent;
                
                let show = true;
                
                // Search filter
                if (search && !id.includes(search)) {
                    show = false;
                }
                
                // Risk filter
                if (riskFilter && risk !== riskFilter) {
                    show = false;
                }
                
                // Likelihood filter
                if (likelihoodFilter && likelihood !== likelihoodFilter) {
                    show = false;
                }
                
                // Coverage filter
                if (coverageFilter === 'covered' && covered !== 'Yes') {
                    show = false;
                } else if (coverageFilter === 'missing' && !(required === 'Yes' && covered === 'No')) {
                    show = false;
                } else if (coverageFilter === 'required' && required !== 'Yes') {
                    show = false;
                }
                
                row.style.display = show ? '' : 'none';
            });
        }
        
        // Sort functionality
        function sortTable(columnIndex) {
            const table = document.getElementById('nodesTable');
            const tbody = table.querySelector('tbody');
            const rows = Array.from(tbody.querySelectorAll('tr'));
            
            const isAscending = table.getAttribute('data-sort-direction') !== 'asc';
            table.setAttribute('data-sort-direction', isAscending ? 'asc' : 'desc');
            
            rows.sort((a, b) => {
                const aText = a.cells[columnIndex].textContent.trim();
                const bText = b.cells[columnIndex].textContent.trim();
                
                // Try to parse as numbers
                const aNum = parseFloat(aText);
                const bNum = parseFloat(bText);
                
                if (!isNaN(aNum) && !isNaN(bNum)) {
                    return isAscending ? aNum - bNum : bNum - aNum;
                }
                
                // Sort as strings
                return isAscending ? aText.localeCompare(bText) : bText.localeCompare(aText);
            });
            
            // Re-append sorted rows
            rows.forEach(row => tbody.appendChild(row));
        }
    </script>
</body>
</html>
    ''')
    
    # Render template
    html_content = html_template.render(
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        counts=summary,
        nodes=nodes
    )
    
    # Write HTML report
    html_path = out_dir / 'report.html'
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"HTML report written to {html_path}")
