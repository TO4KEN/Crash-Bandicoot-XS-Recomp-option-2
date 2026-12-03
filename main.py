import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from AntiName import validate_rom_name
def validate_rom_name(rom_path):
rom_path = filedialog.askopenfilename()

if rom_path and validate_rom_name(rom_path):
    core_session.load_rom(rom_path)


class EmulatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("GBA Player")
        self.root.geometry("520x260")
        self.root.resizable(False, False)

        self.rom_path = tk.StringVar()
        self.scale = tk.IntVar(value=8)
        self.filter_name = tk.StringVar(value="nearest")

        tk.Label(root, text="GBA ROM (.gba):").pack(
            anchor="w", padx=16, pady=(16, 4)
        )

        row = tk.Frame(root)
        row.pack(fill="x", padx=16)

        tk.Entry(row, textvariable=self.rom_path).pack(
            side="left", fill="x", expand=True
        )
        tk.Button(row, text="Выбрать…", command=self.choose_rom).pack(
            side="left", padx=(8, 0)
        )

        options = tk.Frame(root)
        options.pack(anchor="w", padx=16, pady=16)

        tk.Label(options, text="Масштаб:").grid(row=0, column=0, sticky="w")
        tk.Spinbox(
            options,
            from_=1,
            to=8,
            width=5,
            textvariable=self.scale
        ).grid(row=0, column=1, padx=(8, 20))

        tk.Label(options, text="Фильтр:").grid(row=0, column=2, sticky="w")
        tk.OptionMenu(
            options,
            self.filter_name,
            "nearest",
            "linear"
        ).grid(row=0, column=3, padx=8)

        tk.Button(
            root,
            text="Запустить",
            width=18,
            command=self.start
        ).pack(pady=8)

        self.status = tk.Label(root, text="Ядро и видеовывод подключим далее.")
        self.status.pack(pady=4)

    def choose_rom(self):
        selected = filedialog.askopenfilename(
            title="Выбрать GBA ROM",
            filetypes=[("Game Boy Advance ROM", "*.gba"), ("Все файлы", "*.*")]
        )
        if selected:
            self.rom_path.set(selected)

    def start(self):
        rom = Path(self.rom_path.get())

        if not rom.is_file() or rom.suffix.lower() != ".gba":
            messagebox.showerror("ROM не выбран", "Выберите существующий файл .gba.")
            return

        self.status.config(
            text=f"Выбран ROM; масштаб {self.scale.get()}×, фильтр {self.filter_name.get()}."
        )
        messagebox.showinfo(
            "Часть 1 готова",
            "Окно и выбор ROM работают. Запуск игры появится после подключения ядра."
        )


if __name__ == "__main__":
    root = tk.Tk()
    EmulatorApp(root)
    root.mainloop()
session = CoreSession(core_path, rom_path)
display = GameDisplay(session.settings)
from display import Display

session = CoreSession(core_path, rom_path)
Display(session).run()
