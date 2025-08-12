"""
Lookout MRA to ELK Stack Integration Package

This package provides a complete integration solution for forwarding
Lookout Mobile Risk API v2 events to ELK Stack via Filebeat.

Components:
- lookout_filebeat_integrated: Main integration tool
- lookout_direct_api_client: Direct API client for Lookout MRA v2  
- lookout_event_parser: Event normalization and parsing

Version: 1.0
Author: Generated with Claude Code
"""

__version__ = "1.0.0"
__author__ = "Generated with Claude Code"

# Import main components
from .lookout_filebeat_integrated import LookoutFilebeatIntegrated
from .lookout_direct_api_client import LookoutMRAClient, LookoutFilebeatForwarder
from .lookout_event_parser import LookoutEventParser

__all__ = [
    'LookoutFilebeatIntegrated',
    'LookoutMRAClient', 
    'LookoutFilebeatForwarder',
    'LookoutEventParser'
]