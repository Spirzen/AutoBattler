"""Процедурные звуковые эффекты без внешних файлов."""

import array
import math
import pygame


class GameAudio:
    """Генератор и проигрыватель синтезированных SFX."""

    def __init__(self, sample_rate: int = 22050, enabled: bool = True):
        self.sample_rate = sample_rate
        self.enabled = enabled
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._volume = 0.45
        if enabled:
            try:
                if not pygame.mixer.get_init():
                    pygame.mixer.init(frequency=sample_rate, size=-16, channels=2, buffer=512)
                self._build_sounds()
            except pygame.error:
                self.enabled = False

    def _tone(self, freq: float, ms: int, volume: float = 0.3, wave: str = "sine",
              freq_end: float | None = None, decay: float = 0.35) -> pygame.mixer.Sound:
        n = max(1, int(self.sample_rate * ms / 1000))
        buf = array.array("h")
        for i in range(n):
            t = i / self.sample_rate
            f = freq if freq_end is None else freq + (freq_end - freq) * (i / n)
            attack = min(1.0, i / max(1, self.sample_rate * 0.008))
            release = max(0.0, 1.0 - max(0, i - n * (1 - decay)) / max(1, n * decay))
            env = attack * release
            phase = 2 * math.pi * f * t
            if wave == "sine":
                s = math.sin(phase)
            elif wave == "square":
                s = 1.0 if math.sin(phase) >= 0 else -1.0
            elif wave == "noise":
                s = math.sin(phase * 7.3) * math.sin(phase * 13.1)
            else:
                s = math.sin(phase)
            sample = int(32767 * volume * env * s)
            buf.append(sample)
            buf.append(sample)
        return pygame.mixer.Sound(buffer=buf)

    def _noise_burst(self, ms: int, volume: float = 0.2) -> pygame.mixer.Sound:
        import random
        n = max(1, int(self.sample_rate * ms / 1000))
        buf = array.array("h")
        for i in range(n):
            env = max(0.0, 1.0 - i / n)
            sample = int(32767 * volume * env * random.uniform(-1, 1))
            buf.append(sample)
            buf.append(sample)
        return pygame.mixer.Sound(buffer=buf)

    def _build_sounds(self):
        sr = self.sample_rate
        self._sounds = {
            "click": self._tone(880, 40, 0.15, "square"),
            "card": self._tone(520, 90, 0.2, "sine", freq_end=780),
            "attack": self._tone(180, 120, 0.35, "square", freq_end=80),
            "block": self._tone(320, 100, 0.25, "sine", freq_end=200),
            "heal": self._tone(440, 180, 0.2, "sine", freq_end=660),
            "enemy_hit": self._tone(120, 160, 0.35, "square", freq_end=60),
            "turn": self._tone(300, 80, 0.18, "sine", freq_end=420),
            "victory": self._tone(523, 200, 0.25, "sine"),
            "defeat": self._tone(220, 350, 0.3, "sine", freq_end=110),
            "boss": self._tone(110, 600, 0.35, "square", freq_end=55),
            "elite": self._tone(165, 400, 0.3, "sine", freq_end=220),
            "crit": self._noise_burst(80, 0.25),
        }
        # Victory arpeggio — три ноты подряд в одном буфере
        notes = [523, 659, 784, 1047]
        buf = array.array("h")
        note_ms = 130
        for freq in notes:
            n = int(sr * note_ms / 1000)
            for i in range(n):
                t = i / sr
                env = min(1.0, i / (sr * 0.01)) * max(0, 1 - (i - n * 0.6) / (n * 0.4))
                s = int(32767 * 0.22 * env * math.sin(2 * math.pi * freq * t))
                buf.append(s)
                buf.append(s)
        self._sounds["victory_fanfare"] = pygame.mixer.Sound(buffer=buf)

    def play(self, name: str, volume: float | None = None):
        if not self.enabled or name not in self._sounds:
            return
        snd = self._sounds[name]
        vol = volume if volume is not None else self._volume
        snd.set_volume(vol)
        snd.play()

    def set_volume(self, volume: float):
        self._volume = max(0.0, min(1.0, volume))
