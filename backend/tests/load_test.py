from locust import HttpUser, task, between

class SROUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        # Login
        response = self.client.post("/api/v1/auth/login", json={
            "email": "test@example.com",
            "password": "password"
        })
        self.token = response.json()["access_token"]
    
    @task(3)
    def get_courses(self):
        self.client.get("/api/v1/courses", headers={
            "Authorization": f"Bearer {self.token}"
        })
    
    @task(2)
    def get_students(self):
        self.client.get("/api/v1/students", headers={
            "Authorization": f"Bearer {self.token}"
        })
    
    @task(1)
    def get_analytics(self):
        self.client.get("/api/v1/analytics/hard-stats/course-id", headers={
            "Authorization": f"Bearer {self.token}"
        })
