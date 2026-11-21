"""H20 — Como jogador, quero bater na mesa quando sair um 9; quem bate
por último (ou não bate a tempo) compra uma carta."""

from domain.baralho import Embaralhador
from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.portas import Relogio, RepositorioPartidas


class BaterNaMesa:
    def __init__(
        self,
        partidas: RepositorioPartidas,
        embaralhador: Embaralhador,
        relogio: Relogio,
    ) -> None:
        self._partidas = partidas
        self._embaralhador = embaralhador
        self._relogio = relogio

    def executar(self, jogador_id: int, partida_id: int) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        partida.bater_na_mesa(
            jogador_id, self._embaralhador, self._relogio.agora()
        )
        return self._partidas.salvar(partida)


class ResolverJanelaDoNove:
    """Fecha a janela do 9 quando o tempo acaba.

    Roda de forma preguiçosa, como a expiração de salas: a rota da mesa
    chama este caso de uso ao mostrar a partida, e a tela recarrega quando
    o tempo da janela termina.
    """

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
        if partida.resolver_janela_do_nove(
            self._relogio.agora(), self._embaralhador
        ):
            return self._partidas.salvar(partida)
        return partida
