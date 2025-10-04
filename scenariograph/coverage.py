"""Coverage computation and policy validation."""

from typing import Dict, Set, List, Any, Tuple
from collections import defaultdict
import networkx as nx
from networkx import DiGraph

from .models import ODDConfig, TestsConfig, RiskLevel
from .odd import in_odd, check_test_odd_compatibility


def compute_required_nodes(G: DiGraph, odd: ODDConfig, risk_threshold: str = 'medium') -> Set[str]:
    """Compute which nodes are required based on ODD and risk threshold.
    
    Args:
        G: Taxonomy graph
        odd: ODD configuration
        risk_threshold: Minimum risk level to include ('low', 'medium', 'high')
        
    Returns:
        Set of required node IDs
    """
    risk_levels = {'low': 1, 'medium': 2, 'high': 3}
    min_risk = risk_levels.get(risk_threshold, 2)
    
    required = set()
    
    for node_id in G.nodes():
        node_attrs = G.nodes[node_id]
        
        # Check if node is in ODD
        if not in_odd(node_attrs, odd):
            continue
        
        # Check if node meets risk threshold
        node_risk = node_attrs.get('risk', 'low')
        if risk_levels.get(node_risk, 1) >= min_risk:
            required.add(node_id)
    
    return required


def map_tests_to_nodes(G: DiGraph, tests: TestsConfig) -> Dict[str, Set[str]]:
    """Map test cases to the scenario nodes they cover.
    
    Args:
        G: Taxonomy graph
        tests: Tests configuration
        
    Returns:
        Dictionary mapping node_id to set of test_ids that cover it
    """
    node_to_tests = defaultdict(set)
    
    for test in tests.tests:
        for scenario_id in test.scenarios:
            # Ensure scenario exists
            if scenario_id not in G:
                continue
            
            node_to_tests[scenario_id].add(test.id)
    
    return dict(node_to_tests)


def propagate_coverage_upwards(G: DiGraph, covered_by: Dict[str, Set[str]]) -> Dict[str, Set[str]]:
    """Propagate coverage from children to ancestors.
    
    When a child node is covered, all its ancestors are also considered covered.
    
    Args:
        G: Taxonomy graph
        covered_by: Initial coverage mapping (node_id -> set of test_ids)
        
    Returns:
        Updated coverage mapping with propagated coverage
    """
    # Create a copy to avoid modifying the input
    result = {node_id: tests.copy() for node_id, tests in covered_by.items()}
    
    # For each covered node, propagate to all ancestors
    for node_id, test_ids in covered_by.items():
        if not test_ids:  # Skip if not covered
            continue
        
        # Get all ancestors
        ancestors = nx.ancestors(G, node_id)
        
        # Add coverage to all ancestors
        for ancestor in ancestors:
            result.setdefault(ancestor, set()).update(test_ids)
    
    return result


def apply_policies(covered_by: Dict[str, Set[str]], 
                  tests: TestsConfig,
                  G: DiGraph,
                  min_tests_per_high_risk: int = 1,
                  require_variations: str = None) -> Dict[str, List[Dict[str, Any]]]:
    """Apply coverage policies and return violations.
    
    Args:
        covered_by: Coverage mapping (node_id -> set of test_ids)
        tests: Tests configuration
        G: Taxonomy graph
        min_tests_per_high_risk: Minimum number of tests required for high-risk nodes
        require_variations: Variation requirements (e.g., "time_of_day=day,night")
        
    Returns:
        Dictionary mapping policy names to lists of violations
    """
    violations = defaultdict(list)
    
    # Policy 1: Minimum tests per high-risk node
    for node_id, test_ids in covered_by.items():
        node_attrs = G.nodes[node_id]
        if node_attrs.get('risk') == 'high':
            if len(test_ids) < min_tests_per_high_risk:
                violations['min_tests_per_high_risk'].append({
                    'node_id': node_id,
                    'required': min_tests_per_high_risk,
                    'actual': len(test_ids),
                    'test_ids': list(test_ids)
                })
    
    # Policy 2: Variation requirements
    if require_variations:
        # Parse variation requirements
        # Format: "time_of_day=day,night;weather=clear,rain"
        variation_reqs = {}
        for req in require_variations.split(';'):
            if '=' in req:
                key, values = req.split('=', 1)
                variation_reqs[key.strip()] = [v.strip() for v in values.split(',')]
        
        # Check variation coverage for each node
        for node_id, test_ids in covered_by.items():
            if not test_ids:
                continue
            
            # Get all tests covering this node
            covering_tests = [test for test in tests.tests if test.id in test_ids]
            
            # Check each variation requirement
            for var_key, required_values in variation_reqs.items():
                actual_values = set()
                for test in covering_tests:
                    if hasattr(test.env, var_key):
                        actual_values.add(getattr(test.env, var_key))
                
                missing_values = set(required_values) - actual_values
                if missing_values:
                    violations['require_variations'].append({
                        'node_id': node_id,
                        'variation_key': var_key,
                        'required': required_values,
                        'actual': list(actual_values),
                        'missing': list(missing_values)
                    })
    
    return dict(violations)


