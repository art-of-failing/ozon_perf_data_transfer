import os

import clickhouse_driver as ch
from dotenv import load_dotenv
import pandas as pd

from logger import logger

load_dotenv()
CH_LOGIN = os.getenv('ch_login')
CH_PASSWORD = os.getenv('ch_password')
CH_HOST = os.getenv('ch_host')
CH_DB = os.getenv('ch_db')

dirname = os.path.dirname(__file__)


class ClickHouse:
  #Не даем создать новый объект
  def __new__(cls, *args, **kwargs):
    if not hasattr(cls, 'instance'):
      cls.instance = super().__new__(cls)
    return cls.instance

  #Функция инициализации
  def __init__(self,user,password,host,db):
    self.client = ch.Client(
      host=host,
      port=9440,
      user=user,
      password=password,
      database=db,
      secure=True,
      verify=True,
      ca_certs=os.path.join(dirname,'RootCA.crt'),
      settings={'use_numpy': True})

    try:
      logger.log(20,'Попытка подключения к базе данных')
      self.client.execute("""SHOW TABLES FROM my_database""")
    except Exception as err:
      logger.log(50,f'Ошибка подключения к базе данных. Ошибка:{err}')

    else:
      logger.log(20,'Подключение к базе прошло успешно')

  #Функция записи значений в ClickHouse в таблицу озона
  def insert_ozon(self,df,table_name):
    try:
      logger.log(20,f'Запись данных в таблицу {table_name} в ClickHouse')
      self.client.insert_dataframe(f"""
        INSERT INTO {table_name} (
            date,
            campaign_id,
            sessions,
            clicks,
            add_to_cart,
            add_to_favorite,
            bounses,
            avg_session_time,
            in_sessions_orders,
            in_sessions_sum_revenue,
            in_sessions_sum_prices,
            attribution_orders,
            attribution_sum_revenue,
            attribution_sum_prices
        )
        VALUES""",df)
    except Exception as err:
      logger.log(50,f'Ошибка записи данных. Ошибка: {err}')

    else:
      logger.log(20,f'Было записано {len(df)} строк за {round(self.client.last_query.elapsed,2)} cек')
  
  #Функция записи значений в ClickHouse в таблицу озона
  def insert_direct(self,df,table_name):
    try:
      logger.log(20,f'Запись данных в таблицу {table_name} в ClickHouse')
      self.client.insert_dataframe(f"""
        INSERT INTO {table_name} (
            date,
            campaign_id,
            campaign_name,
            impressions,
            clicks,
            cost
        )
        VALUES""",df)
    except Exception as err:
      logger.log(50,f'Ошибка записи данных. Ошибка: {err}')

    else:
      logger.log(20,f'Было записано {len(df)} строк за {round(self.client.last_query.elapsed,2)} cек')

  #Функция удаления данных из ClickHouse, для избегания дублирования
  def delete(self,start:str,end:str,table_name:str):
    end = end
    try:
      self.client.execute(f"""
        DELETE FROM  {table_name}
        WHERE date BETWEEN %(start)s AND %(end)s""",
        {'start':start,'end':end})
    except Exception as err:
      logger.log(50,f'Ошибка при удалении данных из таблицы. Ошибка: {err}')

    else:
     logger.log(20,f'Данные за период с {start} по {end} удалены')

DB = ClickHouse(CH_LOGIN,CH_PASSWORD,CH_HOST,CH_DB)