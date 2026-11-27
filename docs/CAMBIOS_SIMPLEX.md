# Módulo del Método Simplex: cambios y justificación

Referencia funcional: documento «Diseño y análisis de proyecto – SS», sección 6.1 (método), RF-09 y
RF-10 a RF-13 y RF-15 (captura, forma estándar, tabla con pivote resaltado, casos especiales,
interpretación del resultado), RF-16 (región factible, prioridad baja), OE-04 (validación contra
solucionador de referencia) y sección 9.4 (Dos Fases como especialización del Simplex).

## 1. Alcance y decisión de diseño

**Este módulo es el Simplex de una fase.** Resuelve maximización y minimización con restricciones
que, una vez normalizadas, son todas ≤ con lado derecho ≥ 0: la base inicial son las holguras y el
origen es factible. Las restricciones ≥ o = que necesitan variables artificiales pertenecen al
método de Dos Fases (informe 4, ya modelado como subclase de `Simplex`); el Simplex las **rechaza
con un mensaje explícito** que remite a Dos Fases, en lugar de resolverlas mal. Se normalizan sin
artificiales dos casos: lado derecho negativo con ≤ (se multiplica por −1 → ≥, que sigue sin poder
resolverse aquí) y ≥ con lado derecho 0 (equivale a ≤ con 0).

## 2. Archivos

| Archivo | Tipo | Propósito |
|---|---|---|
| `motor/lineal/simplex.py` | Reescrito | Algoritmo y textos de cada paso |
| `motor/lineal/tabla.py` | Nuevo | Tabla con `Fraction` y pivoteo Gauss-Jordan, reutilizable por Dos Fases |
| `motor/lineal/notacion.py` | Nuevo | Polinomios y nombres `x₁`, `s₁` con el signo `−` |
| `motor/lineal/region.py` | Nuevo | Polígono factible exacto para 2 variables (RF-16) |
| `motor/lineal/problema.py` | Modificado | `a_dict` / `desde_dict` para guardar y abrir (RF-08) |
| `motor/registro.py`, `motor/ejemplos.py` | Modificados | Simplex implementado; ejemplo de Wyndor Glass |
| `ui/pantallas/captura_lineal.py` | Nuevo | Captura: sentido, variables (≤10), restricciones (≤10), relación por fila |
| `ui/visores/simplex.py`, `ui/widgets/region.py` | Nuevos | Tabla con pivote y gráfica de la región |
| `ui/entrada.py`, `ui/visores/__init__.py`, `ui/ventana_principal.py` | Modificados | Lectura validada, visor por familia, ventana con dos capturas |
| `tests/motor/test_simplex.py`, `tests/ui/test_interfaz.py` | Nuevo / modificado | 19 pruebas del motor y 8 de interfaz |

## 3. Algoritmo (`simplex.py`, `tabla.py`)

* **Forma estándar** (RF-11): minimizar se convierte en maximizar Z′ = −Z (al final Z = −Z′); cada
  ≤ recibe una holgura sₖ; se listan las variables agregadas y la solución básica inicial.
* **Convención de la tabla**: fila 0 = `Z′ − Σ cⱼxⱼ = 0` (guarda −cⱼ), filas 1…m = restricciones.
  Es la convención del libro de texto, por lo que las tablas coinciden con las hechas a mano.
* **Variable entrante**: coeficiente más negativo (Dantzig); empate → menor índice.
* **Variable saliente**: razón mínima θ = bᵢ/aᵢⱼ solo con aᵢⱼ > 0; empate → variable básica de menor
  índice. Un empate o θ = 0 se reporta como **degeneración** (RF-13).
* **Anticiclado con Bland**: tras un pivote degenerado la siguiente selección usa Bland (menor
  índice) hasta que Z vuelva a mejorar. Es suficiente porque un ciclo solo puede ocurrir dentro de
  una racha de pivotes degenerados y Bland no cicla; se conserva Dantzig el resto del tiempo para
  mantener el recorrido didáctico habitual. `regla="bland"` fuerza Bland siempre. La prueba con el
  **ejemplo de Beale** (que cicla con Dantzig puro) termina en el óptimo Z = 5/4.
* **No acotado** (RF-13): la columna entrante no tiene coeficientes positivos; se detiene con
  `TipoSolucion.NO_ACOTADA`, `objetivo = None` y la columna resaltada.
* **Óptimos alternativos**: variable no básica con coeficiente 0 en la fila objetivo óptima; se
  informa cuál es y cómo obtener la otra solución.
