# Módulo del Método de Vogel: cambios y justificación

Este documento registra qué se cambió para implementar el Método de Vogel y por qué. La referencia
funcional es el documento «Diseño y análisis de proyecto – SS»: sección 6.4 (descripción del
método), RF-17 a RF-20 (captura, balanceo, resolución por Vogel, costo total/celdas
básicas/degeneración) y CU-02 (resolver un problema de transporte).

## 1. Resumen de archivos

| Archivo | Tipo | Cambio |
|---|---|---|
| `src/plataforma_io/motor/transporte/vogel.py` | Reescrito | Algoritmo completo con pasos explicados |
| `src/plataforma_io/motor/registro.py` | Modificado | Vogel marcado como `implementado=True` |
| `src/plataforma_io/motor/ejemplos.py` | Modificado | Ejemplo de Vogel (`EJEMPLOS["vogel"]`) |
| `src/plataforma_io/ui/visores/transporte.py` | Modificado | Fila y columna de penalizaciones; línea elegida resaltada |
| `src/plataforma_io/ui/pantallas/resolucion.py` | Modificado | Panel de explicación con desplazamiento y más alto |
| `tests/motor/test_vogel.py` | Nuevo | 21 pruebas del motor |
| `tests/ui/test_interfaz.py` | Modificado | 2 pruebas de interfaz |
| `README.md`, `docs/ARQUITECTURA.md` | Modificados | Estado del proyecto y claves nuevas de `estado` |

No se tocó la Esquina Noroeste ni la captura de datos: la pantalla de captura ya era común a ambos
métodos (balance en vivo, validación, guardar/abrir, ejemplo), por lo que el usuario escribe sus
datos igual que antes y el sistema los resuelve.

## 2. Algoritmo (`motor/transporte/vogel.py`)

**Qué hace.** Sobre el problema ya balanceado (`balancear()` agrega origen o destino ficticio con
costos 0, RF-17), mientras haya al menos 2 filas y 2 columnas vigentes:

1. **Penalización** de cada fila y columna vigente: *p = (segundo costo menor) − (costo menor)*
   considerando solo las celdas vigentes. Los costos repetidos cuentan por separado (costos 3 y 3
   dan p = 0).
2. **Selección** de la línea de mayor penalización.
3. **Celda**: la de menor costo de esa línea.
4. **Asignación** *x<sub>ij</sub> = min(a<sub>i</sub>′, b<sub>j</sub>′)* y actualización de oferta y
   demanda restantes.
5. **Eliminación** de la fila o columna agotada.

Cuando queda una sola fila o columna vigente se asigna directamente el remanente (fase 2), tal como
lo describe la sección 6.4 del documento.

**Por qué es matemáticamente correcto.**

* *Factibilidad*: cada asignación es `min(oferta, demanda)`, nunca excede lo disponible, y al
  terminar todas las ofertas y demandas quedan en 0 (el problema está balanceado).
* *Exactitud*: todo se calcula con `fractions.Fraction`, igual que el resto del motor (decisión de
  arquitectura del proyecto): las tablas coinciden con las hechas a mano, incluso con fracciones y
  decimales.
* *Número de celdas básicas = m + n − 1*: cada iteración elimina **exactamente una** línea. Si se
  agotan a la vez una fila y una columna (degeneración) solo se elimina la línea elegida; la otra
  queda vigente con restante 0 y recibirá una asignación igual a 0 más adelante. Es la misma
  política que usa la Esquina Noroeste («se registra una asignación igual a cero», sección 6.3) y
  garantiza que el resultado sea una base completa.
* *Base válida*: como cada celda se asigna justo cuando su fila o columna sale del problema, las
  celdas básicas forman un árbol generador del grafo bipartito (sin ciclos). La prueba aleatoria
  lo verifica con union-find; es la condición para poder usar la solución como punto de partida de
  un método de optimización.
* *Solución inicial, no óptima*: se dice explícitamente en el resumen. Las pruebas comprueban que
  el costo nunca es menor que el óptimo calculado con SciPy.

### Criterio de desempate (visible para el usuario)

La sección 6.4 exige «un criterio definido y visible». Se muestra completo en el paso 1 y, cuando
ocurre un empate, en el paso correspondiente (qué criterio decidió y entre qué líneas). Orden:

1. Entre líneas con la misma penalización: la que contiene la celda de **menor costo** (asignar
   donde es barato es el objetivo del método).
2. Si persiste: la que permite asignar la **mayor cantidad** (agota líneas más rápido y reduce
   iteraciones).
3. Si persiste: **filas antes que columnas** y, dentro del tipo, el **menor índice** (hace el
   resultado determinista y reproducible).

Dentro de la línea elegida, si varias celdas tienen el menor costo: la que permite asignar más y,
al final, la de menor índice. El algoritmo es determinista: dos corridas del mismo problema generan
pasos idénticos (hay prueba).

## 3. Pasos y notación matemática

