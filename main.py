import sys
import random
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QTimer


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

        # Состояние виртуального контроллера Arduino
        self.is_connected = False
        self.current_phase = 1      # 1: Авто Зеленый, 2: Желтый, 3: Пешеход Зеленый
        self.ped_request = False
        self.car_detected = False
        self.phase_ticks = 0        # Счетчик секунд текущей фазы
        self.ped_wait_ticks = 0     # Счетчик секунд после нажатия кнопки пешехода

        self.ui.comboPort.clear()
        self.ui.comboPort.addItem("COM3 (Arduino Uno — Эмулятор)")

        self.set_lamps(1)

        # Подключение кнопок и переключателей
        self.ui.btnConnect.clicked.connect(self.toggle_connection)
        self.ui.radioAuto.toggled.connect(self.change_mode)
        self.ui.radioManual.toggled.connect(self.change_mode)
        self.ui.btnPedestrian.clicked.connect(self.press_pedestrian_button)

        self.ui.btnPhaseCarGreen.clicked.connect(lambda: self.manual_set_phase(1))
        self.ui.btnPhaseYellow.clicked.connect(lambda: self.manual_set_phase(2))
        self.ui.btnPhasePedGreen.clicked.connect(lambda: self.manual_set_phase(3))

        # Таймер опроса контроллера (1 раз в секунду)
        self.sim_timer = QTimer(self)
        self.sim_timer.timeout.connect(self.arduino_simulation_step)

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
            self.ui.lblPhase.setText("Текущая фаза: Фаза 1 — Авто: Зеленый (15 с) | Пешеход: Красный")
        elif phase_code == 2:
            self.ui.lampCarYellow.setStyleSheet(yellow_on)
            self.ui.lampPedRed.setStyleSheet(red_on)
            self.ui.lblPhase.setText("Текущая фаза: Фаза 2 — Авто: Желтый (2 с) | Пешеход: Красный")
        elif phase_code == 3:
            self.ui.lampCarRed.setStyleSheet(red_on)
            self.ui.lampPedGreen.setStyleSheet(green_on)
            self.ui.lblPhase.setText("Текущая фаза: Фаза 3 — Авто: Красный | Пешеход: Зеленый (5 с)")

    def toggle_connection(self):
        if not self.is_connected:
            self.is_connected = True
            self.ui.btnConnect.setText("Отключить")
            self.phase_ticks = 0
            self.ped_wait_ticks = 0
            print("[COM3] Соединение с Arduino установлено. Режим: AUTO")
            self.sim_timer.start(1000)
        else:
            self.sim_timer.stop()
            self.is_connected = False
            self.ui.btnConnect.setText("Подключить")
            self.ui.lblSensor.setText("Датчик приближения авто: Отключен")
            print("[COM3] Соединение закрыто.")

    def press_pedestrian_button(self):
        if not self.is_connected:
            self.ui.lblPedRequest.setText("Запрос пешехода: Сначала нажмите «Подключить»")
            return
        if self.current_phase == 1 and not self.ped_request:
            self.ped_request = True
            self.ped_wait_ticks = 0
            self.ui.lblPedRequest.setText("Запрос пешехода: Кнопка нажата! Зеленый включится через 5 сек")
            print("[INPUT] Нажата кнопка пешехода (D7 -> LOW). Ожидание 5 сек до пешеходной фазы...")

    def change_mode(self):
        is_manual = self.ui.radioManual.isChecked()
        self.ui.groupManual.setEnabled(is_manual)
        if self.is_connected:
            mode_str = "MODE:MANUAL" if is_manual else "MODE:AUTO"
            print(f"[TX -> Arduino] {mode_str}")

    def manual_set_phase(self, phase_code):
        if self.ui.radioManual.isChecked() and self.is_connected:
            self.set_lamps(phase_code)
            print(f"[TX -> Arduino] PHASE:{phase_code} (Ручное переключение с блокировкой)")

    def arduino_simulation_step(self):
        # Имитация датчика приближения автомобилей (пин D8)
        self.car_detected = random.choice([True, False, False])
        self.ui.lblSensor.setText(
            f"Датчик приближения авто: {'Машина обнаружена (D8=1)' if self.car_detected else 'Нет машин (D8=0)'}"
        )

        # Логика автоматического режима по твоим таймингам (15с -> 2с -> 5с)
        if self.ui.radioAuto.isChecked():
            self.phase_ticks += 1

            if self.current_phase == 1:
                if self.ped_request:
                    self.ped_wait_ticks += 1
                    rem = max(0, 5 - self.ped_wait_ticks)
                    self.ui.lblPedRequest.setText(f"Запрос пешехода: Ожидание перехода ({rem} сек)...")
                    # Через 3 сек после нажатия включаем желтый (на 2 сек), итого ровно 5 сек до зеленого
                    if self.ped_wait_ticks >= 3:
                        self.set_lamps(2)
                        self.phase_ticks = 0
                else:
                    # Обычный цикл: зеленый для авто горит 15 секунд
                    rem_car = max(0, 15 - self.phase_ticks)
                    self.ui.lblPhase.setText(
                        f"Текущая фаза: Фаза 1 — Авто: Зеленый ({rem_car} с) | Пешеход: Красный"
                    )
                    if self.phase_ticks >= 15:
                        self.set_lamps(2)
                        self.phase_ticks = 0

            elif self.current_phase == 2:
                # Желтый горит 2 секунды, затем включается зеленый пешеходам
                if self.phase_ticks >= 2:
                    self.set_lamps(3)
                    self.ped_request = False
                    self.ped_wait_ticks = 0
                    self.ui.lblPedRequest.setText("Запрос пешехода: Переход разрешен (5 с)")
                    self.phase_ticks = 0

            elif self.current_phase == 3:
                # Зеленый для пешеходов горит 5 секунд, затем возврат к Фазе 1
                rem_ped = max(0, 5 - self.phase_ticks)
                self.ui.lblPhase.setText(
                    f"Текущая фаза: Фаза 3 — Авто: Красный | Пешеход: Зеленый ({rem_ped} с)"
                )
                if self.phase_ticks >= 5:
                    self.set_lamps(1)
                    self.ui.lblPedRequest.setText("Запрос пешехода: Ожидание нажатия")
                    self.phase_ticks = 0

        print(f"[RX <- Arduino] DATA:{int(self.car_detected)},{int(self.ped_request)},{self.current_phase}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TrafficLightApp()
    window.show()
    sys.exit(app.exec())
