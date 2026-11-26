
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from datetime import datetime


class FileTracker(FileSystemEventHandler):

    def __init__(self, callback):
        self.callback = callback

    def on_any_event(self, event):
        if event.is_directory:
            return

        if event.event_type not in ("created", "modified", "deleted"):
            return

        data = {
            "event_type": "file",
            "timestamp": datetime.now().isoformat(),
            "data": {
                "operation": event.event_type,
                "path": event.src_path
            }
        }

        self.callback(data)


def start_file_tracking(folder, callback):
    observer = Observer()
    observer.schedule(
        FileTracker(callback),
        folder,
        recursive=True
    )
    observer.start()
    return observer
