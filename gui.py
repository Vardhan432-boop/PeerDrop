import customtkinter as ctk
from tkinter import filedialog,messagebox
from tkinterdnd2 import DND_FILES,TkinterDnD
from plyer import notification
import threading
import socket
import json
import os
from sender import send_file
from reciever import file_reciever
from discovery import discovery_listener

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class PeerDropApp(ctk.CTk,TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        self.TkdndVersion=TkinterDnD._require(self)

app=PeerDropApp()
app.title("PeerDrop")
app.geometry("1050x720")
app.minsize(800,600)
app.configure(fg_color="#14161B")

device_frames={}
device_buttons={}
known_peers={}
available_peers=set()
incoming_transfers={}
selected_ip=None
discovering=False

finished_states={
    "Sent","Verified","Rejected",
    "Interrupted","Checksum mismatch","Cancelled"
}


# Notifications

def notify(title,message):
    def task():
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="PeerDrop",
                timeout=5
            )
        except Exception as e:
            print("Notification error:",e)

    threading.Thread(target=task,daemon=True).start()


# Open received files

def open_received_folder():
    os.makedirs("recieved",exist_ok=True)
    os.startfile(os.path.abspath("recieved"))

def open_received_file(card):
    filepath=os.path.join("recieved",card["name"])

    if os.path.isfile(filepath):
        os.startfile(os.path.abspath(filepath))
    else:
        messagebox.showerror(
            "File not found",
            "The received file is no longer available."
        )


# Device discovery

def discover_peers():
    sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
    sock.settimeout(3)
    peers={}

    try:
        sock.sendto(b"PeerDrop Discovery",("255.255.255.255",5001))

        while True:
            try:
                data,addr=sock.recvfrom(4096)
                response=json.loads(data.decode())

                if response.get("type")=="DISCOVERY_RESPONSE":
                    peers[addr[0]]=response

            except socket.timeout:
                break
    finally:
        sock.close()

    return peers

def discover():
    global discovering

    if discovering:
        return

    discovering=True

    discover_button.configure(
        state="disabled",
        text="Discovering..."
    )
    status.configure(text="Searching local network...")

    threading.Thread(target=discovery_task,daemon=True).start()

def discovery_task():
    try:
        peers=discover_peers()
        app.after(0,lambda:display_peers(peers))

    except Exception as e:
        error=str(e)
        app.after(0,lambda:discovery_failed(error))

def discovery_failed(error):
    global discovering

    discovering=False

    discover_button.configure(
        state="normal",
        text="Refresh Devices"
    )
    status.configure(text=error)

def auto_discover():
    if auto_discovery.get():
        discover()

    app.after(10000,auto_discover)

def display_peers(peers):
    global discovering

    discovering=False

    known_peers.update(peers)
    available_peers.clear()
    available_peers.update(peers)

    for ip in peers:
        if ip not in device_frames:
            create_device_frame(ip)

    refresh_sidebar()

    discover_button.configure(
        state="normal",
        text="Refresh Devices"
    )

    status.configure(
        text=f"Listening | {len(peers)} device(s) online"
    )

    if selected_ip in known_peers:
        update_device_header(selected_ip)

    elif peers:
        show_device(next(iter(peers)))

def refresh_sidebar():
    for widget in device_list.winfo_children():
        widget.destroy()

    device_buttons.clear()

    if not known_peers:
        ctk.CTkLabel(
            device_list,
            text="No devices found",
            text_color="#858B98"
        ).pack(pady=30)

    for ip,peer in known_peers.items():
        online=ip in available_peers

        item=ctk.CTkFrame(
            device_list,
            fg_color="#29476E" if ip==selected_ip else "#252932",
            corner_radius=10
        )
        item.pack(fill="x",padx=5,pady=5)

        button=ctk.CTkButton(
            item,
            text=f"{peer['name']}\n{ip}",
            height=48,
            anchor="w",
            font=("Arial",13),
            fg_color="transparent",
            hover_color="#303B50",
            command=lambda ip=ip:show_device(ip)
        )
        button.pack(fill="x",padx=5,pady=(5,0))

        ctk.CTkLabel(
            item,
            text="● Online" if online else "● Not discovered",
            text_color="#4ADE80" if online else "#858B98",
            font=("Arial",11)
        ).pack(anchor="w",padx=15,pady=(0,8))

        device_buttons[ip]=item


# Device pages

