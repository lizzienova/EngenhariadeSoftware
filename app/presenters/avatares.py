CORES_AVATAR = (
    "#2F6FDB",
    "#C8372F",
    "#168152",
    "#7A4FC9",
    "#B45309",
    "#0E7490",
)


def cor_do_avatar(jogador_id: int) -> str:
    return CORES_AVATAR[jogador_id % len(CORES_AVATAR)]
