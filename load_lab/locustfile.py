import uuid

from locust import HttpUser, SequentialTaskSet, between, task


class PublishAndRead(SequentialTaskSet):
    @task
    def publish(self):
        self.post_id = None
        post = {
            "author": self.user.username,
            "title": f"Post {uuid.uuid4()}",
            "content": "Published by Locust",
        }
        with self.client.post("/posts", json=post, catch_response=True) as response:
            if response.status_code != 201:
                response.failure(f"Expected 201, received {response.status_code}")
            else:
                try:
                    post_id = response.json()["id"]
                    if type(post_id) is not int:
                        raise TypeError("id must be an integer")
                except (KeyError, TypeError, ValueError):
                    response.failure("Response has no integer post id")
                else:
                    self.post_id = post_id

        if self.post_id is None:
            self.interrupt(reschedule=False)

    @task
    def read_published_post(self):
        with self.client.get(
            f"/posts/{self.post_id}", name="/posts/[id]", catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"Expected 200, received {response.status_code}")
            else:
                try:
                    post = response.json()
                    if post["id"] != self.post_id or post["author"] != self.user.username:
                        response.failure("Response does not match the published post")
                except (KeyError, TypeError, ValueError):
                    response.failure("Response has no post id or author")
        self.interrupt(reschedule=False)


class BlogUser(HttpUser):
    host = "http://127.0.0.1:5000"
    wait_time = between(1, 2)
    tasks = {PublishAndRead: 1}

    def on_start(self):
        self.username = f"user_{uuid.uuid4()}"

    @task(5)
    def read_all_posts(self):
        self.client.get("/posts")

    @task(3)
    def read_first_post(self):
        self.client.get("/posts/1")
