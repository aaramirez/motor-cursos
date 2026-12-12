import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import motor  # noqa: E402
from motor.markdown import html_a_md  # noqa: E402

BASE = "https://aaramirez.github.io/x/01-uno.html"


def _md(lineas, tmp_path, archivos=None):
    for nombre, texto in (archivos or {}).items():
        (tmp_path / nombre).write_text(texto, encoding="utf-8")
    f = motor.Fuentes(figuras=tmp_path, labs=tmp_path)
    return html_a_md(motor.render_cuerpo(f, lineas, [], motor.Textos()), BASE)


def test_prosa_listas_tablas_y_formulas(tmp_path):
    md = _md(["## Sección", "Texto **fuerte**, *suave*, `código`, $x^2$ y [un enlace](otra.html).", "",
              "- uno", "- dos", "", "1. a", "2. b", "", "| A | B |", "|---|---|", "| 1 | x |", "",
              "$$", "a+b", "$$"], tmp_path)
    assert "## Sección" in md
    assert ("Texto **fuerte**, *suave*, `código`, $x^2$ y "
            "[un enlace](https://aaramirez.github.io/x/otra.html).") in md
    assert "- uno\n- dos" in md and "1. a\n2. b" in md
    assert "| A | B |\n|---|---|\n| 1 | x |" in md
    assert "$$\na+b\n$$" in md


def test_comandos_conservan_los_rotulos_de_cada_sistema(tmp_path):
    md = _md(["```", "# Windows (PowerShell)", "ipconfig", "# macOS y Linux", "ifconfig", "```"], tmp_path)
    assert "```\n# Windows (PowerShell)\nipconfig\n\n# macOS y Linux\nifconfig\n```" in md
    assert "Copiar" not in md


def test_bloques_del_curso_sin_lo_interactivo(tmp_path):
    lineas = [":::analogia", "Como un almacén.", ":::",
              ':::diagrama id="01-diagrama-1"', "Las dos caras.", ":::",
              ':::lab id="01-lab-1"', "Mueve el control", "Mira qué cambia.", ":::",
              ':::practica donde="terminal"', "Lista archivos", "Corre el comando.", "", "Qué observar: la lista.", ":::",
              ":::pruebate", "- ¿Qué es? :: Una cosa.", ":::",
              ":::investiga", "- ¿Qué es un GHz? :: Pista: busca «hercio».", ":::"]
    md = _md(lineas, tmp_path, {"01-diagrama-1.svg": "<svg><text>dentro</text></svg>",
                                "01-lab-1.html": '<input type="range"><script>let a=1;</script>'})
    assert "> **Imagínalo así.** Como un almacén." in md
    assert "*Diagrama: Las dos caras.* ([ver el diagrama](https://aaramirez.github.io/x/01-uno.html#01-diagrama-1))" in md
    assert "> **Laboratorio interactivo: Mueve el control**" in md and "#01-lab-1" in md
    assert "### Práctica (en la terminal): Lista archivos" in md and "Qué observar: la lista." in md
    assert "- **¿Qué es?**\n  Respuesta: Una cosa." in md
    assert "1. ¿Qué es un GHz?\n   Pista: busca «hercio»." in md
    assert "dentro" not in md and "let a" not in md


def test_cada_pagina_deja_su_md_y_los_indices_del_curso(tmp_path):
    cfg = motor.Curso(salida=tmp_path, nombre="Curso X", marca="X", eyebrow="", prefijo="x-",
                      url="https://aaramirez.github.io/x/")
    p = motor.Pagina(slug="uno", archivo="01-uno", numero="01", corto="Uno", titulo="El <b>uno</b>",
                     lede="Entrada.", rotulo="CAPÍTULO 01 DE 2", contenido="<section><h2>A</h2><p>Hola.</p></section>",
                     etapa=1)
    motor.escribir_assets(cfg, *motor.datos_navegacion([p], [[1, "Parte 1 · Base"]]))
    portada = motor.portada_html(cfg, "<p>Inicio</p>", "", "", "Un curso.")
    html = motor.pagina_html(cfg, p)
    assert 'href="01-uno.md" download' in html and 'href="curso-completo.md" download' in html
    assert 'href="llms.txt"' in portada
    md = (tmp_path / "01-uno.md").read_text(encoding="utf-8")
    assert md.startswith('---\ntitulo: "El uno"\ncurso: "Curso X"\nposicion: "Capítulo 01 de 2"\n'
                         "url: https://aaramirez.github.io/x/01-uno.html\n")
    assert "# El uno\n\n*Entrada.*\n\n> Versión en Markdown" in md and "## A\n\nHola." in md
    llms = (tmp_path / "llms.txt").read_text(encoding="utf-8")
    assert llms.startswith("# Curso X\n\n> Un curso.") and "## Parte 1 · Base" in llms
    assert "- [01. Uno](https://aaramirez.github.io/x/01-uno.md)" in llms
    completo = (tmp_path / "curso-completo.md").read_text(encoding="utf-8")
    assert "# El uno" in completo and "titulo:" not in completo


def test_sin_assets_no_se_escribe_markdown(tmp_path):
    cfg = motor.Curso(salida=tmp_path / "otro", nombre="N", marca="M", eyebrow="E", prefijo="y-")
    html = motor.pagina_html(cfg, motor.Pagina(slug="a", archivo="a", numero="", corto="A", titulo="A"))
    assert "descargas" not in html and not (tmp_path / "otro").exists()
