
# ============================================================
# EMPRESS RADAR
# DATA ACCESS OBJECT - DAO
# VERSION 1.0
# SGBD: SQLITE 3
# ============================================================

from ConectorBanco import ConectorBanco


class LeadDAO:

    # ========================================================
    # CONFIGURAÇÕES
    # ========================================================

    STATUS_VALIDOS = {
        "NOVO",
        "CONTATO_PENDENTE",
        "CONTATADO",
        "RESPONDEU",
        "INTERESSADO",
        "DESCARTADO"
    }

    # ========================================================
    # CONSTRUTOR
    # ========================================================

    def __init__(self, banco=None):

        self.banco = banco or ConectorBanco()

        # Garantir que o banco e as tabelas existam
        self.banco.inicializar()

    # ========================================================
    # VALIDAÇÕES
    # ========================================================

    @staticmethod
    def _validar_place_id(place_id):

        if not isinstance(place_id, str):
            raise ValueError("Place ID precisa ser um texto.")

        place_id = place_id.strip()

        if not place_id:
            raise ValueError("Place ID não pode ser vazio.")

        return place_id

    @classmethod
    def _validar_status(cls, status):

        if not isinstance(status, str):
            raise ValueError("Status precisa ser um texto.")

        status = status.strip().upper()

        if status not in cls.STATUS_VALIDOS:
            raise ValueError(
                f"Status inválido: {status}"
            )

        return status

    # ========================================================
    # CREATE
    # ========================================================

    def salvar_place_id(self, place_id):

        place_id = self._validar_place_id(place_id)

        sql = """
            INSERT OR IGNORE INTO leads (
                place_id
            )
            VALUES (?);
        """

        with self.banco.conectar() as conexao:

            cursor = conexao.execute(
                sql,
                (place_id,)
            )

            # True se foi inserido; False se já existia
            return cursor.rowcount == 1

    def salvar_varios_place_ids(self, place_ids):

        if isinstance(place_ids, (str, bytes)):
            raise ValueError(
                "Informe uma coleção de Place IDs."
            )

        # Remover duplicatas preservando a ordem
        identificadores = []

        for place_id in place_ids:

            identificador = self._validar_place_id(
                place_id
            )

            if identificador not in identificadores:
                identificadores.append(identificador)

        sql = """
            INSERT OR IGNORE INTO leads (
                place_id
            )
            VALUES (?);
        """

        novos_registros = 0

        with self.banco.conectar() as conexao:

            for place_id in identificadores:

                cursor = conexao.execute(
                    sql,
                    (place_id,)
                )

                novos_registros += max(
                    cursor.rowcount, 0
                )

        return novos_registros

    # ========================================================
    # READ
    # ========================================================

    def listar_leads(
        self,
        status=None,
        limite=100,
        deslocamento=0
    ):

        if isinstance(limite, bool) or isinstance(deslocamento, bool):
            raise ValueError("Paginação inválida.")

        try:
            limite = int(limite)
            deslocamento = int(deslocamento)
        except (ValueError, TypeError):
            raise ValueError("Paginação precisa ser numérica.")

        if limite < 1 or deslocamento < 0:
            raise ValueError("Paginação inválida.")

        sql = """
            SELECT
                id,
                place_id,
                status_prospeccao,
                anotacoes,
                criado_em,
                atualizado_em

            FROM leads
        """

        parametros = []

        if status is not None:

            status = self._validar_status(status)

            sql += """
                WHERE status_prospeccao = ?
            """

            parametros.append(status)

        sql += """
            ORDER BY atualizado_em DESC
            LIMIT ? OFFSET ?;
        """

        parametros.extend([
            limite,
            deslocamento
        ])

        with self.banco.conectar() as conexao:

            resultado = conexao.execute(
                sql,
                parametros
            ).fetchall()

            return [
                dict(registro)
                for registro in resultado
            ]

    def buscar_por_place_id(self, place_id):

        place_id = self._validar_place_id(place_id)

        sql = """
            SELECT *
            FROM leads
            WHERE place_id = ?;
        """

        with self.banco.conectar() as conexao:

            resultado = conexao.execute(
                sql,
                (place_id,)
            ).fetchone()

            return (
                dict(resultado)
                if resultado else None
            )

    def buscar_por_id(self, identificador):

        try:
            identificador = int(identificador)
        except (ValueError, TypeError):
            raise ValueError("ID inválido.")

        if identificador < 1:
            raise ValueError("ID inválido.")

        sql = """
            SELECT *
            FROM leads
            WHERE id = ?;
        """

        with self.banco.conectar() as conexao:

            resultado = conexao.execute(
                sql,
                (identificador,)
            ).fetchone()

            return (
                dict(resultado)
                if resultado else None
            )

    def contar_leads(self, status=None):

        sql = """
            SELECT COUNT(*) AS total
            FROM leads
        """

        parametros = ()

        if status is not None:

            status = self._validar_status(status)

            sql += """
                WHERE status_prospeccao = ?
            """

            parametros = (status,)

        with self.banco.conectar() as conexao:

            resultado = conexao.execute(
                sql,
                parametros
            ).fetchone()

            return resultado["total"]

    # ========================================================
    # UPDATE
    # ========================================================

    def atualizar_status(
        self,
        place_id,
        novo_status
    ):

        place_id = self._validar_place_id(place_id)

        novo_status = self._validar_status(
            novo_status
        )

        sql = """
            UPDATE leads

            SET
                status_prospeccao = ?,
                atualizado_em = CURRENT_TIMESTAMP

            WHERE place_id = ?;
        """

        with self.banco.conectar() as conexao:

            cursor = conexao.execute(
                sql,
                (novo_status, place_id)
            )

            return cursor.rowcount > 0

    def atualizar_anotacoes(
        self,
        place_id,
        anotacoes
    ):

        place_id = self._validar_place_id(place_id)

        if not isinstance(anotacoes, str):
            raise ValueError(
                "Anotações precisam ser um texto."
            )

        sql = """
            UPDATE leads

            SET
                anotacoes = ?,
                atualizado_em = CURRENT_TIMESTAMP

            WHERE place_id = ?;
        """

        with self.banco.conectar() as conexao:

            cursor = conexao.execute(
                sql,
                (anotacoes, place_id)
            )

            return cursor.rowcount > 0

    # ========================================================
    # DELETE
    # ========================================================

    def remover_lead(self, place_id):

        place_id = self._validar_place_id(place_id)

        sql = """
            DELETE FROM leads
            WHERE place_id = ?;
        """

        with self.banco.conectar() as conexao:

            cursor = conexao.execute(
                sql,
                (place_id,)
            )

            return cursor.rowcount > 0

    # ========================================================
    # END DAO
    # ========================================================
