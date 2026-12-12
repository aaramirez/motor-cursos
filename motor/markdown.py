"""Cada página en Markdown, para leerla con un asistente de IA: <archivo>.md, curso-completo.md y llms.txt.

El Markdown sale del HTML ya generado (no de la fuente), así vale igual para los capítulos escritos en
Markdown, los módulos escritos en HTML y los apéndices, y nunca lleva nada que la página no publique.
Lo interactivo no viaja: un laboratorio queda como su título, su pista y el enlace a la página, y un
diagrama como su pie y su enlace. Los comandos conservan los rótulos «# Windows», «# macOS» y «# Linux».
"""
import os
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

AUTOR = "Alexander A. Ramírez M."
LICENCIA = "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
COMPLETO = "curso-completo.md"
_VACIOS = {"br", "img", "hr", "input", "meta", "link", "source", "wbr", "col"}
_FUERA = {"script", "style", "svg", "button", "nav", "label", "input", "select", "textarea", "canvas",
          "noscript", "iframe", "template", "form"}


class _Nodo:
    def __init__(self, tag: str, attrs: dict, padre=None):
        self.tag, self.attrs, self.padre, self.hijos = tag, attrs, padre, []

    def clases(self) -> set:
        return set((self.attrs.get("class") or "").split())


class _Arbol(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz: _Nodo = _Nodo("raiz", {})
        self.actual: _Nodo = self.raiz

    def handle_starttag(self, tag, attrs):
        nodo = _Nodo(tag, {k: v or "" for k, v in attrs}, self.actual)
        self.actual.hijos.append(nodo)
        if tag not in _VACIOS:
            self.actual = nodo

    def handle_startendtag(self, tag, attrs):
        self.actual.hijos.append(_Nodo(tag, {k: v or "" for k, v in attrs}, self.actual))

    def handle_endtag(self, tag):
        nodo = self.actual
        while nodo is not self.raiz and nodo.tag != tag:
            nodo = nodo.padre or self.raiz
        if nodo is not self.raiz:
            self.actual = nodo.padre or self.raiz

    def handle_data(self, data):
        self.actual.hijos.append(data)


def _arbol(html_: str) -> _Nodo:
    p = _Arbol()
    p.feed(html_)
    p.close()
    return p.raiz


def _texto(n) -> str:
    """Texto plano de un nodo, sin lo que no se publica en Markdown."""
    if isinstance(n, str):
        return n
    if n.tag in _FUERA:
        return ""
    return "".join(_texto(h) for h in n.hijos)


def _uno(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()


class _Conversor:
    def __init__(self, base: str):
        self.base = base

    def url(self, href: str) -> str:
        return urljoin(self.base, href) if href and not href.startswith(("mailto:", "javascript:")) else href

    # ---- en línea ----
    def linea(self, n) -> str:
        if isinstance(n, str):
            return re.sub(r"\s+", " ", n)
        if n.tag in _FUERA:
            return ""
        c, dentro = n.clases(), lambda: "".join(self.linea(h) for h in n.hijos)
        if "math" in c:
            return f"${_texto(n).strip()}$"
        if n.tag in ("b", "strong"):
            t = dentro().strip()
            return f"**{t}**" if t else ""
        if n.tag in ("i", "em"):
            t = dentro().strip()
            return f"*{t}*" if t else ""
        if n.tag == "code":
            t = _texto(n)
            marca = "``" if "`" in t else "`"
            return f"{marca}{t}{marca}" if t else ""
        if n.tag == "a":
            t, href = dentro().strip(), n.attrs.get("href", "")
            if not href or href.startswith("#") and not t:
                return t
            return f"[{t or href}]({self.url(href)})"
        if n.tag == "br":
            return "  \n"
        if n.tag == "img":
            alt = n.attrs.get("alt", "")
            return f"![{alt}]({self.url(n.attrs.get('src', ''))})"
        if n.tag == "sup":
            return f"^{dentro()}"
        if n.tag == "sub":
            return f"_{dentro()}"
        return dentro()

    def en_linea(self, n) -> str:
        return re.sub(r"[ \t]+", " ", "".join(self.linea(h) for h in n.hijos)).strip()

    # ---- bloques ----
    def bloques(self, n) -> list[str]:
        """Los hijos de n como bloques de Markdown. El texto suelto entre bloques se junta en un párrafo."""
        salida, suelto = [], []

        def volcar():
            t = re.sub(r"[ \t]+", " ", "".join(suelto)).strip()
            if t:
                salida.append(t)
            suelto.clear()

        for h in n.hijos:
            if isinstance(h, str) or h.tag in ("b", "strong", "i", "em", "code", "a", "span", "br", "img", "sup",
                                               "sub", "small", "abbr", "kbd", "mark", "q", "s", "u", "time"):
                if isinstance(h, _Nodo) and "math-display" in h.clases():
                    volcar()
                    salida += self.bloque(h)
                else:
                    suelto.append(self.linea(h))
            else:
                volcar()
                salida += self.bloque(h)
        volcar()
        return [b for b in salida if b.strip()]

    def bloque(self, n) -> list[str]:
        if n.tag in _FUERA:
            return []
        c = n.clases()
        if n.tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            t = self.en_linea(n)
            return [f"{'#' * int(n.tag[1])} {t}"] if t else []
        if n.tag == "p":
            if "falta" in c:
                return [f"*({_uno(_texto(n))})*"]
            t = self.en_linea(n)
            return [f"*{t}*" if "hint" in c and not t.startswith("*") else t] if t else []
        if n.tag in ("ul", "ol"):
            return [self.lista(n)]
        if n.tag == "blockquote":
            return [self.cita(self.bloques(n))]
        if n.tag == "table":
            return [self.tabla(n)]
        if n.tag == "pre":
            return [self.codigo(_texto(n))]
        if n.tag == "hr":
            return ["---"]
        if n.tag == "figure":
            return self.figura(n)
        if n.tag == "details":
            return self.detalles(n)
        if "math-display" in c:
            return [f"$$\n{_texto(n).strip()}\n$$"]
        if "cmds" in c:
            return [self.comandos(n)]
        if "code-copia" in c:
            pre = next((h for h in n.hijos if isinstance(h, _Nodo) and h.tag == "pre"), None)
            if pre is None:
                return []
            lineas = [_texto(s) for s in self._todos(pre, "span") if "ln" in s.clases()]
            return [self.codigo("\n".join(lineas) if lineas else _texto(pre))]
        if "lab" in c:
            return self.laboratorio(n)
        if "quiz" in c:
            return self.pruebate(n)
        if "vids" in c:
            return self.saber_mas(n)
        if "practica" in c or "prompt" in c:
            return self.con_titulo(n, "practica-title" if "practica" in c else "prompt-title")
        if "investiga" in c:
            return self.investiga(n)
        if c & {"analogia", "caso", "ml"}:
            return self.recuadro(n)
        if c & {"enunciado", "ejercicio"}:
            return self.enunciado(n)
        return self.bloques(n)

    @staticmethod
    def _todos(n, tag: str) -> list:
        encontrados = []
        for h in n.hijos:
            if isinstance(h, _Nodo):
                if h.tag == tag:
                    encontrados.append(h)
                encontrados += _Conversor._todos(h, tag)
        return encontrados

    @staticmethod
    def cita(bloques: list[str]) -> str:
        return "\n>\n".join("\n".join(f"> {l}" if l else ">" for l in b.splitlines()) for b in bloques)

    @staticmethod
    def codigo(texto: str, info: str = "") -> str:
        texto = texto.strip("\n")
        cerca = "````" if "```" in texto else "```"
        return f"{cerca}{info}\n{texto}\n{cerca}"

    def lista(self, n, nivel: int = 0) -> str:
        ordenada, salida, i = n.tag == "ol", [], int(n.attrs.get("start") or 1)
        for li in (h for h in n.hijos if isinstance(h, _Nodo) and h.tag == "li"):
            sub = [h for h in li.hijos if isinstance(h, _Nodo) and h.tag in ("ul", "ol")]
            resto = _Nodo("li", {})
            resto.hijos = [h for h in li.hijos if h not in sub]
            marca = f"{i}." if ordenada else "-"
            texto = "\n\n".join(self.bloques(resto)).strip()
            sangria = " " * (len(marca) + 1)
            texto = texto.replace("\n", "\n" + sangria)
            salida.append("  " * nivel + f"{marca} {texto}")
            salida += [self.lista(s, nivel + 1) for s in sub]
            i += 1
        return "\n".join(salida)

    def tabla(self, n) -> str:
        filas = [[self.en_linea(c).replace("|", "\\|").replace("\n", " ") for c in fila.hijos
                  if isinstance(c, _Nodo) and c.tag in ("th", "td")] for fila in self._todos(n, "tr")]
        filas = [f for f in filas if f]
        if not filas:
            return ""
        ancho = max(len(f) for f in filas)
        filas = [f + [""] * (ancho - len(f)) for f in filas]
        lineas = ["| " + " | ".join(filas[0]) + " |", "|" + "---|" * ancho]
        return "\n".join(lineas + ["| " + " | ".join(f) + " |" for f in filas[1:]])

    def comandos(self, n) -> str:
        pestanas = {b.attrs.get("data-so"): _uno("".join(_texto(h) for h in b.hijos)) for b in self._todos(n, "button")
                    if b.attrs.get("role") == "tab"}
        trozos = []
        for panel in (d for d in self._todos(n, "div") if "cmd-panel" in d.clases()):
            lineas = []
            notas = [h for h in panel.hijos if isinstance(h, _Nodo) and "cmd-nota" in h.clases()]
            rotulo = pestanas.get(panel.attrs.get("data-so"))
            if rotulo and not notas:
                lineas.append(f"# {rotulo}")
            for h in panel.hijos:
                if not isinstance(h, _Nodo):
                    continue
                if "cmd-nota" in h.clases():
                    lineas.append(f"# {_uno(_texto(h))}")
                elif "cmd-c" in h.clases():
                    lineas.append(_texto(h).strip())
                elif "cmd-l" in h.clases():
                    lineas.append("".join(_texto(c) for c in h.hijos if isinstance(c, _Nodo) and c.tag == "code"))
            trozos.append("\n".join(lineas))
        return self.codigo("\n\n".join(trozos))

    def figura(self, n) -> list[str]:
        pie = next((h for h in n.hijos if isinstance(h, _Nodo) and h.tag == "figcaption"), None)
        id_ = n.attrs.get("id")
        enlace = f" ([ver el diagrama]({self.base}#{id_}))" if id_ else ""
        imgs = [self.linea(i) for i in self._todos(n, "img")]
        texto = f"*Diagrama: {self.en_linea(pie)}*" if pie else "*Diagrama*"
        return imgs + [texto + enlace]

    def detalles(self, n) -> list[str]:
        resumen = next((h for h in n.hijos if isinstance(h, _Nodo) and h.tag == "summary"), None)
        resto = _Nodo("div", {})
        resto.hijos = [h for h in n.hijos if h is not resumen]
        cuerpo = self.bloques(resto)
        if resumen is None:
            return cuerpo
        titulo = self.en_linea(resumen)
        if cuerpo and not cuerpo[0].startswith(("#", "-", "|", "`", ">", "$$", "1.")):
            cuerpo[0] = f"**{titulo}.** {cuerpo[0]}"
            return cuerpo
        return [f"**{titulo}**"] + cuerpo

    def laboratorio(self, n) -> list[str]:
        titulo = next((h for h in self._todos(n, "h3")), None)
        pistas = [self.en_linea(p) for p in self._todos(n, "p") if "hint" in p.clases()]
        id_ = n.attrs.get("id")
        lineas = [f"**Laboratorio interactivo: {self.en_linea(titulo) if titulo else ''}**".replace(": **", "**")]
        lineas += pistas
        if id_:
            lineas.append(f"Se usa en la página: {self.base}#{id_}")
        return [self.cita(lineas)]

    def pruebate(self, n) -> list[str]:
        salida = ["### Pruébate"]
        for d in (h for h in n.hijos if isinstance(h, _Nodo) and h.tag == "details"):
            resumen = next((h for h in d.hijos if isinstance(h, _Nodo) and h.tag == "summary"), None)
            resto = _Nodo("div", {})
            resto.hijos = [h for h in d.hijos if h is not resumen]
            respuesta = " ".join(self.bloques(resto))
            salida.append(f"- **{self.en_linea(resumen) if resumen else ''}**\n  Respuesta: {respuesta}")
        return ["\n".join(salida[:1]), "\n".join(salida[1:])]

    def saber_mas(self, n) -> list[str]:
        items = []
        for a in (h for h in n.hijos if isinstance(h, _Nodo) and h.tag == "a"):
            nota = next((h for h in a.hijos if isinstance(h, _Nodo) and h.tag == "small"), None)
            titulo = _uno("".join(_texto(h) for h in a.hijos if h is not nota))
            items.append(f"- [{titulo}]({self.url(a.attrs.get('href', ''))})"
                         + (f" · {_uno(_texto(nota))}" if nota else ""))
        return ["### Para saber más", "\n".join(items)] if items else []

    def con_titulo(self, n, clase_titulo: str) -> list[str]:
        cab = next((h for h in n.hijos if isinstance(h, _Nodo) and clase_titulo in h.clases()), None)
        resto = _Nodo("div", {})
        resto.hijos = [h for h in n.hijos if h is not cab]
        if cab is None:
            return self.bloques(resto)
        tag = next((h for h in self._todos(cab, "span") if "tag" in h.clases()), None)
        h3 = next(iter(self._todos(cab, "h3")), None)
        rotulo = _uno(_texto(tag)) if tag else ""
        titulo = self.en_linea(h3) if h3 else ""
        prefijo = "Práctica" if clase_titulo == "practica-title" else rotulo
        if clase_titulo == "practica-title" and rotulo:
            prefijo = f"Práctica ({rotulo.lower()})"
        return [f"### {prefijo}: {titulo}" if titulo else f"### {prefijo}"] + self.bloques(resto)

    def investiga(self, n) -> list[str]:
        salida = ["### Para investigar"]
        nota = next((p for p in self._todos(n, "p") if "hint" in p.clases()), None)
        if nota:
            salida.append(f"*{self.en_linea(nota)}*")
        items = []
        for i, li in enumerate(self._todos(n, "li"), 1):
            pista = next((h for h in li.hijos if isinstance(h, _Nodo) and h.tag == "small"), None)
            pregunta = _uno("".join(self.linea(h) for h in li.hijos if h is not pista))
            texto_pista = re.sub(r"^Pista:\s*", "", self.en_linea(pista)) if pista else ""
            items.append(f"{i}. {pregunta}" + (f"\n   Pista: {texto_pista}" if texto_pista else ""))
        return salida + ["\n".join(items)] if items else salida

    def recuadro(self, n) -> list[str]:
        rotulo = next((h for h in n.hijos if isinstance(h, _Nodo) and h.tag == "b"), None)
        resto = _Nodo("div", {})
        resto.hijos = [h for h in n.hijos if h is not rotulo]
        cuerpo = self.bloques(resto)
        if rotulo is not None:
            titulo = f"**{_uno(_texto(rotulo))}.**"
            cuerpo = [f"{titulo} {cuerpo[0]}"] + cuerpo[1:] if cuerpo else [titulo]
        return [self.cita(cuerpo)]

    def enunciado(self, n) -> list[str]:
        cab = next((h for h in n.hijos if isinstance(h, _Nodo) and "enunciado-t" in h.clases()), None)
        resto = _Nodo("div", {})
        resto.hijos = [h for h in n.hijos if h is not cab]
        cuerpo = self.bloques(resto)
        if cab is None:
            return cuerpo
        titulo = self.en_linea(cab)
        if cuerpo and not cuerpo[0].startswith(("#", "-", "|", "`", ">", "$$")):
            return [f"{titulo}. {cuerpo[0]}"] + cuerpo[1:]
        return [titulo] + cuerpo


def html_a_md(html_: str, base: str = "") -> str:
    """Markdown del contenido de una página (lo que va dentro de <main>)."""
    texto = "\n\n".join(_Conversor(base).bloques(_arbol(html_)))
    return re.sub(r"\n{3,}", "\n\n", texto).strip() + "\n"


def escribir_seguro(ruta: Path, texto: str) -> None:
    """Escribe en un temporal y lo pone en su lugar; reintenta si Windows tiene el archivo abierto un momento."""
    tmp = ruta.with_name(f".{ruta.name}.{os.getpid()}.tmp")
    tmp.write_text(texto, encoding="utf-8")
    for intento in range(10):
        try:
            os.replace(tmp, ruta)
            return
        except PermissionError:
            if intento == 9:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(0.2)


def _yaml(v: str) -> str:
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'


def pagina_md(curso_nombre: str, url_curso: str, archivo: str, titulo_html: str, contenido_html: str,
              lede_html: str = "", rotulo: str = "") -> str:
    """El .md de una página: ficha con su origen y su licencia, título, entradilla y contenido."""
    url = urljoin(url_curso, f"{archivo}.html")
    titulo = _uno(_texto(_arbol(titulo_html)))
    ficha = ["---", f"titulo: {_yaml(titulo)}", f"curso: {_yaml(curso_nombre)}"]
    if rotulo:
        ficha.append(f"posicion: {_yaml(rotulo.capitalize())}")
    ficha += [f"url: {url}", f"autor: {_yaml(AUTOR)}", f"licencia: {_yaml(LICENCIA)}", "---", "", f"# {titulo}", ""]
    if lede_html:
        lede = html_a_md(lede_html, url).strip()
        if lede:
            ficha += [f"*{lede}*" if not lede.startswith("*") else lede, ""]
    nota = ("> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas "
            f"interactivos están en {url}.")
    return "\n".join(ficha) + "\n" + nota + "\n\n" + html_a_md(contenido_html, url)


def indices(salida: Path, curso_nombre: str, url_curso: str, descripcion: str, pages: list, etapas: list) -> None:
    """curso-completo.md (todas las páginas que ya tienen .md, en el orden del curso) y llms.txt."""
    rotulos = {str(k): v for k, v in etapas}
    hechas = [p for p in pages[1:] if (salida / (Path(p[1]).stem + ".md")).exists()]
    lista, ultima = [], None
    for p in hechas:
        etapa = str(p[5])
        if etapa != ultima and etapa in rotulos:
            lista += ["", f"## {rotulos[etapa]}", ""]
            ultima = etapa
        numero = f"{p[2]}. " if p[2] else ""
        lista.append(f"- [{numero}{p[3]}]({urljoin(url_curso, Path(p[1]).stem + '.md')})")
    cabeza = [f"# {curso_nombre}", "", f"> {_uno(_texto(_arbol(descripcion)))}" if descripcion else "", "",
              f"Curso visual e interactivo de {AUTOR}, con licencia {LICENCIA}. Sitio: {url_curso}", "",
              f"Cada página tiene su versión en Markdown (el mismo nombre con .md). El curso entero en un solo "
              f"archivo: {urljoin(url_curso, COMPLETO)}"]
    escribir_seguro(salida / "llms.txt", "\n".join(cabeza) + "\n" + "\n".join(lista) + "\n")
    partes = [f"# {curso_nombre}\n\n" + (f"> {_uno(_texto(_arbol(descripcion)))}\n\n" if descripcion else "")
              + f"Autor: {AUTOR}. Licencia: {LICENCIA}. Sitio: {url_curso}\n"]
    for p in hechas:
        texto = (salida / (Path(p[1]).stem + ".md")).read_text(encoding="utf-8")
        texto = re.sub(r"\A---\n.*?\n---\n", "", texto, flags=re.S).strip()
        partes.append(texto + "\n")
    escribir_seguro(salida / COMPLETO, "\n---\n\n".join(partes))
