def distancia_apinamiento(objetivos: np.ndarray, rangos: np.ndarray) -> np.ndarray:
    """Distancia de apiñamiento dentro de cada frente; los extremos reciben infinito."""
    distancia = np.zeros(len(objetivos))
    for rango in np.unique(rangos):
        indices = np.flatnonzero(rangos == rango)
        if indices.size <= 2:
            distancia[indices] = np.inf
            continue
        frente = objetivos[indices]
        for m in range(objetivos.shape[1]):
            orden = np.argsort(frente[:, m], kind="stable")
            valores = frente[orden, m]
            amplitud = valores[-1] - valores[0]
            distancia[indices[orden[[0, -1]]]] = np.inf
            if amplitud > 0:
                distancia[indices[orden[1:-1]]] += (valores[2:] - valores[:-2]) / amplitud
    return distancia
