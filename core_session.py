import ctypes
from pathlib import Path

from core_loader import LibretroCore
from sound import SoundOutput


RETRO_ENVIRONMENT_SET_PIXEL_FORMAT = 10

PIXEL_FORMATS = {
    0: ("0RGB1555", 2),
    1: ("XRGB8888", 4),
    2: ("RGB565", 2),
}


class GameInfo(ctypes.Structure):
    _fields_ = [
        ("path", ctypes.c_char_p),
        ("data", ctypes.c_void_p),
        ("size", ctypes.c_size_t),
        ("meta", ctypes.c_char_p),
    ]


EnvironmentCallback = ctypes.CFUNCTYPE(
    ctypes.c_bool, ctypes.c_uint, ctypes.c_void_p
)
VideoCallback = ctypes.CFUNCTYPE(
    None, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_size_t
)
AudioSampleCallback = ctypes.CFUNCTYPE(None, ctypes.c_int16, ctypes.c_int16)
AudioBatchCallback = ctypes.CFUNCTYPE(
    ctypes.c_size_t, ctypes.POINTER(ctypes.c_int16), ctypes.c_size_t
)
InputPollCallback = ctypes.CFUNCTYPE(None)
InputStateCallback = ctypes.CFUNCTYPE(
    ctypes.c_int16,
    ctypes.c_uint,
    ctypes.c_uint,
    ctypes.c_uint,
    ctypes.c_uint,
)


class CoreSession:
    def __init__(self, core_path, rom_path):
        self.core = LibretroCore()
        self.core.load(core_path)

        self.rom_path = Path(rom_path)
        if not self.rom_path.is_file():
            self.core.close()
            raise FileNotFoundError(f"ROM не найден: {self.rom_path}")

        self.pixel_format = None
        self.frame = None
        self.frame_size = (0, 0)
        self.buttons = set()

        self.initialized = False
        self.game_loaded = False

        self.sound = SoundOutput()

        # Храним ROM и байтовый путь, пока ядро работает.
        self.rom_buffer = ctypes.create_string_buffer(
            self.rom_path.read_bytes()
        )
        self.rom_path_bytes = str(self.rom_path).encode("utf-8")

        # Сохраняем callbacks в атрибутах, чтобы Python не удалил их.
        self.env_cb = EnvironmentCallback(self._environment)
        self.video_cb = VideoCallback(self._video_refresh)
        self.audio_cb = AudioSampleCallback(self._audio_sample)
        self.audio_batch_cb = AudioBatchCallback(self._audio_batch)
        self.input_poll_cb = InputPollCallback(self._input_poll)
        self.input_state_cb = InputStateCallback(self._input_state)

        functions = self.core.functions

        functions["retro_set_environment"].argtypes = [EnvironmentCallback]
        functions["retro_set_video_refresh"].argtypes = [VideoCallback]
        functions["retro_set_audio_sample"].argtypes = [AudioSampleCallback]
        functions["retro_set_audio_sample_batch"].argtypes = [
            AudioBatchCallback
        ]
        functions["retro_set_input_poll"].argtypes = [InputPollCallback]
        functions["retro_set_input_state"].argtypes = [InputStateCallback]

        functions["retro_set_environment"](self.env_cb)
        functions["retro_set_video_refresh"](self.video_cb)
        functions["retro_set_audio_sample"](self.audio_cb)
        functions["retro_set_audio_sample_batch"](self.audio_batch_cb)
        functions["retro_set_input_poll"](self.input_poll_cb)
        functions["retro_set_input_state"](self.input_state_cb)

        functions["retro_init"].argtypes = []
        functions["retro_init"].restype = None
        functions["retro_init"]()
        self.initialized = True

        self.game_info = GameInfo(
            self.rom_path_bytes,
            ctypes.cast(self.rom_buffer, ctypes.c_void_p),
            len(self.rom_buffer.raw) - 1,
            None,
        )

        functions["retro_load_game"].argtypes = [
            ctypes.POINTER(GameInfo)
        ]
        functions["retro_load_game"].restype = ctypes.c_bool

        loaded = functions["retro_load_game"](
            ctypes.byref(self.game_info)
        )
        if not loaded:
            self.close()
            raise RuntimeError("Ядро не смогло загрузить выбранный ROM.")

        self.game_loaded = True

        functions["retro_run"].argtypes = []
        functions["retro_run"].restype = None

    def _environment(self, command, data):
        if command == RETRO_ENVIRONMENT_SET_PIXEL_FORMAT and data:
            requested = ctypes.cast(
                data, ctypes.POINTER(ctypes.c_int)
            ).contents.value

            if requested not in PIXEL_FORMATS:
                return False

            self.pixel_format = requested
            return True

        return False

    def _video_refresh(self, data, width, height, pitch):
        if not data or width == 0 or height == 0:
            return

        if self.pixel_format not in PIXEL_FORMATS:
            return

        _, bytes_per_pixel = PIXEL_FORMATS[self.pixel_format]
        row_bytes = width * bytes_per_pixel
        source = ctypes.cast(data, ctypes.POINTER(ctypes.c_uint8))
        output = bytearray(row_bytes * height)

        for y in range(height):
            source_start = y * pitch
            target_start = y * row_bytes
            row = bytes(source[source_start:source_start + row_bytes])
            output[target_start:target_start + row_bytes] = row

        self.frame = bytes(output)
        self.frame_size = (width, height)

    def _audio_sample(self, left, right):
        # Ядро обычно передаёт звук пакетами через _audio_batch.
        pass

    def _audio_batch(self, samples, frames):
        if samples and frames > 0:
            self.sound.push(samples, frames)
        return frames

    def _input_poll(self):
        pass

    def _input_state(self, port, device, index, button_id):
        # RETRO_DEVICE_JOYPAD = 1; используем первый порт.
        if device != 1 or port != 0:
            return 0

        return int(button_id in self.buttons)

    def run_frame(self):
        self.core.functions["retro_run"]()

    def close(self):
        if getattr(self, "game_loaded", False):
            self.core.functions["retro_unload_game"]()
            self.game_loaded = False

        if getattr(self, "initialized", False):
            self.core.functions["retro_deinit"]()
            self.initialized = False

        if getattr(self, "sound", None) is not None:
            self.sound.close()

        if getattr(self, "core", None) is not None:
            self.core.close()
