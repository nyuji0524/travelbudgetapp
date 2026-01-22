import requests
import json

URL = "https://app.rakuten.co.jp/services/api/Travel/GetAreaClass/20131024"
APP_ID = "1093669726701058368"

def main():
    print("データ構造を確認します...")
    
    params = {
        "format": "json",
        "applicationId": APP_ID
    }

    response = requests.get(URL, params=params)
    data = response.json()

    print(json.dumps(data, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()