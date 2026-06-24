import os
import requests
import time
from datetime import datetime, timedelta

from dotenv import load_dotenv
import pandas as pd

from logger import logger

class YndexDirect:
    def __init__(self,login,token):
        self.login = login
        self.token = token

    def get_data(self,date1,date2):
        report_name = f"{self.login} {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        url = 'https://api.direct.yandex.com/json/v5/reports'

        headers = {
            'Authorization': f'Bearer {self.token}',
            'Accept-Language': 'en',
            'Client-Login': self.login,
            'processingMode': 'auto',
            'returnMoneyInMicros': 'false',
            'skipReportHeader': 'true',
            'skipReportSummary': 'true'
        }

        data = {
            'params': {
                'SelectionCriteria': {
                    'DateFrom': date1,
                    'DateTo': date2
                },
                'FieldNames': ['Date','CampaignId','CampaignName','Impressions','Clicks','Cost'],
                'ReportName': report_name,
                'ReportType': 'CUSTOM_REPORT',
                'DateRangeType': 'CUSTOM_DATE',
                'Format': 'TSV',
                'IncludeVAT': 'YES'
            }
        }

        try:
            logger.log(20,f'Отправляем запрос на получение данных Директа')
            response = requests.post(url=url,headers=headers,json=data)
        except requests.RequestException as e:
            logger.log(50,f'Ошибка при формировании запроса к API Директа: {e}')
        else:
            if response.status_code == 200:
                self.data = response.text
                logger.log(20,f'Данные Директа получены')
                return True
            elif response.status_code == 201:
                logger.log(20,f'Отчет Директа поставлен в очередь на формирование')

                delay = int(response.headers['retryIn'])
                k=0
                time.sleep(delay)
                
                while k<21:
                    logger.log(20,f'Повторная попытка получения данных Директа')
                    response = requests.post(url=url,headers=headers,json=data)

                    if response.status_code == 200:
                        self.data = response.text
                        logger.log(20,f'Данные Директа получены')
                        return True
                    elif response.status_code == 202:
                        logger.log(20,f'Отчет Директа еще не сформирован, повторная попытка через {delay}')
                    else:
                        logger.log(50,f'Ошибка при формировании отчета Директа: {response.text}')

                    time.sleep(delay)
                    k += 1

            elif response.status_code == 400:
                logger.log(50,f'Ошибка в параметрах запроса либо превышено ограничение на количество запросов или отчетов в очереди: {response.text}')
            elif response.status_code == 500:
                logger.log(50,f'При формировании отчета произошла ошибка на сервере: {response.text}')
            else:
                logger.log(50,f'При формировании отчета произошла ошибка: {response.text}')
    
    def transform_data_to_df(self):
        try:
            lines = self.data.strip().split('\n')
            data = [line.split('\t') for line in lines]
            data_df = pd.DataFrame(data[1:], columns=data[0])
            data_df.columns = ['date','campaign_id','campaign_name','impressions','clicks','cost']
            data_df['date'] = pd.to_datetime(data_df['date'],format='%Y-%m-%d')
            self.data_df = data_df
            logger.log(20,f'Датафрейм подготовлен к загрузке')
            return data_df
        except Exception as e:
            logger.log(50,f'Ошибка обработки датафрейма директа: {e}')


load_dotenv()

YD_CLIENT_LOGIN = os.getenv('yd_login')
YD_TOKEN = os.getenv('yd_token')

YD = YndexDirect(YD_CLIENT_LOGIN,YD_TOKEN)

if __name__ == '__main__':
    YD.get_data('2026-05-01','2026-06-21')
    YD.transform_data_to_df()
    print(YD.data_df)