"""Modelos de tela da mesa de jogo e da escolha de cor."""

from collections import Counter
from dataclasses import dataclass
from typing import List, Optional

from app.presenters.avatares import AvatarVM, avatar_vm
from app.presenters.cartas import FORMAS, CartaVM, apresentar_carta
from domain.carta import Cor, TipoCarta
from domain.excecoes import JogadaInvalida
from domain.partida import Lance, Participante, Partida

LANCES_VISIVEIS = 12


@dataclass(frozen=True)
class OponenteVM:
    jogador_id: int
    apelido: str
    avatar: AvatarVM
    cartas: int
    situacao: str
    destaque: bool
    robo: bool
    pode_denunciar: bool
    pode_remover: bool


@dataclass(frozen=True)
class MesaVM:
    partida_id: int
    nome: str
    codigo: str
    turno: int
    oponentes: List[OponenteVM]
    mao: List[CartaVM]
    topo: CartaVM
    cor_embaixo: Optional[str]
    cor_atual: str
    cor_atual_nome: str
    sentido: str
    vez_de: str
    minha_vez: bool
    monte: int
    mensagem: str
    lances: List[Lance]
    versao: int
    compra_acumulada: int
    texto_comprar: str
    janela_nove_aberta: bool
    ja_bati: bool
    segundos_para_bater: int
    pode_cortar: bool
    # Para a tela saber o que mudou entre duas atualizações (som e
    # animação) sem recarregar a página.
    topo_id: int
    janela_id: str
    descarte_multiplo: bool
    deve_duno: bool
    # HU9: tempo da vez (None quando não há contagem) e remoção.
    segundos_da_vez: Optional[int]
    tempo_da_vez: int
    porcentagem_do_tempo: int
    minhas_faltas: int
    faltas_para_remover: int
    sou_anfitriao: bool


def apresentar_mesa(
    partida: Partida, jogador_id: int, segundos_da_vez: Optional[int] = None
) -> MesaVM:
    """``segundos_da_vez`` vem do relógio do servidor (caso de uso
    ControlarTempoDaVez); o presenter não lê o relógio."""
    eu = partida.participante(jogador_id)
    jogaveis = partida.cartas_jogaveis(jogador_id)
    cortaveis = partida.cartas_cortaveis(jogador_id)
    combinaveis = _combinaveis(partida, eu.mao, jogaveis)
    minha_vez = partida.eh_vez_de(jogador_id)
    da_vez = partida.participante_da_vez
    embaixo = partida.descarte[-2] if len(partida.descarte) > 1 else None
    tempo_total = int(partida.regras.tempo_da_vez.total_seconds())

    return MesaVM(
        partida_id=partida.id,
        nome=partida.nome,
        codigo=partida.codigo,
        turno=partida.turno,
        oponentes=[
            _oponente(partida, p, jogador_id)
            for p in _oponentes_em_ordem(partida, eu)
        ],
        mao=[
            apresentar_carta(
                c, c.id in jogaveis, c.id in cortaveis, c.id in combinaveis
            )
            for c in eu.mao
        ],
        topo=apresentar_carta(partida.topo),
        cor_embaixo=apresentar_carta(embaixo).cor if embaixo else None,
        cor_atual=partida.cor_atual.value,
        cor_atual_nome=partida.cor_atual.nome,
        sentido="Horário" if partida.sentido == 1 else "Anti-horário",
        vez_de="Você" if minha_vez else da_vez.apelido,
        minha_vez=minha_vez,
        monte=len(partida.monte),
        mensagem=_mensagem(
            partida, minha_vez, bool(jogaveis), da_vez, jogador_id
        ),
        lances=list(reversed(partida.lances))[:LANCES_VISIVEIS],
        versao=partida.versao,
        compra_acumulada=partida.compra_acumulada,
        texto_comprar=(
            f"Comprar {partida.compra_acumulada} cartas"
            if partida.compra_acumulada
            else "Comprar carta"
        ),
        janela_nove_aberta=partida.janela_nove_aberta,
        ja_bati=jogador_id in partida.bateram,
        segundos_para_bater=int(
            partida.regras.tempo_para_bater.total_seconds()
        ),
        pode_cortar=bool(cortaveis),
        topo_id=partida.topo.id,
        janela_id=(
            partida.janela_nove_aberta_em.isoformat()
            if partida.janela_nove_aberta_em
            else str(partida.versao)
        )
        if partida.janela_nove_aberta
        else "",
        descarte_multiplo=partida.regras.permite_descarte_multiplo,
        deve_duno=partida.deve_duno(eu),
        segundos_da_vez=segundos_da_vez,
        tempo_da_vez=tempo_total,
        porcentagem_do_tempo=(
            round(100 * segundos_da_vez / tempo_total)
            if segundos_da_vez is not None and tempo_total
            else 0
        ),
        minhas_faltas=eu.faltas_seguidas,
        faltas_para_remover=partida.regras.faltas_para_remover,
        sou_anfitriao=partida.anfitriao_id == jogador_id,
    )


