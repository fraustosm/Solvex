# Módulo de Árbol de expansión mínima (Kruskal y Prim): cambios y justificación

Referencia funcional: documento «Diseño y análisis de proyecto – SS», sección 6.6 (método), RF-25
(Kruskal: «se distinguen aristas evaluadas, aceptadas y descartadas, con peso acumulado») y RF-26
(Prim: «se muestra el árbol en crecimiento y la arista elegida en cada paso»).

## 1. Alcance

Ambos algoritmos resuelven el árbol (o bosque) de expansión mínima de un grafo **no dirigido** con
pesos de cualquier signo, y comparten el editor de grafos, la matriz de adyacencia, el guardado y el
visor del módulo de Camino más corto. Un grafo dirigido se rechaza con un mensaje claro: el árbol de
expansión mínima no está definido para ellos.

## 2. Archivos

| Archivo | Tipo | Propósito |
|---|---|---|
| `motor/grafos/arbol.py` | Nuevo | Base común: validación (no dirigido) y paso final con peso total |
| `motor/grafos/kruskal.py`, `prim.py` | Reescritos | Los algoritmos con un paso por decisión |
| `motor/registro.py`, `motor/ejemplos.py` | Modificados | Ambos implementados; ejemplo clásico de siete nodos (peso 39) |
| `ui/visores/grafo.py` | Ampliado | Tabla de aristas (Kruskal), tabla de candidatas (Prim), peso acumulado, colores por componente |
| `ui/widgets/lienzo_grafo.py` | Ampliado | Estilos «aristas descartadas» y colores de componentes |
| `ui/pantallas/captura_grafo.py` | Modificado | Configuración por método: Kruskal sin origen ni destino; Prim con nodo inicial; sin casilla «Dirigido» |
| `tests/motor/test_arbol_expansion.py`, `tests/ui/test_interfaz.py` | Nuevo / modificado | 21 pruebas del motor y 4 de interfaz |

## 3. Kruskal

* Ordena las aristas por peso con un orden **estable**: a igual peso se respeta el orden de captura
  (criterio visible en el primer paso).
* Un paso por arista evaluada, con los componentes actuales: se **acepta** si une componentes
  distintos (se unen y se suma su peso: `Peso acumulado = 10 + 6 = 16`) o se **descarta** si sus
  extremos ya están en el mismo componente (cerraría un ciclo); los lazos se descartan siempre y las
  aristas paralelas quedan resueltas por el mismo criterio.
* Se detiene al aceptar `n − 1` aristas (las restantes quedan «pendientes» en la tabla); si se agota
  la lista antes, el grafo no es conexo y el resultado es un **bosque** con aviso.

## 4. Prim

* Nodo inicial: el elegido por el usuario o, si no hay, el primero de la lista (se indica).
* Cada paso lista las **aristas candidatas** (un extremo dentro del árbol y otro fuera), marca la de
  menor peso y suma su peso; los empates se resuelven con la primera arista capturada y se explican.
* Con un grafo no conexo solo se cubre la componente del nodo inicial; se informa cuántas
  componentes tiene el grafo y qué nodos quedaron fuera.

## 5. Interfaz

* **Kruskal**: las componentes se colorean (una por componente con más de un nodo), las aristas
  aceptadas van en verde grueso, las descartadas en rojo punteado y la evaluada en naranja. A la
  derecha, la lista ordenada con `#`, arista, peso y estado, y arriba el peso acumulado y las
  aristas aceptadas de `n − 1`.
* **Prim**: los nodos del árbol en verde (el recién agregado en naranja), las aristas del árbol en
  verde y las candidatas en naranja discontinuo; la tabla de candidatas marca la elegida con ✔.
* La pantalla de captura se adapta al método (por ejemplo, oculta destino en Prim, oculta origen y
  destino en Kruskal y deshabilita «Dirigido»; si el grafo cargado es dirigido, se unifica en no
  dirigido conservando el menor peso).

## 6. Verificación

* Ejemplo clásico de siete nodos: peso 39 con ambos algoritmos (aristas A-D, C-E, D-F, A-B, B-E, E-G).
* Casos especiales: empates, lazos, aristas paralelas, un solo nodo, pesos negativos, fracciones,
  grafo no conexo (bosque), nodo inicial de Prim y rechazo de grafos dirigidos.
* **Contra NetworkX**: 1 000 grafos aleatorios (con y sin conexión, pesos negativos y paralelas):
  mismo peso total en Kruskal y Prim, mismo número de componentes, y el resultado es realmente un
  árbol (conexo, sin ciclos y con n − 1 aristas, comprobado con unión-búsqueda).
* Interfaz: ambos métodos con su tabla, resaltados, camino de captura y aviso de bosque.
* 190 pruebas aprobadas, `ruff` y `mypy` sin errores.

## 7. Limitaciones

* Los pesos negativos se admiten (ambos algoritmos son correctos con ellos), pero el visor no
  distingue las aristas negativas con un color propio.
* Flujo máximo sigue pendiente; reutilizará esta misma captura y visor.
