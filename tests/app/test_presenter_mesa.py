"""H05 e DoD (segurança): cada jogador vê só as próprias cartas."""

from dataclasses import fields

from app.presenters.mesa import OponenteVM, apresentar_mesa
from domain.carta import Cor, TipoCarta
from domain.regras import RegrasDaCasa
from tests.fabricas import acao, num, partida_em_andamento


def test_mesa_mostra_minha_mao_e_so_a_quantidade_dos_adversarios():
    minhas = [num(Cor.AZUL, 1), num(Cor.VERDE, 2)]
    da_bia = [num(Cor.AZUL, 3), num(Cor.AZUL, 4), num(Cor.AZUL, 6)]
    do_leo = [num(Cor.VERDE, 7)]
    partida = partida_em_andamento(
        [minhas, da_bia, do_leo], num(Cor.AZUL, 5), vez=1
    )

    mesa = apresentar_mesa(partida, jogador_id=1)

    assert [c.id for c in mesa.mao] == [c.id for c in minhas]
    assert [(o.apelido, o.cartas) for o in mesa.oponentes] == [
        ("jogador2", 3),
        ("jogador3", 1),
    ]
    assert mesa.vez_de == "jogador2"
    assert mesa.oponentes[0].destaque


def test_modelo_do_adversario_nao_tem_campo_de_cartas_da_mao():
    tipos = {campo.name: campo.type for campo in fields(OponenteVM)}
    assert tipos["cartas"] in (int, "int")
    assert not any("mao" in nome for nome in tipos)


def test_mesa_mostra_a_compra_acumulada_e_o_botao_com_o_total():
    resposta = acao(TipoCarta.MAIS_DOIS, Cor.VERDE)
    partida = partida_em_andamento(
        [[num(Cor.AZUL, 1)], [resposta, num(Cor.VERDE, 7)]],
        acao(TipoCarta.MAIS_DOIS, Cor.AZUL),
        vez=1,
    )
    partida.regras = RegrasDaCasa()
    partida.compra_acumulada = 4
    partida.quem_passou_compra = 0

    minha = apresentar_mesa(partida, jogador_id=2)
    assert minha.texto_comprar == "Comprar 4 cartas"
    assert "Compra acumulada: +4" in minha.mensagem
    assert [c.id for c in minha.mao if c.jogavel] == [resposta.id]

    do_outro = apresentar_mesa(partida, jogador_id=1)
    assert "Aguardando jogador2 responder ou comprar" in do_outro.mensagem


def test_mesa_na_janela_do_nove_pede_para_bater():
    partida = partida_em_andamento(
        [[num(Cor.AZUL, 1)], [num(Cor.VERDE, 7)]], num(Cor.AZUL, 9), vez=1
    )
    partida.regras = RegrasDaCasa()
    partida.janela_nove_aberta = True
    partida.bateram = [2]

    minha = apresentar_mesa(partida, jogador_id=1)
    assert minha.janela_nove_aberta and not minha.ja_bati
    assert minha.segundos_para_bater == 5
    assert "Bata na mesa" in minha.mensagem
    assert not any(c.jogavel for c in minha.mao)

    do_outro = apresentar_mesa(partida, jogador_id=2)
    assert do_outro.ja_bati
    assert "já bateu" in do_outro.mensagem


def test_mesa_marca_as_cartas_que_podem_cortar():
    identica = num(Cor.AZUL, 5)
    partida = partida_em_andamento(
        [[num(Cor.VERDE, 1)], [identica, num(Cor.VERDE, 2)]],
        num(Cor.AZUL, 5),
    )
    partida.regras = RegrasDaCasa()

    mesa = apresentar_mesa(partida, jogador_id=2)

    assert mesa.pode_cortar
    assert [c.id for c in mesa.mao if c.cortavel] == [identica.id]


def test_carta_de_mesmo_valor_pode_acompanhar_a_jogavel():
    azul, verde, outra = num(Cor.AZUL, 7), num(Cor.VERDE, 7), num(Cor.VERDE, 3)
    partida = partida_em_andamento(
        [[azul, verde, outra], [num(Cor.AMARELO, 1)]], num(Cor.AZUL, 2)
    )
    partida.regras = RegrasDaCasa()

    mesa = apresentar_mesa(partida, jogador_id=1)

    por_id = {c.id: c for c in mesa.mao}
    assert por_id[azul.id].jogavel
    assert por_id[verde.id].combinavel and not por_id[verde.id].jogavel
    assert not por_id[outra.id].combinavel
    assert mesa.descarte_multiplo


def test_adversario_devendo_duno_pode_ser_denunciado():
    partida = partida_em_andamento(
        [[num(Cor.AZUL, 1), num(Cor.AZUL, 2)], [num(Cor.VERDE, 7)]],
        num(Cor.AZUL, 5),
    )
    partida.regras = RegrasDaCasa()
    mesa = apresentar_mesa(partida, jogador_id=1)
    assert mesa.oponentes[0].pode_denunciar
    assert mesa.oponentes[0].jogador_id == 2
