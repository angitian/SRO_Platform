# SRO App - Admin Manual

## Table of Contents
- [Introduction](#introduction)
- [Admin Dashboard](#admin-dashboard)
- [User Management](#user-management)
- [System Configuration](#system-configuration)
- [Monitoring & Analytics](#monitoring--analytics)
- [Security](#security)
- [Backup & Recovery](#backup--recovery)
- [Troubleshooting](#troubleshooting)

---

## Introduction

This manual is for administrators managing the SRO App system. It covers user management, system configuration, monitoring, and maintenance tasks.

### Admin Responsibilities
- User account management
- System configuration
- Monitoring system health
- Security management
- Backup and recovery

---

## Admin Dashboard

### Overview

The admin dashboard provides system-wide visibility and control.

### Key Metrics

- **Active Users**: Number of currently logged-in users
- **System Load**: CPU and memory usage
- **Database Status**: Connection health and performance
- **Error Rate**: Recent error occurrences
- **Storage Usage**: Disk space consumption

---

## User Management

### Creating Users

1. Navigate to "Users" section
2. Click "Add New User"
3. Fill in user details:
   - Email address
   - Full name
   - Role (User, Admin, Super Admin)
   - Department (optional)
4. Set initial password or send email invitation
5. Click "Create User"

### Managing User Roles

**Roles:**
- **User**: Basic access to document management and debates
- **Admin**: User management + system configuration
- **Super Admin**: Full system access including security settings

### Modifying User Accounts

1. Go to "Users" section
2. Select user from list
3. Click "Edit"
4. Modify information or role
5. Save changes

### Deactivating Users

1. Select user from list
2. Click "Deactivate"
3. Confirm action
- User will no longer be able to log in
- Data is preserved for audit purposes

### Deleting Users

**Warning**: Deletion is permanent and cannot be undone.

1. Select user from list
2. Click "Delete"
3. Enter confirmation text
4. Confirm deletion

---

## RBAC & Role Management

### Overview

The system uses Role-Based Access Control (RBAC) with three primary roles:

- **teacher**: Can manage their own lesson plans, students, and classrooms
- **school_admin**: Can view all data within their school, manage teachers, and toggle school mode
- **admin**: Full system access including user management, encryption keys, and curriculum imports

### Role Hierarchy

```
admin
└── school_admin
    └── teacher
```

### Changing User Roles

1. Navigate to "Users" > "Role Management"
2. Select the user
3. Choose new role from dropdown:
   - `teacher` → `school_admin`
   - `school_admin` → `admin`
   - `admin` → `school_admin`
4. Click "Update Role"
5. User must log out and log back in for changes to take effect

### Role Escalation Protection

- Teachers **cannot** escalate themselves to admin
- School admins **cannot** escalate themselves to admin
- Only admins can change roles above school_admin level
- All role changes are logged in the audit trail

---

## School Mode

### Overview

School Mode allows school admins to view data across all classrooms in their school. When disabled, teachers only see their own assigned classrooms.

### Toggling School Mode

1. Navigate to "Schools" > "Settings"
2. Find the target school
3. Toggle "School Mode" switch:
   - **ON**: All school admins can view cross-classroom data
   - **OFF**: Teachers are restricted to their own classrooms
4. Click "Save Changes"

### Impact on Data Access

| Role | School Mode OFF | School Mode ON |
|---|---|---|
| teacher | Own classroom only | Own classroom only |
| school_admin | Own classroom only | All school classrooms |
| admin | All data | All data |

---

## Encryption Key Management

### Overview

Student data is encrypted using AES-256-GCM. Each school has a master encryption key, and each teacher has a derived key for decrypting student names in their classroom.

### Generating School Keys

1. Navigate to "Security" > "Key Management"
2. Select the school
3. Click "Generate New Key"
4. **Important**: Download and store the key file securely — it cannot be recovered
5. Distribute teacher keys to respective teachers

### Key Migration

When rotating encryption keys:

1. Navigate to "Security" > "Key Migration"
2. Upload the old key file
3. Generate new master key
4. Click "Start Migration"
5. Monitor progress in real-time
6. Verify data integrity after completion

### Key Storage Best Practices

- Store master keys in a hardware security module (HSM) or secure vault
- Never commit keys to version control
- Rotate keys annually
- Maintain an offline backup of keys

---

## Curriculum Standards Import

### Overview

Import curriculum standards from OBEC (สพฐ.) to align lesson plans and assessments with national standards.

### Supported Formats

- **CSV**: `code,description,level,subject_area`
- **JSON**: Array of standard objects

### Import Process

1. Navigate to "Curriculum" > "Import Standards"
2. Select file format
3. Upload the standards file
4. Preview mapping
5. Click "Import"
6. Review import summary

### Curriculum Alignment

After import, the system automatically:

- Matches lesson plan objectives to curriculum standards
- Calculates alignment scores
- Identifies gaps where standards are not covered
- Generates reports for school admins

### Managing Standards

- View all imported standards in "Curriculum" > "Standards"
- Edit descriptions and metadata
- Deactivate outdated standards
- Export standards for backup

---

## System Configuration

### Application Settings

Navigate to "Settings" > "Application"

**Configurable Options:**
- Application name and branding
- Default language
- Time zone
- Session timeout
- File upload limits

### AI Configuration

Navigate to "Settings" > "AI"

**Configurable Options:**
- Number of debate agents (2-4)
- Default debate duration
- AI model selection
- Response timeout settings
- Rate limiting

### Database Settings

Navigate to "Settings" > "Database"

**Configurable Options:**
- Connection pool size
- Query timeout
- Backup retention period
- Read replica configuration

---

## Monitoring & Analytics

### System Health

**Metrics to Monitor:**
- CPU usage (target: < 70%)
- Memory usage (target: < 80%)
- Disk usage (target: < 85%)
- Response time (target: < 500ms)
- Error rate (target: < 1%)

### Performance Monitoring

Access real-time performance data:
- Page load times
- API response times
- Database query performance
- WebSocket connection health

### User Analytics

View user activity:
- Active users over time
- Feature usage statistics
- Document upload trends
- Debate session metrics

### Error Tracking

Monitor system errors:
- Error frequency
- Error types
- Affected users
- Resolution status

---

## Security

### Access Control

**Security Best Practices:**
- Enforce strong password policies (minimum 12 characters)
- Require two-factor authentication for admins
- Regularly review user access
- Remove unused accounts

### Session Management

- View active sessions
- Terminate suspicious sessions
- Set session timeout (recommended: 30 minutes)
- Monitor concurrent logins

### Audit Logs

Access comprehensive audit logs:
- User login/logout events
- Configuration changes
- Data access events
- Failed authentication attempts

**Retention Policy:**
- Keep logs for 90 days minimum
- Archive older logs for compliance
- Export logs for external audit

### Data Protection

- Enable encryption at rest
- Enable encryption in transit (HTTPS)
- Regular security scans
- Compliance with data protection regulations

---

## Backup & Recovery

### Automated Backups

**Backup Schedule:**
- Daily backups at 2:00 AM
- Retention period: 7 days
- Off-site storage: Enabled

### Manual Backup

1. Navigate to "System" > "Backup"
2. Click "Create Backup"
3. Select backup type:
   - Full backup
   - Database only
   - Documents only
4. Click "Start Backup"

### Restoring from Backup

**Warning**: Restoration overwrites current data.

1. Navigate to "System" > "Restore"
2. Select backup from list
3. Review backup details
4. Click "Restore"
5. Confirm action

### Backup Verification

Regularly verify backups:
- Check backup completion status
- Test restore procedure monthly
- Verify backup integrity
- Monitor backup storage usage

---

## Troubleshooting

### Common Issues

#### Users Cannot Login

**Possible Causes:**
- Account deactivated
- Incorrect credentials
- System maintenance

**Solutions:**
1. Check account status in User Management
2. Verify system status
3. Reset user password if needed

#### Slow Performance

**Possible Causes:**
- High system load
- Database issues
- Network problems

**Solutions:**
1. Check system metrics
2. Review database performance
3. Check network connectivity
4. Restart services if needed

#### Database Connection Errors

**Possible Causes:**
- Database server down
- Network issues
- Connection pool exhausted

**Solutions:**
1. Check database server status
2. Verify network connectivity
3. Increase connection pool size
4. Restart database service

#### File Upload Failures

**Possible Causes:**
- File size exceeds limit
- Invalid file format
- Insufficient storage

**Solutions:**
1. Check file size limits
2. Verify file format
3. Check available storage
4. Review error logs

### Emergency Procedures

#### System Outage

1. Notify users of planned maintenance
2. Create emergency backup
3. Restart services in order:
   - Database
   - Backend
   - Frontend
4. Verify system functionality
5. Monitor for errors

#### Data Breach

1. Immediately suspend affected user accounts
2. Review audit logs
3. Notify security team
4. Change admin passwords
5. Enable enhanced monitoring
6. Follow incident response protocol

---

## Maintenance Schedule

### Daily Tasks
- Review system metrics
- Check error logs
- Verify backup completion

### Weekly Tasks
- Review user activity
- Check storage usage
- Test backup integrity

### Monthly Tasks
- Security audit
- Performance review
- User access review
- Backup verification

---

## Support Resources

### Internal Support
- System Administrator: [Contact Info]
- Database Administrator: [Contact Info]
- Security Team: [Contact Info]

### External Support
- Vendor Support: [Contact Info]
- Cloud Provider: [Contact Info]

### Documentation
- User Manual: `/docs/USER_MANUAL.md`
- Developer Manual: `/docs/DEVELOPER_MANUAL.md`
- API Documentation: `/docs/API.md`

---

## Version History

- **v1.0.0** - Initial admin panel
- **v1.1.0** - Added advanced monitoring
- **v1.2.0** - Enhanced security features
