# Lookout MRA to ELK Stack Integration Package

Complete integration solution for forwarding Lookout Mobile Risk API v2 events to ELK Stack via Filebeat.

## 🎯 Overview

This package provides a production-ready integration between Lookout Mobile Risk API and ELK Stack, delivering real-time mobile security event data with proper parsing and enrichment.

### What This Package Provides

✅ **Real Event Data** - Retrieves actual Lookout API events, not test/fake data  
✅ **Proper Authentication** - Uses OAuth2 with official Lookout MRA v2 API  
✅ **Event Parsing** - Normalizes raw API events into ELK-friendly format  
✅ **Rich Logging** - Detailed event information for security analysis  
✅ **Multiple Event Types** - DEVICE, AUDIT, and THREAT events  
✅ **Flexible Operation** - Both one-time and continuous monitoring modes  
✅ **Production Ready** - Robust error handling and monitoring

## 📦 Package Contents

```
lookout-filebeat-package/
├── src/                                    # Core application files
│   ├── lookout_filebeat_integrated.py     # Main integration tool ⭐
│   ├── lookout_direct_api_client.py       # API client library
│   └── lookout_event_parser.py            # Event normalization library
├── config/
│   └── .env.sample                        # Configuration template
├── docs/
│   ├── API_REFERENCE.md                   # API documentation
│   ├── CONFIGURATION.md                   # Configuration guide
│   └── TROUBLESHOOTING.md                 # Common issues and solutions
├── examples/
│   ├── docker-compose.yml                 # Docker deployment example
│   ├── systemd.service                    # Linux service example
│   └── kibana-dashboard.json              # Sample Kibana dashboard
└── README.md                              # This file
```

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.7+
- Access to Lookout Mobile Endpoint Protection Console
- Running ELK Stack with Filebeat
- Network connectivity to api.lookout.com

### 2. Installation

```bash
# Clone or extract the package
cd lookout-filebeat-package

# Install Python dependencies (if not already installed)
pip install requests python-dateutil
```

### 3. Configuration

```bash
# Copy the sample configuration
cp config/.env.sample config/.env

# Edit configuration with your settings
nano config/.env
```

**Required Configuration:**
- `LOOKOUT_APPLICATION_KEY` - Get from Lookout Console: System > Application Keys
- `LOOKOUT_ENTERPRISE` - Your organization name in Lookout (case-sensitive)

### 4. Test Connection

```bash
# Test API authentication
python3 src/lookout_filebeat_integrated.py --test-only
```

Expected output:
```
✅ Authentication test successful
```

### 5. Run Integration

```bash
# One-time batch processing (last 24 hours)
python3 src/lookout_filebeat_integrated.py

# Continuous monitoring
python3 src/lookout_filebeat_integrated.py --continuous

# Custom time range
python3 src/lookout_filebeat_integrated.py --hours-back 48 --event-types THREAT AUDIT
```

## 📊 Sample Output

When working correctly, you'll see detailed event logs:

```
✅ THREAT forwarded → ID: 01989fb4-a649... | Type: WEB_CONTENT | Severity: 4 | Enterprise: YOUR_ORG
✅ DEVICE forwarded → ID: 019894f1-804a... | Platform: IOS | Status: SECURE | Action: UPDATED | Enterprise: YOUR_ORG
✅ AUDIT forwarded → ID: 01989ac3-5261... | Type: ADMIN_LOGIN | Actor: ADMIN | Action: CREATED | Enterprise: YOUR_ORG
```

## ⚙️ Command Line Options

```bash
python3 src/lookout_filebeat_integrated.py [OPTIONS]

Options:
  --application-key TEXT     Lookout Application Key (or use .env)
  --enterprise TEXT          Enterprise name (or use .env)
  --method [polling|streaming] Data retrieval method (default: polling)
  --event-types TEXT TEXT    Event types: THREAT DEVICE AUDIT
  --hours-back INTEGER       Hours back to retrieve (default: 24)
  --filebeat-host TEXT       Filebeat host (default: localhost)
  --filebeat-port INTEGER    Filebeat port (default: 9000)
  --continuous              Run in continuous monitoring mode
  --test-only               Test authentication only
```

