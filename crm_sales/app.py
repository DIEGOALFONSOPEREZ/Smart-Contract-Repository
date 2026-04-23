from __future__ import annotations

from typing import List

from .db import init_db
from .services import (
    CustomerService,
    ProductService,
    ReportService,
    SaleItemInput,
    SalesService,
)


def ask(prompt: str, cast=str, allow_empty: bool = False):
    while True:
        raw = input(prompt).strip()
        if not raw and allow_empty:
            return None
        try:
            return cast(raw)
        except ValueError:
            print('Valor inválido. Intente de nuevo.')


def customers_menu():
    print('\n--- Gestión de clientes ---')
    print('1) Registrar cliente')
    print('2) Buscar cliente')
    print('3) Editar cliente')
    print('4) Historial de compras')
    option = ask('Seleccione: ', int)

    if option == 1:
        customer_id = CustomerService.create(
            ask('Nombre: '),
            ask('Teléfono: '),
            ask('Email: '),
            ask('Dirección: '),
        )
        print(f'Cliente registrado con ID {customer_id}.')
    elif option == 2:
        term = ask('Texto de búsqueda: ')
        rows = CustomerService.search(term)
        for r in rows:
            print(f"[{r['id']}] {r['name']} - {r['phone']} - {r['email']}")
    elif option == 3:
        cid = ask('ID cliente: ', int)
        CustomerService.update(
            cid,
            ask('Nombre: '),
            ask('Teléfono: '),
            ask('Email: '),
            ask('Dirección: '),
        )
        print('Cliente actualizado.')
    elif option == 4:
        cid = ask('ID cliente: ', int)
        for h in CustomerService.purchase_history(cid):
            print(f"Venta {h['id']} | {h['created_at']} | Total {h['total']:.2f}")


def products_menu():
    print('\n--- Gestión de productos ---')
    print('1) Crear producto')
    print('2) Editar producto')
    print('3) Eliminar producto')
    print('4) Listar productos')
    print('5) Alertas de stock bajo')
    option = ask('Seleccione: ', int)

    if option == 1:
        pid = ProductService.create(
            ask('Nombre: '), ask('Precio: ', float), ask('Costo: ', float), ask('Stock: ', int)
        )
        print(f'Producto creado con ID {pid}.')
    elif option == 2:
        pid = ask('ID producto: ', int)
        ProductService.update(
            pid,
            ask('Nombre: '),
            ask('Precio: ', float),
            ask('Costo: ', float),
            ask('Stock: ', int),
        )
        print('Producto actualizado.')
    elif option == 3:
        pid = ask('ID producto a eliminar: ', int)
        ProductService.delete(pid)
        print('Producto eliminado.')
    elif option == 4:
        for p in ProductService.list_all():
            print(f"[{p['id']}] {p['name']} | Precio: {p['price']} | Costo: {p['cost']} | Stock: {p['stock']}")
    elif option == 5:
        threshold = ask('Umbral de stock (default 5): ', int, allow_empty=True)
        for p in ProductService.low_stock(threshold or 5):
            print(f"{p['name']} -> stock {p['stock']}")


def sales_menu():
    print('\n--- Registro de ventas ---')
    customer_id = ask('ID cliente (enter para consumidor final): ', int, allow_empty=True)
    items: List[SaleItemInput] = []

    while True:
        product_id = ask('ID producto (0 para terminar): ', int)
        if product_id == 0:
            break
        quantity = ask('Cantidad: ', int)
        items.append(SaleItemInput(product_id=product_id, quantity=quantity))

    try:
        sale_id = SalesService.create_sale(customer_id, items)
        ticket = SalesService.generate_ticket(sale_id)
        print(f'Venta registrada con ID {sale_id}. Ticket: {ticket}')
    except ValueError as e:
        print(f'Error: {e}')


def reports_menu():
    print('\n--- Reportes ---')
    print('1) Ventas diarias')
    print('2) Ventas semanales')
    print('3) Ventas mensuales')
    print('4) Productos más vendidos')
    print('5) Ingresos totales')
    print('6) Exportar ventas CSV')
    option = ask('Seleccione: ', int)

    if option in (1, 2, 3):
        mapping = {1: 'day', 2: 'week', 3: 'month'}
        for r in ReportService.sales_by_period(mapping[option]):
            print(f"{r['period']} | ventas: {r['sales_count']} | monto: {r['amount']}")
    elif option == 4:
        for r in ReportService.top_products():
            print(f"{r['name']} | unidades: {r['units']} | ingresos: {r['revenue']}")
    elif option == 5:
        print(f'Ingresos totales: {ReportService.total_income():.2f}')
    elif option == 6:
        path = ReportService.export_sales_csv()
        print(f'Archivo generado: {path}')


def dashboard_menu():
    print('\n--- Dashboard ---')
    data = ReportService.dashboard()
    print(f"Total ventas: {data['total_sales']}")
    print(f"Número de clientes: {data['customer_count']}")
    print(f"Producto más vendido: {data['top_product']}")


def main():
    init_db()
    while True:
        print('\n=== CRM de Ventas ===')
        print('1) Gestión de clientes')
        print('2) Gestión de productos')
        print('3) Registro de ventas')
        print('4) Reportes')
        print('5) Dashboard')
        print('0) Salir')

        option = ask('Seleccione: ', int)
        if option == 1:
            customers_menu()
        elif option == 2:
            products_menu()
        elif option == 3:
            sales_menu()
        elif option == 4:
            reports_menu()
        elif option == 5:
            dashboard_menu()
        elif option == 0:
            print('Hasta luego.')
            break
        else:
            print('Opción no válida.')
