"""Contexto da última consulta bem-sucedida por navegador/cliente, versão 0.4.0."""

import hashlib
import logging
import secrets
from contextlib import closing

from glp import MESES, RepositorioGLP

logger = logging.getLogger("fastapi.glp.sessao")
COOKIE = "glp_sessao"
ERRO_CONSULTA = "Para gerar a média você deve realizar a consulta de preços primeiro."


def chave(valor: str) -> str:
    return hashlib.sha256(valor.encode()).hexdigest()


class SessaoGLP:
    """O cookie contém só um identificador aleatório; o período fica no servidor."""

    def __init__(self, repositorio=None):
        self.repo = repositorio or RepositorioGLP()

    def conectar(self):
        conn = self.repo.conectar()
        conn.execute(
            "CREATE TABLE IF NOT EXISTS sessoes_glp "
            "(id TEXT PRIMARY KEY, credencial TEXT NOT NULL, periodo TEXT NOT NULL)"
        )
        return conn

    def obter(self, identificador: str | None, token: str):
        if not identificador:
            return None
        with closing(self.conectar()) as conn:
            registro = conn.execute(
                "SELECT periodo FROM sessoes_glp WHERE id = ? AND credencial = ?",
                (chave(identificador), chave(token)),
            ).fetchone()
        if not registro:
            return None
        ano, numero = map(int, registro[0].split("-"))
        return {"mes": MESES[numero - 1], "ano": ano, "periodo": registro[0]}

    def registrar(self, identificador: str | None, token: str, periodo: str) -> str:
        # Não aceita uma sessão inventada pelo cliente nem reutiliza a de outro token.
        if not self.obter(identificador, token):
            identificador = secrets.token_urlsafe(32)
        with closing(self.conectar()) as conn, conn:
            conn.execute(
                "INSERT OR REPLACE INTO sessoes_glp VALUES (?, ?, ?)",
                (chave(identificador), chave(token), periodo),
            )
        logger.info("Período %s vinculado à consulta do cliente", periodo)
        return identificador
