# SRO App V2 - Development Setup Guide

## Prerequisites

- Python 3.9+
- PostgreSQL 12+
- Redis (optional, for caching)
- Git

## Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/sro-app/sro-app-v2.git
cd sro-app-v2
```

### 2. Setup Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
# Backend dependencies
cd backend
pip install -r requirements.txt

# Development dependencies
pip install -r requirements-dev.txt
```

### 4. Environment Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit environment variables
nano .env
```

#### Environment Variables

```bash
# Application Settings
APP_NAME=SRO App V2
APP_VERSION=2.0.0
DEBUG=true

# Database Settings
DATABASE_URL=postgresql://postgres:password@localhost:5432/sro_app_v2
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_USER=postgres
DATABASE_PASSWORD=password
DATABASE_NAME=sro_app_v2

# Database Pool Settings
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=3600

# Security Settings
SECRET_KEY=your-secret-key-change-in-production-use-strong-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS Settings
ALLOWED_ORIGINS=["http://localhost:3000", "http://localhost:8000"]

# AI Model Settings (Optional)
OPENAI_API_KEY=your-openai-api-key
ANTHROPIC_API_KEY=your-anthropic-api-key

# Redis Settings (Optional)
REDIS_URL=redis://localhost:6379/0
```

### 5. Database Setup

```bash
# Create database
createdb sro_app_v2

# Run migrations
alembic upgrade head

# Or create tables directly (for development)
python -c "from app.config.database import create_tables; import asyncio; asyncio.run(create_tables())"
```

### 6. Start Development Server

```bash
# Start FastAPI server
# จำกัด --reload-dir เฉพาะเพื่อไม่ให้ reload ตอน SQLite WAL files
uvicorn app.main:app --reload --reload-dir app --reload-dir plugins --reload-dir core_system --host 0.0.0.0 --port 8000

# Or using the start script
python start.py
```

### 7. Verify Installation

Open your browser and navigate to:
- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

## Development Workflow

### Code Structure

```
sro-app-v2/
├── backend/
│   ├── app/
│   │   ├── api/          # API endpoints
│   │   ├── core/         # Core functionality (security, config)
│   │   ├── models/       # Database models
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # Business logic
│   │   ├── utils/        # Utility functions
│   │   └── main.py       # FastAPI application
│   ├── tests/            # Test files
│   ├── alembic/          # Database migrations
│   └── requirements.txt  # Dependencies
├── frontend/             # Frontend application (if any)
└── docs/                 # Documentation
```

### Running Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_auth.py

# Run with coverage
pytest --cov=app --cov-report=html

# Run with verbose output
pytest -v
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Description of changes"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1

# View migration history
alembic history
```

### Code Quality

```bash
# Format code
black app/
isort app/

# Lint code
flake8 app/
pylint app/

# Type checking
mypy app/
```

## Development Guidelines

### 1. Code Style

- Use Black for code formatting
- Follow PEP 8 style guide
- Use type hints for all functions
- Write descriptive docstrings

### 2. Database

- Use Alembic for all schema changes
- Always write migrations for model changes
- Use async database operations
- Follow SQLAlchemy best practices

### 3. API Design

- Use Pydantic for request/response validation
- Follow RESTful conventions
- Include proper error handling
- Add comprehensive API documentation

### 4. Testing

- Write unit tests for all business logic
- Write integration tests for API endpoints
- Use pytest fixtures for test setup
- Maintain >80% code coverage

### 5. Security

- Never commit secrets to version control
- Use environment variables for configuration
- Validate all input data
- Implement proper authentication and authorization

## Common Development Tasks

### Adding New API Endpoint

1. Create Pydantic schemas in `app/schemas/`
2. Implement business logic in `app/services/`
3. Add endpoint in `app/api/v1/`
4. Write tests in `tests/test_api/`
5. Update API documentation

### Adding New Database Model

1. Define model in `app/models/`
2. Create migration: `alembic revision --autogenerate -m "Add new model"`
3. Apply migration: `alembic upgrade head`
4. Create Pydantic schemas
5. Implement CRUD operations

### Adding New Service

1. Create service class in `app/services/`
2. Implement business logic
3. Add dependency injection
4. Write unit tests
5. Update documentation

## Debugging

### Logging

```python
import logging

logger = logging.getLogger(__name__)

logger.info("Information message")
logger.warning("Warning message")
logger.error("Error message")
```

### Database Debugging

```python
# Enable SQLAlchemy logging
import logging
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)
```

### API Debugging

```bash
# Start with debug logging
uvicorn app.main:app --reload --reload-dir app --reload-dir plugins --reload-dir core_system --log-level debug

# Use curl for testing
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"identifier": "test@example.com", "password": "password"}'
```

## Performance Optimization

### Database

- Use database indexes for frequently queried columns
- Optimize queries with proper joins
- Use connection pooling
- Monitor query performance

### API

- Implement caching where appropriate
- Use pagination for large datasets
- Optimize response payloads
- Monitor API response times

## Troubleshooting

### Common Issues

1. **Database Connection Errors**
   - Check PostgreSQL is running
   - Verify connection string
   - Check database exists

2. **Import Errors**
   - Activate virtual environment
   - Install dependencies: `pip install -r requirements.txt`
   - Check PYTHONPATH

3. **Migration Issues**
   - Check Alembic configuration
   - Verify database connection
   - Review migration files

4. **Test Failures**
   - Check test database setup
   - Verify fixtures are working
   - Review test configuration

### Getting Help

- Check GitHub Issues: https://github.com/sro-app/sro-app-v2/issues
- Review documentation: https://docs.sro-app.com
- Contact development team: dev@sro-app.com

## Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/new-feature`
3. Make changes and commit
4. Push to branch: `git push origin feature/new-feature`
5. Create Pull Request

### Pull Request Guidelines

- Include tests for new features
- Update documentation
- Follow code style guidelines
- Ensure all tests pass
- Add descriptive commit messages

## Deployment

### Development Deployment

```bash
# Using Docker
docker-compose up -d

# Manual deployment
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Production Deployment

See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for detailed production deployment instructions.
