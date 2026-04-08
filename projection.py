"""
Proyección 3D → 2D: matriz 4×4 (column-major típico en motores D3D) y world_to_screen.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Final

import pymem


@dataclass(frozen=True)
class Vector3:
    x: float
    y: float
    z: float


class Matrix4x4:
    """
    Matriz 4×4 en orden column-major (16 floats: col0, col1, col2, col3).
    Multiplicación efectiva: M * [x,y,z,1] como vector columna.
    """

    __slots__ = ("_m",)

    def __init__(self, floats: list[float] | tuple[float, ...]):
        if len(floats) != 16:
            raise ValueError("Se requieren 16 floats")
        self._m: list[float] = list(floats)

    @classmethod
    def from_process(
        cls, pm: pymem.Pymem, address: int
    ) -> Matrix4x4 | None:
        """Lee 64 bytes (16 floats) desde la dirección absoluta (p. ej. client + dwViewMatrix)."""
        try:
            raw = pymem.memory.read_bytes(pm.process_handle, address, 16 * 4)
            if len(raw) != 64:
                return None
            floats = struct.unpack("<16f", raw)
            return cls(floats)
        except Exception:
            return None

    @property
    def floats(self) -> tuple[float, ...]:
        return tuple(self._m)

    def transform_point(self, p: Vector3) -> tuple[float, float, float, float]:
        m = self._m
        x, y, z = p.x, p.y, p.z
        cx = x * m[0] + y * m[4] + z * m[8] + m[12]
        cy = x * m[1] + y * m[5] + z * m[9] + m[13]
        cz = x * m[2] + y * m[6] + z * m[10] + m[14]
        cw = x * m[3] + y * m[7] + z * m[11] + m[15]
        return cx, cy, cz, cw


_MIN_CLIP_W: Final[float] = 0.01


def world_to_screen(
    world: Vector3,
    view: Matrix4x4,
    screen_width: int,
    screen_height: int,
    *,
    min_clip_w: float = _MIN_CLIP_W,
) -> tuple[float, float] | None:
    """
    Proyecta usando la matriz 4×4 (64 B / 16 floats) de dwViewMatrix.
    Si el componente W homogéneo (clip) es < min_clip_w, devuelve None (evita artefactos / invertido).
    """
    cx, cy, cz, cw = view.transform_point(world)
    if cw < min_clip_w:
        return None
    inv_w = 1.0 / cw
    ndc_x = cx * inv_w
    ndc_y = cy * inv_w
    # ndc_z = cz * inv_w  # disponible si se necesita clipping adicional en profundidad
    sx = (ndc_x + 1.0) * 0.5 * float(screen_width)
    sy = (1.0 - ndc_y) * 0.5 * float(screen_height)
    return sx, sy
