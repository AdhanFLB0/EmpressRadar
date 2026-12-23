"""Cliente da Google Places API (New). Não persiste conteúdo da API."""

import os
from pathlib import Path
from urllib.parse import quote

import requests
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


class PlacesAPIError(RuntimeError):
    """Falha retornada pela Google Places API ou pela conexão HTTP."""


class GooglePlacesClient:
    BASE_URL = "https://places.googleapis.com/v1/places"
    TEXT_SEARCH_URL = f"{BASE_URL}:searchText"

    TEXT_FIELD_MASK = ",".join((
        "places.id",
        "places.displayName",
        "places.formattedAddress",
        "places.rating",
        "places.userRatingCount",
        "places.nationalPhoneNumber",
        "places.websiteUri",
        "places.googleMapsUri",
        "nextPageToken",
    ))
    DETAILS_FIELD_MASK = ",".join((
        "id", "displayName", "formattedAddress", "rating",
        "userRatingCount", "nationalPhoneNumber", "websiteUri",
        "googleMapsUri",
    ))

    def __init__(self, api_key=None, session=None, timeout=30):
        self.api_key = api_key or os.getenv("GOOGLE_MAPS_API_KEY")
        if not self.api_key or self.api_key == "COLOQUE_SUA_DEMO_KEY_AQUI":
            raise ValueError("Configure GOOGLE_MAPS_API_KEY no arquivo .env.")
        self.session = session or requests.Session()
        self.timeout = timeout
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
            raise PlacesAPIError("O Google retornou uma resposta JSON inválida.") from erro

        if not response.ok:
            api_error = data.get("error", {}) if isinstance(data, dict) else {}
            message = api_error.get("message", response.text)
            raise PlacesAPIError(f"HTTP {response.status_code}: {message}")
        return data

    def buscar_pagina(self, consulta, limite=20, page_token=None):
        if not isinstance(consulta, str) or not consulta.strip():
            raise ValueError("A consulta não pode ficar vazia.")
        try:
            limite = int(limite)
        except (TypeError, ValueError) as erro:
            raise ValueError("Limite precisa ser inteiro.") from erro
        if not 1 <= limite <= 20:
            raise ValueError("Limite por página deve ser de 1 a 20.")

        payload = {
            "textQuery": consulta.strip(),
            "pageSize": limite,
            "languageCode": "pt-BR",
            "regionCode": "BR",
        }
        if page_token:
            payload["pageToken"] = page_token

        try:
            response = self.session.post(
                self.TEXT_SEARCH_URL,
                headers={"X-Goog-FieldMask": self.TEXT_FIELD_MASK},
                json=payload,
                timeout=self.timeout,
            )
        except requests.RequestException as erro:
            raise PlacesAPIError(f"Falha de conexão com Google Places: {erro}") from erro

        data = self._tratar_resposta(response)
        return {
            "resultados": [self._normalizar(p) for p in data.get("places", [])],
            "next_page_token": data.get("nextPageToken"),
        }

    def buscar_por_texto(self, consulta, limite=20):
        """Compatibilidade com a V1: devolve somente a primeira página."""
        return self.buscar_pagina(consulta, limite)["resultados"]

    def buscar_por_id(self, place_id):
        if not isinstance(place_id, str) or not place_id.strip():
            raise ValueError("Place ID inválido.")
        safe_id = quote(place_id.strip(), safe="")
        try:
            response = self.session.get(
                f"{self.BASE_URL}/{safe_id}",
                headers={"X-Goog-FieldMask": self.DETAILS_FIELD_MASK},
                timeout=self.timeout,
            )
        except requests.RequestException as erro:
            raise PlacesAPIError(f"Falha ao consultar detalhes: {erro}") from erro
        return self._normalizar(self._tratar_resposta(response))