Cumple RF-19 («se muestran las penalizaciones, la selección y la asignación de cada iteración») y
la convención de pasos de `docs/ARQUITECTURA.md` (un `Paso` por operación relevante, en español):

* **Paso 1 «Datos del problema»**: balance (con marca `*` para el origen o destino ficticio), el
  modelo *min Z = ΣΣ c<sub>ij</sub> x<sub>ij</sub> s.a. Σ<sub>j</sub> x<sub>ij</sub> = a<sub>i</sub>,
  Σ<sub>i</sub> x<sub>ij</sub> = b<sub>j</sub>, x<sub>ij</sub> ≥ 0*, resumen del método y criterio de
  desempate.
* **Un paso por iteración**, con cinco partes numeradas: (1) penalización de cada línea con la resta
  explícita y los costos vigentes usados, p. ej. `p(O3) = 14 − 0 = 14`; (2) selección
  `máx{10, 2, 14, …} = 14`; (3) celda de menor costo `c₃₁ = 0`; (4) asignación
  `x₃₁ = min(a₃′, b₁′) = min(10, 5) = 5`; (5) actualización `a₃′ = 10 − 5 = 5`, y qué línea se
  elimina y por qué.
* **Pasos «Remanente k de r»**: la asignación directa cuando queda una sola línea.
* **Paso «Resumen»**: `Z = Σ cᵢⱼ·xᵢⱼ = 15×0 + … = 425`, número de celdas básicas contra
  m + n − 1, lista de `xᵢⱼ`/`cᵢⱼ` y aviso de degeneración (RF-20).

Se usan subíndices Unicode (`x₂₃`) para que se vea como notación matemática sin depender de un
motor de fórmulas; con índices de dos cifras se usa `x(10,2)` para evitar ambigüedad.

**Contrato del `estado`** (se agregan a las claves de transporte): `penalizaciones_filas` y
`penalizaciones_columnas` (tuplas con `Fraction`, o `None` si la línea ya no estaba vigente),
`linea_seleccionada` (`("fila", i)`, `("columna", j)` o `None`) e `iteracion`. Todos los pasos de
Vogel las incluyen, de modo que la tabla no cambia de tamaño mientras se reproduce.

## 4. Visualización (`ui/visores/transporte.py`)

El visor se reutiliza para ambos métodos. Si el estado trae las penalizaciones, agrega una
**columna y una fila «Penalización»** (con `—` en las líneas ya eliminadas), resalta en azul la
línea elegida, en naranja la celda asignada y su penalización, y en verde las ya asignadas; las
líneas agotadas siguen en gris. Si el estado no las trae (Esquina Noroeste) la tabla es idéntica a
la anterior (hay prueba de no regresión). Se decidió extender el visor en lugar de crear otro para
mantener un único lenguaje visual de transporte y no duplicar código.

**Panel de explicación (`pantallas/resolucion.py`).** Las explicaciones de Vogel tienen una línea
por cada fila y columna, así que el panel pasó de 160 a 240 px con desplazamiento y selección de
texto. Se fijó el formato de texto plano para que los símbolos `<` y `>` nunca se interpreten como
HTML. No cambia el comportamiento de la Esquina Noroeste.

## 5. Integración

* `registro.py`: `implementado=True` habilita el botón en el inicio y la apertura de la captura;
  `ventana_principal.py` ya resolvía cualquier método de transporte con `info.clase(problema)`, por
  lo que no requirió cambios.
* `ejemplos.py`: `EJEMPLOS["vogel"]` (el mismo problema clásico de la Esquina Noroeste, para
  comparar: 500 contra 425) porque la prueba `test_los_metodos_implementados_tienen_ejemplo` exige
  un ejemplo por método implementado.

## 6. Verificación

* **Referencia de bibliografía**: ejemplo 5.3-1 de Taha (Vogel → Z = 475).
* **Cálculo manual** del ejemplo clásico (Z = 425) con las penalizaciones de la primera iteración.
* **Casos especiales**: empates de penalización y de costo (criterios 1, 2 y 3), degeneración,
  destino y origen ficticios, 1×n, m×1 y 1×1, fracciones y decimales, validación de entradas.
* **Propiedades en 2 000 problemas aleatorios**: factibilidad exacta, `m + n − 1` celdas, celdas
  sin ciclos, costo = Σ asignación × costo, un paso por celda + datos + resumen.
* **Contra un solucionador independiente** (SciPy, 150 problemas): el costo de Vogel nunca es
  menor al óptimo.
* Resultado: 91 pruebas aprobadas, `ruff check` y `mypy` sin errores, cobertura del motor 99 %.

## 7. Limitaciones conocidas

* Vogel es heurístico: otro criterio de desempate puede dar una solución inicial distinta (con
  costo distinto) para el mismo problema; todas son válidas. El criterio elegido se muestra siempre.
* La notación usa subíndices Unicode, no fórmulas tipográficas; si se requiere LaTeX/MathML hay que
  sumar un renderizador al visor (por ejemplo QtWebEngine), lo cual quedaría para la exportación
  a PDF.
