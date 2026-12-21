
import socket
import os
import json
import hashlib
from tqdm import tqdm
import time
from reciever import recv_exact

def send_file(ip,port,filepath,progress_callback=None,pause_event=None,cancel_event=None):
    h=hashlib.sha256()
    senderSocket=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    senderSocket.connect((ip,port))
    size=os.path.getsize(filepath)
    name=os.path.basename(filepath)
    metadata={"name":name,"size":size,"sender":socket.gethostname()}
    data=json.dumps(metadata).encode()
    length=len(data)
    header=length.to_bytes(4,byteorder="big")
    senderSocket.sendall(header)
    senderSocket.sendall(data)

    def report(transferred,speed,eta,status):
        if progress_callback:
            progress_callback(transferred,size,speed,eta,status)

    report(0,0,0,"Waiting for acceptance")
    acceptance=senderSocket.recv(1)

    if acceptance==b"\x01":
        CHUNK_SIZE=64*1024
        offset=int.from_bytes(recv_exact(senderSocket,8),byteorder="big")
        if not 0<=offset<=size:
            raise ValueError("Invalid offset")
        with open(filepath,"rb") as f:
            remaining_prefix=offset
            while remaining_prefix>0:
                chunk=f.read(min(CHUNK_SIZE,remaining_prefix))
                if not chunk:
                    raise ConnectionError("Incomplete file prefix")
                h.update(chunk)
                remaining_prefix-=len(chunk)

            transferred=offset
            paused_duration=0
            start_time=time.monotonic()
            last_update=start_time
            report(transferred,0,0,"Sending")

            while True:
                if cancel_event is not None and cancel_event.is_set():
                    report(transferred,0,0,"Cancelled")
                    senderSocket.close()
                    return

                if pause_event is not None and not pause_event.is_set():
                    pause_start=time.monotonic()
                    report(transferred,0,0,"Paused")
                    pause_event.wait()
                    paused_duration+=time.monotonic()-pause_start

                    if cancel_event is not None and cancel_event.is_set():
                        report(transferred,0,0,"Cancelled")
                        senderSocket.close()
                        return

                    report(transferred,0,0,"Sending")

                chunk=f.read(CHUNK_SIZE)
                if not chunk:
                    break
                h.update(chunk)
                senderSocket.sendall(chunk)
                time.sleep(0.05)
                transferred+=len(chunk)

                now=time.monotonic()
                elapsed=now-start_time-paused_duration
                speed=(transferred-offset)/max(elapsed,0.001)
                eta=(size-transferred)/speed if speed>0 else 0

                if now-last_update>=0.1:
                    report(transferred,speed,eta,"Sending")
                    last_update=now

        senderSocket.sendall(h.digest())
        report(size,0,0,"Sent")
    else:
        report(0,0,0,"Rejected")
    senderSocket.close()