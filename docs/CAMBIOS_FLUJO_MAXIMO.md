# Módulo de Flujo máximo (Edmonds-Karp): cambios y justificación

Referencia funcional: documento «Diseño y análisis de proyecto – SS», sección 6.7 (método) y RF-27:
«se muestran la red residual, cada camino aumentante, el flujo por arista y el corte mínimo».
Con este módulo los seis métodos del proyecto (nueve algoritmos) quedan implementados.

## 1. Alcance

Red **dirigida** con capacidades no negativas (el peso de cada arista), una fuente y un sumidero
distintos. Admite aristas paralelas, aristas opuestas (`u→v` y `v→u`), lazos (se ignoran: no pueden
llevar flujo útil), capacidades 0 y fracciones. Una red no dirigida se rechaza con un mensaje que
explica que cada arista no dirigida equivale a dos dirigidas opuestas.

## 2. Archivos

| Archivo | Tipo | Propósito |
|---|---|---|
| `motor/grafos/flujo_maximo.py` | Reescrito | Algoritmo, red residual y corte mínimo |
| `motor/registro.py`, `motor/ejemplos.py` | Modificados | Implementado; ejemplo de CLRS (flujo 23) |
| `ui/visores/flujo.py` | Nuevo | Panel con la red de flujo y la red residual |
| `ui/visores/grafo.py` | Modificado | Elige entre la vista general y el panel de flujo según el `estado` |
| `ui/widgets/lienzo_grafo.py` | Modificado | Etiquetas de arista propias (`f/c`), estilo por arista y estilos de saturación y corte |
| `ui/pantallas/captura_grafo.py` | Modificado | Configuración del flujo: fuente y sumidero obligatorios, dirigido forzado, «Capacidad» |
| `tests/motor/test_flujo_maximo.py`, `tests/ui/test_interfaz.py`, `tests/motor/test_registro_y_esqueletos.py` | Nuevo / modificados | 11 pruebas del motor y 4 de interfaz; se retiró la prueba de esqueletos, ya sin esqueletos |

## 3. Algoritmo

* **Red residual**: por cada arista `u→v` con flujo `f` y capacidad `c`, un arco `u→v` con `c − f` y
  un arco `v→u` con `f` (cancelar flujo). Los arcos de aristas distintas entre el mismo par de nodos
  se suman, de modo que la búsqueda trabaja sobre la red residual neta estándar.
* **Camino aumentante**: búsqueda en anchura desde la fuente, con los vecinos en el orden de la lista
  de nodos (desempate visible); por tanto, el camino con **menos aristas**, lo que acota las
  iteraciones (garantía de Edmonds-Karp). La explicación lista cada nivel de la búsqueda con el arco
  y la capacidad residual que descubrió cada nodo.
* **Cuello de botella** `δ = mín{capacidades residuales del camino}` y reparto de `δ` entre las
  aristas reales: primero se usa la capacidad remanente de las aristas en el sentido del camino y,
  si hace falta, se **cancela** flujo de las aristas opuestas. Ese reparto se calcula **antes** de
  aplicarlo, así el paso de búsqueda ya muestra qué aristas avanzan y cuáles se cancelan.
* **Terminación y corte mínimo**: cuando el sumidero no es alcanzable, los nodos alcanzables desde la
  fuente forman `S*` y el resto `T*`. Las aristas de `S*` a `T*` son el corte y su capacidad es igual
  al valor del flujo (teorema del flujo máximo y corte mínimo), con la suma desglosada
  (`12 + 7 + 4 = 23`) y el flujo final por arista.
* Todo con `Fraction`; un sumidero inalcanzable da flujo 0 con aviso.

## 4. Pasos e interfaz

* Un paso de **datos**; por iteración, un paso de **búsqueda** (niveles, camino, capacidades
  residuales, δ) y uno de **aumento** (flujo anterior → nuevo por arista, aristas saturadas, valor
  acumulado); y un paso final con el flujo máximo, el corte y el flujo por arista.
* El panel muestra **dos redes lado a lado**: la red con `flujo/capacidad` en cada arista (verde: el
  camino que avanza; naranja: arista cuyo flujo se cancela; rojo: arista saturada; azul: con flujo)
  y la **red residual** con las capacidades remanentes (los arcos que solo existen por cancelación,
  en azul). Al final, `S*` en azul, `T*` en rosa y las aristas del corte en rojo discontinuo, con el
  valor del flujo y la capacidad del corte sobre las redes.
* La captura de este método fuerza «Dirigido» (si el grafo cargado era no dirigido, se vuelve
  dirigido), pide «Fuente» y «Sumidero» y habla de «Capacidad» en lugar de «Peso».

## 5. Verificación

* Referencia: red de CLRS, flujo máximo 23 y corte `{A→C, D→C, D→T}` de capacidad 23.
* Casos especiales: camino con arco hacia atrás (cancelación real, encontrado por búsqueda y fijado
  como prueba), sin camino, aristas paralelas/opuestas/lazos, capacidades fraccionarias y cero,
  validación (no dirigido, fuente = sumidero, capacidad negativa).
* **1 000 redes aleatorias contra NetworkX**: mismo flujo máximo (más de 300 con flujo positivo) y,
  en cada una, se comprueban las propiedades: `0 ≤ f ≤ c`, conservación en nodos intermedios,
  balance neto de fuente y sumidero igual al valor, capacidad del corte igual al flujo, aristas del
  corte saturadas y aristas contrarias sin flujo.
* 202 pruebas aprobadas, `ruff` y `mypy` sin errores.

## 6. Limitaciones

* Con redes de muchos nodos las etiquetas `f/c` pueden solaparse; se pueden reubicar los nodos con
  la herramienta *Mover* antes de resolver.
* Una arista no dirigida cargada para este método se interpreta como dirigida en el sentido en que
  se creó; para modelar capacidad en ambos sentidos hay que crear las dos aristas.
