# Imports básicos
from pathlib import Path

from django.shortcuts import render, redirect, get_object_or_404
from .forms import LibroForm, CalificacionForm 
from django.contrib.auth.decorators import login_required
from rest_framework import generics
from .models import Autor, Libro, Genero, CalificacionUsuario
from .serializers import AutorSerializer, LibroSerializer, GeneroSerializer, CalificacionUsuarioSerializer
from django.db.models import Q, Avg, Count
from django.contrib import messages
from rest_framework.permissions import IsAuthenticated  # Protege las vistas API
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from io import BytesIO
import base64
from django.conf import settings
from conversor import db_to_csv, reviews_to_csv

# ------------------------ Vistas API protegidas ------------------------

# Listar y crear autores
class AutorListCreateView(generics.ListCreateAPIView):
    queryset = Autor.objects.all()
    serializer_class = AutorSerializer

    def perform_create(self, serializer):
        # Asocia el autor al usuario que realiza la creación
        serializer.save(creado_por=self.request.user)

# Listar y crear géneros
class GeneroListCreateView(generics.ListCreateAPIView):
    queryset = Genero.objects.all()
    serializer_class = GeneroSerializer
    permission_classes = [IsAuthenticated]  # Requiere usuario autenticado

    def perform_create(self, serializer):
        # Asocia el género al usuario que realiza la creación
        serializer.save(creado_por=self.request.user)

# Listar y crear libros
class LibroListCreateView(generics.ListCreateAPIView):
    queryset = Libro.objects.all()
    serializer_class = LibroSerializer

# Obtener, actualizar, eliminar libro
class LibroDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Libro.objects.all()
    serializer_class = LibroSerializer

# Listar y crear calificaciones de usuario
class CalificacionUsuarioListCreateView(generics.ListCreateAPIView):
    queryset = CalificacionUsuario.objects.all()
    serializer_class = CalificacionUsuarioSerializer

# Eliminar, actualizar, obtener autor por ID
class AutorDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Autor.objects.all()
    serializer_class = AutorSerializer

# Eliminar, actualizar, obtener género por ID
class GeneroDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Genero.objects.all()
    serializer_class = GeneroSerializer

# Eliminar, actualizar, obtener calificación por ID
class CalificacionUsuarioDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = CalificacionUsuario.objects.all()
    serializer_class = CalificacionUsuarioSerializer


