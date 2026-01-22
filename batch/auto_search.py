import requests
import json
import time

APP_ID = "1093669726701058368"

def ensure_list(obj):
    if isinstance(obj, list):
        return obj
    return [obj]

def main():
    print("大阪を掘り下げて探しています...")

    area_url = "https://app.rakuten.co.jp/services/api/Travel/GetAreaClass/20131024"
    area_params = {"format": "json", "applicationId": APP_ID}
    
    search_params = {
        'applicationId': APP_ID,
        'format': 'json',
        'largeClassCode': "japan",
        "middleClassCode": "osaka",
        "checkinDate": "2026-02-20",
        'checkoutDate': "2026-02-21",
        'adultNum': 1,
        'hits': 3,
    }
    
    location_name = "大阪"

    try:
        resp = requests.get(area_url, params=area_params)
        data = resp.json()
        
        large_classes = ensure_list(data["areaClasses"]["largeClasses"][0]["largeClass"])
        middle_classes = ensure_list(large_classes[1]["middleClasses"])

        target_middle = None
        for middle in middle_classes:
            m_data = ensure_list(middle["middleClass"])[0]
            if m_data["middleClassCode"] == "osaka":
                target_middle = ensure_list(middle["middleClass"])
                break
        
        if not target_middle:
            print("❌ 大阪が見つかりませんでした")
            return

        small_classes = ensure_list(target_middle[1]["smallClasses"])
        
        first_small_wrapper = ensure_list(small_classes[0]["smallClass"])
        first_small_info = first_small_wrapper[0]
        
        search_params['smallClassCode'] = first_small_info['smallClassCode']
        location_name = first_small_info['smallClassName']
        
        if len(first_small_wrapper) > 1 and "detailClasses" in first_small_wrapper[1]:
            print(f"ℹ️ '{location_name}' は詳細指定が必要です。さらに掘り下げます...")
            
            details = ensure_list(first_small_wrapper[1]["detailClasses"])
            first_detail = ensure_list(details[0]["detailClass"])[0]
            
            search_params['detailClassCode'] = first_detail['detailClassCode']
            location_name = f"{location_name} > {first_detail['detailClassName']}"
            
        print(f"ターゲット決定: {location_name}")
        print("--------------------------------------------------")

    except Exception as e:
        print(f"エリア解析エラー: {e}")
        return

    # 2. ホテル検索実行
    print(f"🔍 {location_name} のホテルを検索します...")
    search_url = "https://app.rakuten.co.jp/services/api/Travel/VacantHotelSearch/20170426"

    resp = requests.get(search_url, params=search_params)
    
    if resp.status_code == 200:
        data = resp.json()
        hotels = data.get('hotels', [])
        if hotels:
            print(f"🎉 {len(hotels)}件 ヒットしました！")
            
            for hotel_wrapper in hotels:
                hotel_data = hotel_wrapper['hotel']
                
                info = hotel_data[0]['hotelBasicInfo']
                
                price = info['hotelMinCharge']
                name = info['hotelName']
                
                print(f"🏨 {name} : ¥{price}〜")
                
                addr1 = info.get('address1', '')
                addr2 = info.get('address2', '')
                print(f"   (住所: {addr1} {addr2})")
                print("---")

        else:
            print("結果0件（満室または条件が厳しい）")

if __name__ == "__main__":
    main()