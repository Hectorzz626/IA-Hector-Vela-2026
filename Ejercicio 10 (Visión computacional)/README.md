# Ejercicio 10 — Cambiar la imagen de predicción en YOLO

**Alumno:** Héctor Jesús Vela Acosta — **Matrícula:** 21216275 — **LCC, UADY**
**Curso:** Inteligencia Artificial — **Unidad:** Visión computacional
**Notebook original del curso:** `Visión computacional/Notebooks/13 YOLO ultralytics.ipynb`

## Qué se hizo

Se corrió la notebook **tal como está** (inferencia CLI sobre `zidane.jpg`, carga de
`yolov8n.pt`, entrenamiento de **3 épocas en `coco128`** y predicción sobre `bus.jpg`)
y después se repitieron las dos predicciones con **una foto propia** (`mi_foto.jpg`),
que es **la misma imagen en ambas predicciones**, como pide el ejercicio:

- Celda CLI: `!yolo predict model=yolov8n.pt source='mi_foto.jpg'`
- Celda Python: `model('mi_foto.jpg', save=True)`

**El único cambio de código respecto a la notebook original es la fuente de la
imagen en esas dos predicciones.** No se cambió el modelo (`yolov8n.pt`), ni las
épocas (3), ni el dataset (`coco128.yaml`). En la notebook entregada se conservaron
las celdas originales y se duplicaron las celdas de predicción con `mi_foto.jpg`,
para que queden las evidencias de la corrida original **y** de la modificada.

## Nota honesta sobre dónde se corrió

Esto se corrió **en una máquina local con CPU (sin GPU)**, no en Google Colab:
`ultralytics 8.4.223`, `torch 2.15.0+cu132`, Python 3.12.3, CPU AMD EPYC.
La notebook original del curso se corrió en Colab con Tesla T4 y ultralytics 8.1.19;
los resultados son equivalentes (en `zidane.jpg` salen las mismas 3 detecciones que
en la notebook original: 2 personas y 1 corbata). **La misma notebook entregada se
puede re-correr en Colab con GPU** si el docente exige evidencia de Colab: solo hay
que subir `13 YOLO ultralytics - mi_foto.ipynb` junto con `mi_foto.jpg` y ejecutar
todas las celdas (Runtime → Run all).

## `mi_foto.jpg`

Es la **foto de perfil de Hector** (selfie en blanco y negro sosteniendo un celular),
ampliada de 150×150 a 640×640 para que YOLO trabaje bien. Si prefiere usar otra foto
suya, basta sustituir el archivo `mi_foto.jpg` por otra foto con ese mismo nombre:
no hay que cambiar nada más.

## Resultados (confianzas reales, umbral por defecto conf=0.25)

### `zidane.jpg` — CLI, pesos originales `yolov8n.pt`

| Clase | Confianza |
|---|---|
| person | 0.836 |
| person | 0.819 |
| tie (corbata) | 0.291 |

Igual que en la notebook original: **2 personas y 1 corbata**.

### `bus.jpg` — `model(...)`, modelo entrenado 3 épocas en `coco128`

| Clase | Confianza |
|---|---|
| bus | 0.891 |
| person | 0.836 |
| person | 0.822 |
| person | 0.778 |
| person | 0.278 |

**1 bus y 4 personas.** Con los pesos originales (sin entrenar) salía además un
`stop sign` de 0.255 al borde izquierdo; con el modelo entrenado esa detección
marginal desaparece. El resto coincide.

### `mi_foto.jpg` — CLI, pesos originales `yolov8n.pt`

| Clase | Confianza |
|---|---|
| person | 0.427 |

**Solo 1 persona.** El celular que Hector sostiene en la mano **no salió etiquetado**.

### `mi_foto.jpg` — `model(...)`, modelo entrenado 3 épocas en `coco128`

| Clase | Confianza |
|---|---|
| cell phone | 0.367 |

**Solo 1 celular.** Con el modelo entrenado la persona **no salió etiquetada**.

## Reporte (respuestas a las preguntas del ejercicio)

### 1. ¿Qué clases detectó YOLO en las fotos de Ultralytics y cuáles en la tuya?

- **Zidane:** `person` (×2) y `tie`.
- **Bus:** `bus` (×1) y `person` (×4); con los pesos originales, además `stop sign` (0.255).
- **Mi foto:** con los pesos originales, `person` (0.427); con el modelo entrenado,
  `cell phone` (0.367). En ningún caso salieron las dos clases a la vez.

### 2. ¿Algún objeto evidente de tu foto no salió etiquetado? ¿Por qué podría pasar?

Sí, dos, según la corrida:

- **En la corrida CLI (pesos originales), el celular no salió etiquetado**, aunque se
  ve claro en la mano. Posibles causas: la confianza quedó por debajo del umbral
  (0.25) porque el teléfono está **parcialmente tapado por los dedos**, se ve de
  canto y ocupa una parte pequeña de la foto; además la foto es **en blanco y negro**
  y es un **primer plano/selfie**, un encuadre poco habitual en las fotos de
  entrenamiento de COCO, donde los celulares suelen verse de frente y completos.
