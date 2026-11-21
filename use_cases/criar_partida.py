"""HU2 / H03 — Como jogador, quero criar uma sala e compartilhar um
código, para jogar com meus amigos."""

from typing import Optional

from domain.partida import Partida
from domain.regras import Regras, RegrasClassicas
from use_cases._comum import obter_jogador
from use_cases.portas import (
    GeradorCodigo,
    Relogio,
    RepositorioJogadores,
    RepositorioPartidas,
)

TENTATIVAS_DE_CODIGO = 20


class CriarPartida:
    def __init__(
        self,
        partidas: RepositorioPartidas,
        jogadores: RepositorioJogadores,
        gerador_codigo: GeradorCodigo,
        relogio: Relogio,
        regras: Optional[Regras] = None,
    ) -> None:
        self._partidas = partidas
        self._jogadores = jogadores
        self._gerador_codigo = gerador_codigo
        self._relogio = relogio
        # As regras das salas novas são escolhidas no container (F04);
        # a escolha pelo dono da sala é a H22, no Incremento 2.
        self._regras = regras or RegrasClassicas()

    def executar(
        self,
        anfitriao_id: int,
        nome: str,
        max_jogadores: int = 4,
        privada: bool = False,
    ) -> Partida:
        anfitriao = obter_jogador(self._jogadores, anfitriao_id)
        partida = Partida(
            codigo=self._codigo_livre(),
            nome=nome,
            anfitriao_id=anfitriao.id,
            max_jogadores=max_jogadores,
            privada=privada,
            criada_em=self._relogio.agora(),
            regras=self._regras,
        )
        partida.adicionar_jogador(anfitriao)
        return self._partidas.salvar(partida)

    def _codigo_livre(self) -> str:
        for _ in range(TENTATIVAS_DE_CODIGO):
            codigo = self._gerador_codigo.gerar()
            if self._partidas.buscar_por_codigo(codigo) is None:
                return codigo
        raise RuntimeError("Não foi possível gerar um código de sala livre.")
