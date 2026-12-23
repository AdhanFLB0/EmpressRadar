"""Conexão SQLite do EmpressRadar."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path


class ConectorBanco:
    def __init__(self):
        self.diretorio = Path(__file__).resolve().parent
        self.caminho_banco = self.diretorio / "empress_radar.db"
        self.caminho_schema = self.diretorio / "schema.sql"

    @contextmanager
    def conectar(self):
        conexao = sqlite3.connect(str(self.caminho_banco), timeout=10)
        conexao.row_factory = sqlite3.Row
        try:
            conexao.execute("PRAGMA foreign_keys = ON")
            conexao.execute("PRAGMA busy_timeout = 10000")
            yield conexao
            conexao.commit()
        except Exception:
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def inicializar(self):
        if not self.caminho_schema.is_file():
            raise FileNotFoundError(
                f"Arquivo SQL não encontrado: {self.caminho_schema}"
            )

        script = self.caminho_schema.read_text(encoding="utf-8")
        conexao = sqlite3.connect(str(self.caminho_banco), timeout=10)
        try:
            conexao.execute("PRAGMA journal_mode = WAL")
            conexao.execute("PRAGMA foreign_keys = ON")
            conexao.executescript(script)
            conexao.commit()
        finally:
            conexao.close()

    def testar_conexao(self):
        try:
            with self.conectar() as conexao:
                conexao.execute("SELECT 1").fetchone()
            return True
        except sqlite3.Error:
            return False
