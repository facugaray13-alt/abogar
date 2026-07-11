import json
import os
from pypdf import PdfReader
from google import genai
from google.genai import types

# Configuración del cliente de Gemini
client = genai.Client(api_key="AQ.Ab8RN6KA1tE4iF6lxVKMtphVerll4q3Pd6VjGmjNiVmRfA0d_g")

def extraer_texto_por_bloques(ruta_pdf, max_paginas_por_bloque=5):
    """Lee el PDF y agrupa el texto en bloques de varias páginas para no saturar el JSON de salida."""
    lector = PdfReader(ruta_pdf)
    bloques = []
    texto_actual = ""
    
    for i, pagina in enumerate(lector.pages):
        texto_actual += pagina.extract_text() + "\n"
        # Cada X páginas, o si es la última, cerramos un bloque
        if (i + 1) % max_paginas_por_bloque == 0 or (i + 1) == len(lector.pages):
            bloques.append(texto_actual)
            texto_actual = ""
    return bloques

def parsear_bloque_a_json(texto_bloque):
    """Envía un bloque de texto a Gemini y devuelve la lista de preguntas parseada."""
    instruccion = (
        "Extrae las preguntas de opción múltiple del texto de examen de abogacía provisto. "
        "Devuelve ESTRICTAMENTE un arreglo JSON con objetos que tengan esta estructura exacta:\n"
        "[{\"id\": 1, \"pregunta\": \"Texto...\", \"opciones\": [\"A\", \"B\", \"C\"], \"correcta\": 0}]\n"
        "Donde 'correcta' es el índice (0, 1, 2...) de la opción válida. No agregues texto extra fuera del JSON."
    )

    config = types.GenerateContentConfig(
        system_instruction=instruccion,
        temperature=0.1,
        response_mime_type="application/json",
    )
    
    response = client.models.generate_content(
        model='gemini-3.5-flash',
        contents=f"Texto del examen:\n\n{texto_bloque}",
        config=config
    )
    
    # Intentamos cargar el fragmento JSON obtenido
    return json.loads(response.text)

if __name__ == "__main__":
    # --- CONFIGURACIÓN ANTES DE CORRER EL SCRIPT ---
    # 1. Poné acá el nombre del archivo PDF que vas a leer:
    archivo_pdf = "examenes/parcial2.pdf"  # O "parcial1.pdf", "parcial3.pdf", etc.
    
    # 2. Poné acá cómo querés que se llame el JSON resultante para la app:
    nombre_salida_json = "parcial2.json"  # O "parcial1.json", "parcial3.json", etc.
    # -----------------------------------------------

    ruta_del_pdf = f"examenes/{archivo_pdf}"
    if not os.path.exists(ruta_del_pdf):
        ruta_del_pdf = archivo_pdf

    if not os.path.exists(ruta_del_pdf):
        print(f"❌ Error: No se encontró el archivo '{archivo_pdf}' ni en la raíz ni en 'examenes/'.")
        exit()

    print(f"Extrayendo texto de: {ruta_del_pdf}...")
    
    try:
        bloques_texto = extraer_texto_por_bloques(ruta_del_pdf, max_paginas_por_bloque=4)
        todas_las_preguntas = []
        contador_id = 1
        
        print(f"Se dividió el examen en {len(bloques_texto)} partes.")
        
        for idx, bloque in enumerate(bloques_texto):
            print(f"Procesando parte {idx + 1} de {len(bloques_texto)} con Gemini 3.5...")
            try:
                preguntas_bloque = parsear_bloque_a_json(bloque)
                if isinstance(preguntas_bloque, list):
                    for p in preguntas_bloque:
                        p["id"] = contador_id
                        todas_las_preguntas.append(p)
                        contador_id += 1
            except json.JSONDecodeError as je:
                print(f"⚠️ Alerta en la parte {idx + 1}, saltando bloque... ({je})")
                continue

        # Guardamos con el nombre específico que elegiste arriba
        with open(nombre_salida_json, 'w', encoding='utf-8') as f:
            json.dump(todas_las_preguntas, f, indent=2, ensure_ascii=False)
            
        print(f"\n¡Éxito absoluto! Se guardaron {len(todas_las_preguntas)} preguntas en '{nombre_salida_json}'.")
        
    except Exception as e:
        print(f"Ocurrió un error general: {e}")

        # Guardamos el consolidado total en preguntas.json
        with open('parcial2.json', 'w', encoding='utf-8') as f:
            json.dump(todas_las_preguntas, f, indent=2, ensure_ascii=False)
            
        print(f"\n¡Éxito absoluto! Se guardaron {len(todas_las_preguntas)} preguntas correctamente en 'parcial2.json'.")
        
    except Exception as e:
        print(f"Ocurrió un error general en el procesamiento: {e}")