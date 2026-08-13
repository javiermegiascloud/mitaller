import csv
import sqlite3
import tempfile
import unittest

from inventory_manager import (
    add_category,
    add_component_type,
    add_inventory_item,
    export_inventory_csv,
    get_default_component_type_name,
    init_db,
    search_inventory,
    update_inventory_item,
)


class InventoryFeaturesTest(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = f"{self.tempdir.name}/test_inventory.db"
        self.conn = sqlite3.connect(self.db_path)
        init_db(self.conn)
        add_category(self.conn, "Resistencias")
        add_component_type(self.conn, "Resistencias", "Resistor 10k", "E96")
        add_inventory_item(
            self.conn,
            component_type_name="Resistor 10k",
            category_name="Resistencias",
            quantity=25,
            value=10000.0,
            reference="R1",
            manufacturer="Vishay",
            package="0603",
            location="Caja 1",
        )

    def tearDown(self):
        self.conn.close()
        self.tempdir.cleanup()

    def test_default_component_type_names_do_not_use_normalizado(self):
        self.assertEqual(get_default_component_type_name("Resistencias"), "E96")
        self.assertEqual(get_default_component_type_name("Condensadores"), "E24")
        self.assertNotIn("Normalizado", get_default_component_type_name("Resistencias").lower())

    def test_search_inventory_returns_matching_rows(self):
        rows = search_inventory(self.conn, "R1")

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["reference"], "R1")
        self.assertEqual(rows[0]["quantity"], 25)

    def test_update_inventory_item_updates_quantity_and_reference(self):
        item = self.conn.execute("SELECT id FROM inventory LIMIT 1").fetchone()
        updated = update_inventory_item(
            self.conn,
            item["id"],
            quantity=40,
            reference="R10",
            manufacturer="Panasonic",
            package="0805",
            location="Caja 2",
            notes="Actualizado",
        )

        self.assertEqual(updated, item["id"])
        row = self.conn.execute("SELECT * FROM inventory WHERE id = ?", (item["id"],)).fetchone()
        self.assertEqual(row["quantity"], 40)
        self.assertEqual(row["reference"], "R10")
        self.assertEqual(row["manufacturer"], "Panasonic")
        self.assertEqual(row["package"], "0805")
        self.assertEqual(row["notes"], "Actualizado")

    def test_export_inventory_csv_creates_file_with_content(self):
        export_path = f"{self.tempdir.name}/inventory.csv"

        export_inventory_csv(self.conn, export_path)

        self.assertTrue(export_path)
        with open(export_path, newline="", encoding="utf-8") as csvfile:
            rows = list(csv.reader(csvfile))

        self.assertEqual(rows[0][0], "id")
        self.assertTrue(any("R1" in row for row in rows))
        self.assertTrue(any("Resistencias" in row for row in rows))


if __name__ == "__main__":
    unittest.main()
