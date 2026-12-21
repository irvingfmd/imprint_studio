# Respaldo local de Tonko

Tonko corre en la compu del dueño con SQLite. Todo el negocio (clientes, pedidos, cotizaciones,
pagos) vive en `backend/db.sqlite3`, y los comprobantes en `backend/media/`.

## Qué se respalda y dónde

- **Script:** `scripts/backup_tonko.py`.
- **Destino:** `E:\Respaldos Tonko\AAAA-MM-DD_HHMM\` (`db.sqlite3` + `media/`).
  `E:` es otro disco físico que `C:`: si falla el disco principal, el respaldo sobrevive.
- **Cuándo:** tarea programada de Windows **"Tonko - respaldo diario"**, todos los días a las
  22:00. Si la compu estaba apagada, corre en cuanto se encienda.
- **Cuánto se guarda:** los últimos 30 respaldos (~11 MB cada uno en dic 2026).
- **Verificación:** cada copia pasa `PRAGMA integrity_check`; si sale dañada, la tarea falla
  (resultado distinto de 0 en el Programador de tareas).

Correr un respaldo a mano:

```powershell
cd C:\Users\PC\tonko
backend\venv\Scripts\python scripts\backup_tonko.py
```

## Restaurar

1. Detener el servidor de Django.
2. Renombrar el actual por si acaso: `backend\db.sqlite3` → `db.sqlite3.dañada`.
3. Copiar `E:\Respaldos Tonko\<fecha>\db.sqlite3` a `backend\db.sqlite3`.
4. Si faltan comprobantes, copiar `E:\Respaldos Tonko\<fecha>\media\` a `backend\media\`.
5. Arrancar el servidor y revisar el dashboard.

## Limitación

Los dos discos están en la misma compu: un robo, un incendio o una falla eléctrica fuerte se los
lleva juntos. Para cubrir eso hace falta una copia fuera de casa (OneDrive, Google Drive o una
USB guardada en otro lugar). OneDrive está instalado pero sin sincronizar (dic 2026).
