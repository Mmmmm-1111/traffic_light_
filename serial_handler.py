import serial
import serial.tools.list_ports

class ArduinoSerialHandler:
    def __init__(self, baudrate=9600):
        self.baudrate = baudrate
        self.serial_port = None
        self.is_connected = False

    def get_available_ports(self):
        return [port.device for port in serial.tools.list_ports.comports()]

    def connect(self, port_name):
        self.serial_port = serial.Serial(port_name, self.baudrate, timeout=0.5)
        self.is_connected = True

    def disconnect(self):
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        self.is_connected = False

    def send_command(self, text):
        if self.is_connected and self.serial_port and self.serial_port.is_open:
            self.serial_port.write(f"{text}\n".encode())

    def read_sensor_data(self):
        if not (self.is_connected and self.serial_port and self.serial_port.is_open):
            return None
        latest_data = None
        while self.serial_port.in_waiting > 0:
            line = self.serial_port.readline().decode("utf-8", errors="ignore").strip()
            if line.startswith("DATA:"):
                parts = line.replace("DATA:", "").split(",")
                if len(parts) == 3:
                    latest_data = (int(parts[0]), int(parts[1]), int(parts[2]))
        return latest_data
