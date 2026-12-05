@njit(cache=True)
def _propagar(p_celda, p_pendiente, combustible, fila0, col0, p_viento, semilla, duracion, t_ign,
              frente):
    """Simula un incendio. Llena ``t_ign`` con el paso de ignición (-1 si no ardió).

    Solo recorre el frente activo: las celdas que se encendieron en el paso anterior.
    Devuelve el número de celdas quemadas.
    """
    filas, cols = t_ign.shape
    t_ign[:, :] = -1
    # La ignición ocurre aunque haya una brecha encima: tapar el punto de inicio no cuenta.
    t_ign[fila0, col0] = 0
    frente[0, 0] = fila0 * cols + col0
    n = 1
    quemadas = 1
    actual = 0
    t = 0
    while n > 0 and t < duracion:
        t += 1
        m = 0
        for i in range(n):
            origen = frente[actual, i]
            f = origen // cols
            c = origen % cols
            for d in range(8):
                nf = f + D_FILA[d]
                nc = c + D_COL[d]
                if nf < 0 or nf >= filas or nc < 0 or nc >= cols:
                    continue
                if t_ign[nf, nc] != -1 or not combustible[nf, nc]:
                    continue
                p = p_celda[nf, nc] * p_viento[d] * p_pendiente[d, f, c]
                if p >= 1.0 or _uniforme(semilla, np.uint64(origen * 8 + d)) < p:
                    t_ign[nf, nc] = t
                    frente[1 - actual, m] = nf * cols + nc
                    m += 1
        actual = 1 - actual
        n = m
        quemadas += m
    return quemadas
