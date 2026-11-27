# Módulo del Método de Dos Fases: cambios y justificación

Referencia funcional: documento «Diseño y análisis de proyecto – SS», sección 6.2 (método), RF-10
a RF-15 (en particular RF-14: «la fase I, la transición y la fase II se muestran por separado; la
infactibilidad se detecta») y sección 9.4 (Dos Fases como especialización del Simplex).

## 1. Qué resuelve y cómo

Problemas de maximización o minimización con restricciones **≤, ≥ y =** y lados derechos de
cualquier signo. Es la ampliación natural del Simplex de una fase, que rechaza ≥ y = porque no
tienen variable básica inicial.

1. **Forma estándar**: ≤ → holgura `sₖ`; ≥ → exceso `eₖ` (se resta) y artificial `aₖ`; = → artificial
   `aₖ`. Los lados derechos negativos se normalizan multiplicando por −1 (misma función
   `normalizar` del Simplex). Se listan las variables agregadas (RF-11).
2. **Fase I**: minimizar `W = Σ aₖ` desde la base de holguras y artificiales. Un paso previo muestra
   la preparación de la fila `W′` (anular los coeficientes de las artificiales básicas).
3. **Transición**:
   * `W* > 0` → **problema infactible** (`TipoSolucion.INFACTIBLE`, objetivo `None`, aviso y paso
     final que explica por qué).
   * `W* = 0` → factible. Si alguna artificial sigue en la base con valor 0 se **saca pivoteando** en
     cualquier columna no artificial no nula de su fila (no cambia ningún valor porque el lado
     derecho es 0); si la fila no tiene ninguna, la **restricción es redundante** y se elimina,
     informándolo.
4. **Fase II**: se descartan las columnas artificiales, se restituye la función objetivo original y se
   anulan los coeficientes de las variables básicas (operaciones listadas) antes de iterar.
5. **Resultado**: valores, holguras y excesos, precios sombra, óptimos alternativos, degeneración y
   no acotamiento, igual que en el Simplex.

Si todas las restricciones son ≤ con lado derecho ≥ 0 no hay artificiales: se **omite la Fase I** y se
explica (equivale al Simplex; hay prueba de que coinciden).

## 2. Archivos

| Archivo | Tipo | Cambio |
|---|---|---|
| `motor/lineal/dos_fases.py` | Reescrito | Algoritmo completo y sus textos |
| `motor/lineal/simplex.py` | Refactorizado | El bucle de iteraciones pasó a `_iterar()` para usarlo en ambas fases; `validar()` separa la parte estructural; los textos usan el nombre de la función objetivo de la fase (`Z` o `W`) y un prefijo («Fase II · ») |
| `motor/lineal/tabla.py` | Ampliado | `eliminar_fila`, `eliminar_columnas`, `resolver_sistema` (Gauss-Jordan exacto) |
| `motor/lineal/notacion.py` | Ampliado | `eₖ`, `aₖ` y fracciones entre paréntesis en las divisiones |
| `motor/registro.py`, `motor/ejemplos.py` | Modificados | Dos Fases implementado; ejemplo de terapia de radiación |
| `ui/pantallas/captura_lineal.py` | Modificado | Nota y ejemplo según el método (Simplex o Dos Fases) |
| `ui/visores/simplex.py`, `ui/widgets/region.py` | Modificados | Etiqueta de fase y de objetivo (W/Z), artificiales en gris, región degenerada (segmento), columnas ajustadas al contenido |
| `tests/motor/test_dos_fases.py`, `tests/ui/test_interfaz.py` | Nuevo / modificado | 11 pruebas del motor y 2 de interfaz |

**Por qué se refactorizó el Simplex en lugar de copiar el bucle:** la sección 9.4 pide que Dos Fases
sea una especialización que reutilice pivoteo y tablas. Duplicar el bucle habría dejado dos copias de
la regla de Bland y de los textos; ahora hay una y cada fase solo aporta su objetivo, su etiqueta y su
prefijo. Las 400 pruebas aleatorias del Simplex siguen pasando sin cambios.

## 3. Decisiones matemáticas

* **Precios sombra con la base final** (`y = c_B B⁻¹`, sistema resuelto con fracciones): en el Simplex
  se leen de la fila Z bajo las holguras, pero en Dos Fases las columnas artificiales ya no están en
  la tabla (y las igualdades solo tienen artificial). Resolver el sistema con las columnas básicas de
  la forma estándar original funciona para las tres relaciones y para filas eliminadas (precio 0).
  Se interpreta como `∂Z/∂bₖ` en la restricción **original** (se corrige por el sentido max/min y por
  las restricciones multiplicadas por −1).
* **Holguras y excesos** se calculan sobre la restricción original en el punto óptimo (≤: `b − a·x`;
  ≥: `a·x − b`; =: 0), de modo que son correctos aunque la fila se haya eliminado.
* **Cambio de objetivo**: la Fase I usa `W′ = −W` exactamente como el Simplex usa `Z′ = −Z` al
  minimizar, así que el mismo código y las mismas reglas (Dantzig con Bland tras un pivote
  degenerado) sirven para ambas fases.
* **Todo con `Fraction`**; sin `float` en el motor.

## 4. Pasos y visualización

* Pasos: forma estándar → «Fase I: preparar la fila W′» → pares *elegir pivote / pivotear* con prefijo
  «Fase I · » → «Fin de la Fase I» → (sacar artificiales o eliminar redundantes) → «Inicio de la
  Fase II» → pares con prefijo «Fase II · » → «Solución óptima» (o no acotada / infactible).
* El visor muestra `Fase I · Solución actual: … · W = 12` o `Fase II · … · Z = 21/4`, atenúa las
  columnas artificiales mientras existen y, con dos variables, dibuja la región. Si la región es un
  segmento (igualdades) se traza en verde grueso. El recorrido de la Fase I se ve llegar a la región
  factible.
* Estado nuevo: `fase` (1 o 2), `nombre_obj` (`W` o `Z`) y `artificiales` (índices de columna).

## 5. Verificación

* **Terapia de radiación (Hillier)**: x = (15/2, 9/2), Z = 21/4, con ≤, = y ≥ a la vez.
* **Casos especiales**: infactible, no acotado en Fase II, restricción redundante, artificial
  degenerada en la base, lado derecho negativo con igualdad, sin artificiales (coincide con el
  Simplex, también en precios sombra).
* **600 problemas aleatorios contra SciPy (HiGHS)** con ≤, ≥ y = mezcladas: mismo estado (óptimo,
  infactible o no acotado; las tres categorías con más de 20 casos), mismo valor óptimo, solución
  factible exacta, dualidad fuerte `Σ yₖbₖ = Z` y precios sombra iguales a los de SciPy cuando el dual
  es único.
* Interfaz: ejemplo completo con fases y artificiales visibles, infactibilidad con aviso.
* 134 pruebas aprobadas, `ruff` y `mypy` sin errores.

## 6. Limitaciones

* Los precios sombra son válidos mientras la base óptima no cambie (se indica en pantalla).
* Con tablas muy anchas (10 variables y 10 restricciones) la tabla se desplaza horizontalmente.
