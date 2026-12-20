from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

project_root = r'C:\Users\rodri\Downloads\MiProyectoDjango-master\MiProyectoDjango-master'
out_file = project_root + r'\Presentacion_Examen_Biblioteca_Digital.docx'

doc = Document()
style = doc.styles['Normal']
style.font.name = 'Calibri'
style.font.size = Pt(11)

# Portada
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Biblioteca Digital')
run.bold = True
run.font.size = Pt(24)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Proyecto para examen final')
run.bold = True
run.font.size = Pt(16)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Grupo N° 4')
run.font.size = Pt(14)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Miembros: Rodrigo, Ana y Junior')
run.font.size = Pt(12)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('Hora de examen: 19:30')
run.font.size = Pt(12)

# Índice
p = doc.add_paragraph()
p.add_run('Índice').bold = True
p.runs[0].font.size = Pt(16)

for item in [
    '1. Descripción del proyecto',
    '2. Objetivos del sistema',
    '3. Integrantes y roles',
    '4. Funcionalidades implementadas',
    '5. Tecnologías utilizadas',
    '6. Demostración práctica',
    '7. Pruebas y validación',
    '8. Cierre y preguntas',
]:
    doc.add_paragraph(item)

# Descripción
for heading, text in [
    ('Descripción del proyecto', 'Este proyecto consiste en una Biblioteca Digital desarrollada con Django, orientada a la gestión de libros, reseñas y estadísticas. El sistema permite a los usuarios registrarse, iniciar sesión, consultar el catálogo, visualizar libros en línea, descargarlos y participar en la comunidad de lectura mediante valoraciones y comentarios.'),
    ('Objetivos del sistema', 'El objetivo principal es ofrecer una experiencia sencilla para consultar libros y realizar actividades de lectura y valoración. Además, se busca que el sistema sea seguro, funcional y visualmente claro, con estadísticas automáticas y un catálogo ordenado para los usuarios autorizados.'),
]:
    para = doc.add_paragraph()
    para.add_run(heading).bold = True
    para.runs[0].font.size = Pt(16)
    doc.add_paragraph(text)

# Roles
section = doc.add_paragraph(); section.add_run('Integrantes y roles').bold = True; section.runs[0].font.size = Pt(16)
rows = [
    ('Rodrigo', 'Presentación general del proyecto, explicación de la arquitectura, validación de la app y demostración en navegador.'),
    ('Ana', 'Gestión de usuarios, autenticación, registro y flujo de acceso seguro. Revisión del CRUD de libros.'),
    ('Junior', 'Sistema de reseñas, estadísticas, carga de contenido y pruebas de funcionamiento general.'),
]
table = doc.add_table(rows=1, cols=2)
table.style = 'Table Grid'
headers = table.rows[0].cells
headers[0].text = 'Integrante'
headers[1].text = 'Rol principal'
for member, role in rows:
    row = table.add_row().cells
    row[0].text = member
    row[1].text = role

# Requisitos funcionales
section = doc.add_paragraph(); section.add_run('Funcionalidades implementadas').bold = True; section.runs[0].font.size = Pt(16)
features = [
    'Registro e Inicio de Sesión: sistema completo de usuarios y autenticación.',
    'Gestión de Libros (CRUD): añadir, modificar, eliminar y listar libros.',
    'Visualización y descarga: lectura online y opción de descarga en PDF y EPUB.',
    'Sistema de Reseñas: valoración con reseñas de usuarios.',
    'Sistema de Estadísticas: promedio por libro, géneros, vistas y análisis de actividad.',
]
for item in features:
    doc.add_paragraph(item, style='List Bullet')

# Tecnologías
section = doc.add_paragraph(); section.add_run('Tecnologías utilizadas').bold = True; section.runs[0].font.size = Pt(16)
tech = [
    'Python 3.11',
    'Django 5.2.1',
    'SQLite como base de datos de desarrollo',
    'Django REST Framework',
    'Bootstrap para la interfaz',
    'Matplotlib y Pandas para estadísticas',
    'epub.js para lectura en línea',
    'FileField y validación de archivos EPUB/PDF',
]
for item in tech:
    doc.add_paragraph(item, style='List Bullet')

