import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog

import numpy as np
import pygame

from core_session import CoreSession


BASE_DIR = Path(
    getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
)
CORE_PATH = str(BASE_DIR / "runtime" / "mgba_libretro.dll")

WINDOW_SIZE = (1024, 720)
FILTER = "nearest"  # "nearest" — чёткие пиксели, "smooth" — сглаживание

KEY_BINDINGS = {
    pygame.K_z: 0,          # B
    pygame.K_a: 1,          # Y
    pygame.K_BACKSPACE: 2,   # Select
    pygame.K_RETURN: 3,      # Start
    pygame.K_UP: 4,
    pygame.K_DOWN: 5,
    pygame.K_LEFT: 6,
    pygame.K_RIGHT: 7,
    pygame.K_x: 8,           # A
    pygame.K_s: 9,           # X
    pygame.K_q: 10,          # L
    pygame.K_w: 11,          # R
}


def choose_rom():
    picker = tk.Tk()
    picker.withdraw()
    rom_path = filedialog.askopenfilename(
        title="Выберите GBA ROM",
        filetypes=[("GBA ROM", "*.gba"), ("Все файлы", "*.*")],
    )
    picker.destroy()
    return rom_path


def frame_to_surface(frame, size, pixel_format):
    width, height = size
    if not frame or width <= 0 or height <= 0:
        return None

    if pixel_format == 1:  # XRGB8888
        pixels = np.frombuffer(frame, dtype="<u4").reshape(height, width)
        rgb = np.empty((height, width, 3), dtype=np.uint8)
        rgb[:, :, 0] = (pixels >> 16) & 0xFF
        rgb[:, :, 1] = (pixels >> 8) & 0xFF
        rgb[:, :, 2] = pixels & 0xFF

    elif pixel_format == 0:  # 0RGB1555
        pixels = np.frombuffer(frame, dtype="<u2").reshape(height, width)
        rgb = np.empty((height, width, 3), dtype=np.uint8)
        rgb[:, :, 0] = (((pixels >> 10) & 31) * 255 // 31)
        rgb[:, :, 1] = (((pixels >> 5) & 31) * 255 // 31)
        rgb[:, :, 2] = ((pixels & 31) * 255 // 31)

    elif pixel_format == 2:  # RGB565
        pixels = np.frombuffer(frame, dtype="<u2").reshape(height, width)
        rgb = np.empty((height, width, 3), dtype=np.uint8)
        rgb[:, :, 0] = (((pixels >> 11) & 31) * 255 // 31)
        rgb[:, :, 1] = (((pixels >> 5) & 63) * 255 // 63)
        rgb[:, :, 2] = ((pixels & 31) * 255 // 31)

    else:
        return None

    return pygame.surfarray.make_surface(rgb.swapaxes(0, 1))


def main():
    rom_path = sys.argv[1] if len(sys.argv) > 1 else choose_rom()
    if not rom_path:
        return

    if not Path(rom_path).is_file():
        raise FileNotFoundError(f"ROM не найден: {rom_path}")

    pygame.init()
    session = None

    try:
        session = CoreSession(CORE_PATH, rom_path)

        pygame.display.set_caption("Crash Bandicoot XS")
        screen = pygame.display.set_mode(WINDOW_SIZE)
        clock = pygame.time.Clock()
        running = True

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            held = pygame.key.get_pressed()
            session.buttons = {
                button_id
                for key, button_id in KEY_BINDINGS.items()
                if held[key]
            }

            session.run_frame()

            image = frame_to_surface(
                session.frame,
                session.frame_size,
                session.pixel_format,
            )

            if image is not None:
                window_w, window_h = screen.get_size()
                source_w, source_h = image.get_size()

                factor = min(
                    window_w / source_w,
                    window_h / source_h,
                )
                output_size = (
                    max(1, int(source_w * factor)),
                    max(1, int(source_h * factor)),
                )

                if FILTER == "smooth":
                    image = pygame.transform.smoothscale(image, output_size)
                else:
                    image = pygame.transform.scale(image, output_size)

                screen.fill((0, 0, 0))
                x = (window_w - output_size[0]) // 2
                y = (window_h - output_size[1]) // 2
                screen.blit(image, (x, y))
                pygame.display.flip()

            clock.tick(60)

    finally:
        if session is not None:
            session.close()
        pygame.quit()


if __name__ == "__main__":
    main()
