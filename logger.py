#Класс для логирования

#импортируем библиотеки
from datetime import datetime
import os
import sys

from dotenv import load_dotenv
import logging

#Получаем путь к папке с логами
load_dotenv()
LOG_PATH = os.getenv('log_path')


class Logger:
  """
    Класс для работы с логгером. Логи будут появлятся каждый день в указаннйо папке с названием {Дата запуска}.log.

    Параметры инициализации
    ---------
    path : str
        Путь до папки с логами. Если папки не существует, при инициализации класса она будет создана.

    Функции
    --------
    log()
        Функция для логирования. На вход принимает уровень и текст сообщения.
  """
  #Не даем создать новый объект, используя шаблон синглтон
  def __new__(cls, *args, **kwargs):
    if not hasattr(cls, 'instance'):
      cls.instance = super().__new__(cls)
    return cls.instance

  #Функция инициализации
  def __init__(self,path):
    if hasattr(self, 'logger'):
      return
    
    dirname = os.path.dirname(__file__)

    self.path = os.path.join(dirname,path)

    #Создаем попку, если ее еще нет
    os.makedirs(self.path, exist_ok=True)

    #Создаем логгер
    self.logger = logging.getLogger('logger')
    self.logger.setLevel(logging.INFO)

    self.logger.handlers.clear()

    #Создаем обработчик для файла
    self.file_name = os.path.join(self.path, datetime.strftime(datetime.today(),'%Y-%m-%d')+'.log')
    self.file_handler = logging.FileHandler(self.file_name,encoding='UTF-8')
    self.file_handler.setLevel(logging.INFO)

    # Задем форматирование для записей лога
    self.formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    self.file_handler.setFormatter(self.formatter)

    # Добавляем обработчик к логгеру
    self.logger.addHandler(self.file_handler)

  #Функция для записи логов
  def log(self,level,text):
    """
        Записывает сообщение в лог с указанным уровнем важности.

        Параметры
        ---------
        level : int
            Уровень логирования. Допустимые значения: 
              10 - DEBUG
              20 - INFO
              30 - WARNING
              40 - ERROR
              50 - CRITICAL. После записи лога останавливает выполнение программы.
        text : str
            Текст сообщения, которое нужно записать.

        Примеры
        --------
        >>> logger = Logger()
        >>> logger.log(20, 'Процесс запущен')
        >>> logger.log(50, 'Произошла критическая ошибка')
    """
    if level == 10:
      self.logger.debug(text)
    elif level == 20:
      self.logger.info(text)
    elif level == 30:
      self.logger.warning(text)
    elif level == 40:
      self.logger.error(text)
    elif level == 50:
      self.logger.critical(text)
      sys.exit('Критическая ошибка')

logger = Logger(LOG_PATH)