## 📈 Event Types and Data

### THREAT Events
- **WEB_CONTENT** - Malicious websites blocked
- **MALWARE** - Malware detections on devices  
- **DATA_BREACH** - Data exposure incidents
- **Severity Levels**: 1-5 (Low to Critical)

### DEVICE Events
- **Platform**: iOS, Android device status
- **Security Status**: SECURE, AT_RISK, COMPROMISED
- **Hardware/Software**: Device model, OS version, app versions

### AUDIT Events
- **ADMIN_LOGIN** - Administrator access events
- **POLICY_CHANGE** - Security policy modifications
- **CLASSIFICATION_POLICY** - Content classification updates
- **ENTERPRISE** - Organization-level changes

## 🔧 Integration with ELK Stack

### Filebeat Configuration

Ensure your `filebeat.yml` includes:

```yaml
filebeat.inputs:
- type: tcp
  host: "localhost:9000"
  processors:
    - decode_json_fields:
        fields: ["message"]
        target: ""
    - timestamp:
        field: "@timestamp"
        layouts:
          - '2006-01-02T15:04:05.999999999Z07:00'

output.elasticsearch:
  hosts: ["localhost:9200"]
  index: "lookout-security-%{+yyyy.MM.dd}"

setup.template.name: "lookout-security"
setup.template.pattern: "lookout-security-*"
```

### Elasticsearch Index Template

The package creates events with these key fields:
- `event_type` - THREAT, DEVICE, AUDIT
- `severity` - Numeric severity (1-5)
- `threat_type` - Type of threat detected
- `device_platform` - iOS, Android
- `enterprise` - Organization name
- `@timestamp` - Event timestamp
- `description` - Human-readable description

## 🔍 Monitoring and Troubleshooting

### Health Checks

```bash
# Check recent logs
tail -f lookout_filebeat_integrated.log

# Monitor event counts
grep "forwarded" lookout_filebeat_integrated.log | wc -l
```

### Common Issues

1. **Authentication Errors**
   - Verify `LOOKOUT_APPLICATION_KEY` is complete JWT token
   - Check network access to api.lookout.com
   - Ensure API key is not expired

2. **No Events**
   - Verify `LOOKOUT_ENTERPRISE` name matches console exactly
   - Increase `--hours-back` to look further in time
   - Check API key permissions for event access

3. **Filebeat Connection**
   - Confirm Filebeat is running on specified port
   - Test with: `nc -zv localhost 9000`
   - Check Filebeat TCP input configuration

## 📚 Documentation

- [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md) - Detailed configuration options
- [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) - API and event format documentation  
- [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) - Common issues and solutions

## 🐳 Deployment Options

### Docker
See [`examples/docker-compose.yml`](examples/docker-compose.yml) for containerized deployment.

### Linux Service
See [`examples/systemd.service`](examples/systemd.service) for system service setup.

### Kubernetes
Contact your DevOps team for Kubernetes deployment configurations.

## 🔐 Security Considerations

- Store API keys securely (use .env files, never commit to version control)
- Restrict network access to Lookout API endpoints only
- Monitor log files for sensitive information exposure
- Rotate API keys regularly per your security policy
- Use TLS/SSL for all network communications

## 🆘 Support

For issues with this integration package:
1. Check the troubleshooting guide: `docs/TROUBLESHOOTING.md`
2. Review logs: `lookout_filebeat_integrated.log`
3. Test authentication: `--test-only` flag
4. Verify Filebeat connectivity

For Lookout API issues, contact Lookout Support through your organization's support channels.

## 🏷️ Version History

- **v1.0** - Initial release with working Lookout MRA v2 API integration
- Real-time threat detection and forwarding
- Complete event parsing and normalization
- Production-ready error handling and logging

---

**⚡ This package replaces any previous implementations using outdated PyPI packages that are incompatible with current Lookout API versions.**