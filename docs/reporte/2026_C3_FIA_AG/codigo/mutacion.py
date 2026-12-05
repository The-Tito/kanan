def mutacion_polinomial(
    rng: np.random.Generator, x: np.ndarray, amplitud: np.ndarray, p: float, eta: float
) -> np.ndarray:
    """Desplaza cada gen con probabilidad ``p`` una fracción de su rango."""
    u = rng.random(x.shape)
    exponente = 1 / (eta + 1)
    delta = np.where(u < 0.5, (2 * u) ** exponente - 1, 1 - (2 * (1 - u)) ** exponente)
    return np.where(rng.random(x.shape) < p, x + delta * amplitud, x)
