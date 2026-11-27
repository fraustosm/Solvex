"""Tabla del Simplex con fracciones exactas y pivoteo de Gauss-Jordan (reutilizable en Dos Fases).

Convención: la fila 0 es la función objetivo escrita como ``Z′ − Σ cⱼxⱼ = 0`` (para maximizar), es
decir, guarda ``−cⱼ`` en las columnas de variables y el valor de ``Z′`` en la última columna. Las
filas 1…m son las restricciones; la última columna es el lado derecho. ``base[i]`` es el índice de
la variable básica de la restricción ``i`` (fila ``i + 1``).
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

Fila = list[Fraction]


@dataclass
class Tabla:
    nombres: tuple[str, ...]
    filas: list[Fila]
    base: list[int]

    @property
    def n_columnas(self) -> int:
        return len(self.nombres)

    @property
    def n_restricciones(self) -> int:
        return len(self.base)

    def lado_derecho(self, i: int) -> Fraction:
        return self.filas[i + 1][-1]

    def valor_objetivo(self) -> Fraction:
        return self.filas[0][-1]

    def valores(self) -> list[Fraction]:
        """Valor de cada variable: el lado derecho si es básica y 0 si no lo es."""
        v = [Fraction(0)] * self.n_columnas
        for i, j in enumerate(self.base):
            v[j] = self.lado_derecho(i)
        return v

    def instantanea(self) -> tuple[tuple[Fraction, ...], ...]:
        """Copia inmutable de la tabla, para guardar en el estado de un paso."""
        return tuple(tuple(f) for f in self.filas)

    def pivotear(self, fila: int, columna: int) -> list[tuple[int, Fraction]]:
        """Pivotea en la restricción ``fila`` y la columna ``columna``.

        Devuelve las operaciones aplicadas a las demás filas como ``(índice_de_fila_en_la_tabla,
        factor)``, donde la operación es ``F_r ← F_r − factor·F_pivote`` (la fila 0 es el objetivo).
        """
        r = fila + 1
        pivote = self.filas[r][columna]
        if pivote == 0:
            raise ZeroDivisionError("El elemento pivote no puede ser 0.")
        self.filas[r] = [x / pivote for x in self.filas[r]]
        operaciones: list[tuple[int, Fraction]] = []
        for k, actual in enumerate(self.filas):
            if k == r:
                continue
            factor = actual[columna]
            if factor == 0:
                continue
            self.filas[k] = [a - factor * b for a, b in zip(actual, self.filas[r], strict=True)]
            operaciones.append((k, factor))
        self.base[fila] = columna
        return operaciones

    def eliminar_fila(self, fila: int) -> None:
        """Quita la restricción ``fila`` (por ejemplo, una restricción redundante)."""
        del self.filas[fila + 1]
        del self.base[fila]

    def eliminar_columnas(self, columnas: set[int]) -> None:
        """Quita columnas de variables; ninguna puede ser básica."""
        if any(j in columnas for j in self.base):
            raise ValueError("No se puede eliminar una columna básica.")
        conservadas = [j for j in range(self.n_columnas) if j not in columnas]
        nuevo = {j: k for k, j in enumerate(conservadas)}
        self.nombres = tuple(self.nombres[j] for j in conservadas)
        self.filas = [[f[j] for j in conservadas] + [f[-1]] for f in self.filas]
        self.base = [nuevo[j] for j in self.base]


def resolver_sistema(matriz: list[list[Fraction]], derecha: list[Fraction]) -> list[Fraction]:
    """Resuelve ``matriz · y = derecha`` (cuadrada y no singular) por Gauss-Jordan exacto."""
    n = len(matriz)
    a = [[*fila, derecha[i]] for i, fila in enumerate(matriz)]
    for c in range(n):
        p = next(i for i in range(c, n) if a[i][c] != 0)
        a[c], a[p] = a[p], a[c]
        pivote = a[c][c]
        a[c] = [x / pivote for x in a[c]]
        for i in range(n):
            if i != c and a[i][c] != 0:
                f = a[i][c]
                a[i] = [x - f * y for x, y in zip(a[i], a[c], strict=True)]
    return [a[i][n] for i in range(n)]
