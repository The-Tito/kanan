def limites(self) -> tuple[np.ndarray, np.ndarray]:
    """Rango de cada gen del cromosoma."""
    c = self.config
    inferior = np.tile([0.0, 0.0, 0.0, c.longitud_min_m], c.k)
    superior = np.tile([self.mapa.ancho_m, self.mapa.alto_m, 360.0, c.longitud_max_m], c.k)
    return inferior, superior
