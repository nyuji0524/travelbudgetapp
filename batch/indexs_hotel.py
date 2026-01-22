import requests
import json
import meilisearch
import time

APP_ID = "1093669726701058368"
MEILI_MASTER_KEY = "masterKey"
MEILI_URL = "http://meilisearch:7700"

def ensure_list(obj):
    if isinstance(obj, list): return obj
    return [obj]

def main():
    print("スマート検索...")

    try:
        client = meilisearch.Client(MEILI_URL, MEILI_MASTER_KEY)
        index = client.index('hotels')
        index.update_filterable_attributes(['id', 'price', 'review'])
        print("Meilisearch接続OK")
    except Exception as e:
        print(f"Meilisearch接続エラー: {e}")
        return

    print("エリア情報を解析中...")
    area_url = "https://app.rakuten.co.jp/services/api/Travel/GetAreaClass/20131024"
    search_params = {
        'applicationId': APP_ID,
        'format': 'json',
        'largeClassCode': "japan",
        "middleClassCode": "osaka",
        "checkinDate": "2026-02-20",
        'checkoutDate': "2026-02-21",
        'adultNum': 1,
        'hits': 30,
    }

    try:
        resp = requests.get(area_url, params={"format": "json", "applicationId": APP_ID})
        data = resp.json()
        
        large = ensure_list(data["areaClasses"]["largeClasses"][0]["largeClass"])
        middle_list = ensure_list(large[1]["middleClasses"])
        
        target_middle = None
        for m in middle_list:
            if ensure_list(m["middleClass"])[0]["middleClassCode"] == "osaka":
                target_middle = ensure_list(m["middleClass"])
                break
        
        if not target_middle:
            print("大阪エリアが見つかりません")
            return


        small_list = ensure_list(target_middle[1]["smallClasses"])
        first_small = ensure_list(small_list[0]["smallClass"])
        

        search_params['smallClassCode'] = first_small[0]['smallClassCode']
        area_name = first_small[0]['smallClassName']
        
        if len(first_small) > 1 and "detailClasses" in first_small[1]:
            details = ensure_list(first_small[1]["detailClasses"])
            first_detail = ensure_list(details[0]["detailClass"])[0]
            search_params['detailClassCode'] = first_detail['detailClassCode']
            area_name += f" > {first_detail['detailClassName']}"
            print(f"ℹ️ 詳細エリアで検索します: {area_name}")
        else:
            print(f"ℹ️ 小エリアで検索します: {area_name}")

    except Exception as e:
        print(f"❌ エリア解析失敗: {e}")
        return

    search_url = "https://app.rakuten.co.jp/services/api/Travel/VacantHotelSearch/20170426"
    
    print(f"📡 検索実行 (Attempt 1)...")
    resp = requests.get(search_url, params=search_params)
    hotels_raw = []
    
    if resp.status_code == 200:
        hotels_raw = resp.json().get('hotels', [])

    if not hotels_raw and 'detailClassCode' in search_params:
        print("⚠️ 0件でした。詳細条件を外して範囲を広げます...")
        del search_params['detailClassCode'] # 詳細コードを削除
        
        print(f"📡 検索実行 (Attempt 2: 範囲拡大)...")
        resp = requests.get(search_url, params=search_params)
        if resp.status_code == 200:
            hotels_raw = resp.json().get('hotels', [])

    # --- 4. 結果の保存 ---
    if not hotels_raw:
        print("❌ 条件を緩めても0件でした。日付や人数を変えてみてください。")
        # デバッグ用にパラメータを表示
        print("送信パラメータ:", json.dumps(search_params, indent=2))
        return

    print(f"🔍 {len(hotels_raw)}件 ヒット！ Meilisearchに保存します...")
    documents = []

    for hotel_wrapper in hotels_raw:
        try:
            hotel_data = hotel_wrapper['hotel']
            info = hotel_data[0]['hotelBasicInfo']
            
            doc = {
                'id': str(info['hotelNo']),
                'name': info['hotelName'],
                'price': info['hotelMinCharge'],
                'address': info['address1'] + info['address2'],
                'url': info['hotelInformationUrl'],
                'image': info.get('hotelImageUrl', ''),
                'review': info.get('reviewAverage', 0)
            }
            documents.append(doc)
        except Exception:
            continue

    if documents:
        task = index.add_documents(documents)
        print(f"🎉 送信完了！ (Task UID: {task.task_uid})")
        print("👉 http://localhost:7700 でデータを確認できます")
    else:
        print("❌ データ整形に失敗しました")

if __name__ == "__main__":
    main()