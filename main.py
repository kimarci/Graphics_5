"""Лабораторная работа № 5. Попиксельные преобразования, вариант 18."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageOps, ImageTk


def increase_red(image):
    """Удвоить R при HSV-яркости max(R, G, B) ниже 25%."""
    pixels = bytes(
        value
        for r, g, b in image.getdata()
        for value in (2 * r if 4 * max(r, g, b) < 255 else r, g, b)
    )
    return Image.frombytes("RGB", image.size, pixels)


def hard_mix(first, second):
    """Обработать общую область от верхнего левого угла без масштабирования."""
    width = min(first.width, second.width)
    height = min(first.height, second.height)
    box = (0, 0, width, height)
    first_channels = first.crop(box).tobytes()
    second_channels = second.crop(box).tobytes()
    pixels = bytes(255 if a + b > 255 else 0
                   for a, b in zip(first_channels, second_channels))
    return Image.frombytes("RGB", (width, height), pixels)


def save_ppm(image, path):
    with open(path, "w", encoding="ascii", newline="\n") as output:
        output.write(f"P3\n{image.width} {image.height}\n255\n")
        for y in range(image.height):
            row = image.crop((0, y, image.width, y + 1)).tobytes()
            for start in range(0, len(row), 18):
                output.write(" ".join(map(str, row[start:start + 18])) + "\n")


class App:
    def __init__(self, root):
        self.root = root
        root.title("Лабораторная работа № 5 — вариант 18")
        root.geometry("1000x640")
        root.minsize(720, 520)
        self.images = [None] * 4
        self.previews = [None] * 4
        self.labels = []

        panel = ttk.Frame(root, padding=8)
        panel.pack(fill="both", expand=True)
        actions = [
            ("Открыть изображение 1", lambda: self.open_image(0)),
            ("Удвоить красный", self.transform),
            ("Сохранить преобразование", lambda: self.save_result(2)),
            ("Открыть изображение 2", lambda: self.open_image(1)),
            ("Жёсткое смешение", self.blend),
            ("Сохранить наложение", lambda: self.save_result(3)),
        ]
        controls = ttk.LabelFrame(panel, padding=5)
        controls.pack(fill="x")
        for index, (text, command) in enumerate(actions):
            ttk.Button(controls, text=text, command=command).grid(
                row=index // 3, column=index % 3, sticky="ew", padx=2, pady=2
            )

        self.status = tk.StringVar(value="Формат файлов: Netpbm PPM (P3). Порог яркости: 25%.")
        ttk.Label(panel, textvariable=self.status).pack(fill="x", pady=6)
        previews = ttk.Frame(panel)
        previews.pack(fill="both", expand=True)
        for index in range(2):
            previews.rowconfigure(index, weight=1, uniform="row")
            previews.columnconfigure(index, weight=1, uniform="column")
        names = (
            "Исходное изображение 1", "Исходное изображение 2",
            "Удвоение красного при яркости ниже 25%", "Наложение «Жёсткое смешение»",
        )
        for index, text in enumerate(names):
            frame = ttk.LabelFrame(previews, text=text, padding=4)
            frame.grid(row=index % 2, column=index // 2, sticky="nsew", padx=3, pady=3)
            label = tk.Label(frame, background="white", foreground="#555555",
                             text="Нет изображения")
            label.place(relwidth=1, relheight=1)
            label.bind("<Configure>", lambda event, slot=index: self.refresh(slot))
            self.labels.append(label)

    def put(self, slot, image):
        self.images[slot] = image
        self.refresh(slot)

    def refresh(self, slot):
        label = self.labels[slot]
        image = self.images[slot]
        if image is None:
            self.previews[slot] = None
            label.configure(image="", text="Нет изображения")
            return
        size = (max(1, label.winfo_width() - 6), max(1, label.winfo_height() - 6))
        preview = ImageOps.contain(image, size)
        self.previews[slot] = ImageTk.PhotoImage(preview)
        label.configure(image=self.previews[slot], text="")

    def open_image(self, slot):
        path = filedialog.askopenfilename(parent=self.root,
                                          filetypes=[("Netpbm PPM", "*.ppm")])
        if path:
            try:
                self.load(slot, path)
            except (OSError, ValueError) as error:
                messagebox.showerror("Ошибка чтения", str(error), parent=self.root)

    def load(self, slot, path):
        with Image.open(path) as source:
            if source.format != "PPM":
                raise ValueError("Ожидается изображение Netpbm.")
            image = source.convert("RGB")
        self.put(slot, image)
        if slot == 0:
            self.put(2, None)
        self.put(3, None)
        self.status.set(f"Загружено изображение {slot + 1}: {image.width} × {image.height}.")

    def transform(self):
        if self.images[0] is None:
            self.status.set("Откройте первое изображение.")
            return
        self.put(2, increase_red(self.images[0]))
        self.status.set("Красный канал удвоен для пикселей с яркостью ниже 25%.")

    def blend(self):
        if self.images[0] is None or self.images[1] is None:
            self.status.set("Откройте оба исходных изображения.")
            return
        result = hard_mix(self.images[0], self.images[1])
        self.put(3, result)
        self.status.set(f"Жёсткое смешение: {result.width} × {result.height}, общая область.")

    def save_result(self, slot):
        image = self.images[slot]
        if image is None:
            self.status.set("Сначала выполните обработку.")
            return
        name = "full_moon" if slot == 2 else "mountain_road"
        path = filedialog.asksaveasfilename(
            parent=self.root, defaultextension=".ppm",
            initialfile=f"lab5_variant18_{name}.ppm", filetypes=[("Netpbm PPM", "*.ppm")]
        )
        if path:
            try:
                save_ppm(image, path)
                self.status.set(f"Файл сохранён: {path}")
            except OSError as error:
                messagebox.showerror("Ошибка записи", str(error), parent=self.root)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
