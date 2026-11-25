"""Composition root: o único lugar que conhece as classes concretas.

Aqui as portas recebem suas implementações (SQLite, random) e cada
caso de uso é montado com as dependências de que precisa (DIP).
"""

from dataclasses import dataclass
from typing import Optional

from domain.baralho import Embaralhador
from domain.regras import RegrasDaCasa
from domain.robo import EstrategiaRoboSimples
from infra.db.database import BancoDeDados
from infra.notificador_websocket import NotificadorWebSocket
from infra.repositories.repositorio_jogadores_sqlite import (
    RepositorioJogadoresSQLite,
)
from infra.repositories.repositorio_partidas_sqlite import (
    RepositorioPartidasSQLite,
)
from infra.servicos import (
    EmbaralhadorAleatorio,
    GeradorCodigoAleatorio,
    NotificadorNulo,
    RelogioDoSistema,
    SorteadorAleatorio,
)
from use_cases.adicionar_robo import AdicionarRobo
from use_cases.avisar_duno import AvisarDuno
from use_cases.bater_na_mesa import BaterNaMesa, ResolverJanelaDoNove
from use_cases.comprar_carta import ComprarCarta
from use_cases.controlar_tempo_da_vez import ControlarTempoDaVez
from use_cases.consultar_historico import ConsultarHistorico
from use_cases.consultar_partidas import ConsultarLobby, ObterPartida
from use_cases.criar_partida import CriarPartida
from use_cases.cortar_carta import CortarCarta
from use_cases.criar_perfil import CriarPerfil
from use_cases.denunciar_duno import DenunciarDuno
from use_cases.descartar_cartas import DescartarCartas
from use_cases.encerrar_salas_expiradas import EncerrarSalasExpiradas
from use_cases.entrar_na_partida import EntrarNaPartida, SairDaPartida
from use_cases.executar_jogadas_dos_robos import ExecutarJogadasDosRobos
from use_cases.expulsar_jogador import ExpulsarJogador
from use_cases.iniciar_partida import IniciarPartida
from use_cases.jogar_carta import JogarCarta
from use_cases.notificacao import RepositorioPartidasQueNotifica
from use_cases.portas import (
    GeradorCodigo,
    NotificadorSala,
    Relogio,
    Sorteador,
)
from use_cases.sinalizar_presenca import SinalizarPresenca


@dataclass(frozen=True)
class CasosDeUso:
    criar_perfil: CriarPerfil
    criar_partida: CriarPartida
    entrar_na_partida: EntrarNaPartida
    sair_da_partida: SairDaPartida
    adicionar_robo: AdicionarRobo
    iniciar_partida: IniciarPartida
    jogar_carta: JogarCarta
    comprar_carta: ComprarCarta
    avisar_duno: AvisarDuno
    executar_jogadas_dos_robos: ExecutarJogadasDosRobos
    consultar_lobby: ConsultarLobby
    obter_partida: ObterPartida
    consultar_historico: ConsultarHistorico
    encerrar_salas_expiradas: EncerrarSalasExpiradas
    sinalizar_presenca: SinalizarPresenca
    cortar_carta: CortarCarta
    bater_na_mesa: BaterNaMesa
    resolver_janela_do_nove: ResolverJanelaDoNove
    descartar_cartas: DescartarCartas
    denunciar_duno: DenunciarDuno
    expulsar_jogador: ExpulsarJogador
    controlar_tempo_da_vez: ControlarTempoDaVez


def montar_casos_de_uso(
    caminho_banco: str,
    embaralhador: Optional[Embaralhador] = None,
    gerador_codigo: Optional[GeradorCodigo] = None,
    relogio: Optional[Relogio] = None,
    sorteador: Optional[Sorteador] = None,
    notificador: Optional[NotificadorSala] = None,
) -> CasosDeUso:
    banco = BancoDeDados(caminho_banco)
    banco.criar_tabelas()
    jogadores = RepositorioJogadoresSQLite(banco)
    partidas = RepositorioPartidasQueNotifica(
        RepositorioPartidasSQLite(banco), notificador or NotificadorNulo()
    )
    embaralhador = embaralhador or EmbaralhadorAleatorio()
    gerador_codigo = gerador_codigo or GeradorCodigoAleatorio()
    relogio = relogio or RelogioDoSistema()
    sorteador = sorteador or SorteadorAleatorio()

    return CasosDeUso(
        criar_perfil=CriarPerfil(jogadores),
        criar_partida=CriarPartida(
            partidas, jogadores, gerador_codigo, relogio, RegrasDaCasa()
        ),
        entrar_na_partida=EntrarNaPartida(partidas, jogadores),
        sair_da_partida=SairDaPartida(partidas),
        adicionar_robo=AdicionarRobo(partidas, jogadores),
        iniciar_partida=IniciarPartida(
            partidas, embaralhador, relogio, sorteador
        ),
        jogar_carta=JogarCarta(partidas, embaralhador, relogio),
        comprar_carta=ComprarCarta(partidas, embaralhador, relogio),
        avisar_duno=AvisarDuno(partidas),
        executar_jogadas_dos_robos=ExecutarJogadasDosRobos(
            partidas, embaralhador, EstrategiaRoboSimples(), relogio
        ),
        consultar_lobby=ConsultarLobby(partidas),
        obter_partida=ObterPartida(partidas),
        consultar_historico=ConsultarHistorico(partidas, jogadores),
        encerrar_salas_expiradas=EncerrarSalasExpiradas(partidas, relogio),
        sinalizar_presenca=SinalizarPresenca(partidas, relogio),
        cortar_carta=CortarCarta(partidas, embaralhador, relogio),
        bater_na_mesa=BaterNaMesa(partidas, embaralhador, relogio),
        resolver_janela_do_nove=ResolverJanelaDoNove(
            partidas, embaralhador, relogio
        ),
        descartar_cartas=DescartarCartas(partidas, embaralhador, relogio),
        denunciar_duno=DenunciarDuno(partidas, embaralhador),
        expulsar_jogador=ExpulsarJogador(partidas, embaralhador, relogio),
        controlar_tempo_da_vez=ControlarTempoDaVez(
            partidas, embaralhador, relogio
        ),
    )


def criar_notificador_tempo_real() -> NotificadorWebSocket:
    """EN01: o mesmo objeto avisa as salas (porta NotificadorSala, usada
    pelo repositório) e guarda os canais abertos (usado pela rota de
    WebSocket). Por isso ele é criado aqui e entregue aos dois lados."""
    return NotificadorWebSocket()
