# SRO App - Developer Manual

## Table of Contents
- [Introduction](#introduction)
- [Getting Started](#getting-started)
- [Project Structure](#project-structure)
- [Development Workflow](#development-workflow)
- [Frontend Development](#frontend-development)
- [Backend Development](#backend-development)
- [Database](#database)
- [Testing](#testing)
- [Deployment](#deployment)
- [Performance Optimization](#performance-optimization)
- [Contributing](#contributing)

---

## Introduction

This manual is for developers working on the SRO App. It covers setup, development workflow, coding standards, and deployment procedures.

### Technology Stack

**Frontend:**
- Next.js 14 (App Router)
- React 18
- TypeScript
- Tailwind CSS
- Zustand (state management)
- Socket.io-client (WebSocket)

**Backend:**
- Python (FastAPI/Django)
- PostgreSQL
- Redis (caching)
- WebSocket server

**DevOps:**
- Docker
- Docker Compose
- Nginx
- CI/CD (GitHub Actions)

---

## Getting Started

### Prerequisites

- Node.js >= 18.0.0
- Python >= 3.10
- PostgreSQL >= 15
- Docker & Docker Compose
- Git

### Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-org/sro-app.git
   cd sro-app
   ```

2. **Install frontend dependencies**
   ```bash
   cd frontend
   npm install
   ```

3. **Install backend dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp frontend/.env.example frontend/.env.local
   # Edit .env.local with your configuration
   ```

5. **Start development servers**
   ```bash
   # Frontend (port 3000)
   cd frontend
   npm run dev

   # Backend (port 8000)
   cd backend
   python run.py
   ```

---

## Project Structure

```
sro-app/
├── frontend/                 # Next.js frontend
│   ├── app/                 # App Router pages
│   ├── components/          # React components
│   ├── lib/                 # Utilities and helpers
│   │   ├── api/            # API clients
│   │   ├── performance/    # Performance monitoring
│   │   ├── store/          # Zustand stores
│   │   └── hooks/          # Custom React hooks
│   ├── public/              # Static assets
│   ├── styles/              # Global styles
│   ├── __tests__/           # Unit tests
│   ├── e2e/                 # E2E tests
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── next.config.ts
│   ├── package.json
│   └── tsconfig.json
├── backend/                 # Python backend
│   ├── app/                 # FastAPI/Django app
│   ├── core_system/         # Core system logic
│   ├── plugins/             # Plugin system
│   ├── tests/               # Backend tests
│   ├── requirements.txt
│   └── Dockerfile
├── scripts/                 # Utility scripts
│   ├── backup.sh
│   └── backup-entrypoint.sh
├── docs/                    # Documentation
├── docker-compose.yml
└── README.md
```

---

## Development Workflow

### Branching Strategy

- **main**: Production-ready code
- **develop**: Integration branch
- **feature/**: New features
- **bugfix/**: Bug fixes
- **hotfix/**: Critical production fixes

### Git Workflow

1. Create feature branch from `develop`
   ```bash
   git checkout develop
   git pull
   git checkout -b feature/your-feature-name
   ```

2. Make changes and commit
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   ```

3. Push and create PR
   ```bash
   git push origin feature/your-feature-name
   ```

4. Code review and merge to `develop`

5. Deploy to staging from `develop`

6. Merge to `main` for production

### Commit Message Convention

Follow Conventional Commits:
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `style:` Code style changes (formatting)
- `refactor:` Code refactoring
- `test:` Adding or updating tests
- `chore:` Maintenance tasks

---

## Frontend Development

### Component Structure

```typescript
// components/ui/button.tsx
import { cn } from "@/lib/utils";

interface ButtonProps {
  variant?: "primary" | "secondary" | "ghost";
  size?: "sm" | "md" | "lg";
  children: React.ReactNode;
  onClick?: () => void;
}

export function Button({ variant = "primary", size = "md", children, onClick }: ButtonProps) {
  return (
    <button
      className={cn(
        "px-4 py-2 rounded-md font-medium transition-colors",
        variant === "primary" && "bg-blue-600 text-white hover:bg-blue-700",
        variant === "secondary" && "bg-gray-200 text-gray-900 hover:bg-gray-300",
        size === "sm" && "text-sm px-3 py-1",
        size === "lg" && "text-lg px-6 py-3"
      )}
      onClick={onClick}
    >
      {children}
    </button>
  );
}
```

### State Management with Zustand

```typescript
// lib/store/project-store.ts
import { create } from "zustand";
import { devtools, persist } from "zustand/middleware";

interface ProjectState {
  projects: Project[];
  currentProject: Project | null;
  isLoading: boolean;
  error: string | null;
  setProjects: (projects: Project[]) => void;
  setCurrentProject: (project: Project | null) => void;
}

export const useProjectStore = create<ProjectState>()(
  devtools(
    persist(
      (set) => ({
        projects: [],
        currentProject: null,
        isLoading: false,
        error: null,
        setProjects: (projects) => set({ projects }),
        setCurrentProject: (project) => set({ currentProject: project }),
      }),
      { name: "sro-app-projects" }
    )
  )
);
```

### API Integration

```typescript
// lib/api/auth.ts
import axios from "axios";

const apiClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

export const authApi = {
  async login(credentials: LoginCredentials) {
    const response = await apiClient.post("/auth/login", credentials);
    return response.data;
  },
  
  async logout() {
    await apiClient.post("/auth/logout");
  },
  
  async getCurrentUser() {
    const response = await apiClient.get("/auth/me");
    return response.data;
  },
};
```

### WebSocket Integration

```typescript
// lib/websocket.ts
export class WebSocketClient {
  private ws: WebSocket | null = null;
  
  connect(url: string): Promise<void> {
    return new Promise((resolve, reject) => {
      this.ws = new WebSocket(url);
      this.ws.onopen = () => {
        console.log("WebSocket connected");
        resolve();
      };
      this.ws.onerror = (error) => {
        console.error("WebSocket error:", error);
        reject(error);
      };
    });
  }
  
  send(message: WebSocketMessage): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    }
  }
}
```

### Styling with Tailwind CSS

```typescript
// Use utility classes for styling
<div className="flex items-center justify-between p-4 bg-white rounded-lg shadow-md">
  <h2 className="text-xl font-semibold text-gray-900">Title</h2>
  <Button variant="primary">Action</Button>
</div>

// Responsive design
<div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
  {items.map(item => <Card key={item.id} {...item} />)}
</div>
```

---

## Backend Development

### API Structure

```python
# app/api/routes.py
from fastapi import APIRouter, Depends
from app.core.auth import get_current_user

router = APIRouter()

@router.get("/projects")
async def get_projects(current_user = Depends(get_current_user)):
    return await project_service.get_user_projects(current_user.id)

@router.post("/projects")
async def create_project(project: ProjectCreate, current_user = Depends(get_current_user)):
    return await project_service.create_project(project, current_user.id)
```

### Database Models

```python
# app/models/project.py
from sqlalchemy import Column, Integer, String, DateTime
from app.database import Base

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer, nullable=False)
```

### WebSocket Server

```python
# app/websocket/server.py
from fastapi import WebSocket

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            # Process message
            await websocket.send_json({"status": "processed"})
    except WebSocketDisconnect:
        print("Client disconnected")
```

---

## Database

### Schema Management

```sql
-- migrations/001_initial.sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE projects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    user_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Running Migrations

```bash
# Using Alembic
alembic upgrade head

# Create new migration
alembic revision --autogenerate -m "description"
```

---

## Testing

### Unit Tests (Frontend)

```typescript
// __tests__/components/button.test.tsx
import { render, screen } from "@testing-library/react";
import { Button } from "@/components/ui/button";

describe("Button", () => {
  it("renders with correct text", () => {
    render(<Button>Click me</Button>);
    expect(screen.getByText("Click me")).toBeInTheDocument();
  });

  it("calls onClick when clicked", () => {
    const handleClick = jest.fn();
    render(<Button onClick={handleClick}>Click me</Button>);
    screen.getByText("Click me").click();
    expect(handleClick).toHaveBeenCalledTimes(1);
  });
});
```

### Unit Tests (Backend)

```python
# tests/test_api.py
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_project():
    response = client.post("/projects", json={
        "name": "Test Project",
        "description": "Test Description"
    })
    assert response.status_code == 200
    assert response.json()["name"] == "Test Project"
```

### E2E Tests

```typescript
// e2e/dashboard.spec.ts
import { test, expect } from "@playwright/test";

test("should display dashboard", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: /dashboard/i })).toBeVisible();
});
```

### Running Tests

```bash
# Frontend unit tests
npm test
npm run test:coverage

# Frontend E2E tests
npm run test:e2e
npm run test:e2e:ui

# Backend tests
pytest
pytest --coverage
```

---

## Deployment

### Docker Deployment

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Production Build

```bash
# Frontend
cd frontend
npm run build
npm run start

# Backend
cd backend
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

### Environment Variables

**Frontend (.env.local):**
```env
NEXT_PUBLIC_API_URL=https://api.example.com
NEXT_PUBLIC_WS_URL=wss://api.example.com/ws
```

**Backend (.env):**
```env
DATABASE_URL=postgresql://user:password@localhost:5432/sro_app
SECRET_KEY=your-secret-key
REDIS_URL=redis://localhost:6379
```

---

## Performance Optimization

### Code Splitting

```typescript
// Dynamic imports for heavy components
const HeavyComponent = dynamic(() => import("./HeavyComponent"), {
  loading: () => <Spinner />,
  ssr: false
});
```

### Image Optimization

```typescript
// Use next/image for optimized images
import Image from "next/image";

<Image
  src="/logo.png"
  alt="Logo"
  width={200}
  height={100}
  priority
/>
```

### Caching Strategy

```typescript
// lib/performance/cache.ts
export const cacheManager = new CacheManager({
  defaultTtl: 5 * 60 * 1000, // 5 minutes
});

// Use cache
const cachedData = await cacheManager.getOrSet("key", async () => {
  return await fetchData();
});
```

### Bundle Analysis

```bash
# Analyze bundle size
ANALYZE=true npm run build
```

---

## Contributing

### Code Review Guidelines

- Review for code quality and best practices
- Ensure tests are included
- Check for security vulnerabilities
- Verify documentation updates

### Coding Standards

- Use TypeScript strict mode
- Follow Prettier formatting
- Write descriptive commit messages
- Add comments for complex logic
- Keep functions small and focused

### Pull Request Checklist

- [ ] Code follows project style guidelines
- [ ] Self-reviewed the code
- [ ] Commented complex logic
- [ ] Updated documentation
- [ ] Added/updated tests
- [ ] All tests pass
- [ ] No linting errors
- [ ] No console.log in production code

---

## Troubleshooting

### Common Issues

**Module not found errors:**
```bash
rm -rf node_modules package-lock.json
npm install
```

**TypeScript errors:**
```bash
npx tsc --noEmit
```

**Docker build failures:**
```bash
docker system prune -a
docker-compose build --no-cache
```

---

## Resources

### Documentation
- [Next.js Documentation](https://nextjs.org/docs)
- [React Documentation](https://react.dev)
- [TypeScript Documentation](https://www.typescriptlang.org/docs)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)

### Internal Resources
- API Documentation: `/docs/API.md`
- User Manual: `/docs/USER_MANUAL.md`
- Admin Manual: `/docs/ADMIN_MANUAL.md`

---

## Version History

- **v1.0.0** - Initial release
- **v1.1.0** - Added real-time features
- **v1.2.0** - Performance optimizations
