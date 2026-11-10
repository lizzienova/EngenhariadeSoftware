"""Erros de regra de negócio levantados pelas entidades."""


class ErroDominio(Exception):
    """Uma regra do jogo foi violada. A mensagem é exibível ao jogador."""


class JogadaInvalida(ErroDominio):
    """A carta ou ação escolhida não é permitida neste momento."""


class ForaDaVez(ErroDominio):
    """O jogador tentou agir fora do seu turno."""


class EstadoInvalido(ErroDominio):
    """A ação não combina com o estado atual da partida."""
