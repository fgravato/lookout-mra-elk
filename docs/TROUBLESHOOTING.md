# Troubleshooting Guide

Solutions for common issues with the Lookout MRA to ELK Stack integration.

## Quick Diagnostics

### Test Authentication
```bash
python3 src/lookout_filebeat_integrated.py --test-only
```

**Expected Output:**
```
✅ Authentication test successful
```

### Test Filebeat Connection
```bash
# Test TCP connectivity
nc -zv localhost 9000

# Or telnet
telnet localhost 9000
```

### Check Recent Events
```bash
# Last 1 hour, THREAT events only
python3 src/lookout_filebeat_integrated.py --hours-back 1 --event-types THREAT
```

## Common Issues

### 1. Authentication Failures

#### Symptoms
```
❌ Failed to get access token: (invalid_client) The application key is not valid
```

#### Solutions

**Check API Key Format:**
```bash
# API key should be a JWT token starting with "eyJ"
echo $LOOKOUT_APPLICATION_KEY | cut -c1-10
# Should output: eyJraWQiOi
```

**Verify API Key in Console:**
1. Log in to Lookout Mobile Endpoint Protection Console
2. Go to **System > Application Keys**
3. Verify key is active and not expired
4. Copy the complete key (very long JWT token)

**Test with curl:**
```bash
curl -X POST https://api.lookout.com/oauth2/token \
  -H "Authorization: Bearer $LOOKOUT_APPLICATION_KEY" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=client_credentials"
```

**Common Fixes:**
- Ensure API key is complete (no truncation)
- Remove any extra quotes or spaces
- Check key hasn't expired in Lookout console
- Verify network access to api.lookout.com

### 2. No Events Retrieved

#### Symptoms
```
⚠️ No events returned from API
📊 Total events processed: 0
```

#### Solutions

**Check Enterprise Name:**
```bash
# Must match exactly (case-sensitive)
echo "LOOKOUT_ENTERPRISE='$LOOKOUT_ENTERPRISE'"

# Try with exact name from console
python3 src/lookout_filebeat_integrated.py \
  --enterprise "YourExactEnterpriseName" \
  --hours-back 48 \
  --test-only
```

**Expand Time Range:**
```bash
# Look back 7 days
python3 src/lookout_filebeat_integrated.py --hours-back 168
```

**Check API Permissions:**
- Verify API key has access to MRA events
- Check if enterprise has any devices enrolled
- Confirm events exist in Lookout console

**Test Specific Event Types:**
```bash
# Test each type individually
python3 src/lookout_filebeat_integrated.py --event-types AUDIT --hours-back 24
python3 src/lookout_filebeat_integrated.py --event-types DEVICE --hours-back 24  
python3 src/lookout_filebeat_integrated.py --event-types THREAT --hours-back 168
```

### 3. Filebeat Connection Issues

#### Symptoms
```
❌ Failed to forward event: [Errno 61] Connection refused
❌ TCP connectivity test failed
```

#### Solutions

**Check Filebeat Status:**
```bash
# SystemD
sudo systemctl status filebeat

# Docker
docker ps | grep filebeat
docker logs filebeat

# Process check
ps aux | grep filebeat
netstat -tlnp | grep 9000
```

**Test TCP Port:**
```bash
# Test if port is listening
nmap -p 9000 localhost

# Test connection
nc -zv localhost 9000
echo "test message" | nc localhost 9000
```

**Check Filebeat Configuration:**
```yaml
# filebeat.yml should have:
filebeat.inputs:
- type: tcp
  host: "0.0.0.0:9000"  # or "localhost:9000"
```

**Firewall Check:**
```bash
# Check if firewall is blocking port 9000
sudo ufw status
sudo iptables -L | grep 9000
```

### 4. SSL/TLS Certificate Issues

#### Symptoms
```
❌ SSL: CERTIFICATE_VERIFY_FAILED
❌ [SSL: WRONG_VERSION_NUMBER]
```

#### Solutions

**Update CA Certificates:**
```bash
# Ubuntu/Debian
sudo apt-get update && sudo apt-get install ca-certificates

# CentOS/RHEL  
sudo yum update ca-certificates

# macOS
brew install ca-certificates
```

**Test SSL Connection:**
```bash
# Test API connectivity
curl -v https://api.lookout.com/oauth2/token

# Check certificate
openssl s_client -connect api.lookout.com:443 -servername api.lookout.com
```

### 5. High Memory/CPU Usage

#### Symptoms
- Process consuming excessive resources
- Slow event processing
- System becoming unresponsive

#### Solutions

**Reduce Batch Size:**
```bash
# Process smaller batches more frequently
python3 src/lookout_filebeat_integrated.py --hours-back 1 --continuous
```

**Limit Event Types:**
```bash
# Only process critical events
python3 src/lookout_filebeat_integrated.py --event-types THREAT
```

