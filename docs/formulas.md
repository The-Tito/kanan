# Fórmulas de Kanan

Todas las fórmulas que usa el sistema, en el orden en que se aplican, con el archivo donde
viven y los valores por omisión de `configs/default.yaml`. Es una referencia: el porqué de cada
decisión está en [`decisiones`](decisiones/README.md) y la explicación paso a paso en la
[guía de estudio](guia-de-estudio.md).

Convenciones:

- La cuadrícula tiene `filas × columnas` celdas de lado `Δ` metros (80 × 80 de 100 m). La fila 0
  es el norte; en metros, `x` crece al este y `y` al sur.
- `A_c = Δ² / 10 000` es el área de una celda en hectáreas (1 ha con Δ = 100 m).
- Los ángulos de las brechas se miden desde el este en sentido horario (0° = este, 90° = sur).
  Los azimuts del viento y de los vecinos se miden desde el norte en sentido horario.

## 1. Problema de optimización

Cada plan `x` es un cromosoma de `4K` números reales (K = 8 brechas, 32 genes):

```
x = (x₁, y₁, α₁, L₁,  x₂, y₂, α₂, L₂,  …,  x_K, y_K, α_K, L_K)

0 ≤ x_k ≤ ancho,   0 ≤ y_k ≤ alto,   0 ≤ α_k < 360°,   L_min ≤ L_k ≤ L_max
```

Kanan resuelve el problema multiobjetivo con restricción:

```
minimizar  F(x) = ( área_quemada(x), valor_afectado(x), costo(x), impacto_ecológico(x) )
sujeto a   costo(x) ≤ P
```

| Símbolo | Significado | Valor por omisión |
| --- | --- | --- |
| K | Brechas por plan | 8 |
| L_min, L_max | Longitud mínima y máxima de una brecha | 300 m, 2 500 m |
| P | Presupuesto | 350 000 pesos |
| w | Ancho de una brecha | 10 m |

No hay una sola solución: NSGA-II entrega el frente de Pareto, los planes que ningún otro
mejora en los cuatro objetivos a la vez.

## 2. Propagación del fuego

Autómata celular de Alexandridis et al. (2008). Archivo: `src/kanan/simulacion/automata.py`.

En cada paso, una celda en llamas `o` intenta encender a cada vecina `v` de su vecindad de Moore
(8 direcciones) y después queda quemada. La probabilidad de encender a la vecina es:

```
p_burn(o → v) = p_h · (1 + p_veg(v)) · (1 + p_den(v)) · p_w · p_s
```

La vecina se enciende si tiene combustible, no ha ardido y `u < p_burn`, con `u` uniforme en
[0, 1). Si `p_burn ≥ 1` se enciende siempre. La simulación termina cuando no queda frente activo
o tras `T_max` pasos.

**Efecto del viento.** `V` es la velocidad (m/s) y `θ_w` el ángulo entre la dirección en que
avanza el fuego (azimut del vecino: 0°, 45°, …, 315°) y la dirección hacia donde sopla el viento:

```
p_w = exp( V · (c₁ + c₂ · (cos θ_w − 1)) )
```

A favor del viento `cos θ_w = 1` y `p_w = exp(c₁V) > 1`; en contra `cos θ_w = −1` y
`p_w = exp(V(c₁ − 2c₂)) < 1`.

**Efecto de la pendiente.** `h` es la elevación y `d` la distancia entre centros (`Δ` en los
lados, `Δ√2` en las diagonales):

```
θ_s = arctan( (h(v) − h(o)) / d )      en grados; positivo cuesta arriba
p_s = exp( a · θ_s )
```

| Parámetro | Significado | Valor |
| --- | --- | --- |
| p_h | Probabilidad base de propagación | 0.58 |
| c₁, c₂ | Coeficientes del viento | 0.045, 0.131 |
| a | Coeficiente de la pendiente | 0.078 |
| T_max | Pasos máximos de simulación | 45 |

**Catálogo** (`src/kanan/dominio/catalogos.py`). `p_veg` y `p_den` de agricultura, matorral,
pino y de las tres densidades vienen de Alexandridis; los demás son supuestos declarados en el
archivo.

| Vegetación | Combustible | p_veg | Valor ecológico (0 a 1) | Costo de desmonte (pesos/m) |
| --- | --- | ---: | ---: | ---: |
| Agua | no | 0.0 | 0.00 | 0 |
| Pastizal | sí | −0.1 | 0.15 | 14 |
| Agricultura | sí | −0.3 | 0.05 | 10 |
| Selva baja caducifolia | sí | 0.0 | 0.60 | 30 |
| Bosque de pino-encino | sí | 0.4 | 0.80 | 42 |
| Bosque mesófilo | sí | 0.1 | 1.00 | 55 |
| Poblado | sí | −0.4 | 0.00 | 0 (no se construye) |

| Densidad | p_den | Factor de costo | Factor ecológico |
| --- | ---: | ---: | ---: |
| Rala | −0.4 | 0.8 | 0.7 |
| Normal | 0.0 | 1.0 | 1.0 |
| Densa | 0.3 | 1.3 | 1.2 |

