"""DAO SQLite: leads, perfil próprio, atividades, templates e minutas."""

from .ConectorBanco import ConectorBanco


class LeadDAO:
    STATUS_VALIDOS = {
        "NOVO", "CONTATO_PENDENTE", "CONTATADO",
        "RESPONDEU", "INTERESSADO", "DESCARTADO",
    }
    CANAIS_VALIDOS = {"GERAL", "EMAIL", "WHATSAPP"}
    PRESENCA_DIGITAL_VALIDA = {"NAO_VERIFICADO", "SITE_PROPRIO", "SEM_SITE_PROPRIO", "REDES_SOCIAIS"}

    def __init__(self, banco=None):
        self.banco = banco or ConectorBanco()
        self.banco.inicializar()

    @staticmethod
    def _texto(valor, nome, obrigatorio=False, maximo=5000):
        if valor is None:
            valor = ""
        if not isinstance(valor, str):
            raise ValueError(f"{nome} precisa ser texto.")
        valor = valor.strip()
        if obrigatorio and not valor:
            raise ValueError(f"{nome} é obrigatório.")
        if len(valor) > maximo:
            raise ValueError(f"{nome} excede {maximo} caracteres.")
        return valor

    @classmethod
    def validar_place_id(cls, place_id):
        return cls._texto(place_id, "Place ID", obrigatorio=True, maximo=255)

    @classmethod
    def validar_status(cls, status):
        status = cls._texto(status, "Status", obrigatorio=True, maximo=40).upper()
        if status not in cls.STATUS_VALIDOS:
            raise ValueError(f"Status inválido: {status}")
        return status

    @staticmethod
    def _dict(row):
        return dict(row) if row else None

    # ------------------------------ Leads ------------------------------
    def salvar_place_id(self, place_id):
        place_id = self.validar_place_id(place_id)
        with self.banco.conectar() as db:
            cursor = db.execute(
                "INSERT OR IGNORE INTO leads (place_id) VALUES (?);", (place_id,)
            )
            criado = cursor.rowcount == 1
            row = db.execute("SELECT id FROM leads WHERE place_id = ?", (place_id,)).fetchone()
            if criado and row:
                db.execute(
                    "INSERT INTO lead_activities (lead_id, tipo, descricao) VALUES (?, ?, ?)",
                    (row["id"], "LEAD_CRIADO", "Identificador incluído no CRM."),
                )
            return criado

    def salvar_varios_place_ids(self, place_ids):
        if isinstance(place_ids, (str, bytes)):
            raise ValueError("Informe uma coleção de Place IDs.")
        ids = list(dict.fromkeys(self.validar_place_id(p) for p in place_ids))
        count = 0
        with self.banco.conectar() as db:
            for place_id in ids:
                cursor = db.execute(
                    "INSERT OR IGNORE INTO leads (place_id) VALUES (?);", (place_id,)
                )
                if cursor.rowcount == 1:
                    count += 1
                    lead = db.execute("SELECT id FROM leads WHERE place_id = ?", (place_id,)).fetchone()
                    db.execute(
                        "INSERT INTO lead_activities (lead_id, tipo, descricao) VALUES (?, ?, ?)",
                        (lead["id"], "LEAD_CRIADO", "Identificador incluído no CRM."),
                    )
        return count

    def listar_leads(self, status=None, limite=100, deslocamento=0):
        if isinstance(limite, bool) or isinstance(deslocamento, bool):
            raise ValueError("Paginação inválida.")
        try:
            limite, deslocamento = int(limite), int(deslocamento)
        except (TypeError, ValueError) as erro:
            raise ValueError("Paginação precisa ser numérica.") from erro
        if not 1 <= limite <= 500 or deslocamento < 0:
            raise ValueError("Limite deve ser 1–500 e deslocamento não negativo.")
        sql = """
            SELECT l.id, l.place_id, l.status_prospeccao, l.anotacoes,
                   l.criado_em, l.atualizado_em,
                   p.id AS profile_id, p.empresa, p.contato,
                   p.telefone, p.whatsapp, p.email, p.website,
                   p.endereco, p.cidade, p.estado, p.servico, p.presenca_digital, p.remetente,
                   p.fonte_informacao, p.confirmado_independentemente,
                   p.autorizado_para_contato, p.atualizado_em AS perfil_atualizado_em
            FROM leads l
            LEFT JOIN lead_profiles p ON p.lead_id = l.id
        """
        params = []
        if status:
            sql += " WHERE l.status_prospeccao = ?"
            params.append(self.validar_status(status))
        sql += " ORDER BY l.atualizado_em DESC, l.id DESC LIMIT ? OFFSET ?"
        params.extend((limite, deslocamento))
        with self.banco.conectar() as db:
            rows = db.execute(sql, params).fetchall()
            return [dict(row) for row in rows]

    def buscar_por_place_id(self, place_id):
        place_id = self.validar_place_id(place_id)
        with self.banco.conectar() as db:
            row = db.execute(
                "SELECT * FROM leads WHERE place_id = ?", (place_id,)
            ).fetchone()
            return self._dict(row)

    def buscar_por_id(self, lead_id):
        """Busca um lead pelo ID interno usado pelo CRM e pelas rotas HTTP."""
        if isinstance(lead_id, bool):
            raise ValueError("ID de lead inválido.")
        try:
            lead_id = int(lead_id)
        except (TypeError, ValueError) as erro:
            raise ValueError("ID de lead inválido.") from erro
        if lead_id < 1:
            raise ValueError("ID de lead inválido.")

        with self.banco.conectar() as db:
            row = db.execute(
                "SELECT * FROM leads WHERE id = ?", (lead_id,)
            ).fetchone()
            return self._dict(row)

    def contar_leads(self, status=None):
        sql, params = "SELECT COUNT(*) AS total FROM leads", ()
        if status:
            sql += " WHERE status_prospeccao = ?"
            params = (self.validar_status(status),)
        with self.banco.conectar() as db:
            return db.execute(sql, params).fetchone()["total"]

    def atualizar_lead(self, place_id, status=None, anotacoes=None):
        place_id = self.validar_place_id(place_id)
        if status is None and anotacoes is None:
            raise ValueError("Informe status e/ou anotações.")
        fields, params = [], []
        if status is not None:
            status = self.validar_status(status)
            fields.append("status_prospeccao = ?")
            params.append(status)
        if anotacoes is not None:
            fields.append("anotacoes = ?")
            params.append(self._texto(anotacoes, "Anotações", maximo=5000))
        fields.append("atualizado_em = CURRENT_TIMESTAMP")
        params.append(place_id)
        with self.banco.conectar() as db:
            lead = db.execute("SELECT id FROM leads WHERE place_id = ?", (place_id,)).fetchone()
            if not lead:
                return False
            db.execute(f"UPDATE leads SET {', '.join(fields)} WHERE place_id = ?", params)
            if status is not None:
                db.execute(
                    "INSERT INTO lead_activities (lead_id, tipo, descricao) VALUES (?, ?, ?)",
                    (lead["id"], "STATUS_ATUALIZADO", f"Status alterado para {status}."),
                )
            if anotacoes is not None:
                db.execute(
                    "INSERT INTO lead_activities (lead_id, tipo, descricao) VALUES (?, ?, ?)",
                    (lead["id"], "ANOTACAO_ATUALIZADA", "Anotações do CRM atualizadas."),
                )
            return True

    def remover_lead(self, place_id):
        place_id = self.validar_place_id(place_id)
        with self.banco.conectar() as db:
            cursor = db.execute("DELETE FROM leads WHERE place_id = ?", (place_id,))
            return cursor.rowcount > 0

    # --------------------------- Perfil próprio -------------------------
    def salvar_perfil(self, place_id, dados):
        place_id = self.validar_place_id(place_id)
        if not isinstance(dados, dict):
            raise ValueError("Perfil inválido.")
        empresa = self._texto(dados.get("empresa"), "Empresa", True, 180)
        fonte = self._texto(dados.get("fonte_informacao"), "Fonte da informação", True, 500)
        confirmado = dados.get("confirmado_independentemente") is True
        autorizado = dados.get("autorizado_para_contato") is True
        if not confirmado:
            raise ValueError("Confirme que os dados foram obtidos diretamente ou de fonte independente, não copiados do Google Places.")
        campos = {
            "contato": self._texto(dados.get("contato"), "Contato", maximo=180),
            "telefone": self._texto(dados.get("telefone"), "Telefone", maximo=50),
            "whatsapp": self._texto(dados.get("whatsapp"), "WhatsApp", maximo=50),
            "email": self._texto(dados.get("email"), "E-mail", maximo=254),
            "website": self._texto(dados.get("website"), "Site", maximo=500),
            "endereco": self._texto(dados.get("endereco"), "Endereço", maximo=300),
            "cidade": self._texto(dados.get("cidade"), "Cidade", maximo=120),
            "estado": self._texto(dados.get("estado"), "Estado", maximo=60),
            "servico": self._texto(dados.get("servico"), "Serviço", maximo=500),
            "presenca_digital": self._texto(dados.get("presenca_digital", "NAO_VERIFICADO"), "Presença digital", obrigatorio=True, maximo=30).upper(),
            "remetente": self._texto(dados.get("remetente"), "Remetente", maximo=180),
        }
        if campos["presenca_digital"] not in self.PRESENCA_DIGITAL_VALIDA:
            raise ValueError("Presença digital inválida.")
        with self.banco.conectar() as db:
            lead = db.execute("SELECT id FROM leads WHERE place_id = ?", (place_id,)).fetchone()
            if not lead:
                raise ValueError("Salve o lead antes de cadastrar seu perfil comercial.")
            values = [empresa, *campos.values(), fonte, int(confirmado), int(autorizado)]
            db.execute("""
                INSERT INTO lead_profiles (
                    lead_id, empresa, contato, telefone, whatsapp, email, website,
                    endereco, cidade, estado, servico, presenca_digital, remetente,
                    fonte_informacao, confirmado_independentemente,
                    autorizado_para_contato
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(lead_id) DO UPDATE SET
                    empresa=excluded.empresa, contato=excluded.contato,
                    telefone=excluded.telefone, whatsapp=excluded.whatsapp,
                    email=excluded.email, website=excluded.website,
                    endereco=excluded.endereco, cidade=excluded.cidade,
                    estado=excluded.estado, servico=excluded.servico,
                    presenca_digital=excluded.presenca_digital, remetente=excluded.remetente,
                    fonte_informacao=excluded.fonte_informacao,
                    confirmado_independentemente=excluded.confirmado_independentemente,
                    autorizado_para_contato=excluded.autorizado_para_contato,
                    atualizado_em=CURRENT_TIMESTAMP
            """, [lead["id"], *values])
            db.execute(
                "INSERT INTO lead_activities (lead_id, tipo, descricao) VALUES (?, ?, ?)",
                (lead["id"], "PERFIL_COMERCIAL_ATUALIZADO", "Perfil próprio atualizado pelo usuário."),
            )
            row = db.execute("SELECT * FROM lead_profiles WHERE lead_id = ?", (lead["id"],)).fetchone()
            return dict(row)

    def buscar_perfil_por_lead(self, lead_id):
        try:
            lead_id = int(lead_id)
        except (TypeError, ValueError) as erro:
            raise ValueError("ID de lead inválido.") from erro
        with self.banco.conectar() as db:
            row = db.execute("SELECT * FROM lead_profiles WHERE lead_id = ?", (lead_id,)).fetchone()
            return self._dict(row)

    # ------------------------------ Atividades --------------------------
    def adicionar_atividade(self, place_id, tipo, descricao):
        place_id = self.validar_place_id(place_id)
        tipo = self._texto(tipo, "Tipo", True, 60)
        descricao = self._texto(descricao, "Descrição", True, 2000)
        with self.banco.conectar() as db:
            lead = db.execute("SELECT id FROM leads WHERE place_id = ?", (place_id,)).fetchone()
            if not lead:
                raise ValueError("Lead não encontrado.")
            db.execute(
                "INSERT INTO lead_activities (lead_id, tipo, descricao) VALUES (?, ?, ?)",
                (lead["id"], tipo, descricao),
            )

    def listar_atividades(self, place_id, limite=100):
        place_id = self.validar_place_id(place_id)
        try:
            limite = max(1, min(200, int(limite)))
        except (TypeError, ValueError) as erro:
            raise ValueError("Limite inválido.") from erro
        with self.banco.conectar() as db:
            rows = db.execute("""
                SELECT a.id, a.tipo, a.descricao, a.criado_em
                FROM lead_activities a
                JOIN leads l ON l.id = a.lead_id
                WHERE l.place_id = ?
                ORDER BY a.id DESC LIMIT ?
            """, (place_id, limite)).fetchall()
            return [dict(row) for row in rows]

    # ------------------------------ Templates ---------------------------
    def listar_templates(self):
        with self.banco.conectar() as db:
            rows = db.execute("SELECT * FROM message_templates ORDER BY nome").fetchall()
            return [dict(row) for row in rows]

    def buscar_template(self, template_id):
        try:
            template_id = int(template_id)
        except (TypeError, ValueError) as erro:
            raise ValueError("ID de template inválido.") from erro
        with self.banco.conectar() as db:
            return self._dict(db.execute("SELECT * FROM message_templates WHERE id = ?", (template_id,)).fetchone())

    def salvar_template(self, dados, template_id=None):
        if not isinstance(dados, dict):
            raise ValueError("Template inválido.")
        nome = self._texto(dados.get("nome"), "Nome do template", True, 100)
        canal = self._texto(dados.get("canal", "GERAL"), "Canal", True, 20).upper()
        if canal not in self.CANAIS_VALIDOS:
            raise ValueError("Canal deve ser GERAL, EMAIL ou WHATSAPP.")
        assunto = self._texto(dados.get("assunto"), "Assunto", maximo=300)
        corpo = self._texto(dados.get("corpo"), "Corpo", True, 5000)
        with self.banco.conectar() as db:
            if template_id is None:
                cursor = db.execute("INSERT INTO message_templates (nome, canal, assunto, corpo) VALUES (?, ?, ?, ?)", (nome, canal, assunto, corpo))
                return cursor.lastrowid
            db.execute("UPDATE message_templates SET nome=?, canal=?, assunto=?, corpo=?, atualizado_em=CURRENT_TIMESTAMP WHERE id=?", (nome, canal, assunto, corpo, int(template_id)))
            return int(template_id)

    def remover_template(self, template_id):
        try:
            template_id = int(template_id)
        except (TypeError, ValueError) as erro:
            raise ValueError("ID de template inválido.") from erro
        with self.banco.conectar() as db:
            cursor = db.execute("DELETE FROM message_templates WHERE id = ?", (template_id,))
            return cursor.rowcount > 0

    # ------------------------------ Contratos ---------------------------
    def registrar_contrato(self, lead_id, file_name, contratante, objeto):
        if lead_id is not None:
            try:
                lead_id = int(lead_id)
            except (TypeError, ValueError) as erro:
                raise ValueError("Lead do contrato inválido.") from erro
        file_name = self._texto(file_name, "Arquivo", True, 255)
        contratante = self._texto(contratante, "Contratante", True, 180)
        objeto = self._texto(objeto, "Objeto", True, 200)
        with self.banco.conectar() as db:
            cursor = db.execute("INSERT INTO contract_drafts (lead_id, file_name, contratante, objeto) VALUES (?, ?, ?, ?)", (lead_id, file_name, contratante, objeto))
            return cursor.lastrowid

    def listar_contratos(self):
        with self.banco.conectar() as db:
            rows = db.execute("SELECT * FROM contract_drafts ORDER BY id DESC").fetchall()
            return [dict(row) for row in rows]

    def buscar_contrato(self, contract_id):
        try:
            contract_id = int(contract_id)
        except (TypeError, ValueError) as erro:
            raise ValueError("ID de contrato inválido.") from erro
        with self.banco.conectar() as db:
            return self._dict(db.execute("SELECT * FROM contract_drafts WHERE id = ?", (contract_id,)).fetchone())

    # ------------------------------- Exportação -------------------------
    def listar_registros_exportacao(self):
        """Somente Place IDs e dados próprios inseridos/confirmados no CRM."""
        with self.banco.conectar() as db:
            rows = db.execute("""
                SELECT l.place_id, l.status_prospeccao, l.anotacoes,
                       p.empresa AS empresa_informada,
                       p.contato AS contato_informado,
                       p.telefone AS telefone_informado,
                       p.whatsapp AS whatsapp_informado,
                       p.email AS email_informado,
                       p.website AS site_informado,
                       p.cidade AS cidade_informada,
                       p.estado AS estado_informado,
                       p.presenca_digital AS presenca_digital_verificada,
                       p.fonte_informacao,
                       COALESCE(p.confirmado_independentemente, 0) AS confirmado_independentemente,
                       COALESCE(p.autorizado_para_contato, 0) AS autorizado_para_contato,
                       l.criado_em, l.atualizado_em
                FROM leads l
                LEFT JOIN lead_profiles p ON p.lead_id = l.id
                ORDER BY l.id DESC
            """).fetchall()
            return [dict(row) for row in rows]
