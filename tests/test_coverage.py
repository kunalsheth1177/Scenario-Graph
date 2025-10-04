"""Tests for coverage computation functionality."""

import pytest
from networkx import DiGraph

from scenariograph.coverage import (
    compute_required_nodes, map_tests_to_nodes, propagate_coverage_upwards,
    apply_policies, compute_coverage, get_coverage_summary
)
from scenariograph.models import TaxonomyConfig, TaxonomyNode, ODDConfig, ODDDomain, TestsConfig, TestCase, TestEnvironment
from scenariograph.taxonomy import build_graph


class TestCoverageComputation:
    """Test cases for coverage computation functionality."""
    
    def setup_method(self):
        """Set up test data."""
        # Create test taxonomy
        self.taxonomy = TaxonomyConfig(nodes=[
            TaxonomyNode(id="parent", children=["child1", "child2"], risk="low"),
            TaxonomyNode(id="child1", children=["grandchild"], risk="high"),
            TaxonomyNode(id="child2", risk="medium"),
            TaxonomyNode(id="grandchild", risk="high")
        ])
        
        # Create test ODD
        self.odd = ODDConfig(domain=ODDDomain(
            road_type=["urban"],
            speed_limit_max=35,
            time_of_day=["day", "night"],
            weather=["clear", "rain"],
            actors=["cars", "pedestrians"]
        ))
        
        # Create test tests
        self.tests = TestsConfig(tests=[
            TestCase(
                id="TC_001",
                title="Test 1",
                scenarios=["child1"],
                env=TestEnvironment(
                    time_of_day="day",
                    weather="clear",
                    speed=30,
                    road_type="urban",
                    actors=["cars"]
                )
            ),
            TestCase(
                id="TC_002",
                title="Test 2",
                scenarios=["child2"],
                env=TestEnvironment(
                    time_of_day="night",
                    weather="rain",
                    speed=25,
                    road_type="urban",
                    actors=["cars", "pedestrians"]
                )
            )
        ])
        
        # Build graph
        self.graph = build_graph(self.taxonomy)
    
    def test_compute_required_nodes_medium_threshold(self):
        """Test computing required nodes with medium risk threshold."""
        required = compute_required_nodes(self.graph, self.odd, "medium")
        
        # Should include medium and high risk nodes
        assert "child1" in required
        assert "child2" in required
        assert "grandchild" in required
        assert "parent" not in required  # Low risk
    
    def test_compute_required_nodes_high_threshold(self):
        """Test computing required nodes with high risk threshold."""
        required = compute_required_nodes(self.graph, self.odd, "high")
        
        # Should include only high risk nodes
        assert "child1" in required
        assert "grandchild" in required
        assert "child2" not in required  # Medium risk
        assert "parent" not in required  # Low risk
    
    def test_map_tests_to_nodes(self):
        """Test mapping tests to nodes."""
        covered_by = map_tests_to_nodes(self.graph, self.tests)
        
        assert "child1" in covered_by
        assert "child2" in covered_by
        assert covered_by["child1"] == {"TC_001"}
        assert covered_by["child2"] == {"TC_002"}
        assert "parent" not in covered_by
        assert "grandchild" not in covered_by
    
    def test_propagate_coverage_upwards(self):
        """Test propagating coverage from children to ancestors."""
        initial_coverage = {
            "child1": {"TC_001"},
            "child2": {"TC_002"}
        }
        
        propagated = propagate_coverage_upwards(self.graph, initial_coverage)
        
        # Child1 should still be covered by TC_001
        assert "TC_001" in propagated["child1"]
        
        # Parent should be covered by both tests (ancestor of both children)
        assert "TC_001" in propagated["parent"]
        assert "TC_002" in propagated["parent"]
        
        # Grandchild should NOT be covered (coverage only propagates upwards, not downwards)
        # This is the correct behavior - covering a parent doesn't automatically cover children
        assert "grandchild" not in propagated
    
    def test_apply_policies_min_tests_per_high_risk(self):
        """Test applying minimum tests per high-risk node policy."""
        covered_by = {
            "child1": {"TC_001"},  # High risk, 1 test
            "grandchild": {"TC_001"},  # High risk, 1 test
            "child2": {"TC_002"}  # Medium risk, 1 test
        }
        
        violations = apply_policies(
            covered_by, self.tests, self.graph, 
            min_tests_per_high_risk=2
        )
        
        # Should have violations for high-risk nodes with < 2 tests
        assert "min_tests_per_high_risk" in violations
        assert len(violations["min_tests_per_high_risk"]) == 2  # child1 and grandchild
        
        # Check violation details
        violation_nodes = [v["node_id"] for v in violations["min_tests_per_high_risk"]]
        assert "child1" in violation_nodes
        assert "grandchild" in violation_nodes
    
    def test_apply_policies_require_variations(self):
        """Test applying variation requirements policy."""
        # Create tests with different time_of_day values
        tests_with_variations = TestsConfig(tests=[
            TestCase(
                id="TC_001",
                title="Day test",
                scenarios=["child1"],
                env=TestEnvironment(
                    time_of_day="day",
                    weather="clear",
                    speed=30,
                    road_type="urban",
                    actors=["cars"]
                )
            ),
            TestCase(
                id="TC_002",
                title="Night test",
                scenarios=["child1"],
                env=TestEnvironment(
                    time_of_day="night",
                    weather="clear",
                    speed=30,
                    road_type="urban",
                    actors=["cars"]
                )
            )
        ])
        
        covered_by = {
            "child1": {"TC_001", "TC_002"}
        }
        
        violations = apply_policies(
            covered_by, tests_with_variations, self.graph,
            require_variations="time_of_day=day,night"
        )
        
        # Should have no violations since child1 has both day and night tests
        assert "require_variations" not in violations or len(violations["require_variations"]) == 0
    
    def test_compute_coverage_complete(self):
        """Test complete coverage computation."""
        required, covered, missing, covered_by, violations = compute_coverage(
            self.graph, self.odd, self.tests, "medium"
        )
        
        # Check required nodes (medium+ risk)
        assert "child1" in required
        assert "child2" in required
        assert "grandchild" in required
        assert "parent" not in required
        
        # Check covered nodes (should include parent due to propagation)
        assert "child1" in covered
        assert "child2" in covered
        assert "parent" in covered  # Covered by propagation
        # grandchild should NOT be covered since coverage only propagates upwards
        assert "grandchild" not in covered
        
        # Check missing nodes - grandchild should be missing
        assert "grandchild" in missing
    
    def test_get_coverage_summary(self):
        """Test getting coverage summary statistics."""
        required = {"child1", "child2", "grandchild"}
        covered = {"child1", "child2", "parent"}  # grandchild not covered
        missing = {"grandchild"}
        
        summary = get_coverage_summary(required, covered, missing, self.graph)
        
        assert summary["total_nodes"] == 4
        assert summary["required_nodes"] == 3
        assert summary["covered_nodes"] == 3  # Only required nodes that are covered
        assert summary["missing_nodes"] == 1
        # Coverage percentage should be 66.7% since 2 out of 3 required nodes are covered
        assert summary["coverage_percentage"] == 66.7
        assert summary["high_risk_coverage_percentage"] == 50.0  # 1 out of 2 high-risk nodes covered
        
        # Check risk breakdowns
        assert summary["risk_counts"]["high"] == 2
        assert summary["risk_counts"]["medium"] == 1
        assert summary["risk_counts"]["low"] == 1
    
    def test_coverage_with_missing_nodes(self):
        """Test coverage computation when some required nodes are missing."""
        # Create tests that don't cover all required nodes
        limited_tests = TestsConfig(tests=[
            TestCase(
                id="TC_001",
                title="Test 1",
                scenarios=["child1"],  # Only covers child1
                env=TestEnvironment(
                    time_of_day="day",
                    weather="clear",
                    speed=30,
                    road_type="urban",
                    actors=["cars"]
                )
            )
        ])
        
        required, covered, missing, covered_by, violations = compute_coverage(
            self.graph, self.odd, limited_tests, "medium"
        )
        
        # child2 and grandchild should be missing
        assert "child2" in missing
        assert "grandchild" in missing
        assert "child1" not in missing  # Covered by TC_001
        assert "parent" not in missing  # Covered by propagation from child1
