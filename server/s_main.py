import socket
import json
import threading

from database import create_database, save_event, set_mode
from train_model import train_model
from detect_anomalies import AnomalyDetector

HOST = "0.0.0.0"
PORT = 5000
DETECTION_INTERVAL = 10


def handle_client(connection, address, stop_event, show_saved_messages):
    if not stop_event.is_set():
        print("Client connected:", address)

    with connection:
        with connection.makefile("r", encoding="utf-8") as reader:
            for line in reader:
                if stop_event.is_set():
                    break
                try:
                    event = json.loads(line)
                    save_event(event)
                    if show_saved_messages.is_set() and not stop_event.is_set():
                        print(f"Saved client event: {event['event_type']}")
                    connection.sendall(b"OK\n")
                except json.JSONDecodeError:
                    if not stop_event.is_set():
                        print("Invalid JSON received")
                except OSError:
                    break


def detection_loop(stop_event, detector):
    while not stop_event.is_set():
        try:
            detector.detect_new_windows()
        except Exception as error:
            if not stop_event.is_set():
                print("Detection error:", error)
        stop_event.wait(DETECTION_INTERVAL)


def main():
    print("\nANOMALY DETECTION SYSTEM")
    print("1. Training Mode")
    print("2. Detection Mode")

    choice = input("Select mode (1/2): ").strip()
    if choice == "1":
        mode = "training"
    elif choice == "2":
        mode = "detection"
    else:
        print("Invalid choice")
        return

    create_database()
    set_mode(mode)
    detector = None
    if mode == "detection":
        try:
            detector = AnomalyDetector()
        except Exception as error:
            print("Cannot start detection:", error)
            return

    stop_event = threading.Event()
    show_saved_messages = threading.Event()
    if mode == "training":
        show_saved_messages.set()

    if detector is not None:
        threading.Thread(
            target=detection_loop,
            args=(stop_event, detector),
            daemon=True
        ).start()

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((HOST, PORT))
            server.listen()
            server.settimeout(1)

            print(f"\nServer running in {mode} mode")
            print("Press Ctrl+C to stop\n")

            while not stop_event.is_set():
                try:
                    connection, address = server.accept()
                except socket.timeout:
                    continue

                threading.Thread(
                    target=handle_client,
                    args=(connection, address, stop_event, show_saved_messages),
                    daemon=True
                ).start()
    except KeyboardInterrupt:
        print("\nStopping server...")
    finally:
        stop_event.set()
        show_saved_messages.clear()
        if mode == "training":
            answer = input("Train model using collected baseline? (y/n): ").strip().lower()
            if answer == "y":
                train_model()
        print("Server stopped.")


if __name__ == "__main__":
    main()
