import function as func
import random
import time
import pprint as pp
import yfinance as yf
import pandas as pd
import json
from pathlib import Path #ファイルの移動？

#大挙動
"""
初期設定
データをリストに格納
閾値を計算
取引
ログに保存
"""

#小挙動
"""
初期設定
データを格納
データリストが特定以上になったら古い順に削除。
閾値を計算
取引→フラッグ
ログに保存
"""

#定数置き場：開発途中でconfig.yamlに移します。
BACKTEST = 1 #バックテストモード(可読性のために定数化)
REALTRADE = 2 #リアルタイム取引モード(可読性のために定数化)

INTERVAL = 2 #データ取得間隔（秒） 
STREAM_LENGTH = 15 #streamの長さ
MA_SHORT_WIDTH = 5 #短期移動平均線計算時に使うデータのリスト幅
MA_LONG_WIDTH = 10 #長期移動平均線計算時に使うデータのリスト幅
BB_WIDTH = 10 #ボリンジャーバンド計算時に使うデータのリスト幅
EXTREMUM_WIDTH = 2 #極値判定時に使うデータのリスト幅。左右です。左2個右2個「〇〇〇今〇〇〇」というデータで。
ROUND_NUM = 5 #四捨五入する桁数

SELL_BORDER = 9 #sell_pointと比べて売判断する閾値
SELL_STOP_BORDER = 9 #sell_stop_pointと比べて取引終了判断する閾値

GOLDEN_CROSS = 1 #ゴールデンクロスのフラッグ
DEAD_CROSS = -1 #デッドクロスのフラッグ

#ストラテジー重み格納庫：こちらも開発途中でconfig.yamlに移します。
WEIGHT_MA_LONG_OVER_SHORT = 10 #長期移動平均線が短期移動平均線を上回っているかどうかの重み
WEIGHT_BREAK_BB_UP = 10 #ボリンジャーバンドの+2σを3回連続で上回ったかどうかの重み
WEIGHT_BREAK_BB_DOWN = 10 #ボリンジャーバンドの-2σを3回連続で下回ったかどうかの重み

