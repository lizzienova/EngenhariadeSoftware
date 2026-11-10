"""Conexão e esquema do banco SQLite."""

import sqlite3
from contextlib import contextmanager
from typing import Iterator

ESQUEMA = """
CREATE TABLE IF NOT EXISTS jogadores (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    apelido  TEXT NOT NULL UNIQUE COLLATE NOCASE,
    robo     INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS partidas (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo         TEXT NOT NULL UNIQUE,
    nome           TEXT NOT NULL,
    status         TEXT NOT NULL,
    privada        INTEGER NOT NULL,
    max_jogadores  INTEGER NOT NULL,
    total_jogadores INTEGER NOT NULL,
    vencedor_id    INTEGER REFERENCES jogadores (id),
    criada_em      TEXT NOT NULL,
    finalizada_em  TEXT,
    estado         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS participacoes (
    partida_id  INTEGER NOT NULL REFERENCES partidas (id),
    jogador_id  INTEGER NOT NULL REFERENCES jogadores (id),
    PRIMARY KEY (partida_id, jogador_id)
);
"""


class BancoDeDados:
    def __init__(self, caminho: str) -> None:
        self._caminho = caminho

    @contextmanager
    def transacao(self) -> Iterator[sqlite3.Connection]:
        conexao = sqlite3.connect(self._caminho)
        conexao.row_factory = sqlite3.Row
        try:
            with conexao:
                yield conexao
        finally:
            conexao.close()

    def criar_tabelas(self) -> None:
        with self.transacao() as conexao:
            conexao.executescript(ESQUEMA)
