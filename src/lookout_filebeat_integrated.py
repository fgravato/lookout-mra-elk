#!/usr/bin/env python3
"""
Lookout Filebeat Integrated Forwarder

Complete integrated solution that:
1. Connects to Lookout MRA v2 API using proper authentication
2. Retrieves events using the actual API structure discovered from raw capture
3. Parses events into normalized format for ELK Stack
4. Forwards parsed events to Filebeat for ingestion

This replaces the previous middleware that relied on potentially incompatible PyPI packages.
"""

import json
import logging
import os
import sys
import time
import datetime
import signal
from pathlib import Path
from typing import Dict, List, Optional

# Import our components
from lookout_direct_api_client import LookoutMRAClient, LookoutFilebeatForwarder, load_env_config


class LookoutFilebeatIntegrated:
    """Integrated Lookout to Filebeat forwarder"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.client = LookoutMRAClient(config['application_key'], config['api_domain'])
        self.forwarder = LookoutFilebeatForwarder(config['filebeat_host'], config['filebeat_port'])
        self.running = False
        self.event_stats = {'total': 0, 'by_type': {}}
    
    def start_forwarding(self, continuous: bool = False):
        """Start forwarding events"""
        self.running = True
        
        self.logger.info("🚀 LOOKOUT FILEBEAT INTEGRATED FORWARDER")
        self.logger.info("=" * 60)
        self.logger.info(f"📊 Enterprise: {self.config['enterprise']}")
        self.logger.info(f"📡 Event types: {self.config['event_types']}")
        self.logger.info(f"🌐 Filebeat: {self.config['filebeat_host']}:{self.config['filebeat_port']}")
        self.logger.info(f"📊 Method: {self.config['method']}")
        self.logger.info(f"⏰ Hours back: {self.config['hours_back']}")
        self.logger.info(f"🔄 Continuous: {continuous}")
        
        try:
            # Test authentication first
            self.logger.info("🔐 Testing API authentication...")
            self.client.get_access_token()
            self.logger.info("✅ Authentication successful")
            
            if continuous:
                self._run_continuous()
            else:
                self._run_once()
                
        except KeyboardInterrupt:
            self.logger.info("🛑 Interrupted by user")
        except Exception as e:
            self.logger.error(f"❌ Error during forwarding: {e}")
            raise
        finally:
            self.running = False
            self._print_summary()
    
    def _run_once(self):
        """Run a single batch of event retrieval and forwarding"""
        start_time = datetime.datetime.now() - datetime.timedelta(hours=self.config['hours_back'])
        
        self.logger.info(f"📥 Retrieving events from {start_time}")
        
        if self.config['method'] == 'streaming':
            events_generator = self.client.get_events_stream(
                self.config['event_types'], start_time
            )
        else:
            events_generator = self.client.get_events_polling(
                self.config['event_types'], start_time
            )
        
        self._process_events(events_generator)
    
    def _run_continuous(self):
        """Run continuous event monitoring"""
        self.logger.info("🔄 Starting continuous monitoring mode...")
        
        # Start with recent events
        last_poll_time = datetime.datetime.now() - datetime.timedelta(minutes=5)
        poll_interval = 60  # seconds
        
        while self.running:
            try:
                self.logger.info(f"📡 Polling for events since {last_poll_time}")
                
                events_generator = self.client.get_events_polling(
                    self.config['event_types'], 
                    last_poll_time,
                    limit=100  # Smaller batches in continuous mode
                )
                
                batch_count = self._process_events(events_generator)
                
                if batch_count > 0:
                    self.logger.info(f"📊 Processed {batch_count} new events in this batch")
                else:
                    self.logger.debug("📊 No new events found")
                
                # Update last poll time
                last_poll_time = datetime.datetime.now() - datetime.timedelta(minutes=1)
                
                # Wait before next poll
                self.logger.debug(f"⏰ Waiting {poll_interval} seconds before next poll...")
                time.sleep(poll_interval)
                
            except Exception as e:
                self.logger.error(f"❌ Error in continuous loop: {e}")
                self.logger.info("🔄 Retrying in 30 seconds...")
                time.sleep(30)
    
    def _process_events(self, events_generator) -> int:
        """Process events from generator"""
        batch_count = 0
        
        for event in events_generator:
            if not self.running:
                break
            
            try:
                # Forward the event
                self.forwarder.forward_event(event, self.config['enterprise'])
                
                # Update statistics
                event_type = event.get('type', 'UNKNOWN')
                self.event_stats['total'] += 1
                self.event_stats['by_type'][event_type] = self.event_stats['by_type'].get(event_type, 0) + 1
                batch_count += 1
                
                # Periodic status update in continuous mode
                if self.event_stats['total'] % 25 == 0:
                    self.logger.info(f"📊 Total events processed: {self.event_stats['total']}")
                
            except Exception as e:
                self.logger.error(f"❌ Failed to process event {event.get('oid', 'unknown')}: {e}")
                continue
        
        return batch_count
    
    def _print_summary(self):
        """Print processing summary"""
        self.logger.info("🏁 FORWARDING SUMMARY:")
        self.logger.info(f"   Total events: {self.event_stats['total']}")
        self.logger.info(f"   By type: {self.event_stats['by_type']}")
        
        if self.event_stats['total'] > 0:
            self.logger.info("✅ Event forwarding completed successfully!")
        else:
            self.logger.warning("⚠️ No events were processed")
    
    def stop(self):
        """Stop the forwarder"""
        self.logger.info("🛑 Stopping forwarder...")
        self.running = False


def setup_signal_handlers(forwarder: LookoutFilebeatIntegrated):
    """Setup signal handlers for graceful shutdown"""
    def signal_handler(signum, frame):
        logging.getLogger(__name__).info(f"📡 Received signal {signum}")
        forwarder.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


def main():
    """Main function"""
    import argparse
    
    # Load environment configuration
    config = load_env_config()
    
    parser = argparse.ArgumentParser(description='Lookout Filebeat Integrated Forwarder')
    parser.add_argument('--application-key', 
                       default=config['application_key'],
                       help='Lookout Application Key (or set LOOKOUT_APPLICATION_KEY in .env)')
    parser.add_argument('--enterprise', 
                       default=config['enterprise'],
                       help='Enterprise name (or set LOOKOUT_ENTERPRISE in .env)')
    parser.add_argument('--method', choices=['polling', 'streaming'], 
                       default=config['method'],
                       help='Data retrieval method (default: polling)')
    parser.add_argument('--event-types', nargs='+', 
                       default=config['event_types'], 
                       help='Event types to retrieve')
    parser.add_argument('--hours-back', type=int, 
                       default=config['hours_back'], 
                       help='Hours back to start from (default: 24)')
    parser.add_argument('--filebeat-host', 
                       default=config['filebeat_host'], 
                       help='Filebeat host')
    parser.add_argument('--filebeat-port', type=int, 
                       default=config['filebeat_port'], 
                       help='Filebeat port')
    parser.add_argument('--continuous', action='store_true',
                       help='Run in continuous monitoring mode')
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
    
    # Update config with command line arguments
    config.update({
        'application_key': args.application_key,
        'enterprise': args.enterprise,
        'method': args.method,
        'event_types': args.event_types,
        'hours_back': args.hours_back,
        'filebeat_host': args.filebeat_host,
        'filebeat_port': args.filebeat_port
    })
    
    # Setup logging
    log_level = getattr(logging, config['log_level'].upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('lookout_filebeat_integrated.log'),
            logging.StreamHandler()
        ]
    )
    
    logger = logging.getLogger(__name__)
    
    # Initialize forwarder
    forwarder = LookoutFilebeatIntegrated(config)
    
    # Setup signal handlers
    setup_signal_handlers(forwarder)
    
    try:
        if args.test_only:
            logger.info("🔐 Testing API authentication only...")
            forwarder.client.get_access_token()
            logger.info("✅ Authentication test successful")
            return 0
        
        # Start forwarding
        forwarder.start_forwarding(continuous=args.continuous)
        
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())