if __name__ == "__main__":
    print('app.pyを実行します。')
    while True:
        mode = int(input('モードを選択してください。1:バックテスト、2:リアルタイム取引\n'))
        if mode == BACKTEST:
            print('バックテストモードで実行します。')
            break
        elif mode == REALTRADE:
            print('リアルタイム取引モードで実行します。')
            break
        else:
            print('モードが正しく選択されていません。')
        

    #初期設定
    data = {
        'trade_price': 0,#取引価格
        'stream': {
            'close': [],
            'high': [],
            'low': [],
            'open': [],
            'volume': [],
        },#データストリーム
        'extremum': {#極値。is_lowestは最低値かどうかのフラッグで0:False、1:True、rowはその時の行番号
        'is_lowest': [],
        'row': [],
        },
        'status': 'idle',#sell,idleで保持状態を表記
        'buy_point': 0,
        'buy_stop_point': 0,
        'sell_point': 0,
        'sell_stop_point': 0,
        'ma_short_list': [],#短期移動平均線のリスト
        'ma_long_list': [],#長期移動平均線のリスト
        'bb_dict': {#ボリンジャーバンドの辞書型
            'up1': [],
            'down1': [],
            'up2': [],
            'down2': [],
        },
        "cross_list": [],#ad_tech01:ゴールデン、デッドクロスのリスト
        "bb_over_2sigma_list": [],#ad_tech02:ボリンジャーバンドの+2σを上回る「1」か-2σを下回る「-1」かのリスト
    }

    index = 0 #バックテスト用
    
    while True:
      
        if mode == BACKTEST:
            file = Path(__file__).resolve().parent.parent / "storage" / "backtest_datasets.json"#ディレクトリをさかのぼってstorageフォルダのbacktest_datasets.jsonファイルに接続
            datasets = json.loads(file.read_text(encoding="utf-8"))["backtest_datasets"]
            backtest_data = random.choice(datasets)["backtest_data"] #ランダムにデータを選択

            latest = backtest_data[index] #バックテストデータから順にデータを取得

            if index >= len(backtest_data) - 1:#バックテストの終点に達したら終了
                print('バックテスト終点。')
                break
            else:
                now_close = round(latest['close'], ROUND_NUM) #最新の終値を取得
                now_high = round(latest['high'], ROUND_NUM) #最新の最高値を取得
                now_low = round(latest['low'], ROUND_NUM) #最新の最低値を取得
                now_open = round(latest['open'], ROUND_NUM) #最新の始値を取得
                now_volume = round(latest['volume'], ROUND_NUM) #最新の出来高を取得
        
        elif mode == REALTRADE:
            information_set = yf.download("JPY=X", period="1d", interval="1m") #期間1日で1分足のデータを取得(テストなので。のちに５分足や15分足に変更予定)
            latest = information_set.iloc[-1] #最新のデータを取得

            now_close = round(latest['Close']['JPY=X'], ROUND_NUM) #最新の終値を取得
            now_high = round(latest['High']['JPY=X'], ROUND_NUM) #最新の最高値を取得
            now_low = round(latest['Low']['JPY=X'], ROUND_NUM) #最新の最低値を取得
            now_open = round(latest['Open']['JPY=X'], ROUND_NUM) #最新の始値を取得
            now_volume = round(latest['Volume']['JPY=X'], ROUND_NUM) #最新の出来高を取得
        else:
            print('エラー:mode異常。')
            break

        #データを取得（後にyfinanceで取得）
        
        #データを格納
        data['stream']['close'].append(now_close)
        data['stream']['high'].append(now_high)
        data['stream']['low'].append(now_low)
        data['stream']['open'].append(now_open)
        data['stream']['volume'].append(now_volume)

        if len(data['stream']['close']) <= STREAM_LENGTH:
            print('データ準備中')
            data['ma_short_list'].append(0)
            data['ma_long_list'].append(0)

            data['bb_dict']['up1'].append(0)#ここもっと簡略化できそう。
            data['bb_dict']['down1'].append(0)
            data['bb_dict']['up2'].append(0)
            data['bb_dict']['down2'].append(0)

            data['cross_list'].append(0)
            data['bb_over_2sigma_list'].append(0)

        #データリストが特定以上になったら古い順に削除。
        else:
            #古いデータを削除（絶対最初に）
            data['stream']['close'].pop(0)
            data['stream']['high'].pop(0)
            data['stream']['low'].pop(0)
            data['stream']['open'].pop(0)
            data['stream']['volume'].pop(0)     
            data['ma_short_list'].pop(0)
            data['ma_long_list'].pop(0)
            data['bb_dict']['up1'].pop(0)
            data['bb_dict']['down1'].pop(0)
            data['bb_dict']['up2'].pop(0)
            data['bb_dict']['down2'].pop(0)
            data['cross_list'].pop(0)
            data['bb_over_2sigma_list'].pop(0)

            #テクニカル指標の格納
            ma_short = round(func.ma(data,STREAM_LENGTH-MA_SHORT_WIDTH,STREAM_LENGTH), ROUND_NUM)#短期ma
            data['ma_short_list'].append(ma_short)

            ma_long = round(func.ma(data,STREAM_LENGTH-MA_LONG_WIDTH,STREAM_LENGTH), ROUND_NUM)#長期ma
            data['ma_long_list'].append(ma_long)

            bb_set = func.bb(data,STREAM_LENGTH-BB_WIDTH,STREAM_LENGTH)#bb_set = [up1,down1,up2,down2]
            
            data['bb_dict']['up1'].append(round(bb_set[0], ROUND_NUM))
            data['bb_dict']['down1'].append(round(bb_set[1], ROUND_NUM))
            data['bb_dict']['up2'].append(round(bb_set[2], ROUND_NUM))
            data['bb_dict']['down2'].append(round(bb_set[3], ROUND_NUM))

            #ad_tech01:ゴールデンクロス、デッドクロスの判定、格納。
            if func.is_golden_cross(data):
                    data['cross_list'].append(GOLDEN_CROSS)
            elif func.is_dead_cross(data):
                    data['cross_list'].append(DEAD_CROSS)
            else:
                    data['cross_list'].append(0)

            #ad_tech02:ボリンジャーバンドの+2σを上回る「1」か-2σを下回る「-1」かの判定、格納。
            if func.is_bb_over_up_2sigma(data):
                    data['bb_over_2sigma_list'].append(1)
            elif func.is_bb_under_down_2sigma(data):
                    data['bb_over_2sigma_list'].append(-1)
            else:
                    data['bb_over_2sigma_list'].append(0)

            """↑テクニカル指標操作ここまで↑（↓ここから下は判定↓）"""

            #戦略ブロック算定
            sell_1 = func.st_ma_long_over_short(data)*WEIGHT_MA_LONG_OVER_SHORT

            s_stop_1 = func.st_ma_long_over_short(data)*WEIGHT_MA_LONG_OVER_SHORT

            buy_2 = func.st_break_bb_up(data)*WEIGHT_BREAK_BB_UP#BB+2σを3回連続で上回ったかどうかの判定
            b_stop_2 = (1-func.st_break_bb_up(data))*WEIGHT_BREAK_BB_UP#BB+2σを3回連続で上回らなかった瞬間それは取引終了のフラッグになるので、1から引くことで取引終了のフラッグを作る。
            
            sell_2 = func.st_break_bb_down(data)*WEIGHT_BREAK_BB_DOWN#BB-2σを3回連続で下回ったかどうかの判定
            s_stop_2 = (1-func.st_break_bb_down(data))*WEIGHT_BREAK_BB_DOWN#BB-2σを3回連続で下回らなかった瞬間それは取引終了のフラッグになるので、1から引くことで取引終了のフラッグを作る。

            #売買点を計算（今はまだ）
            data['buy_point'] = buy_2  #今後ここに足していく
            data['buy_stop_point'] = b_stop_2 #上と同じようにb_stop_3,4,を足していく
            data['sell_point'] = sell_2 #今後ここに足していく
            data['sell_stop_point'] = s_stop_2 #上と同じようにs_stop_3,4,を足していく
            #没だけど残しとくひな形data['sell_stop_point'] = random.randint(0,100)#上と同じようにs_stop_1を足していく


            #売買判断を閾値で判定→取引→フラッグ
            if data['status']=='idle' and data['sell_point'] >= SELL_BORDER:
                print('売り注文。')
                data['status'] = 'sell'
                data['trade_price'] = now_close
            elif data['status']=='sell' and data['sell_stop_point'] <= SELL_STOP_BORDER:
                print('取引完了。')
                data['status'] = 'idle'
                data['trade_price'] = 0 #ここでバグが発生するかも。
        #ログに保存
        #print(f"リスト:{data['stream']},sell:{data['sell_point']},buy:{data['sell_stop_point']},status:{data['status']}")
        index += 1
        pp.pprint(data,width=300,depth=3)
        time.sleep(INTERVAL)

    print('app.pyを終了します。')