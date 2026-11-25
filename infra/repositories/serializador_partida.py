"""Converte a entidade Partida de/para JSON (estado completo do jogo)."""

import json
from datetime import datetime
from typing import Optional

from domain.carta import Carta, Cor, TipoCarta
from domain.partida import (
    Lance,
    MotivoRemocao,
    Participante,
    Partida,
    StatusPartida,
)
from domain.regras import regras_por_nome


def _carta_para_dict(carta: Carta) -> dict:
    return {
        "id": carta.id,
        "tipo": carta.tipo.value,
        "cor": carta.cor.value if carta.cor else None,
        "numero": carta.numero,
    }


def _carta_de_dict(dados: dict) -> Carta:
    return Carta(
        id=dados["id"],
        tipo=TipoCarta(dados["tipo"]),
        cor=Cor(dados["cor"]) if dados["cor"] else None,
        numero=dados["numero"],
    )


def _data(texto: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(texto) if texto else None


def _texto(data: Optional[datetime]) -> Optional[str]:
    return data.isoformat() if data else None


def partida_para_json(partida: Partida) -> str:
    estado = {
        "codigo": partida.codigo,
        "nome": partida.nome,
        "anfitriao_id": partida.anfitriao_id,
        "max_jogadores": partida.max_jogadores,
        "privada": partida.privada,
        "status": partida.status.value,
        "participantes": [
            {
                "jogador_id": p.jogador_id,
                "apelido": p.apelido,
                "robo": p.robo,
                "avatar": p.avatar,
                "ultimo_sinal": _texto(p.ultimo_sinal),
                "desconectado": p.desconectado,
                "faltas_seguidas": p.faltas_seguidas,
                "avisou_duno": p.avisou_duno,
                "mao": [_carta_para_dict(c) for c in p.mao],
            }
            for p in partida.participantes
        ],
        "monte": [_carta_para_dict(c) for c in partida.monte],
        "descarte": [_carta_para_dict(c) for c in partida.descarte],
        "cor_atual": partida.cor_atual.value if partida.cor_atual else None,
        "vez": partida.vez,
        "sentido": partida.sentido,
        "turno": partida.turno,
        "vencedor_id": partida.vencedor_id,
        "lances": [[lance.turno, lance.texto] for lance in partida.lances],
        "versao": partida.versao,
        "regras": partida.regras.nome,
        "compra_acumulada": partida.compra_acumulada,
        "quem_passou_compra": partida.quem_passou_compra,
        "janela_nove_aberta": partida.janela_nove_aberta,
        "janela_nove_aberta_em": _texto(partida.janela_nove_aberta_em),
        "bateram": partida.bateram,
        "vez_desde": _texto(partida.vez_desde),
        "removidos": [
            [jogador_id, motivo.value]
            for jogador_id, motivo in partida.removidos.items()
        ],
        "criada_em": _texto(partida.criada_em),
        "iniciada_em": _texto(partida.iniciada_em),
        "finalizada_em": _texto(partida.finalizada_em),
    }
    return json.dumps(estado, ensure_ascii=False)


def partida_de_json(partida_id: int, texto: str) -> Partida:
    dados = json.loads(texto)
    return Partida(
        id=partida_id,
        codigo=dados["codigo"],
        nome=dados["nome"],
        anfitriao_id=dados["anfitriao_id"],
        max_jogadores=dados["max_jogadores"],
        privada=dados["privada"],
        status=StatusPartida(dados["status"]),
        participantes=[
            Participante(
                jogador_id=p["jogador_id"],
                apelido=p["apelido"],
                robo=p["robo"],
                # Partidas salvas antes da H01 não têm avatar.
                avatar=p.get("avatar", 0),
                ultimo_sinal=_data(p.get("ultimo_sinal")),
                desconectado=p.get("desconectado", False),
                faltas_seguidas=p.get("faltas_seguidas", 0),
                avisou_duno=p["avisou_duno"],
                mao=[_carta_de_dict(c) for c in p["mao"]],
            )
            for p in dados["participantes"]
        ],
        monte=[_carta_de_dict(c) for c in dados["monte"]],
        descarte=[_carta_de_dict(c) for c in dados["descarte"]],
        cor_atual=Cor(dados["cor_atual"]) if dados["cor_atual"] else None,
        vez=dados["vez"],
        sentido=dados["sentido"],
        turno=dados["turno"],
        vencedor_id=dados["vencedor_id"],
        lances=[Lance(turno, texto) for turno, texto in dados["lances"]],
        # Partidas salvas antes do EN01 não têm versão.
        versao=dados.get("versao", 0),
        # Partidas salvas antes da F04 usam as regras clássicas.
        regras=regras_por_nome(dados.get("regras", "classicas")),
        compra_acumulada=dados.get("compra_acumulada", 0),
        quem_passou_compra=dados.get("quem_passou_compra"),
        janela_nove_aberta=dados.get("janela_nove_aberta", False),
        janela_nove_aberta_em=_data(dados.get("janela_nove_aberta_em")),
        bateram=dados.get("bateram", []),
        # Partidas salvas antes do tempo da vez não têm estes campos.
        vez_desde=_data(dados.get("vez_desde")),
        removidos={
            jogador_id: MotivoRemocao(motivo)
            for jogador_id, motivo in dados.get("removidos", [])
        },
        criada_em=_data(dados["criada_em"]),
        iniciada_em=_data(dados["iniciada_em"]),
        finalizada_em=_data(dados["finalizada_em"]),
    )
