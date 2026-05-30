"""Плавная анимация наведения для UI-элементов."""

import math


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_color(c1: tuple[int, ...], c2: tuple[int, ...], t: float) -> tuple[int, ...]:
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(min(len(c1), len(c2))))


def hover_val(value) -> float:
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    return max(0.0, min(1.0, float(value)))


class HoverAnimator:
    """Интерполирует 0→1 при наведении и 1→0 при уходе курсора."""

    SPEED = 14.0

    def __init__(self):
        self._current: dict[str, float] = {}
        self._target: dict[str, float] = {}

    def set(self, key: str, hovered: bool):
        self._target[key] = 1.0 if hovered else 0.0
        if key not in self._current:
            self._current[key] = 0.0

    def update(self, dt_ms: float):
        dt = dt_ms / 1000.0
        if dt <= 0:
            return
        alpha = 1.0 - math.exp(-self.SPEED * dt)
        for key, target in self._target.items():
            cur = self._current.get(key, 0.0)
            self._current[key] = cur + (target - cur) * alpha

    def get(self, key: str) -> float:
        return smoothstep(self._current.get(key, 0.0))

    def amount(self, key: str, hovered: bool, dt_ms: float = 32.0) -> float:
        """Установить цель и сразу шагнуть анимацию (для элементов с динамической вёрсткой)."""
        self.set(key, hovered)
        dt = dt_ms / 1000.0
        alpha = 1.0 - math.exp(-self.SPEED * dt)
        cur = self._current.get(key, 0.0)
        target = 1.0 if hovered else 0.0
        self._current[key] = cur + (target - cur) * alpha
        return smoothstep(self._current[key])
