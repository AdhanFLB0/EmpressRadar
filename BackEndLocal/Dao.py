"""Data Access Object para os registros próprios do EmpressRadar."""

from .ConectorBanco import ConectorBanco


class LeadDAO:
    STATUS_VALIDOS = {
        "NOVO",
        "CONTATO_PENDENTE",
        "CONTATADO",
        "RESPONDEU",
        "INTERESSADO",
        "DESCARTADO",
    }

    def __init__(self, banco=None):
        self.banco = banco or ConectorBanco()
        self.banco.inicializar()

    @staticmethod
    def _validar_place_id(place_id):
        if not isinstance(place_id, str):
            raise ValueError("Place ID precisa ser um texto.")
        place_id = place_id.strip()
        if not place_id or len(place_id) > 512:
            raise ValueError("Place ID vazio ou maior que o permitido.")
        return place_id

    @classmethod
    def _validar_status(cls, status):
        if not isinstance(status, str):
            raise ValueError("Status precisa ser um texto.")
        status = status.strip().upper()
        if status not in cls.STATUS_VALIDOS:
            raise ValueError(f"Status inválido: {status}")
        return status

    def salvar_place_id(self, place_id):
        place_id = self._validar_place_id(place_id)
        sql = "INSERT OR IGNORE INTO leads (place_id) VALUES (?);"
        with self.banco.conectar() as conexao:
            cursor = conexao.execute(sql, (place_id,))
            return cursor.rowcount == 1

    def salvar_varios_place_ids(self, place_ids):
        if isinstance(place_ids, (str, bytes)):
            raise ValueError("Informe uma coleção de Place IDs.")
        ids_unicos = list(dict.fromkeys(
            self._validar_place_id(value) for value in place_ids
        ))
        sql = "INSERT OR IGNORE INTO leads (place_id) VALUES (?);"
        with self.banco.conectar() as conexao:
            antes = conexao.total_changes
            conexao.executemany(sql, [(value,) for value in ids_unicos])
            return conexao.total_changes - antes

    def listar_leads(self, status=None, limite=100, deslocamento=0):
        if isinstance(limite, bool) or isinstance(deslocamento, bool):
            raise ValueError("Paginação inválida.")
        try:
            limite = int(limite)
            deslocamento = int(deslocamento)
        except (TypeError, ValueError) as erro:
            raise ValueError("Paginação precisa ser numérica.") from erro
        if not 1 <= limite <= 500 or deslocamento < 0:
            raise ValueError("Limite deve ser de 1 a 500 e deslocamento não negativo.")

        sql = """
            SELECT id, place_id, status_prospeccao, anotacoes,
                   criado_em, atualizado_em
            FROM leads
        """
        parametros = []
        if status is not None:
            status = self._validar_status(status)
            sql += " WHERE status_prospeccao = ?"
            parametros.append(status)
        sql += " ORDER BY atualizado_em DESC, id DESC LIMIT ? OFFSET ?"
        parametros.extend((limite, deslocamento))

        with self.banco.conectar() as conexao:
            rows = conexao.execute(sql, parametros).fetchall()
            return [dict(row) for row in rows]

    def buscar_por_place_id(self, place_id):
        place_id = self._validar_place_id(place_id)
        sql = "SELECT * FROM leads WHERE place_id = ?;"
        with self.banco.conectar() as conexao:
            row = conexao.execute(sql, (place_id,)).fetchone()
            return dict(row) if row else None

    def contar_leads(self, status=None):
        sql = "SELECT COUNT(*) AS total FROM leads"
        parametros = ()
        if status is not None:
            status = self._validar_status(status)
            sql += " WHERE status_prospeccao = ?"
            parametros = (status,)
        with self.banco.conectar() as conexao:
            row = conexao.execute(sql, parametros).fetchone()
            return row["total"]

    def atualizar_lead(self, place_id, status=None, anotacoes=None):
        place_id = self._validar_place_id(place_id)
        if status is None and anotacoes is None:
            raise ValueError("Informe ao menos status ou anotações.")

        campos = []
        parametros = []
        if status is not None:
            campos.append("status_prospeccao = ?")
            parametros.append(self._validar_status(status))
        if anotacoes is not None:
            if not isinstance(anotacoes, str):
                raise ValueError("Anotações precisam ser texto.")
            if len(anotacoes) > 5000:
                raise ValueError("Anotações devem ter no máximo 5000 caracteres.")
            campos.append("anotacoes = ?")
            parametros.append(anotacoes)

        campos.append("atualizado_em = CURRENT_TIMESTAMP")
        parametros.append(place_id)
        sql = f"UPDATE leads SET {', '.join(campos)} WHERE place_id = ?;"
        with self.banco.conectar() as conexao:
            cursor = conexao.execute(sql, parametros)
            return cursor.rowcount > 0

    def atualizar_status(self, place_id, novo_status):
        return self.atualizar_lead(place_id, status=novo_status)

    def atualizar_anotacoes(self, place_id, anotacoes):
        return self.atualizar_lead(place_id, anotacoes=anotacoes)

    def remover_lead(self, place_id):
        place_id = self._validar_place_id(place_id)
        with self.banco.conectar() as conexao:
            cursor = conexao.execute(
                "DELETE FROM leads WHERE place_id = ?;", (place_id,)
            )
            return cursor.rowcount > 0
