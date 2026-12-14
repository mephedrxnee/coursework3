# api_client.py
import requests
import time
from datetime import datetime, timedelta
from config import OPENSKY_CLIENT_ID, OPENSKY_CLIENT_SECRET

TOKEN_URL = "https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token"
TOKEN_REFRESH_MARGIN = 30


class TokenManager:
    """Класс для управления OAuth2 токеном OpenSky Network."""

    def __init__(self):
        self.token = None
        self.expires_at = None

    def get_token(self) -> str:
        """Возвращает валидный токен, обновляя его при необходимости."""
        if self.token and self.expires_at and datetime.now() < self.expires_at:
            return self.token
        return self._refresh()

    def _refresh(self) -> str:
        """Запрашивает новый токен у сервера авторизации."""
        r = requests.post(
            TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": OPENSKY_CLIENT_ID,
                "client_secret": OPENSKY_CLIENT_SECRET,
            },
        )
        r.raise_for_status()
        data = r.json()
        self.token = data["access_token"]
        expires_in = data.get("expires_in", 1800)
        self.expires_at = datetime.now() + timedelta(seconds=expires_in - TOKEN_REFRESH_MARGIN)
        return self.token

    def headers(self) -> dict:
        """Возвращает заголовки авторизации для запросов."""
        return {"Authorization": f"Bearer {self.get_token()}"}


class NominatimAPI:
    """Класс для получения географических координат (bounding box) стран."""

    def get_coordinates(self, country_name: str) -> list[float] | None:
        """
        Возвращает bounding box страны.
        Формат: [min_lat, max_lat, min_lon, max_lon]
        """
        url = "https://nominatim.openstreetmap.org/search"
        params = {"q": country_name, "format": "json"}
        headers = {"User-Agent": "StudentCourseworkApp/1.0 (student@example.com)"}

        try:
            response = requests.get(url, params=params, headers=headers)
            response.raise_for_status()
            data = response.json()
            if not data:
                return None

            bbox = data[0]["boundingbox"]
            time.sleep(1)  # Пауза для соблюдения лимитов Nominatim
            return [float(coord) for coord in bbox]
        except requests.exceptions.RequestException as e:
            print(f"Ошибка Nominatim для {country_name}: {e}")
            return None


class OpenSkyAPI:
    """Класс для получения данных о самолетах."""

    def __init__(self):
        self.token_manager = TokenManager()

    def get_airplanes(self, bbox: list[float]) -> list[dict]:
        """Возвращает список самолетов в заданных координатах."""
        if not bbox or len(bbox) != 4:
            return []

        url = "https://opensky-network.org/api/states/all"
        params = {
            "lamin": bbox[0], "lamax": bbox[1],
            "lomin": bbox[2], "lomax": bbox[3],
        }

        try:
            response = requests.get(url, params=params, headers=self.token_manager.headers(), timeout=15)
            response.raise_for_status()
            data = response.json()

            states = data.get("states", [])
            if not states:
                return []

            airplanes = []
            for state in states:
                # Индексы согласно документации API
                airplanes.append({
                    "callsign": state[1].strip() if state[1] else "Unknown",
                    "origin_country": state[2],
                    "velocity": state[9] if state[9] is not None else 0.0,
                    "altitude": state[13] if state[13] is not None else 0.0
                })
            return airplanes
        except requests.exceptions.RequestException as e:
            print(f"Ошибка OpenSky API: {e}")
            return []