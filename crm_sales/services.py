from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .db import get_connection


@dataclass
class SaleItemInput:
    product_id: int
    quantity: int


class CustomerService:
    @staticmethod
    def create(name: str, phone: str, email: str, address: str) -> int:
        with get_connection() as conn:
            cur = conn.execute(
                'INSERT INTO customers(name, phone, email, address) VALUES (?, ?, ?, ?)',
                (name, phone, email, address),
            )
            return cur.lastrowid

    @staticmethod
    def search(term: str):
        with get_connection() as conn:
            return conn.execute(
                '''
                SELECT * FROM customers
                WHERE name LIKE ? OR phone LIKE ? OR email LIKE ?
                ORDER BY id DESC
                ''',
                (f'%{term}%', f'%{term}%', f'%{term}%'),
            ).fetchall()

    @staticmethod
    def update(customer_id: int, name: str, phone: str, email: str, address: str) -> None:
        with get_connection() as conn:
            conn.execute(
                '''
                UPDATE customers
                SET name=?, phone=?, email=?, address=?
                WHERE id=?
                ''',
                (name, phone, email, address, customer_id),
            )

    @staticmethod
    def purchase_history(customer_id: int):
        with get_connection() as conn:
            return conn.execute(
                '''
                SELECT s.id, s.total, s.created_at
                FROM sales s
                WHERE s.customer_id = ?
                ORDER BY s.created_at DESC
                ''',
                (customer_id,),
            ).fetchall()

    @staticmethod
    def count() -> int:
        with get_connection() as conn:
            row = conn.execute('SELECT COUNT(*) AS c FROM customers').fetchone()
            return row['c']


class ProductService:
    @staticmethod
    def create(name: str, price: float, cost: float, stock: int) -> int:
        with get_connection() as conn:
            cur = conn.execute(
                'INSERT INTO products(name, price, cost, stock) VALUES (?, ?, ?, ?)',
                (name, price, cost, stock),
            )
            return cur.lastrowid

    @staticmethod
    def list_all():
        with get_connection() as conn:
            return conn.execute('SELECT * FROM products ORDER BY id DESC').fetchall()

    @staticmethod
    def find_by_id(product_id: int):
        with get_connection() as conn:
            return conn.execute('SELECT * FROM products WHERE id=?', (product_id,)).fetchone()

    @staticmethod
    def update(product_id: int, name: str, price: float, cost: float, stock: int) -> None:
        with get_connection() as conn:
            conn.execute(
                '''
                UPDATE products
                SET name=?, price=?, cost=?, stock=?
                WHERE id=?
                ''',
                (name, price, cost, stock, product_id),
            )

    @staticmethod
    def delete(product_id: int) -> None:
        with get_connection() as conn:
            conn.execute('DELETE FROM products WHERE id=?', (product_id,))

    @staticmethod
    def low_stock(threshold: int = 5):
        with get_connection() as conn:
            return conn.execute(
                'SELECT * FROM products WHERE stock <= ? ORDER BY stock ASC', (threshold,)
            ).fetchall()