def build_live_statistics():
    """Calcula estadísticas desde la base de datos actual, sin depender de CSVs antiguos."""
    libros = (Libro.objects
        .prefetch_related('generos', 'calificaciones_usuario')
        .annotate(
            calificacion_media=Avg('calificaciones_usuario__calificacion'),
            calificaciones_count=Count('calificaciones_usuario__id', distinct=True),
        ))

    rows = []
    for libro in libros:
        rows.append({
            'nombre': libro.nombre,
            'autor': libro.autor.nombre if libro.autor else 'Sin autor',
            'generos': ','.join(libro.generos.values_list('nombre', flat=True)),
            'calificacion_media': float(libro.calificacion_media or 0),
            'calificaciones_count': int(libro.calificaciones_count or 0),
            'vistas': int(libro.vistas or 0),
        })

    df = pd.DataFrame(rows)
    if df.empty:
        df = pd.DataFrame(columns=['nombre', 'autor', 'generos', 'calificacion_media', 'calificaciones_count', 'vistas'])
        df_gen = pd.DataFrame(columns=['generos', 'calificacion_media'])
    else:
        df['generos'] = df['generos'].fillna('').astype(str).str.split(',')
        df_gen = df.explode('generos')

    if 'generos' in df_gen.columns:
        df_gen['generos'] = df_gen['generos'].fillna('').astype(str).str.strip()

    genero_counts = df_gen['generos'][df_gen['generos'] != ''].value_counts() if not df_gen.empty else pd.Series(dtype=int)
    usuario_counts = pd.Series(
        dict(CalificacionUsuario.objects.values('usuario__username').annotate(count=Count('id')).order_by('-count').values_list('usuario__username', 'count')),
        dtype=int,
    )

    top_user = usuario_counts.idxmax() if not usuario_counts.empty else 'N/A'
    top_user_count = int(usuario_counts.max()) if not usuario_counts.empty else 0
    genero_mas = genero_counts.idxmax() if not genero_counts.empty else 'N/A'
    genero_mas_count = int(genero_counts.max()) if not genero_counts.empty else 0
    genero_menos = genero_counts.idxmin() if not genero_counts.empty else 'N/A'
    genero_menos_count = int(genero_counts.min()) if not genero_counts.empty else 0

    if 'calificacion_media' in df.columns and not df.empty:
        best_idx = df['calificacion_media'].idxmax()
        book_best = df.loc[best_idx, 'nombre']
        book_best_count = int(df.loc[best_idx, 'calificaciones_count']) if 'calificaciones_count' in df.columns else 0
        worst_idx = df['calificacion_media'].idxmin()
        book_worst = df.loc[worst_idx, 'nombre']
        book_worst_count = int(df.loc[worst_idx, 'calificaciones_count']) if 'calificaciones_count' in df.columns else 0
    else:
        book_best = 'N/A'
        book_best_count = 0
        book_worst = 'N/A'
        book_worst_count = 0

    top_reviews = (
        df.sort_values('calificaciones_count', ascending=False)
        .head(10)
        .set_index('nombre')['calificaciones_count']
    ) if 'calificaciones_count' in df.columns and not df.empty else pd.Series(dtype=int)

    if 'autor' in df.columns and 'calificacion_media' in df.columns and not df.empty:
        avg_by_author = (df.groupby('autor')['calificacion_media'].mean().sort_values(ascending=False).head(10))
    else:
        avg_by_author = pd.Series(dtype=float)

    if 'calificacion_media' in df_gen.columns and not df_gen.empty:
        avg_by_genre = (df_gen.groupby('generos')['calificacion_media'].mean().sort_values(ascending=False))
    else:
        avg_by_genre = pd.Series(dtype=float)

    books_no_rating = df[df['calificaciones_count'] == 0]['nombre'].tolist() if 'calificaciones_count' in df.columns and not df.empty else []

    return {
        'df': df,
        'df_gen': df_gen,
        'usuario_counts': usuario_counts,
        'top_user': top_user,
        'top_user_count': top_user_count,
        'genero_mas': genero_mas,
        'genero_mas_count': genero_mas_count,
        'genero_menos': genero_menos,
        'genero_menos_count': genero_menos_count,
        'book_best': book_best,
        'book_best_count': book_best_count,
        'book_worst': book_worst,
        'book_worst_count': book_worst_count,
        'top_reviews': top_reviews,
        'avg_by_author': avg_by_author,
        'avg_by_genre': avg_by_genre,
        'books_no_rating': books_no_rating,
    }

# ------------------------ Vistas HTML ------------------------

# Subir un nuevo libro (vista con formulario HTML)
@login_required
def subir_libro(request):
    libro = None
    mensaje = None

    if request.method == 'POST':
        form = LibroForm(request.POST, request.FILES)
        # Actualizamos queryset de autores y géneros
        form.fields['autor'].queryset = Autor.objects.all()
        form.fields['generos'].queryset = Genero.objects.all()

        if form.is_valid():
            libro = form.save()
            mensaje = "¡Libro subido correctamente!"
            form = LibroForm()  # Limpiamos formulario
    else:
        form = LibroForm()
        form.fields['autor'].queryset = Autor.objects.all()
        form.fields['generos'].queryset = Genero.objects.all()

    return render(request, 'libros/subir_libro.html', {
        'form': form,
        'libro': libro,
        'mensaje': mensaje
    })

# Calificar un libro (vista con formulario HTML)
@login_required
def calificar_libro(request, libro_id):
    libro = get_object_or_404(Libro, id=libro_id)

    if request.method == 'POST':
        form = CalificacionForm(request.POST)
        if form.is_valid():
            calificacion = form.save(commit=False)
            calificacion.usuario = request.user
            calificacion.libro = libro
            calificacion.save()
            return redirect('ver_libro', pk=libro.id)
    else:
        form = CalificacionForm()

    return render(request, 'libros/calificar_libro.html', {
        'libro': libro,
        'form': form
    })

# Biblioteca de libros con buscador
@login_required
def biblioteca_libros(request):
    query = request.GET.get("q")
    if query:
        libros = Libro.objects.filter(
            Q(nombre__icontains=query) |
            Q(autor__nombre__icontains=query)
        )
    else:
        libros = Libro.objects.all()

    return render(request, 'libros/biblioteca_libros.html', {'libros': libros})

# Eliminar un libro
@login_required
def eliminar_libro(request, pk):
    libro = get_object_or_404(Libro, pk=pk)
    libro.delete()
    messages.success(request, "Libro eliminado correctamente.")
    return redirect('biblioteca_libros')

