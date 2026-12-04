# Mapa de México con A* — proyecto de IA

Modificación de la carpeta `Mexico map` del repo del curso
(`victoruccetina/inteligencia-artificial`) para que el mapa calcule la ruta
óptima con **A\*** entre dos ciudades cualesquiera y **dibuje el camino**.

## Qué se modificó

| Archivo | Cambio |
| --- | --- |
| `generate_mexico_graph.py` | Se añadió al `HTML_TEMPLATE` el panel «Ruta con A*» y el A* en JavaScript. El grafo que genera no cambió: 1,000 nodos, 2,565 aristas, media 31.55 km. |
| `mexico_map.html` | Regenerado con el generador modificado. Mapa interactivo con A*. |
| `astar_mexico.py` | **Nuevo.** A* en Python sobre `mexico_cities_graph.json`, con flags `--from-city` / `--to` (como los scripts del proyecto de Rumania) y `--verify` para comparar contra Dijkstra. |
| `README_ASTAR.md` | Este archivo. |
| `evidencia_astar.txt` | Salidas de terminal de las corridas de verificación. |
| `mexico_adjacency_matrix.json` | Se regeneró al correr el generador (lo escribe `main()`). |

No se tocó el código que construye el grafo (`build_graph`), ni los datos
(`data/`), ni `mexico-city-graph.canvas.tsx` (componente React aparte).

## Cómo se usa el mapa (`mexico_map.html`)

Ábrelo en cualquier navegador (no necesita servidor ni internet). Dos formas
de elegir la ruta:

1. **Listas:** elige origen y destino en «Ruta con A*» y pulsa **Calcular ruta**.
2. **Clics:** haz clic en una ciudad (origen) y luego en otra (destino); la
   ruta se calcula sola. Un tercer clic empieza una ruta nueva.

El mapa dibuja el camino en azul (origen en verde, destino en rojo), atenúa el
resto del grafo y muestra: distancia total en km, número de tramos y ciudades,
nodos expandidos y generados, tiempo en ms y la lista completa de ciudades.
**Limpiar** borra la ruta. El resto del mapa sigue igual: buscar ciudad,
filtrar por estado, zoom y paneo.

> Hay nombres repetidos (p. ej. varios «Abasolo» en distintos estados), por
> eso las listas muestran «Ciudad, Estado». En el script de Python, si el
> nombre se repite, hay que desambiguar con `--from-state` / `--to-state`.

## Cómo se usa el script de Python

```bash
python3 astar_mexico.py --from-city Mérida --to "Mexico City" --verify
python3 astar_mexico.py --from-city Tijuana --to Cancún --verify
python3 astar_mexico.py --from-city Guadalajara --to Oaxaca
```

Imprime el camino tramo por tramo (con km por tramo), el costo total, los
nodos expandidos/generados y, con `--verify`, la comparación con Dijkstra.

## El algoritmo

- **Costo de arista:** distancia haversine (km) entre las ciudades vecinas
  (es el campo `km` que ya traía cada arista del grafo).
- **Heurística** `h(n)`: distancia haversine de `n` al destino.
- **Admisible y consistente:** por la desigualdad del triángulo, la distancia
  directa nunca sobreestima el costo de ningún camino real, y para cada
  arista `(u, v)` se cumple `h(u) ≤ costo(u, v) + h(v)`. Por eso A* devuelve
  el camino óptimo en km (el mismo que Dijkstra, expandiendo menos nodos).
- **Implementación:** montículo binario como frontera, `g` con el mejor costo
  conocido, `came_from` para reconstruir el camino. Igual en Python y en
  JavaScript (mismo resultado en ambos).

## Verificación (4 dic 2026)

| Ruta | Costo A* | Tramos | Expandidos A* | Expandidos Dijkstra | ¿Coincide? |
| --- | --- | --- | --- | --- | --- |
| Mérida → Mexico City | 1,430.8 km | 54 | 226 | 374 | Sí |
| Tijuana → Cancún | 4,528.2 km | 125 | 950 | 999 | Sí |
| Guadalajara → Oaxaca | 944.9 km | 35 | 291 | — | — |

- El A* de JavaScript (extraído tal cual del `mexico_map.html` generado)
  dio **exactamente los mismos caminos, costos y expandidos** que el de
  Python en las tres rutas.
- El flujo interactivo del HTML se probó en un DOM simulado: ruta por listas,
  ruta por dos clics en nodos y «Limpiar» funcionan; la polilínea del camino
  tiene un punto por cada ciudad de la ruta (55 en Mérida → CDMX).
- El grafo regenerado es idéntico al original: 1,000 nodos, 2,565 aristas,
  10 puentes MST, media 31.55 km.
