#Импортируем библиотеки
from datetime import datetime, timedelta
import os

from dotenv import load_dotenv
import pandas as pd

from clickhouse import DB
from ozon import OZON
from yandex_direct import YD

#Получаем названия таблиц БД
load_dotenv()
CH_DIRECT_TABLE = os.getenv('ch_direct_table')
CH_OZON_TABLE = os.getenv('ch_ozon_table')

#Получаем время для выгрузки отчета. Используем 30 дней, так как это окно атрибуции Озон.
today = datetime.today()
yesterday = (datetime.today() - timedelta(1)).strftime('%Y-%m-%d')
last_date = (today - timedelta(30)).strftime('%Y-%m-%d')

#С помощью класса OZON получаем и преобразуем данные Озон в датафрейм
OZON.reqest_trafic_report(last_date,yesterday)
OZON.get_trafic_data_link()
OZON.get_trafic_data()

ozone_data = OZON.transform_df()

#Удаляем данные из БД за выгруженный период, чтобы избежать дублирования.
DB.delete(last_date,yesterday,CH_OZON_TABLE)

#Загружаем в БД данные Озон
DB.insert_ozon(ozone_data,CH_OZON_TABLE)

#С помощью класса YD получаем и преобразуем данные Директа в датафрейм
YD.get_data(last_date,yesterday)
YD.transform_data_to_df()

#Удаляем данные из БД за выгруженный период, чтобы избежать дублирования.
DB.delete(last_date,yesterday,CH_DIRECT_TABLE)
#Загружаем в БД данные Директа
DB.insert_direct(YD.data_df,CH_DIRECT_TABLE)