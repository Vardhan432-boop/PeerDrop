import socket
import json
def discovery_listener():
    sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0",5001))
    response = {
        "type": "DISCOVERY_RESPONSE",
        "name": socket.gethostname(),
        "tcp_port": 5000
    }
    response_bytes=json.dumps(response).encode()
    while(True):
        data,address=sock.recvfrom(1024)
        if(data==b"PeerDrop Discovery"):
            sock.sendto(response_bytes,address)

