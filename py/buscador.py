"""Regras de pesquisa e filtragem de possíveis oportunidades."""

from urllib.parse import urlparse

from ConectorAPI import GooglePlacesClient


class BuscadorEmpresas:
    REDES_SOCIAIS = {
        "instagram.com",
        "facebook.com",
        "tiktok.com",
        "linkedin.com",
        "linktr.ee",
        "wa.me",
        "youtube.com",
    }

    def __init__(self, conector=None):
        self.api = conector or GooglePlacesClient()

    @staticmethod
    def _validar_texto(valor, campo):
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"O campo {campo} é obrigatório.")
        return valor.strip()

    @classmethod
    def classificar_site(cls, site):
        if not site or not site.strip():
            return "SEM_SITE_INFORMADO"
        url = site.strip()
        if "://" not in url:
            url = "https://" + url
        domain = (urlparse(url).hostname or "").lower().removeprefix("www.")
        if any(domain == social or domain.endswith("." + social)
               for social in cls.REDES_SOCIAIS):
            return "REDE_SOCIAL_INFORMADA"
        return "SITE_INFORMADO"

    def buscar_empresas(self, cidade, estado, nicho, limite=20,
                        exigir_telefone=False):
        cidade = self._validar_texto(cidade, "cidade")
        estado = self._validar_texto(estado, "estado")
        nicho = self._validar_texto(nicho, "nicho")
        if not isinstance(exigir_telefone, bool):
            raise ValueError("exigir_telefone precisa ser verdadeiro ou falso.")
        consulta = f"{nicho} em {cidade}, {estado}, Brasil"
        resultados_api = self.api.buscar_por_texto(consulta, limite)

        oportunidades = []
        vistos = set()
        for empresa in resultados_api:
            place_id = empresa.get("place_id")
            if not place_id or place_id in vistos:
                continue
            vistos.add(place_id)

            status_site = self.classificar_site(empresa.get("site"))
            if status_site == "SITE_INFORMADO":
                continue
            telefone = empresa.get("telefone")
            if exigir_telefone and not telefone:
                continue

            oportunidades.append({
                **empresa,
                "status_site": status_site,
                "status_telefone": (
                    "TELEFONE_DISPONIVEL" if telefone
                    else "SEM_TELEFONE_PUBLICO"
                ),
                "whatsapp_status": "NAO_VERIFICADO",
            })

        return oportunidades
