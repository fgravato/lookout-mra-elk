# Configuration Guide

Complete configuration reference for the Lookout MRA to ELK Stack integration.

## Configuration Methods

The integration supports multiple configuration methods (in order of precedence):

1. **Command line arguments** (highest priority)
2. **Environment variables**
3. **Configuration file** (.env)
4. **Default values** (lowest priority)

## Required Configuration

### Lookout Application Key

**Environment Variable:** `LOOKOUT_APPLICATION_KEY`  
**Command Line:** `--application-key`  
**Required:** Yes

Your Lookout Application Key from the Mobile Endpoint Protection Console.

**How to get your Application Key:**
1. Log in to Lookout Mobile Endpoint Protection Console
2. Navigate to **System > Application Keys**
3. Create a new application key or copy existing one
4. The key is a JWT token starting with `eyJ...`

```bash
LOOKOUT_APPLICATION_KEY=eyJraWQiOiIxODoxNjo3NzoyMjo2Mzo0YjpmZjoyMzox...
```

### Enterprise Name

**Environment Variable:** `LOOKOUT_ENTERPRISE`  
**Command Line:** `--enterprise`  
**Required:** Yes

Your organization/enterprise name as it appears in the Lookout console.

⚠️ **Important**: This must match exactly (case-sensitive) with your enterprise name in Lookout.

```bash
LOOKOUT_ENTERPRISE=YourCompanyName
```

## Optional Configuration

### API Configuration

#### API Domain
**Environment Variable:** `LOOKOUT_API_DOMAIN`  
**Default:** `https://api.lookout.com`

Lookout API endpoint. Usually doesn't need to be changed unless using a dedicated instance.

```bash
LOOKOUT_API_DOMAIN=https://api.lookout.com
```

### Event Configuration

#### Event Types
**Environment Variable:** `LOOKOUT_EVENT_TYPES` (comma-separated)  
**Command Line:** `--event-types` (space-separated)  
**Default:** `THREAT,DEVICE,AUDIT`

Which event types to retrieve from the Lookout API.

**Available Types:**
- `THREAT` - Malware, web content threats, security incidents
- `DEVICE` - Device status changes, enrollment, compliance
- `AUDIT` - Admin activities, policy changes, configuration updates
- `SMISHING_ALERT` - SMS phishing alerts (if enabled)

```bash
# Environment variable (comma-separated)
LOOKOUT_EVENT_TYPES=THREAT,DEVICE,AUDIT

# Command line (space-separated)
--event-types THREAT DEVICE AUDIT
```

#### Time Range
**Environment Variable:** `HOURS_BACK`  
**Command Line:** `--hours-back`  
**Default:** `24`

How many hours back to start retrieving events from.

```bash
HOURS_BACK=48  # Retrieve events from last 48 hours
```

### Filebeat Configuration

#### Filebeat Host
**Environment Variable:** `FILEBEAT_HOST`  
**Command Line:** `--filebeat-host`  
**Default:** `localhost`

Hostname or IP address where Filebeat TCP input is listening.

```bash
FILEBEAT_HOST=your-filebeat-server.com
```

#### Filebeat Port
**Environment Variable:** `FILEBEAT_PORT`  
**Command Line:** `--filebeat-port`  
**Default:** `9000`

TCP port where Filebeat is listening for input.

```bash
FILEBEAT_PORT=9000
```

### Retrieval Configuration

#### Retrieval Method
**Environment Variable:** `RETRIEVAL_METHOD`  
**Command Line:** `--method`  
**Default:** `polling`

How to retrieve events from the Lookout API.

**Options:**
- `polling` - HTTP REST API calls (recommended for reliability)
- `streaming` - Server-Sent Events stream (real-time but less reliable)

```bash
RETRIEVAL_METHOD=polling
```

### Logging Configuration

#### Log Level
**Environment Variable:** `LOG_LEVEL`  
**Default:** `INFO`

Logging verbosity level.

**Options:**
- `DEBUG` - Detailed debugging information
- `INFO` - General information (recommended)
- `WARNING` - Only warnings and errors
- `ERROR` - Only errors

```bash
LOG_LEVEL=INFO
```

#### Log File
**Environment Variable:** `LOG_FILE`  
**Default:** `lookout_filebeat_integrated.log`

Path to log file for persistent logging.

```bash
LOG_FILE=/var/log/lookout/integration.log
```

## Advanced Configuration

### Rate Limiting

