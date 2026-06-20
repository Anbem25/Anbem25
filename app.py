from datetime import date, datetime, timedelta
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
from uuid import uuid4

HOST = "0.0.0.0"
PORT = 8000
ADMIN_USER = "admin"
ADMIN_PASSWORD = "admin123"
SESSIONS = set()

DATA = {
    "admin": {
        "name": "admin",
        "cushion_goal": 2500.0,
        "incomes": [{"id": str(uuid4()), "name": "Sueldo", "amount": 9200.0, "date": "2026-06-22"}],
        "fixed": [
            {"id": str(uuid4()), "name": "Renta", "amount": 4200.0, "due_day": 1, "category": "Hogar"},
            {"id": str(uuid4()), "name": "Internet", "amount": 520.0, "due_day": 25, "category": "Servicios"},
        ],
        "variable": [{"id": str(uuid4()), "name": "Supermercado", "amount": 1500.0, "date": "2026-06-24", "category": "Comida"}],
        "credits": [{"id": str(uuid4()), "name": "Préstamo personal", "total": 18000.0, "monthly": 1800.0, "months": 10, "next_date": "2026-06-26"}],
    }
}

CSS = """
:root{font-family:Inter,system-ui,sans-serif;color:#10231d;background:#eef4ef}*{box-sizing:border-box}body{margin:0}button,input{font:inherit}a{color:inherit;text-decoration:none}.shell{min-height:100vh;display:grid;grid-template-columns:300px 1fr}.sidebar{background:#0d1f1a;color:#fff;padding:24px;display:flex;flex-direction:column;gap:22px}.brand{font-size:1.35rem;font-weight:900}.login,.card{background:rgba(255,255,255,.94);color:#10231d;border-radius:28px;padding:20px;border:1px solid rgba(16,35,29,.08);box-shadow:0 20px 50px rgba(10,30,24,.09)}.login{max-width:440px;margin:8vh auto}.muted{color:#668078}.nav{display:grid;gap:10px}.nav a,.primary,.ghost{border:0;border-radius:18px;padding:14px 16px;cursor:pointer;font-weight:800}.nav a{background:transparent;color:#fff;border:1px solid rgba(255,255,255,.12)}.nav a.active,.primary{background:#8df0b4;color:#0a271c}.content{padding:28px}.topbar{display:flex;justify-content:space-between;gap:16px;align-items:center;margin-bottom:24px}.topbar h1{margin:0;font-size:clamp(2rem,5vw,3.8rem);letter-spacing:-.06em}.ghost{background:#fff;color:#17352d;border:1px solid #dfe9e2}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}.hero{grid-column:1/-1;border-radius:34px;padding:28px;color:#fff;display:grid;grid-template-columns:1.4fr .8fr;gap:20px;box-shadow:0 30px 80px rgba(15,37,31,.18)}.ok{background:linear-gradient(135deg,#106b43,#1bbf77)}.warn{background:linear-gradient(135deg,#936100,#ffbc42)}.danger{background:linear-gradient(135deg,#881b2e,#ff5a6f)}.hero h2{font-size:clamp(1.7rem,5vw,4rem);line-height:.95;margin:.3rem 0}.hero-numbers{background:rgba(255,255,255,.18);border-radius:28px;padding:22px;display:grid;align-content:center}.hero-numbers strong{font-size:2.2rem}.metrics{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}.metrics div,.item{background:#f6faf7;border-radius:20px;padding:16px}.item{display:grid;grid-template-columns:auto 1fr auto;gap:14px;align-items:center;margin-bottom:10px}.pill{font-size:.72rem;font-weight:900;text-transform:uppercase;border-radius:999px;padding:8px 10px;background:#dff8e9;color:#0f6b3f}.variable{background:#fff0ce;color:#895900}.crédito{background:#e7e5ff;color:#5145a8}.form{display:grid;gap:14px}.field{display:grid;gap:7px;font-weight:800}.field input{border:0;border-radius:16px;padding:13px;background:#f5faf6}.error{background:#ffe4e9;color:#8a1230;border-radius:16px;padding:12px}.success{background:#e3f9ec;color:#12653d;border-radius:16px;padding:12px}@media(max-width:900px){.shell,.grid,.hero{grid-template-columns:1fr}.content{padding:18px}.metrics{grid-template-columns:1fr}.item{grid-template-columns:1fr}.topbar{align-items:flex-start;flex-direction:column}}
"""

def money(value):
    return f"${float(value):,.2f} MXN"

def parse_date(value):
    return datetime.strptime(value, "%Y-%m-%d").date()

def week_bounds(today=None):
    today = today or date.today()
    start = today - timedelta(days=today.weekday())
    return start, start + timedelta(days=6)

