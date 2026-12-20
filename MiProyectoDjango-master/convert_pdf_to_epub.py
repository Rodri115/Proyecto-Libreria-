from pathlib import Path
import html
import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'miApp.settings')

from django import setup
setup()

from django.conf import settings
from django.core.files import File
from pypdf import PdfReader
from ebooklib import epub

from libros.models import Libro


def pdf_to_epub(pdf_path: Path, epub_path: Path):
    reader = PdfReader(str(pdf_path))
    chapters = []

    for page_num, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or '').replace('\x00', '')
        text = html.escape(text).replace('\n', '<br>')
        chapters.append(f'<h2>Página {page_num}</h2><p>{text}</p>')

    if not chapters:
        chapters.append('<h2>Sin contenido</h2><p>Este archivo PDF no contiene texto extraíble.</p>')

    book = epub.EpubBook()
    book.set_identifier(pdf_path.stem)
    book.set_title(pdf_path.stem.replace('_', ' '))
    book.set_language('es')
    book.add_author('Autor desconocido')

    chapter = epub.EpubHtml(title='Contenido', file_name='chapters.xhtml', lang='es')
    chapter.content = '<html><body>' + ''.join(chapters) + '</body></html>'
    book.add_item(chapter)
    book.toc = (chapter,)

    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = ['nav', chapter]
    book.css = '.body { font-family: sans-serif; } p { margin-bottom: 1em; }'

    epub.write_epub(str(epub_path), book)


def convert_books_to_epub():
    for libro in Libro.objects.all():
        archivo = libro.archivo
        if not archivo:
            continue

        pdf_path = Path(settings.MEDIA_ROOT) / archivo.name
        if not pdf_path.exists() or pdf_path.suffix.lower() != '.pdf':
            continue

        epub_path = pdf_path.with_suffix('.epub')
        if epub_path.exists():
            converted_name = epub_path.name
        else:
            pdf_to_epub(pdf_path, epub_path)
            converted_name = epub_path.name

        relative_name = epub_path.relative_to(settings.MEDIA_ROOT).as_posix()
        libro.archivo.name = relative_name
        libro.save(update_fields=['archivo'])
        print(f'Libro actualizado: {libro.nombre} -> {relative_name}')


if __name__ == '__main__':
    convert_books_to_epub()
