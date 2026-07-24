import os
from google import genai
from PIL import Image
import streamlit as st
import time 
import base64
import streamlit.components.v1 as components

# ==========================================
# CONFIGURACIÓN DE LA PÁGINA
# ==========================================
st.set_page_config(page_title="Planillas PWTF", page_icon="📋", layout="wide")

# ==========================================
# GESTIÓN DEL ESTADO DE IMÁGENES Y FORMULARIO
# ==========================================
if "uploaded_files" not in st.session_state:
    st.session_state.uploaded_files = []

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

# ==========================================
# COMPONENTE JS: CAPTURA DE CTRL + V GLOBAL
# ==========================================
st.components.v1.html(
    """
    <script>
    const streamlitDoc = window.parent.document;
    if (!window.pasteListenerAdded) {
        window.pasteListenerAdded = true;
        streamlitDoc.addEventListener('paste', function(e) {
            const items = (e.clipboardData || e.originalEvent.clipboardData).items;
            for (let index in items) {
                const item = items[index];
                if (item.kind === 'file') {
                    const blob = item.getAsFile();
                    const reader = new FileReader();
                    reader.onload = function(event) {
                        const fileInput = streamlitDoc.querySelector('input[type="file"]');
                        if (fileInput) {
                            fetch(event.target.result)
                            .then(res => res.blob())
                            .then(blobData => {
                                const file = new File([blobData], "captura_" + Date.now() + ".png", { type: "image/png" });
                                const dataTransfer = new DataTransfer();
                                dataTransfer.items.add(file);
                                fileInput.files = dataTransfer.files;
                                fileInput.dispatchEvent(new Event('change', { bubbles: true }));
                            });
                        }
                    };
                    reader.readAsDataURL(blob);
                }
            }
        });
    }
    </script>
    """,
    height=0,
)

