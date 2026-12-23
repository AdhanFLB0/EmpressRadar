"""Busca expandida com múltiplos termos e paginação controlada.

Os resultados do Places são retornados apenas para exibição transitória.
Somente os Place IDs podem ser enviados à persistência local.
"""

from ConectorAPI import GooglePlacesClient
from buscador import BuscadorEmpresas


class ExpansorLocalizador:
    MAX_TERMOS = 5
    MAX_PAGINAS_POR_TERMO = 3
    MAX_REQUISICOES_POR_EXECUCAO = 10

    def __init__(self, conector=None, buscador=None):
        self.api = conector or GooglePlacesClient()
        self.buscador = buscador or BuscadorEmpresas(conector=self.api)

    @staticmethod
    def _validar_lista_termos(termos):
        if isinstance(termos, str):
            termos = [parte.strip() for parte in termos.split(",")]
        if not isinstance(termos, (list, tuple)):
            raise ValueError("Informe uma lista de nichos ou termos de busca.")
        limpos = []
        for termo in termos:
            if not isinstance(termo, str) or not termo.strip():
                continue
            valor = termo.strip()
            if valor.casefold() not in {t.casefold() for t in limpos}:
                limpos.append(valor)
        if not limpos:
            raise ValueError("Informe pelo menos um nicho para pesquisar.")
        if len(limpos) > ExpansorLocalizador.MAX_TERMOS:
            raise ValueError(f"Use no máximo {ExpansorLocalizador.MAX_TERMOS} termos por pesquisa.")
        return limpos

    def pesquisar(self, cidade, estado, termos, limite_por_pagina=20,
                  paginas_por_termo=1):
        if not isinstance(cidade, str) or not cidade.strip():
            raise ValueError("O campo cidade é obrigatório.")
        if not isinstance(estado, str) or not estado.strip():
            raise ValueError("O campo estado é obrigatório.")
        cidade = cidade.strip()
        estado = estado.strip()
        termos = self._validar_lista_termos(termos)
        try:
            limite_por_pagina = int(limite_por_pagina)
            paginas_por_termo = int(paginas_por_termo)
        except (TypeError, ValueError) as erro:
            raise ValueError("Limite e páginas precisam ser números inteiros.") from erro
        if not 1 <= limite_por_pagina <= 20:
            raise ValueError("Resultados por página devem ficar entre 1 e 20.")
        if not 1 <= paginas_por_termo <= self.MAX_PAGINAS_POR_TERMO:
            raise ValueError(f"Páginas por termo devem ficar entre 1 e {self.MAX_PAGINAS_POR_TERMO}.")
        vistos = set()
        resultados_transitorios = []
        consultas_executadas = []
        requisicoes = 0
        total_recebidos_api = 0
        interrompida_por_orcamento = False

        for termo in termos:
            consulta = f"{termo} em {cidade}, {estado}, Brasil"
            consultas_executadas.append(consulta)
            token = None

            for _pagina in range(paginas_por_termo):
                if requisicoes >= self.MAX_REQUISICOES_POR_EXECUCAO:
                    interrompida_por_orcamento = True
                    break

                pagina = self.api.buscar_pagina(
                    consulta=consulta,
                    limite=limite_por_pagina,
                    page_token=token,
                )
                requisicoes += 1
                total_recebidos_api += len(pagina["resultados"])

                for item in pagina["resultados"]:
                    place_id = item.get("place_id")
                    if place_id and place_id not in vistos:
                        vistos.add(place_id)
                        resultados_transitorios.append(item)

                token = pagina.get("next_page_token")
                if not token:
                    break

            if interrompida_por_orcamento:
                break

        resultados_unicos = self.buscador.processar_resultados(
            resultados_transitorios
        )

        return {
            "resultados": resultados_unicos,
            "total_bruto": total_recebidos_api,
            "total_resultados_unicos": len(resultados_unicos),
            "requisicoes": requisicoes,
            "consultas": consultas_executadas,
            "limite_atingido": interrompida_por_orcamento,
            "aviso": (
                "Os resultados são conteúdo atual do Google Maps exibido nesta tela, sem filtros ou classificações derivados. "
                "Não são salvos no banco; somente o Place ID pode ser persistido."
            ),
        }
