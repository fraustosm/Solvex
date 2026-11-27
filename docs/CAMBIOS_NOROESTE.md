# Revisión de la Esquina Noroeste: cambios y justificación

## Qué se revisó
El algoritmo (`motor/transporte/noroeste.py`), sus textos, la captura de datos y la pantalla de
resolución. La lógica numérica era correcta: asignación `min(oferta, demanda)`, `m + n − 1` celdas
básicas y celdas sin ciclos (ahora comprobado con 1 000 problemas aleatorios, con ceros incluidos).
El método ya es O(m + n), por lo que no hay optimización de rendimiento que hacer.

## Errores corregidos
| Error | Corrección |
|---|---|
| Si se agotaba la última oferta junto con una demanda que **no** era la última (columnas restantes con demanda 0), la explicación decía «se agotan la última oferta y la última demanda», lo cual era falso. | Mensaje específico: las columnas restantes tienen demanda 0 y recibirán asignaciones 0. |
| Una asignación 0 por oferta o demanda nula no se explicaba. | Se indica que se conserva como celda básica (degeneración). |
| Al abrir un archivo con más de 10 orígenes o destinos, el selector se limitaba a 10 pero la tabla se construía con el tamaño del archivo: dimensiones inconsistentes. | `establecer_datos` rechaza el problema con un mensaje claro y la tabla no se modifica. |

## Mejoras de experiencia de usuario
* **Notación matemática** como en Vogel: `x₁₁ = min(a₁′, b₁′) = min(20, 10) = 10` y la actualización
  `a₁′ = 20 − 10 = 10; b₁′ = 10 − 10 = 0`, en lugar de prosa. Así los dos métodos se leen igual.
* **Paso 1** incluye el modelo `min Z = ΣΣ cᵢⱼxᵢⱼ …` y un resumen del método; los orígenes o destinos
  ficticios se marcan con `*` también en los textos (antes solo en la tabla).
* **Resumen** lista cada `xᵢⱼ` con su `cᵢⱼ` y aclara que el método no considera los costos.
* **Atajos**: ← y → recorren los pasos, Inicio y Fin saltan al primero y al último; Ctrl+Enter
  resuelve desde la captura.

## Refactorización
`motor/transporte/notacion.py` reúne lo que compartían ambos métodos (subíndices, nombres `O3`/`D4*`,
texto del modelo); Vogel dejó de tener copias propias. El texto de las explicaciones cambió, pero la
estructura de los pasos y las claves de `estado` no, por lo que el visor y las pruebas previas siguen
valiendo.

## Verificación
96 pruebas aprobadas (5 nuevas), `ruff` y `mypy` sin errores.
