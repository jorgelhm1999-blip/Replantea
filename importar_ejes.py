"""Selección visual de ejes para añadir a un proyecto abierto."""
import tkinter as tk
from tkinter import ttk
from proyecto import import_candidates


class ImportAxesDialog:
    def __init__(self, parent, existing, incoming):
        self.window = tk.Toplevel(parent)
        self.window.title('Añadir ejes al proyecto')
        self.window.geometry('980x620')
        self.window.transient(parent)
        self.result = []
        self.candidates = import_candidates(existing, incoming)
        self.axes = {axis.handle: axis for axis, _ in self.candidates}
        self.duplicates = {axis.handle for axis, duplicate in self.candidates if duplicate}
        self.chosen = set(self.axes) - self.duplicates
        ttk.Label(self.window, text='Los ejes elegidos se añadirán al final. Los ejes actuales conservan su orden.',
                  padding=12).pack(anchor='w')
        pan = ttk.Panedwindow(self.window, orient='horizontal')
        pan.pack(fill='both', expand=True, padx=12)
        left, right = ttk.Frame(pan), ttk.Frame(pan)
        pan.add(left, weight=2)
        pan.add(right, weight=3)
        self.tree = ttk.Treeview(left, columns=('use', 'name', 'layer', 'length', 'status'),
                                 show='headings', selectmode='extended')
        for key, title, width in [('use', 'Añadir', 48), ('name', 'Eje', 60), ('layer', 'Capa', 100),
                                  ('length', 'Longitud', 85), ('status', 'Estado', 100)]:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor='center')
        scrollbar = ttk.Scrollbar(left, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        self.tree.pack(fill='both', expand=True)
        self.tree.tag_configure('duplicate', foreground='#7b8791')
        for axis, duplicate in self.candidates:
            self.tree.insert('', 'end', iid=axis.handle, tags=('duplicate',) if duplicate else (),
                             values=('No' if duplicate else 'Sí', axis.name, axis.layer,
                                     f'{axis.length:.3f}', 'Ya cargado' if duplicate else 'Nuevo'))
        self.tree.bind('<Double-1>', lambda event: self.toggle())
        self.tree.bind('<space>', lambda event: self.toggle())
        self.tree.bind('<<TreeviewSelect>>', lambda event: self.draw())
        self.canvas = tk.Canvas(right, bg='#f4f8fb', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Configure>', lambda event: self.draw())
        bar = ttk.Frame(self.window, padding=12)
        bar.pack(fill='x')
        ttk.Button(bar, text='Activar / desactivar selección', command=self.toggle).pack(side='left')
        ttk.Button(bar, text='Todos los nuevos', command=lambda: self.choose_all(True)).pack(side='left', padx=4)
        ttk.Button(bar, text='Ninguno', command=lambda: self.choose_all(False)).pack(side='left')
        ttk.Button(bar, text='Cancelar', command=self.cancel).pack(side='right')
        self.accept_button = ttk.Button(bar, text='Añadir seleccionados', command=self.accept)
        self.accept_button.pack(side='right', padx=6)
        self.count = tk.StringVar()
        ttk.Label(self.window, textvariable=self.count, padding=(12, 0, 12, 12)).pack(anchor='w')
        self.window.bind('<Escape>', lambda event: self.cancel())
        self.window.protocol('WM_DELETE_WINDOW', self.cancel)
        self.update_count()
        self.window.grab_set()

    def update_count(self):
        self.count.set(f'{len(self.chosen)} ejes para añadir · {len(self.duplicates)} ya cargados o repetidos. Doble clic para elegir; seleccione una fila para resaltarla.')
        self.accept_button.configure(state='normal' if self.chosen else 'disabled')

    def toggle(self):
        for handle in self.tree.selection():
            if handle in self.duplicates:
                continue
            if handle in self.chosen:
                self.chosen.remove(handle)
            else:
                self.chosen.add(handle)
            self.tree.set(handle, 'use', 'Sí' if handle in self.chosen else 'No')
        self.update_count()
        self.draw()
        return 'break'

    def choose_all(self, value):
        self.chosen = set(self.axes) - self.duplicates if value else set()
        for handle in self.axes:
            self.tree.set(handle, 'use', 'Sí' if handle in self.chosen else 'No')
        self.update_count()
        self.draw()

    def draw(self):
        self.canvas.delete('all')
        points = [s.point(t) for a in self.axes.values() for s in a.segments for t in (0, .25, .5, .75, 1)]
        if not points:
            return
        x0, x1 = min(p[0] for p in points), max(p[0] for p in points)
        y0, y1 = min(p[1] for p in points), max(p[1] for p in points)
        w, h = max(100, self.canvas.winfo_width()), max(100, self.canvas.winfo_height())
        scale = .85 * min(w / max(1, x1-x0), h / max(1, y1-y0))
        selected = set(self.tree.selection())
        for axis in sorted(self.axes.values(), key=lambda a: a.handle in selected):
            color = '#f97316' if axis.handle in selected else ('#176b86' if axis.handle in self.chosen else '#bac4cc')
            for segment in axis.segments:
                count = max(2, int(abs(segment.sweep)*40))
                vertices = [segment.point(k/(count-1)) for k in range(count)]
                coords = [v for x, y in vertices for v in ((x-(x0+x1)/2)*scale+w/2, ((y0+y1)/2-y)*scale+h/2)]
                self.canvas.create_line(*coords, fill=color, width=4 if axis.handle in selected else 2)

    def accept(self):
        self.result = [axis.handle for axis, _ in self.candidates if axis.handle in self.chosen]
        self.window.destroy()

    def cancel(self):
        self.result = []
        self.window.destroy()

    def show(self):
        self.window.wait_window()
        return self.result
