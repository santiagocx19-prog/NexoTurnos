from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "agenda.db"

app = FastAPI(title="Agenda Estetica MVP")
app.mount("/static", StaticFiles(directory=BASE_DIR / "app" / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))
ESTADOS_VALIDOS = ("pendiente", "confirmado", "cancelado", "ausente")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                telefono TEXT,
                creado_en TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS turnos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER NOT NULL,
                servicio TEXT NOT NULL,
                fecha_hora TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'pendiente',
                notas TEXT,
                FOREIGN KEY(cliente_id) REFERENCES clientes(id)
            )
            """
        )


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/")
def home() -> RedirectResponse:
    return RedirectResponse(url="/turnos", status_code=303)


@app.get("/clientes")
def listar_clientes(
    request: Request,
    ok: str = Query(default=""),
    error: str = Query(default=""),
):
    with get_connection() as conn:
        clientes = conn.execute(
            "SELECT id, nombre, telefono, creado_en FROM clientes ORDER BY id DESC"
        ).fetchall()

    return templates.TemplateResponse(
        "clientes.html",
        {
            "request": request,
            "clientes": clientes,
            "ok": ok,
            "error": error,
        },
    )


@app.post("/clientes")
def crear_cliente(nombre: str = Form(...), telefono: str = Form("")) -> RedirectResponse:
    nombre_limpio = nombre.strip()
    if not nombre_limpio:
        qs = urlencode({"error": "El nombre es obligatorio."})
        return RedirectResponse(url=f"/clientes?{qs}", status_code=303)

    with get_connection() as conn:
        conn.execute(
            "INSERT INTO clientes (nombre, telefono, creado_en) VALUES (?, ?, ?)",
            (nombre_limpio, telefono.strip(), datetime.now().isoformat(timespec="seconds")),
        )

    qs = urlencode({"ok": "Cliente creado."})
    return RedirectResponse(url=f"/clientes?{qs}", status_code=303)


@app.get("/turnos")
def listar_turnos(
    request: Request,
    ok: str = Query(default=""),
    error: str = Query(default=""),
):
    with get_connection() as conn:
        clientes = conn.execute(
            "SELECT id, nombre FROM clientes ORDER BY nombre"
        ).fetchall()

        turnos = conn.execute(
            """
            SELECT t.id, t.servicio, t.fecha_hora, t.estado, t.notas, c.nombre AS cliente_nombre
            FROM turnos t
            JOIN clientes c ON c.id = t.cliente_id
            ORDER BY t.fecha_hora ASC
            """
        ).fetchall()

    return templates.TemplateResponse(
        "turnos.html",
        {
            "request": request,
            "clientes": clientes,
            "turnos": turnos,
            "estados": ESTADOS_VALIDOS,
            "ok": ok,
            "error": error,
        },
    )


@app.post("/turnos")
def crear_turno(
    cliente_id: int = Form(...),
    servicio: str = Form(...),
    fecha_hora: str = Form(...),
    notas: str = Form(""),
) -> RedirectResponse:
    servicio_limpio = servicio.strip()
    if not servicio_limpio:
        qs = urlencode({"error": "El servicio es obligatorio."})
        return RedirectResponse(url=f"/turnos?{qs}", status_code=303)

    try:
        fecha_dt = datetime.strptime(fecha_hora, "%Y-%m-%dT%H:%M")
    except ValueError:
        qs = urlencode({"error": "Fecha y hora invalidas."})
        return RedirectResponse(url=f"/turnos?{qs}", status_code=303)

    with get_connection() as conn:
        existe_cliente = conn.execute(
            "SELECT 1 FROM clientes WHERE id = ?",
            (cliente_id,),
        ).fetchone()
        if not existe_cliente:
            qs = urlencode({"error": "Cliente invalido para el turno."})
            return RedirectResponse(url=f"/turnos?{qs}", status_code=303)

        conn.execute(
            """
            INSERT INTO turnos (cliente_id, servicio, fecha_hora, estado, notas)
            VALUES (?, ?, ?, 'pendiente', ?)
            """,
            (cliente_id, servicio_limpio, fecha_dt.isoformat(timespec="minutes"), notas.strip()),
        )

    qs = urlencode({"ok": "Turno creado."})
    return RedirectResponse(url=f"/turnos?{qs}", status_code=303)


@app.post("/turnos/{turno_id}/estado")
def actualizar_estado(turno_id: int, estado: str = Form(...)) -> RedirectResponse:
    if estado not in ESTADOS_VALIDOS:
        qs = urlencode({"error": "Estado invalido."})
        return RedirectResponse(url=f"/turnos?{qs}", status_code=303)

    with get_connection() as conn:
        actualizado = conn.execute(
            "UPDATE turnos SET estado = ? WHERE id = ?",
            (estado, turno_id),
        ).rowcount
        if actualizado == 0:
            qs = urlencode({"error": "El turno no existe."})
            return RedirectResponse(url=f"/turnos?{qs}", status_code=303)

    qs = urlencode({"ok": "Estado actualizado."})
    return RedirectResponse(url=f"/turnos?{qs}", status_code=303)