def weekly_plan(profile):
    start, end = week_bounds()
    payments = []
    for item in profile["fixed"]:
        if start.day <= int(item["due_day"]) <= end.day:
            payments.append({**item, "type": "Fijo", "date": f"{start:%Y-%m}-{int(item['due_day']):02d}", "amount": float(item["amount"])})
    for item in profile["variable"]:
        if start <= parse_date(item["date"]) <= end:
            payments.append({**item, "type": "Variable", "amount": float(item["amount"])})
    for item in profile["credits"]:
        if start <= parse_date(item["next_date"]) <= end:
            payments.append({**item, "type": "Crédito", "date": item["next_date"], "amount": float(item["monthly"]), "category": f"{item['months']} meses restantes"})
    payments.sort(key=lambda item: item["date"])
    week_income = sum(float(i["amount"]) for i in profile["incomes"] if start <= parse_date(i["date"]) <= end)
    total_payments = sum(float(p["amount"]) for p in payments)
    weekly_cushion = float(profile["cushion_goal"]) / 4
    available = week_income - total_payments
    status = "ok" if available >= weekly_cushion else "warn" if available >= 0 else "danger"
    return {"start": start, "end": end, "payments": payments, "week_income": week_income, "total_payments": total_payments, "weekly_cushion": weekly_cushion, "available": available, "status": status}

def layout(body, tab="dashboard"):
    nav = "".join(f'<a class="{"active" if tab == key else ""}" href="/{key}">{icon} {label}</a>' for key, icon, label in [("dashboard", "🗓️", "Semana"), ("setup", "💳", "Gastos e ingresos"), ("credits", "🏦", "Créditos")])
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Finanzas semanales</title><style>{CSS}</style></head><body><main class="shell"><aside class="sidebar"><div class="brand">💰 Colchón</div><p class="muted">Sesión activa: admin. Los datos viven separados en memoria para este usuario.</p><nav class="nav">{nav}</nav><a class="ghost" href="/logout">Cerrar sesión</a></aside><section class="content"><header class="topbar"><div><p class="muted">Hola, admin</p><h1>Panel financiero semanal</h1></div></header>{body}</section></main></body></html>"""

def login_page(error=""):
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Login</title><style>{CSS}</style></head><body><section class="login"><h1>Acceso a Finanzas</h1><p class="muted">Usuario predeterminado: <b>admin</b> · Contraseña: <b>admin123</b></p>{f'<p class="error">{error}</p>' if error else ''}<form class="form" method="post" action="/login"><label class="field">Usuario<input name="username" required autofocus></label><label class="field">Contraseña<input name="password" type="password" required></label><button class="primary">Entrar</button></form></section></body></html>"""

def dashboard():
    profile = DATA["admin"]
    p = weekly_plan(profile)
    message = {"ok": "Vas bien: puedes cubrir la semana y aportar a tu colchón.", "warn": "La semana se cubre, pero el colchón mensual queda presionado.", "danger": "Alerta: necesitas más ingreso o reprogramar pagos esta semana."}[p["status"]]
    items = "".join(f'<article class="item"><span class="pill {escape(pay["type"].lower())}">{escape(pay["type"])}</span><div><b>{escape(pay["name"])}</b><br><small class="muted">{escape(str(pay.get("category", "Sin categoría")))} · {escape(pay["date"])}</small></div><strong>{money(pay["amount"])}</strong></article>' for pay in p["payments"]) or '<p class="muted">No hay pagos registrados para esta semana.</p>'
    body = f"""<div class="grid"><section class="hero {p['status']}"><div><p>{p['start']} al {p['end']}</p><h2>{message}</h2></div><div class="hero-numbers"><span>Presupuesto semanal</span><strong>{money(p['week_income'])}</strong><small>Meta colchón sugerida: {money(p['weekly_cushion'])}</small></div></section><section class="card"><h3>Resumen</h3><div class="metrics"><div><span>Ingresos</span><h3>{money(p['week_income'])}</h3></div><div><span>Pagos</span><h3>{money(p['total_payments'])}</h3></div><div><span>Disponible</span><h3>{money(p['available'])}</h3></div><div><span>Meta mensual</span><h3>{money(profile['cushion_goal'])}</h3></div></div></section><section class="card"><h3>Pagos por hacer esta semana</h3>{items}</section><section class="card"><h3>Recomendación inteligente</h3><p>📈 Si el disponible queda bajo la meta de colchón, prioriza gastos fijos, congela variables no esenciales y registra ingreso extra antes del domingo.</p></section></div>"""
    return layout(body, "dashboard")

