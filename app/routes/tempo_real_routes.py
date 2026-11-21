"""EN01 — canal WebSocket de uma sala (passo 6b).

Antes da conexão ser aceita, ``_verificar_acesso`` exige login, que o
jogador esteja na sala e, quando configurado, conexão criptografada
(WSS). Depois de aceita, a tela recebe a versão da partida sempre que ela
muda e manda um sinal de presença periódico.
"""

from flask import Blueprint, current_app, g, request, session
from flask_sock import Sock

from app.routes._apoio import casos
from domain.excecoes import ErroDominio
from use_cases.excecoes import NaoEncontrado

bp = Blueprint(
    "tempo_real", __name__, url_prefix="/partidas/<int:partida_id>"
)
sock = Sock()

MENSAGEM_DE_SINAL = "sinal"
# Código de fechamento "violação de política" (RFC 6455).
FECHAMENTO_POLITICA = 1008


@bp.before_request
def _verificar_acesso():
    if current_app.config["EXIGIR_WSS"] and not request.is_secure:
        return "Conexão sem criptografia recusada: use WSS.", 403
    if "jogador_id" not in session:
        return "Entre com seu perfil para continuar.", 401
    partida_id = request.view_args["partida_id"]
    try:
        partida = casos().obter_partida.executar(partida_id)
    except NaoEncontrado as erro:
        return str(erro), 404
    if not partida.tem_jogador(session["jogador_id"]):
        return "Você não está nesta partida.", 403
    g.codigo_sala = partida.codigo
    return None


@sock.route("/ws", bp=bp)
def canal(ws, partida_id: int):
    canais = current_app.extensions["duno_canais"]
    jogador_id = session["jogador_id"]
    meu_canal = canais.registrar(g.codigo_sala, ws)
    try:
        meu_canal.enviar_versao(_sinalizar(jogador_id, partida_id))
        while True:
            if ws.receive() == MENSAGEM_DE_SINAL:
                meu_canal.enviar_versao(_sinalizar(jogador_id, partida_id))
    except (ErroDominio, NaoEncontrado) as erro:
        ws.close(reason=FECHAMENTO_POLITICA, message=str(erro))
    finally:
        canais.remover(g.codigo_sala, meu_canal)


def _sinalizar(jogador_id: int, partida_id: int) -> int:
    with current_app.extensions["duno_travas"].da_sala(partida_id):
        return casos().sinalizar_presenca.executar(jogador_id, partida_id)
