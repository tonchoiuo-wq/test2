"""
Motor de adquisición: pymem, escaneo AOB en módulos y resolución RIP-relative.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

import pymem
import pymem.pattern
import pymem.process


@dataclass(frozen=True)
class PatternSpec:
    """Patrón AOB y geometría de la instrucción para RIP-relative (x64)."""

    # Patrón como texto hex: bytes fijos en hex; wildcards como ?? o XX
    hex_pattern: str
    # Desplazamiento, en bytes desde el inicio del match, donde empiezan los 4 bytes rel32
    displacement_offset: int
    # Longitud total de la instrucción desde el inicio del match hasta el byte siguiente al último del rel32
    instruction_length: int


def _hex_pattern_to_regex_bytes(hex_pattern: str) -> bytes:
    """
    Convierte "48 8B 05 ?? ?? ?? ??" a patrón regex de bytes para pymem (wildcard = cualquier byte).
    """
    parts = hex_pattern.replace(",", " ").split()
    out = bytearray()
    for p in parts:
        p = p.strip().upper()
        if not p:
            continue
        if p in {"??", "?", "*", "XX"}:
            out.append(ord("."))
            continue
        out.extend(bytes.fromhex(p))
    return bytes(out)


def safe_read_bytes(pm: pymem.Pymem, address: int, size: int) -> bytes | None:
    try:
        if address == 0 or size <= 0:
            return None
        return pymem.memory.read_bytes(pm.process_handle, address, size)
    except Exception:
        return None


def safe_read_i32(pm: pymem.Pymem, address: int) -> int | None:
    raw = safe_read_bytes(pm, address, 4)
    if raw is None:
        return None
    try:
        return struct.unpack("<i", raw)[0]
    except struct.error:
        return None


def safe_read_f32(pm: pymem.Pymem, address: int) -> float | None:
    raw = safe_read_bytes(pm, address, 4)
    if raw is None:
        return None
    try:
        return struct.unpack("<f", raw)[0]
    except struct.error:
        return None


def safe_read_u64(pm: pymem.Pymem, address: int) -> int | None:
    raw = safe_read_bytes(pm, address, 8)
    if raw is None:
        return None
    try:
        return struct.unpack("<Q", raw)[0]
    except struct.error:
        return None


def safe_read_u32(pm: pymem.Pymem, address: int) -> int | None:
    raw = safe_read_bytes(pm, address, 4)
    if raw is None:
        return None
    try:
        return struct.unpack("<I", raw)[0]
    except struct.error:
        return None


def resolve_rip_relative(
    pm: pymem.Pymem,
    match_address: int,
    displacement_offset: int,
    instruction_length: int,
) -> int | None:
    """
    Resuelve destino = RIP + rel32, con RIP = match_address + instruction_length.
    displacement_offset es relativo al match_address (inicio de la instrucción encontrada).
    """
    try:
        disp_addr = match_address + displacement_offset
        rip = match_address + instruction_length
        rel = safe_read_i32(pm, disp_addr)
        if rel is None:
            return None
        return rip + rel
    except Exception:
        return None


class AOBScanner:
    """Escáner de patrones sobre el módulo client.dll (u otro) del proceso objetivo."""

    def __init__(self, pm: pymem.Pymem):
        self._pm = pm

    def find_in_module(self, module_name: str, spec: PatternSpec) -> int | None:
        try:
            module = pymem.process.module_from_name(self._pm.process_handle, module_name)
        except Exception:
            return None
        try:
            pat = _hex_pattern_to_regex_bytes(spec.hex_pattern)
            addr = pymem.pattern.pattern_scan_module(
                self._pm.process_handle,
                module,
                pat,
                return_multiple=False,
            )
            return addr
        except Exception:
            return None

    def resolve_rip_from_pattern(
        self, module_name: str, spec: PatternSpec
    ) -> int | None:
        match = self.find_in_module(module_name, spec)
        if match is None:
            return None
        return resolve_rip_relative(
            self._pm,
            match,
            spec.displacement_offset,
            spec.instruction_length,
        )
