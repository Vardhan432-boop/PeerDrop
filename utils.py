import time
from tqdm import tqdm
def display_progress(transferred,total,start_time):
    bar_length=30
    elapsed=time.perf_counter()-start_time
    remaining=(total-transferred)/(1024*1024)
    speed=transferred/(1024*1024*elapsed) if elapsed>0 else 0
    progress=(transferred/total)*100 if total>0 else 0
    eta=remaining/speed if speed>0 else 0
    filled = int(bar_length * progress / 100)
    bar = "#" * filled + "-" * (bar_length - filled)
    print(f"\r[{bar}] {progress:6.2f}% | Speed: {speed:7.2f} MiB/s | ETA: {eta:7.2f}s",end="", flush=True)