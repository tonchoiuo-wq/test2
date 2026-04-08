"""
Pawn Bridge (64-bit): Controller vía EntityList → m_hPlayerPawn → Pawn vía EntityList → datos en Pawn.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Iterator

import pymem

from spatial_framework.memory_engine import (
    safe_read_bytes,
    safe_read_i32,
    safe_read_u32,
    safe_read_u64,
)
from spatial_framework.projection import Vector3


@dataclass(frozen=True)
class EntityLayout:
    """Offsets client_dll: handle en Controller; origen/salud/equipo solo en Pawn."""

    offset_m_h_player_pawn: int
    offset_m_v_old_origin: int
    offset_m_i_health: int
    offset_m_i_team_num: int


@dataclass(frozen=True)
class EntitySnapshot:
    position: Vector3
    health: int
    team_id: int
    remote_address: int


def _entry_index(i: int) -> int:
    return (i & 0x7FFF) >> 9


def resolve_entity_pointer_from_list(
    pm: pymem.Pymem, list_base: int, entity_index: int
) -> int | None:
    """
    Pasos A / C: puntero de entidad desde la base de lista resuelta (dwEntityList → puntero).
    Índice de entrada: (entity_index & 0x7FFF) >> 9; chunk en list_base + 8*entry + 16.
    """
    try:
        idx = entity_index & 0x7FFF
        ei = _entry_index(idx)
        chunk_address = list_base + (8 * ei) + 16
        entry_ptr = safe_read_u64(pm, chunk_address)
        if entry_ptr is None or entry_ptr == 0:
            return None
        entity = entry_ptr + 120 * (idx & 0x1FF)
        return entity if entity != 0 else None
    except Exception:
        return None


def read_m_h_player_pawn_handle(
    pm: pymem.Pymem, controller_ptr: int, layout: EntityLayout
) -> int | None:
    """Paso B: CHandle (uint32) en el Controller."""
    try:
        if controller_ptr == 0:
            return None
        return safe_read_u32(pm, controller_ptr + layout.offset_m_h_player_pawn)
    except Exception:
        return None


def resolve_pawn_pointer_via_entity_list(
    pm: pymem.Pymem, list_base: int, pawn_handle: int
) -> int | None:
    """
    Paso C: mismo esquema de niveles que A; el handle aporta el índice (handle & 0x7FFF).
    """
    if pawn_handle == 0 or pawn_handle == 0xFFFFFFFF:
        return None
    idx = pawn_handle & 0x7FFF
    return resolve_entity_pointer_from_list(pm, list_base, idx)


def _read_pawn_position_and_meta(
    pm: pymem.Pymem, pawn_ptr: int, layout: EntityLayout
) -> tuple[Vector3, int, int] | None:
    """Paso D: solo desde la dirección del Pawn."""
    pos = _safe_read_vec3(pm, pawn_ptr + layout.offset_m_v_old_origin)
    hp = safe_read_i32(pm, pawn_ptr + layout.offset_m_i_health)
    team = safe_read_i32(pm, pawn_ptr + layout.offset_m_i_team_num)
    if pos is None or hp is None or team is None:
        return None
    return pos, hp, team


def _safe_read_vec3(pm: pymem.Pymem, address: int) -> Vector3 | None:
    raw = safe_read_bytes(pm, address, 12)
    if raw is None:
        return None
    try:
        x, y, z = struct.unpack("<3f", raw)
        return Vector3(x, y, z)
    except struct.error:
        return None


# Compatibilidad con código que resolvía solo por índice
def resolve_entity_by_index(
    pm: pymem.Pymem, list_base: int, index: int
) -> int | None:
    return resolve_entity_pointer_from_list(pm, list_base, index)


def resolve_pawn_from_controller_handle(
    pm: pymem.Pymem, list_base: int, pawn_handle: int
) -> int | None:
    return resolve_pawn_pointer_via_entity_list(pm, list_base, pawn_handle)


def iter_entities_stride(
    pm: pymem.Pymem,
    list_base: int,
    max_entities: int,
    layout: EntityLayout,
    *,
    local_pawn_ptr: int | None = None,
) -> Iterator[EntitySnapshot]:
    """
    Por slot i: A → Controller; B → m_hPlayerPawn; C → Pawn; D → m_vOldOrigin + m_iHealth (+ team).
    """
    if list_base == 0:
        return
    if max_entities <= 0:
        return
    for i in range(1, max_entities + 1):
        try:
            controller_ptr = resolve_entity_pointer_from_list(pm, list_base, i)
            if controller_ptr is None or controller_ptr == 0:
                continue

            pawn_handle = read_m_h_player_pawn_handle(pm, controller_ptr, layout)
            if pawn_handle is None:
                continue

            pawn_ptr = resolve_pawn_pointer_via_entity_list(
                pm, list_base, pawn_handle
            )
            if pawn_ptr is None or pawn_ptr == 0:
                continue
            if local_pawn_ptr and pawn_ptr == local_pawn_ptr:
                continue

            meta = _read_pawn_position_and_meta(pm, pawn_ptr, layout)
            if meta is None:
                continue
            pos, hp, team = meta

            yield EntitySnapshot(
                position=pos,
                health=hp,
                team_id=team,
                remote_address=pawn_ptr,
            )
        except Exception:
            continue


def read_view_matrix_bytes(pm: pymem.Pymem, address: int) -> bytes | None:
    """64 bytes: matriz de vista 4×4 (16 floats) desde dwViewMatrix."""
    return safe_read_bytes(pm, address, 16 * 4)
