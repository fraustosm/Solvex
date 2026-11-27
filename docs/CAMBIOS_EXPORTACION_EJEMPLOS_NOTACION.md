# Exportación, ejemplos precargados y notación tipográfica: cambios y justificación

Referencias del documento de diseño: RF-03 (ejemplos predefinidos), RF-07 («exportar el procedimiento
completo; se genera un archivo PDF con todos los pasos y la solución») y la sección 10 (pantalla de
resolución). Se agregan tres capacidades que comparten la pantalla de resolución y las de captura.

## 1. Ejemplos precargados

**Qué hay.** Cada uno de los nueve métodos tiene entre 4 y 8 ejemplos (55 en total) en
`motor/biblioteca.py`, cada uno con nombre, enunciado, resultado esperado **y** el tipo de solución y el
valor del objetivo que el método debe producir. Cubren los casos de referencia (Wyndor, Taha, Hillier,
CLRS) y los casos especiales: desbalanceo, degeneración, empates, no acotado, infactible, redundancia,
ciclo negativo, grafos no conexos, cancelación de flujo y fracciones.

**Por qué en el motor y con el resultado incluido.** La biblioteca es Python puro (sin Qt), igual que
el resto del motor, y al llevar el valor esperado se verifica sola: una prueba recorre los 55 ejemplos,
los resuelve y comprueba que el resultado coincide con lo que anuncian. Así un cambio en un algoritmo
que altere un ejemplo se detecta de inmediato, y el texto «Resultado esperado» que ve la persona nunca
queda desactualizado. El primer ejemplo de cada método es el clásico que ya cargaba el botón, de modo
que `cargar_ejemplo()` sigue funcionando igual.

**Interfaz.** El botón «Cargar ejemplo» de las tres capturas es ahora un menú «Ejemplos» (con el
enunciado de cada uno en la ayuda emergente). Al elegir uno se cargan los datos y aparece bajo la tabla
un panel con su enunciado y el resultado esperado. El panel se oculta si la persona edita un dato o
pulsa «Limpiar», porque dejaría de describir lo que hay en pantalla.

## 2. Notación matemática tipográfica

**Decisión de diseño.** Se descartó LaTeX/MathML (exigiría una dependencia pesada, como matplotlib o un
motor web, que complica el empaquetado de la aplicación de escritorio). En su lugar,
`ui/notacion_html.py` convierte el texto de los pasos en el subconjunto de HTML que entiende Qt:

| Antes (texto) | Ahora (tipografía) |
|---|---|
| `x₁`, `s₂`, `x₁₂` | variable en cursiva con subíndice real |
| `aᵢ′`, `cᵢⱼ`, `Σᵢ` | subíndices en cursiva; `Σ` recta |
| `D⁰`, `D^5` | superíndice real |
| `p(O3)`, `d(B)`, `w(A,B)`, `θ`, `δ` | símbolos de función y letras griegas en cursiva |
| `3/2`, `(27/10) / (3/10)` | fracción con numerador elevado y denominador bajado |
| `Z`, `W′` | función objetivo en cursiva (solo en programación lineal) |

Las reglas solo tocan patrones matemáticos inequívocos y dependen de la familia del método: en redes,
`12/16` es «flujo/capacidad» y no se convierte en fracción; y en grafos `Z` o `W` son nombres de nodos, no
la función objetivo. El módulo no depende de Qt y se prueba aparte (11 pruebas, incluida la comprobación
de que todas las etiquetas HTML de los pasos reales quedan balanceadas).

**Dónde se aplica.** Panel de explicación de cada paso, resumen «Solución actual», modelo de la función
objetivo y enunciados de los ejemplos, el PDF y las imágenes exportadas, y las celdas de las tablas del
Simplex y de transporte mediante un delegado (`ui/widgets/delegado_html.py`), de modo que `3/2` también
se ve como fracción dentro de la tabla. El texto plano original se conserva (`texto_explicacion()`,
`texto_modelo()`, `texto_resumen()`) para copiar, probar y exportar.

## 3. Exportar el procedimiento (RF-07)

**Menú «Exportar»** en la barra de la pantalla de resolución (y Ctrl+P para el PDF):

* **PDF del procedimiento completo.** Tamaño Carta con portada (título, fecha, datos del problema,
  resultado, avisos y contenido), y un bloque por paso: título, captura del visor (tabla, red o
  gráfica) y explicación con la notación tipográfica. Pie con el método y el número de página. El texto
  es vectorial (se puede buscar y copiar) y las capturas se toman al doble de la resolución de pantalla.
* **Imagen PNG del paso actual** y **imágenes PNG de todos los pasos** (`paso_01.png`, …): una figura por
  paso con título, visor y explicación, de 1600 px de ancho.

**Cómo está hecho.** `ui/exportacion.py` reutiliza el visor que ya muestra el paso (se pasa por el
reproductor, se captura y al terminar se regresa al paso en que estaba la persona), de modo que lo
exportado es exactamente lo que se ve. La paginación del PDF es propia: no parte un bloque entre páginas
si cabe entero en una nueva, y un texto más largo que una página continúa en la siguiente. Los errores de
escritura (carpeta inexistente, sin permisos) se muestran en un aviso; cancelar el cuadro de archivo no
hace nada. La exportación está en la capa de interfaz porque depende de los visores; la regla
«`servicios` no importa `ui`» se mantiene.

## 4. Errores encontrados y corregidos en el camino

* Al cargar un grafo nuevo (por ejemplo, otro ejemplo de Floyd-Warshall) los selectores de origen y
  destino conservaban la elección del grafo anterior, de modo que podía quedar «origen B, destino
  ninguno» y el sistema pedía completar la ruta: ahora al cargar un grafo solo vale la selección que
  trae. Lo detectó la prueba que recorre todos los ejemplos.
* El render de alta resolución del PDF fallaba con la ventana visible (firma de `render` en PySide6);
  las pruebas con la ventana sin mostrar no lo cubrían, por lo que se agregó una prueba con la ventana
  visible.

## 5. Verificación

* 55 ejemplos: cada uno se carga desde el menú, se resuelve por la interfaz y devuelve el tipo de
  solución y el objetivo anunciados; el panel se oculta al editar o limpiar.
* Los nueve métodos se exportan a PDF (legible, con el nombre del método en la primera página y al menos
  dos páginas); se prueba el contenido (portada, «Paso 6 de 6», número de página), la imagen de un paso, las
  imágenes de todos los pasos, la cancelación, el error de escritura y la ventana visible.
* Rendimiento: un PDF de Floyd-Warshall con 30 nodos y 32 pasos se genera en unos 1,5 s.
* 297 pruebas aprobadas, `ruff` y `mypy` sin errores.

## 6. Limitaciones

* Las fracciones tipográficas dentro de una línea de texto usan numerador y denominador reducidos (no
  una barra a tamaño completo): es la limitación del HTML de Qt frente a un motor de ecuaciones.
* En el PDF cada paso ocupa normalmente una página, porque el visor se imprime a ancho completo.
* Las celdas de las tablas de grafos y de las tablas del editor no usan el delegado tipográfico.
