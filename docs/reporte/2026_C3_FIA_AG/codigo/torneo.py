def torneo_binario(
    rng: np.random.Generator, rangos: np.ndarray, apinamiento: np.ndarray, n: int
) -> np.ndarray:
    """Gana el de menor rango; si empatan, el de mayor distancia de apiñamiento."""
    a = rng.integers(0, len(rangos), size=n)
    b = rng.integers(0, len(rangos), size=n)
    empate = rangos[a] == rangos[b]
    gana_a = (rangos[a] < rangos[b]) | (empate & (apinamiento[a] >= apinamiento[b]))
    return np.where(gana_a, a, b)
