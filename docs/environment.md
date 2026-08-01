# Entorno de desarrollo

## Objetivo

Dejar preparado un entorno Python reproducible antes de implementar la API y el agente.

## Estándar acordado

- Gestor de entorno: uv.
- Lenguaje: Python.
- Proveedor LLM: Groq.
- Modelo inicial: llama-3.1-8b-instant.

## Recomendación de versión de Python

Se recomienda documentar y usar Python 3.11 o 3.12 para evitar incompatibilidades con librerías modernas y mantener una base simple para FastAPI y el SDK de Groq.

## Dependencias esperadas

Sin fijarlas todavía en código, estas son las familias de dependencias previsibles:

- API: FastAPI y servidor ASGI.
- Modelado y validación: Pydantic.
- Cliente HTTP o llamadas internas según el diseño final.
- LLM: groq.
- Variables de entorno: biblioteca de configuración si se considera necesaria.

## Variables de entorno mínimas

La plantilla actual deberá evolucionar para incluir al menos:

- GROQ_API_KEY: clave del proveedor Groq.
- MODEL_NAME: valor inicial llama-3.1-8b-instant.
- INVENTORY_DATA_DIR: ruta de la carpeta data.
- CONVERSATION_LOG_PATH: ruta del CSV de conversación.
- APP_MODE: real o mock.

## Integración Groq prevista

Fragmento de referencia acordado para el proveedor:

```python
from groq import Groq

client = Groq()
completion = client.chat.completions.create(
    model="llama-3.1-8b-instant",
    messages=[
      {
        "role": "user",
        "content": ""
      }
    ],
    temperature=1,
    max_completion_tokens=2048,
    top_p=1,
    stream=True,
    stop=None
)

for chunk in completion:
    print(chunk.choices[0].delta.content or "", end="")
```

## Modo mock

Aunque el proveedor real acordado es Groq, conviene dejar documentado un modo mock por tres razones:

- Permite avanzar sin depender de credenciales.
- Facilita pruebas del flujo del agente.
- Reduce fricción en entornos académicos donde varios compañeros pueden no tener acceso inmediato a una API key.

En modo mock, el agente podrá simular decisiones de tools y respuestas básicas sin llamar al modelo real.

## Riesgos de entorno a evitar

- Guardar claves reales dentro del repositorio.
- Acoplar el nombre del modelo directamente en múltiples sitios del código futuro.
- Diseñar el agente sin una capa que permita alternar entre Groq y mock.
- No documentar desde el inicio la ruta de los CSV.

## Qué falta antes de implementar

- Confirmar la versión exacta de Python que exige la academia, si existe una recomendación formal.
- Decidir si el agente llamará a la API por HTTP real o si en desarrollo podrá usar una capa interna equivalente.
- Definir la lista final de dependencias cuando llegue la guía de implementación.