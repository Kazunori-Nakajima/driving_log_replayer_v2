#!/usr/bin/env python3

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

import sys

from driving_log_replayer_v2.node_death import update_result_jsonl


def main() -> None:
    if len(sys.argv) != 3:
        print(
            "Usage: node_death_update_result_jsonl.py <result_jsonl_path> <result_archive_path>",
            file=sys.stderr,
        )
        sys.exit(1)

    result_jsonl_path = sys.argv[1]
    result_archive_path = sys.argv[2]
    updated = update_result_jsonl(result_jsonl_path, result_archive_path)
    if not updated:
        print("Node death summary not found. Skipping result.jsonl update.")
        sys.exit(0)
    print(f"Updated result file: {result_jsonl_path}")


if __name__ == "__main__":
    main()
