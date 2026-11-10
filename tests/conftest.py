import pytest

from tests.fakes import (
    EmbaralhadorQueNaoEmbaralha,
    GeradorCodigoFixo,
    RepositorioJogadoresEmMemoria,
    RepositorioPartidasEmMemoria,
)


@pytest.fixture
def jogadores():
    return RepositorioJogadoresEmMemoria()


@pytest.fixture
def partidas():
    return RepositorioPartidasEmMemoria()


@pytest.fixture
def embaralhador():
    return EmbaralhadorQueNaoEmbaralha()


@pytest.fixture
def gerador_codigo():
    return GeradorCodigoFixo("K7Q2", "M2XD", "Z9FA", "P4TT")
