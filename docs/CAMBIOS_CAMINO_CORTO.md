# Módulo de Camino más corto (Dijkstra y Floyd-Warshall): cambios y justificación

Referencia funcional: documento «Diseño y análisis de proyecto – SS», sección 6.5 (método), RF-21
(editar grafos de forma interactiva), RF-22 (importar desde matriz de adyacencia), RF-23 (Dijkstra:
«etiquetas, nodos permanentes y ruta final»), RF-24 (Floyd-Warshall: «matriz de distancias en cada
iteración»), la sección 5.3 (hasta 30 nodos) y la sección 10.3 (disposición de la pantalla de
resolución).

## 1. Alcance

| Método | Qué resuelve | Pesos |
|---|---|---|
| Dijkstra | Ruta más corta entre un origen y un destino | No negativos (con negativos rechaza y remite a Floyd-Warshall) |
| Floyd-Warshall | Distancias mínimas entre todos los pares; ruta opcional entre dos nodos | Cualquiera, mientras no haya ciclos negativos (si los hay, los detecta y se detiene) |

Ambos admiten grafos dirigidos y no dirigidos. El editor, la matriz de adyacencia, el guardado y el
visor se construyeron **compartidos para toda la familia de grafos**, de modo que Kruskal, Prim y
Flujo máximo solo tendrán que agregar su algoritmo.

## 2. Archivos

| Archivo | Tipo | Propósito |
|---|---|---|
| `motor/grafos/modelo.py` | Ampliado | `origen`/`destino`, posiciones (solo para dibujar, no cuentan en la igualdad), adyacencia, matriz de adyacencia, persistencia, nombres A, B, …, AA |
| `motor/grafos/base.py` | Ampliado | Validación de extremos y construcción del `estado` común de grafos |
| `motor/grafos/dijkstra.py`, `floyd_warshall.py` | Reescritos | Algoritmos con un paso por decisión |
| `motor/registro.py`, `motor/ejemplos.py` | Modificados | Ambos métodos implementados; ejemplos |
| `ui/grafo_editable.py` | Nuevo | Modelo del editor, sin Qt (nodos, aristas, reglas) |
| `ui/widgets/lienzo_grafo.py` | Nuevo | Dibujo del grafo y editor con ratón |
| `ui/pantallas/captura_grafo.py`, `dialogo_matriz.py` | Nuevos | Pantalla de captura y diálogo de matriz |
| `ui/visores/grafo.py` | Nuevo | Visor: red resaltada + tabla de etiquetas o matriz |
| `ui/entrada.py`, `ui/ventana_principal.py`, `ui/visores/__init__.py` | Modificados | Lectura validada de la matriz, tercera pantalla de captura, visor por familia |
| `tests/motor/test_camino_mas_corto.py`, `tests/ui/test_grafo_editable.py`, `tests/ui/test_interfaz.py` | Nuevos / modificado | 27, 7 y 9 pruebas |

**Por qué `origen` y `destino` van dentro de `Grafo`:** el contrato del proyecto es que cada método
recibe «un problema». El camino más corto, el flujo máximo (fuente y sumidero) y Prim (nodo
inicial) necesitan nodos distinguidos; ponerlos en el modelo mantiene `info.clase(problema)` y la
ventana principal sin casos especiales.

**Por qué las posiciones están en el modelo pero fuera de la igualdad:** el visor interpreta solo
el `estado` de cada paso (regla de la arquitectura), y el estado necesita saber dónde dibujar cada
nodo. `compare=False` garantiza que la posición no afecte a ningún cálculo ni comparación.

## 3. Dijkstra (`dijkstra.py`)

* **Etiquetas**: `d(v)` provisional (∞ al inicio, 0 en el origen) y previo `p(v)`.
* **Iteración**: se hace permanente el nodo no permanente de menor etiqueta finita y se relajan sus
  aristas hacia nodos no permanentes: `d(w) ← mín(d(w), d(u) + w(u,w))`. Cada comparación se escribe
  con sus números y su resultado («mejora», «no mejora» o «igual»).
* **Fin**: al hacer permanente el destino (su etiqueta ya es óptima) o cuando todas las etiquetas
  restantes son ∞ (no hay camino, con aviso).
