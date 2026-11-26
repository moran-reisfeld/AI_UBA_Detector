import socket
import json
import threading
import queue
import pythoncom

from file_monitor import start_file_tracking
from network_sniffer import start_sniffing
from process_monitor import get_processes

SERVER_IP = "192.168.1.89"
PORT = 5000
USER_ID = "user1"
CLIENT_IP = "192.168.1.89"
WATCH_FOLDER = r"C:\Users\moran\OneDrive\שולחן העבודה"
WMI_INTERVAL = 30

event_queue = queue.Queue()


def add_event(event):
    event["user_id"] = USER_ID
    event_queue.put(event)


def collect_processes(stop_event):
    pythoncom.CoInitialize()
    try:
        while not stop_event.is_set():
            try:
                for event in get_processes():
                    if stop_event.is_set():
                        break
                    add_event(event)
            except Exception as error:
                if not stop_event.is_set():
                    print("WMI error:", error)
            stop_event.wait(WMI_INTERVAL)
    finally:
        pythoncom.CoUninitialize()


def main():
    stop_event = threading.Event()
    observer = None

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
        client.connect((SERVER_IP, PORT))
        print("Connected to Server")

        try:
            observer = start_file_tracking(WATCH_FOLDER, add_event)

            network_thread = threading.Thread(
                target=start_sniffing,
                args=(add_event, CLIENT_IP),
                daemon=True
            )
            network_thread.start()

            process_thread = threading.Thread(
                target=collect_processes,
                args=(stop_event,),
                daemon=True
            )
            process_thread.start()

            while True:
                event = event_queue.get()
                message = json.dumps(event) + "\n"
                client.sendall(message.encode())

                print("Sent:", event["event_type"])

                event_type = event["event_type"]
                data = event.get("data", {})

                details = ", ".join(f"{key}: {value}" for key, value in data.items())

                print(f"Sent: {event_type} | {details}")

        except KeyboardInterrupt:
            print("Stopping Client...")
        finally:
            stop_event.set()
            if observer is not None:
                observer.stop()
                observer.join()


if __name__ == "__main__":
    main()
