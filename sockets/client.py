# ============================================================================================================================
#                                                   CLIENT SOCKET
# ============================================================================================================================

import socket
import json
import argparse

# ============================================================================================================================
#                                                   SEND_REQUEST
# ============================================================================================================================

# domain contains server's domain, and ip is the client's ip 
def send_request(host, port, action, domain = "", ip = ""):

    # creating an IPv4, TCP socket
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        # connect to the server (tuple argument)
        client.connect((host, port))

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
        print(f"RESPONSE RECEIVED FROM {host}:{port}")
        print(f"Status: {response['status']}")
        print(f"Message: {response['message']}")
        print(f"IP: {response['ip']}")
        print(f"Connection: {response['connection']}")
        print()

    except ConnectionRefusedError:
        print("Error: Could not connect. Make sure server.py is running first!")

    # runs whether an exception occurs or not
    finally:
        client.close()


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description = "DNS Socket Client")
    parser.add_argument("--host", default = "127.0.0.1", help = "Server IP to connect to")
    parser.add_argument("--port", type = int, default = 9000, help = "Server port")
    parser.add_argument("--action", required = True, help = "REGISTER, RESOLVE, or DELETE")
    parser.add_argument("--domain", default = "", help = "Domain name")
    parser.add_argument("--ip", default = "", help = "IP to register (REGISTER only)")
    args = parser.parse_args()

    send_request(args.host, args.port, args.action, args.domain, args.ip)