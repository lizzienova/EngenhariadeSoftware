"""Regras do jogo como estratégia substituível.

Princípio Aberto/Fechado (OCP): as regras específicas do Duno entram
como uma nova subclasse de ``Regras``, sem alterar a entidade Partida.
"""

from abc import ABC, abstractmethod
from datetime import timedelta

from domain.carta import Carta, Cor, TipoCarta


class Regras(ABC):
    nome = "base"
    min_jogadores = 2
    max_jogadores = 10
    cartas_iniciais = 7
    quantidade_baralhos = 2
    # Regras da casa: +2 e +4 podem ser respondidos e a compra acumula.
    acumula_compra = False
    # Regras de reação da casa (F06): corte e bater na mesa no 9.
    permite_corte = False
    bate_no_nove = False
    tempo_para_bater = timedelta(seconds=5)
    penalidade_bater = 1
    # H25: descartar de uma vez várias cartas de mesmo valor.
    permite_descarte_multiplo = False
    # Penalidade do "Duno!" só quando outro jogador denuncia.
    duno_por_denuncia = False
    penalidade_sem_duno = 2
    # Tempo de cada jogada: quem não joga nesse tempo perde a vez e compra
    # como se tivesse comprado; depois de algumas vezes seguidas assim, a
    # pessoa sai da partida por ausência.
    tempo_da_vez = timedelta(seconds=30)
    faltas_para_remover = 3

    @abstractmethod
    def pode_jogar(self, carta: Carta, topo: Carta, cor_atual: Cor) -> bool:
        """Diz se ``carta`` pode ser jogada sobre ``topo``."""

    @abstractmethod
    def pontos(self, carta: Carta) -> int:
        """Pontos que a carta vale na mão de quem perdeu."""

    def pode_responder_compra(
        self, carta: Carta, topo: Carta, cor_atual: Cor
    ) -> bool:
        """Com uma compra acumulada pendente, diz se ``carta`` responde a
        ela. Sem acúmulo de compra, nenhuma carta responde."""
        return False

    def pode_cortar(
        self, carta: Carta, topo: Carta, ha_compra_acumulada: bool
    ) -> bool:
        """Diz se ``carta`` corta ``topo`` fora da vez. Sem corte, não."""
        return False


class RegrasClassicas(Regras):
    """Mecânica-base: mesma cor, mesmo número/ação ou curinga."""

    nome = "classicas"

    def pode_jogar(self, carta: Carta, topo: Carta, cor_atual: Cor) -> bool:
        if carta.eh_curinga:
            return True
        if carta.cor == cor_atual:
            return True
        if carta.tipo is not topo.tipo:
            return False
        if carta.tipo is TipoCarta.NUMERO:
            return carta.numero == topo.numero
        return True

    def pontos(self, carta: Carta) -> int:
        if carta.eh_curinga:
            return 50
        if carta.tipo is TipoCarta.NUMERO:
            return carta.numero
        return 20


class RegrasDaCasa(RegrasClassicas):
    """Regras 2, 3 e 4 da casa (F04): acúmulo de compra.

    Decisões do grupo (planejamento.md, Etapa 0 e Etapa 8):
    - +2 sobre +2 e +4 sobre +2 de qualquer cor; os valores somam (H13, H14).
    - +2 sobre +4 só na cor escolhida (H15).
    - Inverter ou pular da mesma cor da carta anterior respondem à compra
      (H16); contra um +4, só +2 na cor escolhida ou outro +4.
    """

    nome = "casa"
    acumula_compra = True
    permite_corte = True
    bate_no_nove = True
    permite_descarte_multiplo = True
    duno_por_denuncia = True

    def pode_responder_compra(
        self, carta: Carta, topo: Carta, cor_atual: Cor
    ) -> bool:
        if carta.tipo is TipoCarta.CURINGA_MAIS_QUATRO:
            return True
        if carta.tipo is TipoCarta.MAIS_DOIS:
            return topo.tipo is TipoCarta.MAIS_DOIS or carta.cor == cor_atual
        if carta.tipo in (TipoCarta.INVERTER, TipoCarta.PULAR):
            return (
                topo.tipo is not TipoCarta.CURINGA_MAIS_QUATRO
                and carta.cor == cor_atual
            )
        return False

    def pode_cortar(
        self, carta: Carta, topo: Carta, ha_compra_acumulada: bool
    ) -> bool:
        """H19: corta quem tem carta idêntica (mesma cor e mesmo valor).

        Curingas não cortam (não têm cor). Com compra acumulada, só um +2
        idêntico corta, e o valor soma ao acúmulo (decisão do grupo).
        """
        if carta.eh_curinga or topo.eh_curinga:
            return False
        if ha_compra_acumulada and carta.tipo is not TipoCarta.MAIS_DOIS:
            return False
        return (
            carta.tipo is topo.tipo
            and carta.cor is topo.cor
            and carta.numero == topo.numero
        )


REGRAS_POR_NOME = {
    regras.nome: regras for regras in (RegrasClassicas, RegrasDaCasa)
}


def regras_por_nome(nome: str) -> Regras:
    """Recria as regras de uma partida salva (padrão: clássicas)."""
    return REGRAS_POR_NOME.get(nome, RegrasClassicas)()
