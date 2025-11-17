import os
import getpass
from langchain_ollama import OllamaLLM
from langchain_neo4j import Neo4jGraph
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from pydantic import BaseModel, Field
from typing import List, Optional

# --- PASO 1: Importar el "Motor" de Poker ---
from pokermind_engine import GameState, PlayerData, ProbabilisticCalculator, PlayerProfiler, RecommendationEngine

# --- Esquemas de Datos (El "Contrato" para el LLM) ---
class PlayerProfileSchema(BaseModel):
    name: str = Field(description="Nombre del oponente, ej. 'Rival1'")
    bet_frequency: Optional[str] = Field(description="Frecuencia de apuesta, ej. 'baja', 'media', 'alta'")
    bet_size: Optional[str] = Field(description="Tamaño de apuesta, ej. 'pequeño', 'moderado', 'grande'")
    fold_probability: Optional[str] = Field(description="Probabilidad de fold, ej. 'baja', 'media', 'alta'")
    decision_speed: Optional[str] = Field(description="Velocidad de decisión, ej. 'rapida', 'normal', 'lenta'")
    position: Optional[str] = Field(description="Posición en la mesa, ej. 'temprana', 'media', 'tardia'")

class GameContextSchema(BaseModel):
    hole_cards: List[str] = Field(description="Las 2 cartas en la mano del jugador, ej. ['As', 'Kh']")
    community_cards: List[str] = Field(description="Las 3 a 5 cartas en la mesa, ej. ['Qc', 'Jh', 'Th']")
    betting_round: str = Field(description="Ronda de apuestas. DEBE ser 'pre-flop', 'flop', 'turn', o 'river'.")
    num_players: Optional[int] = Field(description="Número total de jugadores en la mano")
    opponents: List[PlayerProfileSchema] = Field(description="Lista de oponentes observados")

# --- PASO 2: Conectar al "Traductor" (Ollama) ---
try:
    llm = OllamaLLM(model="llama3:8b")
    llm.invoke("test")
    print("✅ Conexión con Ollama (llama3:8b) exitosa.")
except Exception as e:
    print(f"❌ ERROR: No se pudo conectar a Ollama. Asegúrate de que esté corriendo. {e}")
    exit()

# --- PASO 3: Conectar a la Base de Conocimiento (AuraDB) ---
graph_db_connection = None 
try:
    print("\nPor favor, ingresa tus credenciales de Neo4j AuraDB:")
    uri = input("URI (empieza con neo4j+s://): ")
    user = input("User (ej. neo4j): ")
    password = getpass.getpass("Password: ")
    
    graph_db_connection = Neo4jGraph(
        url=uri,
        username=user,
        password=password
    )
    graph_db_connection.query("RETURN 1")
    print("✅ Conexión con Neo4j AuraDB exitosa.")
except Exception as e:
    print(f"❌ ERROR: No se pudo conectar a Neo4j AuraDB. {e}")
    exit()

# --- PASO 4: Definir los "Traductores" ---

def traducir_entrada_usuario(texto_usuario, llm_chain, parser):
    print(f"[Traductor Entrada] Recibido: '{texto_usuario}'")
    print("[Traductor Entrada] Analizando con LLM (Ollama)...")
    try:
        json_output = llm_chain.invoke({
            "query": texto_usuario,
            "format_instructions": parser.get_format_instructions()
        })
        print(f"[Traductor Entrada] JSON extraído: {json_output}")
        opponents_list = []
        for opp_data in json_output.get('opponents', []):
            opponents_list.append(PlayerData(
                name=opp_data.get('name', 'Rival'),
                bet_frequency=opp_data.get('bet_frequency'),
                bet_size=opp_data.get('bet_size'),
                fold_probability=opp_data.get('fold_probability'),
                decision_speed=opp_data.get('decision_speed'),
                position=opp_data.get('position')
            ))
        
        community_cards = json_output.get('community_cards', [])
        betting_round = json_output.get('betting_round')
        
        if not betting_round:
            if len(community_cards) == 0: betting_round = "pre-flop"
            elif len(community_cards) == 3: betting_round = "flop"
            elif len(community_cards) == 4: betting_round = "turn"
            elif len(community_cards) == 5: betting_round = "river"

        game_state = GameState(
            hole_cards=json_output.get('hole_cards', []),
            community_cards=community_cards,
            betting_round=betting_round,
            num_players=json_output.get('num_players', 2),
            opponents=opponents_list
        )
        return game_state
    except Exception as e:
        print(f"[Traductor Entrada] ERROR: No se pudo 'parsear' la entrada del LLM. {e}")
        return GameState(hole_cards=[], community_cards=[], num_players=0, betting_round="error", opponents=[])

def generar_explicacion_salida(salida_chain, recomendacion, confianza, prob_results, razon_tecnica):
    print(f"[Traductor Salida] Recibido: Acción={recomendacion}, Confianza={confianza}")
    try:
        input_vars = {
            "accion_recomendada": recomendacion,
            "confianza": confianza,
            "fuerza_actual": prob_results.get("current_strength", "Desconocida"),
            "equity_mejora": prob_results.get("equity_to_improve", 0),
            "razon_tecnica": razon_tecnica
        }
        print("[Traductor Salida] Generando explicación pedagógica...")
        explicacion = salida_chain.invoke(input_vars)
        return explicacion
    except Exception as e:
        print(f"[Traductor Salida] ERROR al generar explicación: {e}")
        return f"La recomendación técnica es '{recomendacion}' con confianza '{confianza}'."

# --- PASO 5: El Bucle Principal del Chatbot ---

