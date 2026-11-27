# Arquitectura

## Capas

1. **Motor** (`plataforma_io.motor`): Python puro. Cada método recibe un problema y produce una
   `Solucion` con una lista de `Paso`. No conoce la interfaz ni Qt.
2. **Servicios** (`plataforma_io.servicios`): persistencia en archivos JSON y, más adelante,
   exportación a PDF o imagen.
3. **Presentación** (`plataforma_io.ui`): PySide6. Reproduce la lista de pasos; no contiene lógica
   matemática.

## Modelo de pasos

Un `Paso` contiene `indice`, `titulo`, `explicacion`, `estado` (diccionario con la estructura de
datos completa en ese instante) y `resaltados` (elementos que la interfaz debe destacar). La
interfaz no recalcula nada: el visor de cada familia interpreta las claves de `estado`.

Convención de claves de `estado` para transporte: `costos`, `oferta`, `demanda`, `asignaciones`
(diccionario `(fila, columna) -> cantidad`), `oferta_restante`, `demanda_restante`,
`filas_agotadas`, `columnas_agotadas`, `ficticio_origen`, `ficticio_destino`. Vogel agrega `penalizaciones_filas`,
`penalizaciones_columnas` (tuplas; `None` en las líneas ya eliminadas), `linea_seleccionada`
(`("fila", i)` / `("columna", j)` / `None`) e `iteracion`; el visor dibuja la fila y columna de
penalización solo si esas claves existen.

Convención de claves de `estado` para programación lineal (Simplex): `nombres`, `base`, `tabla`
(tuplas de `Fraction`; la fila 0 es la función objetivo), `razones`, `columna_pivote`,
`fila_pivote`, `etiqueta_z`, `n_originales`, `punto`, `recorrido`, `region` (solo con 2 variables),
`objetivo`, `valor_z`, `nombre_obj` (`Z` o `W`), `fase` (1, 2 o `None`), `artificiales` y `final`. `resaltados` trae `(fila_de_la_tabla, columna)` del pivote.

Convención de claves de `estado` para grafos: `nodos`, `aristas` (`(origen, destino, peso)`),
`dirigido`, `posiciones`, `origen`, `destino` y las de resaltado: `etiquetas` y `previos` (Dijkstra),
`permanentes`, `actual`, `aristas_evaluadas`, `aristas_camino`, `camino`, `matriz`, `k` y `cambios`
(Floyd-Warshall) y `final`. `Grafo` lleva `origen` y `destino` (partida y llegada, fuente y sumidero)
y `posiciones` solo para dibujar. Kruskal y Prim agregan `aristas_arbol`, `aristas_descartadas`,
`lista_aristas` (`(u, v, peso, estado)`), `componentes`, `peso_acumulado`, `nodos_arbol`, `candidatas` y
`elegida`. Flujo máximo agrega `flujos`, `capacidades`, `residual` (`(u, v, capacidad, hacia_adelante)`),
`indices_adelante`, `indices_atras`, `delta`, `valor_flujo`, `corte_s`, `aristas_corte` y
`capacidad_corte`. El editor (`ui/grafo_editable.py`, `ui/widgets/lienzo_grafo.py`) y
el visor (`ui/visores/grafo.py`) son comunes a todos los métodos de grafos.

## Cómo agregar un método

1. Crear la clase en `motor/<familia>/`, heredando de la clase base de la familia (o de `Metodo`).
2. Implementar `validar()` (lista de `ErrorValidacion`) y `resolver()` (devuelve `Solucion`).
3. Generar un `Paso` por cada operación relevante, con título y explicación en español.
4. Registrarlo en `motor/registro.py` y, si ya funciona, agregar un ejemplo en `motor/ejemplos.py`.
5. Crear (o reutilizar) su visor en `ui/visores/` y asociarlo en `crear_visor`.
6. Escribir pruebas en `tests/motor/` con casos de referencia (bibliografía) y casos especiales.

## Ejemplos, notación y exportación

* `motor/biblioteca.py` guarda los ejemplos precargados por método (`Ejemplo`: nombre, enunciado,
  problema, resultado esperado, tipo y objetivo); una prueba verifica que cada uno da lo que anuncia.
* `ui/notacion_html.py` convierte el texto de los pasos en HTML con tipografía matemática (cursivas,
  subíndices, superíndices y fracciones). La interfaz conserva siempre el texto plano original.
* `ui/exportacion.py` genera el PDF y las imágenes a partir del visor que muestra cada paso; vive en
  `ui` porque depende de los visores.

## Captura de datos

La lectura y validación de lo que escribe el usuario está en `ui/entrada.py` (sin Qt, con pruebas
propias). Acepta enteros, decimales (con punto o coma) y fracciones, y devuelve errores por celda.
La pantalla `ui/pantallas/captura_transporte.py` solo dibuja la tabla y delega en ese módulo.
Para un método nuevo de otra familia, crear su pantalla de captura con el mismo patrón y
conectar su señal en `ventana_principal.py`.

## Aritmética exacta

Todos los datos numéricos se convierten con `a_fraccion` y se muestran con `formatear`. No usar
`float` en el motor, para que las tablas coincidan con las que se obtienen a mano.
