import socket
import json
from sender import send_file
sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
sock.sendto(b"PeerDrop Discovery",("255.255.255.255",5001))
sock.settimeout(10)
peers={}
while(True):
    try:
        data,address=sock.recvfrom(1024)
        response=json.loads(data.decode())
        if response["type"]=="DISCOVERY_RESPONSE":
            peers[address[0]]={"name":response["name"],
                               "tcp_port":response["tcp_port"]}
    except socket.timeout:
        print("Discovery completed")
        break
ips=list(peers.keys())
for i,ip in enumerate(ips,start=1):
    print(i, peers[ip]["name"],peers[ip]["tcp_port"])
choice=int(input("select device:"))
if 1<=choice<=len(ips):
    ip=ips[choice-1]
    port=peers[ip]["tcp_port"]
    file=input("enter file to send:")
    send_file(ip,port,f"test_files/{file}")
else:
    print("Invalid Choice")