# --- Definición de Cadenas (Prompt de Entrada Corregido) ---
parser = JsonOutputParser(pydantic_object=GameContextSchema)
prompt_template_entrada = ChatPromptTemplate.from_messages(
    [
        ("system", """Eres un asistente experto en póker. Tu trabajo es extraer la información clave de la descripción del usuario y formatearla como JSON. Sigue el esquema JSON proporcionado. Responde *únicamente* con el JSON, sin texto adicional.

        --- REGLAS DE TRADUCCIÓN DE CARTAS OBLIGATORIAS (MUY IMPORTANTE) ---
        1. CADA CARTA DEBE TENER 2 CARACTERES: RANGO + PALO.
        2. Palos: picas=s, corazones=h, tréboles=c, diamantes=d
        3. Rangos: Dos=2, Tres=3, Cuatro=4, Cinco=5, Seis=6, Siete=7, Ocho=8, Nueve=9, Diez=T (¡USA 'T', NO '10'!), Jota=J, Dama=Q, Rey=K, As=A
        
        --- EJEMPLOS DE TRADUCCIÓN OBLIGATORIOS ---
        - "As de tréboles" DEBE SER "Ac". NUNCA "As".
        - "Ocho de corazones" DEBE SER "8h". NUNCA "Oh".
        - "par de Reyes" (en la mano) DEBE SER "Kh", "Kc".
        - "par de Ochos" (en la mano) DEBE SER "8h", "8c".
        - NUNCA devuelvas un rango de 1 caracter (como 'A' o 'T'). DEBE ser 'Ah', 'Ts', etc.
        
        --- REGLAS DE RONDA (betting_round) ---
        - Si el usuario NO menciona cartas comunitarias (en la mesa), la ronda es 'pre-flop'.
        - Si el usuario menciona 3 cartas en la mesa ('flop'), la ronda es 'flop'.
        
        --- EJEMPLO DE CÓMO DEBES RESPONDER ---
        Usuario: "Tengo 7-2o. Mi oponente 'Rival A' es muy pasivo y apuesta poco."
        Tu Respuesta (SOLO EL JSON):
        {{
            "hole_cards": ["7h", "2d"],
            "community_cards": [],
            "betting_round": "pre-flop",
            "num_players": 2,
            "opponents": [
                {{
                    "name": "Rival A",
                    "bet_frequency": "baja",
                    "bet_size": "pequeño",
                    "fold_probability": null,
                    "decision_speed": null,
                    "position": null
                }}
            ]
        }}
        --- FIN DE EJEMPLOS ---
        
        Ahora, procesa la siguiente consulta del usuario. Recuerda, responde *únicamente* con el JSON.
        
        {format_instructions}
        """),
        
        ("human", "{query}") # <-- La consulta real del usuario viene aquí
    ]
)
entrada_chain = prompt_template_entrada | llm | parser

# 2. Cadena de Traducción de SALIDA (Texto pedagógico)
salida_parser = StrOutputParser()
salida_template = ChatPromptTemplate.from_messages(
    [
        ("system", "Eres PokerMind, un asistente pedagógico de póker. Eres amigable, positivo y explicas el *por qué* de tu recomendación a un jugador principiante. NO alucines. Basa tu explicación *directamente* en la razón técnica proporcionada."),
        ("human", "Esta es mi situación: \n- Fuerza de Mano: {fuerza_actual}\n- Probabilidad de Mejora: {equity_mejora}%\n- Tu recomendación: {accion_recomendada} (Confianza: {confianza})\n- Razón Técnica: {razon_tecnica}\n\nDame una explicación pedagógica basada en la Razón Técnica.")
    ]
)
salida_chain = salida_template | llm | salida_parser

# --- Bucle de Chat (Versión Final) ---
print("\n--- 🤖 Chatbot de PokerMind (Jugador) ---")
print("Describe tu mano, la mesa y tu oponente. Escribe 'salir' para terminar.")

while True:
    try:
        pregunta = input("\n> ")
        if pregunta.lower() == 'salir':
            break

        # 1. TRADUCIR ENTRADA
        game_state = traducir_entrada_usuario(pregunta, entrada_chain, parser)

        if game_state.betting_round == "error":
            print("🤖 PokerMind: No pude entender la descripción. ¿Puedes intentarlo de nuevo?")
            continue
        print(f"[Motor] Ronda inferida: {game_state.betting_round}")

        # 2. EJECUTAR EL "MOTOR" DE POKERMIND
        
        # 2a. Cálculo Probabilístico
        prob_calc = ProbabilisticCalculator(game_state)
        prob_results = prob_calc.get_probabilities()
        
        print(f"[Motor] Fuerza Actual: {prob_results['current_strength']} (Rank: {prob_results['rank_relativo']})")
        print(f"[Motor] Valores Difusos: {prob_results['fuerza_difusa']}")
        print(f"[Motor] Equity de Mejora: {prob_results['equity_to_improve']}%")

        # 2b. Perfilado de Jugador
        profiler = PlayerProfiler(game_state.opponents, graph_db=graph_db_connection)
        opponent_profiles = profiler.profile_opponents()
        print(f"[Motor] Perfil de Oponentes (Difuso): {opponent_profiles}")

        # 2c. Motor de Recomendación
        # --- LLAMADA CORREGIDA (pasando 'prob_calc') ---
        engine = RecommendationEngine(prob_calc, prob_results, opponent_profiles, graph_db=graph_db_connection, game_state=game_state)
        accion, confianza, razon_tecnica = engine.determine_action()

        # 3. TRADUCIR SALIDA
        respuesta_chatbot = generar_explicacion_salida(salida_chain, accion, confianza, prob_results, razon_tecnica)

        # 4. MOSTRAR RESPUESTA
        print(f"\n🤖 PokerMind:")
        print(respuesta_chatbot)

    except Exception as e:
        print(f"\nHa ocurrido un error inesperado: {e}")

print("--- 👋 Fin de la sesión ---")