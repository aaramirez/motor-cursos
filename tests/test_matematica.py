"""Fórmulas, enunciados numerados, referencias cruzadas y bloques de los libros de matemática."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import motor  # noqa: E402


def fuentes(tmp_path):
    return motor.Fuentes(figuras=tmp_path, labs=tmp_path)


# ---------- Fórmulas ----------

def test_formula_en_linea_se_protege_del_markdown():
    html = motor.md_a_html(r"Si $a_1 * b_2 < c$ entonces **sí**.")
    assert r'<span class="math">a_1 * b_2 &lt; c</span>' in html and "<b>sí</b>" in html


def test_dolares_que_no_son_formulas():
    html = motor.md_a_html(r"Cuesta $5 y $10. Escapado: \$3. Código: `B$2:B$9`.")
    assert 'class="math"' not in html
    assert "Cuesta $5 y $10." in html and "Escapado: $3." in html and "<code>B$2:B$9</code>" in html


def test_formula_en_bloque_y_en_una_linea():
    html = motor.md_a_html("Antes.\n\n$$\n\\int_0^1 x\\,dx = \\tfrac12\n$$\n\nDespués $$e^{i\\pi}+1=0$$")
    assert '<div class="math-display">\\int_0^1 x\\,dx = \\tfrac12</div>' in html
    assert "<p>Después" in html


def test_formula_en_bloque_en_todas_sus_formas():
    casos = [
        "Antes.\n\n$$\\begin{aligned}\na&=b\\\\\nc&=d\n\\end{aligned}$$\n\nDespués.",   # TeX pegado a los $$
        "Antes.\n\n$$\n\\begin{aligned}a&=b\\\\\nc&=d\\end{aligned}$$\n\nDespués.",     # cierra pegado
        "Antes.\n\n   $$\n   h^++f^-=h^-+f^+ ,\n   $$\n   Después.",                      # sangrada
        "Antes $$ a = b $$ y después.",                                                 # en medio del párrafo
    ]
    for texto in casos:
        html = motor.md_a_html(texto)
        assert 'class="math-display"' in html and "$$" not in html, texto
        assert "Antes" in html and "pués" in html


def test_formula_en_bloque_con_etiqueta_pegada():
    html = motor.md_a_html("$$x^2\n+1$$ {#eq:p}")
    assert '<div class="math-display" id="eq:p">' in html


def test_dolares_dobles_que_no_son_formulas():
    html = motor.md_a_html("El PID del shell: `echo $$`. Escapado: \\$\\$5.\n\nOtro párrafo con $$ suelto.")
    assert 'class="math' not in html and "<code>echo $$</code>" in html


def test_codigo_con_dolares_no_cambia():
    html = motor.md_a_html("```\n$x = 1\necho $x\n```")
    assert 'class="math' not in html


# ---------- Enunciados numerados y referencias ----------

LINEAS = [
    "## Continuidad",
    ':::definicion id="continua" nombre="función continua"',
    "$f$ es continua en $a$ si $\\lim_{x\\to a} f(x) = f(a)$.",
    ":::",
    ':::teorema id="bolzano" nombre="Bolzano"',
    "Si $f$ es continua en $[a,b]$ y $f(a)f(b)<0$, existe $c$ con $f(c)=0$.",
    ":::",
    ':::demostracion de="bolzano"',
    "Por bisección.",
    ":::",
    "Por el [@bolzano] y la [@continua], la ecuación [@eq:cubica] tiene raíz.",
    "",
    "$$",
    "x^3 - x - 1 = 0",
    "$$ {#eq:cubica}",
    "",
    ':::ejercicio id="ej-raiz" nivel="2"',
    "Encuentra un intervalo de longitud $1/4$ que contenga la raíz.",
    ":::",
    ":::pista",
    "Evalúa en $1$ y en $2$.",
    ":::",
    ":::solucion",
    "$[1{,}25;\\ 1{,}5]$.",
    ":::",
]


def test_enunciados_numerados_por_capitulo():
    html = motor.render_cuerpo(fuentes(Path(".")), LINEAS, [], num=motor.Numeracion(capitulo="3", archivo="03-x"))
    assert '<div class="enunciado enunciado-definicion" id="continua">' in html
    assert "<b>Definición 3.1</b> <span class=\"nombre\">(función continua)</span>" in html
    assert "<b>Teorema 3.2</b> <span class=\"nombre\">(Bolzano)</span>" in html
    assert "<b>Ejercicio 3.1</b>" in html and 'aria-label="Dificultad 2 de 3"' in html
    assert '<div class="math-display" id="eq:cubica">x^3 - x - 1 = 0\\tag{3.1}</div>' in html


def test_demostracion_pista_y_solucion_plegables():
    html = motor.render_cuerpo(fuentes(Path(".")), LINEAS, [])
    assert '<details class="demostracion"><summary>Demostración · <a class="ref" href="#bolzano">Teorema 2</a>' in html
    assert '<p class="qed" aria-hidden="true">∎</p></details>' in html
    assert '<details class="pista"><summary>Pista</summary>' in html
    assert '<details class="solucion"><summary>Solución</summary>' in html


def test_referencias_en_la_misma_pagina_sin_numeracion_externa():
    html = motor.render_cuerpo(fuentes(Path(".")), LINEAS, [])
    assert '<a class="ref" href="#bolzano">Teorema 2</a>' in html
    assert '<a class="ref" href="#continua">Definición 1</a>' in html
    assert '<a class="ref" href="#eq:cubica">(1)</a>' in html
    assert "\x02" not in html and "\x03" not in html


def test_referencias_entre_capitulos():
    num2 = motor.Numeracion(capitulo="2", archivo="02-limites")
    num3 = motor.Numeracion(capitulo="3", archivo="03-continuidad", refs=num2.refs, registro=num2.registro)
    h2 = motor.render_cuerpo(fuentes(Path(".")), ['Vimos el [@bolzano].'], [], num=num2)
    h3 = motor.render_cuerpo(fuentes(Path(".")), LINEAS, [], num=num3)
    h2 = motor.resolver_refs(h2, num2.refs, "02-limites")
    h3 = motor.resolver_refs(h3, num3.refs, "03-continuidad")
    assert '<a class="ref" href="03-continuidad.html#bolzano">Teorema 3.2</a>' in h2
    assert '<a class="ref" href="#bolzano">Teorema 3.2</a>' in h3
    titulos = [(r["etiqueta"], r["nombre"], r["archivo"]) for r in num3.registro]
    assert ("Definición 3.1", "función continua", "03-continuidad") in titulos
    assert ("Teorema 3.2", "Bolzano", "03-continuidad") in titulos


def test_referencia_desconocida_queda_marcada():
    html = motor.render_cuerpo(fuentes(Path(".")), ["Ver [@nada]."], [])
    assert '<span class="ref falta">[?nada]</span>' in html


def test_indice_de_enunciados():
    num = motor.Numeracion(capitulo="3", archivo="03-x")
    motor.render_cuerpo(fuentes(Path(".")), LINEAS, [], num=num)
    html = motor.indice_enunciados(num.registro)
    assert '<a href="03-x.html#bolzano"><b>Teorema 3.2</b> Bolzano</a>' in html


# ---------- Prompt para la IA ----------

def test_prompt_con_boton_copiar():
    html = motor.render_cuerpo(fuentes(Path(".")), [":::prompt", "Otro ejemplo", "Explícame el <teorema> con $f(x)=x^2$.",
                                                   ":::"], [])
    assert '<span class="tag">Prompt para la IA</span><h3>Otro ejemplo</h3>' in html
    assert "<pre><code>Explícame el &lt;teorema&gt; con $f(x)=x^2$.</code></pre>" in html
    assert 'class="copiar copiar-todo"' in html


# ---------- Página ----------

def curso(tmp_path):
    return motor.Curso(salida=tmp_path, nombre="C", marca="C", eyebrow="", pie="", prefijo="c-")


def test_katex_solo_en_paginas_con_formulas(tmp_path):
    con = motor.Pagina(slug="a", archivo="a", numero="1", corto="A", titulo="A",
                       contenido='<p><span class="math">x</span></p>')
    sin = motor.Pagina(slug="b", archivo="b", numero="2", corto="B", titulo="B", contenido="<p>x</p>")
    h_con, h_sin = motor.pagina_html(curso(tmp_path), con), motor.pagina_html(curso(tmp_path), sin)
    assert "katex.min.js" in h_con and "katex.min.css" in h_con and "katex" not in h_sin.lower()
    cabeza = h_con.split("</head>")[0]
    assert cabeza.index("GTM-KX76XF8R") < cabeza.index("katex.min.css") < cabeza.index("assets/style.css")
    assert 'integrity="sha384-' in cabeza


def test_lab_js_dibuja_las_formulas():
    js = (Path(motor.__file__).parent / "assets" / "lab.js").read_text(encoding="utf-8")
    assert "function renderMath(" in js and "katex.render(" in js


def test_regla_de_figuras_no_toca_el_svg_de_katex():
    # KaTeX dibuja la raíz con un <svg> dentro del pie de figura; la regla de tamaño de las figuras
    # (width:100%, height:auto) lo borraba.
    css = (Path(motor.__file__).parent / "assets" / "curso.css").read_text(encoding="utf-8")
    assert ".fig svg{" not in css
    assert ".fig svg:not(.katex svg){" in css


def _marcas_de_frame(opciones: str) -> list:
    # Corre la función frame de lab.js en Node con un contexto falso y devuelve los textos de las marcas.
    js = (Path(motor.__file__).parent / "assets" / "lab.js").read_text(encoding="utf-8")
    trozo = js[js.index("const short="):js.index("\n", js.index("const short="))]
    trozo += "\n" + js[js.index("function niceStep("):js.index("function curve(")]
    prueba = (
        "const tok=()=>'';const textos=[];"
        "const ctx=new Proxy({fillText:t=>textos.push(t)},{get:(o,k)=>k in o?o[k]:()=>{},set:()=>true});\n"
        + trozo + f"\nframe(ctx,400,300,{opciones});console.log(JSON.stringify(textos));"
    )
    r = subprocess.run(["node", "-e", prueba], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.skipif(shutil.which("node") is None, reason="sin Node")
def test_frame_acepta_un_formato_para_las_marcas():
    # Sin etiqueta: como siempre (punto decimal). Con etiqueta: la función del curso, p. ej. coma decimal.
    assert "0.5" in _marcas_de_frame("{x0:-1,x1:1,y0:-1,y1:1,sx:0.5,sy:0.5}")
    coma = _marcas_de_frame("{x0:-1,x1:1,y0:-1,y1:1,sx:0.5,sy:0.5,etiqueta:n=>String(n).replace('.',',')}")
    assert "0,5" in coma and "0.5" not in coma


@pytest.mark.skipif(shutil.which("node") is None, reason="sin Node")
def test_frame_ensancha_el_margen_si_una_marca_no_cabe():
    # Cada letra mide 6,6 px: «0.5» cabe en los 34 px de siempre; una marca de 5 letras (10⁻¹²) pide 40.
    js = (Path(motor.__file__).parent / "assets" / "lab.js").read_text(encoding="utf-8")
    trozo = js[js.index("const short="):js.index("\n", js.index("const short="))]
    trozo += "\n" + js[js.index("function niceStep("):js.index("function curve(")]
    prueba = (
        "const tok=()=>'';const ctx=new Proxy({measureText:t=>({width:6.6*t.length})},{get:(o,k)=>k in o?o[k]:()=>{},set:()=>true});\n"
        + trozo + "\nconst m=(w,o)=>{const F=frame(ctx,w,300,{x0:0,x1:1,y0:0,y1:1,sx:.5,sy:.5,...o});return [F.p.l,F.pw,F.X(0)];};"
        "console.log(JSON.stringify([m(400,{}),m(400,{etiqueta:()=>'12345'}),m(200,{etiqueta:()=>'x'.repeat(40)})]));"
    )
    r = subprocess.run(["node", "-e", prueba], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == [[34, 356, 34], [40, 350, 40], [50, 140, 50]]


def test_referencia_a_otro_capitulo_no_duplica_la_extension():
    # [@id] queda como \x03id\x03 tras numerar(). temario.py y medida pasan el archivo con «.html»; el enlace salía «02-x.html.html#id».
    refs = {"c02-def": ("Definición 2.1", "02-x.html")}
    for archivo in ("03-y.html", "03-y"):
        html = motor.resolver_refs("ver \x03c02-def\x03", refs, archivo)
        assert 'href="02-x.html#c02-def"' in html and ".html.html" not in html
    assert 'href="#c02-def"' in motor.resolver_refs("\x03c02-def\x03", refs, "02-x.html")
    assert 'href="#c02-def"' in motor.resolver_refs("\x03c02-def\x03", {"c02-def": ("D", "02-x")}, "02-x.html")
    reg = [{"capitulo": "2", "archivo": "02-x.html", "id": "c02-def", "etiqueta": "Definición 2.1", "nombre": ""}]
    assert 'href="02-x.html#c02-def"' in motor.indice_enunciados(reg)


def test_demostracion_con_un_solo_cuadro_final():
    def pinta(t):
        return motor.render_cuerpo(fuentes(Path(".")), t.split("\n"), [])

    for fin in (r"Listo. $\blacksquare$", "Listo. ∎", r"Listo $$a=b.\quad\blacksquare$$", "Listo $$\na=b.\\ \\blacksquare\n$$"):
        html = pinta(f":::demostracion\nPrimero.\n\n{fin}\n:::")
        assert "blacksquare" not in html and html.count("∎") == 1 and "Listo" in html, fin
        assert "quad" not in html
    # En medio del texto o fuera de una demostración no se toca
    assert "blacksquare" in pinta(":::demostracion\nCaso 1. $\\blacksquare$\n\nCaso 2.\n:::")
    assert "blacksquare" in pinta("Fin. $\\blacksquare$")
