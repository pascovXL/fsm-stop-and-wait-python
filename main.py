import random
import time

# Конфигурационные параметры симулятора

PACKET_LOSS_PROB = 0.2  # Вероятность потери пакета (20%)
ACK_LOSS_PROB = 0.2  # Вероятность потери подтверждения ACK (20%)
TIMEOUT = 5  # Время ожидания ответа в секундах
NUM_PACKETS = 5  # Количество пакетов для отправки


# Класс Packet - представляет пакет данных в стиле C-struct

class Packet:
    __slots__ = ('seq', 'data')  # Ограничиваем атрибуты для экономии памяти

    def __init__(self, seq: int, data: str):
        self.seq = seq  # Номер последовательности (0 или 1)
        self.data = data  # Данные пакета


# Конечный автомат отправителя

class SenderFSM:
    # Состояния конечного автомата отправителя

    WAIT_FOR_SEND = 'WAIT_FOR_SEND'  # Состояние: Ожидание данных для отправки
    WAIT_FOR_ACK = 'WAIT_FOR_ACK'  # Состояние: Ожидание подтверждения ACK

    # События, которые обрабатывает автомат отправителя

    EVT_SEND_REQUEST = 'SEND_REQUEST'  # Событие: Запрос на отправку данных
    EVT_ACK_RECEIVED = 'ACK_RECEIVED'  # Событие: ACK успешно получен
    EVT_TIMEOUT = 'TIMEOUT'  # Событие: Истекло время ожидания
    EVT_ACK_ARRIVED = 'ACK_ARRIVED'  # Событие: ACK прибыл (внутреннее от канала)

    def __init__(self, receiver):

        # Инициализация начального состояния

        self.state = self.WAIT_FOR_SEND  # Начинаем с ожидания отправки
        self.receiver = receiver  # Ссылка на автомат получателя для взаимодействия
        self.packet = None  # Текущий отправляемый пакет
        self._ack_flag = False  # Флаг получения ACK

        # Таблица переходов конечного автомата:
        # (текущее_состояние, событие) → (действие, следующее_состояние)

        self._transitions = {

            # При запросе отправки в состоянии ожидания - отправляем пакет и переходим к ожиданию ACK

            (self.WAIT_FOR_SEND, self.EVT_SEND_REQUEST): (self._action_send, self.WAIT_FOR_ACK),

            # При получении ACK в состоянии ожидания - обрабатываем ACK и возвращаемся к ожиданию отправки

            (self.WAIT_FOR_ACK, self.EVT_ACK_RECEIVED): (self._action_ack, self.WAIT_FOR_SEND),

            # При таймауте в состоянии ожидания ACK - повторно отправляем пакет

            (self.WAIT_FOR_ACK, self.EVT_TIMEOUT): (self._action_resend, self.WAIT_FOR_ACK),

            # При внутреннем событии прибытия ACK - устанавливаем флаг

            (self.WAIT_FOR_ACK, self.EVT_ACK_ARRIVED): (self._action_flag, self.WAIT_FOR_ACK),
        }

    # Основной метод обработки событий конечным автоматом

    def process_event(self, event):

        # Формируем ключ для поиска в таблице переходов

        key = (self.state, event)

        # Проверяем, существует ли такой переход в таблице

        if key not in self._transitions:
            print(f"Предупреждение: Неопределенный переход state={self.state}, event={event}")
            return

        # Получаем действие и следующее состояние из таблицы переходов

        action, next_state = self._transitions[key]

        # Выполняем действие, связанное с переходом

        action()

        # Переходим в следующее состояние

        self.state = next_state
        print(f"Отправитель: Перешел в состояние '{self.state}'")

    # Действие: Отправка пакета данных

    def _action_send(self):
        print(f"Отправитель: Отправляю пакет seq={self.packet.seq} data='{self.packet.data}'")

        # Симуляция работы канала связи с вероятностью потери пакета

        if random.random() < PACKET_LOSS_PROB:
            print("Канал связи: Пакет потерян!")
        else:
            print("Канал связи: Пакет успешно доставлен")

            # Если пакет доставлен, передаем событие приема пакета автомату получателя

            self.receiver.process_event(ReceiverFSM.EVT_PACKET_ARRIVED, self.packet)

        # Запускаем таймер ожидания подтверждения ACK

        self._wait_for_ack()

    # Метод ожидания подтверждения ACK с таймаутом

    def _wait_for_ack(self):
        print("Отправитель: Запускаю таймер ожидания ACK...")
        start = time.time()  # Запоминаем время начала ожидания
        self._ack_flag = False  # Сбрасываем флаг получения ACK

        # Цикл ожидания в течение времени TIMEOUT

        while time.time() - start < TIMEOUT:
            # Проверяем, не установлен ли флаг получения ACK
            if self._ack_flag:
                print("Отправитель: ACK получен в течение таймаута")

                # Если ACK получен, преобразуем внутреннее событие в событие получения ACK

                self.process_event(self.EVT_ACK_RECEIVED)
                return
            time.sleep(0.01)  # Небольшая пауза для уменьшения нагрузки на CPU

        # Если время вышло и ACK не получен

        print("Отправитель: Таймаут! ACK не получен")
        self.process_event(self.EVT_TIMEOUT)

    # Действие: Повторная отправка пакета при таймауте

    def _action_resend(self):
        print("Отправитель: Таймаут! Повторно отправляю пакет...")
        self._action_send()  # Вызываем метод отправки пакета

    # Действие: Установка флага получения ACK (внутреннее событие)

    def _action_flag(self):
        print("Отправитель: Получил уведомление о прибытии ACK")
        self._ack_flag = True  # Устанавливаем флаг, который увидит _wait_for_ack

    # Действие: Обработка успешно полученного подтверждения ACK

    def _action_ack(self):
        print(f"Отправитель: Подтверждение ACK {self.packet.seq} успешно обработано")


