"""Pydantic models for scenario taxonomy, ODD, and test configurations."""

from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, validator


class RiskLevel(str, Enum):
    """Risk level enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class LikelihoodLevel(str, Enum):
    """Likelihood level enumeration."""
    RARE = "rare"
    OCCASIONAL = "occasional"
    COMMON = "common"


class TaxonomyNode(BaseModel):
    """A single node in the scenario taxonomy."""
    id: str = Field(..., description="Unique identifier for the node")
    children: Optional[List[str]] = Field(default=None, description="List of child node IDs")
    risk: RiskLevel = Field(default=RiskLevel.LOW, description="Risk level of this scenario")
    likelihood: LikelihoodLevel = Field(default=LikelihoodLevel.RARE, description="Likelihood of occurrence")
    tags: List[str] = Field(default_factory=list, description="Tags for categorization")
    attrs: Dict[str, Any] = Field(default_factory=dict, description="Additional attributes")
    
    class Config:
        use_enum_values = True


class TaxonomyConfig(BaseModel):
    """Complete taxonomy configuration."""
    nodes: List[TaxonomyNode] = Field(..., description="List of all taxonomy nodes")
    
    @validator('nodes')
    def validate_unique_ids(cls, v):
        """Ensure all node IDs are unique."""
        ids = [node.id for node in v]
        if len(ids) != len(set(ids)):
            duplicates = [id for id in set(ids) if ids.count(id) > 1]
            raise ValueError(f"Duplicate node IDs found: {duplicates}")
        return v
    
    @validator('nodes')
    def validate_children_exist(cls, v):
        """Ensure all child references exist."""
        node_ids = {node.id for node in v}
        for node in v:
            if node.children:
                missing = [child for child in node.children if child not in node_ids]
                if missing:
                    raise ValueError(f"Node '{node.id}' references non-existent children: {missing}")
        return v


class ODDDomain(BaseModel):
    """Operational Design Domain constraints."""
    road_type: List[str] = Field(..., description="Allowed road types")
    speed_limit_max: int = Field(..., description="Maximum speed limit")
    time_of_day: List[str] = Field(..., description="Allowed times of day")
    weather: List[str] = Field(..., description="Allowed weather conditions")
    actors: List[str] = Field(..., description="Allowed actor types")


class ODDConfig(BaseModel):
    """Operational Design Domain configuration."""
    domain: ODDDomain = Field(..., description="ODD domain constraints")


class TestEnvironment(BaseModel):
    """Test environment configuration."""
    time_of_day: str = Field(..., description="Time of day for this test")
    weather: str = Field(..., description="Weather condition for this test")
    speed: int = Field(..., description="Speed for this test")
    road_type: str = Field(..., description="Road type for this test")
    actors: List[str] = Field(..., description="Actors present in this test")


class TestCase(BaseModel):
    """A single test case."""
    id: str = Field(..., description="Unique test identifier")
    title: str = Field(..., description="Human-readable test title")
    scenarios: List[str] = Field(..., description="List of scenario node IDs this test covers")
    env: TestEnvironment = Field(..., description="Test environment configuration")


class TestsConfig(BaseModel):
    """Complete tests configuration."""
    tests: List[TestCase] = Field(..., description="List of all test cases")
    
    @validator('tests')
    def validate_unique_test_ids(cls, v):
        """Ensure all test IDs are unique."""
        ids = [test.id for test in v]
        if len(ids) != len(set(ids)):
            duplicates = [id for id in set(ids) if ids.count(id) > 1]
            raise ValueError(f"Duplicate test IDs found: {duplicates}")
        return v


class CoverageReport(BaseModel):
    """Coverage analysis report."""
    metadata: Dict[str, Any] = Field(..., description="Report metadata")
    odd_summary: Dict[str, Any] = Field(..., description="ODD configuration summary")
    counts: Dict[str, int] = Field(..., description="Coverage counts")
    nodes: List[Dict[str, Any]] = Field(..., description="Per-node coverage details")
    policy_violations: Dict[str, List[Dict[str, Any]]] = Field(default_factory=dict, description="Policy violations")
