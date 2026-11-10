"""HU6 — Como jogador, quero ver meu histórico de partidas e o ranking."""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Tuple

from domain.partida import Partida, StatusPartida
from use_cases._comum import obter_jogador
from use_cases.portas import RepositorioJogadores, RepositorioPartidas

FILTROS = ("todas", "vitorias", "derrotas")


@dataclass(frozen=True)
class ResumoPartida:
    partida_id: int
    nome: str
    data: datetime
    jogadores: int
    vencedor: str
    duracao_min: Optional[int]
    posicao: int

    @property
    def venceu(self) -> bool:
        return self.posicao == 1


@dataclass(frozen=True)
class Historico:
    partidas: List[ResumoPartida]
    jogadas: int
    vitorias: int
    posicao_no_ranking: Optional[int]
    ranking: List[Tuple[str, int]]

    @property
    def taxa_vitoria(self) -> int:
        if not self.jogadas:
            return 0
        return round(100 * self.vitorias / self.jogadas)


class ConsultarHistorico:
    def __init__(
        self,
        partidas: RepositorioPartidas,
        jogadores: RepositorioJogadores,
        tamanho_ranking: int = 5,
    ) -> None:
        self._partidas = partidas
        self._jogadores = jogadores
        self._tamanho_ranking = tamanho_ranking

    def executar(self, jogador_id: int, filtro: str = "todas") -> Historico:
        jogador = obter_jogador(self._jogadores, jogador_id)
        if filtro not in FILTROS:
            filtro = "todas"

        finalizadas = [
            p
            for p in self._partidas.listar_do_jogador(jogador.id)
            if p.status is StatusPartida.FINALIZADA
        ]
        finalizadas.sort(key=lambda p: p.finalizada_em, reverse=True)
        resumos = [self._resumir(p, jogador.id) for p in finalizadas]
        vitorias = sum(r.venceu for r in resumos)

        ranking = self._ranking()
        apelidos = [apelido for apelido, _ in ranking]
        posicao = (
            apelidos.index(jogador.apelido) + 1
            if jogador.apelido in apelidos
            else None
        )
        visiveis = [r for r in resumos if _passa_no_filtro(r, filtro)]
        return Historico(
            partidas=visiveis,
            jogadas=len(resumos),
            vitorias=vitorias,
            posicao_no_ranking=posicao,
            ranking=ranking[: self._tamanho_ranking],
        )

    def _ranking(self) -> List[Tuple[str, int]]:
        contagem: Counter = Counter()
        for partida in self._partidas.listar_finalizadas():
            vencedor = partida.participante(partida.vencedor_id)
            if not vencedor.robo:
                contagem[vencedor.apelido] += 1
        return sorted(contagem.items(), key=lambda item: (-item[1], item[0]))

    @staticmethod
    def _resumir(partida: Partida, jogador_id: int) -> ResumoPartida:
        ordem = [p.jogador_id for p in partida.classificacao()]
        duracao = None
        if partida.iniciada_em and partida.finalizada_em:
            intervalo = partida.finalizada_em - partida.iniciada_em
            segundos = intervalo.total_seconds()
            duracao = max(1, round(segundos / 60))
        return ResumoPartida(
            partida_id=partida.id,
            nome=partida.nome,
            data=partida.finalizada_em,
            jogadores=len(partida.participantes),
            vencedor=partida.participante(partida.vencedor_id).apelido,
            duracao_min=duracao,
            posicao=ordem.index(jogador_id) + 1,
        )


def _passa_no_filtro(resumo: ResumoPartida, filtro: str) -> bool:
    if filtro == "vitorias":
        return resumo.venceu
    if filtro == "derrotas":
        return not resumo.venceu
    return True
