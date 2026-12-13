# ============================================================================================================================
#                                                   SERVER SOCKET
# ============================================================================================================================

import socket
import json
import argparse

# In-memory DNS "database"
dns_records = {}

# ============================================================================================================================
#                                               HELPER: Build Response
# ============================================================================================================================

def make_response(status, message = "", ip = "", connection = ""):
    return {
        "status": status,
        "message": message,
        "ip": ip,
        "connection": connection
    }

# ============================================================================================================================
#                                                   HANDLE_REQUEST
# ============================================================================================================================

def handle_request(request, connection):

    # extract
    action = request.get("action", "")
    domain = request.get("domain", "")
    ip = request.get("ip", "")

    # REGISTER record
    if action == "REGISTER":
        # if domain or ip is missing
        if not domain or not ip:
            return make_response("error", "Domain and IP are required")
        # otherwise register
        dns_records[domain] = ip
        # and return response
        return make_response("ok", f"Registered {domain} -> {ip}", ip, connection)

    # RESOLVE record
    elif action == "RESOLVE":
        # if domain is found in the db, resolve and respond
        if domain in dns_records:
            return make_response("ok", f"Resolved {domain}", dns_records[domain], connection)
        # else error
        return make_response("error", f"Domain {domain} not found,", connection)

    # DELETE record
    elif action == "DELETE":
        # if domain is found in db, delete it and respond
        if domain in dns_records:
            del dns_records[domain]
            return make_response("ok", f"Deleted {domain}", connection)
        # else error
        return make_response("error", f"Domain {domain} not found", connection)

    # some other action
    else:
        return make_response("error", f"Unknown action: {action}", connection)

# ============================================================================================================================
#                                                   MAIN SERVER LOOP
# ============================================================================================================================

def main(host, port):

    # create IPv4, TCP socket
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # When a TCP connection closes, the socket goes into a  TIME_WAIT  state 
    # for a short period (usually 30-120 seconds) 
    # During this time, the OS won’t let you bind to the same port again
    # so we allow quick restart (which avoids "Address already in use" error)
    # the SO_REUSEADDR tells the kernel to reuse a socket in TIME_WAIT state without waiting for its timeout

    # setsockopt --> set socket option
    # SOL_SOCKET --> socket level options (general)
    # SO_REUSEADDR --> a socket level option telling to reuse without waiting for timeout
    # 1 is the value which means enable this option, 0 would disable it
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    # bind to socket (IP:port) - meaning give this socket a specific address for identification
    server.bind((host, port))

    # start listening (backlog of 5 pending connections)
    # backlog is the max number of UNACCEPTED connections the OS will queue before accepting new ones
    server.listen(5)

    print(f"DNS Socket Server listening on {host}:{port}\n")

    # LOOP 
    while True:

        # accept a new client connection
        client_socket, client_address = server.accept()
        print(f"Connected by {client_address[0]}:{client_address[1]}\n")

        try:
            # read up to 4096 bytes
            raw_request = client_socket.recv(4096).decode("utf-8")

            # parse JSON string to Python dict
            request = json.loads(raw_request)

            # client_socket ip and port
            server_ip, server_port = client_socket.getsockname()

            # LOCAL if client is on loopback or is the server's own IP, otherwise REMOTE
            client_ip = client_address[0]
            if client_ip == "127.0.0.1" or client_ip == server_ip:
                connection = "LOCAL"
            else:
                connection = "REMOTE"

            # print
            print(f"REQUEST RECEIVED ON {server_ip}:{server_port}")
            print(f"From: {client_address[0]}:{client_address[1]}")
            print(f"Action: {request.get('action', '')}")
            print(f"Domain: {request.get('domain', '')}")
            print(f"IP: {request.get('ip', '')}")
            print(f"Connection: {connection}")
            print()

            # process the request
            response = handle_request(request, connection)

            # convert dict to JSON string, then to bytes, then send ALL back to client
            client_socket.sendall(json.dumps(response).encode("utf-8"))

        except json.JSONDecodeError:
            error_response = make_response("error", "Invalid JSON")
            client_socket.sendall(json.dumps(error_response).encode("utf-8"))

        except Exception as e:
            print(f"Error handling client: {e}")

        # always close the client socket
        finally:
            client_socket.close()

# ============================================================================================================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(description = "DNS Socket Server")
    parser.add_argument("--host", default = "0.0.0.0", help = "IP to bind to")
    parser.add_argument("--port", type = int, default = 9000, help = "Port to listen on")
    args = parser.parse_args()

    main(args.host, args.port)
