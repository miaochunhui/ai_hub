#!/usr/bin/env python3
"""Tier registry for AIHub benchmark short names (smoke/fast/hard/sota, L0-L3)."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

TIERS_PATH = Path(__file__).resolve().parent / 'tiers.json'

class TierError(ValueError):
    pass

def load_registry(path: Path | str | None = None) -> dict[str, Any]:
    p = Path(path) if path else TIERS_PATH
    data = json.loads(p.read_text(encoding='utf-8'))
    if data.get('schema_version') != 'aihub.benchmark-tiers.v1':
        raise TierError('unexpected tier registry schema: ' + str(data.get('schema_version')))
    return data

def tiers_list(registry: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    reg = registry or load_registry()
    return list(reg.get('tiers', []))

def find_tier(name: str, registry: dict[str, Any] | None = None) -> dict[str, Any]:
    if not name:
        raise TierError('empty tier name')
    key = name.strip().lower()
    for tier in tiers_list(registry):
        names = {str(tier.get('name', '')).lower(), str(tier.get('level', '')).lower()}
        names.update(str(a).lower() for a in (tier.get('aliases') or []))
        if key in names:
            return tier
    raise TierError('unknown tier: ' + name + ' (known: ' + ', '.join(t['name'] for t in tiers_list(registry)) + ')')

def require_available(tier: dict[str, Any]) -> None:
    if tier.get('status') != 'available':
        raise TierError("tier '" + str(tier.get('name')) + "' is " + str(tier.get('status')) + ' (not yet built); available: ' + ', '.join(t['name'] for t in tiers_list() if t.get('status') == 'available'))

def available_tier_names() -> list[str]:
    return [t['name'] for t in tiers_list() if t.get('status') == 'available']

def print_tiers(registry: dict[str, Any] | None = None) -> None:
    reg = registry or load_registry()
    rows = []
    for t in tiers_list(reg):
        rows.append({'name': t.get('name'), 'level': t.get('level'), 'status': t.get('status'), 'benchmark_id': t.get('benchmark_id'), 'repeats': t.get('repeats'), 'per_episode_timeout_s': t.get('per_episode_timeout_s'), 'global_wall_cap_s': t.get('global_wall_cap_s'), 'description': t.get('description')})
    print(json.dumps({'family': reg.get('family'), 'updated': reg.get('updated'), 'tiers': rows}, ensure_ascii=False, indent=2))
