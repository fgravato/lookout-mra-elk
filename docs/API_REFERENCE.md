# API Reference

Complete reference for the Lookout MRA API integration and event formats.

## Lookout MRA v2 API

This integration uses the official Lookout Mobile Risk API v2 endpoints.

### Authentication

The integration uses OAuth2 Client Credentials flow:

```
POST https://api.lookout.com/oauth2/token
Authorization: Bearer {APPLICATION_KEY}
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials
```

**Response:**
```json
{
  "access_token": "eyJ...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "expires_at": 1691856549707
}
```

### API Endpoints

#### Polling API (Recommended)
```
GET https://api.lookout.com/mra/api/v2/events
```

**Parameters:**
- `types` - Comma-separated event types (THREAT,DEVICE,AUDIT)
- `start_time` - ISO 8601 timestamp to start from
- `limit` - Maximum events per request (max 1000)
- `oid` - Object ID for pagination

**Response:**
```json
{
  "events": [...],
  "count": 50,
  "last_oid": "01989fb4-a649-7287-86a8-f08ce75147f8"
}
```

#### Streaming API
```
GET https://api.lookout.com/mra/stream/v2/events
Accept: text/event-stream
```

**Parameters:**
- `types` - Comma-separated event types
- `start_time` - ISO 8601 timestamp to start from

**Response:** Server-Sent Events stream
```
event: heartbeat
data: {}

event: data
data: {"events": [...]}
```

## Event Formats

### Raw API Event Structure

All events from Lookout API have this base structure:

```json
{
  "oid": "01989fb4-a649-7287-86a8-f08ce75147f8",
  "enterprise_guid": "a0445e25-e5f9-4936-86e9-fcd287655ad7",
  "created_time": "2025-08-12T19:14:33.161158+00:00",
  "type": "THREAT|DEVICE|AUDIT",
  "change_type": "CREATED|UPDATED|DELETED",
  "target": {
    "guid": "828560be-3ec6-49cb-b785-6794c643897b",
    "type": "THREAT|DEVICE|ENTERPRISE|ADMIN"
  },
  "actor": {
    "guid": "828560be-3ec6-49cb-b785-6794c643897b", 
    "type": "DEVICE|ADMIN|SYSTEM"
  },
  // Type-specific data...
}
```

### THREAT Events

**Raw Format:**
```json
{
  "oid": "01989fb4-a649-7287-86a8-f08ce75147f8",
  "type": "THREAT",
  "change_type": "CREATED",
  "threat": {
    "guid": "847f4414-48f2-4dc2-b3f5-e95e2634d73a",
    "status": "RESOLVED|ACTIVE|DISMISSED",
    "severity": "LOW|MEDIUM|HIGH|CRITICAL",
    "type": "WEB_CONTENT|MALWARE|DATA_BREACH|PHISHING",
    "classifications": ["DENYLISTED_CONTENT"],
    "details": {
      "reason": "DENYLISTED|REPUTATION|SIGNATURE",
      "response": "BLOCKED|ALLOWED|QUARANTINED",
      "reputation": 0.88,
      "url": "https://malicious-site.com",
      "malware_family": "Trojan.Generic"
    }
  }
}
```

**Parsed Format (sent to ELK):**
```json
{
  "oid": "01989fb4-a649-7287-86a8-f08ce75147f8",
  "enterprise_guid": "a0445e25-e5f9-4936-86e9-fcd287655ad7",
  "created_time": "2025-08-12T19:14:33.161158+00:00",
  "timestamp": "2025-08-12T19:14:33.161158+00:00",
  "event_id": "01989fb4-a649-7287-86a8-f08ce75147f8",
  "data_source": "lookout_mra",
  "enterprise": "YourCompanyName",
  "event_type": "THREAT",
  "event_subtype": "CREATED",
  "threat_type": "WEB_CONTENT",
  "threat_status": "RESOLVED",
  "threat_severity": "HIGH",
  "severity": 4,
  "description": "Threat detected: WEB_CONTENT - Malicious website blocked",
  "@timestamp": "2025-08-12T19:18:26.887807+00:00",
  "processed_at": "2025-08-12T19:18:26.888110+00:00",
  "parser_version": "1.0"
}
```

### DEVICE Events

**Raw Format:**
```json
{
  "oid": "019894f1-804a-7b85-8be5-f158f269b32d",
  "type": "DEVICE",
  "change_type": "UPDATED",
  "device": {
    "guid": "828560be-3ec6-49cb-b785-6794c643897b",
    "platform": "IOS|ANDROID",
    "status": {
      "security_status": "SECURE|AT_RISK|COMPROMISED",
      "activation_status": "ACTIVATED|DEACTIVATED",
      "protection_status": "PROTECTED|UNPROTECTED"
    },
    "hardware": {
      "manufacturer": "apple",
      "model": "iphone17,1"
    },
    "software": {
      "os_version": "18.6",
      "sdk_version": "0"
    },
    "client": {
      "ota_version": "1747155504822",
      "package_name": "com.lookout.work",
      "package_version": "9.5.0"
    }
  }
}
```

**Parsed Format:**
```json
{
  "oid": "019894f1-804a-7b85-8be5-f158f269b32d",
  "event_type": "DEVICE",
  "event_subtype": "UPDATED",
  "device_guid": "828560be-3ec6-49cb-b785-6794c643897b",
  "device_platform": "IOS",
  "device_manufacturer": "apple",
  "device_model": "iphone17,1",
  "device_os_version": "18.6",
  "device_app_version": "9.5.0",
  "security_status": "SECURE",
  "activation_status": "ACTIVATED",
  "protection_status": "PROTECTED",
  "severity": 1,
  "description": "Device updated: IOS device status change",
  // ... common fields
}
```

