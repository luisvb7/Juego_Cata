#!/usr/bin/env python3
"""
Juego de Cata Híbrido - Bodega Marín Perona (Calar Viejo)
Combina: Quiniela + Quiz de Paladar + Consensus Game
"""

import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import math

# Configuración de la página
st.set_page_config(
    page_title="Cata Competitiva - Calar Viejo",
    page_icon="🏆",
    layout="wide"
)

# ===== CONFIGURACIÓN DE VINOS Y PREGUNTAS =====

VINOS_CONFIG = {
    "CIHO": {
        "emoji": "🍯",
        "descripcion": "Vino dulce",
        "quiz": [
            {"pregunta": "¿Este vino es dulce o seco?", "respuesta": "Dulce", "opciones": ["Dulce", "Seco", "Semiseco"]},
            {"pregunta": "¿Para quién es ideal este vino?", "respuesta": "Iniciarse en el vino", "opciones": ["Iniciarse en el vino", "Expertos", "Cualquier ocasión"]},
            {"pregunta": "¿Cuál es su característica principal?", "respuesta": "Refrescante y ligero", "opciones": ["Refrescante y ligero", "Intenso y potente", "Equilibrado"]}
        ]
    },
    "Blanco Airén": {
        "emoji": "🌾",
        "descripcion": "Blanco fresco",
        "quiz": [
            {"pregunta": "¿A qué temperatura se fermenta?", "respuesta": "16ºC", "opciones": ["16ºC", "20ºC", "25ºC"]},
            {"pregunta": "¿Para qué momento es ideal?", "respuesta": "Terraza y verano", "opciones": ["Terraza y verano", "Cena formal", "Celebraciones"]},
            {"pregunta": "¿Cómo es su sabor?", "respuesta": "Fresco y afrutado", "opciones": ["Fresco y afrutado", "Seco y mineral", "Dulce y suave"]}
        ]
    },
    "Tinto Joven Tempranillo": {
        "emoji": "🍷",
        "descripcion": "Tinto frutal",
        "quiz": [
            {"pregunta": "¿Qué uva se utiliza?", "respuesta": "Tempranillo", "opciones": ["Tempranillo", "Garnacha", "Cabernet"]},
            {"pregunta": "¿Tiene crianza en barrica?", "respuesta": "No", "opciones": ["Sí", "No", "Solo 3 meses"]},
            {"pregunta": "¿Con qué maridaje es perfecto?", "respuesta": "Tapas y picoteo", "opciones": ["Tapas y picoteo", "Carnes rojas", "Postres"]}
        ]
    },
    "Crianza 6 meses": {
        "emoji": "🍇",
        "descripcion": "Equilibrado",
        "quiz": [
            {"pregunta": "¿Cuánto tiempo en barrica?", "respuesta": "6-12 meses", "opciones": ["6-12 meses", "12-24 meses", "3 meses"]},
            {"pregunta": "¿Qué tipo de roble?", "respuesta": "Americano", "opciones": ["Americano", "Francés", "Mixto"]},
            {"pregunta": "¿Qué nota predomina?", "respuesta": "Vainilla", "opciones": ["Vainilla", "Especias", "Frutos rojos"]}
        ]
    },
    "Reserva 12 meses": {
        "emoji": "👑",
        "descripcion": "Premium",
        "quiz": [
            {"pregunta": "¿Cuánto tiempo total de crianza?", "respuesta": "Más de 3 años", "opciones": ["Más de 3 años", "1-2 años", "6 meses"]},
            {"pregunta": "¿De qué viñas proviene?", "respuesta": "Viñas antiguas", "opciones": ["Viñas antiguas", "Viñas jóvenes", "Cualquier viña"]},
            {"pregunta": "¿Para qué ocasión?", "respuesta": "Especial/celebración", "opciones": ["Especial/celebración", "Diario", "Terraza"]}
        ]
    }
}

# ===== BASE DE DATOS =====

