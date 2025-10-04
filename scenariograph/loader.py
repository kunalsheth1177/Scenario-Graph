"""YAML loading and validation utilities."""

import hashlib
from pathlib import Path
from typing import Union, Dict

import yaml
from pydantic import ValidationError

from .models import TaxonomyConfig, ODDConfig, TestsConfig


def _load_yaml(path: Union[str, Path]) -> dict:
    """Load and parse a YAML file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
            return yaml.safe_load(content)
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML in {path}: {e}")


def _file_hash(path: Union[str, Path]) -> str:
    """Compute SHA256 hash of file contents."""
    path = Path(path)
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_taxonomy(path: Union[str, Path]) -> TaxonomyConfig:
    """Load and validate taxonomy configuration."""
    try:
        data = _load_yaml(path)
        return TaxonomyConfig(**data)
    except FileNotFoundError:
        raise  # Re-raise FileNotFoundError as-is
    except ValidationError as e:
        raise ValueError(f"Taxonomy validation failed in {path}: {e}")
    except Exception as e:
        raise ValueError(f"Failed to load taxonomy from {path}: {e}")


def load_odd(path: Union[str, Path]) -> ODDConfig:
    """Load and validate ODD configuration."""
    try:
        data = _load_yaml(path)
        return ODDConfig(**data)
    except FileNotFoundError:
        raise  # Re-raise FileNotFoundError as-is
    except ValidationError as e:
        raise ValueError(f"ODD validation failed in {path}: {e}")
    except Exception as e:
        raise ValueError(f"Failed to load ODD from {path}: {e}")


def load_tests(path: Union[str, Path]) -> TestsConfig:
    """Load and validate tests configuration."""
    try:
        data = _load_yaml(path)
        return TestsConfig(**data)
    except FileNotFoundError:
        raise  # Re-raise FileNotFoundError as-is
    except ValidationError as e:
        raise ValueError(f"Tests validation failed in {path}: {e}")
    except Exception as e:
        raise ValueError(f"Failed to load tests from {path}: {e}")


def get_file_hashes(taxonomy_path: Union[str, Path], 
                   odd_path: Union[str, Path], 
                   tests_path: Union[str, Path]) -> Dict[str, str]:
    """Get SHA256 hashes of all input files for report metadata."""
    return {
        "taxonomy": _file_hash(taxonomy_path),
        "odd": _file_hash(odd_path),
        "tests": _file_hash(tests_path),
    }
