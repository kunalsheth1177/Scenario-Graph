"""Operational Design Domain (ODD) filtering logic."""

from typing import Dict, Any, List
from .models import ODDConfig


def in_odd(node_attrs: Dict[str, Any], odd: ODDConfig) -> bool:
    """Check if a node is compatible with the Operational Design Domain.
    
    A node is considered in-ODD if:
    1. Its tags don't contradict ODD constraints
    2. Its attributes (like speed_max) are within ODD limits
    3. At least one tag matches ODD road_type (if applicable)
    
    Args:
        node_attrs: Node attributes including tags and attrs
        odd: ODD configuration
        
    Returns:
        True if node is compatible with ODD, False otherwise
    """
    tags = node_attrs.get('tags', [])
    attrs = node_attrs.get('attrs', {})
    
    # Check speed constraints
    if 'speed_max' in attrs:
        if attrs['speed_max'] > odd.domain.speed_limit_max:
            return False
    
    # Check road type compatibility
    # If node has road-related tags, ensure they match ODD road types
    road_tags = {'urban', 'highway', 'rural', 'residential', 'commercial'}
    node_road_tags = set(tags) & road_tags
    
    if node_road_tags:
        # Node has road type tags, check if any match ODD
        if not any(tag in odd.domain.road_type for tag in node_road_tags):
            return False
    
    # Check for contradictory tags
    # If node has specific environmental tags, ensure they're allowed
    env_tags = {'day', 'night', 'clear', 'rain', 'snow', 'fog'}
    node_env_tags = set(tags) & env_tags
    
    if node_env_tags:
        # Check time of day
        time_tags = {'day', 'night'}
        node_time_tags = node_env_tags & time_tags
        if node_time_tags and not any(tag in odd.domain.time_of_day for tag in node_time_tags):
            return False
        
        # Check weather
        weather_tags = {'clear', 'rain', 'snow', 'fog', 'light_rain', 'heavy_rain'}
        node_weather_tags = node_env_tags & weather_tags
        if node_weather_tags and not any(tag in odd.domain.weather for tag in node_weather_tags):
            return False
    
    # Check actor compatibility
    actor_tags = {'cars', 'trucks', 'pedestrians', 'cyclists', 'motorcycles'}
    node_actor_tags = set(tags) & actor_tags
    
    if node_actor_tags:
        if not any(tag in odd.domain.actors for tag in node_actor_tags):
            return False
    
    # If we get here, node is compatible with ODD
    return True


def get_odd_summary(odd: ODDConfig) -> Dict[str, Any]:
    """Get a summary of ODD constraints for reporting.
    
    Args:
        odd: ODD configuration
        
    Returns:
        Dictionary with ODD summary information
    """
    return {
        "road_types": odd.domain.road_type,
        "speed_limit_max": odd.domain.speed_limit_max,
        "times_of_day": odd.domain.time_of_day,
        "weather_conditions": odd.domain.weather,
        "actors": odd.domain.actors,
    }


def check_test_odd_compatibility(test_env: Dict[str, Any], odd: ODDConfig) -> List[str]:
    """Check if a test environment is compatible with ODD.
    
    Args:
        test_env: Test environment dictionary
        odd: ODD configuration
        
    Returns:
        List of compatibility warnings (empty if fully compatible)
    """
    warnings = []
    
    # Check time of day
    if test_env.get('time_of_day') not in odd.domain.time_of_day:
        warnings.append(f"Test time_of_day '{test_env.get('time_of_day')}' not in ODD: {odd.domain.time_of_day}")
    
    # Check weather
    if test_env.get('weather') not in odd.domain.weather:
        warnings.append(f"Test weather '{test_env.get('weather')}' not in ODD: {odd.domain.weather}")
    
    # Check road type
    if test_env.get('road_type') not in odd.domain.road_type:
        warnings.append(f"Test road_type '{test_env.get('road_type')}' not in ODD: {odd.domain.road_type}")
    
    # Check speed
    if test_env.get('speed', 0) > odd.domain.speed_limit_max:
        warnings.append(f"Test speed {test_env.get('speed')} exceeds ODD limit {odd.domain.speed_limit_max}")
    
    # Check actors
    test_actors = set(test_env.get('actors', []))
    odd_actors = set(odd.domain.actors)
    if not test_actors.issubset(odd_actors):
        extra_actors = test_actors - odd_actors
        warnings.append(f"Test actors {extra_actors} not in ODD: {odd_actors}")
    
    return warnings
