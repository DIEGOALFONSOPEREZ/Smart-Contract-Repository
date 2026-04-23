# CRM de Ventas (Python + SQLite)

Sistema de gestión de ventas orientado a negocios pequeños y medianos, con enfoque modular y fácil de escalar.

## Arquitectura

- `crm_sales/db.py`: capa de persistencia y esquema de base de datos SQLite.
- `crm_sales/services.py`: lógica de negocio (clientes, productos, ventas, reportes).
- `crm_sales/app.py`: interfaz CLI (presentación) y flujo principal.
- `main.py`: punto de entrada.

Este diseño separa responsabilidades y sigue una estructura tipo MVC simplificada:
- **Modelo/DB**: tablas y conexión.
- **Control/Servicio**: validaciones y procesos (ventas, stock, reportes).
- **Vista**: menú por consola.

## Funcionalidades implementadas

1. Gestión de clientes
   - Alta, búsqueda, edición e historial de compras.
2. Gestión de productos
   - Alta, edición, eliminación, inventario, precio, costo, stock.
3. Registro de ventas
   - Crear venta con cliente opcional y múltiples productos.
   - Cálculo automático del total.
   - Generación de ticket en archivo `tickets/ticket_<id>.txt`.
4. Reportes
   - Ventas diarias, semanales y mensuales.
   - Productos más vendidos.
   - Ingresos totales.
5. Dashboard
   - Total ventas, número de clientes y producto más vendido.
6. Extras
   - Exportación de ventas a CSV.
   - Alertas de stock bajo.

## Requisitos

- Python 3.10+
- Sin dependencias externas (usa solo librería estándar).

## Ejecución

```bash
python3 main.py
```

## Ejemplo de uso rápido

1. Ir a `Gestión de productos` y crear productos.
2. Ir a `Gestión de clientes` y registrar clientes.
3. Ir a `Registro de ventas` para vender (seleccionar cliente y productos).
4. Revisar `Reportes` y `Dashboard`.
5. Ver ticket generado en carpeta `tickets/`.

## Escalabilidad sugerida

- Migrar interfaz a Web (Flask/FastAPI + frontend).
- Agregar autenticación y roles (admin/vendedor).
- Implementar auditoría de cambios y bitácora.
- Exponer API REST para integraciones con e-commerce.
- Añadir pruebas unitarias e integración con CI/CD.
