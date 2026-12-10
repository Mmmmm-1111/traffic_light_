import sys
import random
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QTimer
from database import TrafficDatabase
from serial_handler import ArduinoSerialHandler

class TrafficLightApp(QMainWindow):
    def __init__(self):
        super().__init__()
        ui_file = QFile("traffic_light.ui")
        ui_file.open(QFile.ReadOnly)
        loader = QUiLoader()
        self.ui = loader.load(ui_file)
        ui_file.close()

        self.setCentralWidget(self.ui.centralWidget())
        self.setWindowTitle(self.ui.windowTitle())
        self.setStyleSheet(self.ui.styleSheet())
        self.resize(self.ui.size())

        self.db = TrafficDatabase("traffic.db")
        self.arduino = ArduinoSerialHandler(baudrate=9600)

        self.is_sim_mode = False
        self.current_phase = 1
        self.ped_request = False
        self.car_detected = False
        self.phase_ticks = 0
        self.ped_wait_ticks = 0

        self.update_ports()
        self.set_lamps(1)

        self.ui.btnConnect.clicked.connect(self.toggle_connection)
        self.ui.radioAuto.toggled.connect(self.change_mode)
        self.ui.radioManual.toggled.connect(self.change_mode)
        self.ui.btnPedestrian.clicked.connect(self.press_pedestrian_button)

        self.ui.btnPhaseCarGreen.clicked.connect(lambda: self.manual_set_phase(1))
        self.ui.btnPhaseYellow.clicked.connect(lambda: self.manual_set_phase(2))
        self.ui.btnPhasePedGreen.clicked.connect(lambda: self.manual_set_phase(3))

        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.poll_controller)

    def update_ports(self):
        self.ui.comboPort.clear()
        real_ports = self.arduino.get_available_ports()
        for port in real_ports:
            self.ui.comboPort.addItem(port)
        self.ui.comboPort.addItem("COM3 (Эмулятор Arduino Uno)")

    def set_lamps(self, phase_code):
        self.current_phase = phase_code
        off = "background-color: #2b303d; border: 2px solid #454d61; border-radius: 30px;"
        red_on = "background-color: #ff3b30; border: 2px solid #ff8a80; border-radius: 30px;"
        yellow_on = "background-color: #ffcc00; border: 2px solid #ffe57f; border-radius: 30px;"
        green_on = "background-color: #34c759; border: 2px solid #80e27e; border-radius: 30px;"

        self.ui.lampCarRed.setStyleSheet(off)
        self.ui.lampCarYellow.setStyleSheet(off)
        self.ui.lampCarGreen.setStyleSheet(off)
        self.ui.lampPedRed.setStyleSheet(off)
        self.ui.lampPedGreen.setStyleSheet(off)

        if phase_code == 1:
            self.ui.lampCarGreen.setStyleSheet(green_on)
            self.ui.lampPedRed.setStyleSheet(red_on)
            self.ui.lblPhase.setText("Текущая фаза: Фаза 1 — Авто: Зеленый | Пешеход: Красный")
        elif phase_code == 2:
            self.ui.lampCarYellow.setStyleSheet(yellow_on)
            self.ui.lampPedRed.setStyleSheet(red_on)
            self.ui.lblPhase.setText("Текущая фаза: Фаза 2 — Авто: Желтый | Пешеход: Красный")
        elif phase_code == 3:
            self.ui.lampCarRed.setStyleSheet(red_on)
            self.ui.lampPedGreen.setStyleSheet(green_on)
            self.ui.lblPhase.setText("Текущая фаза: Фаза 3 — Авто: Красный | Пешеход: Зеленый")

    def toggle_connection(self):
        if not (self.arduino.is_connected or self.is_sim_mode):
            selected = self.ui.comboPort.currentText()
            if "Эмулятор" in selected:
                self.is_sim_mode = True
                self.ui.btnConnect.setText("Отключить")
                self.phase_ticks = 0
                self.ped_wait_ticks = 0
                self.poll_timer.start(1000)
            else:
                try:
                    self.arduino.connect(selected)
                    self.ui.btnConnect.setText("Отключить")
                    QTimer.singleShot(2000, self.change_mode)
                    self.poll_timer.start(500)
                except Exception as e:
                    self.ui.lblSensor.setText(f"Ошибка подключения: {e}")
        else:
            self.poll_timer.stop()
            if self.arduino.is_connected:
                self.arduino.disconnect()
            self.is_sim_mode = False
            self.ui.btnConnect.setText("Подключить")
            self.ui.lblSensor.setText("Датчик приближения авто: Отключен")

    def press_pedestrian_button(self):
        if not (self.arduino.is_connected or self.is_sim_mode):
            self.ui.lblPedRequest.setText("Запрос пешехода: Сначала подключите контроллер")
            return
        if self.current_phase == 1 and not self.ped_request:
            self.ped_request = True
            self.ped_wait_ticks = 0
            self.ui.lblPedRequest.setText("Запрос пешехода: Кнопка нажата (ожидание 5 с)")

    def change_mode(self):
        is_manual = self.ui.radioManual.isChecked()
        self.ui.groupManual.setEnabled(is_manual)
        if self.arduino.is_connected:
            self.arduino.send_command("MODE:MANUAL" if is_manual else "MODE:AUTO")

    def manual_set_phase(self, phase_code):
        if self.ui.radioManual.isChecked() and (self.arduino.is_connected or self.is_sim_mode):
            self.set_lamps(phase_code)
            if self.arduino.is_connected:
                self.arduino.send_command(f"PHASE:{phase_code}")
            phase_names = {
                1: "Фаза 1: Авто Зеленый | Пешеход Красный",
                2: "Фаза 2: Авто Желтый | Пешеход Красный",
                3: "Фаза 3: Авто Красный | Пешеход Зеленый"
            }
            self.db.add_new_record(int(self.car_detected), int(self.ped_request), phase_names[phase_code], mode_id=2)

    def poll_controller(self):
        phase_names = {
            1: "Фаза 1: Авто Зеленый | Пешеход Красный",
            2: "Фаза 2: Авто Желтый | Пешеход Красный",
            3: "Фаза 3: Авто Красный | Пешеход Зеленый"
        }
        mode_id = 2 if self.ui.radioManual.isChecked() else 1

        if self.arduino.is_connected:
            try:
                data = self.arduino.read_sensor_data()
                if data:
                    car_det, ped_req, phase_code = data
                    self.car_detected = bool(car_det)
                    self.ped_request = bool(ped_req)
                    self.ui.lblSensor.setText(f"Датчик приближения авто: {'Машина обнаружена' if car_det else 'Нет машин'}")
                    self.ui.lblPedRequest.setText(f"Запрос пешехода: {'Ожидает' if ped_req else 'Нет'}")
                    self.set_lamps(phase_code)
                    self.db.add_new_record(car_det, ped_req, phase_names.get(phase_code, "Фаза 1"), mode_id)
            except Exception as e:
                print(f"Ошибка чтения порта: {e}")

        elif self.is_sim_mode:
            self.car_detected = random.choice([True, False, False])
            self.ui.lblSensor.setText(f"Датчик приближения авто: {'Машина обнаружена' if self.car_detected else 'Нет машин'}")
            if self.ui.radioAuto.isChecked():
                self.phase_ticks += 1
                if self.current_phase == 1:
                    if self.ped_request:
                        self.ped_wait_ticks += 1
                        if self.ped_wait_ticks >= 3:
                            self.set_lamps(2)
                            self.phase_ticks = 0
                    elif self.phase_ticks >= 15:
                        self.set_lamps(2)
                        self.phase_ticks = 0
                elif self.current_phase == 2 and self.phase_ticks >= 2:
                    self.set_lamps(3)
                    self.ped_request = False
                    self.ped_wait_ticks = 0
                    self.phase_ticks = 0
                elif self.current_phase == 3 and self.phase_ticks >= 5:
                    self.set_lamps(1)
                    self.phase_ticks = 0
            self.db.add_new_record(int(self.car_detected), int(self.ped_request), phase_names[self.current_phase], mode_id)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TrafficLightApp()
    window.show()
    sys.exit(app.exec())
