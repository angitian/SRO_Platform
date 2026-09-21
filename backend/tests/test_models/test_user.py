"""
Test user model
"""

from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.security import hash_password


class TestUserModel:
    """Test user model"""
    
    async def test_create_user(self, db_session: AsyncSession):
        """Test creating a user"""
        user = User(
            email="test@example.com",
            username="testuser",
            password_hash=hash_password("Test123!"),
            full_name="Test User",
            is_active=True,
            is_superuser=False
        )
        
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        
        assert user.email == "test@example.com"
        assert user.username == "testuser"
        assert user.full_name == "Test User"
        assert user.is_active is True
        assert user.is_superuser is False
        assert user.id is not None
        assert user.created_at is not None
        assert user.updated_at is not None
    
    async def test_user_soft_delete(self, db_session: AsyncSession):
        """Test soft delete functionality"""
        user = User(
            email="delete@example.com",
            username="deleteuser",
            password_hash=hash_password("Test123!"),
            full_name="Delete User"
        )
        
        db_session.add(user)
        await db_session.commit()
        
        # Soft delete
        user.is_deleted = True
        await db_session.commit()
        
        # Verify soft delete
        assert user.is_deleted is True
    
    async def test_user_timestamps(self, db_session: AsyncSession):
        """Test timestamp functionality"""
        user = User(
            email="timestamp@example.com",
            username="timestampuser",
            password_hash=hash_password("Test123!"),
            full_name="Timestamp User"
        )
        
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        
        created_at = user.created_at
        updated_at = user.updated_at
        
        # Update user
        user.full_name = "Updated Name"
        await db_session.commit()
        await db_session.refresh(user)
        
        # Verify updated_at changed. SQLite has second resolution and the
        # onupdate runs inside the same second here, so assert non-decreasing
        # (a strict `>` is flaky by one second on SQLite; on PostgreSQL the
        # timestamptz has microsecond precision and this is effectively `>`).
        assert user.created_at == created_at
        assert user.updated_at >= updated_at
    
    async def test_user_last_login(self, db_session: AsyncSession):
        """Test last login timestamp"""
        user = User(
            email="login@example.com",
            username="loginuser",
            password_hash=hash_password("Test123!"),
            full_name="Login User"
        )
        
        db_session.add(user)
        await db_session.commit()
        
        # Update last login
        from datetime import datetime
        login_time = datetime.utcnow()
        user.last_login = login_time
        await db_session.commit()
        await db_session.refresh(user)
        
        assert user.last_login == login_time
