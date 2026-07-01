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

from __future__ import annotations

import json

import rclpy
from rclpy.callback_groups import MutuallyExclusiveCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import Trigger

from driving_log_replayer_v2.node_death import append_event
from driving_log_replayer_v2.node_death import filter_node_names
from driving_log_replayer_v2.node_death import write_summary

STATUS_TOPIC = "/driving_log_replayer/node_death/status"
STOP_SERVICE = "/driving_log_replayer/node_death/stop_monitoring"


class NodeDeathMonitorNode(Node):
    def __init__(self) -> None:
        super().__init__("node_death_monitor")

        self.declare_parameter("result_archive_path", "")
        self.declare_parameter("monitor_rate", 1.0)
        self.declare_parameter("ignore_nodes", ["/node_death_monitor"])

        self._result_archive_path = (
            self.get_parameter("result_archive_path").get_parameter_value().string_value
        )
        self._monitor_rate = self.get_parameter("monitor_rate").get_parameter_value().double_value
        self._ignore_nodes = list(
            self.get_parameter("ignore_nodes").get_parameter_value().string_array_value
        )

        self._monitoring = True
        self._previous_nodes: set[str] = set()
        self._dead_nodes: list[str] = []
        self._initialized = False
        self._finalized = False

        self._status_pub = self.create_publisher(String, STATUS_TOPIC, 10)
        self._stop_srv = self.create_service(
            Trigger,
            STOP_SERVICE,
            self.stop_monitoring_callback,
        )

        timer_period = 1.0 / self._monitor_rate if self._monitor_rate > 0.0 else 1.0
        self._timer_group = MutuallyExclusiveCallbackGroup()
        self._timer = self.create_timer(
            timer_period,
            self.timer_callback,
            callback_group=self._timer_group,
        )

        self.get_logger().info(
            "NodeDeathMonitor started (monitoring from simulation start until stop service or shutdown)",
        )

    def stop_monitoring_callback(
        self,
        _request: Trigger.Request,
        response: Trigger.Response,
    ) -> Trigger.Response:
        self._finalize_monitoring(reason="stop_service")
        response.success = True
        response.message = "Node death monitoring stopped"
        return response

    def timer_callback(self) -> None:
        if not self._monitoring:
            return

        current_nodes = filter_node_names(self.get_node_names(), self._ignore_nodes)

        if not self._initialized:
            self._previous_nodes = current_nodes
            self._initialized = True
            return

        dead_nodes = sorted(self._previous_nodes - current_nodes)
        for node_name in dead_nodes:
            if node_name in self._dead_nodes:
                continue
            self._dead_nodes.append(node_name)
            self._report_node_death(node_name)

        self._previous_nodes = current_nodes

    def _report_node_death(self, node_name: str) -> None:
        stamp = self.get_clock().now().nanoseconds / 1e9
        event = {
            "event": "node_died",
            "node": node_name,
            "stamp": stamp,
        }
        if self._result_archive_path:
            append_event(self._result_archive_path, event)

        status_msg = String()
        status_msg.data = json.dumps(event, ensure_ascii=False)
        self._status_pub.publish(status_msg)

        self.get_logger().error(f"Node death detected: {node_name}")

    def _finalize_monitoring(self, reason: str) -> None:
        if self._finalized:
            return
        self._finalized = True
        self._monitoring = False
        self._timer.cancel()

        stopped_at = self.get_clock().now().nanoseconds / 1e9
        summary = {
            "success": len(self._dead_nodes) == 0,
            "dead_nodes": list(self._dead_nodes),
            "events_count": len(self._dead_nodes),
            "stopped_at": stopped_at,
            "stop_reason": reason,
        }
        if self._result_archive_path:
            write_summary(self._result_archive_path, summary)

        status_msg = String()
        status_msg.data = json.dumps(
            {"event": "monitoring_stopped", "summary": summary},
            ensure_ascii=False,
        )
        self._status_pub.publish(status_msg)

        self.get_logger().info(
            f"Node death monitoring stopped ({reason}). dead_nodes={self._dead_nodes}",
        )

    def destroy_node(self) -> bool:
        self._finalize_monitoring(reason="shutdown")
        return super().destroy_node()


def main() -> None:
    rclpy.init()
    executor = MultiThreadedExecutor()
    monitor_node = NodeDeathMonitorNode()
    executor.add_node(monitor_node)
    try:
        executor.spin()
    finally:
        monitor_node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
