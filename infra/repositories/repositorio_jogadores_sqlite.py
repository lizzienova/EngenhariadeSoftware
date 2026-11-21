"""Implementação SQLite da porta RepositorioJogadores."""

from typing import Optional

from domain.jogador import Jogador
from infra.db.database import BancoDeDados
from use_cases.portas import RepositorioJogadores


class RepositorioJogadoresSQLite(RepositorioJogadores):
    def __init__(self, banco: BancoDeDados) -> None:
        self._banco = banco

    def buscar_por_id(self, jogador_id: int) -> Optional[Jogador]:
        return self._buscar("SELECT * FROM jogadores WHERE id = ?", jogador_id)

    def buscar_robo_por_apelido(self, apelido: str) -> Optional[Jogador]:
        return self._buscar(
            "SELECT * FROM jogadores WHERE robo = 1 AND apelido = ?", apelido
        )

    def salvar(self, jogador: Jogador) -> Jogador:
        valores = (jogador.apelido, int(jogador.robo), jogador.avatar)
        with self._banco.transacao() as conexao:
            if jogador.id is None:
                cursor = conexao.execute(
                    "INSERT INTO jogadores (apelido, robo, avatar) "
                    "VALUES (?, ?, ?)",
                    valores,
                )
                jogador.id = cursor.lastrowid
            else:
                conexao.execute(
                    "UPDATE jogadores SET apelido = ?, robo = ?, avatar = ? "
                    "WHERE id = ?",
                    valores + (jogador.id,),
                )
        return jogador

    def _buscar(self, sql: str, valor) -> Optional[Jogador]:
        with self._banco.transacao() as conexao:
            linha = conexao.execute(sql, (valor,)).fetchone()
        if linha is None:
            return None
        return Jogador(
            apelido=linha["apelido"],
            id=linha["id"],
            robo=bool(linha["robo"]),
            avatar=linha["avatar"],
        )