def create_device_frame(ip):
    frame=ctk.CTkScrollableFrame(
        content,
        fg_color="transparent",
        corner_radius=0
    )

    empty_label=ctk.CTkLabel(
        frame,
        text="No transfers yet\n\nSelect or drop files to start sharing",
        font=("Arial",15),
        text_color="#858B98"
    )
    empty_label.pack(pady=100)

    device_frames[ip]={
        "frame":frame,
        "empty_label":empty_label,
        "transfers":[]
    }

def register_incoming_device(metadata,Address):
    ip=Address[0]

    if ip not in known_peers:
        known_peers[ip]={
            "name":metadata["sender"],
            "tcp_port":5000
        }
        create_device_frame(ip)
        refresh_sidebar()

    if selected_ip is None:
        show_device(ip)

    return ip

def update_device_header(ip):
    peer=known_peers[ip]
    online=ip in available_peers

    device_name.configure(text=peer["name"])
    device_address.configure(text=ip)

    device_status.configure(
        text="● Online" if online else "● Not discovered",
        text_color="#4ADE80" if online else "#858B98"
    )

def show_device(ip):
    global selected_ip

    welcome_frame.pack_forget()

    if selected_ip is not None:
        device_frames[selected_ip]["frame"].pack_forget()

    selected_ip=ip

    update_device_header(ip)

    send_button.configure(state="normal")
    clear_button.configure(state="normal")

    drop_zone.pack(
        fill="x",
        padx=25,
        pady=(12,5),
        before=history_header
    )

    for address,item in device_buttons.items():
        item.configure(
            fg_color="#29476E" if address==ip else "#252932"
        )

    device_frames[ip]["frame"].pack(
        fill="both",
        expand=True,
        padx=15,
        pady=10
    )


# Drag and drop

def handle_drop(event):
    if selected_ip is None:
        messagebox.showinfo(
            "Select a device",
            "Select a device before dropping files."
        )
        return

    ip=selected_ip
    port=known_peers[ip]["tcp_port"]

    filepaths=app.tk.splitlist(event.data)

    for filepath in filepaths:
        if os.path.isfile(filepath):
            create_outgoing_transfer(ip,port,filepath)

def register_drop_target(widget):
    widget.drop_target_register(DND_FILES)
    widget.dnd_bind("<<Drop>>",handle_drop)


# Remove and clear transfers

def remove_transfer(card):
    if card["state"] not in finished_states:
        return

    ip=card["ip"]
    device=device_frames[ip]

    if card in device["transfers"]:
        device["transfers"].remove(card)

    transfer_id=card.get("transfer_id")

    if transfer_id is not None:
        incoming_transfers.pop(transfer_id,None)

    card["card"].destroy()

    if not device["transfers"]:
        device["empty_label"].pack(pady=100)

def clear_finished():
    if selected_ip is None:
        return

    transfers=device_frames[selected_ip]["transfers"]

    for card in transfers[:]:
        if card["state"] in finished_states:
            remove_transfer(card)


# Common transfer card

def create_card(ip,name,total,direction):
    device=device_frames[ip]
    device["empty_label"].pack_forget()

    color="#60A5FA" if direction=="Outgoing" else "#4ADE80"
    progress_color="#3B82F6" if direction=="Outgoing" else "#22C55E"

    card=ctk.CTkFrame(
        device["frame"],
        fg_color="#22262E",
        corner_radius=12
    )
    card.pack(fill="x",padx=5,pady=7)

    top=ctk.CTkFrame(card,fg_color="transparent")
    top.pack(fill="x",padx=16,pady=(14,0))

    arrow="↑" if direction=="Outgoing" else "↓"

    filename=ctk.CTkLabel(
        top,
        text=f"{arrow}  {name}",
        font=("Arial",16,"bold"),
        wraplength=350,
        justify="left"
    )
    filename.pack(side="left")

    percentage=ctk.CTkLabel(
        top,
        text="0%",
        font=("Arial",16,"bold"),
        text_color=color
    )
    percentage.pack(side="right")

    transfer_status=ctk.CTkLabel(
        card,
        text=direction,
        text_color="#A1A7B3",
        font=("Arial",12)
    )
    transfer_status.pack(anchor="w",padx=16,pady=(4,0))

    bar=ctk.CTkProgressBar(
        card,
        height=8,
        corner_radius=5,
        fg_color="#383D48",
        progress_color=progress_color
    )
    bar.pack(fill="x",padx=16,pady=12)
    bar.set(0)

    bottom=ctk.CTkFrame(card,fg_color="transparent")
    bottom.pack(fill="x",padx=16,pady=(0,10))

    size_label=ctk.CTkLabel(
        bottom,
        text=f"0 / {total/1024**2:.2f} MiB",
        font=("Arial",12),
        text_color="#A1A7B3"
    )
    size_label.pack(side="left")

    speed_label=ctk.CTkLabel(
        bottom,
        text="",
        font=("Arial",12),
        text_color="#A1A7B3"
    )
    speed_label.pack(side="right")

    controls=ctk.CTkFrame(card,fg_color="transparent")
    controls.pack(fill="x",padx=16,pady=(0,10))

    transfer={
        "card":card,
        "percentage":percentage,
        "status":transfer_status,
        "bar":bar,
        "size":size_label,
        "speed":speed_label,
        "controls":controls,
        "direction":direction,
        "color":color,
        "progress_color":progress_color,
        "ip":ip,
        "name":name,
        "state":"Connecting"
    }

    device["transfers"].append(transfer)

    return transfer


