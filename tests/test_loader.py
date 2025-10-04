"""Tests for loader module."""

import pytest
from pathlib import Path
import tempfile
import yaml

from scenariograph.loader import load_taxonomy, load_odd, load_tests, get_file_hashes
from scenariograph.models import TaxonomyConfig, ODDConfig, TestsConfig


class TestLoader:
    """Test cases for loader functionality."""
    
    def test_load_valid_taxonomy(self):
        """Test loading a valid taxonomy file."""
        taxonomy_data = {
            "nodes": [
                {
                    "id": "test_node",
                    "risk": "high",
                    "likelihood": "common",
                    "tags": ["urban", "test"]
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(taxonomy_data, f)
            temp_path = Path(f.name)
        
        try:
            taxonomy = load_taxonomy(temp_path)
            assert isinstance(taxonomy, TaxonomyConfig)
            assert len(taxonomy.nodes) == 1
            assert taxonomy.nodes[0].id == "test_node"
        finally:
            temp_path.unlink()
    
    def test_load_invalid_yaml(self):
        """Test loading invalid YAML raises error."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("invalid: yaml: content: [")
            temp_path = Path(f.name)
        
        try:
            with pytest.raises(ValueError, match="Invalid YAML"):
                load_taxonomy(temp_path)
        finally:
            temp_path.unlink()
    
    def test_load_nonexistent_file(self):
        """Test loading nonexistent file raises error."""
        with pytest.raises(FileNotFoundError):
            load_taxonomy("nonexistent.yaml")
    
    def test_load_taxonomy_with_duplicate_ids(self):
        """Test loading taxonomy with duplicate IDs raises error."""
        taxonomy_data = {
            "nodes": [
                {"id": "duplicate", "risk": "high"},
                {"id": "duplicate", "risk": "low"}
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(taxonomy_data, f)
            temp_path = Path(f.name)
        
        try:
            with pytest.raises(ValueError, match="Duplicate node IDs"):
                load_taxonomy(temp_path)
        finally:
            temp_path.unlink()
    
    def test_load_taxonomy_with_missing_children(self):
        """Test loading taxonomy with missing child references raises error."""
        taxonomy_data = {
            "nodes": [
                {
                    "id": "parent",
                    "children": ["nonexistent_child"]
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(taxonomy_data, f)
            temp_path = Path(f.name)
        
        try:
            with pytest.raises(ValueError, match="non-existent children"):
                load_taxonomy(temp_path)
        finally:
            temp_path.unlink()
    
    def test_load_valid_odd(self):
        """Test loading a valid ODD file."""
        odd_data = {
            "domain": {
                "road_type": ["urban"],
                "speed_limit_max": 35,
                "time_of_day": ["day", "night"],
                "weather": ["clear", "rain"],
                "actors": ["cars", "pedestrians"]
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(odd_data, f)
            temp_path = Path(f.name)
        
        try:
            odd = load_odd(temp_path)
            assert isinstance(odd, ODDConfig)
            assert odd.domain.road_type == ["urban"]
            assert odd.domain.speed_limit_max == 35
        finally:
            temp_path.unlink()
    
    def test_load_valid_tests(self):
        """Test loading a valid tests file."""
        tests_data = {
            "tests": [
                {
                    "id": "TC_001",
                    "title": "Test Case 1",
                    "scenarios": ["scenario1"],
                    "env": {
                        "time_of_day": "day",
                        "weather": "clear",
                        "speed": 30,
                        "road_type": "urban",
                        "actors": ["cars"]
                    }
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(tests_data, f)
            temp_path = Path(f.name)
        
        try:
            tests = load_tests(temp_path)
            assert isinstance(tests, TestsConfig)
            assert len(tests.tests) == 1
            assert tests.tests[0].id == "TC_001"
        finally:
            temp_path.unlink()
    
    def test_load_tests_with_duplicate_ids(self):
        """Test loading tests with duplicate IDs raises error."""
        tests_data = {
            "tests": [
                {
                    "id": "duplicate",
                    "title": "Test 1",
                    "scenarios": ["scenario1"],
                    "env": {
                        "time_of_day": "day",
                        "weather": "clear",
                        "speed": 30,
                        "road_type": "urban",
                        "actors": ["cars"]
                    }
                },
                {
                    "id": "duplicate",
                    "title": "Test 2",
                    "scenarios": ["scenario2"],
                    "env": {
                        "time_of_day": "night",
                        "weather": "rain",
                        "speed": 25,
                        "road_type": "urban",
                        "actors": ["cars"]
                    }
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(tests_data, f)
            temp_path = Path(f.name)
        
        try:
            with pytest.raises(ValueError, match="Duplicate test IDs"):
                load_tests(temp_path)
        finally:
            temp_path.unlink()
    
    def test_get_file_hashes(self):
        """Test getting file hashes."""
        # Create temporary files
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f1:
            f1.write("test content 1")
            temp_path1 = Path(f1.name)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f2:
            f2.write("test content 2")
            temp_path2 = Path(f2.name)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f3:
            f3.write("test content 3")
            temp_path3 = Path(f3.name)
        
        try:
            hashes = get_file_hashes(temp_path1, temp_path2, temp_path3)
            
            assert "taxonomy" in hashes
            assert "odd" in hashes
            assert "tests" in hashes
            
            # All hashes should be different
            assert len(set(hashes.values())) == 3
            
            # All hashes should be valid SHA256 (64 hex chars)
            for hash_value in hashes.values():
                assert len(hash_value) == 64
                assert all(c in '0123456789abcdef' for c in hash_value)
        finally:
            temp_path1.unlink()
            temp_path2.unlink()
            temp_path3.unlink()