def compute_coverage(G: DiGraph, 
                    odd: ODDConfig, 
                    tests: TestsConfig,
                    risk_threshold: str = 'medium',
                    min_tests_per_high_risk: int = 1,
                    require_variations: str = None) -> Tuple[Set[str], Set[str], Set[str], Dict[str, Set[str]], Dict[str, List[Dict[str, Any]]]]:
    """Compute complete coverage analysis.
    
    Args:
        G: Taxonomy graph
        odd: ODD configuration
        tests: Tests configuration
        risk_threshold: Minimum risk level to include
        min_tests_per_high_risk: Minimum tests per high-risk node
        require_variations: Variation requirements
        
    Returns:
        Tuple of (required_nodes, covered_nodes, missing_nodes, covered_by_map, policy_violations)
    """
    # Get required nodes
    required_nodes = compute_required_nodes(G, odd, risk_threshold)
    
    # Map tests to nodes
    covered_by = map_tests_to_nodes(G, tests)
    
    # Propagate coverage upwards
    covered_by = propagate_coverage_upwards(G, covered_by)
    
    # Get covered nodes
    covered_nodes = {node_id for node_id, test_ids in covered_by.items() if test_ids}
    
    # Get missing nodes (only from required nodes)
    missing_nodes = required_nodes - covered_nodes
    
    # Apply policies
    policy_violations = apply_policies(covered_by, tests, G, min_tests_per_high_risk, require_variations)
    
    return required_nodes, covered_nodes, missing_nodes, covered_by, policy_violations


def get_coverage_summary(required_nodes: Set[str], 
                        covered_nodes: Set[str], 
                        missing_nodes: Set[str],
                        G: DiGraph) -> Dict[str, Any]:
    """Get coverage summary statistics.
    
    Args:
        required_nodes: Set of required node IDs
        covered_nodes: Set of covered node IDs
        missing_nodes: Set of missing node IDs
        G: Taxonomy graph
        
    Returns:
        Dictionary with coverage summary
    """
    total_nodes = len(G.nodes())
    
    # Count by risk level
    risk_counts = {'low': 0, 'medium': 0, 'high': 0}
    for node_id in G.nodes():
        risk = G.nodes[node_id].get('risk', 'low')
        risk_counts[risk] += 1
    
    # Count required by risk level
    required_by_risk = {'low': 0, 'medium': 0, 'high': 0}
    for node_id in required_nodes:
        risk = G.nodes[node_id].get('risk', 'low')
        required_by_risk[risk] += 1
    
    # Count covered by risk level
    covered_by_risk = {'low': 0, 'medium': 0, 'high': 0}
    for node_id in covered_nodes:
        risk = G.nodes[node_id].get('risk', 'low')
        covered_by_risk[risk] += 1
    
    # Count missing by risk level
    missing_by_risk = {'low': 0, 'medium': 0, 'high': 0}
    for node_id in missing_nodes:
        risk = G.nodes[node_id].get('risk', 'low')
        missing_by_risk[risk] += 1
    
    # Calculate coverage percentages
    coverage_pct = (len(covered_nodes & required_nodes) / len(required_nodes) * 100) if required_nodes else 100
    high_risk_coverage_pct = (covered_by_risk['high'] / required_by_risk['high'] * 100) if required_by_risk['high'] else 100
    
    return {
        'total_nodes': total_nodes,
        'required_nodes': len(required_nodes),
        'covered_nodes': len(covered_nodes),
        'missing_nodes': len(missing_nodes),
        'coverage_percentage': round(coverage_pct, 1),
        'high_risk_coverage_percentage': round(high_risk_coverage_pct, 1),
        'risk_counts': risk_counts,
        'required_by_risk': required_by_risk,
        'covered_by_risk': covered_by_risk,
        'missing_by_risk': missing_by_risk,
    }
