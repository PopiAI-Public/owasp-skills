#!/usr/bin/env python3
# Copyright 2026 PopiAI Software Services SL
# SPDX-License-Identifier: Apache-2.0
"""Inventario de solo lectura de uno o varios repos. Escribe JSON en stdout."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

IGNORAR = {".git", "node_modules", "vendor", "dist", "build", ".next", "deps",
           "_build", ".venv", "venv", "target", "coverage", "__pycache__"}
STACKS = {"package.json": "node", "mix.exs": "elixir", "pyproject.toml": "python",
          "requirements.txt": "python", "go.mod": "go", "Cargo.toml": "rust",
          "pom.xml": "java", "build.gradle": "java", "composer.json": "php",
          "Gemfile": "ruby"}
MARCOS = {"@nestjs/core": "nestjs", "next": "nextjs", "express": "express",
          "fastify": "fastify", "react": "react", "mongoose": "mongodb",
          "mongodb": "mongodb", "@prisma/client": "prisma", "typeorm": "typeorm"}
LOCKS = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb",
         "mix.lock", "poetry.lock", "uv.lock", "go.sum", "Cargo.lock",
         "composer.lock", "Gemfile.lock"}
ESCANERES = ["gitleaks", "trufflehog", "osv-scanner", "trivy", "semgrep", "npm"]


def git(repo, *args):
    # fsmonitor y hooks desactivados: la config de un repo ajeno puede ejecutar programas.
    cmd = ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null",
           "-C", str(repo), *args]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def clasificar(rel):
    n, p = rel.name, rel.as_posix()
    if n in STACKS:
        return "manifiestos"
    if n in LOCKS:
        return "lockfiles"
    if n.startswith("Dockerfile") or n.endswith(".Dockerfile"):
        return "contenedores"
    if n.endswith((".yml", ".yaml")):
        if ".github/workflows/" in p or n == ".gitlab-ci.yml":
            return "ci"
        if "compose" in n or "stack" in n:
            return "contenedores"
        if "traefik" in n:
            return "infra"
        if n in {"dependabot.yml", "dependabot.yaml"}:
            return "actualizaciones"
    if n.endswith((".tf", ".tfvars")) or n == "vercel.json" or n.startswith("nginx"):
        return "infra"
    if n.startswith("renovate") or n.startswith(".renovaterc"):
        return "actualizaciones"
    if n == ".env" or n.startswith(".env."):
        return "env"
    return None


def inventariar(repo):
    grupos, stacks, total = {}, set(), 0
    for base, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR)
        for f in sorted(files):
            total += 1
            ruta = Path(base) / f
            rel = ruta.relative_to(repo)
            if f in STACKS:
                stacks.add(STACKS[f])
            if f == "package.json" and not ruta.is_symlink():
                try:
                    d = json.loads(ruta.read_text(encoding="utf-8"))
                    deps = {**(d.get("dependencies") or {}), **(d.get("devDependencies") or {})}
                    stacks.update(v for k, v in MARCOS.items() if k in deps)
                except (OSError, ValueError, AttributeError, TypeError):
                    pass
            g = clasificar(rel)
            if g:
                grupos.setdefault(g, []).append(rel.as_posix())
    es_git = git(repo, "rev-parse", "--git-dir") is not None
    return {
        "nombre": repo.name, "ruta": str(repo), "git": es_git,
        "commit": git(repo, "rev-parse", "HEAD") if es_git else None,
        "cambios_sin_confirmar": bool(git(repo, "status", "--porcelain")) if es_git else None,
        "historial_parcial": git(repo, "rev-parse", "--is-shallow-repository") == "true",
        "ficheros": total, "stacks": sorted(stacks), "relevantes": grupos,
    }


def main():
    rutas = list(dict.fromkeys(Path(a).resolve() for a in (sys.argv[1:] or ["."])))
    malas = [str(r) for r in rutas if not r.is_dir()]
    if malas:
        sys.exit("No existen o no son carpetas: " + ", ".join(malas))
    repos, usados = [], set()
    for r in rutas:
        info = inventariar(r)
        nombre, i = info["nombre"], 2
        while info["nombre"] in usados:
            info["nombre"] = f"{nombre}-{i}"
            i += 1
        usados.add(info["nombre"])
        repos.append(info)
    print(json.dumps({"repos": repos,
                      "escaneres": {e: bool(shutil.which(e)) for e in ESCANERES}},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
