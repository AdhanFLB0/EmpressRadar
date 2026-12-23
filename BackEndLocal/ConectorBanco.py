"""Conexão SQLite com inicialização idempotente do schema V2."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path


class ConectorBanco:
    def __init__(self, caminho_banco=None):
        self.diretorio = Path(__file__).resolve().parent
        self.caminho_banco = Path(caminho_banco or self.diretorio / "empress_radar.db")
        self.caminho_schema = self.diretorio / "schema.sql"
        self.caminho_banco.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def conectar(self):
        conexao = sqlite3.connect(str(self.caminho_banco), timeout=15)
        conexao.row_factory = sqlite3.Row
        try:
            conexao.execute("PRAGMA foreign_keys = ON")
            conexao.execute("PRAGMA busy_timeout = 15000")
            yield conexao
            conexao.commit()
        except Exception:
            conexao.rollback()
            raise
        finally:
            conexao.close()

    def inicializar(self):
        if not self.caminho_schema.is_file():
            raise FileNotFoundError(f"Arquivo SQL não encontrado: {self.caminho_schema}")
        script = self.caminho_schema.read_text(encoding="utf-8")
        conexao = sqlite3.connect(str(self.caminho_banco), timeout=15)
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
