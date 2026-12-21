import threading
from reciever import file_reciever
from discovery import discovery_listener
t1=threading.Thread(target=file_reciever)
t2=threading.Thread(target=discovery_listener)
t1.start()
t2.start()
t1.join()
t2.join()