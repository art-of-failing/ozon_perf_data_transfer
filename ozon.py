import io
import os
import requests
import time

from dotenv import load_dotenv
import pandas as pd

from logger import logger

load_dotenv()
OZON_CLIENT_ID = os.getenv('ozon_client_id')
OZON_CLIENT_SECRET = os.getenv('ozon_client_secret')

class Ozon:
    """
        Класс для работы с Ozon Performance Api. 

        Параметры инициализации
        ---------
        client_id : str
        client_secret : str

        Функции
        --------
        reqest_trafic_report(date1,date2)
            Функция запрашивает отчет по внешнему трафику за указанные даты
        get_trafic_data_link()
            Функция получает ссылку на отчет для скачивания
        get_trafic_data()
            Функция выгружает данные по ссылке и преобразует их в датафрейм
        transform_df()
            Функция обрабатывает датафрейм для последующей загрузки в БД
    """
    def __init__(self,client_id,client_secret):
        url = 'https://api-performance.ozon.ru/api/client/token'

        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        data = {
            "client_id":client_id,
            "client_secret":client_secret,
            "grant_type":"client_credentials"
        }

        try:
            response = requests.post(url=url,headers=headers,json=data)
        except requests.RequestException as e:
            logger.log(50,f'Ошибка сети на этапе получения токена: {e}')
        else:
            if response.status_code == 200:
                self.token = response.json()['access_token']
                logger.log(20,'Токен получен')
            else:
                logger.log(50,f'Запрос на получение токена вернул ошибку: {response.content}')
    

    def reqest_trafic_report(self,date1,date2):
        """
            Функция запрашивает отчет по внешнему трафику за указанные даты.

            Параметры
            ---------
            date1 : str - Начало отчётного периода. Дата должна быть не ранее 1 января 2022 года.
            date2 : str - онец отчётного периода. Дата должна быть позднее date1 не больше чем на 3 месяца. Если дата позднее трёх месяцев, отчёт сформируется за 3 месяца с даты, указанной в date1.
        """
        url = 'https://api-performance.ozon.ru/api/client/vendors/statistics'

        headers ={
            'Authorization': f'Bearer {self.token}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }

        data = {
            'dateFrom': date1,
            'dateTo': date2,
            'type': 'TRAFFIC_SOURCES'
        }


        try:
            response = requests.post(url=url,headers=headers,json=data)
        except requests.RequestException as e:
            logger.log(50,f'Ошибка сети на этапе формирования отчета: {e}')
        else:
            if response.status_code == 200:
                self.last_uuid = response.json()['UUID']
                logger.log(20,'Отчет отправел на формирование')
            else:
                logger.log(50,f'Запрос на формирование отчета вернул ошибку: {response.content}')

    def get_trafic_data_link(self):
        """
            Функция получает ссылку на отчет для скачивания. 
        """

        url = f'https://api-performance.ozon.ru/api/client/vendors/statistics/{self.last_uuid}'

        headers ={
            'Authorization': f'Bearer {self.token}',
            'Accept': 'application/json'
        }

        params = {
            'vendor': 'true'
        }

        delay = 5

        for attempt in range(1, 6):
            try:
                logger.log(20,f'Попытка {attempt}/5 получить ссылку на отчет')
                response = requests.get(url=url,headers=headers,params=params)
            except requests.RequestException as e:
                logger.log(40,f'Ошибка сети на попытке {attempt}: {e}')
            else:
                if response.status_code == 200: 

                    if response.json()['state'] == 'OK':
                        self.last_report_link = response.json()['link']
                        logger.log(20,'Ссылка на отчет получена')
                        return True

                    elif response.json()['state'] in ('IN_PROGRESS','NOT_STARTED'):
                        logger.log(20,f'Отчет еще формируется, ждем {delay} секунд')
                        time.sleep(delay)
                        delay += 5

                    else:
                        logger.log(50,f'Не удалось сформировать отчет с UUID {self.last_uuid}')

                else:
                    logger.log(50,f'Запрос на формирование отчета вернул ошибку: {response.content}')
        
        logger.log(50,'Не удалось получить данные за 5 попыток')
    

    def get_trafic_data(self):
        """
            Функция выгружает данные по ссылке и преобразует их в датафрейм.
        """
        url = f'https://api-performance.ozon.ru{self.last_report_link}'

        headers ={
            'Authorization': f'Bearer {self.token}',
            'Accept': 'application/json'
        }

        try:
            response = requests.get(url=url,headers=headers)
        except requests.RequestException as e:
            logger.log(50,f'Ошибка сети на этапе получения файла: {e}')
        else:
            excel_file = io.BytesIO(response.content)
            self.trafic_df = pd.read_excel(excel_file)
            logger.log(20,f'Данные получены')
            return self.trafic_df
    
    def transform_df(self):
        """
            Функция обрабатывает датафрейм для последующей загрузки в БД.
        """
        try:
            df = self.trafic_df[['Дата',
                    'Campaign',
                    'Сессии',
                    'Переходы на карточку товара',
                    'Добавления в корзину',
                    'Добавления в избранное',
                    'Отказы',
                    'Средняя длительность сессии чч:мм:сс',
                    'Заказано товаров в рамках сессии (шт.)',
                    'Суммарная стоимость товаров, заказанных в рамках сессии (руб.)',
                    'Суммарная цена товаров, заказанных в рамках сессии (руб.)',
                    'Заказано товаров в рамках окна атрибуции (шт.)',
                    'Суммарная стоимость товаров, заказанных в рамках окна атрибуции (руб.)',
                    'Суммарная цена товаров, заказанных в рамках окна атрибуции (руб.)']
                    ]
            
            df.columns = ['date',
                    'campaign_id',
                    'sessions',
                    'clicks',
                    'add_to_cart',
                    'add_to_favorite',
                    'bounses',
                    'avg_session_time',
                    'in_sessions_orders',
                    'in_sessions_sum_revenue',
                    'in_sessions_sum_prices',
                    'attribution_orders',
                    'attribution_sum_revenue',
                    'attribution_sum_prices']
            
            df['date'] = pd.to_datetime(df['date'],format='%Y-%m-%d')
            df['avg_session_time'] = pd.to_timedelta(df['avg_session_time']).dt.total_seconds().astype(int)
            df['campaign_id'] = df['campaign_id'].str.split('|').str[0].str.split('_').str.get(3)

            gruoped_df = (df
                        .groupby(['date','campaign_id'])[['sessions',
                            'clicks',
                            'add_to_cart',
                            'add_to_favorite',
                            'bounses',
                            'avg_session_time',
                            'in_sessions_orders',
                            'in_sessions_sum_revenue',
                            'in_sessions_sum_prices',
                            'attribution_orders',
                            'attribution_sum_revenue',
                            'attribution_sum_prices']].agg(
                                {
                                    'sessions': 'sum',
                                    'clicks':'sum',
                                    'add_to_cart':'sum',
                                    'add_to_favorite':'sum',
                                    'bounses':'sum',
                                    'avg_session_time':'mean',
                                    'in_sessions_orders':'sum',
                                    'in_sessions_sum_revenue':'sum',
                                    'in_sessions_sum_prices':'sum',
                                    'attribution_orders':'sum',
                                    'attribution_sum_revenue':'sum',
                                    'attribution_sum_prices':'sum'
                                }
                            ).reset_index())
            logger.log(20,f'Датафрейм подготовлен к загрузке')
            return gruoped_df
        except Exception as e:
            logger.log(50,f'Ошибка обработки датафрейма озон: {e}')




OZON = Ozon(OZON_CLIENT_ID,OZON_CLIENT_SECRET)

if __name__ == '__main__':
    OZON.reqest_trafic_report('2026-06-01','2026-06-10')
    OZON.get_trafic_data_link()
    OZON.get_trafic_data()
    df = OZON.transform_df()
    print(df)
