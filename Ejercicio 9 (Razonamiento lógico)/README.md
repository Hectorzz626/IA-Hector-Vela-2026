# Ejercicio 9 — Razonamiento lógico: encadenamiento en la biblioteca

**Alumno:** Héctor Jesús Vela Acosta
**Matrícula:** A21216275 — LCC, UADY
**Curso:** Inteligencia Artificial (Víctor Uccetina)

Base de conocimiento en `kb/biblioteca.yaml`, con los hechos y las reglas en
el orden del ejercicio: `R_miembro_est`, `R_miembro_prof`, `R_acceso`,
`R_beca`. El programa `solucion.py` es implementación propia (un solo
archivo, Python 3.12 + PyYAML): carga el YAML e implementa encadenamiento
hacia adelante y hacia atrás con trazas.

## Resultados

| Consulta | Hacia adelante | Hacia atrás |
|---|---|---|
| `AccesoNoche(Ana)` | **PROBADA** | **PROBADA** |
| `AccesoNoche(Luis)` | **NO probada** | **NO probada** |
| `AccesoNoche(Marta)` | **PROBADA** | **PROBADA** |
| `AccesoNoche(Luis)` con `TieneCredencial(Luis)` añadido | **PROBADA** | **PROBADA** |

Hacia adelante, en las tres consultas, los átomos nuevos son exactamente
estos, en este orden:

1. `Miembro(Ana)`
2. `Miembro(Marta)`
3. `Becario(Ana)`
4. `AccesoNoche(Ana)`
5. `AccesoNoche(Marta)`

(Ronda 1: `Miembro(Ana)`, `Miembro(Marta)`, `Becario(Ana)`; ronda 2:
`AccesoNoche(Ana)`, `AccesoNoche(Marta)`; ronda 3: sin átomos nuevos, punto
fijo. `AccesoNoche` no se dispara en la ronda 1 porque `Miembro(Ana)` y
`Miembro(Marta)` aún no eran hechos al empezar esa ronda.)

## Reporte breve

**1) ¿Por qué `Becario(Ana)` sale en el encadenamiento hacia adelante de
`AccesoNoche(Ana)` y no en el de hacia atrás?**

Porque hacia adelante es *dirigido por los datos*: dispara toda regla cuyas
premisas ya son hechos, sin importar si hace falta para la consulta. En la
ronda 1, `R_beca` (`Estudiante(x)` y `TieneCredencial(x)` → `Becario(x)`)
se cumple con `x = Ana`, así que `Becario(Ana)` se deriva aunque la
consulta no lo pida; el algoritmo sigue hasta el punto fijo y por eso
también deriva `Miembro(Marta)` o `AccesoNoche(Marta)`. Hacia atrás es
*dirigido por la meta*: solo abre reglas cuya cabeza unifica con la meta
actual. Para probar `AccesoNoche(Ana)` abre `R_acceso` y luego
`R_miembro_est`; la cabeza de `R_beca` es `Becario(x)`, que nunca unifica
con `AccesoNoche(Ana)`, `Miembro(Ana)` ni `HorarioNocturno(Hoy)`, así que
esa regla jamás se toca y `Becario` no aparece en la traza.

**2) ¿Por qué hacia atrás prueba `R_miembro_est` al buscar `Miembro(Marta)`,
si Marta es profesora?**

Porque el algoritmo no sabe de antemano que Marta es profesora: prueba las
reglas *en el orden de la tabla* para cada meta. Para `Miembro(Marta)`, la
primera regla cuya cabeza unifica es `R_miembro_est` (con `x = Marta`), así
que está obligado a intentar sus premisas. La primera, `Estudiante(Marta)`,
falla: no es un hecho y ninguna regla deriva `Estudiante`. Solo entonces
retrocede y prueba la siguiente regla, `R_miembro_prof`, cuya premisa
`Profesor(Marta)` sí es un hecho. El orden de las reglas —no lo que se sepa
de Marta— decide qué se intenta primero; la traza lo muestra: `regla
R_miembro_est`, `fallo Estudiante(Marta)`, `regla R_miembro_prof`, `hecho
Profesor(Marta)`.

