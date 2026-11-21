"""Implementações em memória das portas, para testar os casos de uso
isolados da infraestrutura (sem SQLite, sem Flask, sem aleatoriedade)."""

import copy
from datetime import datetime, timedelta
from itertools import count, cycle

from domain.baralho import Embaralhador
from domain.partida import StatusPartida
from use_cases.portas import (
    GeradorCodigo,
    NotificadorSala,
    Relogio,
    Sorteador,
    RepositorioJogadores,
    RepositorioPartidas,
)


class RepositorioJogadoresEmMemoria(RepositorioJogadores):
    def __init__(self):
        self._dados = {}
        self._ids = count(1)

    def buscar_por_id(self, jogador_id):
        return copy.deepcopy(self._dados.get(jogador_id))

    def buscar_robo_por_apelido(self, apelido):
        for jogador in self._dados.values():
            if jogador.robo and jogador.apelido.lower() == apelido.lower():
                return copy.deepcopy(jogador)
        return None

    def salvar(self, jogador):
        if jogador.id is None:
            jogador.id = next(self._ids)
        self._dados[jogador.id] = copy.deepcopy(jogador)
        return jogador


class RepositorioPartidasEmMemoria(RepositorioPartidas):
    """Guarda cópias: alterar o objeto devolvido não altera o
    "banco" até que ``salvar`` seja chamado — como num banco real."""

    def __init__(self):
        self._dados = {}
        self._ids = count(1)
        self.salvamentos = 0

    def buscar_por_id(self, partida_id):
        return copy.deepcopy(self._dados.get(partida_id))

    def buscar_por_codigo(self, codigo):
        for partida in self._dados.values():
            if partida.codigo == codigo.upper():
                return copy.deepcopy(partida)
        return None

    def salvar(self, partida):
        if partida.id is None:
            partida.id = next(self._ids)
        self._dados[partida.id] = copy.deepcopy(partida)
        self.salvamentos += 1
        return partida

    def listar_abertas(self):
        return [
            copy.deepcopy(p)
            for p in self._dados.values()
            if p.status is StatusPartida.AGUARDANDO
            and not p.privada
            and p.participantes
            and not p.esta_cheia
        ]

    def listar_aguardando(self):
        return [
            copy.deepcopy(p)
            for p in self._dados.values()
            if p.status is StatusPartida.AGUARDANDO
        ]

    def listar_do_jogador(self, jogador_id):
        return [
            copy.deepcopy(p)
            for p in self._dados.values()
            if p.tem_jogador(jogador_id)
        ]

    def listar_finalizadas(self):
        return [
            copy.deepcopy(p)
            for p in self._dados.values()
            if p.status is StatusPartida.FINALIZADA
        ]


class EmbaralhadorQueNaoEmbaralha(Embaralhador):
    """Mantém a ordem: deixa as partidas previsíveis nos testes."""

    def __init__(self):
        self.chamadas = 0

    def embaralhar(self, cartas):
        self.chamadas += 1


class GeradorCodigoFixo(GeradorCodigo):
    def __init__(self, *codigos):
        self._codigos = cycle(codigos or ("TESTE1",))

    def gerar(self):
        return next(self._codigos)


class RelogioFixo(Relogio):
    """Relógio parado, que só anda quando o teste manda."""

    def __init__(self, inicio=datetime(2026, 11, 21, 10, 0)):
        self._agora = inicio

    def agora(self):
        return self._agora

    def avancar(self, minutos=0, segundos=0):
        self._agora += timedelta(minutes=minutos, seconds=segundos)


class SorteadorFixo(Sorteador):
    """Sempre sorteia o mesmo índice e guarda o total recebido."""

    def __init__(self, indice=0):
        self.indice = indice
        self.totais = []

    def sortear_indice(self, total):
        self.totais.append(total)
        return self.indice


class NotificadorQueRegistra(NotificadorSala):
    """Guarda cada aviso (código da sala, versão) para os testes."""

    def __init__(self):
        self.avisos = []

    def notificar(self, codigo, versao):
        self.avisos.append((codigo, versao))