The integration automatically handles API rate limiting with exponential backoff. You can configure these settings if needed:

```bash
# Maximum requests per minute (not currently configurable via environment)
# DEFAULT_RATE_LIMIT=60

# Connection timeout in seconds
# CONNECTION_TIMEOUT=30

# Maximum retry attempts
# MAX_RETRIES=3

# Retry backoff multiplier
# RETRY_BACKOFF=2
```

## Sample Configuration Files

### Complete .env File

```bash
# Lookout MRA API Configuration
# =============================

# Required Settings
LOOKOUT_APPLICATION_KEY=eyJraWQiOiIxODoxNjo3NzoyMjo2Mzo0YjpmZjoyMzox...
LOOKOUT_ENTERPRISE=YourCompanyName

# Optional Settings
LOOKOUT_API_DOMAIN=https://api.lookout.com
LOOKOUT_EVENT_TYPES=THREAT,DEVICE,AUDIT
FILEBEAT_HOST=localhost
FILEBEAT_PORT=9000
HOURS_BACK=24
RETRIEVAL_METHOD=polling
LOG_LEVEL=INFO
LOG_FILE=lookout_filebeat_integrated.log
```

### Docker Environment File

```bash
# docker.env
LOOKOUT_APPLICATION_KEY=eyJraWQiOiIxODoxNjo3NzoyMjo2Mzo0YjpmZjoyMzox...
LOOKOUT_ENTERPRISE=YourCompanyName
FILEBEAT_HOST=filebeat
FILEBEAT_PORT=9000
LOG_LEVEL=INFO
```

### Production Configuration

```bash
# production.env
LOOKOUT_APPLICATION_KEY=${LOOKOUT_API_KEY_SECRET}  # From secret management
LOOKOUT_ENTERPRISE=ProductionEnterprise
FILEBEAT_HOST=elk-cluster.internal
FILEBEAT_PORT=9000
HOURS_BACK=1  # Shorter window for production
RETRIEVAL_METHOD=polling
LOG_LEVEL=WARNING  # Less verbose logging
LOG_FILE=/var/log/lookout/production-integration.log
```

## Configuration Validation

### Test Your Configuration

```bash
# Test API authentication
python3 src/lookout_filebeat_integrated.py --test-only

# Test with custom configuration
python3 src/lookout_filebeat_integrated.py \
  --application-key "your_key_here" \
  --enterprise "YourCompanyName" \
  --test-only
```

### Configuration Troubleshooting

**Authentication Failures:**
- Verify `LOOKOUT_APPLICATION_KEY` is the complete JWT token
- Check that the key is not expired
- Ensure network connectivity to `api.lookout.com`

**No Events Retrieved:**
- Confirm `LOOKOUT_ENTERPRISE` matches exactly (case-sensitive)
- Try increasing `HOURS_BACK` to look further in time
- Verify your API key has permission to access events

**Filebeat Connection Issues:**
- Test Filebeat connectivity: `telnet localhost 9000`
- Verify Filebeat TCP input is configured and running
- Check firewall rules allow connection to Filebeat port

## Environment-Specific Configurations

### Development Environment

```bash
LOOKOUT_ENTERPRISE=DevEnterprise
FILEBEAT_HOST=localhost
FILEBEAT_PORT=9000
LOG_LEVEL=DEBUG
HOURS_BACK=1
```

### Staging Environment

```bash
LOOKOUT_ENTERPRISE=StagingEnterprise  
FILEBEAT_HOST=staging-elk.internal
FILEBEAT_PORT=9000
LOG_LEVEL=INFO
HOURS_BACK=6
```

### Production Environment

```bash
LOOKOUT_ENTERPRISE=ProductionEnterprise
FILEBEAT_HOST=prod-elk.internal
FILEBEAT_PORT=9000
LOG_LEVEL=WARNING
HOURS_BACK=1
RETRIEVAL_METHOD=polling
```

## Security Best Practices

1. **Never commit API keys to version control**
2. **Use environment variables or secure secret management**
3. **Rotate API keys regularly**
4. **Restrict file permissions on configuration files:**
   ```bash
   chmod 600 config/.env
   ```
5. **Use separate API keys for different environments**
6. **Monitor logs for sensitive information leakage**

---

For more information, see:
- [API Reference](API_REFERENCE.md)
- [Troubleshooting Guide](TROUBLESHOOTING.md)
- [Main README](../README.md)