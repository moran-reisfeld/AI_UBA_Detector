
import wmi,os
from datetime import datetime


def get_processes():
    connection = wmi.WMI()
    processes = connection.Win32_Process()

    timestamp = datetime.now().isoformat()
    events = []

    for process in processes:
        events.append({
            "user_id": "user1",
            "event_type": "process",
            "timestamp": timestamp,
            "data": {
                "process_name": process.Name,
                "pid": process.ProcessId
            }
        })

    return events
