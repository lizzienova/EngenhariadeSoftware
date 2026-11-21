"""Implementação SQLite da porta RepositorioPartidas.

O estado completo da partida é guardado como JSON; as colunas
avulsas existem só para as consultas do lobby e do histórico.
"""

from typing import List, Optional

from domain.partida import Partida, StatusPartida
from infra.db.database import BancoDeDados
from infra.repositories.serializador_partida import (
    partida_de_json,
    partida_para_json,
)
from use_cases.portas import RepositorioPartidas


class RepositorioPartidasSQLite(RepositorioPartidas):
    def __init__(self, banco: BancoDeDados) -> None:
        self._banco = banco

    def buscar_por_id(self, partida_id: int) -> Optional[Partida]:
        return self._buscar_uma("WHERE id = ?", partida_id)

    def buscar_por_codigo(self, codigo: str) -> Optional[Partida]:
        return self._buscar_uma("WHERE codigo = ?", codigo.upper())

    def salvar(self, partida: Partida) -> Partida:
        valores = (
            partida.codigo,
            partida.nome,
            partida.status.value,
            int(partida.privada),
            partida.max_jogadores,
            len(partida.participantes),
            partida.vencedor_id,
            partida.criada_em.isoformat(),
            (
                partida.finalizada_em.isoformat()
                if partida.finalizada_em
                else None
            ),
            partida_para_json(partida),
        )
        with self._banco.transacao() as conexao:
            if partida.id is None:
                cursor = conexao.execute(
                    "INSERT INTO partidas (codigo, nome, status, privada, "
                    "max_jogadores, total_jogadores, vencedor_id, criada_em, "
                    "finalizada_em, estado) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    valores,
                )
                partida.id = cursor.lastrowid
            else:
                conexao.execute(
                    "UPDATE partidas SET codigo = ?, nome = ?, status = ?, "
                    "privada = ?, max_jogadores = ?, total_jogadores = ?, "
                    "vencedor_id = ?, criada_em = ?, finalizada_em = ?, "
                    "estado = ? WHERE id = ?",
                    valores + (partida.id,),
                )
            conexao.execute(
                "DELETE FROM participacoes WHERE partida_id = ?",
                (partida.id,),
            )
            conexao.executemany(
                "INSERT INTO participacoes (partida_id, jogador_id) "
                "VALUES (?, ?)",
                [(partida.id, p.jogador_id) for p in partida.participantes],
            )
        return partida

    def listar_abertas(self) -> List[Partida]:
        return self._buscar_varias(
            "WHERE status = ? AND privada = 0 AND total_jogadores > 0 "
            "AND total_jogadores < max_jogadores ORDER BY criada_em DESC",
            StatusPartida.AGUARDANDO.value,
        )

    def listar_aguardando(self) -> List[Partida]:
        return self._buscar_varias(
            "WHERE status = ?", StatusPartida.AGUARDANDO.value
        )

    def listar_do_jogador(self, jogador_id: int) -> List[Partida]:
        return self._buscar_varias(
            "WHERE id IN (SELECT partida_id FROM participacoes "
            "WHERE jogador_id = ?) ORDER BY criada_em DESC",
            jogador_id,
        )

    def listar_finalizadas(self) -> List[Partida]:
        return self._buscar_varias(
            "WHERE status = ?", StatusPartida.FINALIZADA.value
        )

    def _buscar_uma(self, filtro: str, valor) -> Optional[Partida]:
        partidas = self._buscar_varias(filtro, valor)
        return partidas[0] if partidas else None

    def _buscar_varias(self, filtro: str, valor) -> List[Partida]:
        with self._banco.transacao() as conexao:
            linhas = conexao.execute(
                f"SELECT id, estado FROM partidas {filtro}", (valor,)
            ).fetchall()
        return [
            partida_de_json(linha["id"], linha["estado"]) for linha in linhas
        ]
