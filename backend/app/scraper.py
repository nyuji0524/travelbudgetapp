import asyncio
from playwright.async_api import async_playwright

# スクレイピング対策：まるで人間がMacのChromeでアクセスしているように見せかける設定
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

async def scrape_google_flights(origin: str, destination: str, date: str):
    """
    指定された条件でGoogle Flightsを検索し、最安値を取得する関数
    date形式: YYYY-MM-DD
    """
    url = f"https://www.google.com/travel/flights?q=Flights+to+{destination}+from+{origin}+on+{date}+one+way&curr=JPY&hl=ja"
    
    print(f"✈️ Accessing: {url}")

    async with async_playwright() as p:
        # ブラウザを起動 (headless=True は画面を出さない設定。Docker内では必須)
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu"
            ]
        )
        
        # 新しいタブを開く（ここでUserAgentを設定してロボットバレを防ぐ）
        context = await browser.new_context(
            user_agent=USER_AGENT,
            locale="ja-JP",
            timezone_id="Asia/Tokyo"
            )
        page = await context.new_page()

        try:
            # 1. ページを開く
            await page.goto(url, timeout=60000) # 60秒待つ設定

            # 2. 読み込み待ち
            # Googleフライトの結果が出るところまで待つ（クラス名は変わる可能性大なので、汎用的な待ち方をする）
            # 'Sort by price' のような要素が出るのを待つイメージ
            await page.wait_for_timeout(5000) # 単純に5秒待ってみる（最初はこれでOK）

            # デバッグ用：画面が見えないのでスクリーンショットを撮って保存しておく
            await page.screenshot(path=f"debug_{date}.png")
            print("📸 Screenshot saved.")

            # 3. 価格を取得する (ここが最難関！)
            # Googleのクラス名は ".YMlIz" のようにランダムな文字列が多いです。
            # そこで、「ARIAラベル」や「通貨記号」を頼りに探すのがプロのコツです。
            
            # 例: "12,345円" というテキストを含んでいそうな要素を探す
            # ページ内のテキストを全部取得して解析してみるアプローチ
            content = await page.content()
            
            # Playwrightの強力なロケータ機能で「円」が含まれる要素を探す
            # 実際にはもっと厳密なセレクタが必要ですが、まずは単純にトライ
            price_elements = page.locator('span[aria-label*="円"]')
            
            # 見つかった要素の数をチェック
            count = await price_elements.count()
            print(f"💰 Found {count} price elements.")

            if count > 0:
                # 最初の要素（たぶん最安値）のテキストを取得
                price_text = await price_elements.first.inner_text()
                print(f"🎉 Detected Price: {price_text}")
                clean_price = price_text.replace("￥", "").replace(",", "").replace("¥", "").strip()
                try:
                    price_int = int(clean_price)
                except ValueError:
                    print(f"⚠️ Could not convert '{clean_price}' to int")
                    price_int = -1 # エラー時は -1

                return {"price": price_int, "currency": "JPY", "url": url}
            
            fallback_element = page.locator('.YMlIz').first
            if await fallback_element.count() > 0:
                price_text = await fallback_element.inner_text()
                print(f"🎉 Detected Price (Fallback): {price_text}")
                clean_price = price_text.replace("￥", "").replace(",", "").replace("¥", "").strip()
                try:
                    price_int = int(clean_price)
                except ValueError:
                    print(f"⚠️ Could not convert '{clean_price}' to int")
                    price_int = -1 # エラー時は -1

                return {"price": price_int, "currency": "JPY", "url": url}
            else:
                 return {"error": "Price element not found"}

        except Exception as e:
            print(f"❌ Error during scraping: {e}")
            # エラー時もスクショを撮ると解析しやすい
            await page.screenshot(path=f"error_{date}.png")
            return {"error": str(e)}
        
        finally:
            await browser.close()