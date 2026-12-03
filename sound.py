import ctypes

import numpy as np
import pygame


SAMPLE_RATE = 65536
CHANNELS = 2
BUFFER_SIZE = 512


class SoundOutput:
    def __init__(self):
        pygame.mixer.quit()
        pygame.mixer.init(
            frequency=SAMPLE_RATE,
            size=-16,
            channels=CHANNELS,
            buffer=BUFFER_SIZE,
        )

        actual_settings = pygame.mixer.get_init()
        print("Mixer settings:", actual_settings)

        pygame.mixer.set_num_channels(1)
        self.channel = pygame.mixer.Channel(0)

    def push(self, samples, frames):
        if not samples or frames <= 0:
            return 0

        try:
            sample_pointer = ctypes.cast(
                samples,
                ctypes.POINTER(ctypes.c_int16),
            )

            sample_count = frames * CHANNELS
            raw_samples = np.ctypeslib.as_array(
                sample_pointer,
                shape=(sample_count,),
            )

            audio = np.ascontiguousarray(
                raw_samples.reshape(frames, CHANNELS)
            )

            sound = pygame.mixer.Sound(buffer=audio.tobytes())

            if not self.channel.get_busy():
                self.channel.play(sound)
            elif self.channel.get_queue() is None:
                self.channel.queue(sound)

            return frames

        except (ValueError, TypeError, pygame.error) as error:
            print("Audio playback error:", error)
            return 0

    def close(self):
        if hasattr(self, "channel"):
            self.channel.stop()

        pygame.mixer.quit()
