# SaaS Ultra Nicho MVP - Agenda para Estetica

MVP inicial en Python con FastAPI:
- Clientes
- Turnos
- Estados de turno (`pendiente`, `confirmado`, `cancelado`, `ausente`)

## 1) Crear entorno

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2) Ejecutar

```powershell
uvicorn app.main:app --reload
```

Abrir en: `http://127.0.0.1:8000`

## 3) Proximo paso recomendado

Integrar recordatorios automáticos (WhatsApp o email) para turnos a 24h.
