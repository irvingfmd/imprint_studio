# Skill: push
# Invocación: /push
#
# Commit y push automático. Analiza los cambios, genera mensaje de commit
# siguiendo el estilo del repo, y pushea a origin.

Ejecuta estos pasos en orden:

## 1. Revisar estado

Correr `git status` y `git diff` (staged + unstaged).

Si no hay cambios (ni archivos modificados ni untracked relevantes): reportar "Sin cambios pendientes" y terminar.

## 2. Revisar estilo de commits

Correr `git log --oneline -5` para ver el estilo de mensajes recientes.

## 3. Analizar y commitear

- Agregar los archivos modificados y untracked relevantes (NO agregar .env, credenciales, db.sqlite3, __pycache__, node_modules, ni archivos en .gitignore).
- Generar un mensaje de commit conciso en español siguiendo Conventional Commits (ver `docs/appendices/coding-standards.md`): prefijo `feat|fix|refactor|perf|style|docs|test|ci|build|chore|revert` según corresponda al cambio real (no por defecto a `fix`/`chore`).
- El mensaje debe explicar el "qué" y "por qué", no listar archivos.
- Incluir `Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>` al final.
- Crear el commit.

## 4. Push

Correr `git push origin` a la rama actual.

## 5. Confirmar

Reportar en una línea: hash corto, mensaje, y rama. Nada más.
