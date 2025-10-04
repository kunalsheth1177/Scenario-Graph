"""Taxonomy graph construction and utilities using NetworkX."""

from typing import Dict, List, Set, Any
import networkx as nx
from networkx import DiGraph

from .models import TaxonomyConfig, TaxonomyNode


def build_graph(taxonomy: TaxonomyConfig) -> DiGraph:
    """Build a directed acyclic graph from taxonomy configuration.
    
    Args:
        taxonomy: Validated taxonomy configuration
        
    Returns:
        NetworkX DiGraph with nodes and edges
        
    Raises:
        ValueError: If cycles are detected in the graph
    """
    G = DiGraph()
    
    # Add all nodes with their attributes
    for node in taxonomy.nodes:
        G.add_node(
            node.id,
            risk=node.risk,
            likelihood=node.likelihood,
            tags=node.tags,
            attrs=node.attrs
        )
    
    # Add edges for parent-child relationships
    for node in taxonomy.nodes:
        if node.children:
            for child_id in node.children:
                G.add_edge(node.id, child_id)
    
    # Detect cycles
    try:
        cycles = list(nx.simple_cycles(G))
        if cycles:
            cycle_strs = [" -> ".join(cycle + [cycle[0]]) for cycle in cycles]
            raise ValueError(f"Cycles detected in taxonomy graph: {'; '.join(cycle_strs)}")
    except nx.NetworkXNoCycle:
        pass  # No cycles found, which is good
    
    return G


def ancestors(G: DiGraph, node_id: str) -> Set[str]:
    """Get all ancestor nodes (parents, grandparents, etc.) of a node.
    
    Args:
        G: The taxonomy graph
        node_id: ID of the target node
        
    Returns:
        Set of ancestor node IDs
    """
    if node_id not in G:
        raise ValueError(f"Node '{node_id}' not found in graph")
    
    return set(nx.ancestors(G, node_id))


def descendants(G: DiGraph, node_id: str) -> Set[str]:
    """Get all descendant nodes (children, grandchildren, etc.) of a node.
    
    Args:
        G: The taxonomy graph
        node_id: ID of the target node
        
    Returns:
        Set of descendant node IDs
    """
    if node_id not in G:
        raise ValueError(f"Node '{node_id}' not found in graph")
    
    return set(nx.descendants(G, node_id))


def node_attrs(G: DiGraph, node_id: str) -> Dict[str, Any]:
    """Get attributes of a specific node.
    
    Args:
        G: The taxonomy graph
        node_id: ID of the target node
        
    Returns:
        Dictionary of node attributes
    """
    if node_id not in G:
        raise ValueError(f"Node '{node_id}' not found in graph")
    
    return G.nodes[node_id]


def topological_order(G: DiGraph) -> List[str]:
    """Get nodes in topological order (parents before children).
    
    Args:
        G: The taxonomy graph
        
    Returns:
        List of node IDs in topological order
    """
    try:
        return list(nx.topological_sort(G))
    except nx.NetworkXError as e:
        raise ValueError(f"Graph is not a DAG: {e}")


def get_levels(G: DiGraph) -> Dict[int, List[str]]:
    """Get nodes organized by level (depth from roots).
    
    Args:
        G: The taxonomy graph
        
    Returns:
        Dictionary mapping level (int) to list of node IDs at that level
    """
    levels = {}
    
    # Find root nodes (nodes with no predecessors)
    roots = [n for n in G.nodes() if G.in_degree(n) == 0]
    
    if not roots:
        # If no roots, start from all nodes
        roots = list(G.nodes())
    
    # BFS to assign levels
    visited = set()
    queue = [(root, 0) for root in roots]
    
    while queue:
        node, level = queue.pop(0)
        if node in visited:
            continue
            
        visited.add(node)
        levels.setdefault(level, []).append(node)
        
        # Add children to next level
        for child in G.successors(node):
            if child not in visited:
                queue.append((child, level + 1))
    
    return levels


def ensure_exists(G: DiGraph, node_id: str) -> None:
    """Ensure a node exists in the graph, raise error if not.
    
    Args:
        G: The taxonomy graph
        node_id: ID of the node to check
        
    Raises:
        ValueError: If node doesn't exist
    """
    if node_id not in G:
        available = sorted(G.nodes())
        raise ValueError(f"Node '{node_id}' not found. Available nodes: {available}")
