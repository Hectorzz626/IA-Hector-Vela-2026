# México como un grafo de 1,000 ciudades

Un grafo geográfico de México: **1,000 ciudades** fijadas a su latitud/longitud real, unidas por proximidad y no por un acomodo de fuerzas (force-directed).

Abre [`mexico_map.html`](mexico_map.html) en un navegador para explorarlo. Busca una ciudad, filtra por estado, pasa el cursor sobre un nodo para ver su vecindario, y mueve la vista o haz zoom en el mapa. El tamaño del círculo es el logaritmo de la población.

| | |
| --- | --- |
| Nodos | 1,000 |
| Aristas | 2,565 |
| Arista promedio | 31.55 km |
| Puentes MST | 10 |

## Cómo se construye el grafo

1. Se cargan los lugares poblados de México desde [GeoNames `cities1000`](https://download.geonames.org/export/dump/) (`data/cities1000.txt`).
2. Se quedan los 1,000 lugares más poblados con al menos **3 km** de separación, para que los suburbios pegados no colapsen en un solo píxel.
3. Cada ciudad se conecta con sus **4 vecinos más cercanos** por distancia haversine. Esa malla local ya se parece a un bosquejo de carreteras.
4. Se une un **árbol de expansión mínima** (MST) para que los extremos remotos (Baja California, Yucatán, la frontera norte) queden en un solo componente conexo. Diez de esas aristas del MST son puentes que no estaban ya en la malla de 4 vecinos.

El acomodo es longitud × latitud, no un revoltijo.

## Regenerar

Python 3, sin paquetes extra para el grafo y el HTML:

```bash
python3 generate_mexico_graph.py
```

Eso escribe:

- `mexico_cities_graph.json` — nodos, aristas, contorno de la costa y metadatos
- `mexico_map.html` — mapa interactivo autocontenido (el JSON del grafo va incrustado)

PNG estático opcional (necesita matplotlib):

```bash
python3 emit_viz.py
```

Escribe `mexico_graph_preview.png` a partir del JSON actual del grafo.

## Archivos

```
generate_mexico_graph.py   construye el grafo, el HTML y la matriz de adyacencia
emit_viz.py                vista previa PNG a partir de mexico_cities_graph.json
mexico_map.html            mapa interactivo (con A* entre ciudades)
mexico_cities_graph.json   datos del grafo
mexico_adjacency_matrix.json  matriz de adyacencia del grafo
astar_mexico.py            A* en terminal entre dos ciudades (--from-city / --to)
mexico-city-graph.canvas.tsx  componente del mapa para Cursor/canvas
evidencia_astar.txt        salidas de terminal de las corridas de verificación
data/cities1000.txt        volcado de GeoNames (CC-BY 3.0)
data/mexico.geojson        contorno del país
```

## Ruta con A*

Este mapa calcula la ruta óptima con **A\*** entre dos ciudades cualesquiera y dibuja el camino (origen en verde, destino en rojo). Los detalles, la heurística y la verificación están en [`README_ASTAR.md`](README_ASTAR.md).

## Datos

Las coordenadas y poblaciones de las ciudades vienen de [GeoNames](https://www.geonames.org/) `cities1000`, con licencia [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Los códigos admin-1 de ese volcado son la numeración histórica de GeoNames, mapeados a nombres de estados en `generate_mexico_graph.py`.
