from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, abort)
import sqlite3
import hmac
import hashlib
import secrets
import time
from pathlib import Path
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
# Clave y credenciales exclusivamente para demostración local.
# En Render configura SECRET_KEY, ADMIN_USER y ADMIN_PASSWORD como variables
# de entorno. Los valores predeterminados solo son para pruebas locales.
app.secret_key = os.environ.get("SECRET_KEY", "clave-local-solo-desarrollo")
DB = Path(os.environ.get("DATABASE_PATH", str(Path(__file__).with_name("quejas.db"))))

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "cambiar123")

CATEGORIAS = ["Docencia", "Infraestructura", "Acoso o intimidación",
              "Discriminación", "Servicios escolares", "Seguridad", "Otro"]
TIPOS_REPORTE = ["Queja", "Reporte de situación de riesgo"]
ESTADOS = ["Pendiente", "En revisión", "Canalizado", "Archivado"]

ESPERA_ENTRE_ENVIOS = 60
MAX_ENVIOS_POR_HORA = 5
MAX_FALLOS = 5
VENTANA_FALLOS = 15 * 60
HASH_RELLENO = generate_password_hash("relleno-no-valido")


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def hash_folio(folio):
    return hashlib.sha256(folio.strip().upper().encode("utf-8")).hexdigest()


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def inicializar_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS quejas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL DEFAULT '(Sin título)',
                contenido TEXT NOT NULL,
                categoria TEXT NOT NULL,
                fecha TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'Pendiente'
            )
        """)
        columnas = [c["name"] for c in conn.execute("PRAGMA table_info(quejas)")]
        migraciones = {
            "tipo": "ALTER TABLE quejas ADD COLUMN tipo TEXT NOT NULL DEFAULT 'Queja'",
            "folio_hash": "ALTER TABLE quejas ADD COLUMN folio_hash TEXT",
            "actualizado": "ALTER TABLE quejas ADD COLUMN actualizado TEXT",
        }
        for nombre, sql in migraciones.items():
            if nombre not in columnas:
                conn.execute(sql)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS estudiantes (
                id_estudiante TEXT PRIMARY KEY,
                contrasena_hash TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS limites (
                clave TEXT NOT NULL, tipo TEXT NOT NULL, momento REAL NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_limites ON limites (clave, tipo, momento)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS mensajes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                queja_id INTEGER NOT NULL,
                autor TEXT NOT NULL CHECK(autor IN ('estudiante','admin')),
                contenido TEXT NOT NULL,
                fecha TEXT NOT NULL,
                FOREIGN KEY(queja_id) REFERENCES quejas(id) ON DELETE CASCADE
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_mensajes_queja ON mensajes (queja_id, id)")
        if conn.execute("SELECT COUNT(*) FROM estudiantes").fetchone()[0] == 0:
            for id_demo in ("A001", "A002", "A003"):
                conn.execute(
                    "INSERT INTO estudiantes (id_estudiante, contrasena_hash) VALUES (?, ?)",
                    (id_demo, generate_password_hash("demo1234")),
                )


def clave_cliente():
    ip = request.remote_addr or "desconocido"
    return hmac.new(app.secret_key.encode(), ip.encode(), hashlib.sha256).hexdigest()


def registrar_evento(tipo):
    ahora_ts = time.time()
    with db() as conn:
        conn.execute("INSERT INTO limites (clave, tipo, momento) VALUES (?, ?, ?)",
                     (clave_cliente(), tipo, ahora_ts))
        conn.execute("DELETE FROM limites WHERE momento < ?", (ahora_ts - 86400,))


def eventos_recientes(tipo, ventana):
    desde = time.time() - ventana
    with db() as conn:
        filas = conn.execute(
            "SELECT momento FROM limites WHERE clave=? AND tipo=? AND momento>=? ORDER BY momento DESC",
            (clave_cliente(), tipo, desde),
        ).fetchall()
    return [f["momento"] for f in filas]


def mensaje_bloqueo_envio():
    recientes = eventos_recientes("envio", 3600)
    if recientes:
        segs = int(ESPERA_ENTRE_ENVIOS - (time.time() - recientes[0])) + 1
        if segs > 0:
            return f"Acabas de enviar un reporte. Espera {segs} segundos antes de enviar otro."
    if len(recientes) >= MAX_ENVIOS_POR_HORA:
        minutos = int((3600 - (time.time() - recientes[-1])) / 60) + 1
        return f"Se alcanzó el límite de {MAX_ENVIOS_POR_HORA} reportes por hora. Intenta de nuevo en unos {minutos} minutos."
    return None


def mensaje_bloqueo_login():
    fallos = eventos_recientes("fallo", VENTANA_FALLOS)
    if len(fallos) >= MAX_FALLOS:
        minutos = int((VENTANA_FALLOS - (time.time() - fallos[-1])) / 60) + 1
        return f"Demasiados intentos fallidos. Intenta de nuevo en unos {minutos} minutos."
    return None


def estudiante_valido(id_estudiante, contrasena):
    with db() as conn:
        fila = conn.execute(
            "SELECT contrasena_hash FROM estudiantes WHERE id_estudiante=?",
            (id_estudiante,),
        ).fetchone()
    if fila is None:
        check_password_hash(HASH_RELLENO, contrasena)
        return False
    return check_password_hash(fila["contrasena_hash"], contrasena)


def mostrar_formulario(codigo=200):
    return render_template("inicio.html", categorias=CATEGORIAS,
                           tipos=TIPOS_REPORTE, valores=request.form), codigo


def generar_folio():
    # Folio aleatorio de alta entropía; se almacena únicamente su hash.
    return "VU-" + secrets.token_urlsafe(18).replace("-", "").replace("_", "").upper()


def obtener_reporte_por_folio(folio):
    if not folio or len(folio.strip()) > 80:
        return None
    with db() as conn:
        return conn.execute(
            "SELECT * FROM quejas WHERE folio_hash=?", (hash_folio(folio),)
        ).fetchone()


@app.route("/", methods=["GET", "POST"])
def inicio():
    if request.method == "POST":
        id_estudiante = request.form.get("id_estudiante", "").strip()
        contrasena = request.form.get("contrasena", "")
        titulo = request.form.get("titulo", "").strip()
        contenido = request.form.get("contenido", "").strip()
        categoria = request.form.get("categoria", "").strip()
        tipo = request.form.get("tipo", "").strip()

        bloqueo = mensaje_bloqueo_login() or mensaje_bloqueo_envio()
        if bloqueo:
            flash(bloqueo)
            return mostrar_formulario(429)

        error = None
        if len(titulo) < 3 or len(titulo) > 100:
            error = "El título debe tener entre 3 y 100 caracteres."
        elif len(contenido) < 15 or len(contenido) > 5000:
            error = "La descripción debe tener entre 15 y 5,000 caracteres."
        elif categoria not in CATEGORIAS:
            error = "Selecciona una categoría válida."
        elif tipo not in TIPOS_REPORTE:
            error = "Selecciona el tipo de reporte."
        if error:
            flash(error)
            return mostrar_formulario()

        if not id_estudiante or not contrasena or not estudiante_valido(id_estudiante, contrasena):
            registrar_evento("fallo")
            flash("ID de estudiante o contraseña incorrectos.")
            return mostrar_formulario()

        folio = generar_folio()
        with db() as conn:
            cursor = conn.execute(
                """INSERT INTO quejas
                   (titulo, contenido, categoria, fecha, estado, tipo, folio_hash, actualizado)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (titulo, contenido, categoria, ahora(), "Pendiente", tipo,
                 hash_folio(folio), ahora())
            )
            queja_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO mensajes (queja_id, autor, contenido, fecha) VALUES (?, 'admin', ?, ?)",
                (queja_id,
                 "Este es el canal de comunicación asociado a tu folio. No compartas datos personales innecesarios.",
                 ahora())
            )
        registrar_evento("envio")
        return render_template("confirmacion.html", folio=folio)

    return render_template("inicio.html", categorias=CATEGORIAS,
                           tipos=TIPOS_REPORTE, valores={})


