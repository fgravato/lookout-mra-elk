#!/usr/bin/env python3
"""
Lookout API Event Parser

Parses real Lookout API events into a normalized format suitable for ELK Stack ingestion.
Based on analysis of actual API event structure from raw event capture.
"""

import json
import datetime
from typing import Dict, Optional, Any


class LookoutEventParser:
    """Parse and normalize Lookout API events"""
    
    def __init__(self):
        self.event_type_mappings = {
            'DEVICE': 'device_event',
            'AUDIT': 'audit_event', 
            'THREAT': 'threat_event'
        }
    
    def parse_device_event(self, event: Dict) -> Dict:
        """Parse DEVICE type events"""
        device = event.get('device', {})
        status = device.get('status', {})
        hardware = device.get('hardware', {})
        software = device.get('software', {})
        client = device.get('client', {})
        
        return {
            'event_type': 'DEVICE',
            'event_subtype': event.get('change_type', 'UNKNOWN'),
            'device_guid': device.get('guid'),
            'device_platform': device.get('platform'),
            'device_manufacturer': hardware.get('manufacturer'),
            'device_model': hardware.get('model'),
            'device_os_version': software.get('os_version'),
            'device_app_version': client.get('package_version'),
            'device_package_name': client.get('package_name'),
            'security_status': status.get('security_status'),
            'activation_status': status.get('activation_status'),
            'protection_status': status.get('protection_status'),
            'ota_version': client.get('ota_version'),
            'sdk_version': software.get('sdk_version'),
            'severity': self._map_device_severity(status.get('security_status')),
            'description': f"Device {event.get('change_type', 'updated').lower()}: {device.get('platform')} device status change"
        }
    
    def parse_audit_event(self, event: Dict) -> Dict:
        """Parse AUDIT type events"""
        audit = event.get('audit', {})
        actor = event.get('actor', {})
        target = event.get('target', {})
        
        # Extract attribute changes
        changes = []
        for change in audit.get('attribute_changes', []):
            changes.append(change.get('name', 'unknown'))
        
        return {
            'event_type': 'AUDIT',
            'event_subtype': event.get('change_type', 'UNKNOWN'),
            'audit_type': audit.get('type'),
            'actor_guid': actor.get('guid'),
            'actor_type': actor.get('type'),
            'target_guid': target.get('guid'),
            'target_type': target.get('type'),
            'attribute_changes': changes,
            'changes_count': len(changes),
            'severity': self._map_audit_severity(audit.get('type')),
            'description': f"Audit event: {audit.get('type', 'Unknown')} by {actor.get('type', 'Unknown')}"
        }
    
    def parse_threat_event(self, event: Dict) -> Dict:
        """Parse THREAT type events (structure inferred from API docs)"""
        threat = event.get('threat', {})
        device = event.get('device', {})
        
        return {
            'event_type': 'THREAT',
            'event_subtype': event.get('change_type', 'UNKNOWN'),
            'threat_type': threat.get('type'),
            'threat_name': threat.get('name'),
            'threat_status': threat.get('status'),
            'threat_severity': threat.get('severity'),
            'device_guid': device.get('guid'),
            'device_platform': device.get('platform'),
            'risk_score': threat.get('risk_score'),
            'malware_family': threat.get('malware_family'),
            'severity': self._normalize_threat_severity(threat.get('severity')),
            'description': f"Threat detected: {threat.get('type', 'Unknown')} - {threat.get('name', 'Unnamed threat')}"
        }
    
    def parse_event(self, raw_event: Dict) -> Dict:
        """Parse any Lookout event into normalized format"""
        # Extract common fields present in all event types
        parsed = {
            'oid': raw_event.get('oid'),
            'enterprise_guid': raw_event.get('enterprise_guid'),
            'created_time': raw_event.get('created_time'),
            'timestamp': raw_event.get('created_time'),  # Alias for compatibility
            'event_id': raw_event.get('oid'),  # Use oid as event ID
            'data_source': 'lookout_mra',
            'raw_event_type': raw_event.get('type'),
            'change_type': raw_event.get('change_type')
        }
        
        # Parse specific event type
        event_type = raw_event.get('type', '').upper()
        
        if event_type == 'DEVICE':
            type_specific = self.parse_device_event(raw_event)
        elif event_type == 'AUDIT':
            type_specific = self.parse_audit_event(raw_event)
        elif event_type == 'THREAT':
            type_specific = self.parse_threat_event(raw_event)
        else:
            # Unknown event type - preserve raw structure
            type_specific = {
                'event_type': 'UNKNOWN',
                'severity': 1,
                'description': f"Unknown event type: {event_type}",
                'raw_data': raw_event
            }
        
        # Merge common and type-specific fields
        parsed.update(type_specific)
        
        # Add processing metadata
        parsed.update({
            '@timestamp': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'processed_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'parser_version': '1.0'
        })
        
        return parsed
    
    def _map_device_severity(self, security_status: Optional[str]) -> int:
        """Map device security status to numeric severity"""
        severity_map = {
            'SECURE': 1,
            'PROTECTED': 1, 
            'AT_RISK': 3,
            'COMPROMISED': 5,
            'UNSECURE': 4
        }
        return severity_map.get(security_status, 2)
    
    def _map_audit_severity(self, audit_type: Optional[str]) -> int:
        """Map audit event type to numeric severity"""
        severity_map = {
            'ADMIN_LOGIN': 2,
            'ADMIN_LOGOUT': 1,
            'USER_LOGIN': 1,
            'POLICY_CHANGE': 3,
            'CLASSIFICATION_POLICY': 3,
            'ENTERPRISE_CHANGE': 4,
            'SECURITY_VIOLATION': 5
        }
        return severity_map.get(audit_type, 2)
    
    def _normalize_threat_severity(self, threat_severity: Optional[Any]) -> int:
        """Normalize threat severity to numeric value"""
        if isinstance(threat_severity, int):
            return max(1, min(5, threat_severity))
        
        if isinstance(threat_severity, str):
            severity_map = {
                'LOW': 2,
                'MEDIUM': 3,
                'HIGH': 4,
                'CRITICAL': 5
            }
            return severity_map.get(threat_severity.upper(), 3)
        
        return 3  # Default to medium severity


def test_parser():
    """Test the parser with sample events"""
    import os
    from pathlib import Path
    
    parser = LookoutEventParser()
    raw_events_dir = Path('raw_events')
    
    if not raw_events_dir.exists():
        print("❌ No raw_events directory found")
        return
    
    print("🔍 Testing event parser with captured raw events...")
    
    for event_file in raw_events_dir.glob('*.json'):
        print(f"\n📂 Processing: {event_file.name}")
        
        try:
            with open(event_file, 'r') as f:
                raw_event = json.load(f)
            
            parsed_event = parser.parse_event(raw_event)
            
            print(f"✅ Parsed successfully:")
            print(f"   Type: {parsed_event['event_type']}")
            print(f"   Subtype: {parsed_event.get('event_subtype', 'N/A')}")
            print(f"   Severity: {parsed_event['severity']}")
            print(f"   Description: {parsed_event['description']}")
            
            # Save parsed version
            parsed_file = event_file.parent / f"parsed_{event_file.name}"
            with open(parsed_file, 'w') as f:
                json.dump(parsed_event, f, indent=2, default=str)
            print(f"💾 Saved parsed version: {parsed_file}")
            
        except Exception as e:
            print(f"❌ Error parsing {event_file.name}: {e}")
    
    print("\n✅ Parser testing completed!")


if __name__ == "__main__":
    test_parser()