def inicializar_db_cata():
    """Crea las tablas para el juego de cata"""
    conn = sqlite3.connect('cata_game_v2.db')
    c = conn.cursor()

    # Tabla de sesiones
    c.execute('''CREATE TABLE IF NOT EXISTS sesiones_cata
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  nombre_sesion TEXT,
                  fecha_inicio TEXT,
                  activa INTEGER DEFAULT 1)''')

    # Tabla de catadores
    c.execute('''CREATE TABLE IF NOT EXISTS catadores
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  nombre TEXT,
                  sesion_id INTEGER,
                  prediccion_vino TEXT,
                  timestamp TEXT,
                  FOREIGN KEY (sesion_id) REFERENCES sesiones_cata(id))''')

    # Tabla de respuestas de quiz
    c.execute('''CREATE TABLE IF NOT EXISTS quiz_respuestas
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  catador_id INTEGER,
                  sesion_id INTEGER,
                  vino TEXT,
                  pregunta_num INTEGER,
                  respuesta TEXT,
                  correcta INTEGER,
                  FOREIGN KEY (catador_id) REFERENCES catadores(id),
                  FOREIGN KEY (sesion_id) REFERENCES sesiones_cata(id))''')

    # Tabla de votaciones
    c.execute('''CREATE TABLE IF NOT EXISTS votaciones
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  catador_id INTEGER,
                  sesion_id INTEGER,
                  vino TEXT,
                  puntuacion INTEGER,
                  timestamp TEXT,
                  FOREIGN KEY (catador_id) REFERENCES catadores(id),
                  FOREIGN KEY (sesion_id) REFERENCES sesiones_cata(id))''')

    conn.commit()
    conn.close()

def crear_sesion_cata(nombre_sesion):
    """Crea una nueva sesión de cata"""
    conn = sqlite3.connect('cata_game_v2.db')
    c = conn.cursor()
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    c.execute('INSERT INTO sesiones_cata (nombre_sesion, fecha_inicio) VALUES (?, ?)',
              (nombre_sesion, timestamp))
    sesion_id = c.lastrowid
    conn.commit()
    conn.close()
    return sesion_id

def obtener_sesion_activa():
    """Obtiene la sesión activa actual"""
    conn = sqlite3.connect('cata_game_v2.db')
    c = conn.cursor()
    c.execute('SELECT id, nombre_sesion FROM sesiones_cata WHERE activa = 1 ORDER BY id DESC LIMIT 1')
    resultado = c.fetchone()
    conn.close()
    return resultado

def registrar_catador(nombre, sesion_id, prediccion=None):
    """Registra un nuevo catador"""
    conn = sqlite3.connect('cata_game_v2.db')
    c = conn.cursor()
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    c.execute('INSERT INTO catadores (nombre, sesion_id, prediccion_vino, timestamp) VALUES (?, ?, ?, ?)',
              (nombre, sesion_id, prediccion, timestamp))
    catador_id = c.lastrowid
    conn.commit()
    conn.close()
    return catador_id

def actualizar_prediccion(catador_id, prediccion):
    """Actualiza la predicción del catador después de catar"""
    conn = sqlite3.connect('cata_game_v2.db')
    c = conn.cursor()
    c.execute('UPDATE catadores SET prediccion_vino = ? WHERE id = ?', (prediccion, catador_id))
    conn.commit()
    conn.close()

def obtener_prediccion(catador_id):
    """Obtiene la predicción del catador"""
    conn = sqlite3.connect('cata_game_v2.db')
    c = conn.cursor()
    c.execute('SELECT prediccion_vino FROM catadores WHERE id = ?', (catador_id,))
    resultado = c.fetchone()
    conn.close()
    return resultado[0] if resultado else None