@app.route("/seguimiento", methods=["GET", "POST"])
def seguimiento():
    folio = request.values.get("folio", "").strip()
    reporte = obtener_reporte_por_folio(folio) if folio else None

    if request.method == "POST":
        if reporte is None:
            flash("No se encontró un reporte con ese folio.")
        else:
            contenido = request.form.get("mensaje", "").strip()
            if len(contenido) < 1 or len(contenido) > 3000:
                flash("El mensaje debe tener entre 1 y 3,000 caracteres.")
            else:
                with db() as conn:
                    conn.execute(
                        "INSERT INTO mensajes (queja_id, autor, contenido, fecha) VALUES (?, 'estudiante', ?, ?)",
                        (reporte["id"], contenido, ahora())
                    )
                flash("Tu mensaje fue enviado.")
                reporte = obtener_reporte_por_folio(folio)

    # Recuperar los mensajes del reporte para mostrarlos en la vista del estudiante.
    mensajes = []
    if reporte is not None:
        with db() as conn:
            mensajes = conn.execute(
                "SELECT * FROM mensajes WHERE queja_id=? ORDER BY id",
                (reporte["id"],)
            ).fetchall()

    return render_template(
        "seguimiento.html", reporte=reporte, folio=folio, mensajes=mensajes
    )


