import csv
import json
import os
import shutil
import sqlite3
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk, colorchooser
from datetime import datetime

DB_NAME = "activos.db"


class AssetApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Inventario")
        self.root.geometry("1920x920")
        self.root.minsize(1200, 700)

        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.app_dir = os.path.join(os.environ["LOCALAPPDATA"], "MiInventario")
        os.makedirs(self.app_dir, exist_ok=True)
        self.config_file = os.path.join(self.app_dir, "config.json")
        self.db_path = os.path.join(self.app_dir, DB_NAME)
        self.is_dark_mode = False
        self._apply_combobox_dropdown_theme()

        self._set_window_icon()

        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row

        self.base_fields = [
            ("asset_id", "ID Activo"),
            ("nombre", "Nombre"),
            ("categoria", "Categoría"),
            ("descripcion", "Descripción"),
            ("ubicacion", "Ubicación"),
            ("estado", "Estado"),
            ("responsable", "Responsable"),
            ("fecha_alta", "Fecha Alta"),
        ]
        self.dynamic_fields = []
        self.form_entries = {}
        self.tree_columns = []
        self.selected_record_id = None

        self.state_colors = {
            "BUEN ESTADO": "#d1fae5",
            "MAL ESTADO": "#fee2e2",
            "EN REVISIÓN": "#fef3c7",
            "MANTENIMIENTO": "#dbeafe",
        }

        self.state_icons = {
            "BUEN ESTADO": "🟢",
            "MAL ESTADO": "🔴",
            "EN REVISIÓN": "🟡",
            "MANTENIMIENTO": "🔵",
        }

        self._init_db()
        self._create_backup()
        self._load_dynamic_fields()
        self.load_config()
        self._build_palette()
        self._build_style()
        self._build_ui()
        self._refresh_categories()
        self._build_form()
        self._refresh_table()

    def _set_window_icon(self):
        ico_path = os.path.join(self.base_dir, "icono.ico")
        png_path = os.path.join(self.base_dir, "icono.png")
        try:
            if os.path.exists(ico_path):
                self.root.iconbitmap(ico_path)
                return
        except Exception:
            pass

        try:
            if os.path.exists(png_path):
                self.icon_image = tk.PhotoImage(file=png_path)
                self.root.iconphoto(True, self.icon_image)
        except Exception:
            pass

    def _init_db(self):
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS custom_fields (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                etiqueta TEXT NOT NULL,
                orden INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id TEXT NOT NULL UNIQUE,
                nombre TEXT NOT NULL,
                categoria TEXT,
                descripcion TEXT,
                ubicacion TEXT,
                estado TEXT,
                responsable TEXT,
                fecha_alta TEXT,
                extra_data TEXT DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

        cur.execute("SELECT COUNT(*) AS total FROM categories")
        total = cur.fetchone()["total"]
        if total == 0:
            for cat in ["Computo", "Mobiliario", "Vehículos", "Herramientas", "Otros"]:
                cur.execute("INSERT INTO categories (nombre) VALUES (?)", (cat,))
            self.conn.commit()

    def _create_backup(self):
        if not os.path.exists(self.db_path):
            return
        backup_dir = os.path.join(self.app_dir, "backups")
        os.makedirs(backup_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"activos_backup_{timestamp}.db"
        backup_path = os.path.join(backup_dir, backup_name)
        try:
            shutil.copy2(self.db_path, backup_path)
        except Exception:
            pass

    def _build_palette(self):
        if self.is_dark_mode:
            self.colors = {
                "bg": "#0f172a",
                "panel": "#111827",
                "panel_soft": "#1e293b",
                "primary": "#3b82f6",
                "primary_dark": "#2563eb",
                "accent": "#f8fafc",
                "text": "#e5e7eb",
                "muted": "#94a3b8",
                "border": "#334155",
                "input_bg": "#0b1220",
                "header_fg_soft": "#cbd5e1",
                "status_bg": "#020617",
                "tree_bg": "#0f172a",
                "tree_fg": "#e5e7eb",
            }
        else:
            self.colors = {
                "bg": "#f4f7fb",
                "panel": "#ffffff",
                "panel_soft": "#eef4ff",
                "primary": "#2563eb",
                "primary_dark": "#1d4ed8",
                "accent": "#0f172a",
                "text": "#1f2937",
                "muted": "#6b7280",
                "border": "#dbe4f0",
                "input_bg": "#f8fafc",
                "header_fg_soft": "#dbeafe",
                "status_bg": "#0f172a",
                "tree_bg": "#ffffff",
                "tree_fg": "#1f2937",
            }

    
    def load_config(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    config = json.load(f)
                    self.is_dark_mode = config.get("dark_mode", False)
            except Exception:
                self.is_dark_mode = False
        else:
            self.is_dark_mode = False

    def save_config(self):
        config = {
            "dark_mode": self.is_dark_mode
        }
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)

    def toggle_dark_mode(self):
        self.is_dark_mode = not self.is_dark_mode
        self.save_config()
        self._apply_combobox_dropdown_theme()
        self._build_palette()
        self._build_style()
        self._apply_runtime_colors()
        self._render_legend()
        self._refresh_table()
        mode = "oscuro" if self.is_dark_mode else "claro"
        self.status_var.set(f"Modo {mode} activado")

    def _build_style(self):
        self.root.configure(bg=self.colors["bg"])

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", font=("Segoe UI", 10))
        style.configure("App.TFrame", background=self.colors["bg"])
        style.configure("Panel.TFrame", background=self.colors["panel"], relief="flat")
        style.configure("Header.TFrame", background=self.colors["primary"])
        style.configure(
            "CardTitle.TLabel",
            background=self.colors["panel"],
            foreground=self.colors["accent"],
            font=("Segoe UI", 13, "bold"),
        )
        style.configure(
            "Section.TLabelframe",
            background=self.colors["panel"],
            foreground=self.colors["accent"],
            bordercolor=self.colors["border"],
            relief="solid",
            borderwidth=1,
        )
        style.configure(
            "Section.TLabelframe.Label",
            background=self.colors["panel"],
            foreground=self.colors["primary"],
            font=("Segoe UI", 10, "bold"),
        )
        style.configure(
            "Header.TLabel",
            background=self.colors["primary"],
            foreground="white",
            font=("Segoe UI", 14, "bold"),
        )
        style.configure(
            "Subtitle.TLabel",
            background=self.colors["panel"],
            foreground=self.colors["muted"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "Field.TLabel",
            background=self.colors["panel"],
            foreground=self.colors["text"],
            font=("Segoe UI", 10, "bold"),
        )
        style.configure(
            "StatusBar.TLabel",
            background=self.colors["status_bg"],
            foreground="white",
            padding=(10, 8),
            font=("Segoe UI", 10, "bold"),
        )
        style.configure(
            "Primary.TButton",
            background=self.colors["primary"],
            foreground="white",
            borderwidth=0,
            focusthickness=0,
            padding=(12, 8),
        )
        style.map(
            "Primary.TButton",
            background=[("active", self.colors["primary_dark"])],
            foreground=[("active", "white")],
        )
        style.configure(
            "Secondary.TButton",
            background=self.colors["panel_soft"],
            foreground=self.colors["accent"],
            borderwidth=0,
            padding=(12, 8),
        )
        style.map("Secondary.TButton", background=[("active", self.colors["border"])])
        style.configure(
            "Treeview",
            background=self.colors["tree_bg"],
            fieldbackground=self.colors["tree_bg"],
            foreground=self.colors["tree_fg"],
            rowheight=30,
            bordercolor=self.colors["border"],
            lightcolor=self.colors["border"],
            darkcolor=self.colors["border"],
            font=("Segoe UI", 10),
        )
        style.configure(
            "Treeview.Heading",
            background=self.colors["primary"],
            foreground="white",
            relief="flat",
            font=("Segoe UI", 10, "bold"),
            padding=(8, 8),
        )
        style.map("Treeview.Heading", background=[("active", self.colors["primary_dark"])])
        style.configure(
            "TEntry",
            fieldbackground=self.colors["input_bg"],
            foreground=self.colors["text"],
            padding=6,
        )
        if self.is_dark_mode:
            style.configure(
                "TCombobox",
                fieldbackground="#020617",
                background="#020617",
                foreground="#e5e7eb",
                insertcolor="#ffffff",
                arrowcolor="#ffffff",
                bordercolor="#334155",
                lightcolor="#334155",
                darkcolor="#334155",
                padding=5,
            )
            style.map(
                "TCombobox",
                fieldbackground=[("readonly", "#020617")],
                foreground=[("readonly", "#e5e7eb")],
            )
        else:
            style.configure(
                "TCombobox",
                fieldbackground="#dbeafe",
                background="#dbeafe",
                foreground="#1e3a8a",
                insertcolor="#1e3a8a",
                arrowcolor="#1e3a8a",
                bordercolor="#93c5fd",
                lightcolor="#93c5fd",
                darkcolor="#93c5fd",
                padding=5,
            )
            style.map(
                "TCombobox",
                fieldbackground=[("readonly", "#dbeafe")],
                foreground=[("readonly", "#1e3a8a")],
            )

    def _apply_combobox_dropdown_theme(self):
        if self.is_dark_mode:
            self.root.option_add("*TCombobox*Listbox.background", "#020617")
            self.root.option_add("*TCombobox*Listbox.foreground", "#ffffff")
        else:
            self.root.option_add("*TCombobox*Listbox.background", "#dbeafe")
            self.root.option_add("*TCombobox*Listbox.foreground", "#1e3a8a")
        self.root.option_add("*TCombobox*Listbox.selectBackground", "#2563eb")
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")

    def _apply_runtime_colors(self):
        self.root.configure(bg=self.colors["bg"])
        if hasattr(self, "header_subtitle"):
            self.header_subtitle.configure(bg=self.colors["primary"], fg=self.colors["header_fg_soft"])
        if hasattr(self, "form_canvas"):
            self.form_canvas.configure(bg=self.colors["panel"])
        if hasattr(self, "tree"):
            self._configure_tree_tags()
        if hasattr(self, "description_widget"):
            self.description_widget.configure(bg=self.colors["input_bg"], fg=self.colors["text"])
        if hasattr(self, "mode_button"):
            self.mode_button.configure(text=self._get_mode_button_text())

    def _get_mode_button_text(self):
        return "☀️ Modo claro" if self.is_dark_mode else "🌙 Modo oscuro"

    def _load_dynamic_fields(self):
        cur = self.conn.cursor()
        cur.execute("SELECT nombre, etiqueta FROM custom_fields ORDER BY orden, id")
        self.dynamic_fields = [(row["nombre"], row["etiqueta"]) for row in cur.fetchall()]

    def _build_ui(self):
        outer = ttk.Frame(self.root, style="App.TFrame", padding=12)
        outer.pack(fill="both", expand=True)
        self.outer = outer

        header = ttk.Frame(outer, style="Header.TFrame", padding=14)
        header.pack(fill="x", pady=(0, 12))

        ttk.Label(header, text="Sistema de Control de Activos", style="Header.TLabel").pack(anchor="w")
        self.header_subtitle = tk.Label(
            header,
            text="Gestiona activos, resalta estados, exporta a Excel y trabaja con modo claro u oscuro.",
            bg=self.colors["primary"],
            fg=self.colors["header_fg_soft"],
            font=("Segoe UI", 10),
        )
        self.header_subtitle.pack(anchor="w", pady=(4, 0))

        top_frame = ttk.Frame(outer, style="Panel.TFrame", padding=12)
        top_frame.pack(fill="x", pady=(0, 12))

        ttk.Label(top_frame, text="🔎 Buscar:", style="Field.TLabel").pack(side="left", padx=(0, 6))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top_frame, textvariable=self.search_var, width=28)
        search_entry.pack(side="left", padx=(0, 12))
        search_entry.bind("<KeyRelease>", lambda e: self._refresh_table())

        ttk.Label(top_frame, text="Categoría:", style="Field.TLabel",).pack(side="left", padx=(0, 6))
        self.filter_category_var = tk.StringVar(value="Todas")
        self.filter_category = ttk.Combobox(
            top_frame,
            textvariable=self.filter_category_var,
            state="readonly",
            width=18,
        )
        self.filter_category.pack(side="left", padx=(0, 12))
        self.filter_category.bind("<<ComboboxSelected>>", lambda e: self._refresh_table())

        ttk.Label(top_frame, text="Estado:", style="Field.TLabel").pack(side="left", padx=(0, 6))
        self.filter_state_var = tk.StringVar(value="Todos")
        self.filter_state = ttk.Combobox(
            top_frame,
            textvariable=self.filter_state_var,
            state="readonly",
            width=18,
            values=["Todos"] + list(self.state_colors.keys()),
        )
        self.filter_state.pack(side="left", padx=(0, 12))
        self.filter_state.bind("<<ComboboxSelected>>", lambda e: self._refresh_table())

        ttk.Button(top_frame, text="📁 Nueva categoría", command=self.add_category, style="Secondary.TButton").pack(side="left", padx=4)
        ttk.Button(top_frame, text="🧩 Nuevo campo", command=self.add_custom_field, style="Secondary.TButton").pack(side="left", padx=4)
        ttk.Button(top_frame, text="🎨 Colores", command=self.customize_state_colors, style="Secondary.TButton").pack(side="left", padx=4)

        self.mode_button = ttk.Button(top_frame, text=self._get_mode_button_text(), command=self.toggle_dark_mode, style="Secondary.TButton")
        self.mode_button.pack(side="right", padx=4)
        ttk.Button(top_frame, text="📊 Exportar Excel", command=self.export_excel, style="Primary.TButton").pack(side="right", padx=4)
        ttk.Button(top_frame, text="📄 Exportar CSV", command=self.export_csv, style="Primary.TButton").pack(side="right", padx=4)
        ttk.Button(top_frame, text="📥 Importar CSV", command=self.import_csv, style="Primary.TButton").pack(side="right", padx=4)

        main_frame = ttk.Panedwindow(outer, orient=tk.HORIZONTAL)
        main_frame.pack(fill="both", expand=True)

        left_panel = ttk.Frame(main_frame, style="Panel.TFrame", padding=14)
        right_panel = ttk.Frame(main_frame, style="Panel.TFrame", padding=14)
        main_frame.add(left_panel, weight=1)
        main_frame.add(right_panel, weight=2)

        ttk.Label(left_panel, text="Formulario de activo", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(left_panel, text="Completa los datos del activo por secciones.", style="Subtitle.TLabel").pack(anchor="w", pady=(0, 8))

        self.form_canvas = tk.Canvas(left_panel, bg=self.colors["panel"], highlightthickness=0)
        self.form_scrollbar = ttk.Scrollbar(left_panel, orient="vertical", command=self.form_canvas.yview)
        self.form_container = ttk.Frame(self.form_canvas, style="Panel.TFrame")

        self.form_container.bind(
            "<Configure>",
            lambda e: self.form_canvas.configure(scrollregion=self.form_canvas.bbox("all")),
        )
        self.form_canvas.create_window((0, 0), window=self.form_container, anchor="nw")
        self.form_canvas.configure(yscrollcommand=self.form_scrollbar.set)

        self.form_canvas.pack(side="left", fill="both", expand=True, pady=10)
        self.form_scrollbar.pack(side="right", fill="y", pady=10)

        button_frame = ttk.Frame(left_panel, style="Panel.TFrame")
        button_frame.pack(fill="x", pady=(10, 0))
        ttk.Button(button_frame, text="💾 Guardar", command=self.save_asset, style="Primary.TButton").pack(side="left", padx=4)
        ttk.Button(button_frame, text="🧹 Limpiar", command=self.clear_form, style="Secondary.TButton").pack(side="left", padx=4)
        ttk.Button(button_frame, text="🗑 Eliminar", command=self.delete_asset, style="Secondary.TButton").pack(side="left", padx=4)
        ttk.Button(button_frame, text="🧬 Duplicar", command=self.duplicate_asset, style="Secondary.TButton").pack(side="left", padx=4)

        ttk.Label(right_panel, text="Listado de activos", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(right_panel, text="Usa clic derecho sobre un registro para más acciones.", style="Subtitle.TLabel").pack(anchor="w", pady=(0, 8))

        legend_frame = ttk.Frame(right_panel, style="Panel.TFrame")
        legend_frame.pack(fill="x", pady=(0, 10))
        self.legend_frame = legend_frame
        self._render_legend()

        table_frame = ttk.Frame(right_panel, style="Panel.TFrame")
        table_frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(table_frame, show="headings")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        self.tree.bind("<Button-3>", self._show_context_menu)

        scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scroll_x = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")

        self._configure_tree_tags()
        self._build_context_menu()

        self.status_var = tk.StringVar(value="Listo")
        status_bar = ttk.Label(outer, textvariable=self.status_var, style="StatusBar.TLabel", anchor="w")
        status_bar.pack(fill="x", side="bottom", pady=(10, 0))

    def _build_context_menu(self):
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="✏ Editar", command=self._context_edit)
        self.context_menu.add_command(label="🗑 Eliminar", command=self.delete_asset)
        self.context_menu.add_command(label="🧬 Duplicar", command=self.duplicate_asset)

    def _show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.on_tree_select()
            self.context_menu.tk_popup(event.x_root, event.y_root)

    def _context_edit(self):
        self.on_tree_select()

    def _render_legend(self):
        for w in self.legend_frame.winfo_children():
            w.destroy()

        ttk.Label(self.legend_frame, text="Leyenda:", style="Field.TLabel").pack(side="left", padx=(0, 8))
        for state, color in self.state_colors.items():
            label_text = f"{self.state_icons.get(state, '⚪')} {state.title()}"
            chip = tk.Label(
                self.legend_frame,
                text=label_text,
                bg=color,
                fg="#111827",
                padx=10,
                pady=4,
                font=("Segoe UI", 9, "bold"),
                relief="flat",
                bd=0,
            )
            chip.pack(side="left", padx=4)

    def _configure_tree_tags(self):
        if not hasattr(self, "tree"):
            return
        self.tree.tag_configure("default", background=self.colors["tree_bg"], foreground=self.colors["tree_fg"])
        for state, color in self.state_colors.items():
            tag = self._get_state_tag(state)
            self.tree.tag_configure(tag, background=color, foreground="#111827")

    def _get_state_tag(self, state_text: str) -> str:
        normalized = (state_text or "").strip().upper()
        if normalized in self.state_colors:
            return f"estado_{normalized.replace(' ', '_')}"
        return "default"

    def _get_sections(self):
        dynamic_fields = [field for field, _ in self.dynamic_fields]
        return [
            ("Datos generales", ["asset_id", "nombre", "categoria", "descripcion"]),
            ("Ubicación y responsable", ["ubicacion", "responsable"]),
            ("Estado y fechas", ["estado", "fecha_alta"]),
            ("Campos extra", dynamic_fields),
        ]

    def _build_form(self):
        for widget in self.form_container.winfo_children():
            widget.destroy()
        self.form_entries = {}

        labels = dict(self.base_fields + self.dynamic_fields)
        sections = self._get_sections()

        for section_name, field_names in sections:
            if not field_names:
                continue

            section = ttk.LabelFrame(self.form_container, text=section_name, style="Section.TLabelframe", padding=10)
            section.pack(fill="x", expand=True, pady=8)

            row = 0
            for field_name in field_names:
                label = labels.get(field_name, field_name)
                ttk.Label(section, text=label + ":", style="Field.TLabel").grid(
                    row=row, column=0, sticky="w", padx=6, pady=7
                )

                if field_name == "categoria":
                    var = tk.StringVar()
                    widget = ttk.Combobox(section, textvariable=var, state="readonly", width=30)
                    widget["values"] = self._get_categories()
                elif field_name == "estado":
                    var = tk.StringVar()
                    widget = ttk.Combobox(section, textvariable=var, state="readonly", width=30)
                    widget["values"] = list(self.state_colors.keys())
                elif field_name == "descripcion":
                    widget = tk.Text(
                        section,
                        width=34,
                        height=5,
                        bg=self.colors["input_bg"],
                        fg=self.colors["text"],
                        relief="solid",
                        bd=1,
                        highlightthickness=0,
                        font=("Segoe UI", 10),
                    )
                    self.description_widget = widget
                else:
                    widget = ttk.Entry(section, width=34)

                self.form_entries[field_name] = widget
                widget.grid(row=row, column=1, sticky="ew", padx=6, pady=7)
                row += 1

            section.columnconfigure(1, weight=1)

        if "fecha_alta" in self.form_entries and isinstance(self.form_entries["fecha_alta"], ttk.Entry):
            self.form_entries["fecha_alta"].insert(0, datetime.now().strftime("%Y-%m-%d"))
        if "estado" in self.form_entries and isinstance(self.form_entries["estado"], ttk.Combobox):
            self.form_entries["estado"].set("BUEN ESTADO")

    def _refresh_categories(self):
        categories = ["Todas"] + self._get_categories()
        self.filter_category["values"] = categories
        if self.filter_category_var.get() not in categories:
            self.filter_category_var.set("Todas")

        categoria_widget = self.form_entries.get("categoria")
        if isinstance(categoria_widget, ttk.Combobox):
            categoria_widget["values"] = self._get_categories()

    def _get_categories(self):
        cur = self.conn.cursor()
        cur.execute("SELECT nombre FROM categories ORDER BY nombre")
        return [row["nombre"] for row in cur.fetchall()]

    def add_category(self):
        name = simpledialog.askstring("Nueva categoría", "Nombre de la categoría:", parent=self.root)
        if not name:
            return
        name = name.strip()
        try:
            self.conn.execute("INSERT INTO categories (nombre) VALUES (?)", (name,))
            self.conn.commit()
            self._refresh_categories()
            self.status_var.set(f"Categoría agregada: {name}")
        except sqlite3.IntegrityError:
            messagebox.showwarning("Aviso", "Esa categoría ya existe.")

    def _normalize_field_name(self, text: str) -> str:
        normalized = "".join(ch.lower() if ch.isalnum() else "_" for ch in text.strip())
        while "__" in normalized:
            normalized = normalized.replace("__", "_")
        return normalized.strip("_") or "campo_extra"

    def add_custom_field(self):
        label = simpledialog.askstring("Nuevo campo", "Nombre visible del campo:", parent=self.root)
        if not label:
            return
        label = label.strip()
        field_name = self._normalize_field_name(label)

        cur = self.conn.cursor()
        cur.execute("SELECT COUNT(*) AS total FROM custom_fields")
        order_num = cur.fetchone()["total"] + 1

        try:
            self.conn.execute(
                "INSERT INTO custom_fields (nombre, etiqueta, orden) VALUES (?, ?, ?)",
                (field_name, label, order_num),
            )
            self.conn.commit()
            self._load_dynamic_fields()
            self._build_form()
            self._refresh_categories()
            self._refresh_table()
            self.status_var.set(f"Campo agregado: {label}")
        except sqlite3.IntegrityError:
            messagebox.showwarning("Aviso", "Ya existe un campo con ese nombre.")

    def customize_state_colors(self):
        options = list(self.state_colors.keys())
        state = simpledialog.askstring(
            "Personalizar color",
            "Escribe el estado a personalizar:\n\n" + "\n".join(options),
            parent=self.root,
        )
        if not state:
            return

        state = state.strip().upper()
        if state not in self.state_colors:
            messagebox.showwarning("Aviso", "Ese estado no existe.")
            return

        selected = colorchooser.askcolor(title=f"Selecciona color para {state}", color=self.state_colors[state])
        if not selected or not selected[1]:
            return

        self.state_colors[state] = selected[1]
        self._configure_tree_tags()
        self._render_legend()
        self._refresh_table()
        self.status_var.set(f"Color actualizado para: {state}")

    def _collect_form_data(self):
        data = {}
        for field_name, _label in self.base_fields + self.dynamic_fields:
            widget = self.form_entries[field_name]
            if isinstance(widget, tk.Text):
                data[field_name] = widget.get("1.0", "end").strip()
            elif isinstance(widget, ttk.Combobox):
                data[field_name] = widget.get().strip()
            else:
                data[field_name] = widget.get().strip()
        return data

    def _validate_date(self, date_text):
        if not date_text:
            return True
        try:
            datetime.strptime(date_text, "%Y-%m-%d")
            return True
        except ValueError:
            return False

    def save_asset(self):
        data = self._collect_form_data()

        if not data.get("asset_id"):
            messagebox.showerror("Error", "El ID del activo es obligatorio.")
            return
        if not data.get("nombre"):
            messagebox.showerror("Error", "El nombre es obligatorio.")
            return
        if not self._validate_date(data.get("fecha_alta", "")):
            messagebox.showerror("Error", "La fecha debe estar en formato YYYY-MM-DD.")
            return

        extra = {field: data.get(field, "") for field, _ in self.dynamic_fields}
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        base_values = (
            data.get("asset_id", "").strip(),
            data.get("nombre", "").strip(),
            data.get("categoria", "").strip(),
            data.get("descripcion", "").strip(),
            data.get("ubicacion", "").strip(),
            data.get("estado", "").strip(),
            data.get("responsable", "").strip(),
            data.get("fecha_alta", "").strip(),
            json.dumps(extra, ensure_ascii=False),
            now,
        )

        try:
            if self.selected_record_id is None:
                self.conn.execute(
                    """
                    INSERT INTO assets (
                        asset_id, nombre, categoria, descripcion, ubicacion,
                        estado, responsable, fecha_alta, extra_data, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    base_values + (now,),
                )
                self.status_var.set("Activo agregado correctamente")
            else:
                self.conn.execute(
                    """
                    UPDATE assets
                    SET asset_id = ?, nombre = ?, categoria = ?, descripcion = ?, ubicacion = ?,
                        estado = ?, responsable = ?, fecha_alta = ?, extra_data = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    base_values + (self.selected_record_id,),
                )
                self.status_var.set("Activo actualizado correctamente")

            self.conn.commit()
            self._refresh_table()
            self.clear_form(keep_status=True)
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "El ID del activo ya existe. Debe ser único.")

    def duplicate_asset(self):
        if self.selected_record_id is None:
            messagebox.showwarning("Aviso", "Selecciona un activo para duplicar.")
            return

        data = self._collect_form_data()
        new_id = simpledialog.askstring(
            "Duplicar activo",
            "Escribe el nuevo ID para el activo duplicado:",
            parent=self.root,
        )
        if not new_id:
            return

        data["asset_id"] = new_id.strip()
        extra = {field: data.get(field, "") for field, _ in self.dynamic_fields}
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            self.conn.execute(
                """
                INSERT INTO assets (
                    asset_id, nombre, categoria, descripcion, ubicacion,
                    estado, responsable, fecha_alta, extra_data, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data.get("asset_id", ""),
                    data.get("nombre", ""),
                    data.get("categoria", ""),
                    data.get("descripcion", ""),
                    data.get("ubicacion", ""),
                    data.get("estado", ""),
                    data.get("responsable", ""),
                    data.get("fecha_alta", ""),
                    json.dumps(extra, ensure_ascii=False),
                    now,
                    now,
                ),
            )
            self.conn.commit()
            self._refresh_table()
            self.status_var.set(f"Activo duplicado correctamente como {new_id}")
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "El nuevo ID ya existe.")

    def _refresh_table(self):
        search = self.search_var.get().strip().lower()
        filter_category = self.filter_category_var.get().strip()
        filter_state = self.filter_state_var.get().strip()

        cur = self.conn.cursor()
        cur.execute("SELECT * FROM assets ORDER BY updated_at DESC, id DESC")
        rows = cur.fetchall()

        self.tree_columns = ["semaforo"] + [field for field, _ in self.base_fields] + [field for field, _ in self.dynamic_fields]
        self.tree["columns"] = self.tree_columns

        labels = dict(self.base_fields + self.dynamic_fields)
        labels["semaforo"] = "Estado visual"
        for col in self.tree_columns:
            self.tree.heading(col, text=labels.get(col, col))
            if col == "semaforo":
                self.tree.column(col, width=100, minwidth=90, stretch=False, anchor="center")
            else:
                self.tree.column(col, width=145, minwidth=110, stretch=True)

        for item in self.tree.get_children():
            self.tree.delete(item)

        for row in rows:
            extra_data = {}
            if row["extra_data"]:
                try:
                    extra_data = json.loads(row["extra_data"])
                except json.JSONDecodeError:
                    extra_data = {}

            combined = {
                "asset_id": row["asset_id"] or "",
                "nombre": row["nombre"] or "",
                "categoria": row["categoria"] or "",
                "descripcion": row["descripcion"] or "",
                "ubicacion": row["ubicacion"] or "",
                "estado": row["estado"] or "",
                "responsable": row["responsable"] or "",
                "fecha_alta": row["fecha_alta"] or "",
            }
            combined.update(extra_data)

            hay_categoria = filter_category == "Todas" or combined.get("categoria", "") == filter_category
            hay_estado = filter_state == "Todos" or combined.get("estado", "") == filter_state
            hay_busqueda = not search or any(search in str(v).lower() for v in combined.values())

            if hay_categoria and hay_estado and hay_busqueda:
                semaforo = self.state_icons.get(combined.get("estado", "").strip().upper(), "⚪")
                values = [semaforo] + [combined.get(col, "") for col in self.tree_columns if col != "semaforo"]
                tag = self._get_state_tag(combined.get("estado", ""))
                self.tree.insert("", "end", iid=str(row["id"]), values=values, tags=(tag,))

    def on_tree_select(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        record_id = int(selection[0])
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM assets WHERE id = ?", (record_id,))
        row = cur.fetchone()
        if row is None:
            return

        self.selected_record_id = record_id
        extra_data = {}
        if row["extra_data"]:
            try:
                extra_data = json.loads(row["extra_data"])
            except json.JSONDecodeError:
                extra_data = {}

        data = {
            "asset_id": row["asset_id"] or "",
            "nombre": row["nombre"] or "",
            "categoria": row["categoria"] or "",
            "descripcion": row["descripcion"] or "",
            "ubicacion": row["ubicacion"] or "",
            "estado": row["estado"] or "",
            "responsable": row["responsable"] or "",
            "fecha_alta": row["fecha_alta"] or "",
        }
        data.update(extra_data)

        for field_name, widget in self.form_entries.items():
            value = data.get(field_name, "")
            if isinstance(widget, tk.Text):
                widget.delete("1.0", "end")
                widget.insert("1.0", value)
            elif isinstance(widget, ttk.Combobox):
                widget.set(value)
            else:
                widget.delete(0, "end")
                widget.insert(0, value)

        self.status_var.set(f"Editando activo: {data.get('asset_id', '')}")

    def clear_form(self, keep_status=False):
        self.selected_record_id = None
        for field_name, widget in self.form_entries.items():
            if isinstance(widget, tk.Text):
                widget.delete("1.0", "end")
            elif isinstance(widget, ttk.Combobox):
                widget.set("")
            else:
                widget.delete(0, "end")
        if "fecha_alta" in self.form_entries and isinstance(self.form_entries["fecha_alta"], ttk.Entry):
            self.form_entries["fecha_alta"].insert(0, datetime.now().strftime("%Y-%m-%d"))
        if "estado" in self.form_entries and isinstance(self.form_entries["estado"], ttk.Combobox):
            self.form_entries["estado"].set("BUEN ESTADO")
        if not keep_status:
            self.status_var.set("Formulario limpio")

    def delete_asset(self):
        if self.selected_record_id is None:
            messagebox.showwarning("Aviso", "Selecciona un activo para eliminar.")
            return

        confirm = messagebox.askyesno("Confirmar", "¿Seguro que deseas eliminar este activo?")
        if not confirm:
            return

        self.conn.execute("DELETE FROM assets WHERE id = ?", (self.selected_record_id,))
        self.conn.commit()
        self._refresh_table()
        self.clear_form(keep_status=True)
        self.status_var.set("Activo eliminado correctamente")

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            title="Exportar CSV",
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
        )
        if not path:
            return

        headers = [label for _, label in self.base_fields] + [label for _, label in self.dynamic_fields]
        keys = [field for field, _ in self.base_fields] + [field for field, _ in self.dynamic_fields]

        cur = self.conn.cursor()
        cur.execute("SELECT * FROM assets ORDER BY id")
        rows = cur.fetchall()

        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for row in rows:
                extra_data = {}
                if row["extra_data"]:
                    try:
                        extra_data = json.loads(row["extra_data"])
                    except json.JSONDecodeError:
                        extra_data = {}

                combined = {
                    "asset_id": row["asset_id"] or "",
                    "nombre": row["nombre"] or "",
                    "categoria": row["categoria"] or "",
                    "descripcion": row["descripcion"] or "",
                    "ubicacion": row["ubicacion"] or "",
                    "estado": row["estado"] or "",
                    "responsable": row["responsable"] or "",
                    "fecha_alta": row["fecha_alta"] or "",
                }
                combined.update(extra_data)
                writer.writerow([combined.get(k, "") for k in keys])

        self.status_var.set(f"Datos exportados a: {os.path.basename(path)}")
        messagebox.showinfo("Éxito", "Archivo CSV exportado correctamente.")

    def export_excel(self):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
        except Exception:
            messagebox.showerror(
                "Error",
                "Para exportar a Excel necesitas instalar openpyxl.\n\nEjecuta:\npip install openpyxl"
            )
            return

        path = filedialog.asksaveasfilename(
            title="Exportar Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
        )
        if not path:
            return

        headers = [label for _, label in self.base_fields] + [label for _, label in self.dynamic_fields]
        keys = [field for field, _ in self.base_fields] + [field for field, _ in self.dynamic_fields]

        cur = self.conn.cursor()
        cur.execute("SELECT * FROM assets ORDER BY id")
        rows = cur.fetchall()

        wb = Workbook()
        ws = wb.active
        ws.title = "Activos"

        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="2563EB")
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for row_idx, row in enumerate(rows, start=2):
            extra_data = {}
            if row["extra_data"]:
                try:
                    extra_data = json.loads(row["extra_data"])
                except json.JSONDecodeError:
                    extra_data = {}

            combined = {
                "asset_id": row["asset_id"] or "",
                "nombre": row["nombre"] or "",
                "categoria": row["categoria"] or "",
                "descripcion": row["descripcion"] or "",
                "ubicacion": row["ubicacion"] or "",
                "estado": row["estado"] or "",
                "responsable": row["responsable"] or "",
                "fecha_alta": row["fecha_alta"] or "",
            }
            combined.update(extra_data)

            for col_idx, key in enumerate(keys, start=1):
                ws.cell(row=row_idx, column=col_idx, value=combined.get(key, ""))

            estado = str(combined.get("estado", "")).strip().upper()
            hex_color = self.state_colors.get(estado, "#FFFFFF").replace("#", "")
            for col_idx in range(1, len(headers) + 1):
                ws.cell(row=row_idx, column=col_idx).fill = PatternFill("solid", fgColor=hex_color)

        for column_cells in ws.columns:
            length = max(len(str(cell.value or "")) for cell in column_cells)
            ws.column_dimensions[column_cells[0].column_letter].width = min(length + 4, 35)

        wb.save(path)
        self.status_var.set(f"Datos exportados a Excel: {os.path.basename(path)}")
        messagebox.showinfo("Éxito", "Archivo Excel exportado correctamente.")

    def import_csv(self):
        path = filedialog.askopenfilename(
            title="Importar CSV",
            filetypes=[("CSV", "*.csv")],
        )
        if not path:
            return

        try:
            with open(path, "r", newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                headers = reader.fieldnames or []

                label_to_field = {label: field for field, label in self.base_fields}
                label_to_field.update({label: field for field, label in self.dynamic_fields})

                for header in headers:
                    if header not in label_to_field:
                        normalized = self._normalize_field_name(header)
                        try:
                            self.conn.execute(
                                "INSERT INTO custom_fields (nombre, etiqueta, orden) VALUES (?, ?, ?)",
                                (normalized, header, len(self.dynamic_fields) + 1),
                            )
                            self.conn.commit()
                        except sqlite3.IntegrityError:
                            pass

                self._load_dynamic_fields()
                self._build_form()
                self._refresh_categories()

                label_to_field = {label: field for field, label in self.base_fields}
                label_to_field.update({label: field for field, label in self.dynamic_fields})

                imported = 0
                for row in reader:
                    data = {label_to_field[k]: v.strip() for k, v in row.items() if k in label_to_field and k is not None}
                    asset_id = data.get("asset_id", "")
                    nombre = data.get("nombre", "")
                    if not asset_id or not nombre:
                        continue

                    categoria = data.get("categoria", "")
                    if categoria and categoria not in self._get_categories():
                        try:
                            self.conn.execute("INSERT INTO categories (nombre) VALUES (?)", (categoria,))
                            self.conn.commit()
                        except sqlite3.IntegrityError:
                            pass

                    extra = {field: data.get(field, "") for field, _ in self.dynamic_fields}
                    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    cur = self.conn.cursor()
                    cur.execute("SELECT id FROM assets WHERE asset_id = ?", (asset_id,))
                    existing = cur.fetchone()

                    if existing:
                        self.conn.execute(
                            """
                            UPDATE assets
                            SET nombre = ?, categoria = ?, descripcion = ?, ubicacion = ?, estado = ?,
                                responsable = ?, fecha_alta = ?, extra_data = ?, updated_at = ?
                            WHERE asset_id = ?
                            """,
                            (
                                nombre,
                                data.get("categoria", ""),
                                data.get("descripcion", ""),
                                data.get("ubicacion", ""),
                                data.get("estado", ""),
                                data.get("responsable", ""),
                                data.get("fecha_alta", ""),
                                json.dumps(extra, ensure_ascii=False),
                                now,
                                asset_id,
                            ),
                        )
                    else:
                        self.conn.execute(
                            """
                            INSERT INTO assets (
                                asset_id, nombre, categoria, descripcion, ubicacion,
                                estado, responsable, fecha_alta, extra_data, created_at, updated_at
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                asset_id,
                                nombre,
                                data.get("categoria", ""),
                                data.get("descripcion", ""),
                                data.get("ubicacion", ""),
                                data.get("estado", ""),
                                data.get("responsable", ""),
                                data.get("fecha_alta", ""),
                                json.dumps(extra, ensure_ascii=False),
                                now,
                                now,
                            ),
                        )
                    imported += 1

                self.conn.commit()
                self._refresh_categories()
                self._refresh_table()
                self.status_var.set(f"Registros importados/actualizados: {imported}")
                messagebox.showinfo("Éxito", f"Importación finalizada. Registros procesados: {imported}")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo importar el archivo.\n\nDetalle: {e}")

    def close(self):
        try:
            self._create_backup()
        except Exception:
            pass
        self.conn.close()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = AssetApp(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()
