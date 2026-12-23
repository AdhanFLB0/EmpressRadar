"""Renderização de mensagens a partir de templates e dados próprios confirmados."""

import re


class GeradorMensagens:
    PLACEHOLDERS_PERMITIDOS = {
        "empresa", "contato", "remetente", "servico", "telefone",
        "email", "cidade", "estado",
    }
    PADRAO = re.compile(r"\{\{\s*([a-zA-Z_]+)\s*\}\}")

    @classmethod
    def renderizar_texto(cls, texto, variaveis):
        if not isinstance(texto, str):
            raise ValueError("O conteúdo do modelo precisa ser texto.")
        if not isinstance(variaveis, dict):
            raise ValueError("As variáveis precisam ser um objeto.")

        def substituir(match):
            chave = match.group(1)
            if chave not in cls.PLACEHOLDERS_PERMITIDOS:
                raise ValueError(f"Placeholder não permitido: {chave}")
            valor = variaveis.get(chave)
            if valor is None or not str(valor).strip():
                raise ValueError(f"Preencha o campo necessário: {chave}")
            return str(valor).strip()

        resultado = cls.PADRAO.sub(substituir, texto)
        if "{{" in resultado or "}}" in resultado:
            raise ValueError("Há um placeholder inválido ou incompleto no modelo.")
        return resultado

    @classmethod
    def gerar(cls, template, perfil):
        if not perfil or not perfil.get("confirmado_independentemente"):
            raise ValueError("O perfil precisa estar confirmado por fonte independente.")
        if not perfil.get("autorizado_para_contato"):
            raise ValueError("Confirme que existe autorização/base apropriada para contato antes de gerar a mensagem.")

        variaveis = {
            "empresa": perfil.get("empresa"),
            "contato": perfil.get("contato") or "Olá",
            "remetente": perfil.get("remetente"),
            "servico": perfil.get("servico"),
            "telefone": perfil.get("telefone"),
            "email": perfil.get("email"),
            "cidade": perfil.get("cidade"),
            "estado": perfil.get("estado"),
        }
        return {
            "assunto": cls.renderizar_texto(template.get("assunto") or "", variaveis)
            if template.get("assunto") else "",
            "mensagem": cls.renderizar_texto(template.get("corpo", ""), variaveis),
            "aviso": "Mensagem gerada como rascunho. Revise os dados e envie manualmente apenas quando apropriado.",
        }