def _combinaveis(partida: Partida, mao, jogaveis) -> set:
    """Cartas que não podem abrir a jogada, mas podem acompanhar uma carta
    jogável de mesmo valor num descarte de várias (H25)."""
    if not partida.regras.permite_descarte_multiplo or not jogaveis:
        return set()
    valores = {(c.tipo, c.numero) for c in mao if c.id in jogaveis}
    return {
        c.id
        for c in mao
        if c.id not in jogaveis and (c.tipo, c.numero) in valores
    }


def _oponentes_em_ordem(partida: Partida, eu: Participante):
    indice = partida.participantes.index(eu)
    total = len(partida.participantes)
    return [
        partida.participantes[(indice + passo) % total]
        for passo in range(1, total)
    ]


def _oponente(
    partida: Partida, participante: Participante, jogador_id: int
) -> OponenteVM:
    da_vez = participante is partida.participante_da_vez
    if participante.desconectado:
        situacao = "Sem conexão"
    elif da_vez:
        situacao = "Jogando agora"
    elif participante.avisou_duno and len(participante.mao) == 1:
        situacao = "Avisou Duno!"
    elif participante is partida.proximo_participante:
        situacao = "Próximo a jogar"
    else:
        situacao = "Robô" if participante.robo else "Aguardando"
    if participante.faltas_seguidas and not participante.desconectado:
        limite = partida.regras.faltas_para_remover
        situacao += (
            f" · {participante.faltas_seguidas}/{limite} vezes sem jogar"
        )
    return OponenteVM(
        jogador_id=participante.jogador_id,
        apelido=participante.apelido,
        avatar=avatar_vm(participante.avatar),
        cartas=len(participante.mao),
        situacao=situacao,
        destaque=da_vez or situacao == "Avisou Duno!",
        robo=participante.robo,
        pode_denunciar=partida.deve_duno(participante),
        pode_remover=partida.anfitriao_id == jogador_id,
    )


def _mensagem(partida, minha_vez, tem_jogada, da_vez, jogador_id) -> str:
    if partida.janela_nove_aberta:
        if jogador_id in partida.bateram:
            return "Você já bateu na mesa. Aguardando os outros…"
        return "Saiu um 9! Bata na mesa antes que o tempo acabe."
    acumulada = partida.compra_acumulada
    if acumulada and not minha_vez:
        return (
            f"Compra acumulada: +{acumulada}. Aguardando {da_vez.apelido} "
            "responder ou comprar…"
        )
    if acumulada and not tem_jogada:
        return (
            f"Compra acumulada: +{acumulada}. Você não tem resposta: "
            f"compre {acumulada} cartas."
        )
    if acumulada:
        return (
            f"Compra acumulada: +{acumulada}. Responda com +2, +4, "
            f"inverter ou pular permitidos, ou compre {acumulada} cartas."
        )
    if not minha_vez:
        return f"Aguardando {da_vez.apelido} jogar…"
    if not tem_jogada:
        return "Você não tem jogada. Compre uma carta do monte."
    cor = partida.cor_atual.nome.lower()
    topo = partida.topo
    if topo.tipo is TipoCarta.NUMERO:
        return (
            f"Sua vez. Jogue uma carta {cor}, um {topo.numero} "
            "ou um curinga."
        )
    return f"Sua vez. Jogue uma carta {cor} ou um curinga."


# --------------------------------------------------------------------
# Escolha de cor do curinga
# --------------------------------------------------------------------
@dataclass(frozen=True)
class OpcaoCorVM:
    valor: str
    nome: str
    forma: str
    quantidade: int
    sugerida: bool


@dataclass(frozen=True)
class EscolhaCorVM:
    partida_id: int
    carta: CartaVM
    opcoes: List[OpcaoCorVM]
    carta_ids: List[int]


def apresentar_escolha_de_cor(
    partida: Partida, jogador_id: int, carta_ids: List[int]
) -> EscolhaCorVM:
    if not carta_ids:
        raise JogadaInvalida("Selecione um curinga da sua mão.")
    eu = partida.participante(jogador_id)
    cartas = [eu.carta(carta_id) for carta_id in carta_ids]
    carta = next((c for c in cartas if c.eh_curinga), None)
    if carta is None:
        raise JogadaInvalida("Só curingas pedem escolha de cor.")
    contagem = Counter(c.cor for c in eu.mao if c.cor)
    sugerida = contagem.most_common(1)[0][0] if contagem else Cor.VERMELHO
    return EscolhaCorVM(
        partida_id=partida.id,
        carta=apresentar_carta(carta),
        opcoes=[
            OpcaoCorVM(
                valor=cor.value,
                nome=cor.nome,
                forma=FORMAS[cor],
                quantidade=contagem.get(cor, 0),
                sugerida=cor is sugerida,
            )
            for cor in Cor
        ],
        carta_ids=list(carta_ids),
    )
