import os
import getpass
from langchain_neo4j import Neo4jGraph                # Importación corregida para Neo4j
from langchain_ollama import OllamaLLM                # Importación corregida para Ollama
from langchain_neo4j import GraphCypherQAChain
from langchain_core.prompts import PromptTemplate

# --- 1. Conexión al LLM (Ollama) ---
# Intenta conectarse a Ollama. Falla rápido si no está corriendo.
try:
    # Usa la clase 'OllamaLLM' actualizada
    llm = OllamaLLM(model="llama3:8b") 
    llm.invoke("test") # Prueba de conexión rápida
    print("✅ Conexión con Ollama (llama3:8b) exitosa.")
except Exception as e:
    print("\n--- ❌ ERROR: No se pudo conectar a Ollama. ---")
    print("Asegúrate de que Ollama esté instalado y corriendo en tu PC.")
    print(f"Error: {e}")
    exit()

# --- 2. Conexión a la Base de Conocimiento (Neo4j AuraDB) ---
# Pide las credenciales al usuario
print("\nPor favor, ingresa tus credenciales de Neo4j AuraDB:")
uri = input("URI (empieza con neo4j+s://): ")
user = input("User (ej. neo4j): ")
# getpass hace que la contraseña sea invisible al escribirla
password = getpass.getpass("Password: ") 

try:
    # Usa la clase 'Neo4jGraph' actualizada
    graph = Neo4jGraph(
        url=uri,
        username=user,
        password=password
    )
    graph.query("RETURN 1") # Prueba de conexión rápida
    print("✅ Conexión con Neo4j AuraDB exitosa.")
except Exception as e:
    print("\n--- ❌ ERROR: No se pudo conectar a Neo4j AuraDB. ---")
    print("Verifica que las credenciales (URI, User, Password) sean correctas.")
    print(f"Error: {e}")
    exit()

# --- 3. Creación de la Cadena de QA (El Asistente) ---
chain = GraphCypherQAChain.from_llm(
    llm=llm,
    graph=graph,
    verbose=True, # Muestra la consulta Cypher generada
    allow_dangerous_requests=True # <-- ¡EL ARREGLO!
)

# --- 4. Bucle de Interacción ---
print("\n--- 🤖 Asistente de Arquitectura PokerMind (PG6) ---")
print("Escribe tu consulta sobre la arquitectura (ej. '¿Cuántos frames hay?').")
print("Escribe 'salir' para terminar.")

while True:
    pregunta = input("\n> ")
    if pregunta.lower() == 'salir':
        break
    
    try:
        # Ejecutar la consulta
        respuesta = chain.run(pregunta)
        print("\nRespuesta:")
        print(respuesta)
    except Exception as e:
        print(f"\nError: No se pudo procesar la consulta. {e}")

print("--- 👋 Fin de la sesión ---")