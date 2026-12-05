def intercambio_de_bloques(
    rng: np.random.Generator, a: np.ndarray, b: np.ndarray, tam_bloque: int, p: float
) -> tuple[np.ndarray, np.ndarray]:
    """Cruza uniforme por bloques: cada bloque completo se intercambia con probabilidad ``p``."""
    n, genes = a.shape
    cambiar = np.repeat(rng.random((n, genes // tam_bloque)) < p, tam_bloque, axis=1)
    return np.where(cambiar, b, a), np.where(cambiar, a, b)


def cruza_sbx(
    rng: np.random.Generator, a: np.ndarray, b: np.ndarray, eta: float
) -> tuple[np.ndarray, np.ndarray]:
    """Cruza binaria simulada; cada gen se cruza con probabilidad 0.5."""
    u = rng.random(a.shape)
    exponente = 1 / (eta + 1)
    beta = np.where(u <= 0.5, (2 * u) ** exponente, (1 / (2 * (1 - u))) ** exponente)
    beta = np.where(rng.random(a.shape) < 0.5, beta, 1.0)
    hijo_a = 0.5 * ((1 + beta) * a + (1 - beta) * b)
    hijo_b = 0.5 * ((1 - beta) * a + (1 + beta) * b)
    return hijo_a, hijo_b
