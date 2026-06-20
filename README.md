# Finanzas semanales en Python

Aplicación web responsive hecha únicamente con Python estándar (`http.server`) para llevar finanzas semanales de lunes a domingo.

## Credenciales predeterminadas

- Usuario: `admin`
- Contraseña: `admin123`

## Ejecutar

```bash
python3 app.py
```

Abre el navegador en <http://127.0.0.1:8000>, inicia sesión con las credenciales predeterminadas y usa las secciones **Semana**, **Gastos e ingresos** y **Créditos**.

## Probar

```bash
python3 -m py_compile app.py
python3 -m unittest discover -s tests -v
```

La aplicación usa datos en memoria; al reiniciar el proceso vuelve al estado inicial del usuario `admin`.