# Finished transfer controls

def show_finished_controls(card):
    controls=card["controls"]

    for widget in controls.winfo_children():
        widget.destroy()

    controls.pack(fill="x",padx=16,pady=(0,10))

    ctk.CTkButton(
        controls,
        text="Remove",
        width=85,
        height=30,
        corner_radius=7,
        fg_color="#343A46",
        hover_color="#454D5C",
        command=lambda:remove_transfer(card)
    ).pack(side="right",padx=(5,0))

    if card["direction"]=="Outgoing" and card["state"] in (
        "Cancelled","Interrupted","Rejected"
    ):
        ctk.CTkButton(
            controls,
            text="Retry",
            width=85,
            height=30,
            corner_radius=7,
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            command=lambda:retry_transfer(card)
        ).pack(side="right",padx=5)

    if card["direction"]=="Incoming" and card["state"]=="Verified":
        ctk.CTkButton(
            controls,
            text="Open Folder",
            width=100,
            height=30,
            corner_radius=7,
            fg_color="#343A46",
            hover_color="#454D5C",
            command=open_received_folder
        ).pack(side="right",padx=5)

        ctk.CTkButton(
            controls,
            text="Open File",
            width=90,
            height=30,
            corner_radius=7,
            fg_color="#166534",
            hover_color="#14532D",
            command=lambda:open_received_file(card)
        ).pack(side="right",padx=5)


# Common progress updater

def update_card(card,transferred,total,speed,eta,state):
    card["state"]=state

    fraction=transferred/total if total else 0

    if state in ("Sent","Verified"):
        fraction=1

    card["bar"].set(fraction)
    card["percentage"].configure(text=f"{fraction*100:.1f}%")
    card["status"].configure(text=state)

    card["size"].configure(
        text=f"{transferred/1024**2:.2f} / {total/1024**2:.2f} MiB"
    )

    if state in ("Sending","Receiving"):
        card["bar"].configure(
            progress_color=card["progress_color"]
        )
        card["percentage"].configure(text_color=card["color"])
        card["status"].configure(text_color="#A1A7B3")
        card["speed"].configure(
            text=f"{speed/1024**2:.2f} MiB/s  |  ETA {eta:.0f}s"
        )

    elif state=="Paused":
        card["bar"].configure(progress_color="#FBBF24")
        card["percentage"].configure(text_color="#FBBF24")
        card["status"].configure(text_color="#FBBF24")
        card["speed"].configure(text="Paused")

    elif state in ("Sent","Verified"):
        card["bar"].configure(progress_color="#22C55E")
        card["percentage"].configure(text_color="#22C55E")
        card["status"].configure(
            text="File sent" if state=="Sent" else "Received | SHA256 verified",
            text_color="#22C55E"
        )
        card["speed"].configure(text="Finished")
        show_finished_controls(card)

        if state=="Verified":
            notify(
                "File received",
                f"{card['name']} has been received and verified."
            )

    elif state in (
        "Rejected","Interrupted","Checksum mismatch","Cancelled"
    ):
        card["bar"].configure(progress_color="#EF4444")
        card["percentage"].configure(text_color="#EF4444")
        card["status"].configure(text_color="#EF4444")
        card["speed"].configure(text="")
        show_finished_controls(card)

    elif state=="Verifying":
        card["speed"].configure(text="Checking SHA256...")

