#!/usr/bin/env python3
"""Unified CLI wrapper for the complete 30-asset SFX suite (Issue #11).

Delegates cleanly via subprocess to:
  - tools/build_sfx_combat.py (13 combat, movement & critical-state SFX)
  - tools/build_sfx_world.py  (17 world, item, boss, UI & ambience SFX)

Examples:
  python tools/build_sfx_suite_br.py --list
  python tools/build_sfx_suite_br.py --only all
  python tools/build_sfx_suite_br.py --only combat
  python tools/build_sfx_suite_br.py --only world
  python tools/build_sfx_suite_br.py --only caldo_heal
  python tools/build_sfx_suite_br.py --only jump,caldo_heal,amb_moenda
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

TOOLS_DIR = Path(__file__).resolve().parent
COMBAT_SCRIPT = TOOLS_DIR / "build_sfx_combat.py"
WORLD_SCRIPT = TOOLS_DIR / "build_sfx_world.py"

# (canonical_key, filename, extra_aliases)
COMBAT_EVENTS: List[Tuple[str, str, List[str]]] = [
    ("jump", "sfx_jump.ogg", []),
    ("land_soft", "sfx_land_soft.ogg", []),
    ("player_damage", "sfx_player_damage.ogg", []),
    ("critical_alert", "sfx_critical_alert.ogg", []),
    ("heartbeat_low_hp", "sfx_heartbeat_low_hp.ogg", []),
    ("player_defeat", "sfx_player_defeat.ogg", []),
    ("throw_pastel", "sfx_throw_pastel.ogg", []),
    ("throw_pastel_forte", "sfx_throw_pastel_forte.ogg", []),
    ("pastel_hit", "sfx_pastel_hit.ogg", []),
    ("faminto_saciado", "sfx_faminto_saciado.ogg", []),
    ("throw_guarana", "sfx_throw_guarana.ogg", []),
    ("guarana_explode", "sfx_guarana_explode.ogg", []),
    ("tiozao_throw", "sfx_tiozao_throw.ogg", []),
]

WORLD_EVENTS: List[Tuple[str, str, List[str]]] = [
    ("poca_step", "sfx_poca_melada_step.ogg", ["poca_melada_step"]),
    ("caldo_heal", "sfx_caldo_heal.ogg", []),
    ("caldo_turbo", "sfx_caldo_turbo.ogg", []),
    ("pickup_guarana", "sfx_pickup_guarana.ogg", []),
    ("powerup_bandeja", "sfx_powerup_bandeja.ogg", []),
    ("meter_full", "sfx_meter_full.ogg", []),
    ("checkpoint_orelhao", "sfx_checkpoint_orelhao.ogg", ["orelhao"]),
    ("executivo_alert", "sfx_executivo_alert.ogg", []),
    ("boss_charge", "sfx_boss_charge.ogg", []),
    ("plate_throw", "sfx_plate_throw.ogg", []),
    ("plate_break", "sfx_plate_break.ogg", []),
    ("boss_shockwave", "sfx_boss_shockwave.ogg", []),
    ("ui_hover", "sfx_ui_hover.ogg", []),
    ("ui_click", "sfx_ui_click.ogg", []),
    ("ui_start_bell", "sfx_ui_start_bell.ogg", []),
    ("ui_pause", "sfx_ui_pause.ogg", []),
    ("amb_moenda", "amb_moenda_vitoria.ogg", ["amb_moenda_vitoria"]),
]


def _build_lookup() -> Dict[str, Tuple[str, str]]:
    """Map normalized token -> (group, canonical_key)."""
    lookup: Dict[str, Tuple[str, str]] = {}
    for group, entries in (("combat", COMBAT_EVENTS), ("world", WORLD_EVENTS)):
        for key, filename, aliases in entries:
            stem = filename[:-4] if filename.endswith(".ogg") else filename
            for token in (key, filename, stem, *aliases):
                lookup[token.lower()] = (group, key)
    return lookup


def _run_subprocess(cmd: List[str]) -> int:
    result = subprocess.run(cmd, check=False)
    return int(result.returncode)


def _print_list() -> None:
    print(f"Combat SFX ({len(COMBAT_EVENTS)}) -> {COMBAT_SCRIPT.name}:")
    for key, filename, _ in COMBAT_EVENTS:
        print(f"  {key:22s} -> {filename}")
    print(f"\nWorld / Items / Boss / UI / Ambience SFX ({len(WORLD_EVENTS)}) -> {WORLD_SCRIPT.name}:")
    for key, filename, _ in WORLD_EVENTS:
        print(f"  {key:22s} -> {filename}")
    print(f"\nTotal: {len(COMBAT_EVENTS) + len(WORLD_EVENTS)} assets.")


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Unified entry-point to build any or all 30 SFX/Ambience assets (Issue #11)."
    )
    parser.add_argument(
        "--only",
        default="all",
        help="Target group or event(s): 'all', 'combat', 'world', or event key(s)/filename(s) (comma-separated).",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all 30 supported SFX events grouped by builder script and exit.",
    )
    parser.add_argument(
        "--orelhao-src",
        type=Path,
        default=None,
        help="Optional path to Telebras Orelhao source MP3/WAV (forwarded to build_sfx_world.py).",
    )
    args = parser.parse_args(argv)

    if args.list:
        _print_list()
        return 0

    for script in (COMBAT_SCRIPT, WORLD_SCRIPT):
        if not script.exists():
            print(f"[ERRO] Builder script not found: {script}", file=sys.stderr)
            return 1

    lookup = _build_lookup()
    tokens = [tok.strip().lower() for tok in args.only.split(",") if tok.strip()]
    if not tokens:
        tokens = ["all"]

    run_all_combat = False
    run_all_world = False
    combat_targets: List[str] = []
    world_targets: List[str] = []

    for tok in tokens:
        if tok == "all":
            run_all_combat = True
            run_all_world = True
        elif tok == "combat":
            run_all_combat = True
        elif tok == "world":
            run_all_world = True
        elif tok in lookup:
            group, key = lookup[tok]
            if group == "combat":
                if key not in combat_targets:
                    combat_targets.append(key)
            else:
                if key not in world_targets:
                    world_targets.append(key)
        else:
            valid = ", ".join(
                ["all", "combat", "world"]
                + [k for k, _, _ in COMBAT_EVENTS]
                + [k for k, _, _ in WORLD_EVENTS]
            )
            print(f"[ERRO] Unknown event or group: '{tok}'.\nValid values: {valid}", file=sys.stderr)
            return 2

    if run_all_combat:
        rc = _run_subprocess([sys.executable, str(COMBAT_SCRIPT), "--only", "all"])
        if rc != 0:
            return rc
    else:
        for key in combat_targets:
            rc = _run_subprocess([sys.executable, str(COMBAT_SCRIPT), "--only", key])
            if rc != 0:
                return rc

    world_extra: List[str] = []
    if args.orelhao_src is not None:
        world_extra.extend(["--orelhao-src", str(args.orelhao_src)])

    if run_all_world:
        rc = _run_subprocess([sys.executable, str(WORLD_SCRIPT), "--only", "all", *world_extra])
        if rc != 0:
            return rc
    elif world_targets:
        rc = _run_subprocess(
            [sys.executable, str(WORLD_SCRIPT), "--only", ",".join(world_targets), *world_extra]
        )
        if rc != 0:
            return rc

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
