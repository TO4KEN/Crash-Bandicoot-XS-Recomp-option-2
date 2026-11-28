import ctypes
import os
from pathlib import Path


class CoreLoadError(RuntimeError):
    pass


class LibretroCore:
    REQUIRED_EXPORTS = (
        "retro_api_version",
        "retro_init",
        "retro_deinit",
        "retro_set_environment",
        "retro_set_video_refresh",
        "retro_set_audio_sample",
        "retro_set_audio_sample_batch",
        "retro_set_input_poll",
        "retro_set_input_state",
        "retro_load_game",
        "retro_run",
        "retro_unload_game",
    )

    def __init__(self):
        self.library = None
        self._dll_directory = None
        self.functions = {}

    def load(self, library_path):
        path = Path(library_path)

        if not path.is_file():
            raise CoreLoadError(f"Файл ядра не найден:\n{path}")

        try:
            # Windows: добавляем папку DLL, чтобы ядро могло найти свои зависимости.
            if os.name == "nt" and hasattr(os, "add_dll_directory"):
                self._dll_directory = os.add_dll_directory(str(path.parent))

            self.library = ctypes.CDLL(str(path))
        except OSError as error:
            raise CoreLoadError(f"Не удалось загрузить библиотеку:\n{error}") from error

        missing = [
            name for name in self.REQUIRED_EXPORTS
            if not hasattr(self.library, name)
        ]
        if missing:
            self.close()
            raise CoreLoadError(
                "Это не похоже на совместимое libretro-ядро. "
                "Не найдены функции: " + ", ".join(missing)
            )

        self.functions = {
            name: getattr(self.library, name)
            for name in self.REQUIRED_EXPORTS
        }

        self.functions["retro_api_version"].restype = ctypes.c_uint
        self.functions["retro_init"].restype = None
        self.functions["retro_deinit"].restype = None

        version = self.functions["retro_api_version"]()
        if version != 1:
            self.close()
            raise CoreLoadError(
                f"Неожиданная версия libretro API: {version}"
            )

        return version

    def close(self):
        # ctypes не предоставляет безопасного универсального FreeLibrary
        # для всех платформ. Удаляем ссылки и закрываем каталог DLL.
        self.functions.clear()
        self.library = None

        if self._dll_directory is not None:
            self._dll_directory.close()
            self._dll_directory = None
