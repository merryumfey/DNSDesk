import socket
import json

SERVER_IP = "127.0.0.1"
SERVER_PORT = 9000


def send_request(action, domain="", ip=""):
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        client.connect((SERVER_IP, SERVER_PORT))
        request = {
            "action": action,
            "domain": domain,
            "ip": ip
        }
        client.sendall(json.dumps(request).encode("utf-8"))

        raw_reply = client.recv(4096).decode("utf-8")
        response = json.loads(raw_reply)
        print(f"[{action}] {domain} -> {response}")
    except ConnectionRefusedError:
        print("Error: Could not connect. Make sure server.py is running first!")
    finally:
        client.close()


if __name__ == "__main__":
    print("--- Running Phase 1 DNS Socket Tests ---")
    send_request("REGISTER", "portal.itu.edu.pk", "10.0.0.5")
    send_request("RESOLVE", "portal.itu.edu.pk")
    send_request("RESOLVE", "unknown.itu.edu.pk")
    send_request("DELETE", "portal.itu.edu.pk")