# Конечный автомат получателя

class ReceiverFSM:
    # Состояния конечного автомата получателя

    WAIT_FOR_PACKET = 'WAIT_FOR_PACKET'  # Состояние: Ожидание пакета

    # События, которые обрабатывает автомат получателя

    EVT_PACKET_ARRIVED = 'PACKET_ARRIVED'  # Событие: Пакет прибыл

    def __init__(self, sender):

        # Инициализация начального состояния

        self.state = self.WAIT_FOR_PACKET  # Начинаем с ожидания пакета
        self.sender = sender  # Ссылка на автомат отправителя для отправки ACK

        # Таблица переходов конечного автомата получателя

        self._transitions = {

            # При получении пакета в состоянии ожидания - обрабатываем его и остаемся в том же состоянии

            (self.WAIT_FOR_PACKET, self.EVT_PACKET_ARRIVED): (self._action_recv, self.WAIT_FOR_PACKET),
        }

    # Основной метод обработки событий конечным автоматом получателя

    def process_event(self, event, packet=None):

        # Формируем ключ для поиска в таблице переходов

        key = (self.state, event)

        # Проверяем, существует ли такой переход в таблице

        if key not in self._transitions:
            print(f"Предупреждение: Неопределенный переход state={self.state}, event={event}")
            return

        # Получаем действие и следующее состояние из таблицы переходов

        action, next_state = self._transitions[key]

        # Выполняем действие, передавая ему пакет (если есть)

        action(packet)

        # Переходим в следующее состояние

        self.state = next_state
        print(f"Получатель: Перешел в состояние '{self.state}'")

    # Действие: Обработка полученного пакета

    def _action_recv(self, packet):
        print(f"Получатель: Пакет получен seq={packet.seq} data='{packet.data}'")

        # Эмуляция обработки пакета на уровне приложения

        print(f"Получатель: Данные '{packet.data}' доставлены приложению")

        # Отправка подтверждения ACK отправителю

        print(f"Получатель: Отправляю подтверждение ACK seq={packet.seq}")

        # Симуляция работы канала связи с вероятностью потери ACK

        if random.random() < ACK_LOSS_PROB:
            print("Канал связи: Подтверждение ACK потеряно!")
        else:
            print("Канал связи: Подтверждение ACK доставлено")
            # Если ACK доставлен, передаем событие автомату отправителя
            self.sender.process_event(SenderFSM.EVT_ACK_ARRIVED)


# Главная функция-симулятор протокола Stop-and-Wait

def simulator():
    print("=== Запуск симулятора протокола Stop-and-Wait ===")
    print(f"Параметры: Потеря пакетов {PACKET_LOSS_PROB * 100}%, Потеря ACK {ACK_LOSS_PROB * 100}%, Таймаут {TIMEOUT}с")
    print()

    # Создаем автоматы отправителя и получателя с перекрестными ссылками
    # Сначала создаем получателя с временным значением None для отправителя

    receiver = ReceiverFSM(None)

    # Затем создаем отправителя, передавая ему ссылку на получателя

    sender = SenderFSM(receiver)

    # Устанавливаем ссылку на отправителя в получателе

    receiver.sender = sender

    # Цикл отправки всех пакетов

    for i in range(1, NUM_PACKETS + 1):
        print(f"\n--- Обработка пакета {i}/{NUM_PACKETS} ---")

        # Создаем новый пакет с чередующимся номером последовательности (0, 1, 0, 1, ...)

        pkt = Packet(seq=(i - 1) % 2, data=f"Сообщение {i}")
        print(f"Создан пакет: seq={pkt.seq}, data='{pkt.data}'")

        # Устанавливаем пакет в автомате отправителя

        sender.packet = pkt

        # Запускаем процесс отправки, инициируя событие запроса отправки

        sender.process_event(SenderFSM.EVT_SEND_REQUEST)

    print("\n=== Симуляция завершена ===")


if __name__ == "__main__":
    simulator()
