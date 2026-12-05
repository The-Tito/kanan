@njit(cache=True)
def _trazar(brechas, factor, lon_min, lon_max, construible, costo_m, impacto_m, tam, mascara):
    """Dibuja las brechas en ``mascara`` y devuelve (costo, impacto).

    Las longitudes se multiplican por ``factor`` y se acotan a [lon_min, lon_max]. Se avanza
    por el segmento en pasos de un cuarto de celda: cada paso sobre terreno construible suma
    su tramo al costo; los tramos fuera del mapa, sobre agua o sobre poblados se omiten.
    Cuando el trazo cambia de fila y columna a la vez se marca la celda de la esquina, para
    que la brecha sea 4-conexa y el fuego no la cruce en diagonal.
    """
    filas, cols = mascara.shape
    paso = tam / MUESTRAS_POR_CELDA
    costo = 0.0
    impacto = 0.0
    for k in range(brechas.shape[0]):
        longitud = min(max(brechas[k, LONGITUD] * factor, lon_min), lon_max)
        angulo = np.radians(brechas[k, ANGULO])
        dx = np.cos(angulo)
        dy = np.sin(angulo)
        n = int(np.ceil(longitud / paso))
        ds = longitud / n
        f_prev = -1
        c_prev = -1
        prev_ok = False
        for i in range(n):
            s = (i + 0.5) * ds
            c = int(np.floor((brechas[k, X] + dx * s) / tam))
            f = int(np.floor((brechas[k, Y] + dy * s) / tam))
            ok = 0 <= f < filas and 0 <= c < cols and construible[f, c]
            if ok:
                costo += ds * costo_m[f, c]
                impacto += ds * impacto_m[f, c]
                mascara[f, c] = True
                if prev_ok and f != f_prev and c != c_prev:
                    if construible[f_prev, c]:
                        mascara[f_prev, c] = True
                    elif construible[f, c_prev]:
                        mascara[f, c_prev] = True
            f_prev = f
            c_prev = c
            prev_ok = ok
    return costo, impacto
