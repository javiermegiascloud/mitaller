import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from inventory_manager import (
    DB_PATH,
    connect_db,
    init_db,
    add_category,
    add_component_type,
    add_inventory_item,
    adjust_stock,
    export_inventory_csv,
    get_default_component_type_name,
    get_inventory_item,
    get_series_values,
    infer_series_for_category,
    search_inventory,
    update_inventory_item,
)


class InventoryGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Inventario de taller de electrónica")
        self.root.geometry("1180x760")
        self.root.minsize(1000, 620)

        self.conn = connect_db(DB_PATH)
        init_db(self.conn)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        self.inventory_tab = ttk.Frame(self.notebook)
        self.entry_tab = ttk.Frame(self.notebook)
        self.exit_tab = ttk.Frame(self.notebook)
        self.config_tab = ttk.Frame(self.notebook)

        self.notebook.add(self.inventory_tab, text="Inventario")
        self.notebook.add(self.entry_tab, text="Entrada")
        self.notebook.add(self.exit_tab, text="Salida")
        self.notebook.add(self.config_tab, text="Configuración")

        self._build_inventory_tab()
        self._build_entry_tab()
        self._build_exit_tab()
        self._build_config_tab()

        self.refresh_categories()
        self.refresh_inventory_table()

    def _build_inventory_tab(self):
        top = ttk.Frame(self.inventory_tab, padding=10)
        top.pack(fill=tk.X)

        ttk.Button(top, text="Actualizar stock", command=self.refresh_inventory_table).pack(side=tk.LEFT)
        ttk.Button(top, text="Recargar categorías", command=self.refresh_categories).pack(side=tk.LEFT, padx=(10, 0))

        ttk.Label(top, text="Buscar:", padding=(20, 0, 6, 0)).pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.search_var, width=28).pack(side=tk.LEFT)
        ttk.Button(top, text="Buscar", command=self.search_inventory_gui).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(top, text="Editar pieza", command=self.edit_selected_item).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(top, text="Exportar CSV", command=self.export_inventory_csv).pack(side=tk.LEFT, padx=(10, 0))

        cols = ("ID", "Categoría", "Tipo", "Valor", "Unidad", "Cantidad", "Ubicación")
        self.inventory_tree = ttk.Treeview(self.inventory_tab, columns=cols, show="headings")
        for col in cols:
            self.inventory_tree.heading(col, text=col)
            self.inventory_tree.column(col, anchor=tk.CENTER, width=140)

        self.inventory_tree.column("ID", width=50)
        self.inventory_tree.column("Categoría", width=140)
        self.inventory_tree.column("Tipo", width=180)
        self.inventory_tree.column("Valor", width=100)
        self.inventory_tree.column("Unidad", width=90)
        self.inventory_tree.column("Cantidad", width=90)
        self.inventory_tree.column("Ubicación", width=140)

        yscroll = ttk.Scrollbar(self.inventory_tab, orient=tk.VERTICAL, command=self.inventory_tree.yview)
        xscroll = ttk.Scrollbar(self.inventory_tab, orient=tk.HORIZONTAL, command=self.inventory_tree.xview)
        self.inventory_tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)

        self.inventory_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        yscroll.pack(fill=tk.Y, side=tk.RIGHT)
        xscroll.pack(fill=tk.X, side=tk.BOTTOM)

    def _build_entry_tab(self):
        form = ttk.Frame(self.entry_tab, padding=16)
        form.pack(fill=tk.BOTH, expand=True)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Categoría:", width=18).pack(side=tk.LEFT)
        self.entry_category_var = tk.StringVar()
        self.entry_category = ttk.Combobox(row, textvariable=self.entry_category_var, state="readonly", width=30)
        self.entry_category.pack(side=tk.LEFT)
        self.entry_category.bind("<<ComboboxSelected>>", self.on_entry_category_change)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Tipo:", width=18).pack(side=tk.LEFT)
        self.entry_type_var = tk.StringVar()
        self.entry_type = ttk.Combobox(row, textvariable=self.entry_type_var, state="readonly", width=30)
        self.entry_type.pack(side=tk.LEFT)
        self.entry_type.bind("<<ComboboxSelected>>", self.on_entry_type_change)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Valor:", width=18).pack(side=tk.LEFT)
        self.entry_value_var = tk.StringVar()
        self.entry_value = ttk.Combobox(row, textvariable=self.entry_value_var, state="readonly", width=30)
        self.entry_value.pack(side=tk.LEFT)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Unidad:", width=18).pack(side=tk.LEFT)
        self.entry_unit_var = tk.StringVar()
        self.entry_unit_frame = ttk.Frame(row)
        self.entry_unit_frame.pack(side=tk.LEFT)

        self.entry_unit_r_buttons = {}
        for label, value in [("R", "R"), ("K", "K"), ("M", "M")]:
            rb = ttk.Radiobutton(self.entry_unit_frame, text=label, value=value, variable=self.entry_unit_var)
            rb.pack(side=tk.LEFT, padx=(0, 8))
            self.entry_unit_r_buttons[value] = rb

        self.entry_cap_unit_r_buttons = {}
        for label, value in [("uF", "uF"), ("nF", "nF"), ("pF", "pF")]:
            rb = ttk.Radiobutton(self.entry_unit_frame, text=label, value=value, variable=self.entry_unit_var)
            rb.pack(side=tk.LEFT, padx=(0, 8))
            self.entry_cap_unit_r_buttons[value] = rb

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Cantidad:", width=18).pack(side=tk.LEFT)
        self.entry_quantity_var = tk.StringVar(value="1")
        ttk.Entry(row, textvariable=self.entry_quantity_var, width=16).pack(side=tk.LEFT)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Referencia:", width=18).pack(side=tk.LEFT)
        self.entry_reference_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.entry_reference_var, width=30).pack(side=tk.LEFT)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Fabricante:", width=18).pack(side=tk.LEFT)
        self.entry_manufacturer_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.entry_manufacturer_var, width=30).pack(side=tk.LEFT)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Paquete:", width=18).pack(side=tk.LEFT)
        self.entry_package_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.entry_package_var, width=30).pack(side=tk.LEFT)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Ubicación:", width=18).pack(side=tk.LEFT)
        self.entry_location_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.entry_location_var, width=30).pack(side=tk.LEFT)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Notas:", width=18).pack(side=tk.LEFT)
        self.entry_notes_var = tk.StringVar()
        ttk.Entry(row, textvariable=self.entry_notes_var, width=40).pack(side=tk.LEFT)

        actions = ttk.Frame(form)
        actions.pack(fill=tk.X, pady=16)
        ttk.Button(actions, text="Guardar entrada al stock", command=self.add_stock).pack(side=tk.LEFT)

    def _build_exit_tab(self):
        form = ttk.Frame(self.exit_tab, padding=16)
        form.pack(fill=tk.BOTH, expand=True)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Categoría:", width=18).pack(side=tk.LEFT)
        self.exit_category_var = tk.StringVar()
        self.exit_category_combo = ttk.Combobox(row, textvariable=self.exit_category_var, state="readonly", width=30)
        self.exit_category_combo.pack(side=tk.LEFT)
        self.exit_category_combo.bind("<<ComboboxSelected>>", self.on_exit_category_change)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Tipo:", width=18).pack(side=tk.LEFT)
        self.exit_type_var = tk.StringVar()
        self.exit_type_combo = ttk.Combobox(row, textvariable=self.exit_type_var, state="readonly", width=30)
        self.exit_type_combo.pack(side=tk.LEFT)
        self.exit_type_combo.bind("<<ComboboxSelected>>", self.on_exit_type_change)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Valor:", width=18).pack(side=tk.LEFT)
        self.exit_value_var = tk.StringVar()
        self.exit_value_combo = ttk.Combobox(row, textvariable=self.exit_value_var, state="readonly", width=30)
        self.exit_value_combo.pack(side=tk.LEFT)
        self.exit_value_combo.bind("<<ComboboxSelected>>", self.on_exit_value_change)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Unidad:", width=18).pack(side=tk.LEFT)
        self.exit_unit_var = tk.StringVar()
        self.exit_unit_frame = ttk.Frame(row)
        self.exit_unit_frame.pack(side=tk.LEFT)

        self.exit_unit_r_buttons = {}
        for label, value in [("R", "R"), ("K", "K"), ("M", "M")]:
            rb = ttk.Radiobutton(self.exit_unit_frame, text=label, value=value, variable=self.exit_unit_var)
            rb.pack(side=tk.LEFT, padx=(0, 8))
            self.exit_unit_r_buttons[value] = rb

        self.exit_cap_unit_r_buttons = {}
        for label, value in [("uF", "uF"), ("nF", "nF"), ("pF", "pF")]:
            rb = ttk.Radiobutton(self.exit_unit_frame, text=label, value=value, variable=self.exit_unit_var)
            rb.pack(side=tk.LEFT, padx=(0, 8))
            self.exit_cap_unit_r_buttons[value] = rb

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Cantidad a retirar:", width=18).pack(side=tk.LEFT)
        self.exit_quantity_var = tk.StringVar(value="1")
        ttk.Entry(row, textvariable=self.exit_quantity_var, width=16).pack(side=tk.LEFT)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Stock disponible:", width=18).pack(side=tk.LEFT)
        self.exit_available_var = tk.StringVar(value="0")
        ttk.Label(row, textvariable=self.exit_available_var, width=18, foreground="darkgreen").pack(side=tk.LEFT)

        row = ttk.Frame(form)
        row.pack(fill=tk.X, pady=6)
        ttk.Label(row, text="Motivo:", width=18).pack(side=tk.LEFT)
        self.exit_reason_var = tk.StringVar(value="Uso en montaje")
        ttk.Entry(row, textvariable=self.exit_reason_var, width=40).pack(side=tk.LEFT)

        actions = ttk.Frame(form)
        actions.pack(fill=tk.X, pady=16)
        ttk.Button(actions, text="Registrar salida", command=self.remove_stock).pack(side=tk.LEFT)

    def _build_config_tab(self):
        form = ttk.Frame(self.config_tab, padding=16)
        form.pack(fill=tk.BOTH, expand=True)

        section = ttk.LabelFrame(form, text="Crear categoría")
        section.pack(fill=tk.X, pady=8)
        inner = ttk.Frame(section, padding=10)
        inner.pack(fill=tk.X)

        ttk.Label(inner, text="Nombre:", width=18).pack(side=tk.LEFT)
        self.new_category_var = tk.StringVar()
        ttk.Entry(inner, textvariable=self.new_category_var, width=30).pack(side=tk.LEFT)

        ttk.Label(inner, text="Padre:", width=12).pack(side=tk.LEFT, padx=(20, 0))
        self.parent_category_var = tk.StringVar(value="(sin padre)")
        self.parent_category_combo = ttk.Combobox(inner, textvariable=self.parent_category_var, state="readonly", width=28)
        self.parent_category_combo.pack(side=tk.LEFT)

        ttk.Label(inner, text="(deja 'sin padre' para crear una categoría principal)", foreground="gray").pack(side=tk.LEFT, padx=(12, 0))
        ttk.Button(inner, text="Añadir categoría", command=self.add_new_category).pack(side=tk.LEFT, padx=(18, 0))

        section = ttk.LabelFrame(form, text="Crear tipo de componente")
        section.pack(fill=tk.X, pady=8)
        inner = ttk.Frame(section, padding=10)
        inner.pack(fill=tk.X)

        ttk.Label(inner, text="Categoría:", width=18).pack(side=tk.LEFT)
        self.type_category_var = tk.StringVar()
        self.type_category_combo = ttk.Combobox(inner, textvariable=self.type_category_var, state="readonly", width=28)
        self.type_category_combo.pack(side=tk.LEFT)

        ttk.Label(inner, text="Nombre:", width=12).pack(side=tk.LEFT, padx=(20, 0))
        self.type_name_var = tk.StringVar()
        ttk.Entry(inner, textvariable=self.type_name_var, width=24).pack(side=tk.LEFT)

        ttk.Label(inner, text="Serie:", width=12).pack(side=tk.LEFT, padx=(20, 0))
        self.type_series_var = tk.StringVar(value="E96")
        ttk.Combobox(inner, textvariable=self.type_series_var, state="readonly", values=["E96", "E24", "MANUAL"], width=12).pack(side=tk.LEFT)

        ttk.Button(inner, text="Añadir tipo", command=self.add_new_type).pack(side=tk.LEFT, padx=(18, 0))

    def refresh_categories(self):
        categories = self._fetch_categories()
        parent_values = ["(sin padre)"] + categories
        self.entry_category["values"] = categories
        self.parent_category_combo["values"] = parent_values
        self.type_category_combo["values"] = categories

        if categories:
            current = self.entry_category_var.get()
            if not current or current not in categories:
                self.entry_category_var.set(categories[0])
                self.on_entry_category_change()

            parent_current = self.parent_category_var.get()
            if not parent_current or parent_current not in parent_values:
                self.parent_category_var.set("(sin padre)")

            type_current = self.type_category_var.get()
            if not type_current or type_current not in categories:
                self.type_category_var.set(categories[0])

        else:
            self.entry_category_var.set("")
            self.parent_category_var.set("(sin padre)")
            self.type_category_var.set("")

        self.refresh_inventory_table()

    def on_entry_category_change(self, event=None):
        category_name = self.entry_category_var.get()
        self._ensure_default_type_for_category(category_name)
        self._set_entry_unit_mode(category_name)
        types = self._fetch_component_types(category_name)
        self.entry_type["values"] = types
        if types:
            self.entry_type_var.set(types[0])
            self.populate_value_options()
        else:
            self.entry_type_var.set("")
            self.entry_value["values"] = []
            self.entry_value_var.set("")

    def on_entry_type_change(self, event=None):
        self.populate_value_options()

    def _ensure_default_type_for_category(self, category_name):
        category_name = (category_name or "").strip()
        if not category_name:
            return

        if self._fetch_component_types(category_name):
            return

        default_type_name = get_default_component_type_name(category_name)
        if not default_type_name:
            return

        try:
            add_component_type(self.conn, category_name, default_type_name, default_type_name, "Tipo generado automáticamente")
        except Exception:
            pass

    def _set_entry_unit_mode(self, category_name):
        cat = (category_name or "").lower()
        all_radiobuttons = list(self.entry_unit_r_buttons.values()) + list(self.entry_cap_unit_r_buttons.values())
        for rb in all_radiobuttons:
            rb.pack_forget()

        if "resist" in cat:
            default = "R"
            for value in ["R", "K", "M"]:
                self.entry_unit_r_buttons[value].pack(side=tk.LEFT, padx=(0, 8))
            self.entry_unit_var.set(default)
        elif "condens" in cat:
            default = "uF"
            for value in ["uF", "nF", "pF"]:
                self.entry_cap_unit_r_buttons[value].pack(side=tk.LEFT, padx=(0, 8))
            self.entry_unit_var.set(default)
        else:
            self.entry_unit_var.set("")

    def populate_value_options(self):
        category_name = self.entry_category_var.get()
        type_name = self.entry_type_var.get()
        if not category_name or not type_name:
            self.entry_value["values"] = []
            self.entry_value_var.set("")
            return

        series = self._get_type_series(category_name, type_name)
        values = get_series_values(series) if series else []
        if not values:
            series = infer_series_for_category(category_name)
            values = get_series_values(series) if series else []

        if values:
            formatted = [str(v) for v in values]
            self.entry_value["values"] = formatted
            if self.entry_value_var.get() not in formatted:
                self.entry_value_var.set(formatted[0])
        else:
            self.entry_value["values"] = []
            self.entry_value_var.set("")

    def _fetch_categories(self):
        rows = self.conn.execute("SELECT name FROM categories ORDER BY name").fetchall()
        return [row["name"] for row in rows]

    def _fetch_component_types(self, category_name):
        if not category_name:
            return []
        category_id = self.conn.execute("SELECT id FROM categories WHERE name = ?", (category_name,)).fetchone()
        if not category_id:
            return []
        rows = self.conn.execute(
            "SELECT name FROM component_types WHERE category_id = ? ORDER BY name",
            (category_id["id"],),
        ).fetchall()
        return [row["name"] for row in rows]

    def _get_type_series(self, category_name, type_name):
        category_id = self.conn.execute("SELECT id FROM categories WHERE name = ?", (category_name,)).fetchone()
        if not category_id:
            return ""
        row = self.conn.execute(
            "SELECT value_series FROM component_types WHERE category_id = ? AND name = ?",
            (category_id["id"], type_name),
        ).fetchone()
        if row:
            return row["value_series"]
        return infer_series_for_category(category_name)

    def add_new_category(self):
        name = self.new_category_var.get().strip()
        if not name:
            messagebox.showwarning("Entrada incompleta", "Escribe un nombre para la categoría.")
            return

        parent = self.parent_category_var.get().strip()
        if parent == "(sin padre)":
            parent = None
        try:
            add_category(self.conn, name, parent)
            self.new_category_var.set("")
            self.parent_category_var.set("(sin padre)")
            self.refresh_categories()
            if parent is None:
                messagebox.showinfo("Categoría raíz creada", f"La categoría '{name}' ha sido creada como categoría principal.")
            else:
                messagebox.showinfo("Categoría creada", f"La categoría '{name}' ha sido creada bajo '{parent}'.")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def add_new_type(self):
        category = self.type_category_var.get().strip()
        name = self.type_name_var.get().strip()
        series = self.type_series_var.get().strip()
        if not category or not name:
            messagebox.showwarning("Entrada incompleta", "Selecciona una categoría y escribe un nombre para el tipo.")
            return

        try:
            add_component_type(self.conn, category, name, series, "")
            self.type_name_var.set("")
            self.refresh_categories()
            self.on_entry_category_change()
            messagebox.showinfo("Tipo creado", f"El tipo '{name}' ha sido creado en '{category}'.")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def add_stock(self):
        category = self.entry_category_var.get().strip()
        type_name = self.entry_type_var.get().strip()
        value_text = self.entry_value_var.get().strip()
        quantity_text = self.entry_quantity_var.get().strip()
        selected_unit = self.entry_unit_var.get().strip()

        if not category or not type_name or not value_text or not quantity_text:
            messagebox.showwarning("Faltan datos", "Debes completar categoría, tipo, valor y cantidad.")
            return

        try:
            quantity = int(quantity_text)
            if quantity <= 0:
                raise ValueError("La cantidad debe ser mayor que cero.")
            value = float(value_text)
        except ValueError:
            messagebox.showwarning("Valor inválido", "La cantidad y el valor deben ser numéricos.")
            return

        if "resist" in category.lower():
            if not selected_unit:
                messagebox.showwarning("Falta la unidad", "Selecciona R, K o M para la resistencia.")
                return
            multiplier = {"R": 1, "K": 1000, "M": 1000000}
            unit_label = {"R": "Ω", "K": "kΩ", "M": "MΩ"}[selected_unit]
            value = value * multiplier[selected_unit]
        elif "condens" in category.lower():
            if not selected_unit:
                messagebox.showwarning("Falta la unidad", "Selecciona uF, nF o pF para el condensador.")
                return
            multiplier = {"uF": 1e-6, "nF": 1e-9, "pF": 1e-12}
            unit_label = {"uF": "uF", "nF": "nF", "pF": "pF"}[selected_unit]
            value = value * multiplier[selected_unit]
        else:
            unit_label = ""

        try:
            item_id = add_inventory_item(
                self.conn,
                component_type_name=type_name,
                category_name=category,
                quantity=quantity,
                value=value,
                reference=self.entry_reference_var.get().strip(),
                manufacturer=self.entry_manufacturer_var.get().strip(),
                unit=unit_label,
                tolerance="",
                package=self.entry_package_var.get().strip(),
                location=self.entry_location_var.get().strip(),
                notes=self.entry_notes_var.get().strip(),
            )
            self.refresh_inventory_table()
            self._reset_entry_form()
            messagebox.showinfo("Entrada registrada", f"Se añadió la pieza con id {item_id}.")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def remove_stock(self):
        category = self.exit_category_var.get().strip()
        type_name = self.exit_type_var.get().strip()
        value_text = self.exit_value_var.get().strip()
        selected_unit = self.exit_unit_var.get().strip()
        if not category or not type_name or not value_text:
            messagebox.showwarning("Sin selección", "Elige categoría, tipo y valor antes de retirar material.")
            return

        if "resist" in category.lower() and not selected_unit:
            messagebox.showwarning("Falta unidad", "Selecciona R, K o M antes de retirar la resistencia.")
            return
        if "condens" in category.lower() and not selected_unit:
            messagebox.showwarning("Falta unidad", "Selecciona uF, nF o pF antes de retirar el condensador.")
            return

        try:
            quantity = int(self.exit_quantity_var.get())
            if quantity <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Cantidad inválida", "La cantidad a retirar debe ser un número entero positivo.")
            return

        try:
            base_value = float(value_text)
            if "resist" in category.lower():
                multiplier = {"R": 1, "K": 1000, "M": 1000000}
                value = base_value * multiplier[selected_unit]
            elif "condens" in category.lower():
                multiplier = {"uF": 1e-6, "nF": 1e-9, "pF": 1e-12}
                value = base_value * multiplier[selected_unit]
            else:
                value = base_value

            rows = self.conn.execute(
                """
                SELECT i.id, i.quantity, i.location
                FROM inventory i
                JOIN component_types ct ON ct.id = i.component_type_id
                JOIN categories c ON c.id = ct.category_id
                WHERE c.name = ? AND ct.name = ? AND i.value = ?
                ORDER BY i.id
                """,
                (category, type_name, value),
            ).fetchall()

            if not rows:
                raise ValueError("No existe stock para ese valor en la categoría y tipo seleccionados.")

            total = sum(row["quantity"] for row in rows)
            if total < quantity:
                raise ValueError(f"No hay suficiente stock disponible. Disponibles: {total} unidades.")

            remaining = quantity
            for row in rows:
                if remaining <= 0:
                    break
                take = min(row["quantity"], remaining)
                adjust_stock(self.conn, row["id"], -take, self.exit_reason_var.get().strip() or "Salida del inventario")
                remaining -= take

            self.refresh_inventory_table(self.search_var.get().strip())
            self.refresh_exit_options()
            self.exit_quantity_var.set("1")
            self.exit_reason_var.set("Uso en montaje")
            messagebox.showinfo("Salida registrada", f"Se retiraron {quantity} unidades de {category} / {type_name} / {value_text} ({selected_unit or 'base'}).")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def on_exit_category_change(self, event=None):
        category_name = self.exit_category_var.get().strip()
        self._ensure_default_type_for_category(category_name)
        self._set_exit_unit_mode(category_name)
        types = self._fetch_component_types(category_name)
        self.exit_type_combo["values"] = types
        if types:
            self.exit_type_var.set(types[0])
            self.on_exit_type_change()
        else:
            self.exit_type_var.set("")
            self.exit_value_combo["values"] = []
            self.exit_value_var.set("")
            self.exit_available_var.set("0")

    def _set_exit_unit_mode(self, category_name):
        cat = (category_name or "").lower()
        all_radiobuttons = list(self.exit_unit_r_buttons.values()) + list(self.exit_cap_unit_r_buttons.values())
        for rb in all_radiobuttons:
            rb.pack_forget()

        if "resist" in cat:
            for value in ["R", "K", "M"]:
                self.exit_unit_r_buttons[value].pack(side=tk.LEFT, padx=(0, 8))
            self.exit_unit_var.set("R")
        elif "condens" in cat:
            for value in ["uF", "nF", "pF"]:
                self.exit_cap_unit_r_buttons[value].pack(side=tk.LEFT, padx=(0, 8))
            self.exit_unit_var.set("uF")
        else:
            self.exit_unit_var.set("")

    def on_exit_type_change(self, event=None):
        category_name = self.exit_category_var.get().strip()
        type_name = self.exit_type_var.get().strip()
        if not category_name or not type_name:
            self.exit_value_combo["values"] = []
            self.exit_value_var.set("")
            self.exit_available_var.set("0")
            return

        rows = self.conn.execute(
            """
            SELECT DISTINCT i.value, SUM(i.quantity) AS total
            FROM inventory i
            JOIN component_types ct ON ct.id = i.component_type_id
            JOIN categories c ON c.id = ct.category_id
            WHERE c.name = ? AND ct.name = ?
            GROUP BY i.value
            ORDER BY i.value
            """,
            (category_name, type_name),
        ).fetchall()

        values = [str(row["value"]) for row in rows]
        self.exit_value_combo["values"] = values
        if values:
            self.exit_value_var.set(values[0])
            self.on_exit_value_change()
        else:
            self.exit_value_var.set("")
            self.exit_available_var.set("0")

    def on_exit_value_change(self, event=None):
        category_name = self.exit_category_var.get().strip()
        type_name = self.exit_type_var.get().strip()
        value_text = self.exit_value_var.get().strip()
        selected_unit = self.exit_unit_var.get().strip()
        if not category_name or not type_name or not value_text:
            self.exit_available_var.set("0")
            return

        try:
            base_value = float(value_text)
            if "resist" in category_name.lower():
                multiplier = {"R": 1, "K": 1000, "M": 1000000}
                value = base_value * multiplier.get(selected_unit, 1)
            elif "condens" in category_name.lower():
                multiplier = {"uF": 1e-6, "nF": 1e-9, "pF": 1e-12}
                value = base_value * multiplier.get(selected_unit, 1)
            else:
                value = base_value

            row = self.conn.execute(
                """
                SELECT COALESCE(SUM(i.quantity), 0) AS total
                FROM inventory i
                JOIN component_types ct ON ct.id = i.component_type_id
                JOIN categories c ON c.id = ct.category_id
                WHERE c.name = ? AND ct.name = ? AND i.value = ?
                """,
                (category_name, type_name, value),
            ).fetchone()
            self.exit_available_var.set(str(row["total"]) if row else "0")
        except ValueError:
            self.exit_available_var.set("0")

    def refresh_exit_options(self):
        categories = self._fetch_categories()
        self.exit_category_combo["values"] = categories
        if categories:
            if not self.exit_category_var.get() or self.exit_category_var.get() not in categories:
                self.exit_category_var.set(categories[0])
            self.on_exit_category_change()
        else:
            self.exit_category_var.set("")
            self.exit_type_var.set("")
            self.exit_value_var.set("")
            self.exit_available_var.set("0")

    def _reset_entry_form(self):
        self.entry_reference_var.set("")
        self.entry_manufacturer_var.set("")
        self.entry_package_var.set("")
        self.entry_location_var.set("")
        self.entry_notes_var.set("")
        self.entry_quantity_var.set("1")

    def search_inventory_gui(self):
        query = self.search_var.get().strip()
        self.refresh_inventory_table(query=query)

    def export_inventory_csv(self):
        query = self.search_var.get().strip()
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv"), ("Todos los archivos", "*.*")],
            title="Guardar inventario como CSV",
        )
        if not file_path:
            return

        try:
            export_inventory_csv(self.conn, file_path, query)
            messagebox.showinfo("Exportación OK", f"Inventario exportado a: {file_path}")
        except Exception as exc:
            messagebox.showerror("Error de exportación", str(exc))

    def edit_selected_item(self):
        selected = self.inventory_tree.selection()
        if not selected:
            messagebox.showwarning("Sin selección", "Selecciona una pieza del inventario para editarla.")
            return

        item_id = int(self.inventory_tree.item(selected[0], "values")[0])
        item = get_inventory_item(self.conn, item_id)
        if not item:
            messagebox.showerror("Error", "La pieza seleccionada ya no existe.")
            return

        dialog = tk.Toplevel(self.root)
        dialog.title(f"Editar pieza #{item_id}")
        dialog.geometry("520x420")
        dialog.grab_set()

        fields = {
            "reference": tk.StringVar(value=item["reference"] or ""),
            "manufacturer": tk.StringVar(value=item["manufacturer"] or ""),
            "value": tk.StringVar(value=str(item["value"])),
            "quantity": tk.StringVar(value=str(item["quantity"])),
            "unit": tk.StringVar(value=item["unit"] or ""),
            "package": tk.StringVar(value=item["package"] or ""),
            "location": tk.StringVar(value=item["location"] or ""),
            "notes": tk.StringVar(value=item["notes"] or ""),
        }

        labels = [
            ("Referencia", "reference"),
            ("Fabricante", "manufacturer"),
            ("Valor", "value"),
            ("Cantidad", "quantity"),
            ("Unidad", "unit"),
            ("Paquete", "package"),
            ("Ubicación", "location"),
            ("Notas", "notes"),
        ]

        for index, (label_text, key) in enumerate(labels):
            row = ttk.Frame(dialog, padding=(12, 6))
            row.pack(fill=tk.X)
            ttk.Label(row, text=f"{label_text}:", width=14).pack(side=tk.LEFT)
            ttk.Entry(row, textvariable=fields[key], width=32).pack(side=tk.LEFT)

        def save_edit():
            try:
                updates = {
                    "reference": fields["reference"].get().strip(),
                    "manufacturer": fields["manufacturer"].get().strip(),
                    "value": float(fields["value"].get()),
                    "quantity": int(fields["quantity"].get()),
                    "unit": fields["unit"].get().strip(),
                    "package": fields["package"].get().strip(),
                    "location": fields["location"].get().strip(),
                    "notes": fields["notes"].get().strip(),
                }
                if updates["quantity"] < 0:
                    raise ValueError("La cantidad no puede ser negativa.")
                update_inventory_item(self.conn, item_id, **updates)
                self.refresh_inventory_table(self.search_var.get().strip())
                dialog.destroy()
                messagebox.showinfo("Actualizado", f"La pieza #{item_id} se ha actualizado correctamente.")
            except ValueError as exc:
                messagebox.showerror("Error de edición", str(exc))

        actions = ttk.Frame(dialog, padding=(12, 10))
        actions.pack(fill=tk.X)
        ttk.Button(actions, text="Guardar cambios", command=save_edit).pack(side=tk.RIGHT)

    def refresh_inventory_table(self, query=""):
        if query == "":
            query = self.search_var.get().strip() if hasattr(self, "search_var") else ""
        rows = search_inventory(self.conn, query)

        for item in self.inventory_tree.get_children():
            self.inventory_tree.delete(item)

        for row in rows:
            self.inventory_tree.insert(
                "",
                tk.END,
                values=(
                    row["id"],
                    row["category"],
                    row["component_type"],
                    row["value"],
                    row["unit"],
                    row["quantity"],
                    row["location"],
                ),
            )

        self.refresh_exit_options()


def main():
    root = tk.Tk()
    app = InventoryGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
