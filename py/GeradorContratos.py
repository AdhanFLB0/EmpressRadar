"""Gera minutas DOCX com dados fornecidos pelo usuário (não pelo Places)."""

import re
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from docx import Document
from docx.shared import Inches, Pt


class GeradorContratos:
    CAMPOS_OBRIGATORIOS = (
        "contratante", "prestador", "objeto", "entregaveis",
        "valor", "forma_pagamento", "prazo_entrega",
    )

    def __init__(self, diretorio_saida=None):
        raiz = Path(__file__).resolve().parent.parent
        self.diretorio_saida = Path(diretorio_saida or raiz / "generated" / "contracts")
        self.diretorio_saida.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _limpar_nome(nome):
        base = re.sub(r"[^a-zA-Z0-9_-]+", "_", nome.strip())
        return base[:40] or "minuta"

    def gerar(self, dados):
        if not isinstance(dados, dict):
            raise ValueError("Os dados do contrato precisam ser um objeto.")
        normalizados = {}
        for campo in self.CAMPOS_OBRIGATORIOS:
            valor = dados.get(campo)
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"O campo '{campo}' é obrigatório.")
            if len(valor) > 5000:
                raise ValueError(f"O campo '{campo}' excede o limite de texto.")
            normalizados[campo] = valor.strip()
        for campo in ("data_inicio", "vigencia", "confidencialidade", "rescisao", "foro"):
            valor = dados.get(campo, "")
            if not isinstance(valor, str) or len(valor) > 3000:
                raise ValueError(f"Campo opcional inválido: {campo}")
            normalizados[campo] = valor.strip()

        documento = Document()
        secao = documento.sections[0]
        secao.top_margin = Inches(0.75)
        secao.bottom_margin = Inches(0.75)
        documento.styles["Normal"].font.name = "Arial"
        documento.styles["Normal"].font.size = Pt(10)

        titulo = documento.add_heading("MINUTA DE CONTRATO DE PRESTAÇÃO DE SERVIÇOS", 0)
        titulo.alignment = 1
        aviso = documento.add_paragraph()
        aviso.add_run("DOCUMENTO PRELIMINAR — REQUER REVISÃO. ").bold = True
        aviso.add_run(
            "Este modelo é um ponto de partida. Não constitui aconselhamento jurídico. "
            "As partes devem conferir os dados e solicitar revisão de um adulto responsável "
            "e de profissional qualificado antes de usar ou assinar."
        )

        documento.add_heading("1. DAS PARTES", level=1)
        documento.add_paragraph(
            f"CONTRATANTE: {normalizados['contratante']}.\n"
            f"CONTRATADO(A): {normalizados['prestador']}."
        )
        documento.add_heading("2. DO OBJETO", level=1)
        documento.add_paragraph(normalizados["objeto"])
        documento.add_heading("3. DOS ENTREGÁVEIS", level=1)
        documento.add_paragraph(normalizados["entregaveis"])
        documento.add_heading("4. DO PRAZO", level=1)
        documento.add_paragraph(
            f"Prazo de entrega: {normalizados['prazo_entrega']}. "
            f"Data de início: {normalizados['data_inicio'] or 'A definir entre as partes'}. "
            f"Vigência: {normalizados['vigencia'] or 'A definir entre as partes'}."
        )
        documento.add_heading("5. DO PREÇO E PAGAMENTO", level=1)
        documento.add_paragraph(
            f"Valor acordado: {normalizados['valor']}. "
            f"Forma e condições de pagamento: {normalizados['forma_pagamento']}."
        )
        documento.add_heading("6. DAS OBRIGAÇÕES DAS PARTES", level=1)
        documento.add_paragraph(
            "As partes deverão fornecer, em tempo razoável, as informações e os materiais "
            "necessários à execução do objeto, comunicar mudanças relevantes e cooperar "
            "para o cumprimento do escopo acordado. Obrigações específicas devem ser "
            "detalhadas e revisadas antes da assinatura."
        )
        documento.add_heading("7. DA CONFIDENCIALIDADE", level=1)
        documento.add_paragraph(
            normalizados["confidencialidade"] or
            "As partes deverão definir quais informações serão consideradas confidenciais, "
            "as exceções e o período de proteção, se aplicável."
        )
        documento.add_heading("8. DO ENCERRAMENTO", level=1)
        documento.add_paragraph(
            normalizados["rescisao"] or
            "As condições, prazos de aviso e consequências do encerramento deverão ser "
            "definidos pelas partes e revisados antes da assinatura."
        )
        documento.add_heading("9. DISPOSIÇÕES FINAIS", level=1)
        documento.add_paragraph(
            "Este documento deve ser completado com todos os dados necessários. "
            "Cláusulas específicas, direitos autorais, tratamento de dados, tributos, "
            "garantias e solução de conflitos devem ser avaliados conforme o caso."
        )
        if normalizados["foro"]:
            documento.add_paragraph(f"Foro sugerido para revisão: {normalizados['foro']}")

        documento.add_paragraph("\nLocal e data: ______________________________________________")
        documento.add_paragraph("\nCONTRATANTE: ______________________________________________")
        documento.add_paragraph("\nCONTRATADO(A): ____________________________________________")

        documento.add_paragraph(
            f"\nMinuta gerada pelo EmpressRadar em {datetime.now().strftime('%d/%m/%Y %H:%M')}.",
            style="Caption",
        )

        file_id = uuid4().hex
        filename = f"minuta_{self._limpar_nome(normalizados['contratante'])}_{file_id[:10]}.docx"
        caminho = self.diretorio_saida / filename
        documento.save(caminho)
        return {"file_id": file_id, "filename": filename, "path": caminho,
                "contratante": normalizados["contratante"],
                "servico": normalizados["objeto"][:200]}
