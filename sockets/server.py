# ============================================================================================================================
#                                                   SERVER SOCKET
# ============================================================================================================================

import socket
import json

SERVER_IP = "0.0.0.0"   # listen on all interfaces (localhost + LAN)
SERVER_PORT = 9000

# In-memory DNS "database"
dns_records = {}

# ============================================================================================================================
#                                               HELPER: Build Response
# ============================================================================================================================

def make_response(status, message = "", ip = ""):
    return {
        "status": status,
        "message": message,
        "ip": ip
    }

# ============================================================================================================================
#                                                   HANDLE_REQUEST
# ============================================================================================================================

def handle_request(request):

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
        return make_response("ok", f"Registered {domain} -> {ip}", ip)

    # RESOLVE record
    elif action == "RESOLVE":
        # if domain is found in the db, resolve and respond
        if domain in dns_records:
            return make_response("ok", f"Resolved {domain}", dns_records[domain])
        # else error
        return make_response("error", f"Domain {domain} not found")

    # DELETE record
    elif action == "DELETE":
        # if domain is found in db, delete it and respond
        if domain in dns_records:
            del dns_records[domain]
            return make_response("ok", f"Deleted {domain}")
        # else error
        return make_response("error", f"Domain {domain} not found")

    # some other action
    else:
        return make_response("error", f"Unknown action: {action}")

# ============================================================================================================================
#                                                   MAIN SERVER LOOP
# ============================================================================================================================

def main():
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
    server.bind((SERVER_IP, SERVER_PORT))

    # start listening (backlog of 5 pending connections)
    # backlog is the max number of UNACCEPTED connections the OS will queue before accepting new ones
    server.listen(5)

    print(f"DNS Socket Server listening on {SERVER_IP}:{SERVER_PORT}")

    # LOOP 
    while True:

        # accept a new client connection
        client_socket, client_address = server.accept()
        print(f"Connected by {client_address}")

        try:
            # read up to 4096 bytes
            raw_request = client_socket.recv(4096).decode("utf-8")

            # parse JSON string to Python dict
            request = json.loads(raw_request)

            # process the request
            response = handle_request(request)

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
    main()
