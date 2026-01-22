import requests
import time
import json

APP_ID = "1093669726701058368"
URL = "https://app.rakuten.co.jp/services/api/Travel/VacantHotelSearch/20170426"

def main():
    print('大阪のホテルを検索中...')

    params = {
        'applicationId': APP_ID,
        'format': 'json',
        'largeClassCode': "japan",
        "middleClassCode": "osaka",
        'smallClassCode': "shi",
        'detailClassCode': "umeda",
        "checkinDate": "2026-02-20",
        'checkoutDate': "2026-02-21",
        'adultNum': 1,
        'hits': 5,
    }

    response = requests.get(URL, params=params)
    print("ステータスコード:", response.status_code)
    print("返ってきた中身:", response.text[:500])

    if response.status_code == 200:
        data = response.json()
        hotels = data.get('hotels', [])

        print(f'データが{len[hotels]}件見つかりました。')

        for hotel in hotels:
            info = hotel[0]['hotelBasicInfo']
            name = info['hotelName']
            price = info['hotelMinCharge']
            print(f"🏨 {name}: ¥{price}〜")

    else: print('エラーが発生しました.')

if __name__ == "__main__":
    main()