# Demostración
section = doc.add_paragraph(); section.add_run('Demostración práctica').bold = True; section.runs[0].font.size = Pt(16)
steps = [
    '1. Abrir la aplicación en http://127.0.0.1:8000/',
    '2. Mostrar el registro o login de usuario.',
    '3. Iniciar sesión con un usuario válido.',
    '4. Entrar a la biblioteca y navegar por los libros disponibles.',
    '5. Abrir un libro y mostrar la vista de detalle.',
    '6. Mostrar la lectura online del libro EPUB.',
    '7. Descargar el libro en PDF o EPUB.',
    '8. Dejar una reseña y mostrar la calificación del usuario.',
    '9. Revisar la vista de estadísticas automáticas.',
    '10. Explicar cómo el sistema calcula métricas en tiempo real a partir de la Base de Datos.',
]
for item in steps:
    doc.add_paragraph(item)

# Validación
section = doc.add_paragraph(); section.add_run('Pruebas y validación').bold = True; section.runs[0].font.size = Pt(16)
validations = [
    'Se ejecuta el comando: python manage.py test libros',
    'Resultado verificado: 3 pruebas ejecutadas y OK.',
    'Se comprueba que la app se inicia sin errores.',
    'Se validan las rutas de archivos y la lectura de libros.',
    'Se revisa el comportamiento del sistema de estadísticas y vistas de usuarios.',
]
for item in validations:
    doc.add_paragraph(item, style='List Bullet')

# Requisitos vs solución
section = doc.add_paragraph(); section.add_run('Relación requisitos del examen con el sistema').bold = True; section.runs[0].font.size = Pt(16)
req_table = doc.add_table(rows=1, cols=3)
req_table.style = 'Table Grid'
headers = req_table.rows[0].cells
headers[0].text = 'Requisito'
headers[1].text = 'Implementación'
headers[2].text = 'Estado'
rows = [
    ('Registro e Inicio de Sesión', 'Sistema de usuarios con autenticación y acceso protegido.', 'Cumplido'),
    ('Gestión de libros', 'CRUD con formularios y vista de biblioteca.', 'Cumplido'),
    ('Visualización y descarga', 'Lectura online + descarga PDF/EPUB.', 'Cumplido'),
    ('Sistema de reseñas', 'Usuarios pueden calificar y comentar.', 'Cumplido'),
    ('Sistema de estadísticas', 'Gráficos y métricas automáticas.', 'Cumplido'),
]
for req, impl, estado in rows:
    row = req_table.add_row().cells
    row[0].text = req
    row[1].text = impl
    row[2].text = estado

# Plan de defensa 30 minutos
section = doc.add_paragraph(); section.add_run('Plan de presentación de 30 minutos').bold = True; section.runs[0].font.size = Pt(16)
plan = [
    '0-5 min: presentación del equipo y del proyecto.',
    '5-12 min: explicación del problema, objetivo y arquitectura.',
    '12-20 min: demostración de registro, biblioteca, reseñas y visualización.',
    '20-25 min: estadísticas y pruebas del sistema.',
    '25-30 min: cierre, respuesta a dudas y demostración final.',
]
for item in plan:
    doc.add_paragraph(item)

# Cierre
section = doc.add_paragraph(); section.add_run('Mensaje final para la defensa').bold = True; section.runs[0].font.size = Pt(16)
doc.add_paragraph('Nuestra biblioteca digital permite gestionar libros, fomentar la lectura, facilitar la descarga y reforzar la interacción con los usuarios mediante reseñas y estadísticas automáticas. El proyecto fue desarrollado con Django, ha sido probado y cumple con los requisitos funcionales del examen.')

# Firmas / cierre
for name in ['Rodrigo', 'Ana', 'Junior']:
    doc.add_paragraph(name)

# Save
try:
    doc.save(out_file)
    print('DOCX created:', out_file)
except Exception as exc:
    print('ERROR:', exc)