# ==========================================
# ESTILOS CSS
# ==========================================
st.markdown("""
    <style>
    .stApp {
        background-color: #080b11;
        color: #e0e0e0;
    }
    header[data-testid="stHeader"] {
        display: none !important;
    }
    h1 {
        color: #ffffff !important;
        font-weight: 800 !important;
    }
    h2 {
        color: #38bdf8 !important;
        font-size: 1.2rem !important;
    }
    .stTextInput>div>div>input, .stTextArea>div>div>textarea, .stSelectbox>div>div>div {
        background-color: #111928 !important;
        color: #ffffff !important;
        border-radius: 8px !important;
        border: 1px solid #1f2937 !important;
    }
    .stTextInput>div>div>input:focus, .stTextArea>div>div>textarea:focus {
        border-color: #38bdf8 !important;
        box-shadow: 0 0 0 1px #38bdf8 !important;
    }
    div[data-testid="stForm"] label {
        color: #d1d5db !important;
        font-size: 0.9rem !important;
        font-weight: 600 !important;
    }
    section[data-testid="stFileUploadDropzone"] {
        display: none !important;
    }
    div[data-testid="stFileUploader"] section {
        display: none !important;
    }
    div[data-testid="stFormSubmitButton"] > button {
        background-color: #3b82f6 !important;
        color: white !important;
        border-radius: 8px !important;
        padding: 0.75rem 1.5rem !important;
        font-weight: 700 !important;
        border: none !important;
        width: 100% !important;
    }
    div[data-testid="stFormSubmitButton"] > button:hover {
        background-color: #2563eb !important;
    }
    section[data-testid="stSidebar"] {
        display: none;
    }
    .zona-pegado {
        background-color: #111928;
        border: 2px dashed #38bdf8;
        border-radius: 12px;
        padding: 1.8rem 1rem;
        text-align: center;
        color: #9ca3af;
        margin-top: 0.5rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    .zona-pegado span {
        color: #ffffff;
        font-weight: 600;
        font-size: 1rem;
    }
    .seguridad-box {
        background-color: #111928;
        border-radius: 10px;
        padding: 1.5rem;
        border: 1px solid #1f2937;
        margin-top: 2rem;
    }
    .seguridad-titulo {
        color: #ffffff;
        font-weight: bold;
        margin-bottom: 0.5rem;
    }
    .seguridad-texto {
        color: #9ca3af;
        font-size: 0.9rem;
    }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# LÓGICA DE GEMINI (DINÁMICA)
# ==========================================
API_KEY_REAL = st.secrets["GEMINI_API_KEY"]

def procesar_imagenes_con_gemini(imagenes, tipo_formulario, estructura_personalizada, datos_manuales):
    try:
        imagenes_cargadas = [Image.open(img) for img in imagenes]
        client = genai.Client(api_key=API_KEY_REAL)
        
        if tipo_formulario == "Formulario PWTF (Estándar)":
            prompt = f"""
            Analiza el conjunto de capturas de pantalla proporcionadas. Todas pertenecen al mismo contexto o flujo de trabajo. 
            Extrae y unifica la información de todas las imágenes para completar un único formulario técnico consolidado. 
            Si un dato se encuentra repartido entre las imágenes, júntalo. Si algún campo no aparece en ninguna de las imágenes, déjalo en blanco. 
            El DAÑO debe ser una descripción breve de la falla del abonado. No agregues información adicional ni comentarios.
            
            Devuelve estrictamente la información combinada con este formato exacto:
            -PTF
            -NOM: 
            -DNI DEL ABONADO: 
            -CLIENTE: 
            -TEL: 
            -MAIL: 
            -DAÑO: 
            -Operador elevo a CBS: {datos_manuales['operador_CBS']}
            -OBSERVACIÓN DE LA FALLA DEL ABONADO Y RESOLUCIÓN: 
            -OBSERVACIÓN DEL PORQUE SE MAL ESCALA EL CASO: {datos_manuales['obs_mal_escalado']}
            -NOTA ECO: {datos_manuales['nota_eco']}
            -ITTS ID: {datos_manuales['itts_id']}
            """
        else:
            prompt = f"""
            Analiza el conjunto de capturas de pantalla proporcionadas. 
            Tu objetivo es extraer información exclusivamente de las imágenes para rellenar la estructura de campos requerida a continuación.
            Si un campo de la estructura no tiene información en las capturas, déjalo vacío o en blanco. No inventes datos que no aparezcan visualmente.

            ESTRUCTURA DE CAMPOS REQUERIDA:
            {estructura_personalizada}

            Devuelve únicamente el formulario completado limpiamente respetando la estructura solicitada.
            """

        contenido = imagenes_cargadas + [prompt]
        response = client.models.generate_content(
            model='gemini-3.6-flash',
            contents=contenido
        )
        return response.text
    except Exception as e:
        return f"Ocurrió un error al procesar con la IA: {e}"

# ==========================================
# VENTANA MODAL NATIVA
# ==========================================
@st.dialog("📋 Formulario Generado")
def mostrar_modal_resultado(texto):
    st.write("Aquí tienes el resultado unificado listo para copiar:")
    st.code(texto, language="text")
    if st.button("Cerrar ventana", type="primary"):
        st.rerun()

# ==========================================
# INTERFAZ PRINCIPAL
# ==========================================
st.title("Planillas PWTF 📋")
st.write("Sube o pega tus capturas de pantalla y selecciona el tipo de plantilla para autocompletar la información de forma automática.") 

col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.markdown("<h2>1. Configuración y Datos</h2>", unsafe_allow_html=True)
    
    tipo_formulario = st.selectbox(
        "Selecciona el tipo de formulario:",
        ["Formulario PWTF (Estándar)", "Planilla CBS"],
    )
    
    estructura_personalizada = ""
    if tipo_formulario == "Planilla CBS":
        estructura_personalizada = st.text_area(
            "Planilla CBS:",
            
            placeholder="Copia y pega aca la planilla CBS",
            height=150
        )

    with st.form("formulario_manual"):
        # Variables por defecto para evitar errores si no están visibles
        operador_CBS = ""
        obs_mal_escalado = ""
        nota_eco = ""
        itts_id = ""

        # Mostrar campos manuales únicamente si es el formulario estándar
        if tipo_formulario == "Formulario PWTF (Estándar)":
            st.markdown("---")
            operador_CBS = st.text_input("Operador elevo a CBS: *", placeholder="Escribe el nombre")
            obs_mal_escalado = st.text_area("OBSERVACIÓN DEL PORQUE SE MAL ESCALA EL CASO:", placeholder="Describe aquí notas del caso...", height=100)
            nota_eco = st.text_input("NOTA ECO:", placeholder="Ingresa la nota o referencia")
            itts_id = st.text_input("ITTS ID:", placeholder="Ingresa el ID")
            st.write("* Campos de control")
        
        submitted = st.form_submit_button("Procesar Formulario Automático")

    st.markdown("""
        <div class="seguridad-box">
            <div class="seguridad-titulo">🔒 Tu información está segura</div>
            <div class="seguridad-texto">Solo extraemos los datos estrictamente necesarios de las capturas.</div>
        </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("<h2>2. Pega tus capturas de pantalla</h2>", unsafe_allow_html=True)
    st.info("💡 Haz clic en cualquier parte y presiona **Ctrl + V** para adjuntar tus imágenes.")
    
    st.markdown("""
        <div class="zona-pegado">
            <span>📋 Presiona <b>Ctrl + V</b> aquí para pegar tus capturas</span>
            <p style="font-size: 0.82rem; color: #9ca3af; margin-top: 0.3rem;">Las capturas se visualizarán de forma uniforme abajo</p>
        </div>
    """, unsafe_allow_html=True)

    nuevo_archivo = st.file_uploader(
        "hidden_uploader", 
        type=["png", "jpg", "jpeg"], 
        accept_multiple_files=False,
        label_visibility="collapsed",
        key=f"uploader_{st.session_state.uploader_key}"
    )
    
    if nuevo_archivo is not None:
        if not any(f.name == nuevo_archivo.name and f.size == nuevo_archivo.size for f in st.session_state.uploaded_files):
            st.session_state.uploaded_files.append(nuevo_archivo)

    if st.session_state.uploaded_files:
        st.markdown(f"<div style='margin-top: 15px; font-weight: 600; color: #38bdf8; font-size: 0.95rem;'>Capturas cargadas ({len(st.session_state.uploaded_files)}):</div>", unsafe_allow_html=True)
        
        indices_a_eliminar = []
        for idx, archivo_img in enumerate(st.session_state.uploaded_files):
            archivo_img.seek(0)
            bytes_img = archivo_img.read()
            encoded_img = base64.b64encode(bytes_img).decode("utf-8")
            
            c_img, c_btn = st.columns([3, 1])
            with c_img:
                st.markdown(
                    f'<div style="display: flex; align-items: center; gap: 10px; background-color: #111928; padding: 6px 10px; border-radius: 8px; border: 1px solid #1f2937; margin-bottom: 6px;">'
                    f'<div style="width: 60px; height: 60px; min-width: 60px; border-radius: 6px; overflow: hidden; background: #000;">'
                    f'<img src="data:image/png;base64,{encoded_img}" style="width: 100%; height: 100%; object-fit: cover;">'
                    f'</div>'
                    f'<div style="color: #e0e0e0; font-size: 0.85rem; font-weight: 500;">Captura #{idx + 1}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
            with c_btn:
                if st.button("❌ Quitar", key=f"del_{idx}", help="Eliminar captura"):
                    indices_a_eliminar.append(idx)
        
        if indices_a_eliminar:
            for i in sorted(indices_a_eliminar, reverse=True):
                st.session_state.uploaded_files.pop(i)
            
            if len(st.session_state.uploaded_files) == 0:
                st.session_state.uploader_key += 1
                
            st.rerun()

# ==========================================
# PROCESAMIENTO
# ==========================================
if submitted:
    if not st.session_state.uploaded_files:
        st.error("⚠️ Por favor, pega al menos una captura de pantalla antes de procesar presionando Ctrl + V.")
    elif tipo_formulario == "Planillas CBS" and not estructura_personalizada.strip():
        st.error("⚠️ Por favor, especifica la estructura de campos para tu formulario personalizado.")
    else:
        datos_manuales = {
            "operador_CBS": operador_CBS,
            "obs_mal_escalado": obs_mal_escalado,
            "nota_eco": nota_eco,
            "itts_id": itts_id
        }
        
        loading_placeholder = st.empty()
        loading_placeholder.markdown("""
            <div style="
                position: fixed;
                top: 0; left: 0; width: 100vw; height: 100vh;
                background-color: rgba(8, 11, 17, 0.85);
                backdrop-filter: blur(4px);
                z-index: 99999;
                display: flex;
                flex-direction: column;
                justify-content: center;
                align-items: center;
            ">
                <div style="
                    background-color: #111928;
                    border: 1px solid #38bdf8;
                    padding: 2.5rem 3rem;
                    border-radius: 16px;
                    text-align: center;
                    box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);
                ">
                    <div style="
                        width: 50px;
                        height: 50px;
                        border: 4px solid #1f2937;
                        border-top: 4px solid #38bdf8;
                        border-radius: 50%;
                        animation: spin 1s linear infinite;
                        margin: 0 auto 1.5rem auto;
                    "></div>
                    <h3 style="color: #ffffff; margin-bottom: 0.5rem; font-size: 1.25rem;">Analizando capturas para el formulario...</h3>
                    <p style="color: #9ca3af; font-size: 0.95rem; margin: 0;">Esto puede tomar unos segundos. Por favor, espera.</p>
                </div>
            </div>
            <style>
            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }
            </style>
        """, unsafe_allow_html=True)
        
        resultado = procesar_imagenes_con_gemini(st.session_state.uploaded_files, tipo_formulario, estructura_personalizada, datos_manuales)
        
        loading_placeholder.empty()
        
        mostrar_modal_resultado(resultado)

# ==========================================
# PIE DE PÁGINA
# ==========================================
st.markdown("---")
st.markdown("""
    <div style="display: flex; justify-content: space-between; align-items: center; color: #9ca3af; font-size: 0.85rem; margin-top: 1rem;">
        <div>
            🌟 Sistema inteligente para extracción de datos a partir de capturas de pantalla múltiples.
        </div>
    </div>
""", unsafe_allow_html=True)