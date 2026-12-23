"""Camada fina para eliminar duplicatas por Place ID.

Não classifica nem filtra empresas com base em website, telefone, avaliações
ou outros conteúdos do Google. Esses campos são apenas exibidos ao usuário.
"""

from ConectorAPI import GooglePlacesClient


class BuscadorEmpresas:
    def __init__(self, conector=None):
        self.api = conector or GooglePlacesClient()

    @staticmethod
    def processar_resultados(resultados):
        unicos = []
        vistos = set()
        for resultado in resultados:
            place_id = resultado.get("place_id")
            if not place_id or place_id in vistos:
                continue
            vistos.add(place_id)
            # Retorna o conteúdo atual da API sem gerar classificação derivada.
            unicos.append(dict(resultado))
        return unicos

    def buscar_empresas(self, cidade, estado, nicho, limite=20):
        for valor, campo in ((cidade, "cidade"), (estado, "estado"), (nicho, "nicho")):
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"O campo {campo} é obrigatório.")
        consulta = f"{nicho.strip()} em {cidade.strip()}, {estado.strip()}, Brasil"
        resultados = self.api.buscar_por_texto(consulta, limite)
        return self.processar_resultados(resultados)
