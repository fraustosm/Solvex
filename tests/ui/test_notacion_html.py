"""Pruebas de la notación matemática tipográfica (sin Qt)."""

from plataforma_io.ui.notacion_html import (
    FAMILIA_GRAFOS,
    FAMILIA_LINEAL,
    FAMILIA_TRANSPORTE,
    a_html,
)


def test_subindices_y_variables_en_cursiva():
    assert a_html("x₁ + s₂") == "<i>x</i><sub>1</sub> + <i>s</i><sub>2</sub>"
    assert a_html("x₁₂ = 5") == "<i>x</i><sub>12</sub> = 5"
    assert a_html("aᵢ′ y bⱼ′") == "<i>a</i><sub><i>i</i></sub>′ y <i>b</i><sub><i>j</i></sub>′"
    assert a_html("cᵢⱼ·xᵢⱼ") == ("<i>c</i><sub><i>ij</i></sub>·<i>x</i><sub><i>ij</i></sub>")


def test_sumatoria_queda_recta_con_subindice():
    assert a_html("Σᵢ Σⱼ cᵢⱼ") == (
        "Σ<sub><i>i</i></sub> Σ<sub><i>j</i></sub> <i>c</i><sub><i>ij</i></sub>"
    )


def test_superindices_y_potencias():
    assert a_html("D⁰ y D²") == "<i>D</i><sup>0</sup> y <i>D</i><sup>2</sup>"
    assert a_html("D^5") == "<i>D</i><sup>5</sup>"


def test_funciones_y_letras_griegas():
    assert a_html("p(O3) = 14 − 0") == "<i>p</i>(O3) = 14 − 0"
    assert a_html("d(B) = mín(∞, d(A) + w(A,B))") == (
        "<i>d</i>(B) = mín(∞, <i>d</i>(A) + <i>w</i>(A,B))"
    )
    assert a_html("θ* y δ = 3") == "<i>θ</i>* y <i>δ</i> = 3"


def test_fracciones_con_numerador_y_denominador():
    assert a_html("x = 3/2", FAMILIA_LINEAL) == "x = <sup>3</sup>&#8260;<sub>2</sub>"
    assert a_html("(27/10) / (3/10)", FAMILIA_TRANSPORTE) == (
        "(<sup>27</sup>&#8260;<sub>10</sub>) / (<sup>3</sup>&#8260;<sub>10</sub>)"
    )
    assert a_html("−1/2") == "−<sup>1</sup>&#8260;<sub>2</sub>"


def test_en_redes_las_barras_no_son_fracciones():
    assert a_html("S→A: 12/16", FAMILIA_GRAFOS) == "S→A: 12/16"


def test_objetivo_z_y_w_solo_en_programacion_lineal():
    assert a_html("Z = 36 y W′ = 0", FAMILIA_LINEAL) == "<i>Z</i> = 36 y <i>W</i>′ = 0"
    assert a_html("Nodo Z", FAMILIA_GRAFOS) == "Nodo Z"
    assert a_html("Fase I · W", FAMILIA_TRANSPORTE) == "Fase I · W"


def test_no_se_tocan_las_palabras_ni_los_numeros_sueltos():
    texto = "Se agota la oferta de O1: se pasa a la columna siguiente. Costo 12, 2.5 y 10/3x."
    esperado = "Se agota la oferta de O1: se pasa a la columna siguiente. Costo 12, 2.5 y 10/3x."
    assert a_html(texto, FAMILIA_TRANSPORTE) == esperado


def test_saltos_de_linea_y_sangria_se_conservan():
    assert a_html("1) Primera\n   p(O1) = 2") == "1) Primera<br>&nbsp;&nbsp;&nbsp;<i>p</i>(O1) = 2"


def test_escapa_el_html_del_texto():
    assert a_html("a < b & c > d") == "a &lt; b &amp; c &gt; d"
    assert "<script>" not in a_html("<script>x₁</script>")


def test_explicacion_real_del_simplex_se_tipografia_sin_romperse():
    from plataforma_io.motor.ejemplos import lineal_clasico
    from plataforma_io.motor.lineal.simplex import Simplex

    pasos = Simplex(lineal_clasico()).resolver().pasos
    for paso in pasos:
        resultado = a_html(paso.explicacion, FAMILIA_LINEAL)
        assert resultado.count("<i>") == resultado.count("</i>")
        assert resultado.count("<sub>") == resultado.count("</sub>")
        assert resultado.count("<sup>") == resultado.count("</sup>")
    assert "<i>x</i><sub>1</sub>" in a_html(pasos[0].explicacion, FAMILIA_LINEAL)
