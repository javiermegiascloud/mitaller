# Gestor de inventario para taller de electrónica

Este proyecto es una base funcional para gestionar un inventario de componentes electrónicos con una estructura extensible y valores normalizados.

## Características

- Categorías principales y subcategorías dinámicas.
- Soporte inicial para:
  - Resistencias
  - Condensadores
  - Diodos
  - Transistores
  - Circuitos integrados
  - Microcontroladores
- Más categorías principales se pueden añadir desde la propia aplicación.
- Resistencias con serie E96.
- Condensadores con serie E24.
- Selección directa de valores al añadir piezas al stock.
- Control de entradas y salidas del inventario.

## Requisitos

- Python 3.10 o superior

## Uso rápido

### Interfaz gráfica

Desde la carpeta del proyecto:

   "C:\Users\Pc Estudio\AppData\Local\Programs\Python\Python312\python.exe" inventory_gui.py

La aplicación incluye:
- pestaña de inventario para consultar el stock
- formulario de entrada de piezas
- formulario de salida de piezas
- creación de categorías y tipos de componentes

### Línea de comandos

1. Inicializa la base de datos:

   python inventory_manager.py init

2. Añade una categoría nueva:

   python inventory_manager.py add-category "Componentes de prueba"

3. Añade un tipo de componente:

   python inventory_manager.py add-type "Resistencias" "Resistor de precisión" --series E96

4. Añade piezas al inventario:

   python inventory_manager.py add-item "Resistencias" "Resistor de precisión" --quantity 100 --reference "MF" --manufacturer "Vishay" --package "0603" --location "Caja 1"

   Si no se pasa --value, se mostrará una lista de valores normalizados para elegir.

5. Resta material del stock:

   python inventory_manager.py adjust-stock 1 -10 --reason "Uso en montaje"

6. Consulta el inventario:

   python inventory_manager.py list-inventory

## Estructura de datos

La base de datos usa SQLite y tiene estas tablas:

- categories
- component_types
- inventory
- stock_movements

Esto permite extender fácilmente nuevas categorías y tipos de componentes sin rehacer la estructura base.

## Siguiente paso recomendado

La interfaz gráfica ya está disponible con Tkinter y queda preparada para ampliar funcionalidad, por ejemplo con:
- búsqueda por categoría o valor
- edición de piezas existentes
- exportación a CSV
- historial de movimientos detallado
- versión web con Flask
