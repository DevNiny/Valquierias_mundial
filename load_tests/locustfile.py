import os
import random
import re
import threading
from itertools import count

from locust import HttpUser, between, task


CSRF_PATTERN = re.compile(r'name="csrfmiddlewaretoken" value="([^"]+)"')
PREDICTION_LINK_PATTERN = re.compile(r'href="/partidos/(\d+)/pronostico/"')
USER_COUNTER = count(1)
USER_COUNTER_LOCK = threading.Lock()


def csrf_token(response):
    match = CSRF_PATTERN.search(response.text)
    return match.group(1) if match else None


class ParticipantUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        user_count = int(os.environ.get("LOAD_TEST_USERS", "40"))
        prefix = os.environ.get("LOAD_TEST_PREFIX", "carga")
        password = os.environ.get("LOAD_TEST_PASSWORD", "CargaValquirias2026!")

        with USER_COUNTER_LOCK:
            sequence = next(USER_COUNTER)
        user_number = ((sequence - 1) % user_count) + 1
        self.email = f"{prefix}{user_number:02d}@loadtest.local"
        self.password = password
        self.prediction_ids = []

        with self.client.get("/login/", name="/login/ [form]", catch_response=True) as response:
            token = csrf_token(response)
            if not token:
                response.failure("No se encontro token CSRF en login.")
                return

        with self.client.post(
            "/login/",
            data={
                "username": self.email,
                "password": self.password,
                "csrfmiddlewaretoken": token,
            },
            headers={"Referer": f"{self.host}/login/"},
            name="/login/ [submit]",
            catch_response=True,
        ) as response:
            if response.status_code != 200 or "/login/" in response.url:
                response.failure(f"No fue posible iniciar sesion con {self.email}.")

        self.load_prediction_targets()

    def load_prediction_targets(self):
        response = self.client.get("/partidos/?pronostico=pending", name="/partidos/ [pendientes]")
        self.prediction_ids = PREDICTION_LINK_PATTERN.findall(response.text)

    @task(4)
    def navigate_dashboard(self):
        self.client.get("/panel/", name="/panel/")

    @task(3)
    def navigate_matches(self):
        filter_name = random.choice(("all", "pending", "predicted"))
        suffix = "" if filter_name == "all" else f"?pronostico={filter_name}"
        self.client.get(f"/partidos/{suffix}", name=f"/partidos/ [{filter_name}]")

    @task(3)
    def navigate_ranking(self):
        self.client.get("/ranking/", name="/ranking/")

    @task(5)
    def refresh_live_ranking(self):
        self.client.get(
            "/ranking/en-vivo/",
            headers={"X-Requested-With": "XMLHttpRequest"},
            name="/ranking/en-vivo/",
        )

    @task(2)
    def create_or_edit_prediction(self):
        if not self.prediction_ids:
            self.load_prediction_targets()
        if not self.prediction_ids:
            return

        match_id = random.choice(self.prediction_ids)
        path = f"/partidos/{match_id}/pronostico/"
        with self.client.get(path, name="/partidos/[id]/pronostico/ [form]", catch_response=True) as response:
            token = csrf_token(response)
            if not token:
                response.failure("El partido ya no admite pronostico o falta CSRF.")
                self.prediction_ids = []
                return

        self.client.post(
            path,
            data={
                "csrfmiddlewaretoken": token,
                "predicted_home_score": random.randint(0, 4),
                "predicted_away_score": random.randint(0, 4),
            },
            headers={"Referer": f"{self.host}{path}"},
            name="/partidos/[id]/pronostico/ [guardar]",
        )
