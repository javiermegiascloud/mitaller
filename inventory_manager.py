import argparse
import csv
import os
import sqlite3
from typing import List, Optional

DB_PATH = "inventory.db"
ROOT_CATEGORIES = [
    "Resistencias",
    "Condensadores",
    "Diodos",
    "Transistores",
    "Circuitos Integrados",
    "Microcontroladores",
]

E96_VALUES = [
    1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30,
    1.33, 1.37, 1.40, 1.43, 1.47, 1.50, 1.54, 1.58, 1.62, 1.65, 1.69, 1.74,
    1.78, 1.82, 1.87, 1.91, 1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32,
    2.37, 2.43, 2.49, 2.55, 2.61, 2.67, 2.74, 2.80, 2.87, 2.94, 3.01, 3.09,
    3.16, 3.24, 3.32, 3.40, 3.48, 3.57, 3.65, 3.74, 3.83, 3.92, 4.02, 4.12,
    4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23, 5.36, 5.49,
    5.62, 5.76, 5.90, 6.04, 6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32,
    7.50, 7.68, 7.87, 8.06, 8.25, 8.45, 8.66, 8.87, 9.09, 9.31, 9.53, 9.76,
]

E24_VALUES = [
    1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
    3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1,
]


def connect_db(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection):
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            parent_id INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(parent_id) REFERENCES categories(id)
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS component_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            value_series TEXT,
            description TEXT,
            FOREIGN KEY(category_id) REFERENCES categories(id)
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            component_type_id INTEGER NOT NULL,
            reference TEXT,
            manufacturer TEXT,
            value REAL NOT NULL,
            unit TEXT DEFAULT 'ohm',
            tolerance TEXT,
            package TEXT,
            quantity INTEGER NOT NULL DEFAULT 0,
            location TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(component_type_id) REFERENCES component_types(id)
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            inventory_id INTEGER NOT NULL,
            delta INTEGER NOT NULL,
            reason TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(inventory_id) REFERENCES inventory(id)
        )
        """
    )

    for name in ROOT_CATEGORIES:
        ensure_category(conn, name)

    conn.commit()


def ensure_category(conn: sqlite3.Connection, name: str, parent_name: Optional[str] = None):
    parent_id = None
    if parent_name:
        parent = conn.execute(
            "SELECT id FROM categories WHERE name = ?", (parent_name,)
        ).fetchone()
        if not parent:
            raise ValueError(f"Categoría padre no encontrada: {parent_name}")
        parent_id = parent["id"]

    existing = conn.execute(
        "SELECT id FROM categories WHERE name = ? AND COALESCE(parent_id, -1) = ?",
        (name, parent_id if parent_id is not None else -1),
    ).fetchone()

    if existing:
        return existing["id"]

    cur = conn.execute(
        "INSERT INTO categories (name, parent_id) VALUES (?, ?)",
        (name, parent_id),
    )
    conn.commit()
    return cur.lastrowid


def get_category_id(conn: sqlite3.Connection, name: str):
    row = conn.execute("SELECT id FROM categories WHERE name = ?", (name,)).fetchone()
    if not row:
        return None
    return row["id"]


def add_category(conn: sqlite3.Connection, name: str, parent_name: Optional[str] = None):
    parent_id = None
    if parent_name:
        parent_id = get_category_id(conn, parent_name)
        if parent_id is None:
            raise ValueError(f"La categoría padre '{parent_name}' no existe.")
    existing = conn.execute(
        "SELECT id FROM categories WHERE name = ? AND COALESCE(parent_id, -1) = ?",
        (name, parent_id if parent_id is not None else -1),
    ).fetchone()
    if existing:
        return existing["id"]
    cur = conn.execute(
        "INSERT INTO categories (name, parent_id) VALUES (?, ?)",
        (name, parent_id),
    )
    conn.commit()
    return cur.lastrowid


def add_component_type(conn: sqlite3.Connection, category_name: str, type_name: str, value_series: str = "", description: str = ""):
    category_id = get_category_id(conn, category_name)
    if category_id is None:
        raise ValueError(f"La categoría '{category_name}' no existe.")

    existing = conn.execute(
        "SELECT id FROM component_types WHERE category_id = ? AND name = ?",
        (category_id, type_name),
    ).fetchone()
    if existing:
        return existing["id"]

    cur = conn.execute(
        "INSERT INTO component_types (category_id, name, value_series, description) VALUES (?, ?, ?, ?)",
        (category_id, type_name, value_series, description),
    )
    conn.commit()
    return cur.lastrowid


def infer_series_for_category(category_name: str) -> str:
    normalized = category_name.strip().lower()
    if "resist" in normalized:
        return "E96"
    if "condens" in normalized:
        return "E24"
    return ""


def get_default_component_type_name(category_name: str) -> str:
    return infer_series_for_category(category_name)


def format_value(value: float) -> str:
    if value >= 1_000_000:
        return f"{value / 1_000_000:.3f} M"
    if value >= 1_000:
        return f"{value / 1_000:.3f} k"
    if value >= 1:
        return f"{value:.3f}"
    return f"{value:.4f}"


def get_series_values(series_name: str) -> List[float]:
    series_name = (series_name or "").upper()
    if series_name == "E96":
        return E96_VALUES
    if series_name == "E24":
        return E24_VALUES
    return []


def prompt_select_value(series_name: str) -> float:
    values = get_series_values(series_name)
    if not values:
        raise ValueError("No hay una serie normalizada definida para este tipo de componente.")

    print(f"\nValores normalizados de la serie {series_name}:")
    for index, value in enumerate(values, start=1):
        print(f"{index:>3}. {format_value(value)}")

    option = input("Selecciona un valor por número o escribe uno manualmente: ").strip()
    if option == "":
        raise ValueError("Debes introducir un valor.")

    try:
        idx = int(option)
        if 1 <= idx <= len(values):
            return values[idx - 1]
    except ValueError:
        pass

    try:
        return float(option)
    except ValueError:
        raise ValueError(f"Valor inválido: {option}")


def add_inventory_item(
    conn: sqlite3.Connection,
    component_type_name: str,
    category_name: str,
    quantity: int,
    value: Optional[float] = None,
    reference: str = "",
    manufacturer: str = "",
    unit: str = "",
    tolerance: str = "",
    package: str = "",
    location: str = "",
    notes: str = "",
):
    category_id = get_category_id(conn, category_name)
    if category_id is None:
        raise ValueError(f"La categoría '{category_name}' no existe.")

    component_row = conn.execute(
        "SELECT * FROM component_types WHERE category_id = ? AND name = ?",
        (category_id, component_type_name),
    ).fetchone()
    if not component_row:
        raise ValueError(f"El tipo '{component_type_name}' no existe en '{category_name}'.")

    series_name = component_row["value_series"] or infer_series_for_category(category_name)
    if value is None:
        value = prompt_select_value(series_name)

    if not unit:
        unit = "ohm" if "resist" in category_name.lower() else "uF" if "condens" in category_name.lower() else ""

    existing = conn.execute(
        "SELECT * FROM inventory WHERE component_type_id = ? AND value = ? AND COALESCE(reference, '') = ? AND COALESCE(package, '') = ?",
        (component_row["id"], value, reference or "", package or ""),
    ).fetchone()

    if existing:
        new_quantity = existing["quantity"] + quantity
        conn.execute(
            "UPDATE inventory SET quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_quantity, existing["id"]),
        )
        conn.execute(
            "INSERT INTO stock_movements (inventory_id, delta, reason) VALUES (?, ?, ?)",
            (existing["id"], quantity, "Entrada de inventario"),
        )
        conn.commit()
        return existing["id"]

    cur = conn.execute(
        "INSERT INTO inventory (component_type_id, reference, manufacturer, value, unit, tolerance, package, quantity, location, notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            component_row["id"],
            reference,
            manufacturer,
            value,
            unit,
            tolerance,
            package,
            quantity,
            location,
            notes,
        ),
    )
    conn.execute(
        "INSERT INTO stock_movements (inventory_id, delta, reason) VALUES (?, ?, ?)",
        (cur.lastrowid, quantity, "Entrada de inventario"),
    )
    conn.commit()
    return cur.lastrowid


def adjust_stock(conn: sqlite3.Connection, inventory_id: int, delta: int, reason: str = "Ajuste manual"):
    row = conn.execute("SELECT * FROM inventory WHERE id = ?", (inventory_id,)).fetchone()
    if not row:
        raise ValueError(f"No existe la pieza con id {inventory_id}.")

    new_quantity = row["quantity"] + delta
    if new_quantity < 0:
        raise ValueError("La cantidad resultante no puede ser negativa.")

    conn.execute(
        "UPDATE inventory SET quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (new_quantity, inventory_id),
    )
    conn.execute(
        "INSERT INTO stock_movements (inventory_id, delta, reason) VALUES (?, ?, ?)",
        (inventory_id, delta, reason),
    )
    conn.commit()
    return new_quantity


def list_categories(conn: sqlite3.Connection):
    rows = conn.execute(
        "SELECT id, name, parent_id FROM categories ORDER BY parent_id, name"
    ).fetchall()
    for row in rows:
        indent = "  " if row["parent_id"] else ""
        print(f"{indent}{row['id']}. {row['name']}")


def list_inventory(conn: sqlite3.Connection):
    rows = conn.execute(
        """
        SELECT i.id, c.name AS category, ct.name AS component_type, i.reference, i.value, i.unit, i.quantity, i.location
        FROM inventory i
        JOIN component_types ct ON ct.id = i.component_type_id
        JOIN categories c ON c.id = ct.category_id
        ORDER BY c.name, ct.name, i.value
        """
    ).fetchall()

    if not rows:
        print("No hay piezas registradas en el inventario.")
        return

    print("\nInventario actual:\n")
    print(f"{'ID':>3} | {'Categoría':<20} | {'Tipo':<18} | {'Valor':>8} | {'Cantidad':>8} | {'Ubicación':<10}")
    print("-" * 95)
    for row in rows:
        print(
            f"{row['id']:>3} | {row['category']:<20} | {row['component_type']:<18} | {row['value']:>8.3f} | {row['quantity']:>8} | {row['location']:<10}"
        )


def list_component_types(conn: sqlite3.Connection):
    rows = conn.execute(
        """
        SELECT ct.id, c.name AS category, ct.name AS type_name, ct.value_series
        FROM component_types ct
        JOIN categories c ON c.id = ct.category_id
        ORDER BY c.name, ct.name
        """
    ).fetchall()

    if not rows:
        print("No hay tipos de componentes definidos.")
        return

    print("\nTipos registrados:\n")
    for row in rows:
        print(f"{row['id']}. {row['category']} / {row['type_name']} | serie: {row['value_series'] or 'manual'}")


def search_inventory(conn: sqlite3.Connection, query: str = ""):
    term = (query or "").strip()
    if not term:
        return conn.execute(
            """
            SELECT i.id, c.name AS category, ct.name AS component_type, i.reference, i.manufacturer,
                   i.value, i.unit, i.quantity, i.package, i.location, i.notes
            FROM inventory i
            JOIN component_types ct ON ct.id = i.component_type_id
            JOIN categories c ON c.id = ct.category_id
            ORDER BY c.name, ct.name, i.value
            """
        ).fetchall()

    like_term = f"%{term}%"
    return conn.execute(
        """
        SELECT i.id, c.name AS category, ct.name AS component_type, i.reference, i.manufacturer,
               i.value, i.unit, i.quantity, i.package, i.location, i.notes
        FROM inventory i
        JOIN component_types ct ON ct.id = i.component_type_id
        JOIN categories c ON c.id = ct.category_id
        WHERE c.name LIKE ?
           OR ct.name LIKE ?
           OR i.reference LIKE ?
           OR i.manufacturer LIKE ?
           OR CAST(i.value AS TEXT) LIKE ?
           OR i.package LIKE ?
           OR i.location LIKE ?
           OR i.notes LIKE ?
        ORDER BY c.name, ct.name, i.value
        """,
        (like_term, like_term, like_term, like_term, like_term, like_term, like_term, like_term),
    ).fetchall()


def get_inventory_item(conn: sqlite3.Connection, inventory_id: int):
    row = conn.execute(
        """
        SELECT i.*, c.name AS category, ct.name AS component_type
        FROM inventory i
        JOIN component_types ct ON ct.id = i.component_type_id
        JOIN categories c ON c.id = ct.category_id
        WHERE i.id = ?
        """,
        (inventory_id,),
    ).fetchone()
    return row


def update_inventory_item(conn: sqlite3.Connection, inventory_id: int, **kwargs):
    row = get_inventory_item(conn, inventory_id)
    if not row:
        raise ValueError(f"No existe la pieza con id {inventory_id}.")

    allowed_fields = {
        "reference",
        "manufacturer",
        "value",
        "unit",
        "tolerance",
        "package",
        "quantity",
        "location",
        "notes",
    }

    updates = []
    values = []

    for key, value in kwargs.items():
        if key not in allowed_fields:
            raise ValueError(f"Campo no permitido: {key}")
        if key == "quantity" and value is not None and value < 0:
            raise ValueError("La cantidad no puede ser negativa.")
        updates.append(f"{key} = ?")
        values.append(value)

    if not updates:
        return inventory_id

    values.append(inventory_id)
    conn.execute(
        f"UPDATE inventory SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        values,
    )
    conn.commit()
    return inventory_id


def export_inventory_csv(conn: sqlite3.Connection, file_path: str, query: str = ""):
    directory = os.path.dirname(file_path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    rows = search_inventory(conn, query)
    with open(file_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            "id",
            "category",
            "component_type",
            "reference",
            "manufacturer",
            "value",
            "unit",
            "quantity",
            "package",
            "location",
            "notes",
        ])
        for row in rows:
            writer.writerow([
                row["id"],
                row["category"],
                row["component_type"],
                row["reference"],
                row["manufacturer"],
                row["value"],
                row["unit"],
                row["quantity"],
                row["package"],
                row["location"],
                row["notes"],
            ])

    return file_path


def build_parser():
    parser = argparse.ArgumentParser(description="Gestor de inventario para taller de electrónica")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init", help="Crear la base de datos con categorías por defecto")

    add_category = subparsers.add_parser("add-category", help="Añadir una categoría nueva")
    add_category.add_argument("name")
    add_category.add_argument("--parent", help="Categoría padre opcional")

    add_type = subparsers.add_parser("add-type", help="Añadir un tipo de componente dentro de una categoría")
    add_type.add_argument("category")
    add_type.add_argument("name")
    add_type.add_argument("--series", choices=["E96", "E24", "MANUAL"], default="MANUAL")
    add_type.add_argument("--description")

    add_item = subparsers.add_parser("add-item", help="Añadir piezas al inventario")
    add_item.add_argument("category")
    add_item.add_argument("type_name")
    add_item.add_argument("--value", type=float, help="Valor del componente (si no se indica, se selecciona de la serie)")
    add_item.add_argument("--quantity", type=int, default=1)
    add_item.add_argument("--reference")
    add_item.add_argument("--manufacturer")
    add_item.add_argument("--unit")
    add_item.add_argument("--tolerance")
    add_item.add_argument("--package")
    add_item.add_argument("--location")
    add_item.add_argument("--notes")

    adjust = subparsers.add_parser("adjust-stock", help="Sumar o restar stock")
    adjust.add_argument("inventory_id", type=int)
    adjust.add_argument("delta", type=int, help="Cantidad a sumar (+) o restar (-)")
    adjust.add_argument("--reason", default="Ajuste manual")

    subparsers.add_parser("list-categories", help="Listar categorías")
    subparsers.add_parser("list-types", help="Listar tipos de componentes")
    subparsers.add_parser("list-inventory", help="Listar inventario")

    values = subparsers.add_parser("list-values", help="Mostrar valores normalizados de una serie")
    values.add_argument("series", choices=["E96", "E24"])

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    conn = connect_db()

    if args.command == "init":
        init_db(conn)
        print("Base de datos creada correctamente.")
        return

    if args.command == "add-category":
        category_id = add_category(conn, args.name, args.parent)
        print(f"Categoría creada con id {category_id}.")
        return

    if args.command == "add-type":
        series = args.series if args.series != "MANUAL" else infer_series_for_category(args.category)
        type_id = add_component_type(conn, args.category, args.name, series, args.description or "")
        print(f"Tipo de componente creado con id {type_id}.")
        return

    if args.command == "add-item":
        value = args.value
        if value is None:
            series = infer_series_for_category(args.category)
            if not series:
                value = float(input("Introduce el valor manualmente: "))
            else:
                value = prompt_select_value(series)

        item_id = add_inventory_item(
            conn,
            component_type_name=args.type_name,
            category_name=args.category,
            quantity=args.quantity,
            value=value,
            reference=args.reference or "",
            manufacturer=args.manufacturer or "",
            unit=args.unit or "",
            tolerance=args.tolerance or "",
            package=args.package or "",
            location=args.location or "",
            notes=args.notes or "",
        )
        print(f"Pieza añadida con id {item_id}.")
        return

    if args.command == "adjust-stock":
        new_quantity = adjust_stock(conn, args.inventory_id, args.delta, args.reason)
        print(f"Stock actualizado. Nueva cantidad: {new_quantity}")
        return

    if args.command == "list-categories":
        list_categories(conn)
        return

    if args.command == "list-types":
        list_component_types(conn)
        return

    if args.command == "list-inventory":
        list_inventory(conn)
        return

    if args.command == "list-values":
        values = get_series_values(args.series)
        print(f"Serie {args.series}:")
        for value in values:
            print(format_value(value))
        return

    parser.print_help()


if __name__ == "__main__":
    main()
