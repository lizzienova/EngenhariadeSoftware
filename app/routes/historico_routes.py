"""Tela 7 — Histórico e ranking."""

from flask import Blueprint, render_template, request

from app.routes._apoio import casos, jogador_id, login_obrigatorio

bp = Blueprint("historico", __name__, url_prefix="/historico")


@bp.get("")
@login_obrigatorio
def index():
    filtro = request.args.get("filtro", "todas")
    historico = casos().consultar_historico.executar(jogador_id(), filtro)
    return render_template(
        "historico.html", historico=historico, filtro=filtro
    )
