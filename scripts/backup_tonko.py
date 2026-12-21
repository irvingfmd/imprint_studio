"""
Respaldo diario de Tonko: base de datos + archivos subidos (comprobantes de pago, STL viejos).

Se guarda en otro disco físico (E:), para que una falla del disco principal no se lleve todo.
Usa la función de respaldo de SQLite: copia una foto consistente aunque Tonko esté abierto
(copiar el archivo a mano podría guardarlo a media escritura).

Uso: backend\\venv\\Scripts\\python scripts\\backup_tonko.py
Lo corre solo la tarea programada "Tonko - respaldo diario" (ver docs/deployment/backup.md).
"""

import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "backend" / "db.sqlite3"
MEDIA = ROOT / "backend" / "media"
DEST = Path(r"E:\Respaldos Tonko")
KEEP = 30  # días de respaldos que se conservan (~11 MB cada uno en dic 2026: ~330 MB en total)


def main() -> int:
    if not DEST.drive or not Path(DEST.drive + "\\").exists():
        print(f"No encuentro el disco {DEST.drive}; no se hizo el respaldo.", file=sys.stderr)
        return 1
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
    target = DEST / stamp
    target.mkdir(parents=True, exist_ok=True)

    source = sqlite3.connect(DB)
    copy = sqlite3.connect(target / "db.sqlite3")
    with copy:
        source.backup(copy)
    source.close()
    # Comprobación: la copia debe abrir y pasar el chequeo de integridad
    ok = copy.execute("PRAGMA integrity_check").fetchone()[0]
    copy.close()
    if ok != "ok":
        print(f"La copia de la base de datos salió dañada: {ok}", file=sys.stderr)
        return 1

    if MEDIA.exists():
        shutil.copytree(MEDIA, target / "media", dirs_exist_ok=True)

    # ponytail: se borran por orden de nombre (la fecha va al inicio), sin leer fechas del sistema
    backups = sorted(p for p in DEST.iterdir() if p.is_dir())
    for old in backups[:-KEEP]:
        shutil.rmtree(old)
    print(f"Respaldo listo: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