## 3. Escenarios de incendio

Archivos: `src/kanan/dominio/capas.py` y `src/kanan/simulacion/escenarios.py`.

**Probabilidad de ignición.** Casi todos los incendios son de origen humano, así que el riesgo
crece cerca de caminos y cultivos. `d(c)` es la distancia en celdas (Chebyshev) de la celda `c`
al camino o cultivo más cercano:

```
r(c) = 0.15 + exp( −d(c) / 3 )         r(c) = 0  si c no tiene combustible o es poblado
P_ign(c) = r(c) / Σ r
```

**Sorteo de un escenario.** Cada escenario es un punto de ignición, un viento y una semilla:

```
celda de ignición ~ P_ign
V   ~ Uniforme(2, 10) m/s
θ   ~ Uniforme(120°, 240°)        el rango puede cruzar el norte
```

Se usan 300 escenarios de entrenamiento, los mismos para todos los planes de todas las
generaciones, y 500 escenarios de prueba nuevos para la comparación final.

**Azar común.** El número `u` de cada intento de propagación no sale de una secuencia: es una
función de la semilla del escenario, la celda de origen y la dirección
(`u = splitmix64(semilla + (8·origen + d) · φ)`). Dos planes en el mismo escenario comparten la
misma "suerte" y solo difieren por sus brechas (ADR 004).

## 4. Trazado de brechas, costo e impacto ecológico

Archivo: `src/kanan/dominio/plan.py`.

**Trazado.** Cada brecha va de `(x_k, y_k)` en dirección `α_k` una longitud
`L'_k = min(max(L_k · f, L_min), L_max)`, donde `f` es el factor de reparación (1 si el plan ya
cumple). Se recorre en `n = ⌈L'_k / (Δ/4)⌉` tramos de largo `ds = L'_k / n`:

```
punto i:  ( x_k + cos α_k · s_i ,  y_k + sin α_k · s_i ),     s_i = (i + ½) · ds
```

Cada tramo cae en una celda. Si la celda es construible (dentro del mapa, sin agua, sin poblado)
se marca como brecha y suma al costo y al impacto. Si no, el tramo se omite y no cuesta. Cuando
el trazo cambia de fila y columna a la vez se marca también una celda de esquina, para que el
fuego no cruce la brecha en diagonal.

**Pendiente del terreno.** Con el gradiente de la elevación:

```
pendiente(c) = arctan( √( (∂h/∂x)² + (∂h/∂y)² ) )      en grados
```

**Costo por metro de brecha** en la celda `c`:

```
costo_m(c) = costo_desmonte(veg) · factor_costo(den) · (1 + pendiente(c) / 30°)
```

A 30° de pendiente abrir la brecha cuesta el doble que en terreno plano.

**Impacto ecológico por metro de brecha** en la celda `c`, en hectáreas equivalentes de
vegetación valiosa:

```
impacto_m(c) = valor_ecológico(veg) · factor_ecológico(den) · w / 10 000
```

**Costo e impacto del plan.** Se suman todos los tramos construibles de todas las brechas:

```
costo(x)             = Σ_k Σ_i  ds · costo_m(c_ki)
impacto_ecológico(x) = Σ_k Σ_i  ds · impacto_m(c_ki)
```

Ejemplo: 1 km de brecha en bosque de pino-encino denso con 15° de pendiente cuesta
`1 000 · 42 · 1.3 · 1.5 = 81 900 pesos` e impacta `1 000 · 0.8 · 1.2 · 10 / 10 000 = 0.96 ha`
equivalentes. El mismo kilómetro en pastizal ralo y plano cuesta `11 200 pesos` e impacta
`0.105 ha`. Por eso minimizar el impacto empuja las brechas hacia vegetación de menor valor.

**Reparación por presupuesto.** Si un plan se pasa del presupuesto, se busca por bisección
(25 iteraciones) el mayor factor `f ∈ [0, f_max]` tal que:

```
costo( L'_k = min(max(L_k · f, L_min), L_max) ) ≤ P
```

Las brechas se acortan todas en la misma proporción. En el AG `f_max = 1` (solo acorta); en los
planes al azar de referencia `f_max = L_max / L_min`, para que gasten todo el presupuesto.

**Violación de la restricción**, para los planes que ni con todas sus brechas en `L_min` caben:

```
violación(x) = max(0, costo(x) − P) / P
```

## 5. Objetivos

Archivo: `src/kanan/optimizacion/aptitud.py`. `B_s(x)` es el conjunto de celdas que arden en el
escenario `s` con el plan `x`, y `S` el número de escenarios.

```
área_quemada(x)   = (1/S) · Σ_s  |B_s(x)| · A_c                         hectáreas
valor_afectado(x) = (1/S) · Σ_s  Σ_{c ∈ B_s(x)}  peso(zona(c)) · A_c      hectáreas ponderadas
costo(x)          = sección 4                                            pesos
impacto(x)        = sección 4                                            hectáreas equivalentes
```

