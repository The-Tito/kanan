@njit(cache=True)
def _factor_dentro_de_presupuesto(brechas, f_max, presupuesto, lon_min, lon_max, construible,
                                  costo_m, impacto_m, tam, mascara):
    """Mayor factor de escala en [0, f_max] cuyo costo no excede el presupuesto."""
    mascara[:, :] = False
    costo, _ = _trazar(brechas, f_max, lon_min, lon_max, construible, costo_m, impacto_m, tam,
                       mascara)
    if costo <= presupuesto:
        return f_max
    bajo = 0.0
    alto = f_max
    for _ in range(ITERACIONES_AJUSTE):
        medio = 0.5 * (bajo + alto)
        mascara[:, :] = False
        costo, _ = _trazar(brechas, medio, lon_min, lon_max, construible, costo_m, impacto_m,
                           tam, mascara)
        if costo <= presupuesto:
            bajo = medio
        else:
            alto = medio
    return bajo
