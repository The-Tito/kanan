def ejecutar(
    self,
    evaluar: Evaluar,
    al_avanzar: Callable[[int, int], None] | None = None,
) -> ResultadoAG:
    c = self.config
    n = c.poblacion
    poblacion = self.poblacion_inicial()
    objetivos, violacion = evaluar(poblacion)
    rangos = ordenamiento_no_dominado(objetivos, violacion)
    apin = distancia_apinamiento(objetivos, rangos)
    hist_obj, hist_viol, hist_rangos = [objetivos], [violacion], [rangos]
    antes_obj, antes_viol = [], []

    for generacion in range(1, c.generaciones + 1):
        hijos = self._descendencia(poblacion, rangos, apin)
        obj_hijos, viol_hijos = evaluar(hijos)

        # Elitismo: padres e hijos compiten juntos y sobreviven los mejores frentes.
        todos = np.vstack([poblacion, hijos])
        obj_todos = np.vstack([objetivos, obj_hijos])
        viol_todos = np.concatenate([violacion, viol_hijos])
        antes_obj.append(obj_todos)
        antes_viol.append(viol_todos)
        rangos_todos = ordenamiento_no_dominado(obj_todos, viol_todos)
        apin_todos = distancia_apinamiento(obj_todos, rangos_todos)
        sobreviven = np.lexsort((-apin_todos, rangos_todos))[:n]

        poblacion = todos[sobreviven]
        objetivos, violacion = obj_todos[sobreviven], viol_todos[sobreviven]
        rangos = ordenamiento_no_dominado(objetivos, violacion)
        apin = distancia_apinamiento(objetivos, rangos)
        hist_obj.append(objetivos)
        hist_viol.append(violacion)
        hist_rangos.append(rangos)
        if al_avanzar:
            al_avanzar(generacion, c.generaciones)

    historial = Historial(
        np.array(hist_obj), np.array(hist_viol), np.array(hist_rangos),
        np.array(antes_obj), np.array(antes_viol),
    )  # fmt: skip
    return ResultadoAG(
        poblacion, objetivos, violacion, rangos, historial, n * (c.generaciones + 1)
    )
