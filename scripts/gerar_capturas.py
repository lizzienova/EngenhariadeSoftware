"""Gera as imagens do projeto de telas em ``docs/telas/``.

Monta um banco temporário com dados de exemplo, renderiza cada tela
pela própria aplicação e fotografa o HTML com o Edge/Chrome headless.

Uso:  python scripts/gerar_capturas.py
"""

import os
import random
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from app import create_app  # noqa: E402
from domain.baralho import criar_baralho  # noqa: E402
from domain.carta import Cor, TipoCarta  # noqa: E402
from domain.partida import Lance, StatusPartida  # noqa: E402
from infra.db.database import BancoDeDados  # noqa: E402
from infra.repositories.repositorio_partidas_sqlite import (  # noqa: E402
    RepositorioPartidasSQLite,
)
from infra.servicos import (  # noqa: E402
    ALFABETO_CODIGO,
    EmbaralhadorAleatorio,
    SorteadorAleatorio,
)
from use_cases.portas import GeradorCodigo  # noqa: E402

SAIDA = RAIZ / "docs" / "telas"
NAVEGADORES = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
)


class CodigosPrevisiveis(GeradorCodigo):
    """Os primeiros códigos são fixos (os do projeto de telas); os
    demais saem de um sorteio com semente, para as imagens não mudarem
    a cada execução."""

    def __init__(self):
        self._fixos = iter(
            ["K7Q2MX", "M2XDP4", "Z9FAB3", "P4TTH8", "B6RWK2", "H3NCV7"]
        )
        self._sorteio = random.Random(7)

    def gerar(self):
        fixo = next(self._fixos, None)
        if fixo:
            return fixo
        return "".join(
            self._sorteio.choice(ALFABETO_CODIGO) for _ in range(6)
        )


def _baralho_com(*especificacoes):
    """Separa do baralho as cartas pedidas; devolve (pedidas, resto)."""
    resto = criar_baralho()
    pedidas = []
    for tipo, cor, numero in especificacoes:
        carta = next(
            c
            for c in resto
            if c.tipo is tipo and c.cor is cor and c.numero == numero
        )
        resto.remove(carta)
        pedidas.append(carta)
    random.Random(3).shuffle(resto)
    return pedidas, resto


def popular(app, caminho_banco):
    casos = app.extensions["duno"]
    repo = RepositorioPartidasSQLite(BancoDeDados(caminho_banco))
    nomes = ["bia_cartas", "ana", "joao_p", "carol", "leo_dev", "marina"]
    j = {
        n: casos.criar_perfil.executar(n, avatar=i)
        for i, n in enumerate(nomes)
    }

    def sala(anfitriao, nome, maximo, *convidados, privada=False):
        partida = casos.criar_partida.executar(
            j[anfitriao].id, nome, maximo, privada
        )
        for convidado in convidados:
            casos.entrar_na_partida.executar(
                j[convidado].id, partida_id=partida.id
            )
        return partida

    # Tela 3 — sala de espera de bia
    sala_bia = sala("bia_cartas", "Duno da turma", 4, "ana", "leo_dev")

    # Tela 2 — salas abertas de outras pessoas
    sala("ana", "Sala da Ana", 4, "carol", "marina")
    sala("joao_p", "Intervalo das 10h", 6)
    sala("carol", "Revanche ES", 3, "marina")
    sala("leo_dev", "Duno rápido", 5, "joao_p", "marina", "ana")
    sala("marina", "Grupo 3", 4)

    # Tela 7 — partidas antigas já finalizadas
    agora = datetime(2026, 11, 10, 10, 14)
    antigas = [
        ("Revanche ES", ["bia_cartas", "carol", "ana"], "bia_cartas", 3),
        ("Revanche ES", ["carol", "bia_cartas", "ana"], "carol", 3),
        (
            "Intervalo das 10h",
            ["joao_p", "bia_cartas", "leo_dev", "marina", "ana"],
            "bia_cartas",
            5,
        ),
        ("Grupo 3", ["marina", "bia_cartas", "leo_dev", "ana"], "marina", 7),
        ("Sala da Ana", ["ana", "bia_cartas"], "ana", 10),
        ("Duno rápido", ["leo_dev", "carol", "ana"], "leo_dev", 4),
        ("Duno rápido", ["leo_dev", "marina", "joao_p"], "leo_dev", 6),
    ]
    for indice, (nome, membros, vencedor, dias) in enumerate(antigas):
        partida = sala(membros[0], nome, 6, *membros[1:])
        casos.iniciar_partida.executar(j[membros[0]].id, partida.id)
        partida = repo.buscar_por_id(partida.id)
        for posicao, p in enumerate(partida.participantes):
            if p.apelido == vencedor:
                p.mao = []
            else:
                p.mao = p.mao[: 2 + posicao]
        partida.status = StatusPartida.FINALIZADA
        partida.vencedor_id = j[vencedor].id
        partida.finalizada_em = agora - timedelta(days=dias, hours=indice)
        partida.iniciada_em = partida.finalizada_em - timedelta(
            minutes=9 + 2 * indice
        )
        repo.salvar(partida)

    # Tela 6 — a partida que acabou agora
    fim = sala("bia_cartas", "Duno da turma", 4, "leo_dev", "ana", "carol")
    casos.iniciar_partida.executar(j["bia_cartas"].id, fim.id)
    fim = repo.buscar_por_id(fim.id)
    sobras = {"bia_cartas": 2, "leo_dev": 0, "ana": 3, "carol": 6}
    for p in fim.participantes:
        p.mao = p.mao[: sobras[p.apelido]]
    fim.status = StatusPartida.FINALIZADA
    fim.vencedor_id = j["leo_dev"].id
    fim.turno = 19
    fim.finalizada_em = agora
    fim.iniciada_em = agora - timedelta(minutes=18)
    repo.salvar(fim)

    # Telas 4 e 5 — mesa em andamento, na vez de bia
    mesa = sala("bia_cartas", "Final da turma", 4, "ana", "leo_dev", "carol")
    casos.iniciar_partida.executar(j["bia_cartas"].id, mesa.id)
    mesa = repo.buscar_por_id(mesa.id)
    n, a = TipoCarta.NUMERO, None
    pedidas, resto = _baralho_com(
        (n, Cor.AZUL, 3),
        (n, Cor.VERMELHO, 5),
        (TipoCarta.MAIS_DOIS, Cor.AMARELO, a),
        (n, Cor.VERDE, 8),
        (TipoCarta.INVERTER, Cor.AZUL, a),
        (TipoCarta.CURINGA, a, a),
        (n, Cor.VERMELHO, 1),
        (n, Cor.AMARELO, 4),
        (n, Cor.AZUL, 9),
        (n, Cor.AZUL, 5),
    )
    mao_bia, (embaixo1, embaixo2, topo) = pedidas[:7], pedidas[7:]
    bia, ana, leo, carol = mesa.participantes
    bia.mao = mao_bia
    ana.mao, resto = resto[:4], resto[4:]
    leo.mao, resto = resto[:1], resto[1:]
    leo.avisou_duno = True
    carol.mao, resto = resto[:6], resto[6:]
    mesa.descarte = [embaixo1, embaixo2, topo]
    mesa.cor_atual = Cor.AZUL
    mesa.monte = resto[:61]
    mesa.vez = 0
    mesa.turno = 14
    mesa.lances = [
        Lance(1, "Partida iniciada. Primeira carta: Amarelo 4."),
        Lance(10, "bia_cartas comprou 1 carta"),
        Lance(11, "ana jogou Curinga → Azul"),
        Lance(12, "leo_dev avisou Duno!"),
        Lance(12, "leo_dev jogou Azul 9"),
        Lance(13, "carol jogou Azul 5"),
    ]
    repo.salvar(mesa)
    curinga_id = next(c.id for c in mao_bia if c.eh_curinga)

    return {
        "sala": f"/partidas/{sala_bia.id}",
        "fim": f"/partidas/{fim.id}",
        "mesa": f"/partidas/{mesa.id}",
        "cor": f"/partidas/{mesa.id}/escolher-cor?carta={curinga_id}",
    }