def transfer_failed(card,error):
    card["state"]="Interrupted"

    card["status"].configure(
        text=f"Transfer interrupted: {error}",
        text_color="#EF4444",
        wraplength=400
    )
    card["bar"].configure(progress_color="#EF4444")
    card["percentage"].configure(text_color="#EF4444")
    card["speed"].configure(text="Interrupted")

    show_finished_controls(card)


# Multiple file selection

def select_file():
    if selected_ip is None:
        return

    ip=selected_ip
    port=known_peers[ip]["tcp_port"]

    filepaths=filedialog.askopenfilenames()

    for filepath in filepaths:
        create_outgoing_transfer(ip,port,filepath)


# Retry transfer

def retry_transfer(card):
    ip=card["ip"]
    port=card["port"]
    filepath=card["filepath"]

    if not os.path.isfile(filepath):
        messagebox.showerror(
            "File not found",
            "The original file is no longer available."
        )
        return

    remove_transfer(card)
    create_outgoing_transfer(ip,port,filepath)


# Outgoing transfers

def create_outgoing_transfer(ip,port,filepath):
    total=os.path.getsize(filepath)

    card=create_card(
        ip,os.path.basename(filepath),total,"Outgoing"
    )

    card["filepath"]=filepath
    card["port"]=port
    card["status"].configure(text="Connecting...")

    pause_event=threading.Event()
    pause_event.set()

    cancel_event=threading.Event()

    def toggle_pause():
        if cancel_event.is_set():
            return

        if pause_event.is_set():
            pause_event.clear()

            pause_button.configure(
                text="Resume",
                fg_color="#B45309"
            )
            card["status"].configure(
                text="Pausing...",
                text_color="#FBBF24"
            )

        else:
            pause_event.set()

            pause_button.configure(
                text="Pause",
                fg_color="#343A46"
            )
            card["status"].configure(text="Resuming...")

    def cancel_transfer():
        cancel_event.set()
        pause_event.set()

        card["state"]="Cancelling"

        card["status"].configure(
            text="Cancelling...",
            text_color="#EF4444"
        )

        pause_button.configure(state="disabled")
        cancel_button.configure(state="disabled")

    cancel_button=ctk.CTkButton(
        card["controls"],
        text="Cancel",
        width=90,
        height=30,
        corner_radius=7,
        fg_color="#991B1B",
        hover_color="#7F1D1D",
        state="disabled",
        command=cancel_transfer
    )
    cancel_button.pack(side="right",padx=(5,0))

    pause_button=ctk.CTkButton(
        card["controls"],
        text="Pause",
        width=90,
        height=30,
        corner_radius=7,
        fg_color="#343A46",
        hover_color="#454D5C",
        state="disabled",
        command=toggle_pause
    )
    pause_button.pack(side="right")

    def update_outgoing(transferred,total,speed,eta,state):
        if cancel_event.is_set() and state not in finished_states:
            return

        update_card(card,transferred,total,speed,eta,state)

        if state=="Sending":
            pause_button.configure(state="normal")
            cancel_button.configure(state="normal")

            if pause_event.is_set():
                pause_button.configure(
                    text="Pause",
                    fg_color="#343A46"
                )
            else:
                card["status"].configure(
                    text="Pausing...",
                    text_color="#FBBF24"
                )

        elif state=="Paused":
            cancel_button.configure(state="normal")

            if not pause_event.is_set():
                pause_button.configure(
                    text="Resume",
                    fg_color="#B45309"
                )

    def progress_callback(transferred,total,speed,eta,state):
        app.after(
            0,
            lambda:update_outgoing(
                transferred,total,speed,eta,state
            )
        )

    def transfer_task():
        try:
            send_file(
                ip,port,filepath,
                progress_callback,
                pause_event,
                cancel_event
            )

        except Exception as e:
            error=str(e)
            app.after(0,lambda:transfer_failed(card,error))

    threading.Thread(target=transfer_task,daemon=True).start()


# Incoming file acceptance

