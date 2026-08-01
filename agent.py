from __future__ import annotations

import csv
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from groq import Groq
from groq import BadRequestError


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
LOG_PATH = DATA_DIR / "conversation_log.csv"
LOG_HEADERS = ["actor", "message", "tool_call", "timestamp"]

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
MODEL_NAME = os.getenv("MODEL_NAME", "llama-3.1-8b-instant")
MAX_STEPS = int(os.getenv("MAX_AGENT_STEPS", "8"))


SYSTEM_PROMPT = (
	"Eres un asistente de inventario para una tienda de suministros de cafeterias. "
	"Tu trabajo es usar tools cuando necesites consultar o actualizar datos reales. "
	"Nunca inventes resultados de inventario. "
	"Si un usuario pide una accion operativa, llama la tool correspondiente. "
	"Responde en espanol y de forma breve y clara."
)


TOOLS: list[dict[str, Any]] = [
	{
		"type": "function",
		"function": {
			"name": "list_inventory",
			"description": "Obtiene la lista completa de productos del inventario.",
			"parameters": {
				"type": "object",
				"properties": {},
				"required": [],
			},
		},
	},
	{
		"type": "function",
		"function": {
			"name": "add_product",
			"description": "Crea un producto nuevo con nombre, cantidad y unidad.",
			"parameters": {
				"type": "object",
				"properties": {
					"name": {"type": "string", "description": "Nombre del producto"},
					"quantity": {
						"type": "number",
						"description": "Cantidad inicial del producto",
					},
					"unit": {
						"type": "string",
						"description": "Unidad de medida, por ejemplo unidades, kg o litros",
					},
				},
				"required": ["name", "quantity", "unit"],
			},
		},
	},
	{
		"type": "function",
		"function": {
			"name": "update_stock",
			"description": "Actualiza stock de un producto por id usando delta positivo o negativo.",
			"parameters": {
				"type": "object",
				"properties": {
					"product_id": {
						"type": "integer",
						"description": "Id del producto a modificar",
					},
					"delta": {
						"type": "number",
						"description": "Cambio de stock. Positivo para entrada, negativo para venta",
					},
					"unit": {
						"type": "string",
						"description": "Unidad indicada por el usuario. Opcional y solo informativa.",
					},
				},
				"required": ["product_id", "delta"],
			},
		},
	},
	{
		"type": "function",
		"function": {
			"name": "get_inventory_alerts",
			"description": "Devuelve productos por debajo de un umbral de stock.",
			"parameters": {
				"type": "object",
				"properties": {
					"threshold": {
						"type": "number",
						"description": "Umbral de alerta de stock bajo. Si se omite usa 10",
					}
				},
				"required": [],
			},
		},
	},
]


def iso_now() -> str:
	return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_log_file() -> None:
	DATA_DIR.mkdir(parents=True, exist_ok=True)
	if LOG_PATH.exists():
		return

	with LOG_PATH.open("w", newline="", encoding="utf-8") as csvfile:
		writer = csv.DictWriter(csvfile, fieldnames=LOG_HEADERS)
		writer.writeheader()


def log_event(actor: str, message: str, tool_call: str = "") -> None:
	ensure_log_file()
	with LOG_PATH.open("a", newline="", encoding="utf-8") as csvfile:
		writer = csv.DictWriter(csvfile, fieldnames=LOG_HEADERS)
		writer.writerow(
			{
				"actor": actor,
				"message": message,
				"tool_call": tool_call,
				"timestamp": iso_now(),
			}
		)


def _request_api(
	method: str,
	path: str,
	*,
	params: dict[str, Any] | None = None,
	json_body: dict[str, Any] | None = None,
) -> dict[str, Any]:
	url = f"{API_BASE_URL}{path}"

	try:
		response = requests.request(
			method=method,
			url=url,
			params=params,
			json=json_body,
			timeout=15,
		)
	except requests.RequestException as exc:
		return {
			"ok": False,
			"status_code": None,
			"error": f"No se pudo conectar con la API: {exc}",
		}

	try:
		payload = response.json()
	except ValueError:
		payload = {"detail": response.text}

	if response.status_code >= 400:
		return {
			"ok": False,
			"status_code": response.status_code,
			"error": payload,
		}

	return {
		"ok": True,
		"status_code": response.status_code,
		"data": payload,
	}


def tool_list_inventory(_: dict[str, Any]) -> dict[str, Any]:
	return _request_api("GET", "/inventory")


def tool_add_product(args: dict[str, Any]) -> dict[str, Any]:
	return _request_api(
		"POST",
		"/inventory",
		json_body={
			"name": args.get("name"),
			"quantity": args.get("quantity"),
			"unit": args.get("unit"),
		},
	)


