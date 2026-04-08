"""
Framework espacial 3D basado en lectura de memoria no intrusiva (64-bit).
"""

from spatial_framework.memory_engine import (
    AOBScanner,
    PatternSpec,
    resolve_rip_relative,
    safe_read_bytes,
    safe_read_i32,
    safe_read_f32,
    safe_read_u32,
    safe_read_u64,
)
from spatial_framework.projection import Matrix4x4, Vector3, world_to_screen
from spatial_framework.entity_stream import (
    EntityLayout,
    iter_entities_stride,
    read_m_h_player_pawn_handle,
    resolve_entity_by_index,
    resolve_entity_pointer_from_list,
    resolve_pawn_from_controller_handle,
    resolve_pawn_pointer_via_entity_list,
)

__all__ = [
    "AOBScanner",
    "PatternSpec",
    "resolve_rip_relative",
    "safe_read_bytes",
    "safe_read_i32",
    "safe_read_f32",
    "safe_read_u32",
    "safe_read_u64",
    "Matrix4x4",
    "Vector3",
    "world_to_screen",
    "EntityLayout",
    "iter_entities_stride",
    "read_m_h_player_pawn_handle",
    "resolve_entity_by_index",
    "resolve_entity_pointer_from_list",
    "resolve_pawn_from_controller_handle",
    "resolve_pawn_pointer_via_entity_list",
]