def accept_callback(metadata,Address):
    event=threading.Event()
    result={"accepted":False}

    def ask_permission():
        register_incoming_device(metadata,Address)

        popup=ctk.CTkToplevel(app)
        popup.title("Incoming File")
        popup.geometry("430x310")
        popup.resizable(False,False)
        popup.configure(fg_color="#1B1E25")
        popup.transient(app)
        popup.grab_set()
        popup.lift()

        ctk.CTkLabel(
            popup,
            text="Incoming File",
            font=("Arial",24,"bold")
        ).pack(pady=(20,10))

        ctk.CTkLabel(
            popup,
            text=f"{metadata['sender']} wants to send you a file",
            text_color="#A1A7B3",
            wraplength=380
        ).pack(pady=5)

        info=ctk.CTkFrame(
            popup,
            fg_color="#30343D",
            corner_radius=10
        )
        info.pack(fill="x",padx=25,pady=15)

        ctk.CTkLabel(
            info,
            text=metadata["name"],
            font=("Arial",16,"bold"),
            wraplength=340
        ).pack(pady=(12,5))

        ctk.CTkLabel(
            info,
            text=f"{metadata['size']/1024**2:.2f} MiB",
            text_color="#A1A7B3"
        ).pack(pady=(0,12))

        def finish(accepted):
            result["accepted"]=accepted
            popup.grab_release()
            popup.destroy()
            event.set()

        buttons=ctk.CTkFrame(popup,fg_color="transparent")
        buttons.pack(fill="x",padx=25,pady=10)

        ctk.CTkButton(
            buttons,
            text="Reject",
            fg_color="#991B1B",
            hover_color="#7F1D1D",
            height=40,
            command=lambda:finish(False)
        ).pack(side="left",expand=True,padx=5)

        ctk.CTkButton(
            buttons,
            text="Accept",
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            height=40,
            command=lambda:finish(True)
        ).pack(side="right",expand=True,padx=5)

        popup.protocol(
            "WM_DELETE_WINDOW",
            lambda:finish(False)
        )

    app.after(0,ask_permission)
    event.wait()

    return result["accepted"]


# Incoming transfer progress

def incoming_progress(transfer_id,metadata,Address,transferred,speed,eta,state):
    def update():
        ip=register_incoming_device(metadata,Address)

        if transfer_id not in incoming_transfers:
            card=create_card(
                ip,metadata["name"],
                metadata["size"],"Incoming"
            )

            card["controls"].pack_forget()
            card["transfer_id"]=transfer_id
            incoming_transfers[transfer_id]=card

        card=incoming_transfers[transfer_id]

        update_card(
            card,transferred,
            metadata["size"],
            speed,eta,state
        )

    app.after(0,update)


# Main layout

header=ctk.CTkFrame(
    app,
    height=70,
    fg_color="#1B1E25",
    corner_radius=0
)
header.pack(fill="x")
header.pack_propagate(False)

ctk.CTkLabel(
    header,
    text="PeerDrop",
    font=("Arial",28,"bold")
).pack(side="left",padx=25)

ctk.CTkLabel(
    header,
    text=socket.gethostname(),
    font=("Arial",13),
    text_color="#858B98"
).pack(side="right",padx=25)

ctk.CTkButton(
    header,
    text="Received Files",
    width=125,
    height=34,
    corner_radius=8,
    fg_color="#343A46",
    hover_color="#454D5C",
    command=open_received_folder
).pack(side="right",padx=10)

body=ctk.CTkFrame(app,fg_color="transparent")
body.pack(fill="both",expand=True)

sidebar=ctk.CTkFrame(
    body,
    width=260,
    fg_color="#1B1E25",
    corner_radius=0
)
sidebar.pack(side="left",fill="y")
sidebar.pack_propagate(False)

ctk.CTkLabel(
    sidebar,
    text="NEARBY DEVICES",
    font=("Arial",12,"bold"),
    text_color="#858B98"
).pack(anchor="w",padx=20,pady=(25,12))

discover_button=ctk.CTkButton(
    sidebar,
    text="Discover Devices",
    height=38,
    corner_radius=8,
    fg_color="#2563EB",
    hover_color="#1D4ED8",
    command=discover
)
discover_button.pack(fill="x",padx=15,pady=(0,12))

auto_discovery=ctk.BooleanVar(value=True)

ctk.CTkSwitch(
    sidebar,
    text="Auto discovery",
    variable=auto_discovery,
    font=("Arial",12),
    progress_color="#2563EB"
).pack(anchor="w",padx=20,pady=(0,15))

device_list=ctk.CTkScrollableFrame(
    sidebar,
    fg_color="transparent"
)
device_list.pack(fill="both",expand=True,padx=8)

