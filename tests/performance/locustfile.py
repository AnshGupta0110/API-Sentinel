from locust import HttpUser, task, between

class APIPerfUser(HttpUser):
    wait_time = between(1,2)

    @task(5)
    def list_products(self):
        self.client.get('/products')

    @task(1)
    def health(self):
        self.client.get('/health')