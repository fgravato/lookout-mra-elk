#!/usr/bin/env python3
"""
Direct Lookout MRA v2 API Client

This implementation uses the official Lookout MRA v2 API directly
instead of relying on potentially outdated third-party packages.

Based on the official API documentation at api.lookout.com
"""

import json
import logging
import requests
import time
import datetime
import socket
from typing import Dict, List, Optional, Generator
from urllib.parse import urlencode
from lookout_event_parser import LookoutEventParser


class LookoutMRAClient:
    """Direct client for Lookout MRA v2 API"""
    
    def __init__(self, application_key: str, api_domain: str = "https://api.lookout.com"):
        self.application_key = application_key
        self.api_domain = api_domain
        self.access_token = None
        self.token_expires_at = None
        self.logger = logging.getLogger(__name__)
        
    def get_access_token(self) -> str:
        """Get or refresh OAuth2 access token"""
        # Check if current token is still valid
        if (self.access_token and self.token_expires_at and 
            time.time() < (self.token_expires_at - 300)):  # 5min buffer
            return self.access_token
        
        # Request new token
        url = f"{self.api_domain}/oauth2/token"
        headers = {
            'Authorization': f'Bearer {self.application_key}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        data = {'grant_type': 'client_credentials'}
        
        try:
            response = requests.post(url, headers=headers, data=data)
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data['access_token']
            self.token_expires_at = token_data['expires_at'] / 1000  # Convert to seconds
            
            self.logger.info(f"✅ New access token obtained, expires at {datetime.datetime.fromtimestamp(self.token_expires_at)}")
            return self.access_token
            
        except Exception as e:
            self.logger.error(f"❌ Failed to get access token: {e}")
            raise
    
    def get_events_polling(self, event_types: List[str] = None, 
                          start_time: datetime.datetime = None, 
                          limit: int = 100) -> Generator[Dict, None, None]:
        """
        Get events using the polling API (/mra/api/v2/events)
        This is more reliable than streaming for batch processing
        """
        if event_types is None:
            event_types = ["THREAT", "DEVICE", "AUDIT", "SMISHING_ALERT"]
        
        # Prepare parameters
        params = {
            'limit': min(limit, 1000),  # Max 1000 per API docs
            'types': ','.join(event_types)
        }
        
        if start_time:
            params['start_time'] = start_time.isoformat()
        
        url = f"{self.api_domain}/mra/api/v2/events"
        headers = {
            'Authorization': f'Bearer {self.get_access_token()}',
            'Accept': 'application/json'
        }
        
        last_oid = None
        total_events = 0
        
        while True:
            # Add oid for pagination
            if last_oid:
                params['oid'] = last_oid
            
            try:
                response = requests.get(url, headers=headers, params=params)
                response.raise_for_status()
                
                data = response.json()
                events = data.get('events', [])
                count = data.get('count', 0)
                last_oid = data.get('last_oid')
                
                self.logger.info(f"📥 Retrieved {len(events)} events (total remaining: {count})")
                
                # Yield each event
                for event in events:
                    total_events += 1
                    yield event
                
                # Break if no more events
                if not events or count == 0:
                    break
                    
                # Rate limiting - be respectful to the API
                time.sleep(1)
                
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 429:
                    self.logger.warning("⏳ Rate limited, waiting 30 seconds...")
                    time.sleep(30)
                    continue
                else:
                    self.logger.error(f"❌ HTTP error: {e}")
                    raise
            except Exception as e:
                self.logger.error(f"❌ Error retrieving events: {e}")
                raise
        
        self.logger.info(f"✅ Retrieved {total_events} total events")
    
    def get_events_stream(self, event_types: List[str] = None, 
                         start_time: datetime.datetime = None) -> Generator[Dict, None, None]:
        """
        Get events using Server-Sent Events streaming (/mra/stream/v2/events)
        This provides real-time events but may be less reliable
        """
        if event_types is None:
            event_types = ["THREAT", "DEVICE", "AUDIT", "SMISHING_ALERT"]
        
        # Prepare parameters
        params = {
            'types': ','.join(event_types)
        }
        
        if start_time:
            params['start_time'] = start_time.isoformat()
        
        url = f"{self.api_domain}/mra/stream/v2/events"
        headers = {
            'Authorization': f'Bearer {self.get_access_token()}',
            'Accept': 'text/event-stream',
            'Cache-Control': 'no-cache'
        }
        
        # Add parameters to URL
        if params:
            url += '?' + urlencode(params)
        
        try:
            response = requests.get(url, headers=headers, stream=True, timeout=300)
            response.raise_for_status()
            
            self.logger.info("🔄 Connected to event stream")
            
            # Parse Server-Sent Events
            for line in response.iter_lines(decode_unicode=True):
                if not line:
                    continue
                
                if line.startswith('data:'):
                    try:
                        data_json = line[5:].strip()  # Remove 'data:' prefix
                        if data_json == '{}':  # Heartbeat
                            continue
                        
                        data = json.loads(data_json)
                        events = data.get('events', [])
                        
                        for event in events:
                            yield event
                            
                    except json.JSONDecodeError:
                        self.logger.warning(f"⚠️ Could not parse event data: {line}")
                        continue
                
                elif line.startswith('event:'):
                    event_type = line[6:].strip()
                    if event_type == 'heartbeat':
                        self.logger.debug("💓 Heartbeat received")
        
        except Exception as e:
            self.logger.error(f"❌ Stream error: {e}")
            raise


class LookoutFilebeatForwarder:
    """Forwards Lookout events to Filebeat via TCP"""
    
    def __init__(self, filebeat_host: str = 'localhost', filebeat_port: int = 9000):
        self.host = filebeat_host
        self.port = filebeat_port
        self.logger = logging.getLogger(__name__)
        self.parser = LookoutEventParser()
        
    def forward_event(self, raw_event: Dict, enterprise_name: str = ""):
        """Forward a single event to Filebeat"""
        try:
            # Parse the raw event into normalized format
            parsed_event = self.parser.parse_event(raw_event)
            
            # Add enterprise information
            parsed_event['enterprise'] = enterprise_name
            
            # Convert to JSON
            json_data = json.dumps(parsed_event, separators=(',', ':'), default=str)
            
            # Send via TCP
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(10)
                sock.connect((self.host, self.port))
                sock.send((json_data + '\n').encode('utf-8'))
            
            # Log success with parsed event details
            event_type = parsed_event.get('event_type', 'unknown')
            event_id = parsed_event.get('event_id', parsed_event.get('oid', 'N/A'))
            event_subtype = parsed_event.get('event_subtype', 'N/A')
            severity = parsed_event.get('severity', 'N/A')
            description = parsed_event.get('description', 'N/A')
            
            # Enhanced logging with more details
            if event_type == 'THREAT':
                threat_type = parsed_event.get('threat_type', 'N/A')
                self.logger.info(f"✅ THREAT forwarded → ID: {event_id[:16]}... | "
                               f"Type: {threat_type} | Severity: {severity} | Enterprise: {enterprise_name}")
            elif event_type == 'DEVICE':
                platform = parsed_event.get('device_platform', 'N/A')
                security_status = parsed_event.get('security_status', 'N/A')
                self.logger.info(f"✅ DEVICE forwarded → ID: {event_id[:16]}... | "
                               f"Platform: {platform} | Status: {security_status} | Action: {event_subtype} | Enterprise: {enterprise_name}")
            elif event_type == 'AUDIT':
                audit_type = parsed_event.get('audit_type', 'N/A')
                actor_type = parsed_event.get('actor_type', 'N/A')
                self.logger.info(f"✅ AUDIT forwarded → ID: {event_id[:16]}... | "
                               f"Type: {audit_type} | Actor: {actor_type} | Action: {event_subtype} | Enterprise: {enterprise_name}")
            else:
                self.logger.info(f"✅ {event_type} forwarded → ID: {event_id[:16]}... | "
                               f"Severity: {severity} | Enterprise: {enterprise_name}")
            
            # Log description for context
            self.logger.debug(f"   Description: {description}")
            
        except Exception as e:
            self.logger.error(f"❌ Failed to forward event: {e}")


def load_env_config():
    """Load configuration from .env file"""
    import os
    from pathlib import Path
    
    # Try to load .env file from multiple locations
    possible_paths = [
        Path('.env'),  # Current directory
        Path('config/.env'),  # Package structure
        Path('../config/.env'),  # From src/ directory
    ]
    
    env_file = None
    for path in possible_paths:
        if path.exists():
            env_file = path
            break
    if env_file:
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value
    
    return {
        'application_key': os.getenv('LOOKOUT_APPLICATION_KEY'),
        'enterprise': os.getenv('LOOKOUT_ENTERPRISE'),
        'api_domain': os.getenv('LOOKOUT_API_DOMAIN', 'https://api.lookout.com'),
        'event_types': os.getenv('LOOKOUT_EVENT_TYPES', 'THREAT,DEVICE,AUDIT').split(','),
        'filebeat_host': os.getenv('FILEBEAT_HOST', 'localhost'),
        'filebeat_port': int(os.getenv('FILEBEAT_PORT', '9000')),
        'hours_back': int(os.getenv('HOURS_BACK', '24')),
        'method': os.getenv('RETRIEVAL_METHOD', 'polling'),
        'log_level': os.getenv('LOG_LEVEL', 'INFO'),
        'log_file': os.getenv('LOG_FILE', 'lookout_direct_api.log')
    }


def main():
    """Main function for testing the direct API client"""
    import argparse
    import os
    
    # Load environment configuration
    env_config = load_env_config()
    
    parser = argparse.ArgumentParser(description='Direct Lookout MRA v2 API Client')
    parser.add_argument('--application-key', 
                       default=env_config['application_key'],
                       help='Lookout Application Key (or set LOOKOUT_APPLICATION_KEY in .env)')
    parser.add_argument('--enterprise', 
                       default=env_config['enterprise'],
                       help='Enterprise name (or set LOOKOUT_ENTERPRISE in .env)')
    parser.add_argument('--method', choices=['polling', 'streaming'], 
                       default=env_config['method'],
                       help='Data retrieval method (default: polling)')
    parser.add_argument('--event-types', nargs='+', 
                       default=env_config['event_types'], 
                       help='Event types to retrieve')
    parser.add_argument('--hours-back', type=int, 
                       default=env_config['hours_back'], 
                       help='Hours back to start from (default: 24)')
    parser.add_argument('--filebeat-host', 
                       default=env_config['filebeat_host'], 
                       help='Filebeat host')
    parser.add_argument('--filebeat-port', type=int, 
                       default=env_config['filebeat_port'], 
                       help='Filebeat port')
    parser.add_argument('--test-only', action='store_true', 
                       help='Test API connectivity only')
    
    args = parser.parse_args()
    
    # Validate required arguments
    if not args.application_key:
        print("❌ Error: Application key is required!")
        print("Either use --application-key or set LOOKOUT_APPLICATION_KEY in .env file")
        return 1
    
    if not args.enterprise:
        print("❌ Error: Enterprise name is required!")
        print("Either use --enterprise or set LOOKOUT_ENTERPRISE in .env file")
        return 1
    
    # Setup logging
    log_level = getattr(logging, env_config['log_level'].upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(env_config['log_file']),
            logging.StreamHandler()
        ]
    )
    
    logger = logging.getLogger(__name__)
    
    # Initialize client
    client = LookoutMRAClient(args.application_key)
    forwarder = LookoutFilebeatForwarder(args.filebeat_host, args.filebeat_port)
    
    try:
        # Test authentication
        logger.info("🔐 Testing API authentication...")
        client.get_access_token()
        logger.info("✅ Authentication successful")
        
        if args.test_only:
            return
        
        # Calculate start time
        start_time = datetime.datetime.now() - datetime.timedelta(hours=args.hours_back)
        
        logger.info(f"🚀 Starting {args.method} data retrieval")
        logger.info(f"📊 Enterprise: {args.enterprise}")
        logger.info(f"📡 Event types: {args.event_types}")
        logger.info(f"⏰ Start time: {start_time}")
        logger.info(f"🌐 Filebeat: {args.filebeat_host}:{args.filebeat_port}")
        
        # Get events
        if args.method == 'streaming':
            events_generator = client.get_events_stream(args.event_types, start_time)
        else:
            events_generator = client.get_events_polling(args.event_types, start_time)
        
        # Process and forward events
        event_count = 0
        for event in events_generator:
            forwarder.forward_event(event, args.enterprise)
            event_count += 1
            
            # Periodic status update
            if event_count % 50 == 0:
                logger.info(f"📊 Processed {event_count} events...")
        
        logger.info(f"✅ Completed! Processed {event_count} total events")
        
    except KeyboardInterrupt:
        logger.info("🛑 Interrupted by user")
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        raise


if __name__ == "__main__":
    main()