import os
import shutil
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parent
DOWNLOAD_DIR = Path(r"C:\Users\rodri\Downloads\BibliotecaDigital_Descargas")
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
MEDIA_LIBROS = PROJECT_ROOT / "media" / "libros"
MEDIA_LIBROS.mkdir(parents=True, exist_ok=True)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "miApp.settings")

import django

django.setup()

from django.contrib.auth.models import User
from django.core.files import File
from django.conf import settings
from libros.models import Autor, CalificacionUsuario, Genero, Libro
from convert_pdf_to_epub import pdf_to_epub

BOOKS = [
    {
        "name": "Don Quijote de la Mancha",
        "author": "Miguel de Cervantes",
        "nacionalidad": "España",
        "date": "1605-01-01",
        "genres": ["Novela", "Clásico"],
        "url": "https://www.rae.es/sites/default/files/Don_Quijote_Vol._1_.pdf",
        "filename": "Don_Quijote_de_la_Mancha.pdf",
    },
    {
        "name": "Lazarillo de Tormes",
        "author": "Anónimo",
        "nacionalidad": "España",
        "date": "1554-01-01",
        "genres": ["Picaresca", "Clásico"],
        "url": "https://bibliotecadigital.ilce.edu.mx/Colecciones/ObrasClasicas/_docs/LazarilloTormes.pdf",
        "filename": "Lazarillo_de_Tormes.pdf",
    },
    {
        "name": "La Celestina",
        "author": "Fernando de Rojas",
        "nacionalidad": "España",
        "date": "1499-01-01",
        "genres": ["Drama", "Clásico"],
        "url": "https://www.rae.es/sites/default/files/HOJEAR_La_Celestina.pdf",
        "filename": "La_Celestina.pdf",
    },
]

REVIEWS = [
    ("ana", "Don Quijote de la Mancha", "Una obra maestra, profunda y muy entretenida.", 5),
    ("lucas", "Don Quijote de la Mancha", "Muy recomendada para compartir la lectura.", 4),
    ("marta", "Lazarillo de Tormes", "Buena referencia del contexto clásico español.", 4),
    ("pablo", "Lazarillo de Tormes", "Interesante y ágil, aunque más duro en algunas partes.", 3),
    ("ana", "La Celestina", "Excelente y muy rica en lenguaje y drama.", 5),
    ("lucas", "La Celestina", "Extensa pero muy intensa y bien escrita.", 4),
]


def get_or_create_user(username: str, password: str | None = None) -> User:
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            "email": f"{username}@biblioteca.local",
            "password": password or "",
        },
    )
    if password and created:
        user.set_password(password)
        user.save(update_fields=["password"])
    return user


admin_user = get_or_create_user("admin", "admin123")

for book in BOOKS:
    file_path = DOWNLOAD_DIR / book["filename"]
    if not file_path.exists():
        response = requests.get(book["url"], timeout=120)
        response.raise_for_status()
        file_path.write_bytes(response.content)

    target_pdf = MEDIA_LIBROS / book["filename"]
    if not target_pdf.exists():
        shutil.copy2(file_path, target_pdf)

    epub_target = target_pdf.with_suffix(".epub")
    if not epub_target.exists():
        pdf_to_epub(target_pdf, epub_target)

    author, _ = Autor.objects.get_or_create(
        nombre=book["author"],
        defaults={"nacionalidad": book["nacionalidad"], "creado_por": admin_user},
    )

    genre_objs = []
    for genre_name in book["genres"]:
        genre, _ = Genero.objects.get_or_create(
            nombre=genre_name,
            defaults={"creado_por": admin_user},
        )
        genre_objs.append(genre)

    libro, created = Libro.objects.get_or_create(
        nombre=book["name"],
        autor=author,
        fecha_lanzamiento=book["date"],
        defaults={"vistas": 2},
    )

    if not libro.archivo.name or not (Path(settings.MEDIA_ROOT) / libro.archivo.name).exists():
        with open(epub_target, "rb") as fh:
            libro.archivo.save(epub_target.name, File(fh), save=True)

    libro.generos.set(genre_objs)
    libro.save()
    print(f"Libro cargado: {libro.nombre} ({'nuevo' if created else 'existente'})")

for username, book_name, resenia, calificacion in REVIEWS:
    usuario = get_or_create_user(username)
    libro = Libro.objects.get(nombre=book_name)
    CalificacionUsuario.objects.update_or_create(
        usuario=usuario,
        libro=libro,
        defaults={"resenia": resenia, "calificacion": calificacion},
    )
    print(f"Reseña añadida: {usuario.username} -> {libro.nombre} ({calificacion}/5)")

print("TOTAL:")
print("Libros:", Libro.objects.count())
print("Autores:", Autor.objects.count())
print("Géneros:", Genero.objects.count())
print("Calificaciones:", CalificacionUsuario.objects.count())
print("Usuario admin:", admin_user.username, admin_user.check_password("admin123"))
