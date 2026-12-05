def factor_pendiente(elevacion: np.ndarray, tam_celda_m: float, a: float) -> np.ndarray:
    """``p_s = exp(a * theta)`` por dirección y celda de origen; theta en grados, positivo cuesta arriba."""
    filas, cols = elevacion.shape
    elev = elevacion.astype(np.float64)
    relleno = np.pad(elev, 1, mode="edge")
    factores = np.empty((8, filas, cols))
    for d in range(8):
        vecina = relleno[1 + D_FILA[d] : 1 + D_FILA[d] + filas, 1 + D_COL[d] : 1 + D_COL[d] + cols]
        distancia = tam_celda_m * (np.sqrt(2.0) if d % 2 else 1.0)
        factores[d] = np.exp(a * np.degrees(np.arctan((vecina - elev) / distancia)))
    return factores


def factor_viento(velocidad: np.ndarray, azimut: np.ndarray, c1: float, c2: float) -> np.ndarray:
    """``p_w = exp(V (c1 + c2 (cos theta - 1)))`` por escenario y dirección de avance."""
    theta = np.radians(AZIMUT_VECINO[None, :] - np.asarray(azimut, dtype=float)[:, None])
    v = np.asarray(velocidad, dtype=float)[:, None]
    return np.exp(v * (c1 + c2 * (np.cos(theta) - 1.0)))