* **Desempates visibles**: etiquetas iguales → el primero en la lista de nodos; si una arista
  empata con la etiqueta actual se conserva el previo y se informa que existe otra ruta de igual
  longitud. Con aristas paralelas se usa el menor peso.
* **Ruta final**: se reconstruye con los previos y se muestra la suma por tramos
  (`9 + 2 + 9 = 20`).
* **Validación**: origen y destino obligatorios y existentes; pesos negativos rechazados con un
  mensaje que indica Floyd-Warshall.

## 4. Floyd-Warshall (`floyd_warshall.py`)

* `D⁰` (0 en la diagonal, menor peso entre cada par, ∞ si no hay arista) y una matriz `siguiente`
  para reconstruir rutas. Un paso por nodo intermedio `k` con las celdas que mejoran, cada una con
  su comparación (`d(B,C) = mín(3, d(B,A) + d(A,C)) = mín(3, 4 + (−2)) = 2`); se listan hasta 25 por
  paso para mantener legibles los grafos grandes.
* **Ciclo de peso negativo**: si alguna `d(i,i)` se vuelve negativa, se detiene, informa los nodos
  involucrados y devuelve `TipoSolucion.NO_ACOTADA` (las distancias mínimas no están definidas). Un
  peso negativo en un grafo **no dirigido** es en sí mismo un ciclo negativo (ida y vuelta).
* Origen y destino son **opcionales**: si se eligen, el resultado incluye la ruta y su distancia.

## 5. Interfaz

* **Editor interactivo (RF-21)** con cuatro herramientas: *Mover* (arrastrar nodos), *Nodo* (clic en
  espacio vacío), *Arista* (clic en origen y luego destino, o arrastrar; pide el peso) y *Eliminar*.
  Doble clic: renombrar un nodo, editar el peso de una arista o crear un nodo. Casilla *Dirigido*
  (al pasar a no dirigido se unen las aristas opuestas conservando el menor peso). Límite de 30
  nodos, nombres únicos de hasta 8 caracteres, sin lazos ni aristas duplicadas. Las aristas
  dirigidas opuestas se dibujan separadas.
* **Matriz de adyacencia (RF-22)**: diálogo n × n que parte del grafo actual (también sirve para
  editarlo); celda vacía o ∞ = sin arista, diagonal ignorada, en no dirigidos exige simetría y marca
  las celdas con error.
* **Visor**: a la izquierda la red (nodos permanentes en verde, el actual en naranja, provisionales
  en azul con su `d`, árbol de previos en azul, aristas evaluadas en naranja discontinuo y ruta final
  en verde grueso, con marcas de origen y destino); a la derecha la tabla `Nodo | d(v) | p(v) |
  Estado` o la matriz `D^k` con la fila y columna `k` en azul y las celdas que mejoran en naranja.
* **Guardar y abrir**: el mismo formato JSON, con posiciones, dirección, origen y destino; se rechazan
  archivos de otra familia y grafos de más de 30 nodos.

## 6. Verificación

* Referencias: red clásica de seis nodos (A→E = 20 por A-C-F-E) y red dirigida con arista negativa.
* Casos especiales: destino igual al origen, sin camino (también en dirigidos), empates, aristas
  paralelas, fracciones y pesos cero, ciclo negativo, pares sin camino en Floyd.
* **Contra NetworkX**: 1 000 grafos aleatorios para Dijkstra (distancia y validez de la ruta),
  600 con pesos negativos para Floyd-Warshall (matriz completa, ruta reconstruida y detección del
  ciclo negativo, con más de 50 casos de cada tipo) y 300 donde ambos algoritmos deben coincidir.
* Interfaz con ratón real: crear nodos, conectar por clics y por arrastre, mover, eliminar,
  renombrar, editar peso; matriz de adyacencia; guardar y abrir.
* 171 pruebas aprobadas, `ruff` y `mypy` sin errores.

## 7. Limitaciones

* El editor no deshace acciones; la herramienta *Eliminar* es inmediata.
* Con muchos nodos (30) las etiquetas `d = …` y los pesos pueden solaparse; los nodos se pueden
  reubicar con *Mover* antes de resolver.
* Kruskal, Prim y Flujo máximo siguen pendientes; usarán esta misma captura y visor.