**3) Si se añade el hecho `TieneCredencial(Luis)` y se vuelve a preguntar
`AccesoNoche(Luis)`, ¿qué átomos nuevos aparecen y la consulta queda
probada? (comprobado con el programa)**

Sí, queda probada con ambos algoritmos. Hacia adelante, los átomos nuevos
son 8, en orden: `Miembro(Ana)`, `Miembro(Luis)`, `Miembro(Marta)`,
`Becario(Ana)`, `Becario(Luis)`, `AccesoNoche(Ana)`, `AccesoNoche(Luis)`,
`AccesoNoche(Marta)`. Los nuevos de Luis son `Miembro(Luis)`,
`Becario(Luis)` y `AccesoNoche(Luis)`: al tener credencial, Luis ya cumple
`R_miembro_est` (ronda 1) y `R_beca`, y en la ronda 2 `R_acceso` le da el
acceso nocturno. Hacia atrás también queda probada: `AccesoNoche(Luis)`
vía `R_acceso` y `R_miembro_est`, con los hechos `Estudiante(Luis)`,
`TieneCredencial(Luis)` y `HorarioNocturno(Hoy)`; como es dirigido por la
meta, `Becario(Luis)` no se deriva en ese camino. Comando para repetirlo:
`python3 solucion.py --con-credencial-luis --query AccesoNoche(Luis)`.

## Cómo correr el programa

```bash
cd "Ejercicio 9 (Razonamiento lógico)"
python3 solucion.py                                  # corrida completa
python3 solucion.py --query AccesoNoche(Ana)          # una sola consulta
python3 solucion.py --query AccesoNoche(Marta) --algo backward
python3 solucion.py --con-credencial-luis --query AccesoNoche(Luis)
python3 solucion.py --kb kb/biblioteca.yaml           # otra base, mismo formato
```

Solo requiere Python 3.12 y PyYAML (`pip install pyyaml`).

## Archivos entregados

| Archivo | Qué es |
|---|---|
| `kb/biblioteca.yaml` | La base: 6 hechos y las 4 reglas en orden, mismo formato del proyecto de referencia. |
| `solucion.py` | El código: carga el YAML, implementa ambos encadenamientos con trazas, corre las 3 consultas y la variante de Luis. |
| `trazas/00_corrida_completa.txt` | Salida real de `python3 solucion.py` (3 consultas + variante). |
| `trazas/01_forward_ana.txt` … `trazas/06_backward_marta.txt` | Salida real por consulta y algoritmo. |
| `trazas/07_variante_luis.txt` | Salida real de la variante con `TieneCredencial(Luis)`. |
| `capturas/01_forward_ana.png` | Captura de la corrida hacia adelante de Ana. |
| `capturas/02_backward_ana.png` | Captura de la corrida hacia atrás de Ana. |
| `capturas/03_backward_marta.png` | Captura hacia atrás de Marta (intento de `R_miembro_est` y luego `R_miembro_prof`). |
| `capturas/04_backward_luis.png` | Captura hacia atrás de Luis (falla `TieneCredencial(Luis)` y `Profesor(Luis)`). |
| `capturas/05_variante_luis.png` | Captura de la variante de Luis con credencial (ambos algoritmos). |
| `README.md` | Este reporte. |

Las capturas se generaron renderizando el texto exacto de la salida del
programa (fuente monoespaciada, fondo de terminal); no se editó su contenido.

## Verificación

Se verificaron los criterios de aceptación del ejercicio contra el programa
corriendo (23 comprobaciones): orden exacto de los 5 átomos inferidos hacia
adelante en las 3 consultas, sí/no por consulta y algoritmo, traza de Ana
hacia atrás sin Luis, Marta, `R_beca` ni `Becario`, intento y fallo de
`R_miembro_est` en Marta antes de `R_miembro_prof`, fallos de Luis, y los 8
átomos de la variante con credencial. **Todo correcto, sin discrepancias.**
