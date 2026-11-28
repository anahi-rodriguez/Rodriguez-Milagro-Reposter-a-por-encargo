import getpass

from repositorios.usuario_repositorio import UsuarioRepositorio
from seguridad import encriptar_password

repo = UsuarioRepositorio()

username = input("Usuario: ").strip()
password = getpass.getpass("Contraseña: ")
rol = input("Rol (admin / empleado): ").strip().lower()

if rol not in ("admin", "empleado"):
    print("Rol inválido")
    raise SystemExit

repo.crear({
    "username": username,
    "password_hash": encriptar_password(password),
    "rol": rol,
    "activo": 1,
})
print("Usuario creado con rol", rol)