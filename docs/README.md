# SRO App V2 - Documentation Index

## Overview

นี่คือศูนย์รวมเอกสารทั้งหมดของ SRO App V2 แบ่งตาม Phase ของการพัฒนา

## � เวอร์ชันถัดไป (v3.0 — School Suite)

แผนเวอร์ชันถัดไป (ตารางสอน / เอกสารคำสั่ง / โครงการครู + KRU Suite dual-mode) อยู่ที่ **[v2/README.md](./v2/README.md)** — รวมแผนแม่, แผนฟีเจอร์, checklist กติกา และแผนเดิมที่ย้ายไปไว้ใน `docs/v2/plans/`

## 🔧 หลัง Deploy (Beta 1.3 → 1.5)

รายการสิ่งที่ต้องปรับหลังเปิด closed beta (security P0: tenant isolation / RLS / LLM validation, E2E fixes, operations) อยู่ที่ **[1.5/README.md](./1.5/README.md)** — แผนหลักใน **[1.5/POST_DEPLOY_ACTION_PLAN.md](./1.5/POST_DEPLOY_ACTION_PLAN.md)**

## �📚 Documentation Structure

### Phase 1: Foundation & Core Infrastructure ✅ COMPLETED

#### API Documentation
- **[API_DOCUMENTATION.md](./API_DOCUMENTATION.md)** - Complete API reference
  - Authentication endpoints
  - User management
  - Project management  
  - Document handling
  - Error responses & examples

#### Development Documentation
- **[DEVELOPMENT_SETUP.md](./DEVELOPMENT_SETUP.md)** - Setup & installation guide
  - Prerequisites & requirements
  - Environment configuration
  - Database setup
  - Quick start guide
  - Troubleshooting

- **[DEVELOPMENT_GUIDELINES.md](./DEVELOPMENT_GUIDELINES.md)** - Development standards
  - Code style & conventions
  - Architecture patterns
  - Testing guidelines
  - Security best practices
  - Performance optimization

#### Database Documentation
- **[DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md)** - Database reference
  - Schema & ERD diagrams
  - Table definitions
  - Migration guidelines
  - Performance optimization
  - Backup strategies

#### Deployment Documentation
- **[DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)** - Production deployment
  - Environment setup
  - Docker deployment
  - Monitoring & logging
  - Security configuration
  - Maintenance procedures

### Phase 2: Plugin Architecture ✅ COMPLETED
*ดูแผนเวอร์ชันถัดไปได้ที่ [v2/README.md](./v2/README.md)*

### Phase 3: SRO Extraction Engine 📋 PLANNED
*(Coming soon)*

### Phase 4: Advanced Features 📋 PLANNED
*(Coming soon)*

## 🔗 Cross-Phase References

### For Phase 2 Development
When working on Phase 2, reference these Phase 1 documents:

1. **Authentication System**
   - Use existing auth endpoints from [API_DOCUMENTATION.md](./API_DOCUMENTATION.md#authentication-endpoints)
   - Follow security patterns from [DEVELOPMENT_GUIDELINES.md](./DEVELOPMENT_GUIDELINES.md#security-guidelines)
   - Extend user models as documented in [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md#users-table)

2. **Database Integration**
   - Use existing schema from [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md#database-schema)
   - Follow migration patterns from [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md#migration-guidelines)
   - Respect database optimization guidelines

3. **API Development**
   - Extend existing API patterns from [API_DOCUMENTATION.md](./API_DOCUMENTATION.md)
   - Follow error handling standards
   - Maintain consistent response formats

### For Phase 3 Development
When working on Phase 3, reference these Phase 1 documents:

1. **File Processing**
   - Use document upload endpoints from [API_DOCUMENTATION.md](./API_DOCUMENTATION.md#document-management-endpoints)
   - Follow file handling patterns from [DEVELOPMENT_GUIDELINES.md](./DEVELOPMENT_GUIDELINES.md#file-handling)
   - Respect storage limits and security

2. **Performance Considerations**
   - Apply optimization techniques from [DEVELOPMENT_GUIDELINES.md](./DEVELOPMENT_GUIDELINES.md#performance-guidelines)
   - Monitor database performance as per [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md#performance-monitoring)

### For Phase 4 Development
When working on Phase 4, reference these Phase 1 documents:

1. **Scaling & Production**
   - Use deployment patterns from [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md)
   - Follow monitoring guidelines
   - Apply security best practices

## 📖 How to Use This Documentation

### For New Developers
1. Start with [DEVELOPMENT_SETUP.md](./DEVELOPMENT_SETUP.md) to get up and running
2. Review [DEVELOPMENT_GUIDELINES.md](./DEVELOPMENT_GUIDELINES.md) for coding standards
3. Study [API_DOCUMENTATION.md](./API_DOCUMENTATION.md) to understand the system

### For Phase 2+ Development
1. Always reference Phase 1 documentation before making changes
2. Extend existing patterns rather than creating new ones
3. Maintain consistency with established conventions

### For Operations & Deployment
1. Use [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md) for production setup
2. Follow [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md) for database maintenance
3. Monitor using guidelines from deployment documentation

## 🔍 Quick Reference

### Common Tasks
- **Setup Development**: [DEVELOPMENT_SETUP.md](./DEVELOPMENT_SETUP.md#quick-start)
- **API Integration**: [API_DOCUMENTATION.md](./API_DOCUMENTATION.md#examples)
- **Database Changes**: [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md#migration-guidelines)
- **Code Standards**: [DEVELOPMENT_GUIDELINES.md](./DEVELOPMENT_GUIDELINES.md#code-standards)
- **Production Deploy**: [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md#production-deployment)

### Code References
When writing code for Phase 2+, include references to Phase 1 documentation:

```python
# Example: Referencing authentication patterns
# See: docs/API_DOCUMENTATION.md#authentication-endpoints
# See: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines

async def create_plugin_endpoint():
    # Extend existing auth patterns from Phase 1
    pass
```

```python
# Example: Referencing database patterns  
# See: docs/DATABASE_DOCUMENTATION.md#migration-guidelines

def create_plugin_migration():
    # Follow Phase 1 migration patterns
    pass
```

## 📝 Documentation Maintenance

### Adding New Documentation
1. Update this index with new documents
2. Add cross-references to relevant phases
3. Update the table of contents
4. Ensure consistent formatting

### Updating Existing Documentation
1. Maintain backward compatibility references
2. Update cross-references if needed
3. Document breaking changes
4. Keep version history

## 🚀 Getting Started

1. **New to the project?** Start with [DEVELOPMENT_SETUP.md](./DEVELOPMENT_SETUP.md)
2. **Working on Phase 2?** Review cross-references above
3. **Need API info?** Check [API_DOCUMENTATION.md](./API_DOCUMENTATION.md)
4. **Database questions?** See [DATABASE_DOCUMENTATION.md](./DATABASE_DOCUMENTATION.md)

---

**Last Updated**: April 2024  
**Phase 1 Status**: ✅ COMPLETED  
**Next Phase**: Phase 2 - Plugin Architecture

For questions or contributions, please refer to the development guidelines or contact the development team.
