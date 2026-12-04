# ============================================================================================================================
#                                                   CLIENT SOCKET
# ============================================================================================================================

import socket
import json

SERVER_IP = "127.0.0.1"
SERVER_PORT = 9000

# domain contains server's domain, and ip is the client's ip 
def send_request(action, domain = "", ip = ""):

    # creating an IPv4, TCP socket
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        # connect to the server (tuple argument)
        client.connect((SERVER_IP, SERVER_PORT))

        # create request dict which we will convert to json
        request = {
            "action": action,
            "domain": domain,
            "ip": ip
        }

        # json.dumps(request) converts to JSON string
        # .encode("utf-8") is the byte encoding (because sockets only send bytes)
        # client.sendall() method keeps sending until ALL bytes are sent
        client.sendall(json.dumps(request).encode("utf-8"))

        # client.recv(4096) tells to read upto 4096 bytes from the socket
        # .decode("utf-8") convert back to string from bytes
        raw_reply = client.recv(4096).decode("utf-8")

        # converts JSON string to python dict
        response = json.loads(raw_reply)

        # print response
        print(f"[{action}] {domain} -> {response}")

    except ConnectionRefusedError:
        print("Error: Could not connect. Make sure server.py is running first!")

    # runs whether an exception occurs or not
    finally:
        client.close()


if __name__ == "__main__":
    print("--- Running Phase 1 DNS Socket Tests ---")
    send_request("REGISTER", "portal.itu.edu.pk", "10.0.0.5")
    send_request("RESOLVE", "portal.itu.edu.pk")
    send_request("RESOLVE", "unknown.itu.edu.pk")
    send_request("DELETE", "portal.itu.edu.pk")