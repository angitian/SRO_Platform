# SRO App V2 - Development Guidelines

> **⚠️ เอกสารนี้เป็น guideline แบบทั่วไป (generic)**
> สำหรับกติกาที่อิงเหตุผลจริงของโปรเจคนี้ ใช้ [CODING_CONVENTIONS.md](CODING_CONVENTIONS.md) แทน
> (แต่ละข้อในนั้นมีลิงก์ไฟล์/เหตุการณ์จริง) — กฎบังคับอยู่ที่ `.agents/AGENTS.md`

## Table of Contents

1. [Code Standards](#code-standards)
2. [Architecture Guidelines](#architecture-guidelines)
3. [Database Guidelines](#database-guidelines)
4. [API Guidelines](#api-guidelines)
5. [Security Guidelines](#security-guidelines)
6. [Testing Guidelines](#testing-guidelines)
7. [Performance Guidelines](#performance-guidelines)
8. [Documentation Guidelines](#documentation-guidelines)

## Code Standards

### Python Code Style

- **Formatter**: Use Black for consistent code formatting
- **Import Sorting**: Use isort for import organization
- **Linting**: Use flake8 and pylint for code quality
- **Type Hints**: All functions must have type hints
- **Docstrings**: Use Google-style docstrings

```python
"""Module description.

This module provides functionality for...
"""

from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

def process_data(data: List[Dict[str, str]]) -> Optional[Dict[str, str]]:
    """Process input data and return results.

    Args:
        data: List of dictionaries containing input data.

    Returns:
        Processed data dictionary or None if processing fails.

    Raises:
        ValueError: If data format is invalid.
    """
    if not data:
        return None
    
    # Implementation here
    return {"status": "processed"}
```

### Naming Conventions

- **Variables**: `snake_case`
- **Functions**: `snake_case`
- **Classes**: `PascalCase`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private methods**: `_leading_underscore`
- **Modules**: `lowercase` with underscores

### File Organization

```
app/
├── api/
│   ├── v1/
│   │   ├── auth.py      # Authentication endpoints
│   │   ├── users.py     # User management endpoints
│   │   └── projects.py  # Project endpoints
│   └── deps.py          # Dependencies
├── core/
│   ├── config.py        # Configuration
│   └── security.py      # Security utilities
├── models/
│   ├── user.py          # User model
│   └── project.py       # Project model
├── schemas/
│   ├── user.py          # User schemas
│   └── project.py       # Project schemas
├── services/
│   ├── auth_service.py  # Auth business logic
│   └── user_service.py  # User business logic
└── utils/
    ├── database.py      # Database utilities
    └── helpers.py       # Helper functions
```

## Architecture Guidelines

### Layered Architecture

```
┌─────────────────────────────────────┐
│           API Layer                 │
│  (FastAPI endpoints, validation)     │
├─────────────────────────────────────┤
│         Service Layer               │
│    (Business logic, orchestration)   │
├─────────────────────────────────────┤
│         Data Layer                  │
│   (Models, repositories, database)   │
└─────────────────────────────────────┘
```

### Dependency Injection

- Use FastAPI's dependency injection system
- Inject services, not repositories directly
- Keep dependencies explicit and testable

```python
from fastapi import Depends
from app.services.auth_service import AuthService
from app.api.deps import get_database_session

async def get_current_user(
    user_id: str,
    db: AsyncSession = Depends(get_database_session),
    auth_service: AuthService = Depends(AuthService)
) -> User:
    return await auth_service.get_user_by_id(user_id, db)
```

### Error Handling

- Use custom exceptions for business logic errors
- Handle exceptions at appropriate layers
- Log errors with context
- Return appropriate HTTP status codes

```python
class UserNotFoundError(Exception):
    """Raised when user is not found."""

class InvalidCredentialsError(Exception):
    """Raised when credentials are invalid."""

async def authenticate_user(credentials: UserLogin) -> User:
    try:
        user = await get_user_by_email(credentials.email)
        if not verify_password(credentials.password, user.password_hash):
            raise InvalidCredentialsError()
        return user
    except UserNotFoundError:
        raise InvalidCredentialsError()
```

## Database Guidelines

### Model Design

- Use UUID for primary keys
- Include created_at, updated_at timestamps
- Use soft deletes with is_deleted flag
- Add proper indexes for frequently queried columns

```python
from sqlalchemy import Column, String, DateTime, Boolean
from sqlalchemy.dialects.postgresql import UUID
import uuid

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```

### Query Optimization

- Use async database operations
- Select only needed columns
- Use proper joins and relationships
- Implement pagination for large datasets

```python
# Good: Select specific columns
result = await db.execute(
    select(User.id, User.email, User.username)
    .where(User.is_active == True)
    .limit(20)
)

# Bad: Select all columns
result = await db.execute(
    select(User).where(User.is_active == True)
)
```

### Migrations

- Always review auto-generated migrations
- Write descriptive migration messages
- Test migrations on staging environment
- Keep migrations backward compatible when possible

## API Guidelines

### RESTful Design

- Use appropriate HTTP methods (GET, POST, PUT, DELETE)
- Use plural nouns for resource names
- Implement proper status codes
- Use consistent response formats

```python
# GET /api/v1/users
@router.get("/users", response_model=List[UserResponse])
async def get_users(
    page: int = 1,
    size: int = 20,
    db: AsyncSession = Depends(get_database_session)
) -> List[UserResponse]:
    """Get list of users with pagination."""
    pass

# POST /api/v1/users
@router.post("/users", response_model=UserResponse, status_code=201)
async def create_user(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_database_session)
) -> UserResponse:
    """Create a new user."""
    pass
```

### Request/Response Validation

- Use Pydantic models for validation
- Include proper field validation
- Provide clear error messages
- Use response models for consistency

```python
from pydantic import BaseModel, EmailStr, validator
from typing import Optional

class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str
    full_name: Optional[str] = None
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        return v
    
    @validator('username')
    def validate_username(cls, v):
        if len(v) < 3:
            raise ValueError('Username must be at least 3 characters')
        return v
```

### Versioning

- Use URL versioning (/api/v1/, /api/v2/)
- Maintain backward compatibility when possible
- Document breaking changes
- Use semantic versioning

## Security Guidelines

### Authentication & Authorization

- Use JWT tokens for authentication
- Implement proper token expiration
- Use secure token storage
- Implement role-based access control

```python
from fastapi import Depends, HTTPException, status
from app.core.security import verify_token

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_database_session)
) -> User:
    try:
        payload = verify_token(token)
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        user = await get_user_by_id(user_id, db)
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="User not found")
        
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

### Input Validation

- Validate all input data
- Sanitize user input
- Use parameterized queries
- Implement rate limiting

```python
from fastapi import Depends, HTTPException
from app.schemas.user import UserCreate
from app.services.auth_service import AuthService

async def create_user(
    user_data: UserCreate,
    auth_service: AuthService = Depends()
) -> UserResponse:
    # Pydantic validation happens automatically
    if not auth_service.validate_password(user_data.password):
        raise HTTPException(status_code=400, detail="Password too weak")
    
    return await auth_service.create_user(user_data)
```

### Security Headers

```python
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "*.sro-app.com"]
)
```

## Testing Guidelines

### Test Structure

```
tests/
├── conftest.py              # Test configuration and fixtures
├── test_api/                # API endpoint tests
│   ├── test_auth.py
│   └── test_users.py
├── test_services/           # Service layer tests
│   └── test_auth_service.py
├── test_models/             # Model tests
│   └── test_user.py
└── test_utils/              # Utility function tests
    └── test_helpers.py
```

### Test Types

1. **Unit Tests**: Test individual functions and methods
2. **Integration Tests**: Test component interactions
3. **API Tests**: Test HTTP endpoints
4. **End-to-End Tests**: Test complete workflows

### Best Practices

- Use descriptive test names
- Use fixtures for test setup
- Mock external dependencies
- Test both success and failure cases
- Maintain >80% code coverage

```python
import pytest
from app.services.auth_service import AuthService
from app.schemas.user import UserCreate

@pytest.mark.asyncio
async def test_register_user_success(db_session):
    """Test successful user registration."""
    auth_service = AuthService(db_session)
    
    user_data = UserCreate(
        email="test@example.com",
        username="testuser",
        password="StrongPassword123!",
        full_name="Test User"
    )
    
    result = await auth_service.register_user(user_data)
    
    assert result["user"]["email"] == user_data.email
    assert result["user"]["username"] == user_data.username
    assert "access_token" in result
    assert "refresh_token" in result

@pytest.mark.asyncio
async def test_register_user_duplicate_email(db_session):
    """Test registration with duplicate email fails."""
    auth_service = AuthService(db_session)
    
    user_data = UserCreate(
        email="test@example.com",
        username="testuser",
        password="StrongPassword123!",
        full_name="Test User"
    )
    
    # First registration should succeed
    await auth_service.register_user(user_data)
    
    # Second registration should fail
    with pytest.raises(HTTPException) as exc_info:
        await auth_service.register_user(user_data)
    
    assert exc_info.value.status_code == 400
    assert "Email already registered" in str(exc_info.value.detail)
```

## Performance Guidelines

### Database Performance

- Use connection pooling
- Optimize queries with proper indexes
- Use read replicas for read-heavy operations
- Implement caching for frequently accessed data

```python
# Use database indexes
class User(Base):
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)

# Use efficient queries
async def get_active_users(db: AsyncSession, limit: int = 100):
    result = await db.execute(
        select(User.id, User.email, User.username)
        .where(User.is_active == True)
        .limit(limit)
    )
    return result.scalars().all()
```

### API Performance

- Implement pagination
- Use response compression
- Cache static responses
- Optimize JSON serialization

```python
from fastapi import Query
from typing import List

@router.get("/users")
async def get_users(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_database_session)
) -> List[UserResponse]:
    """Get users with pagination."""
    offset = (page - 1) * size
    
    result = await db.execute(
        select(User)
        .where(User.is_active == True)
        .offset(offset)
        .limit(size)
    )
    
    users = result.scalars().all()
    return [UserResponse.from_orm(user) for user in users]
```

### Memory Management

- Use generators for large datasets
- Implement proper cleanup
- Monitor memory usage
- Use connection pooling

## Documentation Guidelines

### Code Documentation

- Write docstrings for all public functions
- Include parameter descriptions
- Document return types
- Add usage examples

```python
def calculate_user_score(user_activity: Dict[str, int]) -> float:
    """Calculate user activity score.

    Args:
        user_activity: Dictionary containing user activity metrics.
            Keys: 'login_count', 'document_count', 'project_count'

    Returns:
        Calculated score between 0.0 and 100.0.

    Example:
        >>> activity = {'login_count': 10, 'document_count': 5, 'project_count': 2}
        >>> score = calculate_user_score(activity)
        >>> print(f"User score: {score}")
        User score: 85.5
    """
    # Implementation
    pass
```

### API Documentation

- Use FastAPI's automatic documentation
- Include request/response examples
- Document error responses
- Provide usage examples

### README Documentation

- Include installation instructions
- Provide quick start guide
- Document configuration options
- Include contribution guidelines

## Code Review Guidelines

### Review Checklist

- [ ] Code follows style guidelines
- [ ] Tests are included and passing
- [ ] Documentation is updated
- [ ] Security considerations are addressed
- [ ] Performance implications are considered
- [ ] Error handling is appropriate
- [ ] Logging is included where needed

### Review Process

1. Create pull request
2. Request code review from team members
3. Address feedback and make changes
4. Ensure all checks pass
5. Merge to main branch

## Monitoring and Logging

### Logging Best Practices

- Use structured logging
- Include correlation IDs
- Log at appropriate levels
- Avoid logging sensitive data

```python
import logging
import uuid

logger = logging.getLogger(__name__)

async def process_user_request(user_id: str, request_data: dict):
    correlation_id = str(uuid.uuid4())
    logger.info(
        "Processing user request",
        extra={
            "correlation_id": correlation_id,
            "user_id": user_id,
            "action": "process_request"
        }
    )
    
    try:
        # Process request
        result = await handle_request(request_data)
        logger.info(
            "Request processed successfully",
            extra={"correlation_id": correlation_id}
        )
        return result
    except Exception as e:
        logger.error(
            "Request processing failed",
            extra={
                "correlation_id": correlation_id,
                "error": str(e)
            }
        )
        raise
```

### Performance Monitoring

- Monitor API response times
- Track database query performance
- Monitor memory usage
- Set up alerts for anomalies

These guidelines help maintain code quality, security, and performance across the SRO App V2 codebase.
