def poblacion_inicial(self) -> np.ndarray:
    forma = (self.config.poblacion, self.n_genes)
    return self.reparar(self.rng.uniform(self.inferior, self.superior, size=forma))


def _a_rango(self, x: np.ndarray) -> np.ndarray:
    circular = self.inferior + np.mod(x - self.inferior, self.amplitud)
    return np.where(self.periodicos, circular, np.clip(x, self.inferior, self.superior))