def guardar_respuesta_quiz(catador_id, sesion_id, vino, pregunta_num, respuesta, correcta):
    """Guarda una respuesta del quiz"""
    conn = sqlite3.connect('cata_game_v2.db')
    c = conn.cursor()
    c.execute('''INSERT INTO quiz_respuestas
                 (catador_id, sesion_id, vino, pregunta_num, respuesta, correcta)
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (catador_id, sesion_id, vino, pregunta_num, respuesta, correcta))
    conn.commit()
    conn.close()

def guardar_votacion(catador_id, sesion_id, vino, puntuacion):
    """Guarda la votación de un vino"""
    conn = sqlite3.connect('cata_game_v2.db')
    c = conn.cursor()
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    c.execute('''INSERT INTO votaciones
                 (catador_id, sesion_id, vino, puntuacion, timestamp)
                 VALUES (?, ?, ?, ?, ?)''',
              (catador_id, sesion_id, vino, puntuacion, timestamp))
    conn.commit()
    conn.close()

def verificar_voto_existente(catador_id, sesion_id, vino):
    """Verifica si un catador ya votó por un vino"""
    conn = sqlite3.connect('cata_game_v2.db')
    c = conn.cursor()
    c.execute('SELECT id FROM votaciones WHERE catador_id = ? AND sesion_id = ? AND vino = ?',
              (catador_id, sesion_id, vino))
    resultado = c.fetchone()
    conn.close()
    return resultado is not None

def calcular_ranking(sesion_id):
    """Calcula el ranking con el sistema de puntos híbrido"""
    conn = sqlite3.connect('cata_game_v2.db')

    # Obtener vino ganador (promedio más alto)
    query_ganador = '''
        SELECT vino, AVG(puntuacion) as promedio
        FROM votaciones
        WHERE sesion_id = ?
        GROUP BY vino
        ORDER BY promedio DESC
        LIMIT 1
    '''
    df_ganador = pd.read_sql_query(query_ganador, conn, params=(sesion_id,))
    vino_ganador = df_ganador.iloc[0]['vino'] if not df_ganador.empty else None

    # Calcular puntos por catador
    query = '''
        SELECT
            c.id,
            c.nombre,
            c.prediccion_vino,
            COUNT(DISTINCT v.vino) as vinos_catados
        FROM catadores c
        LEFT JOIN votaciones v ON c.id = v.catador_id
        WHERE c.sesion_id = ?
        GROUP BY c.id
    '''
    df = pd.read_sql_query(query, conn, params=(sesion_id,))

    puntos_list = []

    for _, row in df.iterrows():
        catador_id = row['id']
        puntos_total = 0

        # 1. Puntos por predicción (50 pts si acierta)
        if vino_ganador and row['prediccion_vino'] == vino_ganador:
            puntos_total += 50

        # 2. Puntos por quiz (10 pts por respuesta correcta)
        c = conn.cursor()
        c.execute('SELECT SUM(correcta) FROM quiz_respuestas WHERE catador_id = ? AND sesion_id = ?',
                  (catador_id, sesion_id))
        correctas = c.fetchone()[0] or 0
        puntos_total += correctas * 10

        # 3. Puntos por consenso (distancia al promedio)
        # Para cada vino, calcular qué tan cerca está del promedio
        c.execute('SELECT vino, puntuacion FROM votaciones WHERE catador_id = ? AND sesion_id = ?',
                  (catador_id, sesion_id))
        votos_catador = c.fetchall()

        puntos_consenso = 0
        for vino, puntuacion in votos_catador:
            # Obtener promedio del vino
            c.execute('SELECT AVG(puntuacion) FROM votaciones WHERE vino = ? AND sesion_id = ?',
                      (vino, sesion_id))
            promedio = c.fetchone()[0] or 0

            # Calcular distancia (máximo 20 pts si distancia es 0)
            distancia = abs(puntuacion - promedio)
            puntos_vino = max(0, 20 - (distancia * 2))  # Cada punto de distancia = -2 pts
            puntos_consenso += puntos_vino

        puntos_total += puntos_consenso

        puntos_list.append({
            'nombre': row['nombre'],
            'vinos_catados': row['vinos_catados'],
            'prediccion': row['prediccion_vino'],
            'acerto_prediccion': row['prediccion_vino'] == vino_ganador if vino_ganador else False,
            'puntos_quiz': correctas * 10,
            'puntos_consenso': round(puntos_consenso, 1),
            'puntos_totales': round(puntos_total, 1)
        })

    conn.close()

    df_ranking = pd.DataFrame(puntos_list)
    if not df_ranking.empty:
        df_ranking = df_ranking.sort_values('puntos_totales', ascending=False).reset_index(drop=True)

    return df_ranking, vino_ganador

def obtener_ranking_vinos(sesion_id):
    """Obtiene el ranking de vinos por puntuación promedio"""
    conn = sqlite3.connect('cata_game_v2.db')
    query = '''
        SELECT
            vino,
            AVG(puntuacion) as promedio,
            COUNT(*) as votos
        FROM votaciones
        WHERE sesion_id = ?
        GROUP BY vino
        ORDER BY promedio DESC
    '''
    df = pd.read_sql_query(query, conn, params=(sesion_id,))
    conn.close()
    return df

# Inicializar base de datos
inicializar_db_cata()

# ===== CSS PERSONALIZADO =====

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=EB+Garamond:wght@400;500;600;700&display=swap');

    * {
        font-family: 'EB Garamond', 'Garamond', serif !important;
    }

    :root {
        --wine-primary: #722f37;
        --wine-secondary: #8b4049;
        --wine-accent: #d4a574;
        --bg-cream: #faf8f3;
    }

    .stApp {
        background: linear-gradient(135deg, #faf8f3 0%, #f5f1e8 100%);
    }

    .main-header {
        background: linear-gradient(135deg, #722f37 0%, #8b4049 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        box-shadow: 0 4px 15px rgba(114, 47, 55, 0.2);
        text-align: center;
    }

    .main-header h1 {
        color: #faf8f3;
        font-size: 2.5rem;
        font-weight: 700;
        margin-bottom: 0.5rem;
    }

    .main-header p {
        color: #d4a574;
        font-size: 1.2rem;
        font-style: italic;
    }

    .stButton > button {
        background: linear-gradient(135deg, #722f37 0%, #8b4049 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.6rem 1.5rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(114, 47, 55, 0.3);
    }

    [data-testid="stMetricValue"] {
        color: #722f37;
        font-weight: 700;
    }

    .quiz-correcta {
        background: #d4edda;
        border-left: 4px solid #28a745;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }

    .quiz-incorrecta {
        background: #f8d7da;
        border-left: 4px solid #dc3545;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

# ===== INTERFAZ PRINCIPAL =====

col1, col2, col3 = st.columns([1, 1, 1])
with col2:
    st.image("imagenes/logo.png", width="stretch")

st.markdown("""
<div class="main-header">
    <h1>🏆 Cata Competitiva Híbrida</h1>
    <p>Calar Viejo - Bodega Marín Perona</p>
    <p style="font-size: 1rem; margin-top: 0.5rem;">Predicción + Quiz + Consenso = ¡Diversión!</p>
</div>
""", unsafe_allow_html=True)

# ===== GESTIÓN DE SESIÓN =====

sesion_actual = obtener_sesion_activa()

if sesion_actual is None:
    st.warning("No hay ninguna sesión de cata activa.")
    col1, col2 = st.columns([2, 1])
    with col1:
        nombre_nueva_sesion = st.text_input("Nombre de la nueva sesión de cata:",
                                            placeholder="Ej: Cata de Primavera 2025")
    with col2:
        st.write("")
        st.write("")
        if st.button("🎯 Crear Sesión", type="primary"):
            if nombre_nueva_sesion:
                sesion_id = crear_sesion_cata(nombre_nueva_sesion)
                st.success(f"Sesión '{nombre_nueva_sesion}' creada con éxito!")
                st.rerun()
            else:
                st.error("Por favor ingresa un nombre para la sesión")
    st.stop()

sesion_id, nombre_sesion = sesion_actual

st.markdown(f"### 📅 Sesión actual: **{nombre_sesion}**")

# ===== SESSION STATE =====

if 'catador_registrado' not in st.session_state:
    st.session_state.catador_registrado = False
    st.session_state.catador_nombre = ""
    st.session_state.catador_id = None
    st.session_state.vino_actual = 0

# ===== REGISTRO =====

if not st.session_state.catador_registrado:
    st.markdown("---")
    st.markdown("## 👤 Paso 1: Regístrate")

    nombre_catador = st.text_input("Tu nombre:", placeholder="Ingresa tu nombre completo")

    st.info("💡 Primero cataras todos los vinos, y al final predices cuál ganará")

    if st.button("✅ Registrarse y Empezar", type="primary"):
        if nombre_catador:
            catador_id = registrar_catador(nombre_catador, sesion_id)
            st.session_state.catador_registrado = True
            st.session_state.catador_nombre = nombre_catador
            st.session_state.catador_id = catador_id
            st.success(f"¡Bienvenido, {nombre_catador}!")
            st.balloons()
            st.rerun()
        else:
            st.error("Por favor ingresa tu nombre")

    st.stop()

# ===== MOSTRAR INFO DEL CATADOR =====

st.markdown(f"### 👋 Hola, **{st.session_state.catador_nombre}**")

# Verificar si ya cataron todos los vinos y si necesitan hacer predicción
conn = sqlite3.connect('cata_game_v2.db')
c = conn.cursor()
c.execute('SELECT COUNT(*) FROM votaciones WHERE catador_id = ? AND sesion_id = ?',
          (st.session_state.catador_id, sesion_id))
vinos_catados_check = c.fetchone()[0]
conn.close()

prediccion_actual = obtener_prediccion(st.session_state.catador_id)

# Si cataron los 5 vinos pero no han hecho predicción
if vinos_catados_check == 5 and prediccion_actual is None:
    st.markdown("---")
    st.markdown("## 🎯 ¡Paso Final: Tu Predicción!")
    st.success("✅ Has catado los 5 vinos. Ahora predice cuál ganará")

    col1, col2 = st.columns([2, 1])

    with col1:
        prediccion_final = st.selectbox(
            "¿Qué vino crees que tendrá la puntuación promedio más alta?",
            list(VINOS_CONFIG.keys())
        )
        st.info("💡 **Estrategia**: Piensa en cuál le habrá gustado más al grupo, no solo a ti. Si aciertas: +50 puntos")

    with col2:
        st.write("")
        st.write("")
        if st.button("🎲 Hacer Predicción", type="primary"):
            actualizar_prediccion(st.session_state.catador_id, prediccion_final)
            st.success(f"¡Predicción guardada: {prediccion_final}! 🍷")
            st.balloons()
            st.rerun()

    st.stop()

# ===== TABS PRINCIPALES =====

tab1, tab2, tab3 = st.tabs(["🍷 Catar Vinos", "🏆 Ranking Catadores", "📊 Ranking Vinos"])

# ===== TAB 1: CATAR VINOS =====

with tab1:
    st.markdown("## 🍷 Cata los Vinos")
    st.caption("Para cada vino: responde el quiz y luego puntúa del 1 al 10")

    vinos_keys = list(VINOS_CONFIG.keys())

    for idx, vino_nombre in enumerate(vinos_keys):
        vino = VINOS_CONFIG[vino_nombre]

        ya_voto = verificar_voto_existente(st.session_state.catador_id, sesion_id, vino_nombre)

        st.markdown(f"### {vino['emoji']} {vino_nombre} - {vino['descripcion']}")

        if ya_voto:
            st.success("✅ Ya has catado este vino")
        else:
            st.markdown("#### 🧠 Quiz de Paladar (10 pts por respuesta correcta)")

            respuestas_quiz = []

            for i, pregunta_data in enumerate(vino['quiz']):
                respuesta_usuario = st.radio(
                    pregunta_data['pregunta'],
                    pregunta_data['opciones'],
                    key=f"quiz_{vino_nombre}_{i}"
                )
                respuestas_quiz.append((i, respuesta_usuario, pregunta_data['respuesta']))

            st.markdown("---")
            st.markdown("#### 🎯 Puntuación (recuerda: ganas por acercarte al promedio del grupo)")

            puntuacion = st.slider(
                "¿Cuánto te gustó este vino? (1-10)",
                1, 10, 5,
                key=f"punt_{vino_nombre}",
                help="No pongas 10 a todo: ganas puntos por acercarte al promedio del grupo"
            )

            st.info(f"Tu puntuación: **{puntuacion}/10**")

            if st.button(f"✅ Guardar Cata de {vino_nombre}", key=f"btn_{vino_nombre}", type="primary"):
                # Guardar respuestas del quiz
                for pregunta_num, respuesta, correcta_resp in respuestas_quiz:
                    es_correcta = 1 if respuesta == correcta_resp else 0
                    guardar_respuesta_quiz(
                        st.session_state.catador_id,
                        sesion_id,
                        vino_nombre,
                        pregunta_num,
                        respuesta,
                        es_correcta
                    )

                # Guardar votación
                guardar_votacion(st.session_state.catador_id, sesion_id, vino_nombre, puntuacion)

                # Mostrar feedback del quiz
                correctas = sum(1 for _, resp, corr in respuestas_quiz if resp == corr)
                st.success(f"¡Votación guardada! Quiz: {correctas}/3 correctas (+{correctas * 10} pts)")
                st.balloons()
                st.rerun()

        st.markdown("---")

# ===== TAB 2: RANKING CATADORES =====

with tab2:
    st.markdown("## 🏆 Ranking de Catadores")

    df_ranking, vino_ganador = calcular_ranking(sesion_id)

    if not df_ranking.empty and df_ranking['puntos_totales'].sum() > 0:

        if vino_ganador:
            st.success(f"🍷 **Vino Favorito del Grupo**: {vino_ganador}")

        # Podio
        st.markdown("### 🥇 Podio")

        cols = st.columns(3)
        medallas = ["🥇", "🥈", "🥉"]
        colores = ["#FFD700", "#C0C0C0", "#CD7F32"]

        for i in range(min(3, len(df_ranking))):
            with cols[i]:
                row = df_ranking.iloc[i]
                prediccion_icon = "✅" if row['acerto_prediccion'] else "❌"

                st.markdown(f"""
                <div style="background: {colores[i]}15; border: 2px solid {colores[i]};
                            border-radius: 10px; padding: 1rem; text-align: center;">
                    <h1 style="font-size: 3rem; margin: 0;">{medallas[i]}</h1>
                    <h3 style="margin: 0.5rem 0;">{row['nombre']}</h3>
                    <p style="font-size: 1.5rem; font-weight: 700; color: #722f37; margin: 0;">
                        {row['puntos_totales']} pts
                    </p>
                    <p style="margin: 0.5rem 0; font-size: 0.9rem;">
                        Predicción: {row['prediccion']} {prediccion_icon}
                    </p>
                    <p style="margin: 0; font-size: 0.85rem; color: #666;">
                        Quiz: {row['puntos_quiz']} pts | Consenso: {row['puntos_consenso']} pts
                    </p>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("---")

        # Tabla completa
        st.markdown("### 📊 Clasificación Completa")

        df_display = df_ranking.copy()
        df_display['posicion'] = range(1, len(df_display) + 1)
        df_display['prediccion_str'] = df_display.apply(
            lambda x: f"{x['prediccion']} {'✅' if x['acerto_prediccion'] else '❌'}",
            axis=1
        )
        df_display = df_display[['posicion', 'nombre', 'prediccion_str', 'puntos_quiz',
                                 'puntos_consenso', 'puntos_totales']]
        df_display.columns = ['Pos.', 'Catador', 'Predicción', 'Pts Quiz',
                              'Pts Consenso', 'Puntos Totales']

        st.dataframe(df_display, hide_index=True, use_container_width=True)

    else:
        st.info("Aún no hay votaciones. ¡Sé el primero en catar!")

# ===== TAB 3: RANKING VINOS =====

with tab3:
    st.markdown("## 📊 Ranking de Vinos")

    df_vinos = obtener_ranking_vinos(sesion_id)

    if not df_vinos.empty:

        # Mostrar ganador
        ganador = df_vinos.iloc[0]
        st.markdown(f"""
        <div style="background: #FFD70015; border: 3px solid #FFD700;
                    border-radius: 15px; padding: 2rem; text-align: center; margin-bottom: 2rem;">
            <h1 style="font-size: 3rem; margin: 0;">🏆</h1>
            <h2 style="color: #722f37; margin: 0.5rem 0;">Vino Ganador</h2>
            <h3 style="margin: 0;">{ganador['vino']}</h3>
            <p style="font-size: 1.8rem; font-weight: 700; color: #722f37; margin: 0.5rem 0;">
                {ganador['promedio']:.1f}/10
            </p>
            <p style="color: #666;">({int(ganador['votos'])} votos)</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("### 🍷 Clasificación Completa")

        for idx, row in df_vinos.iterrows():
            vino_config = VINOS_CONFIG.get(row['vino'], {})
            emoji = vino_config.get('emoji', '🍷')

            col1, col2, col3 = st.columns([2, 1, 1])

            with col1:
                st.markdown(f"**{idx + 1}. {emoji} {row['vino']}**")
            with col2:
                st.metric("Promedio", f"{row['promedio']:.1f}/10")
            with col3:
                st.metric("Votos", int(row['votos']))

            st.markdown("---")

    else:
        st.info("Aún no hay votaciones")

# ===== SIDEBAR =====

with st.sidebar:
    st.markdown("### 🎯 Cómo Funciona")

    st.markdown("""
    **1. Cata los 5 vinos**
    - Quiz (3 preguntas x vino)
    - Puntúa cada vino 1-10

    **2. Predicción Final (50 pts)**
    - DESPUÉS de catar todos
    - Predice cuál ganará
    - Si aciertas: +50 puntos

    **3. Puntuación**
    - **Quiz**: 10 pts/respuesta correcta
    - **Consenso**: Acércate al promedio
    - ⚠️ No pongas 10 a todo!

    **Ejemplo Consenso:**
    - Promedio: 7 → Tú: 7 = +20 pts
    - Promedio: 7 → Tú: 10 = +14 pts
    """)

    st.markdown("---")

    # Progreso
    conn = sqlite3.connect('cata_game_v2.db')
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM votaciones WHERE catador_id = ? AND sesion_id = ?',
              (st.session_state.catador_id, sesion_id))
    vinos_catados = c.fetchone()[0]
    conn.close()

    st.markdown("### 📊 Tu Progreso")
    st.metric("Vinos catados", f"{vinos_catados}/5")
    st.progress(vinos_catados / 5)

    if vinos_catados == 5:
        st.success("🎉 ¡Completado!")

    st.markdown("---")

    if st.button("🔄 Cambiar Catador"):
        st.session_state.catador_registrado = False
        st.session_state.catador_nombre = ""
        st.session_state.catador_id = None
        st.rerun()

    st.markdown("---")
    st.caption("Bodega Marín Perona • Calar Viejo")

# Footer
st.markdown("""
<div style="text-align: center; padding: 2rem; margin-top: 3rem;
            border-top: 2px solid #d4a574; color: #722f37;">
    <p style="font-weight: 600; margin-bottom: 0.5rem;">
        🍇 Vino sin prisas. Aquí manda la viña, no la fábrica.
    </p>
    <p style="font-style: italic; color: #8b4049;">
        A tu ritmo, como el vino.
    </p>
</div>
""", unsafe_allow_html=True)
