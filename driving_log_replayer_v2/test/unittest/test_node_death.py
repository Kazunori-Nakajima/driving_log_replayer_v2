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

from pathlib import Path
import tempfile

from driving_log_replayer_v2.node_death import build_result_payload
from driving_log_replayer_v2.node_death import filter_node_names
from driving_log_replayer_v2.node_death import should_ignore_node
from driving_log_replayer_v2.node_death import update_result_jsonl
from driving_log_replayer_v2.node_death import write_summary


def test_should_ignore_node() -> None:
    assert should_ignore_node("/node_death_monitor", [])
    assert should_ignore_node("/driving_log_replayer_v2/foo", [])
    assert not should_ignore_node("/planning/foo", [])


def test_filter_node_names() -> None:
    names = filter_node_names(
        ["/planning/foo", "/node_death_monitor", "control/bar"],
        [],
    )
    assert names == {"/planning/foo", "/control/bar"}


def test_update_result_jsonl_with_node_death() -> None:
    with tempfile.TemporaryDirectory() as tmp_dir:
        archive_path = Path(tmp_dir).joinpath("result_archive")
        result_path = Path(tmp_dir).joinpath("result.jsonl")
        write_summary(
            archive_path,
            {
                "success": False,
                "dead_nodes": ["/planning/planner"],
                "events_count": 1,
                "stopped_at": 123.4,
                "stop_reason": "stop_service",
            },
        )
        assert update_result_jsonl(result_path, archive_path) is True
        payload = build_result_payload(
            {
                "dead_nodes": ["/planning/planner"],
                "events_count": 1,
                "stopped_at": 123.4,
            }
        )
        assert payload["Result"]["Success"] is False
        assert "NodeDeathDetected" in payload["Result"]["Summary"]
