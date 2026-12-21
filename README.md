# PeerDrop

PeerDrop is a peer-to-peer LAN file-sharing application built in Python using TCP/UDP sockets and multithreading. It enables devices on the same local network to discover each other and exchange files without requiring an internet connection or a centralized server.

## Features

- Automatic peer discovery using UDP broadcasts.
- Reliable file transmission over TCP.
- Concurrent incoming and outgoing file transfers.
- Interrupted transfer recovery using byte offsets.
- SHA-256 file integrity verification.
- Pause, resume, cancel and retry controls.
- Receiver-side file acceptance and rejection.
- Real-time progress, transfer speed and ETA.
- Multiple file selection and drag-and-drop support.
- Device-specific transfer history.
- Desktop notifications and received file management.

## Architecture

```text
              PeerDrop Application
                      |
              Desktop Interface
                      |
       +--------------+--------------+
       |              |              |
   Discovery       Sender         Receiver
    Service        Service         Service
       |              |              |
   UDP :5001      TCP Client     TCP :5000
       |              |              |
       +--------------+--------------+
                      |
               Local Network
```

Each device acts as both a sender and a receiver. Background threads handle network operations independently of the graphical interface.

## File Transfer Protocol

PeerDrop implements a custom application-layer protocol over TCP.

1. The sender establishes a TCP connection with the receiver.
2. A 4-byte header specifies the metadata length.
3. JSON metadata containing the filename, file size and sender name is transmitted.
4. The receiver accepts or rejects the transfer.
5. If accepted, the receiver returns an 8-byte resumption offset.
6. File contents are transmitted in chunks starting from the specified offset.
7. The sender transmits a 32-byte SHA-256 digest.
8. The receiver verifies the digest before finalizing the file.

## Interrupted Transfer Recovery

Incomplete transfers are stored as `.part` files.

When the same file is transferred again, the receiver determines the number of bytes already received and communicates that offset to the sender. The sender continues transmission from the remaining portion of the file.

Both devices calculate the SHA-256 digest over the complete file, including the previously transferred portion.

## Concurrency

PeerDrop uses multithreading to handle simultaneous file transfers and background device discovery.

Threading events provide independent pause, resume and cancellation controls for outgoing transfers. Network operations run in background threads to keep the desktop interface responsive.

## Technology Stack

- Python
- TCP/IP and UDP sockets
- Python threading
- SHA-256 and hashlib
- CustomTkinter
- TkinterDnD2
- Plyer

## Installation

Clone the repository:

```bash
git clone <repository-url>
cd PeerDrop
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Launch the application:

```bash
python gui.py
```

## Usage

1. Connect both devices to the same local network.
2. Launch PeerDrop on both devices.
3. Discover available devices automatically or manually.
4. Select a destination device.
5. Select or drag and drop files.
6. Accept the incoming transfer on the receiving device.

Received files are stored in the `recieved/` directory.

## Network Configuration

| Protocol | Port | Purpose |
|---|---|---|
| TCP | 5000 | File transmission |
| UDP | 5001 | Peer discovery |

Local firewall permissions may be required.

## Current Limitations

- Devices must be connected to a local network that permits peer-to-peer communication.
- Desktop file opening currently targets Windows.
- Transfers are not encrypted or authenticated at the application layer.
- Transfer history is stored in memory.
- Interrupted transfer recovery assumes the original file remains unchanged.
- Concurrent transfers with identical destination filenames are not supported.
- Individual files are currently limited to 1 GiB.

## Testing Status

Core networking functionality, concurrent transfers, interruption recovery, integrity verification and desktop interface controls have been tested locally on a single machine.

Physical cross-device testing and network throughput benchmarking are pending.

## Future Improvements

- Cross-platform desktop support.
- Optional encrypted and authenticated transfers.
- Manual IP-based connections.
- Standalone executable distribution.

## Author

P. Balaji Vardhan

Computer Science and Engineering, IIT Dharwad
