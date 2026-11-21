"""Como jogador, quero denunciar quem ficou com uma carta sem avisar
"Duno!", para que ele compre a penalidade."""

from domain.baralho import Embaralhador
from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.portas import RepositorioPartidas


class DenunciarDuno:
    def __init__(
        self, partidas: RepositorioPartidas, embaralhador: Embaralhador
    ) -> None:
        self._partidas = partidas
        self._embaralhador = embaralhador

    def executar(
        self, denunciante_id: int, partida_id: int, denunciado_id: int
    ) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        partida.denunciar_duno(
            denunciante_id, denunciado_id, self._embaralhador
        )
        return self._partidas.salvar(partida)
