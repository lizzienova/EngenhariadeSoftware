"""H05 e DoD (segurança): cada jogador vê só as próprias cartas."""

from dataclasses import fields

from app.presenters.mesa import OponenteVM, apresentar_mesa
from domain.carta import Cor
from tests.fabricas import num, partida_em_andamento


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
