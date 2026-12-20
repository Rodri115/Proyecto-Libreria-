from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from libros.models import Autor, CalificacionUsuario, Genero, Libro


class BibliotecaLiveStatsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='tester', password='123456')
        self.other_user = User.objects.create_user(username='tester2', password='123456')
        self.autor = Autor.objects.create(nombre='Autor Test', nacionalidad='Argentina', creado_por=self.user)
        self.genero = Genero.objects.create(nombre='Ficción', creado_por=self.user)
        self.libro = Libro.objects.create(
            nombre='Libro de prueba',
            autor=self.autor,
            fecha_lanzamiento='2024-01-01',
            archivo=SimpleUploadedFile('libro.pdf', b'%PDF-1.4', content_type='application/pdf'),
        )
        self.libro.generos.set([self.genero])

        media_dir = Path(settings.MEDIA_ROOT) / 'libros'
        media_dir.mkdir(parents=True, exist_ok=True)
        uploaded_name = Path(self.libro.archivo.name)
        epub_name = uploaded_name.with_suffix('.epub')
        (media_dir / epub_name.name).write_bytes(b'EPUB-test-file')

        self.client.force_login(self.user)

    def test_ver_libro_increments_vistas(self):
        self.assertEqual(self.libro.vistas, 2)

        self.client.get(reverse('ver_libro', args=[self.libro.pk]))

        self.libro.refresh_from_db()
        self.assertEqual(self.libro.vistas, 3)

    def test_statistics_are_recalculated_from_live_database(self):
        CalificacionUsuario.objects.create(
            usuario=self.user,
            libro=self.libro,
            resenia='Muy bueno',
            calificacion=5,
        )
        CalificacionUsuario.objects.create(
            usuario=self.other_user,
            libro=self.libro,
            resenia='Regular',
            calificacion=2,
        )

        response = self.client.get(reverse('estadisticas'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['book_best_count'], 2)

        CalificacionUsuario.objects.create(
            usuario=self.user,
            libro=self.libro,
            resenia='Otra reseña',
            calificacion=1,
        )

        response = self.client.get(reverse('estadisticas'))
        self.assertEqual(response.context['book_best_count'], 3)

    def test_ver_libro_uses_original_inline_reader_with_both_formats(self):
        response = self.client.get(reverse('ver_libro', args=[self.libro.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'epubjs')
        self.assertContains(response, 'Lectura en línea')
        self.assertContains(response, 'Descargar EPUB')
        self.assertContains(response, 'Descargar PDF')