@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        bloqueo = mensaje_bloqueo_login()
        if bloqueo:
            flash(bloqueo)
            return render_template("login.html"), 429
        usuario = request.form.get("usuario", "")
        contrasena = request.form.get("contrasena", "")
        if (hmac.compare_digest(usuario.encode(), ADMIN_USER.encode())
                and hmac.compare_digest(contrasena.encode(), ADMIN_PASSWORD.encode())):
            session.clear()
            session["admin"] = True
            return redirect(url_for("panel"))
        registrar_evento("fallo")
        flash("Usuario o contraseña incorrectos.")
    return render_template("login.html")


@app.route("/admin")
def panel():
    if not session.get("admin"):
        return redirect(url_for("login"))
    with db() as conn:
        reportes = conn.execute(
            "SELECT * FROM quejas WHERE estado != 'Archivado' ORDER BY id DESC"
        ).fetchall()
    return render_template("panel.html", quejas=reportes, seccion="Reportes activos")


@app.route("/admin/queja/<int:queja_id>", methods=["GET", "POST"])
def detalle(queja_id):
    if not session.get("admin"):
        return redirect(url_for("login"))
    if request.method == "POST":
        accion = request.form.get("accion")
        if accion == "mensaje":
            contenido = request.form.get("mensaje", "").strip()
            if not contenido or len(contenido) > 3000:
                flash("El mensaje no puede estar vacío ni superar 3,000 caracteres.")
            else:
                with db() as conn:
                    conn.execute(
                        "INSERT INTO mensajes (queja_id, autor, contenido, fecha) VALUES (?, 'admin', ?, ?)",
                        (queja_id, contenido, ahora())
                    )
                flash("Respuesta enviada al canal del folio.")
        elif accion == "estado":
            estado = request.form.get("estado", "")
            if estado not in ESTADOS:
                abort(400)
            with db() as conn:
                conn.execute("UPDATE quejas SET estado=?, actualizado=? WHERE id=?",
                             (estado, ahora(), queja_id))
            flash("Estado actualizado.")
        return redirect(url_for("detalle", queja_id=queja_id))

    with db() as conn:
        queja = conn.execute("SELECT * FROM quejas WHERE id=?", (queja_id,)).fetchone()
        mensajes = conn.execute(
            "SELECT * FROM mensajes WHERE queja_id=? ORDER BY id", (queja_id,)
        ).fetchall()
    if queja is None:
        abort(404)
    return render_template("detalle.html", q=queja, mensajes=mensajes, estados=ESTADOS)


@app.route("/admin/archivo")
def archivo():
    if not session.get("admin"):
        return redirect(url_for("login"))
    with db() as conn:
        archivadas = conn.execute(
            "SELECT * FROM quejas WHERE estado='Archivado' ORDER BY id DESC"
        ).fetchall()
    return render_template("panel.html", quejas=archivadas, seccion="Archivados")


@app.route("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


inicializar_db()

if __name__ == "__main__":
    app.run(debug=False)