# Editar un libro
@login_required
def editar_libro(request, pk):
    libro = get_object_or_404(Libro, pk=pk)
    mensaje = None

    if request.method == 'POST':
        form = LibroForm(request.POST, request.FILES, instance=libro)
        if form.is_valid():
            form.save()
            mensaje = "¡Libro actualizado correctamente!"
            return redirect('biblioteca_libros')
    else:
        form = LibroForm(instance=libro)

    return render(request, 'libros/editar_libro.html', {
        'form': form,
        'libro': libro,
        'mensaje': mensaje
    })

def _get_book_download_links(libro):
    if not libro.archivo:
        return {'pdf_url': '', 'epub_url': '', 'reader_url': ''}

    relative_name = str(libro.archivo).replace('\\', '/')
    relative_path = Path(relative_name)
    media_root = Path(settings.MEDIA_ROOT)
    current_ext = relative_path.suffix.lower()

    def find_sibling(extension: str):
        candidates = [
            media_root / relative_path.with_suffix(extension),
            media_root / relative_path.parent / f'{relative_path.stem}{extension}',
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate

        stem = relative_path.stem.lower()
        folder = media_root / relative_path.parent
        for match in folder.glob(f'*{extension}'):
            match_stem = match.stem.lower()
            if match_stem == stem or match_stem.startswith(f'{stem}_') or stem.startswith(f'{match_stem}_'):
                return match
        return None

    pdf_file = find_sibling('.pdf') if current_ext != '.pdf' else media_root / relative_path
    epub_file = find_sibling('.epub') if current_ext != '.epub' else media_root / relative_path

    pdf_url = libro.archivo.url if current_ext == '.pdf' else ''
    epub_url = libro.archivo.url if current_ext == '.epub' else ''

    if not pdf_url and pdf_file and pdf_file.exists():
        pdf_url = (settings.MEDIA_URL.rstrip('/') + '/' + str(pdf_file.relative_to(media_root)).replace('\\', '/')).lstrip('/')
    if not epub_url and epub_file and epub_file.exists():
        epub_url = (settings.MEDIA_URL.rstrip('/') + '/' + str(epub_file.relative_to(media_root)).replace('\\', '/')).lstrip('/')

    reader_url = epub_url if epub_url else pdf_url if pdf_url else libro.archivo.url

    return {
        'pdf_url': pdf_url if pdf_url.endswith('.pdf') else '',
        'epub_url': epub_url if epub_url.endswith('.epub') else '',
        'reader_url': reader_url,
    }


# Ver detalle del libro (con reseñas)
@login_required
def ver_libro(request, pk):
    libro = get_object_or_404(Libro, pk=pk)
    libro.vistas = (libro.vistas or 0) + 1
    libro.save(update_fields=['vistas'])
    reseñas = CalificacionUsuario.objects.filter(libro=libro).order_by('-fecha')
    download_links = _get_book_download_links(libro)
    return render(request, 'libros/ver_libro.html', {
        'libro': libro,
        'reseñas': reseñas,
        'pdf_url': download_links['pdf_url'],
        'epub_url': download_links['epub_url'],
        'reader_url': download_links['reader_url'],
    })
# ---------- Vista de estadísticas ----------
@login_required
def estadisticas_view(request):
    """Muestra gráficos estadísticos generados desde la base de datos actual."""
    stats = build_live_statistics()
    df = stats['df']
    df_gen = stats['df_gen']
    usuario_counts = stats['usuario_counts']
    genero_counts = df_gen['generos'][df_gen['generos'] != ''].value_counts() if not df_gen.empty else pd.Series(dtype=int)

    fig1, ax1 = plt.subplots()
    if not genero_counts.empty:
        genero_counts.plot(kind='bar', ax=ax1, color=plt.cm.Paired.colors)
    else:
        ax1.text(0.5, 0.5, 'Sin datos', ha='center', va='center')
    ax1.set_xlabel('Género')
    ax1.set_ylabel('Cantidad de libros')
    ax1.set_title('Libros por género')
    img1 = BytesIO(); fig1.tight_layout(); fig1.savefig(img1, format='png'); plt.close(fig1); img1.seek(0)
    grafico_genero = base64.b64encode(img1.read()).decode('utf-8')

    fig2, ax2 = plt.subplots(figsize=(10, 5))
    if 'calificacion_media' in df.columns and not df.empty:
        top_n = min(10, len(df))
        df_top = df.sort_values('calificacion_media', ascending=False).head(top_n)
        nombres = df_top['nombre']
        calificaciones = df_top['calificacion_media']
        colores = plt.cm.tab10.colors
        barras = ax2.barh(nombres[::-1], calificaciones[::-1], color=colores)
        ax2.set_xlabel('Calificación promedio')
        ax2.set_title(f'Top {top_n} libros mejor calificados')
        ax2.set_xlim(0, 5)
        ax2.tick_params(axis='y', labelsize=9)
        for i, barra in enumerate(barras):
            ancho = barra.get_width()
            ax2.text(ancho + 0.05, barra.get_y() + barra.get_height()/2,
                     f'{calificaciones.iloc[::-1].iloc[i]:.1f}', va='center', fontsize=8)
        fig2.tight_layout()
    else:
        ax2.text(0.5, 0.5, 'Sin datos', ha='center', va='center')
    img2 = BytesIO(); fig2.savefig(img2, format='png', dpi=150); plt.close(fig2); img2.seek(0)
    grafico_calificacion = base64.b64encode(img2.read()).decode('utf-8')

    fig3, ax3 = plt.subplots()
    if not usuario_counts.empty:
        usuario_counts.plot(kind='bar', ax=ax3, color=plt.cm.viridis.colors)
    else:
        ax3.text(0.5, 0.5, 'Sin datos', ha='center', va='center')
    ax3.set_xlabel('Usuario')
    ax3.set_ylabel('Cantidad de reseñas')
    ax3.set_title('Reseñas por usuario')
    fig3.tight_layout(); img3 = BytesIO(); fig3.savefig(img3, format='png'); plt.close(fig3); img3.seek(0)
    grafico_usuarios = base64.b64encode(img3.read()).decode('utf-8')

    top_reviews = stats['top_reviews']
    fig4, ax4 = plt.subplots()
    if not top_reviews.empty:
        top_reviews.plot(kind='bar', ax=ax4, color=plt.cm.Dark2.colors)
    else:
        ax4.text(0.5, 0.5, 'Sin datos', ha='center', va='center')
    ax4.set_xlabel('Libro')
    ax4.set_ylabel('Reseñas')
    ax4.set_title('Top libros con reseñas')
    fig4.tight_layout(); img4 = BytesIO(); fig4.savefig(img4, format='png'); plt.close(fig4); img4.seek(0)
    grafico_top_reviews = base64.b64encode(img4.read()).decode('utf-8')

    avg_by_author = stats['avg_by_author']
    fig5, ax5 = plt.subplots()
    if not avg_by_author.empty:
        avg_by_author.plot(kind='bar', ax=ax5, color=plt.cm.Set3.colors)
    else:
        ax5.text(0.5, 0.5, 'Sin datos', ha='center', va='center')
    ax5.set_xlabel('Autor')
    ax5.set_ylabel('Promedio de calificaciones')
    ax5.set_title('Promedio por autor')
    fig5.tight_layout(); img5 = BytesIO(); fig5.savefig(img5, format='png'); plt.close(fig5); img5.seek(0)
    grafico_autor = base64.b64encode(img5.read()).decode('utf-8')

    avg_by_genre = stats['avg_by_genre']
    fig6, ax6 = plt.subplots()
    if not avg_by_genre.empty:
        avg_by_genre.plot(kind='bar', ax=ax6, color=plt.cm.Pastel1.colors)
    else:
        ax6.text(0.5, 0.5, 'Sin datos', ha='center', va='center')
    ax6.set_xlabel('Género')
    ax6.set_ylabel('Promedio de calificaciones')
    ax6.set_title('Promedio por género')
    fig6.tight_layout(); img6 = BytesIO(); fig6.savefig(img6, format='png'); plt.close(fig6); img6.seek(0)
    grafico_genero_prom = base64.b64encode(img6.read()).decode('utf-8')

    context = {
        'genero_mas': stats['genero_mas'],
        'genero_mas_count': stats['genero_mas_count'],
        'genero_menos': stats['genero_menos'],
        'genero_menos_count': stats['genero_menos_count'],
        'book_best': stats['book_best'],
        'book_best_count': stats['book_best_count'],
        'book_worst': stats['book_worst'],
        'book_worst_count': stats['book_worst_count'],
        'top_user': stats['top_user'],
        'top_user_count': stats['top_user_count'],
        'grafico_genero': grafico_genero,
        'grafico_calificacion': grafico_calificacion,
        'grafico_usuarios': grafico_usuarios,
        'grafico_top_reviews': grafico_top_reviews,
        'grafico_autor': grafico_autor,
        'grafico_genero_prom': grafico_genero_prom,
        'books_no_rating': stats['books_no_rating'],
    }
    return render(request, 'libros/estadisticas.html', context)
