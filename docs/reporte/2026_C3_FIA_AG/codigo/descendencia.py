def _descendencia(
    self, poblacion: np.ndarray, rangos: np.ndarray, apinamiento: np.ndarray
) -> np.ndarray:
    c, rng = self.config, self.rng
    n = len(poblacion)
    padres = poblacion[torneo_binario(rng, rangos, apinamiento, n)]
    a, b = padres[: n // 2], padres[n // 2 :]
    hijo_a, hijo_b = intercambio_de_bloques(rng, a, b, self.tam_bloque, c.p_intercambio_brecha)
    hijo_a, hijo_b = cruza_sbx(rng, hijo_a, hijo_b, c.eta_cruza)
    se_cruza = rng.random((n // 2, 1)) < c.p_cruza
    hijos = np.vstack([np.where(se_cruza, hijo_a, a), np.where(se_cruza, hijo_b, b)])
    hijos = mutacion_polinomial(rng, hijos, self.amplitud, self.p_mutacion, c.eta_mutacion)
    return self.reparar(self._a_rango(hijos))
