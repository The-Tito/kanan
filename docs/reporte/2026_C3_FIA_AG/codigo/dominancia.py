def matriz_dominancia(objetivos: np.ndarray, violacion: np.ndarray | None = None) -> np.ndarray:
    """``d[i, j]`` es verdadero si ``i`` domina a ``j`` (dominancia restringida de Deb)."""
    menor_o_igual = (objetivos[:, None, :] <= objetivos[None, :, :]).all(axis=2)
    menor = (objetivos[:, None, :] < objetivos[None, :, :]).any(axis=2)
    domina = menor_o_igual & menor
    if violacion is None:
        return domina
    factible = violacion <= 0
    ambos = factible[:, None] & factible[None, :]
    solo_i = factible[:, None] & ~factible[None, :]
    ninguno = ~factible[:, None] & ~factible[None, :]
    menos_exceso = violacion[:, None] < violacion[None, :]
    return (ambos & domina) | solo_i | (ninguno & menos_exceso)


def ordenamiento_no_dominado(
    objetivos: np.ndarray, violacion: np.ndarray | None = None
) -> np.ndarray:
    """Rango de Pareto de cada individuo; 0 es el frente no dominado."""
    domina = matriz_dominancia(objetivos, violacion)
    dominadores = domina.sum(axis=0)
    rangos = np.full(len(objetivos), -1)
    rango = 0
    actual = np.flatnonzero(dominadores == 0)
    while actual.size:
        rangos[actual] = rango
        dominadores[actual] = -1
        dominadores -= domina[actual].sum(axis=0)
        actual = np.flatnonzero(dominadores == 0)
        rango += 1
    return rangos
