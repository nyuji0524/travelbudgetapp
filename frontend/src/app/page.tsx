'use client';

import { useState, useEffect } from 'react';

// 監視リストのデータ型定義
type WatchItem = {
  id: number;
  origin: string;
  destination: string;
  date: string;
  memo: string | null;
  is_active: boolean;
};

export default function Home() {
  const [items, setItems] = useState<WatchItem[]>([]);
  
  // フォーム入力用
  const [formData, setFormData] = useState({
    origin: 'HND',       // デフォルト羽田
    destination: 'PUS',  // デフォルト釜山
    date: '2026-03-08',
    memo: ''
  });

  // APIのURL: 環境変数または動的に判定
  const getApiUrl = () => {
    if (process.env.NEXT_PUBLIC_API_URL) {
      return process.env.NEXT_PUBLIC_API_URL;
    }
    // GitHub Codespaces の場合、ポート 3000 をポート 8000 に置き換え
    if (typeof window !== 'undefined') {
      const hostname = window.location.hostname;
      if (hostname.includes('github.dev')) {
        // laughing-succotash-97wr5pr6pqg6cp97v-3000.app.github.dev
        // → laughing-succotash-97wr5pr6pqg6cp97v-8000.app.github.dev
        const baseUrl = `${window.location.protocol}//${hostname.replace('-3000.', '-8000.')}`;
        return baseUrl;
      }
    }
    return 'http://localhost:8000';
  };

  const API_URL = getApiUrl();

  // 1. 初回ロード時にリストを取得
  useEffect(() => {
    fetchWatchList();
  }, []);

  // 監視リストを取得する関数
  const fetchWatchList = async () => {
    try {
      const res = await fetch(`${API_URL}/watch-list`);
      if (res.ok) {
        const data = await res.json();
        setItems(data);
      } else {
        console.error('リスト取得エラー:', res.status);
      }
    } catch (error) {
      console.error('リスト取得ネットワークエラー:', error);
    }
  };

  // 2. 新規登録する関数
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault(); // 画面リロード防止
    try {
      const res = await fetch(`${API_URL}/watch-list`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData),
      });

      if (res.ok) {
        alert('✅ 監視リストに追加しました！明日から通知が届きます。');
        fetchWatchList(); // リストを再読込
        setFormData({ ...formData, memo: '' }); // メモだけクリア
      } else {
        const errorData = await res.json().catch(() => ({}));
        console.error('API エラー:', res.status, errorData);
        alert(`❌ 登録に失敗しました (${res.status})`);
      }
    } catch (error) {
      console.error('リクエストエラー:', error);
      alert(`❌ サーバーエラー: ${error instanceof Error ? error.message : '不明なエラー'}`);
    }
  };

  // 3. 削除する関数
  const handleDelete = async (id: number) => {
    if (!confirm('本当に監視を停止しますか？')) return;

    try {
      await fetch(`${API_URL}/watch-list/${id}`, { method: 'DELETE' });
      fetchWatchList(); // リストを再読込
    } catch (error) {
      console.error(error);
    }
  };

  return (
    <main className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold text-gray-800 mb-8 text-center">
          ✈️ フライト価格監視ボット
        </h1>

        {/* --- 入力フォームエリア --- */}
        <div className="bg-white p-6 rounded-xl shadow-md mb-8">
          <h2 className="text-xl font-bold mb-4 text-gray-700">新規監視登録</h2>
          <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-2 gap-4">
            
            {/* 出発地 */}
            <div>
              <label className="block text-sm font-medium text-gray-600">出発地 (3文字コード)</label>
              <input
                type="text"
                value={formData.origin}
                onChange={(e) => setFormData({ ...formData, origin: e.target.value.toUpperCase() })}
                className="w-full p-2 border rounded mt-1 text-black"
                placeholder="HND"
                required
              />
            </div>

            {/* 到着地 */}
            <div>
              <label className="block text-sm font-medium text-gray-600">到着地 (3文字コード)</label>
              <input
                type="text"
                value={formData.destination}
                onChange={(e) => setFormData({ ...formData, destination: e.target.value.toUpperCase() })}
                className="w-full p-2 border rounded mt-1 text-black"
                placeholder="PUS"
                required
              />
            </div>

            {/* 日付 */}
            <div>
              <label className="block text-sm font-medium text-gray-600">日付</label>
              <input
                type="date"
                value={formData.date}
                onChange={(e) => setFormData({ ...formData, date: e.target.value })}
                className="w-full p-2 border rounded mt-1 text-black"
                required
              />
            </div>

            {/* メモ */}
            <div>
              <label className="block text-sm font-medium text-gray-600">メモ (任意)</label>
              <input
                type="text"
                value={formData.memo}
                onChange={(e) => setFormData({ ...formData, memo: e.target.value })}
                className="w-full p-2 border rounded mt-1 text-black"
                placeholder="卒業旅行候補1"
              />
            </div>

            {/* 登録ボタン */}
            <div className="md:col-span-2">
              <button
                type="submit"
                className="w-full bg-blue-600 text-white font-bold py-3 rounded-lg hover:bg-blue-700 transition"
              >
                監視リストに追加する 📥
              </button>
            </div>
          </form>
        </div>

        {/* --- リスト表示エリア --- */}
        <h2 className="text-xl font-bold mb-4 text-gray-700">📋 現在監視中のフライト</h2>
        <div className="grid gap-4">
          {items.length === 0 && (
            <p className="text-gray-500 text-center py-8">現在監視中のフライトはありません。</p>
          )}

          {items.map((item) => (
            <div key={item.id} className="bg-white p-4 rounded-lg shadow border-l-4 border-blue-500 flex justify-between items-center">
              <div>
                <div className="flex items-center gap-3 mb-1">
                  <span className="font-bold text-lg text-gray-800">
                    {item.origin} ➝ {item.destination}
                  </span>
                  <span className="bg-gray-100 text-gray-600 px-2 py-0.5 rounded text-sm">
                    {item.date}
                  </span>
                </div>
                {item.memo && <p className="text-gray-500 text-sm">📝 {item.memo}</p>}
              </div>
              
              <button
                onClick={() => handleDelete(item.id)}
                className="text-red-500 hover:text-red-700 font-bold px-3 py-1 text-sm border border-red-200 rounded hover:bg-red-50"
              >
                停止 🗑️
              </button>
            </div>
          ))}
        </div>

      </div>
    </main>
  );
}