- **En la corrida con el modelo entrenado, la persona no salió etiquetada**, aunque
  es lo más evidente de la foto. Misma lógica: la detección de `person` quedó por
  debajo del umbral tras el reentrenamiento (ver pregunta 3).
- La **gorra** tampoco salió nunca: **no existe la clase `hat`/`cap` en COCO**, así
  que YOLO no tiene etiqueta para ella aunque la vea perfectamente.

### 3. ¿La predicción de la celda CLI y la de `model(...)` coinciden sobre mi misma imagen?

**No, no coincidieron en `mi_foto.jpg`:**

| | CLI (`yolov8n.pt` original) | `model(...)` (entrenado 3 épocas) |
|---|---|---|
| Detecciones | 1 × `person` (0.427) | 1 × `cell phone` (0.367) |

En `bus.jpg` sí coinciden en lo esencial (bus + 4 personas en ambas), pero en mi
foto no. La razón es que **no es el mismo modelo**: la celda CLI usa los pesos
originales `yolov8n.pt` y la celda `model(...)` usa el modelo reentrenado 3 épocas
en `coco128` (`best.pt`). Las dos detecciones de mi foto tienen confianza baja
(0.43 y 0.37, cerca del umbral de 0.25), así que el pequeño cambio de pesos que
produce el fine-tune basta para que una aparezca y la otra desaparezca. No es un
error de ejecución: es el comportamiento esperado cuando las detecciones están
cerca del umbral.

## Entrenamiento (3 épocas en `coco128`)

- **Duración:** 319.6 segundos (~5 min 20 s) en CPU, `imgsz=640`, `batch=16`
  (corrida independiente cuyos logs y artefactos están en `evidencias/`).
  La misma notebook entregada, al ejecutarse completa, entrenó en 0.126 horas
  (~7.5 min) con métricas idénticas (determinista, semilla 0).
- **Validación final (128 imágenes, 929 instancias):** precisión P=0.676,
  recall R=0.610, **mAP50=0.689**, mAP50-95=0.511.
- Pérdidas por época: época 1 (box 1.217, cls 1.384, dfl 1.211), época 2
  (box 1.178, cls 1.300, dfl 1.210), época 3 (box 1.155, cls 1.245, dfl 1.189).
- Curvas en `evidencias/entrenamiento/results.png` y métricas por época en
  `evidencias/entrenamiento/results.csv`. Pesos resultantes:
  `evidencias/entrenamiento/best.pt` y `last.pt`.

## Lo que NO se hizo

- **Reto opcional no realizado:** no se probó `conf=0.7`, ni `yolov8s.pt`, ni video.
- **No se corrió en Colab con GPU** (ver nota arriba): todo se corrió en local con
  CPU. La notebook entregada es la misma y se puede re-ejecutar en Colab.

## Contenido de esta entrega

```
Ejercicio 10 (Visión computacional)/
├── 13 YOLO ultralytics - mi_foto.ipynb   # notebook modificada, EJECUTADA (con salidas)
├── mi_foto.jpg                           # foto propia (selfie de Hector, 640×640)
├── README.md                             # este reporte
└── evidencias/
    ├── zidane_cli.jpg                    # predicción CLI sobre zidane.jpg
    ├── bus_model_entrenado.jpg           # model(...) sobre bus.jpg (entrenado)
    ├── mi_foto_cli.jpg                   # predicción CLI sobre mi_foto.jpg
    ├── mi_foto_model_entrenado.jpg       # model(...) sobre mi_foto.jpg (entrenado)
    ├── captura_terminal_cli_zidane.png   # captura de terminal (salida real)
    ├── captura_terminal_cli_mi_foto.png  # captura de terminal (salida real)
    ├── captura_terminal_model_bus_mi_foto.png  # captura de terminal (salida real)
    ├── captura_terminal_entrenamiento.png      # captura de terminal (salida real)
    ├── logs/
    │   ├── cli_zidane.txt
    │   ├── cli_mi_foto.txt
    │   ├── python_model_bus_mi_foto.txt
    │   ├── detalle_confianzas_pesos_originales.txt   # cajas y confianzas por imagen
    │   └── entrenamiento.txt             # log completo del entrenamiento (limpio)
    └── entrenamiento/
        ├── results.png                   # curvas de entrenamiento
        ├── results.csv                   # métricas por época
        ├── best.pt                       # pesos tras 3 épocas en coco128
        └── last.pt
```

## Cómo subirlo al repo

Subir esta carpeta completa como `Ejercicio 10 (Visión computacional)` al repositorio
`Hectorzz626/IA-Hector-Vela-2026` (misma forma que los ejercicios 2, 3, 4, 6 y 8).
`yolov8n.pt` no se incluye: la notebook lo descarga sola al correr la celda CLI.
