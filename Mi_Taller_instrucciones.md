# Instrucciones para "Mi Taller"

Resumen rápido
- Proyecto: gestor de inventario para taller de electrónica (interfaz Tkinter + CLI).
- Archivos principales: `inventory_gui.py`, `inventory_manager.py`, `test_inventory_features.py`.

Requisitos
- Python 3.10 o superior
- Módulos estándar: `tkinter`, `sqlite3`, `argparse` (no hay dependencias externas obligatorias)

Ejecutar en desarrollo
1. Abrir la carpeta del proyecto en VS Code o terminal.
2. Crear/activar virtualenv (recomendado):

```bash
python3 -m venv .venv
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate
```

3. Ejecutar la GUI:

```bash
python inventory_gui.py
```

4. Usar la CLI (ejemplos):

```bash
# Inicializar la base de datos
python inventory_manager.py init

# Añadir categoría
python inventory_manager.py add-category "Componentes de prueba"

# Añadir tipo de componente
python inventory_manager.py add-type "Resistencias" "Resistor precisión" --series E96

# Añadir piezas
python inventory_manager.py add-item "Resistencias" "Resistor precisión" --quantity 100 --reference "R100" --manufacturer "Vishay" --package "0603" --location "Caja 1"

# Listar inventario
python inventory_manager.py list-inventory
```

Estructura de la base de datos
- `categories`: categorías y subcategorías
- `component_types`: tipos dentro de categorías (serie de valores)
- `inventory`: piezas físicas con `quantity`, `value`, `location`, etc.
- `stock_movements`: historial de entradas/salidas

Empaquetado para Windows (local)
- Instalar PyInstaller:

```bash
python -m pip install --upgrade pip
python -m pip install pyinstaller
pyinstaller --noconfirm --windowed --name "Mi Taller" inventory_gui.py
```
- El ejecutable quedará en `dist/Mi Taller.exe`.

Empaquetado para macOS (en Mac)
- Requisitos: macOS con Xcode Command Line Tools.
- Usar PyInstaller o py2app y crear DMG:

Con PyInstaller:
```bash
python3 -m pip install pyinstaller
pyinstaller --windowed --name "Mi Taller" inventory_gui.py
# entonces en macOS crear DMG
hdiutil create -volname "Mi Taller" -srcfolder dist/Mi\ Taller -ov -format UDZO MiTaller.dmg
```

Con py2app (alternativa):
```bash
python3 -m pip install py2app
# crear setup.py minimal y ejecutar:
python3 setup.py py2app
```

Firma y notarización
- Para publicar en macOS de forma limpia necesitas una cuenta Apple Developer para `codesign` y `notarytool`. Estas herramientas sólo funcionan en macOS.

Automatización (opcional)
- Puedes usar GitHub Actions con un runner `macos-latest` para compilar y generar el DMG. En el README dejo un ejemplo básico de pasos a incluir en el workflow.

Ejecutar tests
- Ejecuta las pruebas unitarias con:

```bash
python -m pip install -r requirements.txt  # si añades dependencias
python -m unittest discover -v
```

Buenas prácticas
- Añade `.gitignore` para excluir `dist/`, `build/`, `__pycache__/`, `*.pyc`, y `inventory.db` si no quieres subirla.
- Usa un entorno virtual y guarda un `requirements.txt` si incluyes dependencias externas.

Contacto
- Si quieres que añada un `workflow` de GitHub Actions para compilar en macOS, dímelo y lo genero listo para usar.
