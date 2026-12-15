#!/usr/bin/env python3
# Copyright 2026 PopiAI Software Services SL
# SPDX-License-Identifier: Apache-2.0
"""Valida los resultados de las áreas y escribe informe.md.

Uso: consolidar.py <directorio>   (con inventario.json y <repo>/<area>.json)
Sale con 1 si hay errores de formato o evidencias que no existen.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

CONTROLES = {
    "C1": ("Control de acceso", "acceso", 7),
    "C2": ("Criptografía y secretos", "plataforma", 6),
    "C3": ("Entradas y excepciones", "web", 7),
    "C4": ("Seguridad desde el diseño", "arquitectura", 5),
    "C5": ("Configuración por defecto", "plataforma", 5),
    "C6": ("Componentes", "plataforma", 5),
    "C7": ("Identidad digital", "acceso", 7),
    "C8": ("Seguridad del navegador", "web", 6),
    "C9": ("Logging y monitorización", "plataforma", 4),
    "C10": ("SSRF", "web", 3),
}
IDS = {f"{c}.{i}": area for c, (_, area, n) in CONTROLES.items() for i in range(1, n + 1)}
AREAS = ["acceso", "web", "plataforma", "arquitectura"]
ESTADOS = {"cumple", "parcial", "incumple", "no_aplica", "no_verificable"}
SEV = ["critica", "alta", "media", "baja"]
NOMBRE_SEV = {"critica": "Crítica", "alta": "Alta", "media": "Media", "baja": "Baja"}


def texto(v):
    return isinstance(v, str) and bool(v.strip())


def celda(v):
    return " ".join(str(v).split()).replace("|", "\\|")


def revisar_evidencia(raiz, ev):
    m = re.fullmatch(r"(.+):(\d+)(?:-(\d+))?", ev) if isinstance(ev, str) else None
    if not m:
        return f"evidencia sin formato fichero:línea: {ev!r}"
    f = (raiz / m[1]).resolve()
    if not f.is_relative_to(raiz.resolve()):
        return f"evidencia fuera del repo: {ev}"
    if not f.is_file():
        return f"no existe el fichero: {ev}"
    with f.open("rb") as h:
        n = sum(1 for _ in h)
    ini, fin = int(m[2]), int(m[3] or m[2])
    if not 1 <= ini <= fin <= n:
        return f"línea fuera de rango ({n} líneas): {ev}"
    return None


def validar(c, area, raiz):
    if not isinstance(c, dict):
        return ["entrada que no es un objeto"]
    cid, est, e = c.get("id"), c.get("estado"), []
    if not isinstance(cid, str) or cid not in IDS:
        return [f"id desconocido: {cid!r}"]
    for campo in ("estado", "severidad", "confianza"):
        if c.get(campo) is not None and not isinstance(c[campo], str):
            return [f"{cid}: {campo} debe ser texto: {c[campo]!r}"]
    if IDS[cid] != area:
        e.append(f"{cid} pertenece al área {IDS[cid]}")
    if est not in ESTADOS:
        e.append(f"{cid}: estado no válido: {est!r}")
    if not texto(c.get("resumen")):
        e.append(f"{cid}: falta resumen")
    evs = c.get("evidencias") or []
    if not isinstance(evs, list):
        return e + [f"{cid}: evidencias debe ser una lista"]
    if est in {"cumple", "parcial", "incumple"} and not evs:
        e.append(f"{cid}: {est} exige evidencias")
    if est in {"parcial", "incumple"}:
        if c.get("severidad") not in SEV:
            e.append(f"{cid}: severidad no válida: {c.get('severidad')!r}")
        if c.get("confianza") not in {"alta", "media"}:
            e.append(f"{cid}: confianza no válida: {c.get('confianza')!r}")
        if not texto(c.get("arreglo")):
            e.append(f"{cid}: falta arreglo")
    return e + [f"{cid}: {x}" for x in (revisar_evidencia(raiz, v) for v in evs) if x]


def resumen_control(control, entradas):
    """Lo peor manda; lo pendiente se cuenta aparte para que no se oculte."""
    ids = [i for i in IDS if i.split(".")[0] == control]
    por_id = {i: [c["estado"] for c in entradas if c["id"] == i] for i in ids}
    todos = [s for v in por_id.values() for s in v]
    faltan = sum(not v for v in por_id.values())
    if faltan == len(ids):
        return "Sin revisar"
    fallos = sum(s in {"incumple", "parcial"} for s in todos)
    nv = sum(s == "no_verificable" for s in todos)
    if fallos:
        base = f"{fallos} {'hallazgo' if fallos == 1 else 'hallazgos'}"
    elif "cumple" in todos:
        base = "Sin hallazgos"
    elif nv:
        base = ""
    else:
        base = "No aplica"
    partes = [base] if base else []
    if nv:
        partes.append(f"{nv} sin verificar")
    if faltan:
        partes.append(f"{faltan} sin revisar")
    return ", ".join(partes)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1])
    try:
        inv = json.loads((out / "inventario.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        sys.exit(f"No se puede leer inventario.json: {ex}")

    errores, datos, herramientas = [], {}, {}
    for r in inv["repos"]:
        nombre, raiz = r["nombre"], Path(r["ruta"])
        datos[nombre], herramientas[nombre] = [], []
        for area in AREAS:
            f = out / nombre / f"{area}.json"
            if not f.exists():
                continue
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
                controles = d["controles"]
                if not isinstance(controles, list):
                    raise TypeError("controles debe ser una lista")
            except (OSError, ValueError, KeyError, TypeError) as ex:
                errores.append(f"{nombre}/{area}: no se puede leer ({ex})")
                continue
            if d.get("repo") != nombre or d.get("area") != area:
                errores.append(f"{nombre}/{area}: repo o area no coinciden con la ruta")
            herramientas[nombre] += [str(h) for h in d.get("herramientas") or []]
            for c in controles:
                e = validar(c, area, raiz)
                errores += [f"{nombre}/{area}: {x}" for x in e]
                if not e:
                    datos[nombre].append(c)
    if errores:
        print("\n".join(errores), file=sys.stderr)
        sys.exit(1)

    hallazgos = [(n, c) for n, cs in datos.items() for c in cs
                 if c["estado"] in {"incumple", "parcial"}]
    hallazgos.sort(key=lambda x: (SEV.index(x[1]["severidad"]), x[1]["confianza"] != "alta",
                                  list(IDS).index(x[1]["id"]), x[0]))
    L = ["# Auditoría OWASP Proactive Controls", "",
         f"Fecha: {date.today().isoformat()}. Análisis estático del código; no demuestra ausencia de fallos.", "",
         "| Repo | Commit | Stack | " + " | ".join(NOMBRE_SEV[s] for s in SEV) + " |",
         "|---|---|---|" + "---:|" * len(SEV)]
    for r in inv["repos"]:
        n = r["nombre"]
        cuenta = [sum(1 for m, c in hallazgos if m == n and c["severidad"] == s) for s in SEV]
        commit = (r["commit"] or "sin git")[:8] + (" + cambios locales" if r["cambios_sin_confirmar"] else "")
        L.append(f"| {celda(n)} | {commit} | {', '.join(r['stacks']) or '-'} | " + " | ".join(map(str, cuenta)) + " |")

    L += ["", "## Cobertura", "", "| Control | " + " | ".join(map(celda, datos)) + " |",
          "|---|" + "---|" * len(datos)]
    for c, (titulo, _, _) in CONTROLES.items():
        L.append(f"| {c} {titulo} | " + " | ".join(resumen_control(c, e) for e in datos.values()) + " |")

    L += ["", "## Hallazgos", ""]
    if not hallazgos:
        L += ["Ninguno en lo revisado.", ""]
    for s in SEV:
        grupo = [(n, c) for n, c in hallazgos if c["severidad"] == s]
        if grupo:
            L += [f"### {NOMBRE_SEV[s]}", ""]
        for n, c in grupo:
            L += [f"#### {c['id']} · {n} · {' '.join(c['resumen'].split())}", "",
                  f"- **Estado:** {c['estado']}, confianza {c['confianza']}",
                  "- **Evidencia:** " + ", ".join(f"`{v}`" for v in c["evidencias"]),
                  f"- **Arreglo:** {' '.join(c['arreglo'].split())}", ""]

    L += ["## Pendiente de verificar", ""]
    for n, cs in datos.items():
        nv = [c for c in cs if c["estado"] == "no_verificable"]
        faltan = [i for i in IDS if i not in {c["id"] for c in cs}]
        if nv or faltan:
            L += [f"**{n}**", ""]
            L += [f"- {c['id']}: {' '.join(c['resumen'].split())}" for c in nv]
            L += [f"- Sin revisar: {', '.join(faltan)}"] if faltan else []
            L.append("")
    L += ["## Método", ""]
    for r in inv["repos"]:
        n = r["nombre"]
        h = ", ".join(dict.fromkeys(herramientas[n])) or "ningún escáner, solo lectura del código"
        L.append(f"- **{n}:** {h}" + (". Historial de git parcial" if r.get("historial_parcial") else ""))
    L += ["", "---", "", "Revisión hecha con [owasp-skills](https://github.com/PopiAI-Public/owasp-sk"
          "ills), una skill de [PopiAI Software Services](https://popiai.es).",
          "", "Basado en [OWASP Top 10 Proactive Controls](https://top10proactive.owasp.org/the-top-10/), "
          "© OWASP Foundation, CC BY 4.0, adaptado."]
    (out / "informe.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"{out / 'informe.md'}: {len(hallazgos)} hallazgos en {len(datos)} repos")


if __name__ == "__main__":
    main()
