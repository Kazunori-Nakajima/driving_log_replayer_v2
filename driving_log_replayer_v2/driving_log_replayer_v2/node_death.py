# Copyright (c) 2026 TIER IV.inc
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_IGNORE_PREFIXES: tuple[str, ...] = (
    "/node_death_monitor",
    "/driving_log_replayer_v2/",
)


def normalize_node_name(node_name: str) -> str:
    if not node_name.startswith("/"):
        return f"/{node_name}"
    return node_name


def should_ignore_node(node_name: str, ignore_nodes: list[str]) -> bool:
    normalized = normalize_node_name(node_name)
    for pattern in ignore_nodes:
        if normalized == normalize_node_name(pattern):
            return True
        if pattern.endswith("/") and normalized.startswith(normalize_node_name(pattern)):
            return True
    for prefix in DEFAULT_IGNORE_PREFIXES:
        if normalized.startswith(prefix):
            return True
    return False


def filter_node_names(node_names: list[str], ignore_nodes: list[str]) -> set[str]:
    return {
        normalize_node_name(name)
        for name in node_names
        if not should_ignore_node(name, ignore_nodes)
    }


def node_death_archive_dir(result_archive_path: str | Path) -> Path:
    return Path(result_archive_path).joinpath("node_death")


def node_death_events_path(result_archive_path: str | Path) -> Path:
    return node_death_archive_dir(result_archive_path).joinpath("events.jsonl")


def node_death_summary_path(result_archive_path: str | Path) -> Path:
    return node_death_archive_dir(result_archive_path).joinpath("summary.json")


def node_death_result_jsonl_path(result_archive_path: str | Path) -> Path:
    return Path(result_archive_path).joinpath("node_death_result.jsonl")


def append_event(result_archive_path: str | Path, event: dict[str, Any]) -> None:
    events_path = node_death_events_path(result_archive_path)
    events_path.parent.mkdir(parents=True, exist_ok=True)
    with events_path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event, ensure_ascii=False))
        file.write("\n")


def write_summary(result_archive_path: str | Path, summary: dict[str, Any]) -> None:
    summary_path = node_death_summary_path(result_archive_path)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    with summary_path.open("w", encoding="utf-8") as file:
        json.dump(summary, file, ensure_ascii=False, indent=2)


def load_summary(result_archive_path: str | Path) -> dict[str, Any] | None:
    summary_path = node_death_summary_path(result_archive_path)
    if not summary_path.exists():
        return None
    with summary_path.open(encoding="utf-8") as file:
        return json.load(file)


def build_result_payload(summary: dict[str, Any]) -> dict[str, Any]:
    dead_nodes: list[str] = summary.get("dead_nodes", [])
    success = len(dead_nodes) == 0
    if success:
        summary_text = "NoNodeDeath"
    else:
        summary_text = "NodeDeathDetected: " + ", ".join(dead_nodes)
    return {
        "Result": {"Success": success, "Summary": summary_text},
        "Stamp": {"System": summary.get("stopped_at", 0.0)},
        "Frame": {
            "node_death": {
                "dead_nodes": dead_nodes,
                "events_count": summary.get("events_count", len(dead_nodes)),
            }
        },
    }


def write_node_death_result_jsonl(result_archive_path: str | Path) -> bool:
    summary = load_summary(result_archive_path)
    if summary is None:
        return False
    result_path = node_death_result_jsonl_path(result_archive_path)
    result_path.parent.mkdir(parents=True, exist_ok=True)
    with result_path.open("w", encoding="utf-8") as file:
        json.dump(build_result_payload(summary), file, ensure_ascii=False, indent=2)
        file.write("\n")
    return True


def update_result_jsonl(result_jsonl_path: str | Path, result_archive_path: str | Path) -> bool:
    summary = load_summary(result_archive_path)
    if summary is None:
        return False
    result_path = Path(result_jsonl_path)
    result_path.parent.mkdir(parents=True, exist_ok=True)
    with result_path.open("w", encoding="utf-8") as file:
        json.dump(build_result_payload(summary), file, ensure_ascii=False, indent=2)
    return True