### AUDIT Events

**Raw Format:**
```json
{
  "oid": "01989ac3-5261-784a-9e76-bc7377be9540",
  "type": "AUDIT",
  "change_type": "CREATED",
  "audit": {
    "type": "ADMIN_LOGIN|POLICY_CHANGE|CLASSIFICATION_POLICY",
    "attribute_changes": [
      {"name": "login"},
      {"name": "policy_group_name"}
    ]
  },
  "target": {
    "guid": "a0445e25-e5f9-4936-86e9-fcd287655ad7",
    "type": "ENTERPRISE"
  },
  "actor": {
    "guid": "20693aa9-de81-4fb7-890b-2c8068d89b24",
    "type": "ADMIN"
  }
}
```

**Parsed Format:**
```json
{
  "oid": "01989ac3-5261-784a-9e76-bc7377be9540",
  "event_type": "AUDIT",
  "event_subtype": "CREATED",
  "audit_type": "ADMIN_LOGIN",
  "actor_guid": "20693aa9-de81-4fb7-890b-2c8068d89b24",
  "actor_type": "ADMIN",
  "target_guid": "a0445e25-e5f9-4936-86e9-fcd287655ad7",
  "target_type": "ENTERPRISE",
  "attribute_changes": ["login"],
  "changes_count": 1,
  "severity": 2,
  "description": "Audit event: ADMIN_LOGIN by ADMIN",
  // ... common fields
}
```

## Severity Mapping

The integration normalizes severity values to numeric scale 1-5:

### Threat Severity
- `LOW` → 2
- `MEDIUM` → 3  
- `HIGH` → 4
- `CRITICAL` → 5

### Device Security Status
- `SECURE` → 1
- `PROTECTED` → 1
- `AT_RISK` → 3
- `COMPROMISED` → 5
- `UNSECURE` → 4

### Audit Event Types
- `ADMIN_LOGIN` → 2
- `ADMIN_LOGOUT` → 1
- `USER_LOGIN` → 1
- `POLICY_CHANGE` → 3
- `CLASSIFICATION_POLICY` → 3
- `ENTERPRISE_CHANGE` → 4
- `SECURITY_VIOLATION` → 5

## Common Fields

All parsed events include these common fields:

| Field | Type | Description |
|-------|------|-------------|
| `oid` | string | Lookout object ID |
| `enterprise_guid` | string | Enterprise GUID from Lookout |
| `created_time` | datetime | Original event timestamp |
| `timestamp` | datetime | Alias for created_time |
| `event_id` | string | Event identifier (same as oid) |
| `data_source` | string | Always "lookout_mra" |
| `enterprise` | string | Enterprise name |
| `event_type` | string | THREAT, DEVICE, or AUDIT |
| `event_subtype` | string | CREATED, UPDATED, DELETED |
| `severity` | integer | Numeric severity 1-5 |
| `description` | string | Human-readable description |
| `@timestamp` | datetime | Processing timestamp |
| `processed_at` | datetime | When event was processed |
| `parser_version` | string | Parser version used |

## Error Handling

### API Errors

**Authentication Failure:**
```json
{
  "error": "invalid_client",
  "error_description": "The application key is not valid"
}
```

**Rate Limiting:**
```
HTTP 429 Too Many Requests
Retry-After: 60
```

**Server Errors:**
```
HTTP 500 Internal Server Error
HTTP 502 Bad Gateway  
HTTP 503 Service Unavailable
```

### Integration Error Handling

The integration handles errors as follows:

1. **Authentication errors** - Retry token refresh
2. **Rate limiting** - Exponential backoff (30s, 60s, 120s)
3. **Network errors** - Retry with backoff
4. **Parse errors** - Log error, continue processing
5. **Filebeat connection** - Retry connection, queue events

## Monitoring and Metrics

### Health Check Endpoint

Test authentication:
```bash
python3 src/lookout_filebeat_integrated.py --test-only
```

Expected response:
```
✅ Authentication test successful
```

### Event Metrics

The integration tracks:
- Total events processed
- Events by type (THREAT, DEVICE, AUDIT)  
- Processing rate (events/minute)
- Error rates
- Connection failures
- Last successful event timestamp

### Log Format

Log entries follow this format:
```
2025-08-12 15:09:30,044 - INFO - ✅ THREAT forwarded → ID: 01989fb4-a649... | Type: WEB_CONTENT | Severity: 4 | Enterprise: YourOrg
```

## Rate Limiting

### API Limits
- Default: 100 requests/minute per API key
- Burst: Up to 200 requests in 60-second window
- Streaming: No explicit rate limit (server-controlled)

### Integration Behavior
- Polling interval: 60 seconds
- Batch size: Up to 1000 events per request
- Automatic backoff on rate limits
- Connection pooling for efficiency

## Pagination

For large result sets, the API uses cursor-based pagination:

```json
{
  "events": [...],
  "count": 1000,
  "last_oid": "01989fb4-a649-7287-86a8-f08ce75147f8"
}
```

The integration automatically handles pagination by using `last_oid` parameter in subsequent requests.

---

For more information:
- [Configuration Guide](CONFIGURATION.md)
- [Troubleshooting Guide](TROUBLESHOOTING.md)  
- [Main README](../README.md)