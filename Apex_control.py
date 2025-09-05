import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import csv

class CrudApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Ingresos/Egresos APEX")
        self.root.configure(bg="#F1AFEF")

        self.style = ttk.Style()
        self.style.configure("TLabel", background="#418AF8", foreground="#001F3F")
        self.style.configure("TFrame", background="#3F8AFA")
        self.style.configure("Treeview", background="pink", foreground="black", fieldbackground="grey")
        self.style.configure("TNotebook.Tab", padding=[10, 5], font=('Helvetica', 10))
        self.style.map("TNotebook.Tab",
                        foreground=[("selected", "#000000")],
                        font=[("selected", ('Helvetica', 10, 'bold'))])

        self.conn = sqlite3.connect('nueva_base_de_datos.db')
        self.create_tables()

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(pady=10, padx=10, expand=True, fill="both")

        self.clientes_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.clientes_frame, text="Clientes")
        self.create_clientes_tab()

        self.ingresos_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.ingresos_frame, text="Ingresos")
        self.create_ingresos_tab()

        self.egresos_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.egresos_frame, text="Egresos")
        self.create_egresos_tab()

        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self.load_clientes()
        self.load_ingresos()
        self.load_egresos()
        self.update_cliente_dropdowns()
        self._on_tab_changed(None)

    def _on_tab_changed(self, event):
        try:
            colors = {
                "Clientes": "#001F3F", "Ingresos": "green", "Egresos": "red"
            }
            selected_tab_text = self.notebook.tab(self.notebook.select(), "text")
            color = colors.get(selected_tab_text, "black")
            self.style.map("TNotebook.Tab", foreground=[("selected", color)])
            
            if selected_tab_text == "Ingresos":
                self.load_ingresos()
            elif selected_tab_text == "Egresos":
                self.load_egresos()
            elif selected_tab_text == "Clientes":
                self.load_clientes()
        except tk.TclError:
            pass

    def create_tables(self):
        cursor = self.conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY, nombre TEXT NOT NULL UNIQUE
        )""")
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS transacciones (
            id INTEGER PRIMARY KEY, cliente_id INTEGER, tipo TEXT NOT NULL,
            fecha TEXT, mes TEXT, agencia TEXT, descripcion TEXT, origen TEXT, destino TEXT, monto REAL, cuenta TEXT,
            FOREIGN KEY (cliente_id) REFERENCES clientes (id)
        )""")
        self.conn.commit()

    def create_clientes_tab(self):
        form_frame = ttk.LabelFrame(self.clientes_frame, text="Registrar/Editar Cliente", padding="10")
        form_frame.pack(fill="x", expand="yes", padx=20, pady=10)
        
        ttk.Label(form_frame, text="Nombre:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.cliente_nombre_entry = ttk.Entry(form_frame, width=40)
        self.cliente_nombre_entry.grid(row=0, column=1, padx=5, pady=5)

        btn_frame = ttk.Frame(self.clientes_frame)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Guardar Cliente", bg="#4CAF50", fg="white", font=('Helvetica', 10, 'bold'), command=self.save_cliente).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Actualizar Cliente", bg="#2196F3", fg="white", font=('Helvetica', 10, 'bold'), command=self.update_cliente).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Eliminar Cliente", bg="#F44336", fg="white", font=('Helvetica', 10, 'bold'), command=self.delete_cliente).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Limpiar Formulario", bg="#FFC107", fg="black", font=('Helvetica', 10, 'bold'), command=self.clear_cliente_form).pack(side="left", padx=5)

        search_frame = ttk.LabelFrame(self.clientes_frame, text="Buscar Estado de Cuenta", padding="10")
        search_frame.pack(fill="x", expand="yes", padx=20, pady=10)
        
        ttk.Label(search_frame, text="Seleccione Cliente:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.search_cliente_combo = ttk.Combobox(search_frame, width=38, state="readonly")
        self.search_cliente_combo.grid(row=0, column=1, padx=5, pady=5)
        tk.Button(search_frame, text="Buscar Estado", bg="#008CBA", fg="white", font=('Helvetica', 10, 'bold'), command=self.show_estado_cuenta).grid(row=0, column=2, padx=5, pady=5)
        
        tk.Button(search_frame, text="Exportar a CSV", bg="#32CD32", fg="white", font=('Helvetica', 10, 'bold'), command=self.exportar_estado_cuenta).grid(row=1, column=0, columnspan=3, pady=5)
        
        tree_frame = ttk.Frame(self.clientes_frame)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        tree_scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal")

        self.cliente_tree = ttk.Treeview(tree_frame, columns=("ID", "Nombre"), show="headings",
                                         yscrollcommand=tree_scrollbar_y.set, xscrollcommand=tree_scrollbar_x.set)
        
        tree_scrollbar_y.config(command=self.cliente_tree.yview)
        tree_scrollbar_x.config(command=self.cliente_tree.xview)
        
        tree_scrollbar_y.pack(side="right", fill="y")
        tree_scrollbar_x.pack(side="bottom", fill="x")
        
        self.cliente_tree.heading("ID", text="ID")
        self.cliente_tree.heading("Nombre", text="Nombre del Cliente")
        self.cliente_tree.column("ID", width=50)
        self.cliente_tree.pack(fill="both", expand=True)
        self.cliente_tree.bind("<<TreeviewSelect>>", self.select_cliente)

    def save_cliente(self):
        nombre = self.cliente_nombre_entry.get()
        if not nombre:
            messagebox.showerror("Error", "El nombre del cliente no puede estar vacío.")
            return
        try:
            cursor = self.conn.cursor()
            cursor.execute("INSERT INTO clientes (nombre) VALUES (?)", (nombre,))
            self.conn.commit()
            messagebox.showinfo("Éxito", "Cliente guardado correctamente.")
            self.load_clientes()
            self.clear_cliente_form()
            self.update_cliente_dropdowns()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "El cliente ya existe.")

    def update_cliente(self):
        selected_item = self.cliente_tree.selection()
        if not selected_item:
            messagebox.showerror("Error", "Seleccione un cliente para actualizar.")
            return
        id_cliente = self.cliente_tree.item(selected_item, "values")[0]
        nombre = self.cliente_nombre_entry.get()
        if not nombre:
            messagebox.showerror("Error", "El nombre no puede estar vacío.")
            return
        cursor = self.conn.cursor()
        cursor.execute("UPDATE clientes SET nombre = ? WHERE id = ?", (nombre, id_cliente))
        self.conn.commit()
        messagebox.showinfo("Éxito", "Cliente actualizado.")
        self.load_clientes()
        self.clear_cliente_form()
        self.update_cliente_dropdowns()

    def delete_cliente(self):
        selected_item = self.cliente_tree.selection()
        if not selected_item:
            messagebox.showerror("Error", "Seleccione un cliente para eliminar.")
            return
        if not messagebox.askyesno("Confirmar", "¿Está seguro? Se eliminarán todas sus transacciones asociadas."):
            return
        id_cliente = self.cliente_tree.item(selected_item, "values")[0]
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM transacciones WHERE cliente_id = ?", (id_cliente,))
        cursor.execute("DELETE FROM clientes WHERE id = ?", (id_cliente,))
        self.conn.commit()
        messagebox.showinfo("Éxito", "Cliente eliminado.")
        self.load_clientes()
        self.load_ingresos()
        self.load_egresos()
        self.clear_cliente_form()
        self.update_cliente_dropdowns()

    def select_cliente(self, event):
        selected_item = self.cliente_tree.selection()
        if selected_item:
            self.clear_cliente_form(deselect=False)
            values = self.cliente_tree.item(selected_item, "values")
            self.cliente_nombre_entry.insert(0, values[1])

    def clear_cliente_form(self, deselect=True):
        self.cliente_nombre_entry.delete(0, tk.END)
        if deselect and self.cliente_tree.selection():
            self.cliente_tree.selection_remove(self.cliente_tree.selection())

    def load_clientes(self):
        for i in self.cliente_tree.get_children():
            self.cliente_tree.delete(i)
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, nombre FROM clientes ORDER BY nombre")
        for row in cursor.fetchall():
            self.cliente_tree.insert("", "end", values=row)

    def show_estado_cuenta(self):
        cliente_nombre = self.search_cliente_combo.get()
        if not cliente_nombre:
            messagebox.showerror("Error", "Seleccione un cliente para ver su estado de cuenta.")
            return
            
        clientes_map = self.get_clientes_map()
        cliente_id = clientes_map.get(cliente_nombre)
        
        estado_cuenta_window = tk.Toplevel(self.root)
        estado_cuenta_window.title(f"Estado de Cuenta de {cliente_nombre}")
        estado_cuenta_window.geometry("800x600")
        
        tree_frame = ttk.Frame(estado_cuenta_window)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        tree_scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal")

        estado_tree = ttk.Treeview(tree_frame, columns=("ID", "Tipo", "Fecha", "Mes", "Monto", "Agencia", "Descripción", "Cuenta"), show="headings",
                                   yscrollcommand=tree_scrollbar_y.set, xscrollcommand=tree_scrollbar_x.set)
        
        tree_scrollbar_y.config(command=estado_tree.yview)
        tree_scrollbar_x.config(command=estado_tree.xview)
        
        tree_scrollbar_y.pack(side="right", fill="y")
        tree_scrollbar_x.pack(side="bottom", fill="x")

        columns_config = {
            "ID": 40, "Tipo": 60, "Fecha": 80, "Mes": 80, "Monto": 90, 
            "Agencia": 100, "Descripción": 200, "Cuenta": 80
        }
        for col, width in columns_config.items():
            estado_tree.heading(col, text=col)
            estado_tree.column(col, width=width, stretch=True)
            
        estado_tree.pack(fill="both", expand=True)
        
        cursor = self.conn.cursor()
        cursor.execute("""
        SELECT id, tipo, fecha, mes, monto, agencia, descripcion, cuenta
        FROM transacciones
        WHERE cliente_id = ?
        ORDER BY fecha DESC
        """, (cliente_id,))
        
        for row in cursor.fetchall():
            estado_tree.insert("", "end", values=row)

    def exportar_estado_cuenta(self):
        cliente_nombre = self.search_cliente_combo.get()
        if not cliente_nombre:
            messagebox.showerror("Error", "Seleccione un cliente para exportar su estado de cuenta.")
            return

        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Archivos CSV", "*.csv")],
            initialfile=f"estado_cuenta_{cliente_nombre.replace(' ', '_')}.csv",
            title="Guardar estado de cuenta como"
        )
        if not filepath:
            return

        try:
            clientes_map = self.get_clientes_map()
            cliente_id = clientes_map.get(cliente_nombre)
            
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT tipo, fecha, mes, monto, agencia, descripcion, cuenta, origen, destino
                FROM transacciones 
                WHERE cliente_id = ?
                ORDER BY fecha DESC
            """, (cliente_id,))
            
            transacciones = cursor.fetchall()
            
            if not transacciones:
                messagebox.showinfo("Información", f"No hay transacciones registradas para {cliente_nombre}.")
                return

            headers = ["Tipo", "Fecha", "Mes", "Monto", "Agencia", "Descripcion", "Cuenta", "Origen", "Destino"]
            
            with open(filepath, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(headers)
                writer.writerows(transacciones)
            
            messagebox.showinfo("Éxito", f"Estado de cuenta exportado a:\n{filepath}")

        except Exception as e:
            messagebox.showerror("Error", f"Ocurrió un error al exportar los datos: {e}")

    def create_ingresos_tab(self):
        # Frame superior para resumen, búsqueda y botones de acción
        resumen_frame = ttk.LabelFrame(self.ingresos_frame, text="Resumen, Búsqueda y Acciones", padding="10")
        resumen_frame.pack(fill="x", expand="yes", padx=20, pady=5)
        
        # Búsqueda y Saldo
        ttk.Label(resumen_frame, text="Buscar por Mes:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.ingreso_buscar_mes_combo = ttk.Combobox(resumen_frame, width=15, state="readonly", values=["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"])
        self.ingreso_buscar_mes_combo.grid(row=0, column=1, padx=5, pady=5)
        self.ingreso_buscar_mes_combo.bind("<<ComboboxSelected>>", self.show_ingreso_saldo_mensual)

        ttk.Label(resumen_frame, text="Buscar por Cuenta:").grid(row=0, column=2, padx=5, pady=5, sticky="w")
        self.ingreso_buscar_cuenta_combo = ttk.Combobox(resumen_frame, width=15, state="readonly", values=["BOFA", "Banesco", "Efectivo"])
        self.ingreso_buscar_cuenta_combo.grid(row=0, column=3, padx=5, pady=5)
        
        tk.Button(resumen_frame, text="Buscar", bg="#008CBA", fg="white", font=('Helvetica', 10, 'bold'), command=self.buscar_ingresos).grid(row=0, column=4, padx=5, pady=5)
        
        self.ingreso_saldo_mes_label = ttk.Label(resumen_frame, text="Saldo del mes: $0.00", font=("Helvetica", 12, "bold"))
        self.ingreso_saldo_mes_label.grid(row=1, column=0, columnspan=2, padx=20, pady=5, sticky="w")

        # Botones de acción en la zona de resumen
        btn_frame = ttk.Frame(resumen_frame)
        btn_frame.grid(row=2, column=0, columnspan=5, pady=5)
        tk.Button(btn_frame, text="Guardar Ingreso", bg="#4CAF50", fg="white", font=('Helvetica', 10, 'bold'), command=lambda: self.save_transaccion("ingreso", self.ingreso_entries)).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Actualizar Ingreso", bg="#2196F3", fg="white", font=('Helvetica', 10, 'bold'), command=lambda: self.update_transaccion("ingreso", self.ingreso_entries)).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Eliminar Ingreso", bg="#F44336", fg="white", font=('Helvetica', 10, 'bold'), command=lambda: self.delete_transaccion("ingreso")).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Limpiar Formulario", bg="#FFC107", fg="black", font=('Helvetica', 10, 'bold'), command=lambda: self.clear_transaccion_form(self.ingreso_entries)).pack(side="left", padx=5)
        
        # Botón para exportar
        tk.Button(resumen_frame, text="Exportar a CSV", bg="#32CD32", fg="white", font=('Helvetica', 10, 'bold'), command=self.exportar_ingresos).grid(row=1, column=2, columnspan=3, padx=5, pady=5)

        # Frame para formulario de ingresos con scrollbar
        form_container = ttk.LabelFrame(self.ingresos_frame, text="Registrar/Editar Ingreso", padding="10")
        form_container.pack(fill="both", expand=True, padx=20, pady=10)
        
        form_canvas = tk.Canvas(form_container, bg="#E1E1E1", highlightthickness=0)
        form_canvas.pack(side="left", fill="both", expand=True)

        form_scrollbar = ttk.Scrollbar(form_container, orient="vertical", command=form_canvas.yview)
        form_scrollbar.pack(side="right", fill="y")
        form_canvas.config(yscrollcommand=form_scrollbar.set)
        
        form_frame = ttk.Frame(form_canvas)
        form_canvas.create_window((0, 0), window=form_frame, anchor="nw")

        labels = ["Cliente:", "Fecha:", "Monto:", "Agencia:", "Descripción:", "Mes:", "Cuenta:", "Origen:", "Destino:"]
        self.ingreso_entries = {}
        for i, label in enumerate(labels):
            col = i % 2
            row = i // 2
            form_frame.grid_rowconfigure(row, weight=1)
            ttk.Label(form_frame, text=label).grid(row=row, column=col*2, padx=5, pady=5, sticky="w")
            entry = None
            if label == "Cliente:":
                entry = ttk.Combobox(form_frame, width=20, state="readonly")
            elif label == "Mes:":
                entry = ttk.Combobox(form_frame, width=20, state="readonly", values=["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"])
            elif label == "Cuenta:":
                entry = ttk.Combobox(form_frame, width=20, state="readonly", values=["BOFA", "Banesco", "Efectivo"])
            else:
                entry = ttk.Entry(form_frame, width=22)
            
            entry.grid(row=row, column=col*2+1, padx=5, pady=5, sticky="we")
            self.ingreso_entries[label.lower().replace(":", "").replace("ó", "o")] = entry

        form_frame.grid_columnconfigure(1, weight=1)
        form_frame.grid_columnconfigure(3, weight=1)
        form_frame.bind("<Configure>", lambda e: form_canvas.configure(scrollregion=form_canvas.bbox("all")))

        # Treeview para mostrar ingresos
        tree_frame = ttk.Frame(self.ingresos_frame)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        tree_scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal")
        
        columns = ("ID", "Cliente", "Fecha", "Mes", "Monto", "Agencia", "Descripción", "Cuenta", "Origen", "Destino")
        self.ingreso_tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                          yscrollcommand=tree_scrollbar_y.set, xscrollcommand=tree_scrollbar_x.set)
                                          
        tree_scrollbar_y.config(command=self.ingreso_tree.yview)
        tree_scrollbar_x.config(command=self.ingreso_tree.xview)
        
        tree_scrollbar_y.pack(side="right", fill="y")
        tree_scrollbar_x.pack(side="bottom", fill="x")

        columns_config = {
            "ID": 40, "Cliente": 120, "Fecha": 80, "Mes": 80, "Monto": 90, 
            "Agencia": 100, "Descripción": 200, "Cuenta": 80, "Origen": 80, "Destino": 80
        }
        for col, width in columns_config.items():
            self.ingreso_tree.heading(col, text=col)
            self.ingreso_tree.column(col, width=width, stretch=True)

        self.ingreso_tree.pack(fill="both", expand=True)
        self.ingreso_tree.bind("<<TreeviewSelect>>", lambda event, t=self.ingreso_tree, e=self.ingreso_entries: self.select_transaccion(event, t, e))

    def create_egresos_tab(self):
        # Frame superior para resumen, búsqueda y botones de acción
        resumen_frame = ttk.LabelFrame(self.egresos_frame, text="Resumen, Búsqueda y Acciones", padding="10")
        resumen_frame.pack(fill="x", expand="yes", padx=20, pady=5)
        
        # Búsqueda y Saldo
        ttk.Label(resumen_frame, text="Buscar por Mes:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.egreso_buscar_mes_combo = ttk.Combobox(resumen_frame, width=15, state="readonly", values=["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"])
        self.egreso_buscar_mes_combo.grid(row=0, column=1, padx=5, pady=5)
        self.egreso_buscar_mes_combo.bind("<<ComboboxSelected>>", self.show_egreso_saldo_mensual)

        ttk.Label(resumen_frame, text="Buscar por Cuenta:").grid(row=0, column=2, padx=5, pady=5, sticky="w")
        self.egreso_buscar_cuenta_combo = ttk.Combobox(resumen_frame, width=15, state="readonly", values=["BOFA", "Banesco", "Efectivo"])
        self.egreso_buscar_cuenta_combo.grid(row=0, column=3, padx=5, pady=5)
        
        tk.Button(resumen_frame, text="Buscar", bg="#008CBA", fg="white", font=('Helvetica', 10, 'bold'), command=self.buscar_egresos).grid(row=0, column=4, padx=5, pady=5)

        self.egreso_saldo_mes_label = ttk.Label(resumen_frame, text="Saldo del mes: $0.00", font=("Helvetica", 12, "bold"))
        self.egreso_saldo_mes_label.grid(row=1, column=0, columnspan=2, padx=20, pady=5, sticky="w")
        
        # Botones de acción en la zona de resumen
        btn_frame = ttk.Frame(resumen_frame)
        btn_frame.grid(row=2, column=0, columnspan=5, pady=5)
        tk.Button(btn_frame, text="Guardar Egreso", bg="#4CAF50", fg="white", font=('Helvetica', 10, 'bold'), command=lambda: self.save_transaccion("egreso", self.egreso_entries)).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Actualizar Egreso", bg="#2196F3", fg="white", font=('Helvetica', 10, 'bold'), command=lambda: self.update_transaccion("egreso", self.egreso_entries)).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Eliminar Egreso", bg="#F44336", fg="white", font=('Helvetica', 10, 'bold'), command=lambda: self.delete_transaccion("egreso")).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Limpiar Formulario", bg="#FFC107", fg="black", font=('Helvetica', 10, 'bold'), command=lambda: self.clear_transaccion_form(self.egreso_entries)).pack(side="left", padx=5)
        
        # Botón para exportar egresos
        tk.Button(resumen_frame, text="Exportar a CSV", bg="#32CD32", fg="white", font=('Helvetica', 10, 'bold'), command=self.exportar_egresos).grid(row=1, column=2, columnspan=3, padx=5, pady=5)

        # Frame para formulario de egresos con scrollbar
        form_container = ttk.LabelFrame(self.egresos_frame, text="Registrar/Editar Egreso", padding="10")
        form_container.pack(fill="both", expand=True, padx=20, pady=10)
        
        form_canvas = tk.Canvas(form_container, bg="#E1E1E1", highlightthickness=0)
        form_canvas.pack(side="left", fill="both", expand=True)

        form_scrollbar = ttk.Scrollbar(form_container, orient="vertical", command=form_canvas.yview)
        form_scrollbar.pack(side="right", fill="y")
        form_canvas.config(yscrollcommand=form_scrollbar.set)
        
        form_frame = ttk.Frame(form_canvas)
        form_canvas.create_window((0, 0), window=form_frame, anchor="nw")

        # Se omiten los campos de Origen y Destino
        labels = ["Cliente:", "Fecha:", "Monto:", "Agencia:", "Descripción:", "Mes:", "Cuenta:"]
        self.egreso_entries = {}
        for i, label in enumerate(labels):
            col = i % 2
            row = i // 2
            form_frame.grid_rowconfigure(row, weight=1)
            ttk.Label(form_frame, text=label).grid(row=row, column=col*2, padx=5, pady=5, sticky="w")
            entry = None
            if label == "Cliente:":
                entry = ttk.Combobox(form_frame, width=20, state="readonly")
            elif label == "Mes:":
                entry = ttk.Combobox(form_frame, width=20, state="readonly", values=["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"])
            elif label == "Cuenta:":
                entry = ttk.Combobox(form_frame, width=20, state="readonly", values=["BOFA", "Banesco", "Efectivo"])
            else:
                entry = ttk.Entry(form_frame, width=22)
            
            entry.grid(row=row, column=col*2+1, padx=5, pady=5, sticky="we")
            self.egreso_entries[label.lower().replace(":", "").replace("ó", "o")] = entry
        
        form_frame.grid_columnconfigure(1, weight=1)
        form_frame.grid_columnconfigure(3, weight=1)
        form_frame.bind("<Configure>", lambda e: form_canvas.configure(scrollregion=form_canvas.bbox("all")))

        # Treeview para mostrar egresos
        tree_frame = ttk.Frame(self.egresos_frame)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        tree_scrollbar_y = ttk.Scrollbar(tree_frame, orient="vertical")
        tree_scrollbar_x = ttk.Scrollbar(tree_frame, orient="horizontal")
        
        columns = ("ID", "Cliente", "Fecha", "Mes", "Monto", "Agencia", "Descripción", "Cuenta")
        self.egreso_tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                        yscrollcommand=tree_scrollbar_y.set, xscrollcommand=tree_scrollbar_x.set)
                                        
        tree_scrollbar_y.config(command=self.egreso_tree.yview)
        tree_scrollbar_x.config(command=self.egreso_tree.xview)
        
        tree_scrollbar_y.pack(side="right", fill="y")
        tree_scrollbar_x.pack(side="bottom", fill="x")
        
        columns_config = {
            "ID": 40, "Cliente": 120, "Fecha": 80, "Mes": 80, "Monto": 90, 
            "Agencia": 100, "Descripción": 200, "Cuenta": 80
        }
        for col, width in columns_config.items():
            self.egreso_tree.heading(col, text=col)
            self.egreso_tree.column(col, width=width, stretch=True)
            
        self.egreso_tree.pack(fill="both", expand=True)
        self.egreso_tree.bind("<<TreeviewSelect>>", lambda event, t=self.egreso_tree, e=self.egreso_entries: self.select_transaccion(event, t, e))

    def get_clientes_map(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, nombre FROM clientes")
        return {nombre: id_ for id_, nombre in cursor.fetchall()}

    def update_cliente_dropdowns(self):
        cliente_nombres = sorted(list(self.get_clientes_map().keys()))
        self.ingreso_entries['cliente']['values'] = cliente_nombres
        self.egreso_entries['cliente']['values'] = cliente_nombres
        self.search_cliente_combo['values'] = cliente_nombres

    def save_transaccion(self, tipo, entries):
        cliente_nombre = entries['cliente'].get()
        fecha_str = entries['fecha'].get()
        monto_str = entries['monto'].get()
        mes = entries['mes'].get()
        cuenta = entries['cuenta'].get()
        agencia = entries['agencia'].get()
        descripcion = entries['descripcion'].get()
        
        origen = entries.get('origen', tk.StringVar()).get()
        destino = entries.get('destino', tk.StringVar()).get()

        if not all([cliente_nombre, fecha_str, monto_str, mes, cuenta]):
            messagebox.showerror("Error", "Los campos Cliente, Fecha, Monto, Mes y Cuenta son obligatorios.")
            return

        try:
            monto = float(monto_str)
            if tipo == 'egreso':
                monto = -monto
            datetime.strptime(fecha_str, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Error", "El monto debe ser un número válido y la fecha en formato YYYY-MM-DD.")
            return

        data = (
            self.get_clientes_map().get(cliente_nombre), tipo, fecha_str, mes, agencia,
            descripcion, origen, destino, monto, cuenta
        )
        cursor = self.conn.cursor()
        cursor.execute("INSERT INTO transacciones (cliente_id, tipo, fecha, mes, agencia, descripcion, origen, destino, monto, cuenta) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", data)
        self.conn.commit()
        messagebox.showinfo("Éxito", f"{tipo.capitalize()} guardado correctamente.")
        (self.load_ingresos if tipo == 'ingreso' else self.load_egresos)()
        self.clear_transaccion_form(entries)

    def update_transaccion(self, tipo, entries):
        tree = self.ingreso_tree if tipo == 'ingreso' else self.egreso_tree
        selected_item = tree.selection()
        if not selected_item:
            messagebox.showerror("Error", f"Seleccione un {tipo} para actualizar.")
            return
        id_transaccion = tree.item(selected_item, "values")[0]
        try:
            monto = float(entries['monto'].get())
            if tipo == 'egreso':
                monto = -monto
        except ValueError:
            messagebox.showerror("Error", "El monto debe ser un número.")
            return
            
        origen = entries.get('origen', tk.StringVar()).get()
        destino = entries.get('destino', tk.StringVar()).get()

        data = (
            self.get_clientes_map().get(entries['cliente'].get()), entries['fecha'].get(), entries['mes'].get(), entries['agencia'].get(),
            entries['descripcion'].get(), origen, destino, monto, entries['cuenta'].get(), id_transaccion
        )
        cursor = self.conn.cursor()
        cursor.execute("UPDATE transacciones SET cliente_id=?, fecha=?, mes=?, agencia=?, descripcion=?, origen=?, destino=?, monto=?, cuenta=? WHERE id=?", data)
        self.conn.commit()
        messagebox.showinfo("Éxito", f"{tipo.capitalize()} actualizado.")
        (self.load_ingresos if tipo == 'ingreso' else self.load_egresos)()
        self.clear_transaccion_form(entries)

    def delete_transaccion(self, tipo):
        tree = self.ingreso_tree if tipo == 'ingreso' else self.egreso_tree
        selected_item = tree.selection()
        if not selected_item:
            messagebox.showerror("Error", f"Seleccione un {tipo} para eliminar.")
            return
        if not messagebox.askyesno("Confirmar", f"¿Está seguro de que desea eliminar este {tipo}?"):
            return
        id_transaccion = tree.item(selected_item, "values")[0]
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM transacciones WHERE id=?", (id_transaccion,))
        self.conn.commit()
        messagebox.showinfo("Éxito", f"{tipo.capitalize()} eliminado.")
        if tipo == 'ingreso':
            self.load_ingresos()
            self.clear_transaccion_form(self.ingreso_entries)
        else:
            self.load_egresos()
            self.clear_transaccion_form(self.egreso_entries)

    def select_transaccion(self, event, tree, entries):
        selected_item = tree.selection()
        if selected_item:
            self.clear_transaccion_form(entries, deselect=False)
            values = tree.item(selected_item, "values")
            
            entries['cliente'].set(values[1])
            entries['fecha'].insert(0, values[2])
            entries['mes'].set(values[3])
            
            monto_display = abs(float(values[4]))
            entries['monto'].insert(0, monto_display)

            entries['agencia'].insert(0, values[5])
            entries['descripcion'].insert(0, values[6])
            entries['cuenta'].set(values[7])
            
            if 'origen' in entries and 'destino' in entries:
                entries['origen'].insert(0, values[8])
                entries['destino'].insert(0, values[9])

    def clear_transaccion_form(self, entries, deselect=True):
        for entry in entries.values():
            if isinstance(entry, (ttk.Entry, tk.Entry)):
                entry.delete(0, tk.END)
            elif isinstance(entry, ttk.Combobox):
                entry.set('')
        if deselect:
            if self.ingreso_tree.selection():
                self.ingreso_tree.selection_remove(self.ingreso_tree.selection())
            if self.egreso_tree.selection():
                self.egreso_tree.selection_remove(self.egreso_tree.selection())

    def load_transacciones(self, tipo, mes=None, cuenta=None):
        tree = self.ingreso_tree if tipo == 'ingreso' else self.egreso_tree
        for i in tree.get_children():
            tree.delete(i)
        
        columns_to_select = "t.id, c.nombre, t.fecha, t.mes, t.monto, t.agencia, t.descripcion, t.cuenta, t.origen, t.destino"
        
        query = f"SELECT {columns_to_select} FROM transacciones t JOIN clientes c ON t.cliente_id = c.id WHERE t.tipo = ?"
        params = [tipo]
        
        if mes:
            query += " AND t.mes = ?"
            params.append(mes)
        
        if cuenta:
            query += " AND t.cuenta = ?"
            params.append(cuenta)
        
        query += " ORDER BY t.fecha DESC"
        
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        for row in cursor.fetchall():
            tree.insert("", "end", values=row)

    def load_ingresos(self):
        self.load_transacciones('ingreso')

    def load_egresos(self):
        self.load_transacciones('egreso')
        self.update_cliente_dropdowns()

    def show_ingreso_saldo_mensual(self, event=None):
        mes_seleccionado = self.ingreso_buscar_mes_combo.get()
        if not mes_seleccionado:
            self.ingreso_saldo_mes_label.config(text="Saldo del mes: $0.00")
            self.load_ingresos()
            return
        
        cursor = self.conn.cursor()
        cursor.execute("SELECT SUM(monto) FROM transacciones WHERE tipo = 'ingreso' AND mes = ?", (mes_seleccionado,))
        ingresos_mes = cursor.fetchone()[0] or 0
        
        self.ingreso_saldo_mes_label.config(text=f"Saldo del mes: ${ingresos_mes:,.2f}")
        self.load_transacciones('ingreso', mes=mes_seleccionado)
        
    def show_egreso_saldo_mensual(self, event=None):
        mes_seleccionado = self.egreso_buscar_mes_combo.get()
        if not mes_seleccionado:
            self.egreso_saldo_mes_label.config(text="Saldo del mes: $0.00")
            self.load_egresos()
            return

        cursor = self.conn.cursor()
        cursor.execute("SELECT SUM(monto) FROM transacciones WHERE tipo = 'egreso' AND mes = ?", (mes_seleccionado,))
        egresos_mes = cursor.fetchone()[0] or 0
        
        self.egreso_saldo_mes_label.config(text=f"Saldo del mes: ${abs(egresos_mes):,.2f}")
        self.load_transacciones('egreso', mes=mes_seleccionado)

    def buscar_ingresos(self):
        mes = self.ingreso_buscar_mes_combo.get()
        cuenta = self.ingreso_buscar_cuenta_combo.get()
        if not cuenta:
            cuenta = None
        self.load_transacciones('ingreso', mes=mes, cuenta=cuenta)

    def buscar_egresos(self):
        mes = self.egreso_buscar_mes_combo.get()
        cuenta = self.egreso_buscar_cuenta_combo.get()
        if not cuenta:
            cuenta = None
        self.load_transacciones('egreso', mes=mes, cuenta=cuenta)

    def exportar_ingresos(self):
        mes_seleccionado = self.ingreso_buscar_mes_combo.get()
        if not mes_seleccionado:
            messagebox.showerror("Error", "Seleccione un mes para exportar los ingresos.")
            return
        
        self._exportar_transacciones('ingreso', mes_seleccionado)

    def exportar_egresos(self):
        mes_seleccionado = self.egreso_buscar_mes_combo.get()
        if not mes_seleccionado:
            messagebox.showerror("Error", "Seleccione un mes para exportar los egresos.")
            return

        self._exportar_transacciones('egreso', mes_seleccionado)

    def _exportar_transacciones(self, tipo, mes_seleccionado):
        filepath = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("Archivos CSV", "*.csv")],
            initialfile=f"{tipo}s_{mes_seleccionado}.csv",
            title="Guardar como"
        )
        if not filepath:
            return

        try:
            cursor = self.conn.cursor()
            
            if tipo == 'ingreso':
                columns_to_select = "t.id, c.nombre, t.fecha, t.mes, t.monto, t.agencia, t.descripcion, t.cuenta, t.origen, t.destino"
                headers = ["ID", "Cliente", "Fecha", "Mes", "Monto", "Agencia", "Descripcion", "Cuenta", "Origen", "Destino"]
            else:
                columns_to_select = "t.id, c.nombre, t.fecha, t.mes, t.monto, t.agencia, t.descripcion, t.cuenta"
                headers = ["ID", "Cliente", "Fecha", "Mes", "Monto", "Agencia", "Descripcion", "Cuenta"]

            cursor.execute(f"""
                SELECT {columns_to_select}
                FROM transacciones t 
                JOIN clientes c ON t.cliente_id = c.id 
                WHERE t.tipo = ? AND t.mes = ?
                ORDER BY t.fecha DESC
            """, (tipo, mes_seleccionado))
            
            transacciones = cursor.fetchall()
            
            if not transacciones:
                messagebox.showinfo("Información", f"No hay {tipo}s registrados para el mes de {mes_seleccionado}.")
                return

            with open(filepath, 'w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(headers)
                
                writer.writerows(transacciones)
            
            messagebox.showinfo("Éxito", f"Datos exportados a:\n{filepath}")

        except Exception as e:
            messagebox.showerror("Error", f"Ocurrió un error al exportar los datos: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = CrudApp(root)
    root.mainloop()

