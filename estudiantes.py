"""Administración de la lista de estudiantes autorizados (solo ID + hash de contraseña).

Uso (en CMD, dentro de la carpeta del proyecto):
  py estudiantes.py agregar A100          -> pide la contraseña por teclado
  py estudiantes.py importar lista.csv    -> CSV con columnas: id,contrasena
  py estudiantes.py eliminar A100
  py estudiantes.py listar                -> muestra solo los IDs
"""
import csv
import getpass
import sys
from werkzeug.security import generate_password_hash
import app as proyecto


def guardar(conn, id_estudiante, contrasena):
    conn.execute(
        "INSERT INTO estudiantes (id_estudiante, contrasena_hash) VALUES (?, ?) "
        "ON CONFLICT(id_estudiante) DO UPDATE SET contrasena_hash=excluded.contrasena_hash",
        (id_estudiante, generate_password_hash(contrasena)),
    )


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    comando = sys.argv[1]
    with proyecto.db() as conn:
        if comando == "agregar" and len(sys.argv) == 3:
            guardar(conn, sys.argv[2].strip(), getpass.getpass("Contraseña: "))
            print("Estudiante guardado.")
        elif comando == "importar" and len(sys.argv) == 3:
            total = 0
            with open(sys.argv[2], newline="", encoding="utf-8-sig") as f:
                for fila in csv.DictReader(f):
                    guardar(conn, fila["id"].strip(), fila["contrasena"])
                    total += 1
            print(f"{total} estudiantes importados.")
        elif comando == "eliminar" and len(sys.argv) == 3:
            conn.execute("DELETE FROM estudiantes WHERE id_estudiante=?", (sys.argv[2].strip(),))
            print("Estudiante eliminado (si existía).")
        elif comando == "listar":
            for fila in conn.execute("SELECT id_estudiante FROM estudiantes ORDER BY 1"):
                print(fila["id_estudiante"])
        else:
            print(__doc__)


if __name__ == "__main__":
    main()
