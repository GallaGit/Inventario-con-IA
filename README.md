# Inventario-con-IA

Proyecto académico para construir un sistema de inventario conversacional para una tienda de suministros de cafetería con dos locales físicos. El objetivo es combinar una API REST en FastAPI con un agente de IA en Python capaz de consultar y actualizar stock mediante lenguaje natural.

## Objetivo del proyecto

La empresa necesita responder preguntas como estas sin depender de hojas de cálculo manuales:

- ¿Tenemos suficiente stock de este producto para la semana?
- Acaban de llegar 30 unidades de leche de avena.
- Vendimos 12 bolsas de arábica hoy.
- ¿Qué productos están por agotarse?

El sistema deberá sentirse conversacional. Carla habla con el agente, el agente decide qué herramienta usar, llama a la API y responde con el resultado.

## Alcance funcional previsto

El proyecto se divide en dos partes que trabajan juntas:

1. Una API REST con FastAPI para gestionar inventario.
2. Un agente de IA en Python que usa esa API como conjunto de tools.

La API será responsable de:

- Registrar productos.
- Consultar el catálogo.
- Actualizar stock por entradas y ventas.
- Detectar productos con stock bajo.
- Persistir datos en CSV.

El agente será responsable de:

- Recibir mensajes en lenguaje natural.
- Decidir qué acción ejecutar.
- Llamar a la tool adecuada.
- Mantener contexto de conversación durante la sesión.
- Registrar cada evento en conversation_log.csv.

## Arquitectura objetivo

La arquitectura se documenta con más detalle en [docs/architecture.md](docs/architecture.md), pero la división principal es esta:

- API FastAPI: expone endpoints HTTP y concentra la lógica de inventario.
- Persistencia CSV: guarda productos, movimientos y logs entre sesiones.
- Agente Python: implementa el bucle observar, pensar, actuar y actualizar.
- Proveedor LLM: Groq, usando el modelo llama-3.1-8b-instant.

El agente no debe contener la lógica de negocio del inventario. Su papel es decidir qué tool usar y transformar los resultados en respuestas naturales.

## Proveedor de IA acordado

El proyecto se documenta para usar Groq con el SDK oficial de Python y este modelo:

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

Durante la fase inicial de documentación se asume un diseño desacoplado: el proveedor real será Groq, pero el flujo del agente debe poder probarse también con respuestas simuladas si hace falta.

## Estructura documental

- [docs/architecture.md](docs/architecture.md): arquitectura, componentes y responsabilidades.
- [docs/data-model.md](docs/data-model.md): estructura de CSV y datos dummy.
- [docs/environment.md](docs/environment.md): preparación del entorno Python con uv y configuración de Groq.

## Supuestos de diseño

Para evitar ambigüedad antes de implementar, esta documentación parte de estos supuestos:

- Se trabajará con Python usando uv como gestor principal del entorno.
- El proveedor LLM será Groq.
- El modelo inicial será llama-3.1-8b-instant.
- La persistencia mínima incluirá products.csv, movements.csv y conversation_log.csv.
- No se permitirá stock negativo.
- Cada producto tendrá nombre, cantidad, unidad de medida y umbral de stock bajo.

## Estado actual del repositorio

Ahora mismo el repositorio está en fase de preparación. La documentación define el contrato del sistema antes de pasar a la implementación para no duplicar trabajo cuando llegue la guía exacta de la academia.

## Siguiente paso natural

Cuando compartas la guía técnica o la rúbrica final de la academia, esta documentación se puede ajustar y luego convertir en implementación sin rehacer la estructura base.