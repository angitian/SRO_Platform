# Troubleshooting Guide

## Common Issues

### Cannot decrypt student data
**Problem:** Student names show as "🔒 Locked"
**Solution:**
1. Check if encryption key is imported
2. Go to Key Management
3. Import your teacher key file
4. Refresh the page

### Cannot access other classrooms
**Problem:** Teacher cannot see students in other classrooms
**Solution:**
1. Check if school mode is enabled
2. Contact school admin to enable school mode
3. Or ask admin to assign you to additional classrooms

### Curriculum import fails
**Problem:** Error when importing curriculum standards
**Solution:**
1. Check file format (CSV for OBEC, JSON for MOE)
2. Verify file encoding (UTF-8)
3. Check required columns exist
4. Contact admin if issue persists

### Analytics not loading
**Problem:** Analytics dashboard shows no data
**Solution:**
1. Check if course has student performance data
2. Verify assessments are uploaded
3. Check browser console for errors
4. Contact support if issue persists

### Performance issues
**Problem:** Application is slow
**Solution:**
1. Check internet connection
2. Clear browser cache
3. Try different browser
4. Contact support if issue persists

---

## KRU Plugin Specific Issues

### Sidebar not showing
**Problem:** KruSidebar does not appear on KRU pages
**Solution:**
1. Verify you are on a KRU plugin page (`/plugins/kru/*`)
2. Check that `KruLayout` component wraps the page content
3. Refresh the page (F5)
4. Check browser console for React render errors
5. If using custom layout, ensure `<KruSidebar>` is imported and rendered

### Analytics shows "Loading..." forever
**Problem:** DB Dashboard hard stats never load
**Solution:**
1. Check URL has `course` query parameter (e.g., `?course=uuid`)
2. Verify the course ID is valid in the database
3. Check backend API is running: `curl http://localhost:8000/api/v1/analytics/hard-stats/{course_id}`
4. Check browser Network tab for 404/500 errors
5. If no student data exists for the course, upload performance data first

### Course card click does nothing
**Problem:** Clicking course card does not navigate to workspace
**Solution:**
1. Check that `onClick` handler is attached to the card
2. Verify `course.id` is a valid UUID string
3. Check browser console for JavaScript errors
4. Ensure Next.js router is properly initialized
5. Try direct navigation: `/plugins/kru/workspace?course={course_id}`

### Upload not working
**Problem:** File upload fails or shows no response
**Solution:**
1. Check file size < 10MB (limit for most uploads)
2. Verify file type: PDF, DOCX, PPTX, CSV, XLSX only
3. Check file is not corrupted (try opening locally)
4. Verify backend upload endpoint is reachable
5. Check CORS headers if frontend and backend are on different origins

---

## Backend Issues

### 500 Internal Server Error
**Problem:** API returns 500 for all requests
**Solution:**
1. Check database connection: verify `DATABASE_URL` env var
2. Check PostgreSQL is running: `docker-compose ps postgresql`
3. Check backend logs: `docker-compose logs backend`
4. Verify migrations are up to date: `alembic current`
5. Run migrations: `alembic upgrade head`

### 401 Unauthorized on all API calls
**Problem:** All authenticated endpoints return 401
**Solution:**
1. Check JWT secret key matches between env vars
2. Verify token is not expired (default 30 minutes)
3. Check `Authorization` header format: `Bearer <token>`
4. Ensure user account is active (`is_active=True`)
5. Try logging out and logging back in

### RBAC permission denied (403)
**Problem:** User gets 403 on endpoints they should access
**Solution:**
1. Check user role in database (`users.role` column)
2. Verify school mode setting if accessing cross-classroom data
3. Check if user is assigned to the correct classroom
4. For admin endpoints, verify `is_superuser=True`
5. Review audit logs for role changes

---

## Database Issues

### Migration fails
**Problem:** `alembic upgrade head` fails
**Solution:**
1. Check migration file syntax errors
2. Verify database is accessible
3. Check for conflicting migrations (same revision)
4. Try `alembic downgrade -1` then `alembic upgrade head`
5. As last resort, stamp head: `alembic stamp head` (loses data)

### Connection pool exhausted
**Problem:** "QueuePool limit reached" error
**Solution:**
1. Increase `max_connections` in PostgreSQL config
2. Increase SQLAlchemy pool size in `database.py`
3. Check for connection leaks (unclosed sessions)
4. Restart backend to reset connections