TELAS = [
    # (arquivo, caminho, altura, precisa de login)
    ("01-entrar.png", "/", 800, False),
    ("02-partidas.png", "/partidas", 1040, True),
    ("03-sala-de-espera.png", "sala", 860, True),
    ("04-mesa-de-jogo.png", "mesa", 900, True),
    ("05-escolher-cor.png", "cor", 760, True),
    ("06-fim-da-partida.png", "fim", 860, True),
    ("07-historico.png", "/historico", 980, True),
]


def _navegador():
    for caminho in NAVEGADORES:
        if os.path.exists(caminho):
            return caminho
    raise SystemExit("Edge ou Chrome não encontrado para gerar as imagens.")


def fotografar(navegador, html: Path, png: Path, altura: int, perfil: str):
    """Um perfil novo por foto: assim o navegador não reaproveita um
    processo já aberto e só termina depois de salvar a imagem."""
    if png.exists():
        png.unlink()
    subprocess.run(
        [
            navegador,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            "--force-device-scale-factor=1",
            f"--user-data-dir={perfil}",
            "--virtual-time-budget=4000",
            f"--window-size=1280,{altura}",
            f"--screenshot={png}",
            html.as_uri(),
        ],
        check=True,
        capture_output=True,
        timeout=120,
    )
    limite = time.monotonic() + 30
    while not png.exists() and time.monotonic() < limite:
        time.sleep(0.5)
    if not png.exists():
        raise SystemExit(f"O navegador não gerou {png.name}.")


def main():
    navegador = _navegador()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        banco = str(tmp / "capturas.db")
        app = create_app(
            {
                "DATABASE": banco,
                "EMBARALHADOR": EmbaralhadorAleatorio(random.Random(42)),
                "GERADOR_CODIGO": CodigosPrevisiveis(),
                # Sorteio com semente fixa: as imagens não mudam a cada
                # execução.
                "SORTEADOR": SorteadorAleatorio(random.Random(0)),
            }
        )
        rotas = popular(app, banco)
        css = (RAIZ / "app" / "static" / "css" / "duno.css").as_uri()

        anonimo = app.test_client()
        logado = app.test_client()
        # O apelido não é único (H01): entra como o perfil já criado em
        # popular(), gravando a sessão em vez de criar um perfil novo.
        with logado.session_transaction() as sessao:
            sessao.update(jogador_id=1, apelido="bia_cartas", avatar=0)

        SAIDA.mkdir(parents=True, exist_ok=True)
        for arquivo, caminho, altura, login in TELAS:
            cliente = logado if login else anonimo
            resposta = cliente.get(rotas.get(caminho, caminho))
            html = resposta.get_data(as_text=True)
            html = html.replace("/static/css/duno.css", css)
            html = html.replace('http-equiv="refresh"', 'data-x="sem-refresh"')
            pagina = tmp / arquivo.replace(".png", ".html")
            pagina.write_text(html, encoding="utf-8")
            perfil = str(tmp / f"perfil-{arquivo[:2]}")
            fotografar(navegador, pagina, SAIDA / arquivo, altura, perfil)
            print(f"ok  docs/telas/{arquivo}")


if __name__ == "__main__":
    main()
