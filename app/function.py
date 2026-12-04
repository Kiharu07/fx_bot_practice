import random
import yfinance as yf
import pandas as pd
#import matplotlib.pyplot as plt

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


"""便利関数"""

"""オートメーション"""



"""ダミーデータ（開発用）"""
def dummy_price01()->float:
    """
    dummy_の値段をfloatで返す。\n
    完全な乱数なので傾向などは無い。
    """
    amplitude = 0.1*random.randint(-100,100)#変化幅(-10<x<10)
    val = 140 + amplitude 
    return val

"""テクニカル指標関係"""
def ma(data:dict,start_index:int,end_index:int)->float:
    """
    移動平均線を計算する。\n
    start_indexからend_indexまでの平均値を返す。
    """
    sum = 0
    for i in range(start_index,end_index):
        sum += data['stream']['close'][i]
    ave = sum / (end_index - start_index)
    return ave

def bb(data:dict,start_index:int,end_index:int)->list:
    """
    リストで[up1,down1,up2,down2]を返す。\n
    start_indexからend_indexまでの標準偏差を返す。
    """
    ave = ma(data,start_index,end_index)
    sum = 0
    for i in range(start_index,end_index):
        sum += (data['stream']['close'][i] - ave)**2
    std = (sum / (end_index - start_index))**0.5
    up1 = ave + std
    down1 = ave - std
    up2 = ave + 2*std
    down2 = ave - 2*std
    return [up1,down1,up2,down2]

def decide_extremum(data:dict)->dict:
    if len(data['stream']['close']) < EXTREMUM_WIDTH*2 + 1:
        print('極値判定に必要なデータが不足しています。')
        return data
    else:
        #極値判定
        now = data['stream']['close'][-1]#〇〇"今"〇
        
        for i in range(STREAM_LENGTH-EXTREMUM_WIDTH,STREAM_LENGTH-1):
            return 1145141919810
    return data


def is_golden_cross(data:dict)->bool:
    """
    ゴールデンクロスかどうかを判定する。\n
    直近の2データの短期移動平均線が長期移動平均線を下から上に突き抜けたらTrueを返す。
    """
    if data['ma_short_list'][-2] < data['ma_long_list'][-2] and data['ma_short_list'][-1] > data['ma_long_list'][-1]:
        return True
    else:
        return False

def is_dead_cross(data:dict)->bool:
    """
    デッドクロスかどうかを判定する。\n
    直近の2データの短期移動平均線が長期移動平均線を上から下に突き抜けたらTrueを返す。
    """
    if data['ma_short_list'][-2] > data['ma_long_list'][-2] and data['ma_short_list'][-1] < data['ma_long_list'][-1]:
        return True
    else:
        return False

def is_bb_over_up_2sigma(data:dict)->bool:
    """
    ボリンジャーバンドの+2σを上回ったらTrueを返す。\n
    """
    if data['stream']['close'][-1] > data['bb_dict']['up2'][-1]:
        return True
    else:
        return False

def is_bb_under_down_2sigma(data:dict)->bool:
    """
    ボリンジャーバンドの-2σを下回ったらTrueを返す。\n
    """
    if data['stream']['close'][-1] < data['bb_dict']['down2'][-1]:
        return True
    else:
        return False

"""判断関係(strategyブロック)"""
def st_ma_long_over_short(data:dict)->int:
    """
    最新のデータにおいて長期移動平均線が短期移動平均線を上回っているかどうかを判定する。\n
    長期移動平均線が短期移動平均線を上回っていたら「1」、それ以外は「0」を返し有効化。
    """
    if data['ma_long_list'][-1] > data['ma_short_list'][-1]:
        return 1
    else:
        return 0

def st_break_bb_up(data:dict)->int:
    """
    3回連続してBB+2σラインを超えたら「1」、それ以外は「0」を返す。\n
    """
    if data['bb_over_2sigma_list'][-3:] == [1,1,1]:
        return 1
    else:
        return 0

def st_break_bb_down(data:dict)->int:
    """
    3回連続してBB-2σラインを下回ったら「1」、それ以外は「0」を返す。\n
    """
    if data['bb_over_2sigma_list'][-3:] == [-1,-1,-1]:
        return 1
    else:
        return 0



if __name__ == "__main__":
    print('function.pyを実行します。')
    example = yf.download('JPY=X', period='5d', interval='1d')
    print(example)

"""

    plt.figure(figsize=(10, 5))#これはグラフのサイズを指定するためのコードです。figsize=(10, 5)は、横幅が10インチ、縦幅が5インチのグラフを作成することを意味します。
    plt.plot(example["Close"])

    plt.title("JPY=X Close Price")#グラフのタイトルを設定するためのコードです。plt.title()関数を使用して、グラフの上部にタイトルを表示します。
    plt.xlabel("Date")#グラフのx軸のラベルを設定するためのコードです。plt.xlabel()関数を使用して、x軸の下にラベルを表示します。
    plt.ylabel("Close Price")#グラフのy軸のラベルを設定するためのコードです。plt.ylabel()関数を使用
    #して、y軸の左側にラベルを表示します。
    plt.show()
"""