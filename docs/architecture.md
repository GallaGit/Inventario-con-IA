# Arquitectura del sistema

## Resumen

El sistema tendrá dos bloques principales:

1. Una API REST construida con FastAPI.
2. Un agente de IA en Python que utiliza la API como tools.

La decisión importante es separar bien responsabilidades. La API debe contener la lógica del inventario y la persistencia. El agente debe centrarse en interpretar el lenguaje natural, elegir herramientas y responder.

## Componentes

### 1. API de inventario

Responsabilidades:

- Exponer endpoints HTTP para consultar y actualizar inventario.
- Validar entradas.
- Aplicar reglas de negocio.
- Leer y escribir CSV.
- Calcular alertas de stock bajo.

Operaciones mínimas previstas:

- Listar productos.
- Obtener un producto por identificador o nombre.
- Registrar una entrada de stock.
- Registrar una salida por venta.
- Consultar productos con stock bajo.

### 2. Persistencia en CSV

El sistema persistirá datos en ficheros CSV dentro de la carpeta data.

Archivos previstos:

- products.csv: estado actual del catálogo.
- movements.csv: historial de entradas y salidas.
- conversation_log.csv: registro append-only del bucle del agente.

Se usa CSV porque cumple el requisito académico de persistencia simple entre sesiones y mantiene baja la complejidad inicial.

### 3. Agente de IA

Responsabilidades:

- Recibir el mensaje del usuario.
- Mantener el historial de mensajes durante la sesión.
- Enviar el contexto al modelo junto con la definición de tools.
- Ejecutar la llamada a la API correspondiente.
- Inyectar el resultado de la tool en el contexto.
- Repetir el ciclo hasta producir una respuesta final.
- Registrar usuario, agente y tools en conversation_log.csv.

## Flujo del agente

El flujo previsto es este:

1. Observar: leer el input del usuario.
2. Pensar: enviar mensaje, historial y tools al LLM.
3. Actuar: ejecutar la tool elegida por el modelo.
4. Actualizar: añadir el resultado de la tool al contexto.
5. Repetir: continuar hasta obtener una respuesta final.

Este flujo se implementará en un único fichero Python, tal como exige el enunciado académico.

## Integración LLM

Proveedor acordado: Groq.

Modelo inicial:

- llama-3.1-8b-instant

Objetivo de esta elección:

- Reducir complejidad de integración.
- Mantener latencia baja para pruebas conversacionales.
- Ajustarse bien a un proyecto académico con herramientas simples.

## Principio de diseño clave

La lógica de inventario no debe vivir en el prompt ni en el agente.

Ejemplos:

- Validar que no haya stock negativo es responsabilidad de la API.
- Decidir si un producto está en riesgo de agotarse es responsabilidad de la API o de la capa de servicio de inventario.
- Elegir si hace falta consultar stock o registrar una venta sí es responsabilidad del agente.

## Contrato funcional mínimo

Antes de implementar, la documentación asume estas capacidades mínimas:

- Consultar catálogo.
- Consultar stock de un producto.
- Registrar reposición.
- Registrar venta.
- Consultar alertas de stock bajo.
- Mantener historial conversacional en memoria durante la sesión.
- Añadir cada evento a conversation_log.csv sin sobrescribir filas previas.

## Riesgos a tener en cuenta

- Escrituras simultáneas sobre CSV pueden generar inconsistencias si no se controlan.
- Los nombres de productos en lenguaje natural pueden ser ambiguos.
- El agente puede interpretar una acción incorrecta si las tools no están bien descritas.
- El streaming del modelo complica un poco el registro si se quiere loguear respuesta parcial frente a respuesta final.

## Decisiones abiertas para cuando llegue la guía final

- Si la API expondrá solo endpoints de inventario o también uno de alto nivel para el agente.
- Si el producto se buscará por sku, por nombre o por ambos.
- Si el log de conversación incluirá session_id además de los campos mínimos del enunciado.
- Si habrá un modo mock explícito para probar el agente sin API key.