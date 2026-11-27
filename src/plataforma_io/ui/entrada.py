"""Lectura y validación de los datos que el usuario escribe (sin dependencia de Qt)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from plataforma_io.motor.grafos.modelo import Grafo
from plataforma_io.motor.lineal.problema import ProblemaLineal
from plataforma_io.motor.modelos import a_fraccion, suma
from plataforma_io.motor.transporte.notacion import sub
from plataforma_io.motor.transporte.problema import ProblemaTransporte


@dataclass(frozen=True)
class ErrorCelda:
    """Error de captura asociado a una celda de la tabla (fila y columna base 0)."""

    fila: int
    columna: int
    mensaje: str


def interpretar_numero(texto: str) -> Fraction:
    """Convierte lo escrito a fracción exacta: acepta 5, -2, 2.5, 2,5 y 5/2.

    Lanza ``ValueError`` si el texto está vacío o no es un número finito.
    """
    limpio = texto.strip().replace(",", ".")
    if not limpio:
        raise ValueError("vacío")
    try:
        return a_fraccion(limpio)
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("no es un número") from exc


def leer_problema(
    textos: Sequence[Sequence[str]],
) -> tuple[ProblemaTransporte | None, list[ErrorCelda]]:
    """Construye un problema de transporte a partir de la tabla de captura.

    ``textos`` tiene (m + 1) filas y (n + 1) columnas: los costos ocupan las primeras m filas y
    n columnas; la última columna es la oferta de cada origen y la última fila es la demanda de
    cada destino. Devuelve ``(problema, [])`` o ``(None, errores)``.
    """
    m, n = len(textos) - 1, len(textos[0]) - 1
    errores: list[ErrorCelda] = []

    def leer(i: int, j: int, nombre: str, *, no_negativo: bool = False) -> Fraction | None:
        try:
            valor = interpretar_numero(textos[i][j])
        except ValueError:
            errores.append(
                ErrorCelda(i, j, f"{nombre}: escriba un número (por ejemplo 5, 2.5 o 5/2).")
            )
            return None
        if no_negativo and valor < 0:
            errores.append(ErrorCelda(i, j, f"{nombre}: no puede ser negativo."))
            return None
        return valor

    costos = [[leer(i, j, f"Costo de O{i + 1} a D{j + 1}") for j in range(n)] for i in range(m)]
    oferta = [leer(i, n, f"Oferta de O{i + 1}", no_negativo=True) for i in range(m)]
    demanda = [leer(m, j, f"Demanda de D{j + 1}", no_negativo=True) for j in range(n)]
    if errores:
        return None, errores

    problema = ProblemaTransporte.desde_numeros(
        [x for x in oferta if x is not None],
        [x for x in demanda if x is not None],
        [[x for x in fila if x is not None] for fila in costos],
    )
    if suma(problema.oferta) == 0:
        errores.append(ErrorCelda(0, n, "La oferta total debe ser mayor que cero."))
    if suma(problema.demanda) == 0:
        errores.append(ErrorCelda(m, 0, "La demanda total debe ser mayor que cero."))
    if errores:
        return None, errores
    return problema, []


def leer_problema_lineal(
    maximizar: bool,
    textos: Sequence[Sequence[str]],
    relaciones: Sequence[str],
) -> tuple[ProblemaLineal | None, list[ErrorCelda]]:
    """Construye un problema de programación lineal a partir de la tabla de captura.

    ``textos`` tiene (m + 1) filas y (n + 1) columnas: la fila 0 son los coeficientes de la
    función objetivo (su última columna no se usa); las filas 1…m son las restricciones, con los
    n coeficientes y, en la última columna, el lado derecho. ``relaciones`` trae ``<=``, ``>=`` o
    ``=`` por restricción. Los errores usan las coordenadas de la tabla (fila 0 = objetivo).
    """
    m, n = len(textos) - 1, len(textos[0]) - 1
    errores: list[ErrorCelda] = []

    def leer(i: int, j: int, nombre: str) -> Fraction | None:
        try:
            return interpretar_numero(textos[i][j])
        except ValueError:
            errores.append(
                ErrorCelda(i, j, f"{nombre}: escriba un número (por ejemplo 5, 2.5 o 5/2).")
            )
            return None

    objetivo = [
        leer(0, j, f"Coeficiente de x{sub(j + 1)} en la función objetivo") for j in range(n)
    ]
    filas = [
        [leer(i, j, f"Coeficiente de x{sub(j + 1)} en la restricción {i}") for j in range(n)]
        for i in range(1, m + 1)
    ]
    lados = [leer(i, n, f"Lado derecho de la restricción {i}") for i in range(1, m + 1)]
    if errores:
        return None, errores
    restricciones = [
        ([x for x in fila if x is not None], relaciones[k], lado)
        for k, (fila, lado) in enumerate(zip(filas, lados, strict=True))
    ]
    problema = ProblemaLineal.desde_numeros(
        maximizar, [x for x in objetivo if x is not None], restricciones
    )
    return problema, []


def leer_matriz_adyacencia(
    textos: Sequence[Sequence[str]],
    nombres: Sequence[str],
    dirigido: bool,
) -> tuple[Grafo | None, list[ErrorCelda]]:
    """Construye el grafo de una matriz de adyacencia con pesos (RF-22).

    Una celda vacía, ``∞`` o ``-`` significa «sin arista»; la diagonal se ignora. En un grafo no
    dirigido la matriz debe ser simétrica. Devuelve ``(grafo, [])`` o ``(None, errores)``.
    """
    n = len(textos)
    errores: list[ErrorCelda] = []
    pesos: list[list[Fraction | None]] = [[None] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            texto = textos[i][j].strip()
            if i == j or texto in ("", "∞", "-"):
                continue
            try:
                pesos[i][j] = interpretar_numero(texto)
            except ValueError:
                errores.append(
                    ErrorCelda(
                        i, j, f"({nombres[i]}, {nombres[j]}): escriba un número o deje vacío."
                    )
                )
    if not dirigido and not errores:
        for i in range(n):
            for j in range(i + 1, n):
                if pesos[i][j] != pesos[j][i]:
                    errores.append(
                        ErrorCelda(
                            j,
                            i,
                            f"({nombres[i]}, {nombres[j]}): en un grafo no dirigido la matriz debe "
                            "ser simétrica.",
                        )
                    )
    if errores:
        return None, errores
    try:
        return Grafo.desde_matriz(pesos, nombres, dirigido), []
    except ValueError as exc:  # pragma: no cover - ya validado arriba
        return None, [ErrorCelda(0, 0, str(exc))]