def form_card(kind, title, fields, button):
    labels = {"name":"Nombre", "amount":"Monto", "date":"Fecha", "due_day":"Día de pago", "category":"Categoría", "total":"Total adeudado", "monthly":"Pago mensual", "months":"Meses", "next_date":"Próximo pago"}
    controls = "".join(f'<label class="field">{labels[field]}<input name="{field}" type="{"date" if field in ("date", "next_date") else "number" if field in ("amount", "due_day", "total", "monthly", "months") else "text"}" required></label>' for field in fields)
    return f'<section class="card"><h3>{title}</h3><form class="form" method="post" action="/add/{kind}">{controls}<button class="primary">{button}</button></form></section>'

def setup():
    profile = DATA["admin"]
    body = f'<div class="grid">{form_card("income", "Ingreso manual", ["name", "amount", "date"], "Agregar ingreso")}{form_card("fixed", "Gasto fijo", ["name", "amount", "due_day", "category"], "Agregar fijo")}{form_card("variable", "Gasto variable", ["name", "amount", "date", "category"], "Agregar variable")}<section class="card"><h3>Meta de colchón mensual</h3><form class="form" method="post" action="/cushion"><label class="field">Monto que debe sobrar cada mes<input name="cushion_goal" type="number" value="{profile["cushion_goal"]}" required></label><button class="primary">Guardar meta</button></form></section></div>'
    return layout(body, "setup")

def credits():
    profile = DATA["admin"]
    rows = "".join(f'<article class="item"><div><b>{escape(c["name"])}</b><br><span class="muted">{money(c["total"])} total · {c["months"]} meses</span></div><strong>Próximo aviso: {escape(c["next_date"])} por {money(c["monthly"])}</strong></article>' for c in profile["credits"]) or '<p class="muted">Aún no hay créditos.</p>'
    return layout(f'<div class="grid">{form_card("credit", "Nuevo crédito o préstamo", ["name", "total", "monthly", "months", "next_date"], "Guardar crédito")}<section class="card"><h3>Créditos activos</h3>{rows}</section></div>', "credits")

class FinanceHandler(BaseHTTPRequestHandler):
    def send_html(self, html, status=200, cookie=None):
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))
    def redirect(self, path, cookie=None):
        self.send_response(303)
        self.send_header("Location", path)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
    def authed(self):
        cookie = self.headers.get("Cookie", "")
        return any(part.strip().removeprefix("sid=") in SESSIONS for part in cookie.split(";"))
    def read_form(self):
        length = int(self.headers.get("Content-Length", 0))
        return {key: values[0] for key, values in parse_qs(self.rfile.read(length).decode()).items()}
    def do_GET(self):
        if self.path == "/login":
            return self.send_html(login_page())
        if self.path == "/logout":
            return self.redirect("/login", "sid=; Path=/; Max-Age=0")
        if not self.authed():
            return self.redirect("/login")
        routes = {"/": dashboard, "/dashboard": dashboard, "/setup": setup, "/credits": credits}
        self.send_html(routes.get(self.path, dashboard)())
    def do_POST(self):
        form = self.read_form()
        if self.path == "/login":
            if form.get("username") == ADMIN_USER and form.get("password") == ADMIN_PASSWORD:
                sid = str(uuid4()); SESSIONS.add(sid)
                return self.redirect("/dashboard", f"sid={sid}; Path=/; HttpOnly; SameSite=Lax")
            return self.send_html(login_page("Credenciales incorrectas. Usa admin / admin123."), 401)
        if not self.authed():
            return self.redirect("/login")
        profile = DATA["admin"]
        if self.path == "/add/income":
            profile["incomes"].append({"id": str(uuid4()), "name": form["name"], "amount": float(form["amount"]), "date": form["date"]})
        elif self.path == "/add/fixed":
            profile["fixed"].append({"id": str(uuid4()), "name": form["name"], "amount": float(form["amount"]), "due_day": int(form["due_day"]), "category": form["category"]})
        elif self.path == "/add/variable":
            profile["variable"].append({"id": str(uuid4()), "name": form["name"], "amount": float(form["amount"]), "date": form["date"], "category": form["category"]})
        elif self.path == "/add/credit":
            profile["credits"].append({"id": str(uuid4()), "name": form["name"], "total": float(form["total"]), "monthly": float(form["monthly"]), "months": int(form["months"]), "next_date": form["next_date"]})
        elif self.path == "/cushion":
            profile["cushion_goal"] = float(form["cushion_goal"])
        self.redirect("/dashboard")

if __name__ == "__main__":
    print(f"Servidor listo en http://127.0.0.1:{PORT} | usuario: {ADMIN_USER} | contraseña: {ADMIN_PASSWORD}")
    HTTPServer((HOST, PORT), FinanceHandler).serve_forever()
