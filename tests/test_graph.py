"""Tests for taxonomy graph functionality."""

import pytest
import networkx as nx
from networkx import DiGraph

from scenariograph.taxonomy import build_graph, ancestors, descendants, node_attrs, topological_order, get_levels
from scenariograph.models import TaxonomyConfig, TaxonomyNode


class TestTaxonomyGraph:
    """Test cases for taxonomy graph functionality."""
    
    def test_build_simple_graph(self):
        """Test building a simple two-node graph."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(id="parent", children=["child"]),
            TaxonomyNode(id="child")
        ])
        
        graph = build_graph(taxonomy)
        
        assert isinstance(graph, DiGraph)
        assert graph.number_of_nodes() == 2
        assert graph.number_of_edges() == 1
        assert graph.has_edge("parent", "child")
    
    def test_build_graph_with_attributes(self):
        """Test building graph with node attributes."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(
                id="test_node",
                risk="high",
                likelihood="common",
                tags=["urban", "test"],
                attrs={"speed_max": 30}
            )
        ])
        
        graph = build_graph(taxonomy)
        
        assert graph.nodes["test_node"]["risk"] == "high"
        assert graph.nodes["test_node"]["likelihood"] == "common"
        assert graph.nodes["test_node"]["tags"] == ["urban", "test"]
        assert graph.nodes["test_node"]["attrs"] == {"speed_max": 30}
    
    def test_build_graph_with_cycle_raises_error(self):
        """Test that building graph with cycle raises error."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(id="node1", children=["node2"]),
            TaxonomyNode(id="node2", children=["node1"])
        ])
        
        with pytest.raises(ValueError, match="Cycles detected"):
            build_graph(taxonomy)
    
    def test_build_complex_graph(self):
        """Test building a complex multi-level graph."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(id="root", children=["level1a", "level1b"]),
            TaxonomyNode(id="level1a", children=["level2a"]),
            TaxonomyNode(id="level1b", children=["level2b"]),
            TaxonomyNode(id="level2a"),
            TaxonomyNode(id="level2b")
        ])
        
        graph = build_graph(taxonomy)
        
        assert graph.number_of_nodes() == 5
        assert graph.number_of_edges() == 4
        assert graph.has_edge("root", "level1a")
        assert graph.has_edge("root", "level1b")
        assert graph.has_edge("level1a", "level2a")
        assert graph.has_edge("level1b", "level2b")
    
    def test_ancestors(self):
        """Test getting ancestors of a node."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(id="grandparent", children=["parent"]),
            TaxonomyNode(id="parent", children=["child"]),
            TaxonomyNode(id="child")
        ])
        
        graph = build_graph(taxonomy)
        
        # Test ancestors
        assert ancestors(graph, "child") == {"parent", "grandparent"}
        assert ancestors(graph, "parent") == {"grandparent"}
        assert ancestors(graph, "grandparent") == set()
    
    def test_descendants(self):
        """Test getting descendants of a node."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(id="grandparent", children=["parent"]),
            TaxonomyNode(id="parent", children=["child"]),
            TaxonomyNode(id="child")
        ])
        
        graph = build_graph(taxonomy)
        
        # Test descendants
        assert descendants(graph, "grandparent") == {"parent", "child"}
        assert descendants(graph, "parent") == {"child"}
        assert descendants(graph, "child") == set()
    
    def test_node_attrs(self):
        """Test getting node attributes."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(
                id="test_node",
                risk="medium",
                likelihood="occasional",
                tags=["test"],
                attrs={"custom": "value"}
            )
        ])
        
        graph = build_graph(taxonomy)
        attrs = node_attrs(graph, "test_node")
        
        assert attrs["risk"] == "medium"
        assert attrs["likelihood"] == "occasional"
        assert attrs["tags"] == ["test"]
        assert attrs["attrs"] == {"custom": "value"}
    
    def test_node_attrs_nonexistent_raises_error(self):
        """Test that getting attributes of nonexistent node raises error."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(id="existing_node")
        ])
        
        graph = build_graph(taxonomy)
        
        with pytest.raises(ValueError, match="Node 'nonexistent' not found"):
            node_attrs(graph, "nonexistent")
    
    def test_topological_order(self):
        """Test getting topological order."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(id="root", children=["child1", "child2"]),
            TaxonomyNode(id="child1", children=["grandchild"]),
            TaxonomyNode(id="child2"),
            TaxonomyNode(id="grandchild")
        ])
        
        graph = build_graph(taxonomy)
        order = topological_order(graph)
        
        # Root should come before children
        assert order.index("root") < order.index("child1")
        assert order.index("root") < order.index("child2")
        # Child should come before grandchild
        assert order.index("child1") < order.index("grandchild")
    
    def test_get_levels(self):
        """Test getting nodes organized by level."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(id="root", children=["level1a", "level1b"]),
            TaxonomyNode(id="level1a", children=["level2a"]),
            TaxonomyNode(id="level1b", children=["level2b"]),
            TaxonomyNode(id="level2a"),
            TaxonomyNode(id="level2b")
        ])
        
        graph = build_graph(taxonomy)
        levels = get_levels(graph)
        
        # Should have 3 levels
        assert len(levels) == 3
        
        # Level 0 should have root
        assert "root" in levels[0]
        
        # Level 1 should have level1a and level1b
        assert "level1a" in levels[1]
        assert "level1b" in levels[1]
        
        # Level 2 should have level2a and level2b
        assert "level2a" in levels[2]
        assert "level2b" in levels[2]
    
    def test_multi_parent_node(self):
        """Test graph with node having multiple parents."""
        taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(id="parent1", children=["child"]),
            TaxonomyNode(id="parent2", children=["child"]),
            TaxonomyNode(id="child")
        ])
        
        graph = build_graph(taxonomy)
        
        assert graph.number_of_nodes() == 3
        assert graph.number_of_edges() == 2
        assert graph.has_edge("parent1", "child")
        assert graph.has_edge("parent2", "child")
        
        # Child should have both parents as ancestors
        assert ancestors(graph, "child") == {"parent1", "parent2"}
    
    def test_empty_graph(self):
        """Test building empty graph."""
        taxonomy = TaxonomyConfig(nodes=[])
        
        graph = build_graph(taxonomy)
        
        assert graph.number_of_nodes() == 0
        assert graph.number_of_edges() == 0
