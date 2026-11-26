
import json
from collections import defaultdict
from datetime import datetime, timedelta

from database import get_events


WINDOW_MINUTES = 1

FEATURE_NAMES = [
    "process_count",
    "new_process_count",
    "file_operations",
    "network_bytes",
    "unique_ips"
]


def get_window(timestamp):
    dt = datetime.fromisoformat(timestamp)
    minute = (dt.minute // WINDOW_MINUTES) * WINDOW_MINUTES

    return dt.replace(minute=minute, second=0, microsecond=0)


def prepare_data(mode="training"):
    events = get_events(mode=mode)

    windows = defaultdict(lambda: {
        "file_operations": 0,
        "network_bytes": 0,
        "unique_ips": set(),
        "snapshots": {}
    })

    for event in events:
        window = get_window(event["timestamp"])
        data = json.loads(event["data"])

        if event["event_type"] == "file":
            windows[window]["file_operations"] += 1

        elif event["event_type"] == "network":
            windows[window]["network_bytes"] += data["packet_size"]
            windows[window]["unique_ips"].add(data["destination_ip"])

        elif event["event_type"] == "process":
            timestamp = event["timestamp"]

            if timestamp not in windows[window]["snapshots"]:
                windows[window]["snapshots"][timestamp] = set()

            windows[window]["snapshots"][timestamp].add(data["pid"])

    dataset = []
    previous_pids = None

    for window in sorted(windows):
        # Ignore the current, unfinished window.
        if window + timedelta(minutes=WINDOW_MINUTES) > datetime.now():
            continue

        info = windows[window]
        snapshots = info["snapshots"]

        # Process information is required.
        if not snapshots:
            continue

        new_process_count = 0

        # Compare consecutive WMI snapshots.
        for timestamp in sorted(snapshots):
            current_pids = snapshots[timestamp]

            if previous_pids is not None:
                new_process_count += len(current_pids - previous_pids)

            previous_pids = current_pids

        # Use the latest snapshot for process count.
        latest = max(snapshots)
        process_count = len(snapshots[latest])

        dataset.append({
            "window": window.isoformat(),
            "process_count": process_count,
            "new_process_count": new_process_count,
            "file_operations": info["file_operations"],
            "network_bytes": info["network_bytes"],
            "unique_ips": len(info["unique_ips"])
        })

    return dataset


if __name__ == "__main__":
    dataset = prepare_data(mode="training")

    print("Total windows:", len(dataset))

    for row in dataset:
        print(row)
