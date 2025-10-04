"""Utility functions for ScenarioGraph."""

import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Set, Any, Dict


def file_hash(file_path: Path) -> str:
    """Compute SHA256 hash of a file.
    
    Args:
        file_path: Path to the file
        
    Returns:
        SHA256 hash as hex string
    """
    with open(file_path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def timestamp() -> str:
    """Get current timestamp as ISO string.
    
    Returns:
        ISO timestamp string
    """
    return datetime.now().isoformat()


def contains_any_tags(node_tags: List[str], required_tags: Set[str]) -> bool:
    """Check if node contains any of the required tags.
    
    Args:
        node_tags: List of tags on the node
        required_tags: Set of required tags
        
    Returns:
        True if any required tag is present
    """
    return bool(set(node_tags) & required_tags)


def parse_risk_level(risk_str: str) -> int:
    """Parse risk level string to numeric value.
    
    Args:
        risk_str: Risk level string ('low', 'medium', 'high')
        
    Returns:
        Numeric risk level (1, 2, 3)
    """
    risk_levels = {'low': 1, 'medium': 2, 'high': 3}
    return risk_levels.get(risk_str.lower(), 1)


def format_percentage(numerator: int, denominator: int) -> str:
    """Format a percentage with proper handling of zero denominator.
    
    Args:
        numerator: Numerator value
        denominator: Denominator value
        
    Returns:
        Formatted percentage string
    """
    if denominator == 0:
        return "100.0%"
    return f"{numerator / denominator * 100:.1f}%"


def safe_get(dictionary: Dict[str, Any], key: str, default: Any = None) -> Any:
    """Safely get a value from a dictionary with a default.
    
    Args:
        dictionary: Dictionary to get value from
        key: Key to look up
        default: Default value if key not found
        
    Returns:
        Value or default
    """
    return dictionary.get(key, default)


def truncate_string(text: str, max_length: int = 50) -> str:
    """Truncate a string to maximum length with ellipsis.
    
    Args:
        text: String to truncate
        max_length: Maximum length
        
    Returns:
        Truncated string
    """
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."


def format_list(items: List[str], max_items: int = 5) -> str:
    """Format a list of items with truncation.
    
    Args:
        items: List of items to format
        max_items: Maximum number of items to show
        
    Returns:
        Formatted string
    """
    if len(items) <= max_items:
        return ", ".join(items)
    return ", ".join(items[:max_items]) + f" (+{len(items) - max_items} more)"


def validate_file_exists(file_path: Path) -> None:
    """Validate that a file exists, raise error if not.
    
    Args:
        file_path: Path to validate
        
    Raises:
        FileNotFoundError: If file doesn't exist
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")


def ensure_directory(dir_path: Path) -> None:
    """Ensure a directory exists, create if it doesn't.
    
    Args:
        dir_path: Directory path to ensure
    """
    dir_path.mkdir(parents=True, exist_ok=True)
