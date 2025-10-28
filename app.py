import sqlite3
from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for

# データベースファイル名
DB_NAME = 'food_expiry.db'

app = Flask(__name__)

def get_db_connection_jp():
    """データベース接続を取得する"""
    conn = sqlite3.connect(DB_NAME)
    # 結果を辞書形式で取得できるように設定
    conn.row_factory = sqlite3.Row
    return conn

def setup_database_jp():
    """データベースとテーブルをセットアップする"""
    conn = get_db_connection_jp()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS foods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            expiry_date TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
    """)
    conn.commit()
    conn.close()

def add_food_jp(name, quantity, expiry_date_str):
    """新しい食品をデータベースに追加する"""
    conn = get_db_connection_jp()
    try:
        # 入力された消費期限が'YYYY-MM-DD'形式であることを確認
        datetime.strptime(expiry_date_str, '%Y-%m-%d')
        
        conn.execute(
            "INSERT INTO foods (name, quantity, expiry_date, created_at) VALUES (?, ?, ?, ?)",
            (name, quantity, expiry_date_str, datetime.now().isoformat())
        )
        conn.commit()
    except ValueError:
        print(f"無効な日付形式: {expiry_date_str}")
    finally:
        conn.close()

def delete_food_jp(food_id):
    """指定されたIDの食品を削除する"""
    conn = get_db_connection_jp()
    conn.execute("DELETE FROM foods WHERE id = ?", (food_id,))
    conn.commit()
    conn.close()

def get_foods_jp(search_term=None):
    """すべての食品または検索語に一致する食品を取得する"""
    conn = get_db_connection_jp()
    
    # 基本のSQLクエリ（消費期限が近い順にソート）
    query = "SELECT * FROM foods"
    params = []
    
    if search_term:
        # 検索条件がある場合、WHERE句を追加
        search_term_like = f"%{search_term}%"
        query += " WHERE name LIKE ? OR expiry_date LIKE ? OR id = ?"
        params.extend([search_term_like, search_term_like, search_term])
        
    query += " ORDER BY expiry_date ASC" # 消費期限が近い順にソート
    
    foods = conn.execute(query, params).fetchall()
    conn.close()
    
    # datetimeオブジェクトに変換し、残り日数を計算
    foods_list = []
    today = date.today()
    for food in foods:
        food_dict = dict(food)
        
        try:
            expiry_d = datetime.strptime(food_dict['expiry_date'], '%Y-%m-%d').date()
            days_left = (expiry_d - today).days
            food_dict['days_left'] = days_left
        except ValueError:
            # 日付解析エラー
            food_dict['days_left'] = -999 # 不正な日付は最優先で表示されるように
            
        foods_list.append(food_dict)
        
    return foods_list


@app.route('/', methods=['GET', 'POST'])
def index():
    """一覧表示、検索、新規登録を処理するメインルート"""
    search_term = None
    
    if request.method == 'POST':
        # フォームの送信元をチェック
        if 'search_term' in request.form:
            # 検索フォームからの送信
            search_term = request.form.get('search_term')
            
        elif 'name' in request.form and 'expiry_date' in request.form:
            # 新規登録フォームからの送信
            name = request.form.get('name')
            quantity = request.form.get('quantity')
            expiry_date_str = request.form.get('expiry_date')
            
            # データが揃っているか確認
            if name and expiry_date_str:
                # 数量が空の場合は1をデフォルトにする
                try:
                    quantity = int(quantity) if quantity else 1
                except ValueError:
                    quantity = 1 # 数量が不正な値の場合も1とする
                    
                add_food_jp(name, quantity, expiry_date_str)
                # 追加後はリダイレクトしてフォームの再送信を防ぐ (Post/Redirect/Getパターン)
                return redirect(url_for('index'))
                
    
    foods = get_foods_jp(search_term)
    today_iso = date.today().isoformat()
    
    # index.htmlにデータを渡す
    return render_template('index.html', foods=foods, search_term=search_term, today=today_iso)


@app.route('/delete/<food_id>', methods=['POST'])
def delete(food_id):
    """食品を削除するルート"""
    delete_food_jp(food_id)
    # 削除後にメインページへリダイレクト
    return redirect(url_for('index'))


if __name__ == "__main__":
    setup_database_jp()

    app.run(host='0.0.0.0', debug=True)