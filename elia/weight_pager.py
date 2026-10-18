"""Bounded, synchronous GGUF MoE expert byte pager.

This module loads expert byte ranges from a GGUF file into a fixed slot pool.
It is a storage and residency prototype only: it does not dequantize tensors or
run model inference.
"""
from __future__ import annotations

import collections
import json
import os
import time
from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


@dataclass(frozen=True)
class ExpertSlice:
    layer: int
    expert: int
    name: str
    offset: int
    size: int
    tensor_type: str


class GGUFExpertManifest:
    """Build expert slices from the inventory emitted by gguf_inventory.py."""

    def __init__(self, inventory: Mapping[str, object]):
        self.inventory = inventory
        metadata = inventory.get("metadata")
        if not isinstance(metadata, Mapping):
            raise ValueError("inventory metadata must be an object")
        architecture = metadata.get("general.architecture")
        if architecture is None:
            architectures = [name for name in ("qwen2moe", "qwen3moe") if f"{name}.block_count" in metadata]
            if len(architectures) != 1:
                raise ValueError("inventory must identify a supported MoE architecture")
            architecture = architectures[0]
        if architecture not in ("qwen2moe", "qwen3moe"):
            raise ValueError(f"unsupported MoE architecture: {architecture}")
        self.architecture = architecture
        prefix = f"{self.architecture}."
        self.layers = int(metadata[f"{prefix}block_count"])
        self.experts = int(metadata[f"{prefix}expert_count"])
        self.top_k = int(metadata[f"{prefix}expert_used_count"])
        self._tensors = {str(t["name"]): t for t in inventory["tensors"]}
        self.slices: Dict[Tuple[int, int], Tuple[ExpertSlice, ...]] = {}
        for layer in range(self.layers):
            names = [
                f"blk.{layer}.ffn_down_exps.weight",
                f"blk.{layer}.ffn_gate_exps.weight",
                f"blk.{layer}.ffn_up_exps.weight",
            ]
            tensors = [self._tensors[n] for n in names]
            for expert in range(self.experts):
                parts = []
                for tensor in tensors:
                    total = int(tensor["bytes"])
                    if total <= 0 or total % self.experts:
                        raise ValueError(f"tensor is not evenly expert-sharded: {tensor['name']}")
                    size = total // self.experts
                    parts.append(ExpertSlice(
                        layer=layer,
                        expert=expert,
                        name=str(tensor["name"]),
                        offset=int(tensor["file_offset"]) + expert * size,
                        size=size,
                        tensor_type=str(tensor["type"]),
                    ))
                self.slices[(layer, expert)] = tuple(parts)

    @classmethod
    def load(cls, path: str) -> "GGUFExpertManifest":
        with open(path, "r", encoding="utf-8") as handle:
            return cls(json.load(handle))

    def expert_bytes(self, layer: int, expert: int) -> int:
        return sum(part.size for part in self.slices[(layer, expert)])

    def describe(self) -> Mapping[str, object]:
        one = self.slices[(0, 0)]
        return {
            "schema": "WeightResidencyMap.v1",
            "layers": self.layers,
            "experts": self.experts,
            "top_k": self.top_k,
            "parts_per_expert": len(one),
            "bytes_per_expert_per_layer": sum(part.size for part in one),
            "expert_tensor_names": [part.name for part in one],
            "tensor_types": [part.tensor_type for part in one],
            "total_routed_bytes": sum(self.expert_bytes(l, e) for l in range(self.layers) for e in range(self.experts)),
        }


@dataclass
class _Slot:
    key: Tuple[int, int]
    payload: bytearray
    loaded_at: float
    last_used: int


class ExpertPager:
    """Load only requested expert slices into a bounded in-memory slot pool."""

    def __init__(self, model_path: str, manifest: GGUFExpertManifest, capacity: int,
                 drop_file_cache: bool = False):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.model_path = model_path
        self.manifest = manifest
        self.capacity = capacity
        self.drop_file_cache = drop_file_cache
        self.fd = os.open(model_path, os.O_RDONLY)
        self.slots: Dict[int, "collections.OrderedDict[int, _Slot]"] = {layer: collections.OrderedDict() for layer in range(manifest.layers)}
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.bytes_read = 0
        self.reads = 0
        self._clock = 0

    def close(self) -> None:
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def __enter__(self) -> "ExpertPager":
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def _read_exact(self, offset: int, size: int) -> bytes:
        chunks = []
        remaining = size
        position = offset
        while remaining:
            chunk = os.pread(self.fd, remaining, position)
            if not chunk:
                raise EOFError(f"short read at {position}, {remaining} bytes remain")
            chunks.append(chunk)
            position += len(chunk)
            remaining -= len(chunk)
        self.reads += 1
        self.bytes_read += size
        if self.drop_file_cache and hasattr(os, "posix_fadvise"):
            os.posix_fadvise(self.fd, offset, size, os.POSIX_FADV_DONTNEED)
        return b"".join(chunks)

    def get(self, layer: int, expert: int) -> memoryview:
        key = (layer, expert)
        if key not in self.manifest.slices:
            raise KeyError(key)
        self._clock += 1
        layer_slots = self.slots[layer]
        slot = layer_slots.get(expert)
        if slot is not None:
            self.hits += 1
            slot.last_used = self._clock
            layer_slots.move_to_end(expert)
            return memoryview(slot.payload)
        self.misses += 1
        if len(layer_slots) >= self.capacity:
            layer_slots.popitem(last=False)
            self.evictions += 1
        payload = bytearray(self.manifest.expert_bytes(layer, expert))
        cursor = 0
        for part in self.manifest.slices[key]:
            data = self._read_exact(part.offset, part.size)
            payload[cursor:cursor + part.size] = data
            cursor += part.size
        layer_slots[expert] = _Slot(key, payload, time.monotonic(), self._clock)
        return memoryview(payload)

    def touch(self, requests: Iterable[Tuple[int, int]]) -> None:
        for layer, expert in requests:
            self.get(layer, expert)

    def stats(self) -> Mapping[str, object]:
        resident = sum(len(slot.payload) for layer_slots in self.slots.values() for slot in layer_slots.values())
        resident_slots = sum(len(layer_slots) for layer_slots in self.slots.values())
        return {
            "schema": "ExpertPager.v1",
            "capacity": self.capacity,
            "resident_slots": resident_slots,
            "capacity_per_layer": self.capacity,
            "layers_with_slots": sum(1 for layer_slots in self.slots.values() if layer_slots),
            "resident_bytes": resident,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": self.hits / (self.hits + self.misses) if self.hits + self.misses else 0.0,
            "evictions": self.evictions,
            "reads": self.reads,
            "bytes_read": self.bytes_read,
            "drop_file_cache": self.drop_file_cache,
        }
