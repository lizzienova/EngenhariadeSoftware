"""HU3 / H05 — Como dono da sala, quero iniciar a partida quando todos
tiverem entrado, para que cada jogador receba suas cartas e o jogo
comece."""

from domain.baralho import Embaralhador
from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.portas import Relogio, RepositorioPartidas, Sorteador


class IniciarPartida:
    def __init__(
        self,
        partidas: RepositorioPartidas,
        embaralhador: Embaralhador,
        relogio: Relogio,
        sorteador: Sorteador,
    ) -> None:
        self._partidas = partidas
        self._embaralhador = embaralhador
        self._relogio = relogio
        self._sorteador = sorteador

    def executar(self, solicitante_id: int, partida_id: int) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        partida.iniciar(
            solicitante_id,
            self._embaralhador,
            self._relogio.agora(),
            primeiro=self._sorteador.sortear_indice(
                len(partida.participantes)
            ),
        )
        return self._partidas.salvar(partida)
