import socket
import sys
import threading
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SERVER_DIR.parent))

from handler import handle_client
from Shared.config_loader import load_server_config


def main():
    config = load_server_config()
    upload_dir = SERVER_DIR / config["upload_dir"]
    upload_dir.mkdir(exist_ok=True)
    config["upload_dir"] = str(upload_dir)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((config["host"], config["port"]))
    server.listen()
    server.settimeout(1)
    print("Server đang chạy ở cổng", config["port"])

    try:
        while True:
            try:
                conn, addr = server.accept()
            except socket.timeout:
                continue
            conn.settimeout(config["timeout"])
            threading.Thread(target=handle_client, args=(conn, config)).start()
    except KeyboardInterrupt:
        print("Đang tắt, chờ các file đang nhận xong...")
    finally:
        server.close()


if __name__ == "__main__":
    main()