* **Interpretación** (RF-15): valores de las variables, valor óptimo, holguras (activa o con
  holgura) y **precios sombra**. Se leen de la fila Z bajo las holguras y se ajustan por sentido
  (max/min) y por restricciones multiplicadas por −1, de modo que `yᵢ = ∂Z/∂bᵢ` en la restricción
  **original**. Verificado contra los marginales de SciPy.
* **Exactitud**: todo con `Fraction` (RNF-07); no hay `float` en el motor.

## 4. Pasos y notación matemática

* **Paso 1 «Problema y forma estándar»**: modelo, ecuaciones con holguras, `Z − 3x₁ − 5x₂ = 0`, base
  inicial.
* **Por iteración, dos pasos** (cumple RF-12, «columna, fila, elemento pivote y razón mínima»):
  1. *Elegir pivote*: coeficientes negativos, entrante y la regla usada, cada razón θ con su
     cociente (`12 / 2 = 6 ← mínima`), saliente y elemento pivote. Pivote resaltado en la tabla.
  2. *Pivotear*: operaciones de Gauss-Jordan en notación (`F(Z) ← F(Z) + 5·F(x₂)`), nueva solución
     básica y cambio de Z.
* **Paso final** «Solución óptima» (o «no acotada») con la interpretación.

Se separó la elección del pivote del pivoteo porque la razón mínima y el elemento pivote deben verse
*sobre la tabla anterior*; mezclarlos obligaría a mostrar dos tablas en una pantalla.

**Contrato del `estado`**: `nombres`, `base`, `tabla` (tuplas de `Fraction`), `razones`,
`columna_pivote`, `fila_pivote`, `etiqueta_z`, `n_originales`, `punto`, `recorrido`, `region`,
`objetivo`, `valor_z` y, en el paso final, `final`. `resaltados` = `((fila_de_la_tabla, columna),)`.

## 5. Interfaz

* **Captura** (`captura_lineal.py`): mismo patrón que la de transporte (barra, tabla editable,
  guardar/abrir, ejemplo, limpiar, Ctrl+Enter). Cada restricción tiene un selector ≤ ≥ = y la
  función objetivo se muestra en notación mientras se escribe (detecta errores de captura antes de
  resolver). Conserva lo escrito al cambiar dimensiones. Los errores se marcan en su celda. Límites de 10 variables
  y 10 restricciones (sección 5.3).
* **Visor**: tabla con la fila y columna del pivote en azul, el pivote en naranja, columna θ con las
  razones, resumen «Solución actual: x₁ = …, Z = …» y, con dos variables, la **región factible**
  (RF-16): restricciones numeradas, polígono, recta del objetivo (discontinua) por la solución
  actual, recorrido de vértices del Simplex y el óptimo en verde. Con una región no acotada se
  recorta con una caja y se avisa en el dibujo.
* **Ventana principal**: dos pantallas de captura (transporte, lineal) elegidas por la familia del
  método; la resolución y el reproductor son los mismos que en transporte.

## 6. Verificación

* Wyndor Glass (Hillier): x = (2, 6), Z = 36, precios sombra (0, 3/2, 1), calculado a mano.
* Casos especiales: minimización, no acotado, óptimos alternativos, degeneración por empate, Beale
  (ciclado), regla de Bland, ≥ con b = 0, rechazo de ≥ / = / b < 0, fracciones y decimales.
* **400 problemas aleatorios contra SciPy (HiGHS)**: mismo estado (óptimo / no acotado), mismo valor
  óptimo, solución factible con `c·x = Z`, y precios sombra iguales cuando el dual es único.
* **300 problemas** de dualidad fuerte (Σ yᵢbᵢ = Z) y holgura complementaria (yᵢ·sᵢ = 0).
* Interfaz: captura, resolución, tabla/pivote, región, minimización con 3 variables, no acotado,
  guardar/abrir y rechazo de archivos de otra familia.

## 7. Limitaciones y trabajo siguiente

* Dos Fases (restricciones ≥ y =, infactibilidad) aún no está implementado: hereda `Simplex` y
  reutiliza `Tabla`, `normalizar` y el visor.
* Los precios sombra son válidos mientras la base óptima no cambie (se indica en pantalla).
* Los problemas infactibles no se dan en esta variante (el origen siempre es factible); la
  infactibilidad se detectará en la Fase I de Dos Fases.
