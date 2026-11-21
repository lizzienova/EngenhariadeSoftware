import pytest

from tests.fakes import (
    EmbaralhadorQueNaoEmbaralha,
    GeradorCodigoFixo,
    RelogioFixo,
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
    return GeradorCodigoFixo("K7Q2MX", "M2XDP4", "Z9FAB3", "P4TTH8")


@pytest.fixture
def relogio():
    return RelogioFixo()
