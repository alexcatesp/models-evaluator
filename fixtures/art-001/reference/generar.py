from pptx import Presentation
from pptx.util import Inches

prs = Presentation()


def diapositiva(titulo, puntos, notas):
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = titulo
    tf = s.placeholders[1].text_frame
    tf.text = puntos[0]
    for p in puntos[1:]:
        tf.add_paragraph().text = p
    s.notes_slide.notes_text_frame.text = notas
    return s


portada = prs.slides.add_slide(prs.slide_layouts[0])
portada.shapes.title.text = "Ciberseguridad básica"
portada.placeholders[1].text = "Primer curso de FP de informática"
portada.notes_slide.notes_text_frame.text = "Presentación de la sesión y de sus objetivos principales."

s = prs.slides.add_slide(prs.slide_layouts[5])
s.shapes.title.text = "Contraseñas"
tabla = s.shapes.add_table(4, 2, Inches(1), Inches(2), Inches(8), Inches(2)).table
for i, (pw, val) in enumerate([("Contraseña", "Valoración"), ("123456", "Débil"), ("verano2024", "Débil"),
                               ("caballo-lámpara-río-7", "Robusta")]):
    tabla.cell(i, 0).text, tabla.cell(i, 1).text = pw, val
s.notes_slide.notes_text_frame.text = "Explica por qué la longitud importa más que los símbolos raros."

diapositiva("Phishing", ["Correos que suplantan a un servicio", "Revisa el remitente y los enlaces"],
            "Muestra un ejemplo real de correo de phishing y pide que encuentren las pistas.")
diapositiva("Copias de seguridad", ["Regla 3-2-1: 3 copias, 2 soportes, 1 fuera de casa"],
            "Cuenta un caso de pérdida de datos por no tener copia de seguridad.")
diapositiva("Actualizaciones", ["Parchean vulnerabilidades conocidas", "Actívalas en automático"],
            "Relaciona las actualizaciones con vulnerabilidades explotadas en ataques reales.")
diapositiva("Resumen", ["Contraseñas largas y únicas", "Desconfía de los enlaces", "Copias 3-2-1",
                        "Actualiza siempre"], "Cierra con preguntas y el reto para la próxima sesión.")
prs.save("presentacion.pptx")
