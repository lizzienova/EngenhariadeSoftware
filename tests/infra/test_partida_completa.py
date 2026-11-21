"""Uma partida inteira contra um robô, só pelas rotas HTTP.

Confere que as peças encaixam do começo ao fim com as regras da casa
(acúmulo de +2/+4, janela do 9): criar perfil, criar sala, adicionar robô,
iniciar, jogar ou comprar até alguém vencer, e ver a tela de resultado.
"""

import pytest

from app import create_app
from domain.carta import Cor
from domain.partida import StatusPartida
from tests.fakes import EmbaralhadorQueNaoEmbaralha, RelogioFixo, SorteadorFixo

LIMITE_DE_ACOES = 600


@pytest.fixture
def cliente(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "completa.db"),
            "EMBARALHADOR": EmbaralhadorQueNaoEmbaralha(),
            "RELOGIO": RelogioFixo(),
            "SORTEADOR": SorteadorFixo(),
        }
    )
    return app.test_client()


def _minha_acao(cliente, partida, eu):
    """Faz uma ação válida do jogador humano na partida."""
    if partida.janela_nove_aberta:
        cliente.post("/partidas/1/bater")
        return
    jogaveis = partida.cartas_jogaveis(eu)
    if not jogaveis:
        cliente.post("/partidas/1/comprar")
        return
    mao = partida.participante(eu).mao
    carta = next(c for c in mao if c.id in jogaveis)
    if len(mao) == 2:
        cliente.post("/partidas/1/duno")
    dados = {"carta_id": carta.id}
    if carta.eh_curinga:
        dados["cor"] = Cor.AZUL.value
    cliente.post("/partidas/1/jogar", data=dados)


def test_partida_contra_robo_vai_ate_o_resultado(cliente):
    cliente.post("/perfil", data={"apelido": "bia_cartas"})
    cliente.post("/partidas", data={"nome": "Completa"})
    cliente.post("/partidas/1/robos")
    cliente.post("/partidas/1/iniciar")
    obter = cliente.application.extensions["duno"].obter_partida
    eu = obter.executar(1).participantes[0].jogador_id

    for _ in range(LIMITE_DE_ACOES):
        cliente.get("/partidas/1")  # a vez dos robôs roda ao abrir a mesa
        partida = obter.executar(1)
        if partida.status is StatusPartida.FINALIZADA:
            break
        if partida.janela_nove_aberta or partida.eh_vez_de(eu):
            _minha_acao(cliente, partida, eu)

    partida = obter.executar(1)
    assert partida.status is StatusPartida.FINALIZADA
    assert partida.regras.acumula_compra
    html = cliente.get("/partidas/1").get_data(as_text=True)
    vencedor = partida.participante(partida.vencedor_id).apelido
    assert vencedor in html