| Zona de valor | Peso |
| --- | ---: |
| Poblado | 10 |
| Infraestructura | 6 |
| Zona núcleo | 4 |
| Cultivo | 2 |
| Sin zona | 0 |

Los pesos se pueden cambiar en la configuración. Los cuatro objetivos se minimizan.

## 6. NSGA-II

Archivo: `src/kanan/optimizacion/nsga2.py`. Implementación propia de Deb et al. (2002), sin
librerías de algoritmos genéticos (ADR 007).

**Dominancia con restricciones.** `i` domina a `j` si:

- ambos son factibles y `fₘ(i) ≤ fₘ(j)` en todo objetivo y `fₘ(i) < fₘ(j)` en al menos uno; o
- `i` es factible y `j` no; o
- ninguno es factible y `violación(i) < violación(j)`.

**Ordenamiento no dominado.** El frente 0 son los individuos que nadie domina; se retiran y el
frente 1 son los que nadie de los restantes domina, y así sucesivamente.

**Distancia de apiñamiento** dentro de cada frente, con los individuos ordenados por cada
objetivo `m`:

```
CD(i) = Σₘ ( fₘ(i+1) − fₘ(i−1) ) / ( fₘ^max − fₘ^min )
```

Los extremos de cada objetivo, y los frentes de 1 o 2 individuos, reciben `CD = ∞`.

**Selección.** Torneo binario: gana el de menor rango; si empatan, el de mayor apiñamiento.

**Cruza**, con probabilidad `p_c = 0.9` por pareja, en dos niveles:

1. Intercambio de brechas completas: cada una de las K brechas (sus 4 genes juntos) se
   intercambia entre los padres con probabilidad 0.5.
2. SBX sobre los genes, con `η_c = 15`. Cada gen se cruza con probabilidad 0.5:

```
β = (2u)^(1/(η_c+1))                 si u ≤ 0.5
β = (1 / (2(1 − u)))^(1/(η_c+1))     si u > 0.5

hijo₁ = ½ ( (1 + β) · p₁ + (1 − β) · p₂ )
hijo₂ = ½ ( (1 − β) · p₁ + (1 + β) · p₂ )
```

**Mutación polinomial**, con probabilidad `p_m = 1 / 32` por gen y `η_m = 20`:

```
δ = (2u)^(1/(η_m+1)) − 1             si u < 0.5
δ = 1 − (2(1 − u))^(1/(η_m+1))       si u ≥ 0.5

x' = x + δ · (superior − inferior)
```

Después de cruzar y mutar, los ángulos dan la vuelta (`α mod 360°`), los demás genes se recortan
a su rango y se aplica la reparación por presupuesto.

**Elitismo.** Padres e hijos (2N) se ordenan por rango y, dentro del rango, por apiñamiento
descendente; sobreviven los N primeros. N = 100 individuos, 200 generaciones:
`100 · 201 = 20 100` evaluaciones, cada una de 300 incendios.

## 7. Hipervolumen

Archivo: `src/kanan/optimizacion/hipervolumen.py`. Mide qué fracción de una caja de referencia
domina el frente factible de cada generación. Los objetivos se normalizan con un punto ideal
`z*` (el mínimo de toda la corrida) y uno de referencia `r` (el peor valor de la población
inicial):

```
f̃(x) = ( f(x) − z* ) / ( r − z* )

HV ≈ (1/M) · #{ q ∈ Q : ∃ x en el frente con f̃(x) ≤ q en todos los objetivos }
```

`Q` son `M = 20 000` puntos uniformes en el hipercubo unitario, los mismos en todas las
generaciones para que los valores sean comparables (ADR 009).

## 8. Elección de los tres planes

Archivo: `src/kanan/optimizacion/seleccion.py`. Con los objetivos del frente normalizados a
[0, 1], `f̃ = (f − min) / (max − min)`:

- **Menor área quemada:** `argmin área` (empates por menor costo).
- **Menor costo e impacto:** `argmin ( c̃osto + ĩmpacto )` entre los planes con
  `áreã ≤ 0.75`, es decir, que logran al menos una cuarta parte de la mejor reducción de área.
  Sin ese piso el elegido sería siempre "no construir nada".
- **Más equilibrado:** el más cercano al punto ideal, `argmin ‖f̃‖₂` con los cuatro objetivos,
  distinto de los dos anteriores y nunca más barato que el de menor costo.

## 9. Comparación

Archivo: `src/kanan/validacion/comparacion.py`. Todos los métodos usan el mismo presupuesto y se
miden en los mismos 500 escenarios de prueba. Para cada método:

```
área_media = (1/S) · Σ_s área_s          también desviación estándar, mediana y percentil 90

reducción  = 1 − área_media(método) / área_media(sin brechas)
```

La búsqueda aleatoria de referencia gasta el mismo número de evaluaciones que el AG
(`N · (G + 1)`) y conserva los planes no dominados.
