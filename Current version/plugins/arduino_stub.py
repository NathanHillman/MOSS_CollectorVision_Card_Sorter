from .base import ArduinoPluginBase

try:
    import serial
except Exception:
    serial = None

from error_codes import format_log as _elog
import time


class Plugin(ArduinoPluginBase):
    name = 'arduino'

    def __init__(self):
        self._connected = False
        self.ser = None
        self.port = None
        self.baud = None

    def connect(self, port, baud) -> bool:
        if serial is None:
            print(_elog('E401'))
            return False
        if not port:
            print(_elog('E402'))
            return False

        self.port = port
        self.baud = baud

        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=5)
            if not self._wait_for_arduino():
                self.ser.close()
                self.ser = None
                return False
            self._connected = True  # from the earlier fix
            return True
        except Exception as e:
            print(_elog('E403', str(e)))
            if self.ser:
                try:
                    self.ser.close()
                except Exception:
                    pass
                self.ser = None
            return False

    def _wait_for_arduino(self, timeout=60) -> bool:
        """Wait for Arduino ready signal with a timeout (seconds)."""
        if not self.ser:
            return False

        deadline = time.time() + timeout
        msg = ""
        while "Arduino is ready" not in msg:
            if time.time() > deadline:
                print(_elog('E404'))
                return False
            msg = self._receive()

        return True

    def send(self, cmd: str) -> str:
        """Send data to Arduino with proper encoding"""
        if not self.ser or not cmd:
            return None

        try:
            # Write the command
            self.ser.write(cmd.encode('utf-8'))

            # Wait for one delimited response from Arduino (uses recv_from_arduino)
            resp = self._receive()
            if not resp:
                print(_elog('E406'))

            return resp
        
        except Exception as e:
            print(_elog('E405', str(e)))
            return None

    def _receive(self) -> str:
        """Receive data from Arduino using start/end markers"""
        if not self.ser:
            return ""
        
        message = ""
        started = False
        start_b = b'<'
        end_b = b'>'

        # Loop through serial data one byte at a time
        while True:
            b = self.ser.read(1)
            if not b:
                # timeout or no data
                break

            if not started:
                if b == start_b:
                    started = True
                # ignore until start marker
                continue

            # If we are here, we must have started already
            if b == end_b:
                break

            try:
                message += b.decode('utf-8', errors='replace')
            except Exception:
                # ignore decode errors
                pass

        return message

    def close(self) -> None:
        self.ser.close()
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected
