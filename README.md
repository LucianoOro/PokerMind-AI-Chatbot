# 🤖 PokerMind: Asistente Pedagógico de IA para Póker

Este proyecto es un sistema experto de IA (desarrollado como proyecto final para la materia de Inteligencia Artificial) diseñado para asistir a jugadores de póker. A diferencia de una simple calculadora, PokerMind actúa como un **entrenador pedagógico**: analiza una situación de juego descrita en lenguaje natural, consulta una base de conocimiento de reglas difusas y explica el *porqué* de su recomendación estratégica.

## Arquitectura del Sistema

El asistente utiliza una arquitectura híbrida moderna que integra tres componentes principales:

1.  **Traductor NLP/LLM (LangChain + Ollama):** Un LLM `llama3:8b` (ejecutado con Ollama) actúa como un "traductor dual":
    * **Entrada:** Convierte el lenguaje natural del jugador (ej. "Tengo As Rey...") en un JSON estructurado.
    * **Salida:** Convierte la decisión técnica del motor (ej. "Raise") en una explicación pedagógica.

2.  **Motor de Inferencia Difusa (Python):** El núcleo lógico (`pokermind_engine.py`) que calcula la fuerza de la mano (ej. "Escalera") y el perfil del rival (ej. "Agresivo")[cite_start], convirtiéndolos en valores difusos (ej. `rank_relativo: 0.7`, `mu_agresivo: 0.67`) [cite: 454-483, 173-187].

3.  [cite_start]**Base de Conocimiento (Neo4j):** [cite: 933-980] [cite_start]Una base de datos de grafos (AuraDB) que almacena 11 reglas estratégicas (ej. `ReglaContraAgresivo` [cite: 970-980][cite_start], `ReglaProyectoConOdds` [cite: 961-980]). El motor consulta esta base usando los valores difusos para encontrar la regla óptima.

---

## 🛠️ Instalación y Ejecución

Sigue estos pasos para ejecutar el proyecto localmente.

### 1. Preparar la Base de Conocimiento (Neo4j)

1.  Crea una instancia gratuita en [Neo4j AuraDB](https://neo4j.com/cloud/aura-graph-database/).
2.  Abre la barra de consultas ("Query") de tu instancia.
3.  Copia y pega el contenido completo del archivo `Script_Maestro_Neo4j.cypher` y ejecútalo.
4.  **Guarda tus credenciales** (URI, Usuario y Contraseña).

### 2. Preparar el "Cerebro" (Ollama)

1.  Descarga e instala [Ollama](https://ollama.com/).
2.  Abre tu terminal y descarga el modelo:
    ```bash
    ollama pull llama3:8b
    ```
3.  Asegúrate de que Ollama quede ejecutándose en segundo plano.

### 3. Preparar el Entorno de Python

1.  Clona este repositorio:
    ```bash
    git clone [https://github.com/TU_USUARIO/PokerMind-AI-Chatbot.git](https://github.com/TU_USUARIO/PokerMind-AI-Chatbot.git)
    cd PokerMind-AI-Chatbot
    ```
2.  Crea y activa un entorno virtual:
    ```bash
    python -m venv venv
    .\venv\Scripts\activate
    ```
3.  Instala las dependencias:
    ```bash
    pip install -r requirements.txt
    ```

### 4. Ejecutar el Asistente

1.  Ejecuta el script principal:
    ```bash
    python chatbot_jugador.py
    ```
2.  El script te pedirá tus credenciales de AuraDB (del Paso 1).
3.  ¡Listo! El chatbot estará esperando tu consulta.

---

## 🚀 Ejemplo de Uso

**Tu entrada:**
> `Tengo As de picas y Rey de corazones. En la mesa hay Dama de tréboles, Jota de corazones y Diez de picas. Mi rival se llama Opponent1 y parece agresivo, con frecuencia de apuesta alta.`

**Respuesta del Chatbot (Logs del Motor):**
