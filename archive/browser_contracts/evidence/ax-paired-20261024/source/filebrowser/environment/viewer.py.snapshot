"""Forward host loopback to a fixed guest HTTP service without guest networking.

The browser still runs on the host. The guest receives HTTP bytes, not host files
or Docker credentials. This relay is infrastructure, not experimental telemetry.
"""
import socket
import socketserver
import subprocess
import threading


class Viewer(socketserver.ThreadingTCPServer):
    allow_reuse_address = False
    daemon_threads = True

    def __init__(self, address, context, container):
        if address[0] != '127.0.0.1':
            raise ValueError('Viewer must bind IPv4 loopback only')
        self.context = context
        self.container = container
        self.slots = threading.BoundedSemaphore(16)
        super().__init__(address, Forward)


class Forward(socketserver.BaseRequestHandler):
    def handle(self):
        if not self.server.slots.acquire(blocking=False):
            return
        process = None
        try:
            self.request.settimeout(60)
            process = subprocess.Popen(
                ['docker', '--context', self.server.context, 'exec', '-i',
                 self.server.container, 'python', '/opt/lab/tunnel.py'],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

            def replies():
                try:
                    while data := process.stdout.read1(65536):
                        self.request.sendall(data)
                except (OSError, ValueError):
                    pass  # Peer disconnect; request-side cleanup terminates the tunnel.
                finally:
                    try:
                        self.request.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

            reader = threading.Thread(target=replies, daemon=True)
            reader.start()
            try:
                while data := self.request.recv(65536):
                    process.stdin.write(data)
                    process.stdin.flush()
            except OSError:
                pass  # Timeout/disconnect ends only this forwarding session.
            finally:
                process.stdin.close()
                process.terminate()
                process.wait(timeout=5)
                reader.join(timeout=5)
                process.stdout.close()
        finally:
            if process is not None and process.poll() is None:
                process.kill()
                process.wait(timeout=5)
            self.server.slots.release()