class SalesService:
    @staticmethod
    def create_sale(customer_id: int | None, items: Iterable[SaleItemInput]) -> int:
        items = list(items)
        if not items:
            raise ValueError('La venta necesita al menos un producto.')

        with get_connection() as conn:
            prepared = []
            total = 0.0
            for item in items:
                product = conn.execute(
                    'SELECT id, name, price, stock FROM products WHERE id=?', (item.product_id,)
                ).fetchone()
                if product is None:
                    raise ValueError(f'Producto {item.product_id} no existe.')
                if item.quantity > product['stock']:
                    raise ValueError(
                        f"Stock insuficiente para '{product['name']}'. Disponible: {product['stock']}"
                    )
                subtotal = float(product['price']) * item.quantity
                total += subtotal
                prepared.append((product['id'], item.quantity, float(product['price']), subtotal))

            cur = conn.execute(
                'INSERT INTO sales(customer_id, total) VALUES (?, ?)',
                (customer_id, total),
            )
            sale_id = cur.lastrowid

            for product_id, quantity, unit_price, subtotal in prepared:
                conn.execute(
                    '''
                    INSERT INTO sale_items(sale_id, product_id, quantity, unit_price, subtotal)
                    VALUES (?, ?, ?, ?, ?)
                    ''',
                    (sale_id, product_id, quantity, unit_price, subtotal),
                )
                conn.execute(
                    'UPDATE products SET stock = stock - ? WHERE id=?',
                    (quantity, product_id),
                )

            return sale_id

    @staticmethod
    def get_ticket_data(sale_id: int):
        with get_connection() as conn:
            sale = conn.execute(
                '''
                SELECT s.id, s.total, s.created_at, c.name AS customer_name
                FROM sales s
                LEFT JOIN customers c ON c.id = s.customer_id
                WHERE s.id=?
                ''',
                (sale_id,),
            ).fetchone()
            items = conn.execute(
                '''
                SELECT p.name, si.quantity, si.unit_price, si.subtotal
                FROM sale_items si
                JOIN products p ON p.id = si.product_id
                WHERE si.sale_id=?
                ''',
                (sale_id,),
            ).fetchall()
            return sale, items

    @staticmethod
    def generate_ticket(sale_id: int, directory: Path = Path('tickets')) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        sale, items = SalesService.get_ticket_data(sale_id)
        if sale is None:
            raise ValueError('Venta no encontrada.')

        ticket_path = directory / f'ticket_{sale_id}.txt'
        lines = [
            '=== COMPROBANTE DE VENTA ===',
            f"Venta ID: {sale['id']}",
            f"Fecha: {sale['created_at']}",
            f"Cliente: {sale['customer_name'] or 'Consumidor final'}",
            '--- Detalle ---',
        ]
        for item in items:
            lines.append(
                f"{item['name']} x{item['quantity']} @ {item['unit_price']:.2f} = {item['subtotal']:.2f}"
            )
        lines.extend(['----------------', f"TOTAL: {sale['total']:.2f}"])
        ticket_path.write_text('\n'.join(lines), encoding='utf-8')
        return ticket_path


class ReportService:
    @staticmethod
    def sales_by_period(group_by: str = 'day'):
        valid = {'day': '%Y-%m-%d', 'week': '%Y-%W', 'month': '%Y-%m'}
        if group_by not in valid:
            raise ValueError('group_by debe ser day, week o month')
        with get_connection() as conn:
            return conn.execute(
                f'''
                SELECT strftime('{valid[group_by]}', created_at) AS period,
                       COUNT(*) AS sales_count,
                       ROUND(SUM(total), 2) AS amount
                FROM sales
                GROUP BY period
                ORDER BY period DESC
                '''
            ).fetchall()

    @staticmethod
    def top_products(limit: int = 5):
        with get_connection() as conn:
            return conn.execute(
                '''
                SELECT p.name,
                       SUM(si.quantity) AS units,
                       ROUND(SUM(si.subtotal), 2) AS revenue
                FROM sale_items si
                JOIN products p ON p.id = si.product_id
                GROUP BY p.id, p.name
                ORDER BY units DESC
                LIMIT ?
                ''',
                (limit,),
            ).fetchall()

    @staticmethod
    def total_income() -> float:
        with get_connection() as conn:
            row = conn.execute('SELECT COALESCE(SUM(total), 0) AS total FROM sales').fetchone()
            return float(row['total'])

    @staticmethod
    def dashboard():
        with get_connection() as conn:
            total_sales = conn.execute('SELECT COUNT(*) AS c FROM sales').fetchone()['c']
            customer_count = conn.execute('SELECT COUNT(*) AS c FROM customers').fetchone()['c']
            top = conn.execute(
                '''
                SELECT p.name, SUM(si.quantity) AS units
                FROM sale_items si
                JOIN products p ON p.id = si.product_id
                GROUP BY p.id
                ORDER BY units DESC
                LIMIT 1
                '''
            ).fetchone()

        return {
            'total_sales': total_sales,
            'customer_count': customer_count,
            'top_product': top['name'] if top else 'N/A',
        }

    @staticmethod
    def export_sales_csv(path: Path = Path('sales_export.csv')) -> Path:
        with get_connection() as conn:
            rows = conn.execute(
                '''
                SELECT s.id, s.created_at, c.name AS customer, s.total
                FROM sales s
                LEFT JOIN customers c ON c.id = s.customer_id
                ORDER BY s.id
                '''
            ).fetchall()

        with path.open('w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['sale_id', 'date', 'customer', 'total'])
            for r in rows:
                writer.writerow([r['id'], r['created_at'], r['customer'] or 'Consumidor final', r['total']])
        return path
