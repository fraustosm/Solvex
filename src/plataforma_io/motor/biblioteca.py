"""Biblioteca de ejemplos precargados por método (RF-03).

Cada ejemplo trae su enunciado, el resultado esperado en palabras y, para poder verificarlo con
pruebas automáticas, el tipo de solución y el valor del objetivo que debe producir el método.
El primer ejemplo de cada método es el «clásico» que carga el botón por omisión.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from plataforma_io.motor.ejemplos import (
    grafo_arbol,
    grafo_dijkstra,
    grafo_floyd,
    grafo_flujo,
    lineal_clasico,
    lineal_dos_fases,
    transporte_clasico,
)
from plataforma_io.motor.grafos.modelo import Arista, Grafo, disposicion_circular
from plataforma_io.motor.lineal.problema import ProblemaLineal
from plataforma_io.motor.modelos import TipoSolucion
from plataforma_io.motor.transporte.problema import ProblemaTransporte

F = Fraction


@dataclass(frozen=True)
class Ejemplo:
    """Un problema listo para cargar, con su enunciado y el resultado que debe obtenerse."""

    nombre: str
    descripcion: str
    problema: Any  # ProblemaTransporte | ProblemaLineal | Grafo
    esperado: str
    tipo: TipoSolucion
    objetivo: Fraction | None


# ---------------------------------------------------------------------------- constructores
def _grafo(
    nodos: str | list[str],
    aristas: list[tuple[str, str, Any]],
    dirigido: bool = False,
    origen: str | None = None,
    destino: str | None = None,
) -> Grafo:
    nodos_t = tuple(nodos)
    return Grafo(
        nodos_t,
        tuple(Arista(o, d, F(w)) for o, d, w in aristas),
        dirigido,
        origen,
        destino,
        posiciones=disposicion_circular(len(nodos_t)),
    )


def _transporte(
    oferta: list[Any], demanda: list[Any], costos: list[list[Any]]
) -> ProblemaTransporte:
    return ProblemaTransporte.desde_numeros(oferta, demanda, costos)


def _lp(maximizar: bool, c: list[Any], restr: list[tuple[list[Any], str, Any]]) -> ProblemaLineal:
    return ProblemaLineal.desde_numeros(maximizar, c, restr)


_B = TipoSolucion.BASICA_FACTIBLE
_OPT, _NOACOT, _INFACT = TipoSolucion.OPTIMA, TipoSolucion.NO_ACOTADA, TipoSolucion.INFACTIBLE
_CAMINO, _ARBOL, _FLUJO = TipoSolucion.CAMINO, TipoSolucion.ARBOL, TipoSolucion.FLUJO

# ------------------------------------------------------------------------------ transporte
_TAHA = _transporte(
    [15, 25, 10], [5, 15, 15, 15], [[10, 2, 20, 11], [12, 7, 9, 20], [4, 14, 16, 18]]
)
_DEST_FICT = _transporte([20, 30], [10, 10, 10], [[1, 2, 3], [4, 5, 6]])
_ORIG_FICT = _transporte([10], [6, 8], [[1, 2]])
_DEGENERADO = _transporte([10, 20, 30], [10, 20, 30], [[2, 3, 1], [5, 4, 8], [5, 6, 8]])
_IGUALES = _transporte([4, 6], [3, 7], [[2, 2], [2, 2]])
_FRACCIONES = _transporte(["5/2", "7/2"], [3, "1.5", "3/2"], [[1, 2, 3], [4, 5, 6]])
_CUATRO = _transporte(
    [30, 40, 20, 10],
    [25, 25, 30, 20],
    [[8, 6, 10, 9], [9, 12, 13, 7], [14, 9, 16, 5], [3, 8, 11, 12]],
)


def _ej_transporte(
    nombre: str, descripcion: str, problema: ProblemaTransporte, esperado: str, z: int
) -> Ejemplo:
    return Ejemplo(nombre, descripcion, problema, esperado, _B, F(z))


NOROESTE = (
    _ej_transporte(
        "Problema clásico balanceado",
        "3 orígenes y 4 destinos con oferta = demanda = 50.",
        transporte_clasico(),
        "Z = 500 con 6 celdas básicas; sin degeneración.",
        500,
    ),
    _ej_transporte(
        "Ejemplo de la bibliografía (Taha 5.3-1)",
        "Costos 10 2 20 11 / 12 7 9 20 / 4 14 16 18.",
        _TAHA,
        "Z = 520 con 6 celdas básicas (la Esquina Noroeste ignora los costos).",
        520,
    ),
    _ej_transporte(
        "Oferta mayor que demanda (destino ficticio)",
        "La oferta (50) excede la demanda (30): se agrega un destino ficticio con costos 0.",
        _DEST_FICT,
        "Destino ficticio con demanda 20; Z = 90; solución degenerada.",
        90,
    ),
    _ej_transporte(
        "Demanda mayor que oferta (origen ficticio)",
        "La demanda (14) excede la oferta (10): se agrega un origen ficticio con costos 0.",
        _ORIG_FICT,
        "Origen ficticio con oferta 4; Z = 14.",
        14,
    ),
    _ej_transporte(
        "Agotamiento simultáneo (degeneración)",
        "Cada oferta coincide con una demanda: al agotarse fila y columna a la vez queda un 0.",
        _DEGENERADO,
        "Z = 340; 5 celdas básicas, dos de ellas con asignación 0 (degenerada).",
        340,
    ),
    _ej_transporte(
        "Costos iguales",
        "Todos los costos valen 2: cualquier solución factible cuesta lo mismo.",
        _IGUALES,
        "Z = 20 (10 unidades × costo 2).",
        20,
    ),
    _ej_transporte(
        "Fracciones y decimales",
        "Oferta y demanda con 5/2, 7/2, 1.5 y 3/2; el resultado es exacto.",
        _FRACCIONES,
        "Z = 21, con asignaciones fraccionarias exactas.",
        21,
    ),
    _ej_transporte(
        "Problema de 4 × 4 (comparar con Vogel)",
        "Costos con diferencias grandes entre filas: la Esquina Noroeste queda lejos del óptimo.",
        _CUATRO,
        "Z = 1060 (Vogel obtiene 790 con los mismos datos).",
        1060,
    ),
)

VOGEL = (
    _ej_transporte(
        "Problema clásico balanceado",
        "El mismo problema que en la Esquina Noroeste: Vogel debe mejorar la solución inicial.",
        transporte_clasico(),
        "Z = 425 (menor que 500, el de la Esquina Noroeste); solución degenerada.",
        425,
    ),
    _ej_transporte(
        "Ejemplo de la bibliografía (Taha 5.3-1)",
        "Costos 10 2 20 11 / 12 7 9 20 / 4 14 16 18.",
        _TAHA,
        "Z = 475 (valor publicado); la Esquina Noroeste da 520.",
        475,
    ),
    _ej_transporte(
        "Destino ficticio y empates de penalización",
        "Oferta 50, demanda 30: hay empate de penalizaciones entre D1, D2 y D3.",
        _DEST_FICT,
        "Z = 90; se explican los criterios de desempate.",
        90,
    ),
    _ej_transporte(
        "Origen ficticio",
        "Una sola fila y un origen ficticio: sin penalizaciones, se asigna el remanente.",
        _ORIG_FICT,
        "Z = 14.",
        14,
    ),
    _ej_transporte(
        "Agotamiento simultáneo (degeneración)",
        "Fila y columna se agotan a la vez: se elimina solo la línea elegida y queda un 0.",
        _DEGENERADO,
        "Z = 300 (la Esquina Noroeste da 340); solución degenerada.",
        300,
    ),
    _ej_transporte(
        "Costos iguales: empates por todos lados",
        "Todas las penalizaciones valen 0 y hay empates de costo.",
        _IGUALES,
        "Z = 20; los desempates se explican paso a paso.",
        20,
    ),
    _ej_transporte(
        "Fracciones y decimales",
        "Oferta y demanda con 5/2, 7/2, 1.5 y 3/2; el resultado es exacto.",
        _FRACCIONES,
        "Z = 21.",
        21,
    ),
    _ej_transporte(
        "Problema de 4 × 4 (comparar con la Esquina Noroeste)",
        "Costos con diferencias grandes entre filas.",
        _CUATRO,
        "Z = 790 (la Esquina Noroeste da 1060 con los mismos datos).",
        790,
    ),
)

# ---------------------------------------------------------------------------------- lineal
_CHVATAL = _lp(True, [5, 4, 3], [([2, 3, 1], "<=", 5), ([4, 1, 2], "<=", 11), ([3, 4, 2], "<=", 8)])
_MINIMIZAR = _lp(False, [-1, -1], [([1, 2], "<=", 4), ([3, 1], "<=", 6)])
_NO_ACOTADO = _lp(True, [1, 1], [([1, -1], "<=", 4)])
_ALTERNATIVOS = _lp(True, [1, 1], [([1, 1], "<=", 4), ([1, 0], "<=", 3)])
_BEALE = _lp(
    True,
    ["3/4", -20, "1/2", -6],
    [(["1/4", -8, -1, 9], "<=", 0), (["1/2", -12, "-1/2", 3], "<=", 0), ([0, 0, 1, 0], "<=", 1)],
)


def _ej(nombre: str, descripcion: str, problema: Any, esperado: str, tipo: TipoSolucion,
        z: Any = None) -> Ejemplo:  # fmt: skip
    return Ejemplo(nombre, descripcion, problema, esperado, tipo, None if z is None else F(z))


SIMPLEX = (
    _ej("Wyndor Glass (Hillier)", "Maximizar con tres restricciones ≤.", lineal_clasico(),
        "x = (2, 6), Z = 36; precios sombra (0, 3/2, 1).", _OPT, 36),
    _ej("Problema de tres variables (Chvátal)", "Maximizar 5x₁ + 4x₂ + 3x₃.", _CHVATAL,
        "x = (2, 0, 1), Z = 13.", _OPT, 13),
    _ej("Minimización", "Minimizar −x₁ − x₂: se convierte a maximizar Z′ = −Z.", _MINIMIZAR,
        "x = (8/5, 6/5), Z = −14/5.", _OPT, F(-14, 5)),
    _ej("Solución no acotada", "Maximizar x₁ + x₂ con x₁ − x₂ ≤ 4: la columna entrante no tiene "
        "coeficientes positivos.", _NO_ACOTADO, "Solución no acotada, con aviso.", _NOACOT),
    _ej("Óptimos alternativos", "La restricción x₁ + x₂ ≤ 4 es paralela al objetivo.",
        _ALTERNATIVOS, "Z = 4 con aviso de óptimos alternativos.", _OPT, 4),
    _ej("Degeneración y ciclado (Beale)", "Con Dantzig puro este problema cicla; se activa la "
        "regla de Bland.", _BEALE, "Z = 5/4 y aviso de degeneración.", _OPT, F(5, 4)),
)  # fmt: skip

_DIETA = _lp(False, [2, 3], [([1, 1], ">=", 4), ([1, 3], ">=", 6)])
_INFACTIBLE = _lp(True, [1], [([1], "<=", 1), ([1], ">=", 2)])
_NO_ACOTADO_DF = _lp(True, [1, 1], [([1, -1], ">=", 1)])
_REDUNDANTE = _lp(True, [1, 2], [([1, 1], "=", 2), ([2, 2], "=", 4)])
_IGUALDAD_NEG = _lp(True, [3, 1], [([-1, 0], "<=", -2), ([1, 1], "=", 5)])

DOS_FASES = (
    _ej("Terapia de radiación (Hillier)", "Minimizar con restricciones ≤, = y ≥ a la vez.",
        lineal_dos_fases(), "x = (15/2, 9/2), Z = 21/4; la Fase I necesita 3 iteraciones.", _OPT,
        F(21, 4)),
    _ej("Problema de la dieta", "Minimizar 2x₁ + 3x₂ con dos requerimientos mínimos (≥).", _DIETA,
        "x = (3, 1), Z = 9.", _OPT, 9),
    _ej("Problema infactible", "x₁ ≤ 1 y x₁ ≥ 2 no pueden cumplirse a la vez.", _INFACTIBLE,
        "La Fase I termina con W* = 1 > 0: infactible, con aviso.", _INFACT),
    _ej("No acotado en la Fase II", "Maximizar x₁ + x₂ con x₁ − x₂ ≥ 1.", _NO_ACOTADO_DF,
        "Solución no acotada en la Fase II.", _NOACOT),
    _ej("Restricción redundante", "x₁ + x₂ = 2 y 2x₁ + 2x₂ = 4 son la misma restricción.",
        _REDUNDANTE, "Z = 4; la restricción 2 se elimina por redundante.", _OPT, 4),
    _ej("Lado derecho negativo con igualdad", "−x₁ ≤ −2 equivale a x₁ ≥ 2; además x₁ + x₂ = 5.",
        _IGUALDAD_NEG, "x = (5, 0), Z = 15.", _OPT, 15),
    _ej("Solo restricciones ≤ (se omite la Fase I)", "El mismo problema de Wyndor Glass.",
        lineal_clasico(), "Z = 36; no hacen falta variables artificiales.", _OPT, 36),
)  # fmt: skip

# ---------------------------------------------------------------------------------- grafos
_PESOS_FRAC = Grafo(
    ("A", "B", "C"),
    (Arista("A", "B", F(1, 3)), Arista("B", "C", F(0)), Arista("A", "C", F(1, 2))),
    False,
    "A",
    "C",
    posiciones=disposicion_circular(3),
)

DIJKSTRA = (
    _ej("Red clásica de seis nodos", "Ruta de A a E en una red no dirigida.", grafo_dijkstra(),
        "Distancia 20 por A → C → F → E.", _CAMINO, 20),
    _ej("Red dirigida (sentido único)", "Las aristas solo se recorren en su sentido.",
        _grafo("ABC", [("A", "B", 2), ("B", "C", 2), ("C", "A", 1)], True, "A", "C"),
        "Distancia 4 por A → B → C (C→A no se usa al revés).", _CAMINO, 4),
    _ej("Empate entre dos rutas", "Dos rutas de la misma longitud de A a D.",
        _grafo("ABCD", [("A", "B", 1), ("A", "C", 1), ("B", "D", 1), ("C", "D", 1)],
               False, "A", "D"),
        "Distancia 2; los pasos explican el empate.", _CAMINO, 2),
    _ej("Pesos fraccionarios y cero", "Pesos 1/3, 1/2 y 0.", _PESOS_FRAC,
        "Distancia 1/3 por A → B → C.", _CAMINO, F(1, 3)),
    _ej("Origen igual al destino", "La ruta de A a A.",
        _grafo("AB", [("A", "B", 3)], False, "A", "A"),
        "Distancia 0; la ruta es solo A.", _CAMINO, 0),
    _ej("Sin camino", "El nodo C no se alcanza desde A.",
        _grafo("ABC", [("A", "B", 1)], False, "A", "C"),
        "No existe camino (d = ∞) y se avisa.", _CAMINO),
)  # fmt: skip

FLOYD = (
    _ej("Red dirigida con arista negativa", "Ruta B → D con un tramo de peso −2.", grafo_floyd(),
        "d(B,D) = 4 por B → A → C → D.", _CAMINO, 4),
    _ej("Ciclo de peso negativo", "El ciclo A → B → C → A pesa −1.",
        _grafo("ABC", [("A", "B", 1), ("B", "C", -3), ("C", "A", 1)], True),
        "Se detecta el ciclo negativo y se detiene con aviso.", _NOACOT),
    _ej("Grafo no conexo", "Dos componentes: {A, B} y {C, D}.",
        _grafo("ABCD", [("A", "B", 2), ("C", "D", 5)], False),
        "Los pares entre componentes quedan en ∞.", _CAMINO),
    _ej("Red no dirigida con ruta consultada", "Ruta de A a D con la opción de ruta.",
        _grafo("ABCD", [("A", "B", 1), ("B", "C", 2), ("C", "D", 3), ("A", "D", 10)],
               False, "A", "D"),
        "Distancia 6 por A → B → C → D.", _CAMINO, 6),
)  # fmt: skip

_EMPATES = [("B", "C", 1), ("A", "B", 1), ("A", "C", 1)]
_NEG_PAR = [("A", "B", 5), ("A", "B", -2), ("B", "C", -1)]

KRUSKAL = (
    _ej("Red clásica de siete nodos", "Árbol de expansión mínima de 6 aristas.", grafo_arbol(),
        "Peso 39: A-D, C-E, D-F, A-B, B-E, E-G.", _ARBOL, 39),
    _ej("Grafo no conexo (bosque)", "Dos componentes: se obtiene un bosque con aviso.",
        _grafo("ABCD", [("A", "B", 1), ("C", "D", 2)]),
        "Peso 3 y aviso «no es conexo».", _ARBOL, 3),
    _ej("Empates de peso", "Triángulo con tres aristas de peso 1: se respeta el orden de captura.",
        _grafo("ABC", _EMPATES), "Peso 2: B-C y A-B; A-C se descarta por ciclo.", _ARBOL, 2),
    _ej("Pesos negativos y aristas paralelas", "Dos aristas A-B (5 y −2) y una B-C de −1.",
        _grafo("ABC", _NEG_PAR), "Peso −3 (usa la arista de −2 y descarta la de 5).", _ARBOL, -3),
)  # fmt: skip

PRIM = (
    _ej("Red clásica de siete nodos", "El mismo grafo que en Kruskal, partiendo de A.",
        grafo_arbol(), "Peso 39 (otro orden de aristas, el mismo peso mínimo).", _ARBOL, 39),
    _ej("Grafo no conexo", "Prim solo cubre la componente del nodo inicial.",
        _grafo("ABCD", [("A", "B", 1), ("C", "D", 2)], origen="A"),
        "Peso 1 y aviso de bosque.", _ARBOL, 1),
    _ej("Empates de peso", "Triángulo con tres aristas de peso 1: gana la primera capturada.",
        _grafo("ABC", _EMPATES), "Peso 2; el desempate se explica.", _ARBOL, 2),
    _ej("Pesos negativos", "Triángulo con pesos −2, 3 y −1.",
        _grafo("ABC", [("A", "B", -2), ("B", "C", 3), ("A", "C", -1)]), "Peso −3.", _ARBOL, -3),
)  # fmt: skip

FLUJO_MAXIMO = (
    _ej("Red de CLRS", "Seis nodos y nueve aristas: el ejemplo de referencia de la bibliografía.",
        grafo_flujo(), "Flujo 23; corte A→C, D→C y D→T con capacidad 23.", _FLUJO, 23),
    _ej("Sin camino de la fuente al sumidero", "El sumidero está desconectado.",
        _grafo("STX", [("S", "X", 5)], True, "S", "T"), "Flujo 0, con aviso.", _FLUJO, 0),
    _ej("Capacidades fraccionarias y cero", "Capacidades 5/2, 3/2 y una arista de capacidad 0.",
        Grafo(("S", "A", "T"), (Arista("S", "A", F(5, 2)), Arista("A", "T", F(3, 2)),
                                Arista("S", "T", F(0))), True, "S", "T",
              posiciones=disposicion_circular(3)),
        "Flujo 3/2.", _FLUJO, F(3, 2)),
    _ej("Aristas paralelas y opuestas", "S→T dos veces (2 y 3), S→A y A→S, A→T.",
        _grafo("STA", [("S", "T", 2), ("S", "T", 3), ("S", "A", 4), ("A", "S", 1), ("A", "T", 4)],
               True, "S", "T"), "Flujo 9.", _FLUJO, 9),
    _ej("Camino con cancelación de flujo", "Un camino aumentante usa un arco hacia atrás y retira "
        "flujo previo.",
        _grafo("SABCDT", [("S", "A", 2), ("S", "D", 2), ("S", "T", 2), ("A", "B", 2), ("A", "C", 2),
                          ("A", "D", 1), ("B", "T", 2), ("C", "B", 2), ("C", "T", 2),
                          ("D", "B", 2), ("D", "C", 1)], True, "S", "T"),
        "Flujo 6; algún paso cancela flujo.", _FLUJO, 6),
)  # fmt: skip

EJEMPLOS_DE: dict[str, tuple[Ejemplo, ...]] = {
    "noroeste": NOROESTE,
    "vogel": VOGEL,
    "simplex": SIMPLEX,
    "dos_fases": DOS_FASES,
    "dijkstra": DIJKSTRA,
    "floyd_warshall": FLOYD,
    "kruskal": KRUSKAL,
    "prim": PRIM,
    "flujo_maximo": FLUJO_MAXIMO,
}


def ejemplos_de(clave: str) -> tuple[Ejemplo, ...]:
    """Ejemplos del método ``clave`` (tupla vacía si no tiene)."""
    return EJEMPLOS_DE.get(clave, ())
