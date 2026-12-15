# owasp-skills

Skills para que un agente revise uno o varios repositorios contra los
[OWASP Top 10 Proactive Controls](https://top10proactive.owasp.org/the-top-10/)
y entregue un informe priorizado, con `fichero:línea` en cada hallazgo.

| Skill | Cubre |
|---|---|
| [`owasp-auditoria`](skills/owasp-auditoria/SKILL.md) | Coordina la auditoría, revisa C4 (arquitectura) y la coherencia entre repos, y genera el informe |
| [`owasp-acceso`](skills/owasp-acceso/SKILL.md) | C1 control de acceso, C7 identidad digital |
| [`owasp-web`](skills/owasp-web/SKILL.md) | C3 entradas y excepciones, C8 navegador, C10 SSRF |
| [`owasp-plataforma`](skills/owasp-plataforma/SKILL.md) | C2 criptografía y secretos, C5 configuración, C6 dependencias, C9 logging |

## Instalación

**Claude Code**, dentro de una sesión:

```
/plugin marketplace add PopiAI-Public/owasp-skills
/plugin install owasp-skills@popiai-owasp
```

**Codex CLI**:

```bash
codex plugin marketplace add PopiAI-Public/owasp-skills
codex plugin add owasp-skills@popiai-owasp
```

**GitHub Copilot CLI**:

```bash
copilot plugin marketplace add PopiAI-Public/owasp-skills
copilot plugin install owasp-skills@popiai-owasp
```

Abre una sesión nueva después de instalar. Instala las cuatro skills juntas:
`owasp-auditoria` se apoya en las otras tres.

Los scripts necesitan Python 3.9 o superior y no tienen dependencias.

## Uso

- «Audita este repo con OWASP»
- «Audita `../api`, `../web` y `../infra` y compáralos»
- «Revisa solo el control de acceso de este repo»

En Codex conviene nombrar la skill, por ejemplo `$owasp-auditoria`: las versiones
recientes solo muestran al modelo el nombre de las skills, no su descripción.

Si tienes instalados `gitleaks`, `osv-scanner`, `trivy` o `semgrep`, las skills
los usan. Sin un escáner de dependencias, las vulnerabilidades conocidas quedan
como no verificadas.

## Cómo trabaja

- **Solo lectura.** Indica al agente que no modifique los repos, no ejecute su
  código y no muestre el valor de los secretos. Son instrucciones, no un
  sandbox: con repos que no sean de confianza, usa un entorno aislado.
- **Con evidencia.** Un script rechaza los hallazgos que citan ficheros o líneas
  que no existen.
- **Sin falsos aprobados.** Lo que no se ve en el código, o no se ha revisado,
  aparece como pendiente en el informe.

## Límites

Es una revisión estática hecha por un modelo: puede pasar cosas por alto y dar
falsos positivos. No sustituye a un pentest ni certifica que un repo sea seguro.

Las severidades todavía no se han contrastado con auditorías de repos reales.
Las comprobaciones siguen la edición en desarrollo de los Proactive Controls,
consultada en diciembre de 2026.

## Autoría

Creado por [PopiAI Software Services](https://popiai.es). Los informes lo indican al
final. Esa línea dice con qué herramienta se hizo la revisión; no significa que
PopiAI haya revisado ni avalado el repo.

Si redistribuyes estas skills, modificadas o no, la licencia te pide conservar los
avisos de copyright y autoría y el contenido de [NOTICE](NOTICE). No concede
permiso para usar la marca PopiAI más allá de indicar el origen.

## Licencia

[Apache 2.0](LICENSE). Adapta contenido de OWASP Foundation publicado bajo
CC BY 4.0; consulta [NOTICE](NOTICE). Proyecto no afiliado a OWASP.