ctk.CTkLabel(
    device_list,
    text="No devices discovered",
    text_color="#858B98"
).pack(pady=30)

content=ctk.CTkFrame(
    body,
    fg_color="#14161B",
    corner_radius=0
)
content.pack(side="left",fill="both",expand=True)

device_header=ctk.CTkFrame(
    content,
    fg_color="transparent"
)
device_header.pack(fill="x",padx=25,pady=20)

device_info=ctk.CTkFrame(
    device_header,
    fg_color="transparent"
)
device_info.pack(side="left")

device_name=ctk.CTkLabel(
    device_info,
    text="Select a device",
    font=("Arial",24,"bold")
)
device_name.pack(anchor="w")

device_address=ctk.CTkLabel(
    device_info,
    text="Discover nearby devices to begin",
    text_color="#858B98"
)
device_address.pack(anchor="w")

device_status=ctk.CTkLabel(
    device_info,
    text="",
    font=("Arial",11)
)
device_status.pack(anchor="w")

send_button=ctk.CTkButton(
    device_header,
    text="+ Send Files",
    width=125,
    height=40,
    corner_radius=8,
    fg_color="#2563EB",
    hover_color="#1D4ED8",
    state="disabled",
    command=select_file
)
send_button.pack(side="right")

separator=ctk.CTkFrame(
    content,
    height=1,
    fg_color="#30343D"
)
separator.pack(fill="x",padx=25)


# Drop zone

drop_zone=ctk.CTkFrame(
    content,
    height=100,
    fg_color="#1B2433",
    border_width=1,
    border_color="#3B5273",
    corner_radius=12
)
drop_zone.pack_propagate(False)

drop_title=ctk.CTkLabel(
    drop_zone,
    text="↓  Drag and drop files here",
    font=("Arial",16,"bold"),
    text_color="#93C5FD"
)
drop_title.pack(pady=(18,3))

drop_subtitle=ctk.CTkLabel(
    drop_zone,
    text="Drop multiple files or click to browse",
    font=("Arial",12),
    text_color="#858B98"
)
drop_subtitle.pack()

for widget in (drop_zone,drop_title,drop_subtitle):
    register_drop_target(widget)
    widget.bind("<Button-1>",lambda event:select_file())

    for child in widget.winfo_children():
        register_drop_target(child)


# Transfer history

history_header=ctk.CTkFrame(
    content,
    fg_color="transparent"
)
history_header.pack(fill="x",padx=25,pady=(18,0))

ctk.CTkLabel(
    history_header,
    text="TRANSFER HISTORY",
    font=("Arial",12,"bold"),
    text_color="#858B98"
).pack(side="left")

clear_button=ctk.CTkButton(
    history_header,
    text="Clear finished",
    width=110,
    height=28,
    corner_radius=7,
    fg_color="#343A46",
    hover_color="#454D5C",
    state="disabled",
    command=clear_finished
)
clear_button.pack(side="right")

welcome_frame=ctk.CTkFrame(
    content,
    fg_color="transparent"
)
welcome_frame.pack(fill="both",expand=True)

ctk.CTkLabel(
    welcome_frame,
    text="Your transfers will appear here",
    font=("Arial",16),
    text_color="#858B98"
).place(relx=0.5,rely=0.4,anchor="center")

footer=ctk.CTkFrame(
    app,
    height=35,
    fg_color="#1B1E25",
    corner_radius=0
)
footer.pack(fill="x")
footer.pack_propagate(False)

status=ctk.CTkLabel(
    footer,
    text="Ready",
    font=("Arial",12),
    text_color="#A1A7B3"
)
status.pack(side="left",padx=20)


# Start background listeners

def start_listener(function,args):
    try:
        function(*args)

    except Exception as e:
        error=str(e)

        app.after(
            0,
            lambda:messagebox.showerror("Listener Error",error)
        )

def start_services():
    os.makedirs("recieved",exist_ok=True)

    threading.Thread(
        target=start_listener,
        args=(file_reciever,(accept_callback,incoming_progress)),
        daemon=True
    ).start()

    threading.Thread(
        target=start_listener,
        args=(discovery_listener,()),
        daemon=True
    ).start()

    status.configure(text="Listening for incoming connections...")

    app.after(500,auto_discover)

app.after(100,start_services)
app.mainloop()