**Monitor Resource Usage:**
```bash
# Monitor the process
top -p $(pgrep -f lookout_filebeat_integrated)

# Check memory usage
ps aux | grep lookout_filebeat_integrated
```

### 6. Event Processing Errors

#### Symptoms
```
❌ Failed to process event 01989fb4-a649...: KeyError
⚠️ Could not parse event data
```

#### Solutions

**Check Event Structure:**
```bash
# Capture raw events for analysis
python3 src/lookout_raw_listener.py --event-types THREAT --max-events 5

# Check the raw event files
ls -la raw_events/
cat raw_events/latest_event.json
```

**Update Parser:**
- Check if API has changed event structure
- Review parser compatibility with new event types
- Update event parser if needed

**Skip Problem Events:**
```bash
# Enable debug logging to see details
LOG_LEVEL=DEBUG python3 src/lookout_filebeat_integrated.py
```

### 7. Continuous Mode Issues

#### Symptoms
- Process stops unexpectedly in continuous mode
- Memory leaks over time
- Connection timeouts

#### Solutions

**Restart Policy:**
```bash
# Use systemd for automatic restart
sudo systemctl enable lookout-integration.service
sudo systemctl start lookout-integration.service
```

**Monitor with Screen/tmux:**
```bash
# Use screen for persistent sessions
screen -S lookout-integration
python3 src/lookout_filebeat_integrated.py --continuous
# Ctrl+A, D to detach
```

**Health Monitoring:**
```bash
# Create monitoring script
#!/bin/bash
while true; do
  if ! pgrep -f "lookout_filebeat_integrated.py --continuous" > /dev/null; then
    echo "$(date): Process died, restarting..."
    python3 src/lookout_filebeat_integrated.py --continuous &
  fi
  sleep 60
done
```

## Log Analysis

### Important Log Messages

**Successful Operation:**
```
✅ Authentication successful
✅ THREAT forwarded → ID: 01989fb4-a649... | Type: WEB_CONTENT | Severity: 4
📊 Processed 25 new events in this batch
```

**Warning Signs:**
```
⏳ Rate limited, waiting 30 seconds...
⚠️ No new events found
🔄 Retrying in 30 seconds...
```

**Error Indicators:**
```
❌ Failed to get access token
❌ Failed to forward event
❌ Error during polling
```

### Log File Locations

```bash
# Default log file
tail -f lookout_filebeat_integrated.log

# Systemd journal
sudo journalctl -u lookout-integration.service -f

# Docker logs
docker logs -f lookout-filebeat-integration
```

## Performance Tuning

### Optimize for High Volume

```bash
# Increase batch processing
python3 src/lookout_filebeat_integrated.py \
  --hours-back 1 \
  --continuous \
  --method polling
```

### Reduce Network Load

```bash
# Only process critical events
python3 src/lookout_filebeat_integrated.py \
  --event-types THREAT \
  --continuous
```

### Memory Optimization

- Use polling method instead of streaming
- Process smaller time windows
- Restart service periodically to clear memory

## Debugging Steps

### Enable Debug Logging

```bash
# Set debug level
LOG_LEVEL=DEBUG python3 src/lookout_filebeat_integrated.py --test-only
```

### Network Debugging

```bash
# Trace network calls
strace -e network python3 src/lookout_filebeat_integrated.py --test-only

# Monitor network connections
netstat -an | grep :9000
lsof -i :9000
```

### API Response Debugging

```bash
# Capture API responses
python3 -c "
import requests
import os
from src.lookout_direct_api_client import LookoutMRAClient

client = LookoutMRAClient(os.getenv('LOOKOUT_APPLICATION_KEY'))
token = client.get_access_token()
print('Token obtained:', token[:50] + '...')
"
```

## Getting Help

### Information to Collect

When requesting support, include:

1. **Environment Information:**
   ```bash
   python3 --version
   pip list | grep requests
   uname -a
   ```

2. **Configuration (sanitized):**
   ```bash
   # Remove sensitive data before sharing
   grep -v "LOOKOUT_APPLICATION_KEY" config/.env
   ```

3. **Recent Logs:**
   ```bash
   tail -100 lookout_filebeat_integrated.log
   ```

4. **Network Test Results:**
   ```bash
   curl -v https://api.lookout.com
   nc -zv localhost 9000
   ```

### Escalation Path

1. **Check this troubleshooting guide**
2. **Review configuration documentation**
3. **Test with minimal configuration**
4. **Check Lookout API status/maintenance**
5. **Contact your organization's Lookout administrator**
6. **Open support ticket with Lookout (if needed)**

---

For more information:
- [Configuration Guide](CONFIGURATION.md)
- [API Reference](API_REFERENCE.md)
- [Main README](../README.md)