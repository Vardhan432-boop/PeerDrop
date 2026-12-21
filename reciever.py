
import socket
import json
import hashlib
import os
from tqdm import tqdm
import threading
import time
permission_lock=threading.Lock()
def recv_exact(sock,n):
    data=bytearray()
    while len(data)<n:
        remaining=n-len(data)
        chunk=sock.recv(remaining)
        if not chunk:
            raise ConnectionError("Connection closed prematurely")
        data.extend(chunk)
    return bytes(data)
def validate_metadata(metadata):
    name=metadata.get("name")
    size=metadata.get("size")
    sender=metadata.get("sender")
    MAX_FILE_SIZE=1024*1024*1024
    if not isinstance(name,str):
        print("Invalid filename type")
        return False
    if not type(size) is int:
        print("Invalid filesize type")
        return False
    if not isinstance(sender,str):
        print("Invalid sender name type")
        return False
    if os.path.basename(name)!=name or name in (".",".."):
        print("invalid filename")
        return False
    if not 0<=size<=MAX_FILE_SIZE:
        return False
    return True
def handle_client(clientSocket,Address,accept_callback=None,progress_callback=None):
    h=hashlib.sha256()
    header_b=recv_exact(clientSocket,4)
    length=int.from_bytes(header_b,byteorder="big")
    MAX_METADATA_SIZE=4096
    if not (1<=length<=MAX_METADATA_SIZE):
        print("Invalid metadata length")
        clientSocket.close()
        return
    try:
        data=recv_exact(clientSocket,length).decode()
        metadata=json.loads(data)
    except (UnicodeDecodeError,json.JSONDecodeError):
        print("Invalid metadata format")
        clientSocket.close()
        return
    if not isinstance(metadata,dict):
        print("Metadata must be a dictionary")
        clientSocket.close()
        return
    if not validate_metadata(metadata):
        clientSocket.close()
        return
    transfer_id=object()
    def report(transferred,speed,eta,status):
        if progress_callback is not None:
            progress_callback(transfer_id,metadata,Address,transferred,speed,eta,status)
    with permission_lock:
        if accept_callback is not None:
            choice="y" if accept_callback(metadata,Address) else "n"
        else:
            with tqdm.external_write_mode():
                print(f"sender:{metadata['sender']}, ip:{Address[0]}, filename:{metadata['name']}, size:{metadata['size']}")
                choice=input("Accept file (y/n): ").strip().lower()
    if(choice=="y"):
        total=metadata["size"]
        offset=0
        partial_path=f"recieved/{metadata['name']}.part"
        final_path=f"recieved/{metadata['name']}"
        if(os.path.exists(partial_path)):
            offset=os.path.getsize(partial_path)
        if offset>total:
            offset=0
        if(offset==0):
            mode="wb"
        else:
            with open(partial_path,"rb") as f:
                CHUNK_SIZE=64*1024
                while True:
                    chunk=f.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    h.update(chunk)
            mode="ab"
        clientSocket.sendall(b"\x01")
        clientSocket.sendall(offset.to_bytes(8,byteorder="big"))
        remaining=total-offset
        transferred=offset
        start_time=time.monotonic()
        last_update=start_time
        report(transferred,0,0,"Receiving")
        try:
            with open(partial_path,mode) as f:
                while remaining>0:
                    chunk=clientSocket.recv(min(1024,remaining))
                    if not chunk:
                        raise ConnectionError("Incomplete file transfer")

                    h.update(chunk)
                    f.write(chunk)
                    remaining-=len(chunk)
                    transferred+=len(chunk)

                    now=time.monotonic()
                    elapsed=now-start_time
                    speed=(transferred-offset)/max(elapsed,0.001)
                    eta=remaining/speed if speed>0 else 0

                    if now-last_update>=0.1:
                        report(transferred,speed,eta,"Receiving")
                        last_update=now

            report(transferred,0,0,"Verifying")
            send_h=recv_exact(clientSocket,32)

            if h.digest()==send_h:
                os.rename(partial_path,final_path)
                report(total,0,0,"Verified")
            else:
                report(transferred,0,0,"Checksum mismatch")

        except (ConnectionError,OSError) as e:
            report(transferred,0,0,"Interrupted")

        finally:
            clientSocket.close()
    else:
        clientSocket.sendall(b"\x00")
        report(0,0,0,"Rejected")
        clientSocket.close()
def file_reciever(accept_callback=None,progress_callback=None):
    serverSocket=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    serverSocket.bind(("0.0.0.0",5000))
    serverSocket.listen()
    while True:
        clientSocket,Address=serverSocket.accept()
        t1=threading.Thread(
            target=handle_client,
            args=(clientSocket,Address,accept_callback,progress_callback),
            daemon=True
        )
        t1.start()
    serverSocket.close()
