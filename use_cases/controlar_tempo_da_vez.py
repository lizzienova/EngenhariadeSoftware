"""HU9, tempo da vez: quem não joga a tempo perde a vez e, depois de
algumas vezes seguidas, sai da partida por ausência.

Roda de forma preguiçosa, como a janela do 9: a rota da mesa chama este
caso de uso ao mostrar a partida, e a tela pede a mesa de novo quando a
contagem da vez chega a zero.
"""

from typing import Optional

from domain.baralho import Embaralhador
from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.portas import Relogio, RepositorioPartidas


class ControlarTempoDaVez:
    def __init__(
        self,
        partidas: RepositorioPartidas,
        embaralhador: Embaralhador,
        relogio: Relogio,
    ) -> None:
        self._partidas = partidas
        self._embaralhador = embaralhador
        self._relogio = relogio

    def executar(self, partida_id: int) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        agora = self._relogio.agora()
        marcou = partida.cronometrar_vez(agora)
        estourou = partida.estourar_tempo_da_vez(agora, self._embaralhador)
        if marcou or estourou:
            return self._partidas.salvar(partida)
        return partida

    def segundos_restantes(self, partida: Partida) -> Optional[int]:
        """Quanto falta para o jogador da vez, pelo relógio do servidor
        (a tela não usa o relógio do aparelho, que pode estar errado)."""
        return partida.segundos_restantes_da_vez(self._relogio.agora())
