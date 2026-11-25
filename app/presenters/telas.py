"""Modelos de tela do lobby, da sala de espera e do fim de partida."""

from dataclasses import dataclass
from typing import List, Optional

from app.presenters.avatares import AvatarVM, avatar_vm
from domain.partida import TEMPO_PARA_EXPIRAR, Partida, StatusPartida
from domain.regras import Regras
from use_cases.consultar_partidas import Lobby


# --------------------------------------------------------------------
# Lobby
# --------------------------------------------------------------------
@dataclass(frozen=True)
class SalaResumoVM:
    id: int
    nome: str
    anfitriao: str
    codigo: str
    jogadores: int
    max_jogadores: int
    ocupacao: int
    situacao: str


@dataclass(frozen=True)
class LobbyVM:
    abertas: List[SalaResumoVM]
    minhas: List[SalaResumoVM]
    opcoes_max: List[int]


def _resumo(partida: Partida) -> SalaResumoVM:
    anfitriao = next(
        (
            p.apelido
            for p in partida.participantes
            if p.jogador_id == partida.anfitriao_id
        ),
        "—",
    )
    total = len(partida.participantes)
    situacao = (
        "Em andamento"
        if partida.status is StatusPartida.EM_ANDAMENTO
        else "Aguardando jogadores"
    )
    return SalaResumoVM(
        id=partida.id,
        nome=partida.nome,
        anfitriao=anfitriao,
        codigo=partida.codigo,
        jogadores=total,
        max_jogadores=partida.max_jogadores,
        ocupacao=round(100 * total / partida.max_jogadores),
        situacao=situacao,
    )


def apresentar_lobby(lobby: Lobby) -> LobbyVM:
    return LobbyVM(
        abertas=[_resumo(p) for p in lobby.abertas],
        minhas=[_resumo(p) for p in lobby.minhas_ativas],
        opcoes_max=list(
            range(Regras.min_jogadores, Regras.max_jogadores + 1)
        ),
    )


# --------------------------------------------------------------------
# Sala de espera
# --------------------------------------------------------------------
@dataclass(frozen=True)
class JogadorSalaVM:
    jogador_id: int
    apelido: str
    avatar: AvatarVM
    anfitriao: bool
    voce: bool
    robo: bool
    desconectado: bool
    pode_remover: bool


@dataclass(frozen=True)
class SalaVM:
    id: int
    nome: str
    codigo: str
    privada: bool
    jogadores: List[JogadorSalaVM]
    vagas_livres: int
    max_jogadores: int
    participo: bool
    sou_anfitriao: bool
    pode_iniciar: bool
    pode_adicionar_robo: bool
    min_jogadores: int
    cartas_iniciais: int
    penalidade_sem_duno: int
    minutos_para_expirar: int
    versao: int
    acumula_compra: bool
    segundos_da_vez: int
    faltas_para_remover: int


def apresentar_sala(partida: Partida, jogador_id: int) -> SalaVM:
    regras = partida.regras
    sou_anfitriao = partida.anfitriao_id == jogador_id
    return SalaVM(
        id=partida.id,
        nome=partida.nome,
        codigo=partida.codigo,
        privada=partida.privada,
        jogadores=[
            JogadorSalaVM(
                jogador_id=p.jogador_id,
                apelido=p.apelido,
                avatar=avatar_vm(p.avatar),
                anfitriao=p.jogador_id == partida.anfitriao_id,
                voce=p.jogador_id == jogador_id,
                robo=p.robo,
                desconectado=p.desconectado,
                pode_remover=sou_anfitriao and p.jogador_id != jogador_id,
            )
            for p in partida.participantes
        ],
        vagas_livres=partida.max_jogadores - len(partida.participantes),
        max_jogadores=partida.max_jogadores,
        participo=partida.tem_jogador(jogador_id),
        sou_anfitriao=sou_anfitriao,
        pode_iniciar=(
            sou_anfitriao
            and len(partida.participantes) >= regras.min_jogadores
        ),
        pode_adicionar_robo=sou_anfitriao and not partida.esta_cheia,
        min_jogadores=regras.min_jogadores,
        cartas_iniciais=regras.cartas_iniciais,
        penalidade_sem_duno=regras.penalidade_sem_duno,
        minutos_para_expirar=int(TEMPO_PARA_EXPIRAR.total_seconds() // 60),
        versao=partida.versao,
        acumula_compra=regras.acumula_compra,
        segundos_da_vez=int(regras.tempo_da_vez.total_seconds()),
        faltas_para_remover=regras.faltas_para_remover,
    )


# --------------------------------------------------------------------
# Fim da partida
# --------------------------------------------------------------------
@dataclass(frozen=True)
class LinhaClassificacaoVM:
    posicao: int
    apelido: str
    avatar: AvatarVM
    cartas: int
    pontos: int
    vencedor: bool
    voce: bool


@dataclass(frozen=True)
class FimVM:
    nome: str
    vencedor: str
    venci: bool
    turno: int
    jogadores: int
    duracao_min: Optional[int]
    linhas: List[LinhaClassificacaoVM]
    # HU9: a partida acabou porque os outros saíram (não por ficar sem
    # cartas).
    sem_adversarios: bool


def apresentar_fim(partida: Partida, jogador_id: int) -> FimVM:
    vencedor = partida.participante(partida.vencedor_id)
    duracao = None
    if partida.iniciada_em and partida.finalizada_em:
        intervalo = partida.finalizada_em - partida.iniciada_em
        duracao = max(1, round(intervalo.total_seconds() / 60))
    return FimVM(
        nome=partida.nome,
        vencedor=vencedor.apelido,
        venci=vencedor.jogador_id == jogador_id,
        turno=partida.turno,
        jogadores=len(partida.participantes),
        duracao_min=duracao,
        linhas=[
            LinhaClassificacaoVM(
                posicao=posicao,
                apelido=p.apelido,
                avatar=avatar_vm(p.avatar),
                cartas=len(p.mao),
                pontos=partida.pontos_na_mao(p),
                vencedor=p is vencedor,
                voce=p.jogador_id == jogador_id,
            )
            for posicao, p in enumerate(partida.classificacao(), start=1)
        ],
        sem_adversarios=bool(vencedor.mao),
    )
