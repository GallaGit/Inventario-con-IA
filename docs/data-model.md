# Modelo de datos y dummies

## Objetivo

Definir una estructura de datos simple, persistente y suficiente para soportar el proyecto académico antes de escribir código.

## Archivos CSV previstos

### products.csv

Representa el estado actual del inventario.

Campos propuestos:

- sku: identificador único del producto.
- name: nombre legible del producto.
- category: categoría del producto.
- quantity: stock actual.
- unit: unidad de medida.
- min_stock: umbral de alerta.
- updated_at: fecha de última actualización en formato ISO 8601.

Ejemplo:

```csv
sku,name,category,quantity,unit,min_stock,updated_at
OAT-001,Leche de avena 1L,Bebidas,42,unidades,15,2026-08-01T10:00:00
CAF-250,Arábica premium 250g,Cafe,18,unidades,10,2026-08-01T10:00:00
VAS-012,Vasos compostables 12oz,Desechables,300,unidades,100,2026-08-01T10:00:00
```

### movements.csv

Registra cada cambio de stock para mantener trazabilidad.

Campos propuestos:

- movement_id: identificador único del movimiento.
- timestamp: fecha y hora del movimiento en ISO 8601.
- sku: producto afectado.
- type: entrada o salida.
- quantity: cantidad movida.
- unit: unidad del producto.
- reason: motivo del movimiento.

Ejemplo:

```csv
movement_id,timestamp,sku,type,quantity,unit,reason
MOV-0001,2026-08-01T09:00:00,OAT-001,entrada,30,unidades,Reposicion proveedor
MOV-0002,2026-08-01T14:30:00,CAF-250,salida,12,unidades,Venta del dia
```

### conversation_log.csv

Debe seguir el requisito del enunciado: append-only, sin sobrescribir sesiones anteriores.

Campos obligatorios del enunciado:

- actor: user, agent o tool.
- message: texto o resultado del evento.
- tool_call: nombre de la tool llamada, vacío si no aplica.
- timestamp: fecha y hora en ISO 8601.

Ejemplo:

```csv
actor,message,tool_call,timestamp
user,Acaban de llegar 30 unidades de leche de avena,,2026-08-01T11:00:00
agent,Voy a registrar una entrada de stock,,2026-08-01T11:00:01
tool,{"sku":"OAT-001","quantity":72},register_stock_entry,2026-08-01T11:00:02
agent,He registrado la reposicion. Ahora hay 72 unidades.,,2026-08-01T11:00:03
```

## Catálogo dummy recomendado

El catálogo inicial debería representar una tienda de suministros para cafeterías. Categorías recomendadas:

- Café en grano y molido.
- Leches y bebidas vegetales.
- Sirope y toppings.
- Vasos, tapas y pajitas.
- Productos de limpieza.
- Filtros y consumibles de máquina.

## Casos dummy que conviene cubrir

- Productos con stock normal.
- Productos por debajo del mínimo.
- Productos agotados.
- Dos productos con nombres parecidos.
- Venta que casi deja el stock en cero.
- Intento de salida inválida por falta de stock.

## Reglas de negocio documentadas

- quantity no puede quedar en negativo.
- unit debe ser coherente con el producto.
- min_stock debe ser mayor o igual que cero.
- Cada cambio de stock debe reflejarse en movements.csv.
- La conversación debe quedar registrada aunque una tool falle.

## Decisión de diseño asumida

Aunque el enunciado solo obliga explícitamente a persistir productos y el log de conversación, esta documentación incluye movements.csv desde el inicio porque mejora trazabilidad y facilita depuración y pruebas.