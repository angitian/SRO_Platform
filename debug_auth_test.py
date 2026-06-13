#!/usr/bin/env python3
"""
Debug authentication test to isolate the issue
"""

import tempfile
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.models.base import Base
from app.models.user import User

def debug_auth_test():
    """Debug authentication flow step by step"""
    
    # Create temp database
    db_fd, db_path = tempfile.mkstemp(suffix='.db')
    os.close(db_fd)
    
    try:
        # Create engine and session
        engine = create_engine(f'sqlite:///{db_path}', connect_args={'check_same_thread': False})
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        # Create tables
        Base.metadata.create_all(engine)
        
        # Override database dependency
        def override_get_db():
            db = SessionLocal()
            try:
                yield db
            finally:
                db.close()
        
        from app.api.deps import get_database_session
        app.dependency_overrides[get_database_session] = override_get_db
        
        # Create test client
        client = TestClient(app)
        
        print("=== DEBUG AUTH TEST ===")
        
        # Step 1: Register user
        print("\n1. Registering user...")
        register_response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "debug@example.com",
                "username": "debug",
                "full_name": "Debug User",
                "password": "Test123!"
            }
        )
        print(f"Register status: {register_response.status_code}")
        if register_response.status_code != 201:
            print(f"Register response: {register_response.json()}")
            return
        
        print("Register successful!")
        
        # Step 2: Check database directly
        print("\n2. Checking database directly...")
        db = SessionLocal()
        users = db.query(User).all()
        print(f"Users in database: {len(users)}")
        for user in users:
            print(f"User: {user.email}, {user.username}, active: {user.is_active}")
        db.close()
        
        # Step 3: Login
        print("\n3. Logging in...")
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "identifier": "debug@example.com",
                "password": "Test123!"
            }
        )
        print(f"Login status: {login_response.status_code}")
        print(f"Login response: {login_response.json()}")
        
        # Step 4: Check database after login
        print("\n4. Checking database after login...")
        db = SessionLocal()
        users = db.query(User).all()
        print(f"Users in database: {len(users)}")
        for user in users:
            print(f"User: {user.email}, {user.username}, active: {user.is_active}")
        db.close()
        
        app.dependency_overrides.clear()
        
    finally:
        os.unlink(db_path)

if __name__ == "__main__":
    debug_auth_test()
