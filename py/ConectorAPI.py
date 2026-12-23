"""Cliente HTTP da Google Places API (New)."""

import os
from pathlib import Path
from urllib.parse import quote

import requests
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


class PlacesAPIError(Exception):
    """Erro de comunicação ou resposta da Places API."""


class GooglePlacesClient:
    BASE_URL = "https://places.googleapis.com/v1/places"
    TEXT_SEARCH_URL = f"{BASE_URL}:searchText"

    TEXT_FIELD_MASK = ",".join([
        "places.id",
        "places.displayName",
        "places.formattedAddress",
        "places.rating",
        "places.userRatingCount",
        "places.nationalPhoneNumber",
        "places.websiteUri",
        "places.googleMapsUri",
    ])

    DETAILS_FIELD_MASK = ",".join([
        "id",
        "displayName",
        "formattedAddress",
        "rating",
        "userRatingCount",
        "nationalPhoneNumber",
        "websiteUri",
        "googleMapsUri",
    ])

    def __init__(self):
        self.api_key = os.getenv("GOOGLE_MAPS_API_KEY")
        if not self.api_key or self.api_key == "COLOQUE_SUA_DEMO_KEY_AQUI":
            raise ValueError(
                "Google Maps API Key não encontrada. Configure o arquivo .env."
            )

        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
        })

    @staticmethod
    def _normalizar(place):
        display_name = place.get("displayName") or {}
        return {
            "place_id": place.get("id"),
            "nome": display_name.get("text", "Sem nome"),
            "endereco": place.get("formattedAddress"),
            "estrelas": place.get("rating"),
            "num_avaliacoes": place.get("userRatingCount"),
            "telefone": place.get("nationalPhoneNumber"),
            "site": place.get("websiteUri"),
            "link_maps": place.get("googleMapsUri"),
        }

    @staticmethod
    def _tratar_resposta(response):
        try:
            data = response.json()
        except ValueError as erro:
            raise PlacesAPIError("O Google retornou JSON inválido.") from erro

        if not response.ok:
            api_error = data.get("error", {}) if isinstance(data, dict) else {}
            message = api_error.get("message", response.text)
            raise PlacesAPIError(f"HTTP {response.status_code}: {message}")
        return data

    def buscar_por_texto(self, consulta, limite=20):
        if not isinstance(consulta, str) or not consulta.strip():
            raise ValueError("A consulta não pode ficar vazia.")
        try:
            limite = int(limite)
        except (TypeError, ValueError) as erro:
            raise ValueError("Limite precisa ser inteiro.") from erro
        limite = max(1, min(limite, 20))

        headers = {"X-Goog-FieldMask": self.TEXT_FIELD_MASK}
        payload = {
            "textQuery": consulta.strip(),
            "pageSize": limite,
            "languageCode": "pt-BR",
            "regionCode": "BR",
        }
        try:
            response = self.session.post(
                self.TEXT_SEARCH_URL,
                headers=headers,
                json=payload,
                timeout=30,
            )
        except requests.RequestException as erro:
            raise PlacesAPIError(f"Falha de conexão com Google Places: {erro}") from erro

        data = self._tratar_resposta(response)
        return [self._normalizar(place) for place in data.get("places", [])]

    def buscar_por_id(self, place_id):
        if not isinstance(place_id, str) or not place_id.strip():
            raise ValueError("Place ID inválido.")
        safe_id = quote(place_id.strip(), safe="")
        url = f"{self.BASE_URL}/{safe_id}"
        headers = {"X-Goog-FieldMask": self.DETAILS_FIELD_MASK}
        try:
            response = self.session.get(url, headers=headers, timeout=30)
        except requests.RequestException as erro:
            raise PlacesAPIError(f"Falha ao consultar detalhes: {erro}") from erro
        data = self._tratar_resposta(response)
        return self._normalizar(data)