def tool_update_stock(args: dict[str, Any]) -> dict[str, Any]:
	product_id = args.get("product_id")
	return _request_api(
		"PATCH",
		f"/inventory/{product_id}",
		json_body={"delta": args.get("delta")},
	)


def tool_get_inventory_alerts(args: dict[str, Any]) -> dict[str, Any]:
	params = {}
	if "threshold" in args and args["threshold"] is not None:
		params["threshold"] = args["threshold"]
	return _request_api("GET", "/inventory/alerts", params=params or None)


TOOL_EXECUTORS = {
	"list_inventory": tool_list_inventory,
	"add_product": tool_add_product,
	"update_stock": tool_update_stock,
	"get_inventory_alerts": tool_get_inventory_alerts,
}


def check_api_ready() -> bool:
	result = _request_api("GET", "/health")
	return bool(result.get("ok"))


def parse_tool_arguments(raw: str | None) -> dict[str, Any]:
	if not raw:
		return {}
	try:
		return json.loads(raw)
	except json.JSONDecodeError:
		return {"_invalid_arguments": raw}


def run_agent_loop(client: Groq) -> None:
	messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]

	print("Agente de inventario listo. Escribe 'salir' para terminar.")
	while True:
		user_text = input("Tu: ").strip()
		if not user_text:
			continue
		if user_text.lower() in {"salir", "exit", "quit"}:
			print("Hasta luego.")
			break

		messages.append({"role": "user", "content": user_text})
		log_event("user", user_text)

		answered = False
		for _ in range(MAX_STEPS):
			try:
				completion = client.chat.completions.create(
					model=MODEL_NAME,
					messages=messages,
					tools=TOOLS,
					tool_choice="auto",
					temperature=0.2,
					max_completion_tokens=1024,
				)
			except BadRequestError as exc:
				error_message = str(exc)
				fallback = (
					"No pude interpretar esa accion con seguridad. "
					"Prueba con una instruccion mas concreta, por ejemplo: "
					"'agrega producto <nombre> con <cantidad> <unidad>' "
					"o 'actualiza producto id <id> con delta <valor>'."
				)
				print(f"Agente: {fallback}")
				log_event("agent", fallback)
				log_event("tool", error_message, "groq_error")
				answered = True
				break
			except Exception as exc:
				fallback = (
					"Ocurrio un error inesperado al consultar el modelo. "
					"Intenta de nuevo en unos segundos."
				)
				print(f"Agente: {fallback}")
				log_event("agent", fallback)
				log_event("tool", str(exc), "agent_error")
				answered = True
				break

			assistant_message = completion.choices[0].message
			tool_calls = assistant_message.tool_calls or []
			assistant_content = assistant_message.content or ""

			assistant_dict: dict[str, Any] = {
				"role": "assistant",
				"content": assistant_content,
			}

			if tool_calls:
				assistant_dict["tool_calls"] = []
				for call in tool_calls:
					assistant_dict["tool_calls"].append(
						{
							"id": call.id,
							"type": "function",
							"function": {
								"name": call.function.name,
								"arguments": call.function.arguments,
							},
						}
					)

			messages.append(assistant_dict)

			if not tool_calls:
				final_text = assistant_content.strip() or "No tengo una respuesta en este momento."
				print(f"Agente: {final_text}")
				log_event("agent", final_text)
				answered = True
				break

			for call in tool_calls:
				tool_name = call.function.name
				args = parse_tool_arguments(call.function.arguments)

				log_event(
					"agent",
					f"Llamando a tool {tool_name} con argumentos: {json.dumps(args, ensure_ascii=False)}",
					tool_name,
				)

				executor = TOOL_EXECUTORS.get(tool_name)
				if executor is None:
					tool_result: dict[str, Any] = {
						"ok": False,
						"error": f"Tool desconocida: {tool_name}",
					}
				else:
					tool_result = executor(args)

				tool_result_text = json.dumps(tool_result, ensure_ascii=False)
				log_event("tool", tool_result_text, tool_name)

				messages.append(
					{
						"role": "tool",
						"tool_call_id": call.id,
						"name": tool_name,
						"content": tool_result_text,
					}
				)

		if not answered:
			fallback = (
				"No pude completar la solicitud en el numero maximo de pasos. "
				"Prueba reformular o divide la peticion."
			)
			print(f"Agente: {fallback}")
			log_event("agent", fallback)


def main() -> None:
	ensure_log_file()

	if not os.getenv("GROQ_API_KEY"):
		print("Falta GROQ_API_KEY en variables de entorno.")
		return

	if not check_api_ready():
		print("La API no esta disponible. Arranca primero FastAPI y vuelve a intentar.")
		return

	client = Groq()
	run_agent_loop(client)


if __name__ == "__main__":
	main()
