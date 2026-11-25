"""HU9: como anfitrião, quero remover um jogador da sala ou da mesa, para
que a partida siga sem quem está atrapalhando ou não está jogando."""

from domain.baralho import Embaralhador
from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.portas import Relogio, RepositorioPartidas


class ExpulsarJogador:
    def __init__(
        self,
        partidas: RepositorioPartidas,
        embaralhador: Embaralhador,
        relogio: Relogio,
    ) -> None:
        self._partidas = partidas
        self._embaralhador = embaralhador
        self._relogio = relogio

    def executar(
        self, solicitante_id: int, partida_id: int, alvo_id: int
    ) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        partida.expulsar(
            solicitante_id, alvo_id, self._embaralhador, self._relogio.agora()
        )
        return self._partidas.salvar(partida)
