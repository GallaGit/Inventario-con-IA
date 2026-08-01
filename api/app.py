from __future__ import annotations

import csv
from pathlib import Path
from threading import RLock

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PRODUCTS_CSV = DATA_DIR / "products.csv"
CSV_HEADERS = ["id", "name", "quantity", "unit"]
CSV_LOCK = RLock()


class ProductCreate(BaseModel):
	name: str = Field(min_length=1, description="Nombre del producto")
	quantity: float = Field(ge=0, description="Cantidad inicial")
	unit: str = Field(min_length=1, description="Unidad de medida")


class StockDelta(BaseModel):
	delta: float = Field(description="Cambio de stock. Positivo suma, negativo resta")


class Product(BaseModel):
	id: int
	name: str
	quantity: float
	unit: str


app = FastAPI(
	title="Inventario API",
	description="API REST para inventario con persistencia en CSV",
	version="1.0.0",
)


def _ensure_storage_unlocked() -> None:
	DATA_DIR.mkdir(parents=True, exist_ok=True)
	if not PRODUCTS_CSV.exists():
		with PRODUCTS_CSV.open("w", newline="", encoding="utf-8") as csvfile:
			writer = csv.DictWriter(csvfile, fieldnames=CSV_HEADERS)
			writer.writeheader()


def _read_products_unlocked() -> list[dict]:
	_ensure_storage_unlocked()
	products: list[dict] = []

	with PRODUCTS_CSV.open("r", newline="", encoding="utf-8") as csvfile:
		reader = csv.DictReader(csvfile)
		for row in reader:
			try:
				products.append(
					{
						"id": int(row["id"]),
						"name": row["name"],
						"quantity": float(row["quantity"]),
						"unit": row["unit"],
					}
				)
			except (KeyError, TypeError, ValueError) as exc:
				raise RuntimeError("products.csv tiene un formato invalido") from exc

	return products


def _read_products() -> list[dict]:
	with CSV_LOCK:
		return _read_products_unlocked()


def _write_products_unlocked(products: list[dict]) -> None:
	_ensure_storage_unlocked()
	with PRODUCTS_CSV.open("w", newline="", encoding="utf-8") as csvfile:
		writer = csv.DictWriter(csvfile, fieldnames=CSV_HEADERS)
		writer.writeheader()
		for product in products:
			writer.writerow(
				{
					"id": product["id"],
					"name": product["name"],
					"quantity": product["quantity"],
					"unit": product["unit"],
				}
			)


def _next_product_id(products: list[dict]) -> int:
	if not products:
		return 1
	return max(product["id"] for product in products) + 1


@app.get("/health")
def health() -> dict:
	return {"status": "ok"}


@app.get("/inventory", response_model=list[Product])
def list_inventory() -> list[dict]:
	try:
		return _read_products()
	except RuntimeError as exc:
		raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/inventory", response_model=Product, status_code=201)
def create_product(payload: ProductCreate) -> dict:
	with CSV_LOCK:
		try:
			products = _read_products_unlocked()
		except RuntimeError as exc:
			raise HTTPException(status_code=500, detail=str(exc)) from exc

		product = {
			"id": _next_product_id(products),
			"name": payload.name.strip(),
			"quantity": float(payload.quantity),
			"unit": payload.unit.strip(),
		}

		if not product["name"] or not product["unit"]:
			raise HTTPException(
				status_code=400,
				detail="Los campos name y unit no pueden estar vacios",
			)

		products.append(product)
		_write_products_unlocked(products)

	return product


@app.patch("/inventory/{product_id}", response_model=Product)
def update_stock(product_id: int, payload: StockDelta) -> dict:
	with CSV_LOCK:
		try:
			products = _read_products_unlocked()
		except RuntimeError as exc:
			raise HTTPException(status_code=500, detail=str(exc)) from exc

		product = next((item for item in products if item["id"] == product_id), None)
		if product is None:
			raise HTTPException(
				status_code=404,
				detail=f"No existe un producto con id {product_id}",
			)

		new_quantity = product["quantity"] + float(payload.delta)
		if new_quantity < 0:
			raise HTTPException(
				status_code=400,
				detail="No se puede actualizar el stock a un valor negativo",
			)

		product["quantity"] = new_quantity
		_write_products_unlocked(products)

	return product


@app.get("/inventory/alerts", response_model=list[Product])
def inventory_alerts(
	threshold: float = Query(default=10, ge=0, description="Umbral de stock bajo"),
) -> list[dict]:
	try:
		products = _read_products()
	except RuntimeError as exc:
		raise HTTPException(status_code=500, detail=str(exc)) from exc

	return [product for product in products if product["quantity"] < threshold]
