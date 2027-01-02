import hashlib
import threading
import uuid
from pathlib import Path

import rules
from Shared import protocol

lock = threading.Lock()  


def handle_client(conn, config):
    part_path = Path(config["upload_dir"]) / (uuid.uuid4().hex + ".part")
    try:
       
        info = protocol.recv_json(conn)
        check = rules.validate_upload(info, config)
        if check.action == rules.Action.REJECT:
            send_error(conn, check.error_code)
            return

        
        remaining = info["size"]
        sha256 = hashlib.sha256()
        with open(part_path, "wb") as f:
            while remaining > 0:
                chunk = protocol.recv_exact(
                    conn, min(protocol.CHUNK_SIZE, remaining)
                )
                f.write(chunk)
                sha256.update(chunk)
                remaining -= len(chunk)

        
        if sha256.hexdigest() != info["sha256"].lower():
            send_error(conn, protocol.ERROR_CHECKSUM)
            return

        
        with lock:
            result = rules.validate_upload(info, config)
            if result.action in (rules.Action.SKIP, rules.Action.REJECT):
                send_error(conn, result.error_code or protocol.ERROR_FILE_EXISTS)
                return
            part_path.replace(result.target_path)

        protocol.send_json(
            conn, {"type": protocol.UPLOAD_OK, "filename": result.filename}
        )
        print("Đã nhận:", result.filename)

    except (protocol.ProtocolError, OSError) as e:
        print("Lỗi:", e)
    finally:
        part_path.unlink(missing_ok=True)  
        conn.close()


def send_error(conn, code):
    protocol.send_json(conn, {"type": protocol.UPLOAD_ERROR, "code": code})