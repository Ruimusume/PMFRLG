import socket
import re
import sys
import struct
import webbrowser
from tkinter import filedialog
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox, ttk
import threading
import json
import os
import random

# ================= 配置区 =================
CONFIG_FILE = "config.json"
DEFAULT_IP = "192.168.0.0"
PORT = 6000
LOCK_INTERVAL = 0.1      # 锁定型功能的重写间隔（秒）
UI_REFRESH_MS = 1000     # 当前地点的轮询间隔（毫秒），设 0 关闭

# ---- 延迟调优 ----
MAIN_LOOP_SLEEP_MS = 1    # sys-botbase 每条命令后的休眠，默认 50ms ← 反应慢的最大头
USE_POINTER_CMDS = True   # 优先让 Switch 自己走指针链（pointerAll，1 条命令）

APP_NAME = "Switch 口袋妖怪 火红/叶绿(JP/EN)修改器"
# 窗口标题的默认值；想改标题不用动代码，在内置翻译表（LANG_DATA_SRC）的顶层 "title" 段改
TITLE_DEFAULT = "Switch 口袋妖怪 火红/叶绿(JP/EN)修改器 by露易娘 for sys-botbase"
APP_VERSION = "2.0.0"

# ---------------------------------------------------------------
# 一个功能 = 一个按钮，可以同时改多个地址。
# 单地址（旧写法，不用改）：{"name": "...", "expr": "...", "on": "...", "off": "..."}
# 多地址：patches 里每条各自带地址和开关值
# ---------------------------------------------------------------
FEATURES = [
    # ================= 第一栏 =================
    {
        "name": "全国图鉴",
        "hint": "临时解锁可看全国图鉴",
        "patches": [
            {"expr": "[[main+041F8688]+4AD0]+10739B", "off": "D1", "on": "E0", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+12B141", "off": "D1", "on": "E0", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+13A50F", "off": "D1", "on": "E0", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+107373", "off": "D1", "on": "E0", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+12B119", "off": "D1", "on": "E0", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+13A4E7", "off": "D1", "on": "E0", "ver": "lg"},
        ]
    },
    {
        "name": "对话加速",
        "expr": "[[main+041F8688]+4AD0]+9136", "off": "D01D", "on": "E01D"},
    {
        "name": "移动加速",
        "expr": "[[main+041F8688]+4AD0]+5E5A0", "off": "7801", "on": "2106"},
    {
        "name": "穿墙",
        "expr": "[[main+041F8688]+4AD0]+5ED0A", "off": "7800", "on": "2000"},
    {
        # 锁定型：没有关值。开启后持续回写 03，关闭仅停止回写，不动内存
        "name": "地面道具不消失",
        "type": "lock",
        "expr": "[[main+041F8688]+49A0]+37002", "on": "03"},
    {
        "name": "室内骑车&跑步",
        "patches": [
            {"expr": "[[main+041F8688]+4AD0]+C1F70", "off": "08", "on": "00",
             "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+C1F44", "off": "08", "on": "00",
             "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+58D70", "off": "7E00", "on": "2001"},
        ]},
    {
        # 锁定型：持续回写 00
        "name": "降低遭遇",
        "type": "lock",
        "expr": "[[main+041F8688]+49A0]+38620", "on": "00"},
    {
        "name": "不遭遇",
        "patches": [
            {"expr": "[[main+041F8688]+4AD0]+867C8", "off": "0600", "on": "2000", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+8679C", "off": "0600", "on": "2000", "ver": "lg"},
        ]},
    {
        "name": "无视训练家",
        "patches": [
            {"expr": "[[main+041F8688]+4AD0]+84FBE", "off": "D019", "on": "E019", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+84F92", "off": "D019", "on": "E019", "ver": "lg"},
        ]},

    # ================= 第二栏（从「经验共享」开始） =================
    {
        "name": "经验共享",
        "expr": "[[main+041F8688]+4AD0]+24BFE", "off": "4642", "on": "223F"},
    {
        "name": "精灵听话",
        "expr": "[[main+041F8688]+4AD0]+20424", "off": "0600", "on": "2001"},
    {
        "name": "无条件学习TM/HM",
        "patches": [
            {"expr": "[[main+041F8688]+4AD0]+124F22", "off": "D00F", "on": "46C0", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+124EFA", "off": "D00F", "on": "46C0", "ver": "lg"},
        ]},
    {
        "name": "无条件用秘传",
        "patches": [
            {"expr": "[[main+041F8688]+4AD0]+128B68", "off": "0E00", "on": "2001", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+128B40", "off": "0E00", "on": "2001", "ver": "lg"},
        ]},
    {
        "name": "室内可飞天",
        "patches": [
            {"expr": "[[main+041F8688]+4AD0]+128FD4", "off": "0E00", "on": "2001", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+C9C1A", "off": "0E00", "on": "2001", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+128FAC", "off": "0E00", "on": "2001", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+C9BEE", "off": "0E00", "on": "2001", "ver": "lg"},
        ]
    },
    {
        "name": "伊布进化太阳",
        "type": "duo",
        "expr": "[[main+041F8688]+4AD0]+45E4C",
        "off": "5F94",
        "options": [("亲密度>220", "5E84"), ("升级", "5E9A")]},
    {
        "name": "伊布进化月亮",
        "type": "duo",
        "expr": "[[main+041F8688]+4AD0]+45E50",
        "off": "5F94",
        "options": [("亲密度>220", "5E84"), ("升级", "5E9A")]},
    {
        "name": "免通讯进化",
        "hint": "支持未开启全国图鉴进化\n"
                "可进化精灵有\n"
                "勇基拉\n"
                "鬼斯通\n"
                "隆隆石\n"
                "豪力\n"
                "大岩蛇（金属膜）\n"
                "飞天螳螂（金属膜）\n"
                "呆呆兽（王者之证）\n"
                "蚊香君（王者之证）\n"
                "多边兽（升级数据）\n"
                "海刺龙（龙之鳞片）\n"
                "珍珠贝（深海之牙）\n"
                "珍珠贝（深海鳞片）",
        "patches": [
            {"expr": "[[main+041F8688]+4AD0]+45E58", "off": "5F94", "on": "5FA2", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+45E5C", "off": "5F94", "on": "5FA2", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+D336D", "off": "DD", "on": "E0", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+12B161", "off": "D9", "on": "E0", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+45E58", "off": "5F94", "on": "5FA2", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+45E5C", "off": "5F94", "on": "5FA2", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+D3341", "off": "DD", "on": "E0", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+12B139", "off": "D9", "on": "E0", "ver": "lg"},
        ]},
    {
        "name": "第7岛住宅移除箱子",
        "patches": [
            {"expr": "[[main+041F8688]+4AD0]+37B90C", "off": "00010004", "on": "FFFFFFFF", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+37B910", "off": "00000000", "on": "FFFFFFFF", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+37B914", "off": "08192709", "on": "FFFFFFFF", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+37B91B", "off": "01", "on": "00", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+37B928", "off": "0837B90C", "on": "00000000", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+30BC1C", "off": "05810581", "on": "316B057E", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+30BC20", "off": "81", "on": "77", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+30BC32", "off": "82", "on": "11", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+30BC34", "off": "82", "on": "11", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+30BC36", "off": "82", "on": "11", "ver": "fr"},
            {"expr": "[[main+041F8688]+4AD0]+37B8EC", "off": "00010004", "on": "FFFFFFFF", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+37B8F0", "off": "00000000", "on": "FFFFFFFF", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+37B8F4", "off": "081926E5", "on": "FFFFFFFF", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+37B8FB", "off": "01", "on": "00", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+37B908", "off": "0837B8EC", "on": "00000000", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+30BBFC", "off": "05810581", "on": "316B057E", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+30BC00", "off": "81", "on": "77", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+30BC12", "off": "82", "on": "11", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+30BC14", "off": "82", "on": "11", "ver": "lg"},
            {"expr": "[[main+041F8688]+4AD0]+30BC16", "off": "82", "on": "11", "ver": "lg"},
        ]
    },
]

# ---------- 传送门 ----------
TELEPORT_EXPR = "[[main+041F8688]+49A0]+31CEC"       # 传送门写入地址（锁定目标）
TELEPORT_CUR_EXPR = "[[main+041F8688]+49A0]+3F318"   # 当前地区（只读显示；美版见 US_PTR）
TELEPORT_SIZE = 2                                 # 2 字节

# 列表里的数值怎么理解：
#   False = 当成 16 位数值，写入时转小端（4A01 → 写 01 4A）。与其它功能开关一致
#   True  = 当成内存里的字节串原样写（4A01 → 写 4A 01）
#
# 实测证据：读出来是 0300、你说实际值是 0003 —— 说明存在这里的是一个 16 位值，
# 3 小端存就是 03 00。所以你的列表（如 4A01）也是“值”，不是字节串，用 False。
TELEPORT_RAW_BYTES = False

# 地点表：直接从游戏的完整地图列表抄过来，一行一个「代码<Tab>名字」。
# 以后要补充，直接把同样格式的两列粘进这个字符串就行，不用加引号、逗号。
TELEPORT_RAW = """
0000	对战中心
0100	交换中心
0200	四路交换中心
0300	四路对战中心
0400	联机房
0001	常青森林
0101	月见山 1F
0201	月见山 B1F
0301	月见山 B2F
0401	圣特安努号 码头
0501	圣特安努号 1F
0601	圣特安努号 2F
0701	圣特安努号 甲板过道
0801	圣特安努号 B1F
0901	圣特安努号 甲板
0A01	圣特安努号 厨房
0B01	圣特安努号 3F 船长室
0C01	圣特安努号 1F 房间1
0D01	圣特安努号 1F 房间2
0E01	圣特安努号 1F 房间3
0F01	圣特安努号 1F 房间4
1001	圣特安努号 1F 房间5
1101	圣特安努号 1F 房间7
1201	圣特安努号 2F 房间1
1301	圣特安努号 2F 房间2
1401	圣特安努号 2F 房间3
1501	圣特安努号 2F 房间4
1601	圣特安努号 2F 房间5
1701	圣特安努号 2F 房间6
1801	圣特安努号 B1F 房间1
1901	圣特安努号 B1F 房间2
1A01	圣特安努号 B1F 房间3
1B01	圣特安努号 B1F 房间4
1C01	圣特安努号 B1F 房间5
1D01	圣特安努号 1F 恢复精灵
1E01	地下通道 1F（尼多朗♂/尼多兰♀）
1F01	地下通道 B1F（5-6号道路）
2001	地下通道1F（6号道路）
2101	地下通道1F（7号道路）
2201	地下通道 B1F（7-8号道路）
2301	地下通道 -8号道路
2401	地鼠洞穴 1F（2号道路）
2501	地鼠洞穴 B1F
2601	地鼠洞穴 1F（枯叶市）
2701	冠军之路 1F
2801	冠军之路 2F
2901	冠军之路 3F
2A01	火箭队仓库 B1F
2B01	火箭队仓库 B2F
2C01	火箭队仓库 B3F
2D01	火箭队仓库 B4F
2E01	火箭队仓库 电梯
2F01	西尔佛公司 1F
3001	西尔佛公司 2F
3101	西尔佛公司 3F
3201	西尔佛公司 4F
3301	西尔佛公司 5F
3401	西尔佛公司 6F
3501	西尔佛公司 7F
3601	西尔佛公司 8F
3701	西尔佛公司 9F
3801	西尔佛公司 10F
3901	西尔佛公司 11F
3A01	西尔佛公司 电梯
3B01	精灵屋 1F
3C01	精灵屋 2F
3D01	精灵屋 3F
3E01	精灵屋 B1F
3F01	狩猎地带  中央
4001	狩猎地带 第1地区
4101	狩猎地带 第2地区
4201	狩猎地带 第3地区
4301	狩猎地带 中央休息室
4401	狩猎地带 第1地区休息室
4501	狩猎地带 第2地区休息室
4601	狩猎地带 第3地区休息室
4701	最深处的宝藏屋
4801	华蓝洞窟 1F
4901	华蓝洞窟 2F
4A01	华蓝洞窟（超梦）
4B01	精灵联盟（冰）
4C01	精灵联盟（格斗）
4D01	精灵联盟（幽灵）
4E01	精灵联盟（龙）
4F01	精灵联盟（对手）
5001	精灵联盟（名人堂）
5101	岩山隧道 1F
5201	岩山隧道 B1F
5301	双子岛 1F
5401	双子岛 B1F
5501	双子岛 B2F
5601	双子岛 B3F
5701	双子岛 B4F（急冻鸟）
5801	精灵塔 1F
5901	精灵塔 2F
5A01	精灵塔 3F
5B01	精灵塔 4F
5C01	精灵塔 5F
5D01	精灵塔 6F
5E01	精灵塔 7F
5F01	无人发电厂
6001	灯火山↗洞窟 B4F
6101	灯火山 外面
6201	灯火山↖洞窟
6301	灯火山↖洞窟过道
6401	灯火山↖洞窟 2F
6501	灯火山（火焰鸟）
6601	灯火山（红宝石所在地）
6701	灯火山↗洞窟 1F
6801	灯火山↗洞窟 B1F
6901	灯火山↗洞窟 B2F
6A01	灯火山↗洞窟 B3F
6B01	灯火山↗洞窟 B3F↘
6C01	灯火山↗洞窟 B3F↘ 2F
6D01	树果森林
6E01	冻瀑洞窟 入口
6F01	冻瀑洞窟 里面
7001	冻瀑洞窟 B1F
7101	冻瀑洞窟 深处
7201	火箭队仓库（第5岛空地）
7301	点之穴 1F
7401	点之穴 B1F
7501	点之穴 B2F
7601	点之穴 B3F
7701	点之穴 B4F
7801	点之穴 B5F（蓝宝石）
7901	标志之林
7A01	变幻洞窟
0002	肚脐岩 外面
0102	训练家之塔 1F
0202	训练家之塔 2F
0302	训练家之塔 3F
0402	训练家之塔 4F
0502	训练家之塔 屋顶
0602	训练家之塔 5F
0702	训练家之塔 6F
0802	训练家之塔 7F
0902	训练家之塔 8F
0A02	训练家之塔 B1前台
0B02	训练家之塔 电梯
0C02	不归之穴 1F
0D02	不归之穴 盛明
0E02	不归之穴
0F02	不归之穴
1002	不归之穴 美里
1102	不归之穴
1202	不归之穴
1302	不归之穴
1402	不归之穴
1502	不归之穴
1602	不归之穴（秋穗&丝绸围巾）
1702	不归之穴（悠闲薰香）
1802	不归之穴（海潮薰香）
1902	不归之穴（活力块）
1A02	不归之穴（神奇糖果）
1B02	伊莱斯石室
1C02	那藏石室
1D02	由格石室
1E02	阿利波卡石室
1F02	科斗石室
2002	阿努泽石室
2102	澳利弗石室
2202	第3岛隧道
2302	阿斯卡纳的钥匙
2402	肚脐岩
2502	肚脐岩（凤王）
2602	肚脐岩（洛奇亚）
2702	肚脐岩 ↖B1F
2802	肚脐岩 ↖1F
2902	肚脐岩 ↖2F
2A02	肚脐岩 ↖3F
2B02	肚脐岩 B3F
2C02	肚脐岩 B4F
2D02	肚脐岩 B5F
2E02	肚脐岩 B6F
2F02	肚脐岩 B7F
3002	肚脐岩 B8F
3102	肚脐岩 B9F
3202	肚脐岩 B10F
3302	肚脐岩 B11F
3402	肚脐岩 B12F
3502	肚脐岩 B13F
3602	肚脐岩 B1F
3702	肚脐岩 B2F
3802	诞生之岛
3902	灯火温泉
3A02	诞生之岛 码头
3B02	肚脐岩船港
0003	真新镇
0103	常青市
0203	深灰市
0303	华蓝市
0403	紫苑镇
0503	枯叶市
0603	玉虹市
0703	浅红市
0803	红莲岛
0903	石英高原
0A03	金黄市
0C03	第1岛
0D03	第2岛
0E03	第3岛
0F03	第4岛
1003	第5岛
1103	第7岛
1203	第6岛
1303	1号道路
1403	2号道路
1503	3号道路
1603	4号道路
1703	5号道路
1803	6号道路
1903	7号道路
1A03	8号道路
1B03	9号道路
1C03	10号道路
1D03	11号道路
1E03	12号道路
1F03	13号道路
2003	14号道路
2103	15号道路
2203	16号道路
2303	17号道路
2403	18号道路
2503	19号水路
2603	20号水路
2703	21号水路
2903	22号道路
2A03	23号道路
2B03	24号道路
2C03	25号道路
2D03	热气之路
2E03	宝物海滩
2F03	边缘海岬
3003	索桥
3103	第3岛码头
3203	6号 七之岛
3303	7号 七之岛
3403	8号 七之岛
3503	9号 七之岛
3603	豪华度假区
3703	水之迷宫
3803	第5岛空地
3903	回忆之塔
3A03	外岛
3B03	绿之步道
3C03	水之步道
3D03	遗迹山谷
3E03	训练家之塔 外
3F03	溪谷入口
4003	七宝溪谷
4103	阿斯卡纳遗迹
0004	主角家
0104	主角房间
0204	对手家
0304	大木研究所
0005	常青市房子
0105	常青道馆
0205	常青市学校
0305	常青市友好商店
0405	常青市精灵中心
0505	常青市精灵中心 2F
0006	深灰科学博物馆 1F
0106	深灰科学博物馆 2F
0206	深灰道馆
0306	深灰市友好商店
0406	深灰市房子 1
0506	深灰市精灵中心
0606	深灰市精灵中心 2F
0706	深灰市房子 2
0007	华蓝市房子 1
0107	华蓝市入侵的房子
0207	华蓝市房子（迷唇姐）
0307	华蓝市精灵中心
0407	华蓝市精灵中心 2F
0507	华蓝道馆
0607	奇迹自行车店
0707	华蓝市友好商店
0807	华蓝市房子 2
0907	华蓝市房子 3
0008	紫苑镇精灵中心
0108	紫苑镇精灵中心 2F
0208	爱的义工 精灵之家
0308	紫苑镇房子 2
0408	紫苑镇精灵改名房子
0508	紫苑镇友好商店
0009	枯叶市房子（破旧钓竿）
0109	枯叶市精灵中心
0209	枯叶市精灵中心 2F
0309	精灵爱好者俱乐部
0409	枯叶市房子（大葱鸭）
0509	枯叶市友好商店
0609	枯叶道馆
0709	枯叶市房子 3
000A	玉虹百货公司 1F
010A	玉虹百货公司 2F
020A	玉虹百货公司 3F
030A	玉虹百货公司 4F
040A	玉虹百货公司 5F
050A	玉虹百货公司 6F
060A	玉虹百货公司 电梯
070A	玉虹大厦 1F
080A	玉虹大厦 2F
090A	玉虹大厦 3F
0A0A	玉虹大厦 4F
0B0A	玉虹大厦 5F
0C0A	玉虹市精灵中心
0D0A	玉虹市精灵中心 2F
0E0A	火箭游戏城
0F0A	火箭游戏城兑奖室
100A	玉虹道馆
110A	玉虹市餐厅
120A	玉虹市房子 1
130A	玉虹市旅馆
000B	狩猎地带入口处
010B	浅红市友好商店
020B	浅红市房间
030B	浅红道馆
040B	浅红市房子 1
050B	浅红市精灵中心
060B	浅红市精灵中心 2F
070B	浅红市园长的家
080B	浅红市房子 2
090B	浅红市房子 3
000C	红莲道馆
010C	精灵研究所
020C	精灵研究所 接待室
030C	精灵研究所 研究室
040C	精灵研究所 实验室
050C	红莲岛精灵中心
060C	红莲岛精灵中心 2F
070C	红莲岛友好商店
000D	精灵联盟
010D	精灵联盟 2F
000E	金黄市房子 1
010E	金黄市房子 1 2F
020E	格斗道场
030E	金黄道馆
040E	金黄市房子 2
050E	金黄市友好商店
060E	金黄市精灵中心
070E	金黄市精灵中心 2F
080E	超能力大叔的家
090E	精灵训练家粉丝俱乐部
000F	2号道路 - 常青森林 过道
010F	2号道路房子（魔墙人偶）
020F	2号道路右侧过道
030F	常青森林 - 深灰市 过道
0010	2号道路精灵中心
0110	2号道路精灵中心 2F
0011	5号道路 培育屋
0111	5号道路 - 金黄市 过道
0012	6号道路 - 金黄市 过道
0112	6号道路无人房
0013	7号道路 - 金黄市 过道
0014	8号道路 - 金黄市 过道
0015	10号道路精灵中心
0115	10号道路精灵中心 2F
0016	11号道路 过道
0116	11号道路 过道 2F（尼多力诺/尼多娜）
0017	12号道路 过道
0117	12号道路 过道 2F
0217	12号道路房子
0018	15号道路 过道
0118	15号道路 过道 2F
0019	16号道路房子
0119	16号道路 过道
0219	16号道路 过道 2F
001A	18号道路 过道
011A	18号道路 过道 2F（大舌头）
001B	19号道路无人房
001C	23-23号道路 过道
001D	23号道路无人房
001E	25号道路 海角小屋
001F	第7岛房子
011F	第7岛（箱子挡住的房间）
021F	第7岛友好商店
031F	第7岛精灵中心
041F	第7岛精灵中心 2F
051F	第7岛无人房
061F	第7岛船港
0020	精灵网络中心
0120	精灵网络中心 2F
0220	第1岛房子 1
0320	第1岛房子 2
0420	第1岛船港
0021	欢乐游戏城
0121	第2岛 回忆技能房子
0221	第2岛精灵中心
0321	第2岛精灵中心 2F
0421	第2岛船港
0022	第3岛房子 1
0122	第3岛精灵中心
0222	第3岛精灵中心 2F
0322	第3岛友好商店
0422	第3岛房子 2
0522	第3岛房子 3
0622	第3岛房子 4
0722	第3岛房子 5
0023	第4岛 培育屋
0123	第4岛精灵中心
0223	第4岛精灵中心 2F
0323	第4岛房子 1
0423	第4岛科拿的家
0523	第4岛船港
0623	第4岛房子 2
0723	第4岛友好商店
0024	第5岛精灵中心
0124	第5岛精灵中心 2F
0224	第5岛船港
0324	第5岛房子 1
0424	第5岛房子 2
0025	第6岛精灵中心
0125	第6岛精灵中心 2F
0225	第6岛船港
0325	第6岛房子 1
0425	第6岛友好商店
0026	第3岛船港
0027	秋穗的家
0028	祈祷师家
0029	水之步道（赫拉克罗斯长度）
0129	水之步道房子
002A	七宝溪谷房子
"""

def parse_teleport_table(text):
    """把「代码<Tab>名字」的多行文本解析成 [(名字, 代码), ...]"""
    items = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            parts = line.split(None, 1)      # 万一是空格分隔
        if len(parts) < 2:
            continue
        code = parts[0].strip().upper()
        name = parts[1].strip()
        items.append((name, code))
    return items

TELEPORT_LIST = parse_teleport_table(TELEPORT_RAW)

# ---------- 杂货店（购买道具 / 金额 / 数量） ----------
SHOP_ITEM_EXPR  = "[[main+041F8688]+49D8]+42FA"   # 购买指定道具（2 字节）
SHOP_MONEY_EXPR = "[[main+041F8688]+49A0]+39884"  # 购买金额（4 字节）
SHOP_QTY_EXPR   = "[[main+041F8688]+49D8]+42F2"   # 购买数量（2 字节）

SHOP_ITEM_SIZE  = 2
SHOP_MONEY_SIZE = 4
SHOP_QTY_SIZE   = 2
SHOP_MONEY_MAX  = 999999
SHOP_QTY_MAX    = 99

# 商店 0 元购（普通开关，不是锁定）
SHOP_FREE_EXPR = {
    "fr": "[[main+041F8688]+4AD0]+9DB30",
    "lg": "[[main+041F8688]+4AD0]+9DB04",
}
SHOP_FREE_OFF  = "8988"
SHOP_FREE_ON   = "2000"

# 道具表：一行「代码<Tab>名字」，格式与传送门那张一致
SHOP_RAW = """
0001	大师球
0002	高级球
0003	超级球
0004	精灵球
0005	狩猎球
0006	捕网球
0007	潜水球
0008	巢穴球
0009	重复球
000A	计时球
000B	豪华球
000C	纪念球
000D	伤药
000E	解毒药
000F	灼伤药
0010	解冻药
0011	解眠药
0012	解麻药
0013	全复药
0014	全满药
0015	厉害伤药
0016	好伤药
0017	万灵药
0018	活力碎片
0019	活力块
001A	美味之水
001B	劲爽汽水
001C	果汁牛奶
001D	哞哞鲜奶
001E	元气粉
001F	元气根
0020	万能粉
0021	复活草
0022	ＰＰ单项小补剂
0023	ＰＰ单项全补剂
0024	ＰＰ多项小补剂
0025	ＰＰ多项全补剂
0026	釜炎仙贝
0027	蓝色玻璃哨
0028	黄色玻璃哨
0029	红色玻璃哨
002A	黑色玻璃哨
002B	白色玻璃哨
002C	树果汁
002D	圣灰
002E	浅滩海盐
002F	浅滩贝壳
0030	红色碎片
0031	蓝色碎片
0032	黄色碎片
0033	绿色碎片
003F	ＨＰ增强剂
0040	攻击增强剂
0041	防御增强剂
0042	速度增强剂
0043	特攻增强剂
0044	神奇糖果
0045	ＰＰ提升剂
0046	特防增强剂
0047	ＰＰ极限提升剂
0049	能力防守
004A	要害攻击
004B	力量强化
004C	防御强化
004D	速度强化
004E	命中强化
004F	特殊强化
0050	皮皮玩偶
0051	向尾喵的尾巴
0053	白银喷雾
0054	黄金喷雾
0055	离洞绳
0056	除虫喷雾
005D	日之石
005E	月之石
005F	火之石
0060	雷之石
0061	水之石
0062	叶之石
0067	小蘑菇
0068	大蘑菇
006A	珍珠
006B	大珍珠
006C	星星沙子
006D	星星碎片
006E	金珠
006F	心之鳞片
0079	橙色邮件
007A	港口邮件
007B	闪亮邮件
007C	机械邮件
007D	木纹邮件
007E	波涛邮件
007F	珠宝邮件
0080	影子邮件
0081	热带邮件
0082	梦境邮件
0083	奇迹邮件
0084	复古邮件
0085	樱子果
0086	零余果
0087	桃桃果
0088	莓莓果
0089	利木果
008A	苹野果
008B	橙橙果
008C	柿仔果
008D	木子果
008E	文柚果
008F	勿花果
0090	异奇果
0091	芒芒果
0092	乐芭果
0093	芭亚果
0094	蔓莓果
0095	墨莓果
0096	蕉香果
0097	西梨果
0098	凰梨果
0099	榴石果
009A	藻根果
009B	比巴果
009C	哈密果
009D	萄葡果
009E	茄番果
009F	玉黍果
00A0	岳竹果
00A1	茸丹果
00A2	檬柠果
00A3	刺角果
00A4	椰木果
00A5	瓜西果
00A6	金枕果
00A7	靛莓果
00A8	枝荔果
00A9	龙睛果
00AA	沙鳞果
00AB	龙火果
00AC	杏仔果
00AD	兰萨果
00AE	星桃果
00AF	谜芝果
00B3	光粉
00B4	白色香草
00B5	强制锻炼器
00B6	学习装置
00B7	先制之爪
00B8	安抚之铃
00B9	心灵香草
00BA	讲究头带
00BB	王者之证
00BC	银粉
00BD	护符金币
00BE	洁净之符
00BF	心之水滴
00C0	深海之牙
00C1	深海鳞片
00C2	烟雾球
00C3	不变之石
00C4	气势头带
00C5	幸运蛋
00C6	焦点镜
00C7	金属膜
00C8	吃剩的东西
00C9	龙之鳞片
00CA	电气球
00CB	柔软沙子
00CC	硬石头
00CD	奇迹种子
00CE	黑色眼镜
00CF	黑带
00D0	磁铁
00D1	神秘水滴
00D2	锐利鸟嘴
00D3	毒针
00D4	不融冰
00D5	诅咒之符
00D6	弯曲的汤匙
00D7	木炭
00D8	龙之牙
00D9	丝绸围巾
00DA	升级数据
00DB	贝壳之铃
00DC	海潮薰香
00DD	悠闲薰香
00DE	吉利拳
00DF	金属粉
00E0	粗骨头
00FE	红色头巾
00FF	蓝色头巾
0100	粉红头巾
0101	绿色头巾
0102	黄色头巾
0121	招式学习器０１
0122	招式学习器０２
0123	招式学习器０３
0124	招式学习器０４
0125	招式学习器０５
0126	招式学习器０６
0127	招式学习器０７
0128	招式学习器０８
0129	招式学习器０９
012A	招式学习器１０
012B	招式学习器１１
012C	招式学习器１２
012D	招式学习器１３
012E	招式学习器１４
012F	招式学习器１５
0130	招式学习器１６
0131	招式学习器１７
0132	招式学习器１８
0133	招式学习器１９
0134	招式学习器２０
0135	招式学习器２１
0136	招式学习器２２
0137	招式学习器２３
0138	招式学习器２４
0139	招式学习器２５
013A	招式学习器２６
013B	招式学习器２７
013C	招式学习器２８
013D	招式学习器２９
013E	招式学习器３０
013F	招式学习器３１
0140	招式学习器３２
0141	招式学习器３３
0142	招式学习器３４
0143	招式学习器３５
0144	招式学习器３６
0145	招式学习器３７
0146	招式学习器３８
0147	招式学习器３９
0148	招式学习器４０
0149	招式学习器４１
014A	招式学习器４２
014B	招式学习器４３
014C	招式学习器４４
014D	招式学习器４５
014E	招式学习器４６
014F	招式学习器４７
0150	招式学习器４８
0151	招式学习器４９
0152	招式学习器５０
0153	秘传学习器０１
0154	秘传学习器０２
0155	秘传学习器０３
0156	秘传学习器０４
0157	秘传学习器０５
0158	秘传学习器０６
0159	秘传学习器０７
015A	秘传学习器０８
"""

SHOP_LIST = parse_teleport_table(SHOP_RAW)

# ---------- 遭遇定制 ----------
# type 说明：
#   toggle = 普通开关（on/off 两个值）
#   lock   = 锁定（开启后持续回写 value；关闭只停回写，不改内存）
#   shot   = 单点（点几次就发几次 value，不记状态、不锁定）
ENCOUNTER_FEATURES = [
    {"name": "100%捕获",
     "expr": "[[main+041F8688]+4AD0]+3058E", "off": "210A", "on": "2101"},
    {"name": "100%捕获（扔球后）", "type": "shot",
     "expr": "[[main+041F8688]+49A0]+23CD0", "value": "1A",
     "hint": "扔出精灵球后点击生效"},
    {"name": "快速钓鱼", "type": "lock",
     "expr": "[[main+041F8688]+49D8]+436E", "value": "00"},
    {"name": "钓鱼上钩（提示失败）", "type": "shot",
     "expr": "[[main+041F8688]+49D8]+4368", "value": "0A",
     "hint": "出现「没钓到」时的对话框使用"},
]

# 石室 / 洞窟的下拉表：默认 = 恢复原始 12 字节；其余 = 12 字节全写成同一个值
ROOM_OPTIONS = ([("默认", None)]
                + [(chr(ord("A") + i), f"{i:02X}") for i in range(26)]
                + [("！", "1A"), ("？", "1B")])

# ---------- 遭遇种族（第 3 代内部编号顺序，≠ 全国图鉴顺序） ----------
# 由作弊表生成：前 251 个 = 20XX + 18206878，之后 135 个 = 3015..309B + 02002001
SPECIES6_NAMES = """
妙蛙种子
妙蛙草
妙蛙花
小火龙
火恐龙
喷火龙
杰尼龟
卡咪龟
水箭龟
绿毛虫
铁甲蛹
巴大蝶
独角虫
铁壳蛹
大针蜂
波波
比比鸟
大比鸟
小拉达
拉达
烈雀
大嘴雀
阿柏蛇
阿柏怪
皮卡丘
雷丘
穿山鼠
穿山王
尼多兰
尼多娜
尼多后
尼多朗
尼多力诺
尼多王
皮皮
皮可西
六尾
九尾
胖丁
胖可丁
超音蝠
大嘴蝠
走路草
臭臭花
霸王花
派拉斯
派拉斯特
毛球
摩鲁蛾
地鼠
三地鼠
喵喵
猫老大
可达鸭
哥达鸭
猴怪
火暴猴
卡蒂狗
风速狗
蚊香蝌蚪
蚊香君
蚊香泳士
凯西
勇基拉
胡地
腕力
豪力
怪力
喇叭芽
口呆花
大食花
玛瑙水母
毒刺水母
小拳石
隆隆石
隆隆岩
小火马
烈焰马
呆呆兽
呆壳兽
小磁怪
三合一磁怪
大葱鸭
嘟嘟
嘟嘟利
小海狮
白海狮
臭泥
臭臭泥
大舌贝
刺甲贝
鬼斯
鬼斯通
耿鬼
大岩蛇
催眠貘
引梦貘人
大钳蟹
巨钳蟹
霹雳电球
顽皮雷弹
蛋蛋
椰蛋树
卡拉卡拉
嘎啦嘎啦
飞腿郎
快拳郎
大舌头
瓦斯弹
双弹瓦斯
独角犀牛
钻角犀兽
吉利蛋
蔓藤怪
袋兽
墨海马
海刺龙
角金鱼
金鱼王
海星星
宝石海星
魔墙人偶
飞天螳螂
迷唇姐
电击兽
鸭嘴火兽
凯罗斯
肯泰罗
鲤鱼王
暴鲤龙
拉普拉斯
百变怪
伊布
水伊布
雷伊布
火伊布
多边兽
菊石兽
多刺菊石兽
化石盔
镰刀盔
化石翼龙
卡比兽
急冻鸟
闪电鸟
火焰鸟
迷你龙
哈克龙
快龙
超梦
梦幻
菊草叶
月桂叶
大竺葵
火球鼠
火岩鼠
火暴兽
小锯鳄
蓝鳄
大力鳄
尾立
大尾立
咕咕
猫头夜鹰
芭瓢虫
安瓢虫
圆丝蛛
阿利多斯
叉字蝠
灯笼鱼
电灯怪
皮丘
皮宝宝
宝宝丁
波克比
波克基古
天然雀
天然鸟
咩利羊
茸茸羊
电龙
美丽花
玛力露
玛力露丽
树才怪
蚊香蛙皇
毽子草
毽子花
毽子棉
长尾怪手
向日种子
向日花怪
蜻蜻蜓
乌波
沼王
太阳伊布
月亮伊布
黑暗鸦
呆呆王
梦妖
未知图腾（A）
果然翁
麒麟奇
榛果球
佛烈托斯
土龙弟弟
天蝎
大钢蛇
布鲁
布鲁皇
千针鱼
巨钳螳螂
壶壶
赫拉克罗斯
狃拉
熊宝宝
圈圈熊
熔岩虫
熔岩蜗牛
小山猪
长毛猪
太阳珊瑚
铁炮鱼
章鱼桶
信使鸟
巨翅飞鱼
盔甲鸟
戴鲁比
黑鲁加
刺龙王
小小象
顿甲
多边兽２型
惊角鹿
图图犬
无畏小子
战舞郎
迷唇娃
电击怪
鸭嘴宝宝
大奶罐
幸福蛋
雷公
炎帝
水君
幼基拉斯
沙基拉斯
班基拉斯
洛奇亚
凤王
时拉比
木守宫
森林蜥蜴
蜥蜴王
火稚鸡
力壮鸡
火焰鸡
水跃鱼
沼跃鱼
巨沼怪
土狼犬
大狼犬
蛇纹熊
直冲熊
刺尾虫
甲壳茧
狩猎凤蝶
盾甲茧
毒粉蛾
莲叶童子
莲帽小童
乐天河童
橡实果
长鼻叶
狡猾天狗
土居忍士
铁面忍者
脱壳忍者
傲骨燕
大王燕
蘑蘑菇
斗笠菇
晃晃斑
长翅鸥
大嘴鸥
溜溜糖球
雨翅蛾
吼吼鲸
吼鲸王
向尾喵
优雅猫
变隐龙
天秤偶
念力土偶
朝北鼻
煤炭龟
勾魂眼
泥泥鳅
鲶鱼王
爱心鱼
龙虾小兵
铁螯龙虾
丑丑鱼
美纳斯
利牙鱼
巨牙鲨
大颚蚁
超音波幼虫
沙漠蜻蜓
幕下力士
铁掌力士
落雷兽
雷电兽
呆火驼
喷火驼
海豹球
海魔狮
帝牙海狮
刺球仙人掌
梦歌仙人掌
雪童子
冰鬼护
月石
太阳岩
露力丽
跳跳猪
噗噗猪
正电拍拍
负电拍拍
大嘴娃
玛沙那
恰雷姆
青绵鸟
七夕青鸟
小果然
夜巡灵
彷徨夜灵
毒蔷薇
懒人獭
过动猿
请假王
溶食兽
吞食兽
热带龙
咕妞妞
吼爆弹
爆音怪
珍珠贝
猎斑鱼
樱花鱼
阿勃梭鲁
怨影娃娃
诅咒娃娃
饭匙蛇
猫鼬斩
古空棘鱼
可可多拉
可多拉
波士可多拉
飘浮泡泡
电萤虫
甜甜萤
触手百合
摇篮百合
太古羽虫
太古盔甲
拉鲁拉丝
奇鲁莉安
沙奈朵
宝贝龙
甲壳龙
暴飞龙
铁哑铃
金属怪
巨金怪
雷吉洛克
雷吉艾斯
雷吉斯奇鲁
盖欧卡
固拉多
烈空坐
拉帝亚斯
拉帝欧斯
基拉祈
代欧奇希斯
风铃铃
"""


def species6_value(idx):
    """idx 从 0 起；返回 6 字节写入值（大端写法，poke_hex 负责转小端）"""
    if idx < 251:
        return "20%02X18206878" % (idx + 1)
    return "%04X02002001" % (0x3015 + idx - 251)


# ---------- 御三家 / 精灵事件：种族下拉（2 字节，内部编号） ----------
# 格式：编号 中文名；取值直接写 [[main+041F8688]+49A0]+2648C（小端 2 字节）
STARTER_RAW = """
0001 妙蛙种子
0002 妙蛙草
0003 妙蛙花
0004 小火龙
0005 火恐龙
0006 喷火龙
0007 杰尼龟
0008 卡咪龟
0009 水箭龟
000A 绿毛虫
000B 铁甲蛹
000C 巴大蝶
000D 独角虫
000E 铁壳蛹
000F 大针蜂
0010 波波
0011 比比鸟
0012 大比鸟
0013 小拉达
0014 拉达
0015 烈雀
0016 大嘴雀
0017 阿柏蛇
0018 阿柏怪
0019 皮卡丘
001A 雷丘
001B 穿山鼠
001C 穿山王
001D 尼多兰
001E 尼多娜
001F 尼多后
0020 尼多朗
0021 尼多力诺
0022 尼多王
0023 皮皮
0024 皮可西
0025 六尾
0026 九尾
0027 胖丁
0028 胖可丁
0029 超音蝠
002A 大嘴蝠
002B 走路草
002C 臭臭花
002D 霸王花
002E 派拉斯
002F 派拉斯特
0030 毛球
0031 摩鲁蛾
0032 地鼠
0033 三地鼠
0034 喵喵
0035 猫老大
0036 可达鸭
0037 哥达鸭
0038 猴怪
0039 火暴猴
003A 卡蒂狗
003B 风速狗
003C 蚊香蝌蚪
003D 蚊香君
003E 蚊香泳士
003F 凯西
0040 勇基拉
0041 胡地
0042 腕力
0043 豪力
0044 怪力
0045 喇叭芽
0046 口呆花
0047 大食花
0048 玛瑙水母
0049 毒刺水母
004A 小拳石
004B 隆隆石
004C 隆隆岩
004D 小火马
004E 烈焰马
004F 呆呆兽
0050 呆壳兽
0051 小磁怪
0052 三合一磁怪
0053 大葱鸭
0054 嘟嘟
0055 嘟嘟利
0056 小海狮
0057 白海狮
0058 臭泥
0059 臭臭泥
005A 大舌贝
005B 刺甲贝
005C 鬼斯
005D 鬼斯通
005E 耿鬼
005F 大岩蛇
0060 催眠貘
0061 引梦貘人
0062 大钳蟹
0063 巨钳蟹
0064 霹雳电球
0065 顽皮雷弹
0066 蛋蛋
0067 椰蛋树
0068 卡拉卡拉
0069 嘎啦嘎啦
006A 飞腿郎
006B 快拳郎
006C 大舌头
006D 瓦斯弹
006E 双弹瓦斯
006F 独角犀牛
0070 钻角犀兽
0071 吉利蛋
0072 蔓藤怪
0073 袋兽
0074 墨海马
0075 海刺龙
0076 角金鱼
0077 金鱼王
0078 海星星
0079 宝石海星
007A 魔墙人偶
007B 飞天螳螂
007C 迷唇姐
007D 电击兽
007E 鸭嘴火兽
007F 凯罗斯
0080 肯泰罗
0081 鲤鱼王
0082 暴鲤龙
0083 拉普拉斯
0084 百变怪
0085 伊布
0086 水伊布
0087 雷伊布
0088 火伊布
0089 多边兽
008A 菊石兽
008B 多刺菊石兽
008C 化石盔
008D 镰刀盔
008E 化石翼龙
008F 卡比兽
0090 急冻鸟
0091 闪电鸟
0092 火焰鸟
0093 迷你龙
0094 哈克龙
0095 快龙
0096 超梦
0097 梦幻
0098 菊草叶
0099 月桂叶
009A 大竺葵
009B 火球鼠
009C 火岩鼠
009D 火暴兽
009E 小锯鳄
009F 蓝鳄
00A0 大力鳄
00A1 尾立
00A2 大尾立
00A3 咕咕
00A4 猫头夜鹰
00A5 芭瓢虫
00A6 安瓢虫
00A7 圆丝蛛
00A8 阿利多斯
00A9 叉字蝠
00AA 灯笼鱼
00AB 电灯怪
00AC 皮丘
00AD 皮宝宝
00AE 宝宝丁
00AF 波克比
00B0 波克基古
00B1 天然雀
00B2 天然鸟
00B3 咩利羊
00B4 茸茸羊
00B5 电龙
00B6 美丽花
00B7 玛力露
00B8 玛力露丽
00B9 树才怪
00BA 蚊香蛙皇
00BB 毽子草
00BC 毽子花
00BD 毽子棉
00BE 长尾怪手
00BF 向日种子
00C0 向日花怪
00C1 蜻蜻蜓
00C2 乌波
00C3 沼王
00C4 太阳伊布
00C5 月亮伊布
00C6 黑暗鸦
00C7 呆呆王
00C8 梦妖
00C9 未知图腾（A）
00CA 果然翁
00CB 麒麟奇
00CC 榛果球
00CD 佛烈托斯
00CE 土龙弟弟
00CF 天蝎
00D0 大钢蛇
00D1 布鲁
00D2 布鲁皇
00D3 千针鱼
00D4 巨钳螳螂
00D5 壶壶
00D6 赫拉克罗斯
00D7 狃拉
00D8 熊宝宝
00D9 圈圈熊
00DA 熔岩虫
00DB 熔岩蜗牛
00DC 小山猪
00DD 长毛猪
00DE 太阳珊瑚
00DF 铁炮鱼
00E0 章鱼桶
00E1 信使鸟
00E2 巨翅飞鱼
00E3 盔甲鸟
00E4 戴鲁比
00E5 黑鲁加
00E6 刺龙王
00E7 小小象
00E8 顿甲
00E9 多边兽２型
00EA 惊角鹿
00EB 图图犬
00EC 无畏小子
00ED 战舞郎
00EE 迷唇娃
00EF 电击怪
00F0 鸭嘴宝宝
00F1 大奶罐
00F2 幸福蛋
00F3 雷公
00F4 炎帝
00F5 水君
00F6 幼基拉斯
00F7 沙基拉斯
00F8 班基拉斯
00F9 洛奇亚
00FA 凤王
00FB 时拉比
0115 木守宫
0116 森林蜥蜴
0117 蜥蜴王
0118 火稚鸡
0119 力壮鸡
011A 火焰鸡
011B 水跃鱼
011C 沼跃鱼
011D 巨沼怪
011E 土狼犬
011F 大狼犬
0120 蛇纹熊
0121 直冲熊
0122 刺尾虫
0123 甲壳茧
0124 狩猎凤蝶
0125 盾甲茧
0126 毒粉蛾
0127 莲叶童子
0128 莲帽小童
0129 乐天河童
012A 橡实果
012B 长鼻叶
012C 狡猾天狗
012D 土居忍士
012E 铁面忍者
012F 脱壳忍者
0130 傲骨燕
0131 大王燕
0132 蘑蘑菇
0133 斗笠菇
0134 晃晃斑
0135 长翅鸥
0136 大嘴鸥
0137 溜溜糖球
0138 雨翅蛾
0139 吼吼鲸
013A 吼鲸王
013B 向尾喵
013C 优雅猫
013D 变隐龙
013E 天秤偶
013F 念力土偶
0140 朝北鼻
0141 煤炭龟
0142 勾魂眼
0143 泥泥鳅
0144 鲶鱼王
0145 爱心鱼
0146 龙虾小兵
0147 铁螯龙虾
0148 丑丑鱼
0149 美纳斯
014A 利牙鱼
014B 巨牙鲨
014C 大颚蚁
014D 超音波幼虫
014E 沙漠蜻蜓
014F 幕下力士
0150 铁掌力士
0151 落雷兽
0152 雷电兽
0153 呆火驼
0154 喷火驼
0155 海豹球
0156 海魔狮
0157 帝牙海狮
0158 刺球仙人掌
0159 梦歌仙人掌
015A 雪童子
015B 冰鬼护
015C 月石
015D 太阳岩
015E 露力丽
015F 跳跳猪
0160 噗噗猪
0161 正电拍拍
0162 负电拍拍
0163 大嘴娃
0164 玛沙那
0165 恰雷姆
0166 青绵鸟
0167 七夕青鸟
0168 小果然
0169 夜巡灵
016A 彷徨夜灵
016B 毒蔷薇
016C 懒人獭
016D 过动猿
016E 请假王
016F 溶食兽
0170 吞食兽
0171 热带龙
0172 咕妞妞
0173 吼爆弹
0174 爆音怪
0175 珍珠贝
0176 猎斑鱼
0177 樱花鱼
0178 阿勃梭鲁
0179 怨影娃娃
017A 诅咒娃娃
017B 饭匙蛇
017C 猫鼬斩
017D 古空棘鱼
017E 可可多拉
017F 可多拉
0180 波士可多拉
0181 飘浮泡泡
0182 电萤虫
0183 甜甜萤
0184 触手百合
0185 摇篮百合
0186 太古羽虫
0187 太古盔甲
0188 拉鲁拉丝
0189 奇鲁莉安
018A 沙奈朵
018B 宝贝龙
018C 甲壳龙
018D 暴飞龙
018E 铁哑铃
018F 金属怪
0190 巨金怪
0191 雷吉洛克
0192 雷吉艾斯
0193 雷吉斯奇鲁
0194 盖欧卡
0195 固拉多
0196 烈空坐
0197 拉帝亚斯
0198 拉帝欧斯
0199 基拉祈
019A 代欧奇希斯
019B 风铃铃
019D 未知图腾（B）
019E 未知图腾（C）
019F 未知图腾（D）
01A0 未知图腾（E）
01A1 未知图腾（F）
01A2 未知图腾（G）
01A3 未知图腾（H）
01A4 未知图腾（I）
01A5 未知图腾（J）
01A6 未知图腾（K）
01A7 未知图腾（L）
01A8 未知图腾（M）
01A9 未知图腾（N）
01AA 未知图腾（O）
01AB 未知图腾（P）
01AC 未知图腾（Q）
01AD 未知图腾（R）
01AE 未知图腾（S）
01AF 未知图腾（T）
01B0 未知图腾（U）
01B1 未知图腾（V）
01B2 未知图腾（W）
01B3 未知图腾（X）
01B4 未知图腾（Y）
01B5 未知图腾（Z）
01B6 未知图腾（!）
01B7 未知图腾（?）
"""

# 第一项「无」= 不指定种族（写 0000，等于不锁死）
STARTER_OPTIONS = ([("无", "0000")]
                   + [(line.split(" ", 1)[1], line.split(" ", 1)[0])
                      for line in STARTER_RAW.strip().splitlines()])

STARTER_ITEM = {
    "name": "御三家选择", "type": "select", "search": True, "width": 10,
    "expr": "[[main+041F8688]+49A0]+2648C", "size": 2, "default": "0000",
    "hint": "可选择御三家的时候使用",
    "options": STARTER_OPTIONS,        # 第一项「无」= 写 0000
}

# ---------- 御三家 / 化石：备份 → 锁死 → 关闭还原 ----------
# 每个开关一个备份文件（backup\flag_<地址>_<名字>.hex），关闭时各写回各的。
# 同一字节只能有一个开关在锁：开启时若同字节已有别的开关，会先把它还原并关掉。
# 条目里可选 "hint"：有 hint 才在名字旁边显示 ⓘ，没有就不显示任何说明。
STARTER_TOGGLES = [
    {"name": "恢复桌面精灵球", "off": "2636D", "lock": "10"},
    {"name": "无限拿御三家", "off": "26532", "lock": "02"},
]

# 化石相关：同样是「备份 → 锁死 → 关闭还原」
FOSSIL_TOGGLES = [
    {"name": "月见山（甲壳化石）左", "off": "2636D", "lock": "18"},
    {"name": "月见山（贝壳化石）右", "off": "2636E", "lock": "E8"},
    {"name": "展示台秘密琥珀", "off": "26372", "lock": "00",
     "hint": "深灰科学博物馆展示台上的秘密琥珀"},
    {"name": "无限获得秘密琥珀", "off": "263B3", "lock": "00",
     "hint": "与深灰科学博物馆展示台旁的研究员对话获得"},
]

# 精灵再战：把对应的「已消失 / 已捕获」标志清 0，让它们重新出现
# 「mode: lock」= 只锁定，不做备份；关闭只停回写，不改内存（精灵塔-嘎啦嘎啦）
# 「key」= 同地址同值的几个开关共用一个备份/锁定状态（超梦 / 急冻鸟）
# 排版（None 是空位）：
#   精灵塔-嘎啦嘎啦   凤王        火焰鸟
#   超梦              洛奇亚      闪电鸟
#   代欧奇希斯        （空）      急冻鸟
SPRITE_TOGGLES = [
    {"name": "精灵塔-嘎啦嘎啦", "off": "2653A", "lock": "00", "mode": "lock"},
    {"name": "凤王", "off": "263C6", "lock": "00",
     "hint": "开启后需要进出场景出现"},
    {"name": "火焰鸟", "off": "26372", "lock": "00"},
    {"name": "超梦", "off": "26378", "lock": "00"},
    {"name": "洛奇亚", "off": "2637B", "lock": "00"},
    {"name": "闪电鸟", "off": "26373", "lock": "00"},
    {"name": "代欧奇希斯", "off": "263C4", "lock": "00",
     "hint": "开启后需要进出场景出现"},
    {"name": "图板解谜", "mode": "lock",
     "writes": [("36D9C", "00110016"), ("36DA0", "00110016"),
                ("37868", "4F3F295F 1099626D")],
     "hint": "代欧奇希斯的三角解谜\n开启后进出场景对着发光的三角\n原地按 11 次 A 键完成解谜触发对战"},
    {"name": "急冻鸟", "off": "26378", "lock": "00"},
]

# 精灵获取：把对应 NPC/道具的「已拿走」标志清 0，让它们重新出现
# 注意 26374 锁的是 04，其余都是 00
ACQUIRE_TOGGLES = [
    {"name": "12号道路 - 卡比兽", "off": "26372", "lock": "00"},
    {"name": "玉虹大厦顶楼 - 伊布", "off": "26372", "lock": "00"},
    {"name": "格斗道场 - 飞腿郎/快拳郎 地面显示", "off": "26374", "lock": "04"},
    {"name": "格斗道场 - 飞腿郎/快拳郎", "off": "263B7", "lock": "00"},
    {"name": "16号道路 - 卡比兽", "off": "26378", "lock": "00"},
    {"name": "西尔佛公司7F - 拉普拉斯", "off": "263B0", "lock": "00"},
    {"name": "地下通道 - 尼多朗/尼多兰", "off": "263B1", "lock": "00"},
    {"name": "2号道路 - 魔墙人偶", "off": "263B1", "lock": "00"},
    {"name": "4号道路精灵中心 - 购买鲤鱼王", "off": "263B1", "lock": "00"},
    {"name": "华蓝市 - 迷唇姐", "off": "263B1", "lock": "00"},
    {"name": "枯叶市 - 大葱鸭", "off": "263B1", "lock": "00"},
    {"name": "西尔佛公司11F - 大师球", "off": "263B2", "lock": "00"},
    {"name": "11号道路过道2F - 尼多力诺/尼多娜", "off": "263B2", "lock": "00"},
    {"name": "18号道路过道2F - 大舌头", "off": "263B2", "lock": "00"},
    {"name": "水之迷宫 - 波克比", "off": "263C3", "lock": "00"},
    {"name": "精灵研究所复活 - 化石翼龙", "off": "263C5", "lock": "00"},
    {"name": "精灵研究所 - 顽皮弹", "off": "263B6", "lock": "00"},
    {"name": "精灵研究所 - 藤蔓怪", "off": "263B6", "lock": "00"},
    {"name": "精灵研究所 - 小海狮", "off": "263B6", "lock": "00"},
]

ALL_TOGGLES = (STARTER_TOGGLES + FOSSIL_TOGGLES
               + SPRITE_TOGGLES + ACQUIRE_TOGGLES)

STARTER_TOGGLE_BTNS = {}       # name -> (按钮, 名字 Label)
STARTER_LOCK = {}              # key -> threading.Event（正在回写的开关）

def starter_toggle_spec(name):
    return next((t for t in ALL_TOGGLES if t and t["name"] == name), None)

def starter_key(spec):
    """同地址 + 同锁定值的开关算一组：共用一个备份/锁定状态，按钮状态一起变。
    （例如 26372 上的卡比兽/伊布/火焰鸟/秘密琥珀 会同步；2636D 的 10 与 18 仍是两组）"""
    if spec.get("key"):
        return spec["key"]
    if "off" in spec and "lock" in spec:
        return "%s_%s" % (spec["off"], spec["lock"])
    return spec["name"]

# ---- 每个 key 一个备份文件：flag_<key>.hex（第一行是原值） ----
def _safe_file_part(text):
    return re.sub(r'[\\/:*?"<>|]', "_", text)

def starter_backup_path(spec):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    return os.path.join(BACKUP_DIR, "flag_%s.hex" % _safe_file_part(starter_key(spec)))

def starter_backup_write(spec, value):
    with open(starter_backup_path(spec), "w", encoding="utf-8") as f:
        f.write("%02X\n" % value)
        f.write("# %s  [[main+041F8688]+49A0]+%s\n" % (starter_key(spec), spec["off"]))
        f.write("# %s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))

def starter_backup_read(spec):
    p = starter_backup_path(spec)
    if not os.path.exists(p):
        return None
    try:
        with open(p, "r", encoding="utf-8") as f:
            return int(f.readline().strip(), 16)
    except Exception:
        return None

def starter_backup_clear(spec):
    try:
        os.remove(starter_backup_path(spec))
    except Exception:
        pass

def starter_multi_path(spec):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    return os.path.join(BACKUP_DIR, "flag_%s.hex" % _safe_file_part(spec["name"]))

def starter_multi_backup_write(spec, pairs):
    with open(starter_multi_path(spec), "w", encoding="utf-8") as f:
        for off, hexstr in pairs:
            f.write("%s=%s\n" % (off, hexstr))
        f.write("# %s\n" % time.strftime("%Y-%m-%d %H:%M:%S"))

def starter_multi_backup_read(spec):
    p = starter_multi_path(spec)
    if not os.path.exists(p):
        return None
    pairs = []
    try:
        with open(p, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                off, _, hexstr = line.partition("=")
                pairs.append((off.strip(), hexstr.strip()))
    except Exception:
        return None
    return pairs or None

def starter_multi_backup_clear(spec):
    try:
        os.remove(starter_multi_path(spec))
    except Exception:
        pass

def starter_multi_lock_loop(ev, targets):
    while not ev.is_set():
        for addr, hexstr in targets:
            poke_raw(addr, hexstr)
        ev.wait(LOCK_INTERVAL)

def starter_multi_worker(spec):
    """多地址写入型（图板解谜）：开启备份并锁定，关闭写回备份"""
    name = spec["name"]
    key = starter_key(spec)
    t0 = time.perf_counter()

    targets = []
    for off, val in spec["writes"]:
        addr = get_final_address("[[main+041F8688]+49A0]+" + off)
        if addr is None:
            lbl_status.config(text=f"{name} 寻址失败（{off}）", fg="red")
            return
        v = val.replace(" ", "").replace("0x", "").replace("0X", "")
        size = len(v) // 2
        # 和「遭遇种族」一致：给的十六进制是数值，写内存时按小端倒过来；raw=True 才原样写
        wire = v if spec.get("raw") else int(v, 16).to_bytes(size, "little").hex()
        targets.append((off, addr, val, wire.upper(), size))

    # ---- 关闭 ----
    if starter_toggle_on(spec):
        ev = STARTER_LOCK.pop(key, None)
        if ev is not None:
            ev.set()
        if spec.get("mode") == "lock":        # 只锁型：关闭不改内存
            starter_toggle_sync_state()
            cost = (time.perf_counter() - t0) * 1000
            lbl_status.config(text=f"{name} 已关闭（只停止锁定，数值保持现状，{cost:.1f}ms）",
                              fg=FG_DIM)
            return
        saved = starter_multi_backup_read(spec)
        if not saved:
            lbl_status.config(text=f"{name}：没找到备份，只停了锁定", fg="red")
            starter_toggle_sync_state()
            return
        for off, hexstr in saved:
            addr = get_final_address("[[main+041F8688]+49A0]+" + off)
            if addr is None or not poke_raw(addr, hexstr):
                lbl_status.config(text=f"{name} 还原失败（{off}）", fg="red")
                return
        starter_multi_backup_clear(spec)
        starter_toggle_sync_state()
        cost = (time.perf_counter() - t0) * 1000
        lbl_status.config(text=f"{name} 已关闭（已写回 {len(saved)} 处备份，{cost:.1f}ms）",
                          fg=FG_DIM)
        return

    # ---- 开启：备份 → 写入 → 锁定（只锁型跳过备份） ----
    if spec.get("mode") != "lock":
        pairs = []
        for off, addr, _val, _wire, size in targets:
            data = read_raw(addr, size)
            if not data:
                lbl_status.config(text=f"{name} 读取失败（{off}）", fg="red")
                return
            pairs.append((off, data.hex().upper()))
        starter_multi_backup_write(spec, pairs)
        if not os.path.exists(starter_multi_path(spec)):
            lbl_status.config(text=f"{name} 备份文件写入失败，已取消开启", fg="red")
            return

    for off, addr, _val, wire, _size in targets:
        if not poke_raw(addr, wire):
            lbl_status.config(text=f"{name} 写入失败（{off}）", fg="red")
            return

    ev = threading.Event()
    STARTER_LOCK[key] = ev
    threading.Thread(target=starter_multi_lock_loop,
                     args=(ev, [(a, w) for _, a, _v, w, _s in targets]), daemon=True).start()

    starter_toggle_sync_state()
    cost = (time.perf_counter() - t0) * 1000
    extra2 = ""
    if spec.get("mode") != "lock":
        extra2 = "，备份文件 backup\\%s" % os.path.basename(starter_multi_path(spec))
    lbl_status.config(
        text=f"{name} 已开启（{len(targets)} 处，每 {int(LOCK_INTERVAL * 1000)}ms 回写"
             f"{extra2}，关闭写回备份，{cost:.1f}ms）", fg=DECRYPT_GREEN)

def starter_lock_loop(ev, addr, hexval):
    while not ev.is_set():
        poke_hex(addr, hexval, 1)
        ev.wait(LOCK_INTERVAL)

def starter_stop_all_locks():
    """断开/关窗：停回写，但保留备份文件，重连后还能还原"""
    for ev in STARTER_LOCK.values():
        ev.set()
    STARTER_LOCK.clear()

def starter_toggle_on(spec):
    return (starter_key(spec) in STARTER_LOCK) or (starter_backup_read(spec) is not None)

def starter_do_close(spec, addr):
    """关掉一个开关（按 key）。返回 (是否成功, 说明)"""
    key = starter_key(spec)
    ev = STARTER_LOCK.pop(key, None)
    if ev is not None:
        ev.set()
    if spec.get("mode") == "lock":      # 只锁型：关闭不改内存
        return True, "已停止锁定（数值保持现状）"
    orig = starter_backup_read(spec)
    if orig is None:
        return False, "没有备份文件"
    if not poke_hex(addr, "%02X" % orig, 1):
        return False, "还原失败"
    starter_backup_clear(spec)
    return True, "写回备份 0x%02X" % orig

def add_toggle_cells(box, specs, cols, start=0, by_column=False):
    """把若干开关按 cols 列铺进 grid：名字 + ⓘ 在左，开启/关闭按钮在右（None 占位留空）"""
    if by_column:
        rows = max(1, -(-len(specs) // cols))
        pos = [(i % rows, i // rows) for i in range(len(specs))]
    else:
        pos = [divmod(start + i, cols) for i in range(len(specs))]

    for i, sp in enumerate(specs):
        if sp is None:                  # 空位
            continue
        row, c = pos[i]
        cell = tk.Frame(box, bg=BG_WIN)
        cell.grid(row=row, column=c, sticky="ew", pady=1, padx=3)

        btn = ttk.Button(cell, text="开启", width=6, state="disabled",
                         style="Compact.TButton",
                         command=lambda n=sp["name"]: on_starter_toggle(n))
        btn.pack(side=tk.RIGHT)

        lbl = tk.Label(cell, text=sp["name"], bg=BG_WIN, fg=FG_TEXT,
                       font=FONT_UI, anchor="w")
        lbl.pack(side=tk.LEFT)
        if sp.get("hint"):
            make_info_mark(cell, sp["hint"], padx=(4, 0))

        STARTER_TOGGLE_BTNS[sp["name"]] = (btn, lbl)
        DEX_BUTTONS.append(btn)

def starter_toggle_sync_state():
    for sp in ALL_TOGGLES:
        if sp is None or sp["name"] not in STARTER_TOGGLE_BTNS:
            continue
        on = starter_toggle_on(sp)
        btn, lbl = STARTER_TOGGLE_BTNS[sp["name"]]
        btn.config(text="关闭" if on else "开启")
        lbl.config(fg=FG_ACTIVE if on else FG_TEXT)

def set_toggles_enabled(enabled):
    st = "normal" if enabled else "disabled"
    for _b, _l in STARTER_TOGGLE_BTNS.values():
        try:
            _b.config(state=st)
        except Exception:
            pass

def set_group_enabled(name, enabled):
    """只启用/禁用同一个 key 组里的按钮（避免点一下所有按钮闪一下）"""
    spec = starter_toggle_spec(name)
    if spec is None:
        return
    key = starter_key(spec)
    st = "normal" if enabled else "disabled"
    for other_name, (btn, _lbl) in STARTER_TOGGLE_BTNS.items():
        osp = starter_toggle_spec(other_name)
        if osp is not None and starter_key(osp) == key:
            try:
                btn.config(state=st)
            except Exception:
                pass

STARTER_BUSY = {"on": False}            # 有开关操作正在进行（连点保护）

def on_starter_toggle(name):
    if not _need_link():
        return
    if STARTER_BUSY["on"]:
        # 连点/操作未完成：直接忽略，等备份写完、按钮恢复再说
        lbl_status.config(text="上一个操作还没完成，请稍候…", fg=FG_DIM)
        return
    STARTER_BUSY["on"] = True
    _sp = starter_toggle_spec(name)
    if _sp is not None and _sp.get("mode") != "lock":
        # 只有“要备份”的开关才变灰等待；只锁型（嘎啦嘎啦/图板解谜）不闪
        set_group_enabled(name, False)
    threading.Thread(target=starter_toggle_worker, args=(name,), daemon=True).start()

STARTER_OP_LOCK = threading.Lock()      # 同一时刻只处理一次开关操作

def starter_toggle_worker(name):
    with STARTER_OP_LOCK:
        try:
            _starter_toggle_body(name)
        finally:
            STARTER_BUSY["on"] = False
            starter_toggle_sync_state()
            set_group_enabled(name, is_linked())

def _starter_toggle_body(name):
    spec = starter_toggle_spec(name)
    if spec is None:
        return

    if spec.get("writes"):          # 多地址写入型
        starter_multi_worker(spec)
        return

    off = spec["off"]
    key = starter_key(spec)
    t0 = time.perf_counter()
    expr = tr_expr_val("[[main+041F8688]+49A0]+" + off, spec.get("lock"))
    addr = get_final_address(expr)
    if addr is None:
        lbl_status.config(text=f"{name} 寻址失败", fg="red")
        return

    # ---------------- 关闭 ----------------
    if starter_toggle_on(spec):
        ok, msg = starter_do_close(spec, addr)
        starter_toggle_sync_state()
        if not ok:
            lbl_status.config(text=f"{name} 关闭失败：{msg}", fg="red")
            return
        cost = (time.perf_counter() - t0) * 1000
        lbl_status.config(text=f"{name} 已关闭（{msg}，备份文件已删除，{cost:.1f}ms）",
                          fg=FG_DIM)
        return

    # ---------------- 开启：同字节的其它组先各自还原 ----------------
    closed = []
    for other in ALL_TOGGLES:
        if other is None or other is spec:
            continue
        if "off" not in other or "off" not in spec:
            continue
        # 美版可能把同一个日版字节拆成了两个地址，所以要比“实际表达式”而不是 off
        o_expr = tr_expr_val("[[main+041F8688]+49A0]+" + other["off"], other.get("lock"))
        if o_expr != expr:
            continue
        if starter_key(other) == key:      # 同一组（超梦/急冻鸟）不算冲突
            continue
        if starter_toggle_on(other):
            ok, _ = starter_do_close(other, get_final_address(o_expr))
            if ok:
                closed.append(other["name"])

    orig = None
    if spec.get("mode") != "lock":         # 只锁型不备份
        data = read_raw(addr, 1)
        if not data:
            lbl_status.config(text=f"{name} 读取失败", fg="red")
            return
        orig = data[0]
        starter_backup_write(spec, orig)
        if not os.path.exists(starter_backup_path(spec)):
            lbl_status.config(text=f"{name} 备份文件写入失败，已取消开启", fg="red")
            return

    lock_val = tr_val(expr, spec["lock"])
    if not poke_hex(addr, lock_val, 1):
        lbl_status.config(text=f"{name} 写入失败", fg="red")
        return

    ev = threading.Event()
    STARTER_LOCK[key] = ev
    threading.Thread(target=starter_lock_loop,
                     args=(ev, addr, lock_val), daemon=True).start()

    starter_toggle_sync_state()
    cost = (time.perf_counter() - t0) * 1000
    extra = ("；已自动关闭同字节的 " + "、".join(closed)) if closed else ""
    if orig is None:
        detail = "只锁定 0x%s（关闭只停回写）" % spec["lock"]
    else:
        detail = "备份原值 0x%02X，锁定 0x%s" % (orig, spec["lock"])
    if orig is not None:
        detail += "，备份文件 backup\\%s" % os.path.basename(starter_backup_path(spec))
    lbl_status.config(
        text=f"{name} 已开启（{detail}，每 {int(LOCK_INTERVAL * 1000)}ms 回写"
             f"{extra}，{cost:.1f}ms）", fg=DECRYPT_GREEN)


# ---------- 传说圣兽（弹窗） ----------
LEGEND_BEASTS = [("炎帝", "00"), ("雷公", "01"), ("水君", "02")]
LEGEND_LOCS = [
    ("1号道路", "1303"), ("2号道路", "1403"), ("3号道路", "1503"),
    ("4号道路", "1603"), ("5号道路", "1703"), ("6号道路", "1803"),
    ("7号道路", "1903"), ("8号道路", "1A03"), ("9号道路", "1B03"),
    ("10号道路", "1C03"), ("11号道路", "1D03"), ("12号道路", "1E03"),
    ("13号道路", "1F03"), ("14号道路", "2003"), ("15号道路", "2103"),
    ("16号道路", "2203"), ("17号道路", "2303"), ("18号道路", "2403"),
    ("19号道路", "2503"), ("20号道路", "2603"), ("21号道路", "2703"),
    ("22号道路", "2903"), ("23号道路", "2A03"), ("24号道路", "2B03"),
    ("25号道路", "2C03"),
    ("热气之路(测试)", "2D03"),
]
LEGEND_TOGGLES = [
    {"name": "蓝宝石未交付", "off": "26574", "lock": "05"},
    {"name": "圣兽未抓", "off": "2856B", "lock": "01"},
]
LEGEND_SPECIES = {"F3": "雷公", "F4": "炎帝", "F5": "水君"}
LEGEND_EXPR = "[[main+041F8688]+49A0]+"
LEGEND_LOC_EXPR = "3F31E"

LEGEND_UI = {"win": None, "btns": {}, "labels": {}, "spray_btn": None,
             "combo": None, "loc_combo": None,
             "locks": {}, "sel": {}, "lbl": {}, "iv_lbls": {},
             "img": None, "img_ref": None}

def legend_lock_loop(ev, addr, hexval, size=1):
    while not ev.is_set():
        poke_hex(addr, hexval, size)
        ev.wait(LOCK_INTERVAL)

def legend_spray_entry():
    """解密页「其他功能」里的那一项，和本窗口共用同一个锁定"""
    for e in LOCK_ROWS:
        if e["item"].get("name") == "开启喷雾":
            return e
    return None

def legend_gate_beast():
    """指定圣兽：只有「蓝宝石未交付」开启时才能下拉；关掉它则回到未指定并解除"""
    cb = LEGEND_UI.get("combo")
    if cb is None:
        return
    allowed = "蓝宝石未交付" in LEGEND_UI["locks"]
    try:
        cb.config(state="readonly" if allowed else "disabled")
    except Exception:
        pass
    if not allowed and "指定圣兽" in LEGEND_UI["locks"]:
        ev = LEGEND_UI["locks"].pop("指定圣兽")
        ev.set()
        LEGEND_UI["sel"].pop("指定圣兽", None)
        try:
            cb.current(0)
        except Exception:
            pass

def legend_paint():
    try:
        legend_gate_beast()
        labels = LEGEND_UI.get("labels", {})
        for name, btn in LEGEND_UI["btns"].items():
            on = name in LEGEND_UI["locks"]
            btn.config(text="关闭" if on else "开启")
            lb = labels.get(name)
            if lb is not None:
                lb.config(fg=FG_ACTIVE if on else FG_TEXT)

        # 两个下拉：锁定中名字变橙
        for title in ("指定圣兽", "圣兽地点"):
            lb = labels.get(title)
            if lb is not None:
                lb.config(fg=FG_ACTIVE if title in LEGEND_UI["locks"] else FG_TEXT)

        # 开启喷雾（和解密页共用）
        sb = LEGEND_UI.get("spray_btn")
        if sb is not None:
            e = legend_spray_entry()
            on = e is not None and e["job"] is not None
            sb.config(text="关闭" if on else "开启")
            lb = labels.get("开启喷雾")
            if lb is not None:
                lb.config(fg=FG_ACTIVE if on else FG_TEXT)
    except Exception:
        pass

def legend_stop_all():
    for ev in LEGEND_UI["locks"].values():
        ev.set()
    LEGEND_UI["locks"].clear()
    LEGEND_UI["sel"].clear()
    legend_paint()

def legend_toggle(name):
    if not _need_link():
        return
    ev = LEGEND_UI["locks"].get(name)
    if ev is not None:                      # 关闭：只停回写
        ev.set()
        LEGEND_UI["locks"].pop(name, None)
        legend_paint()
        lbl_status.config(text=f"{name} 已关闭（只停回写，数值保持现状）", fg=FG_DIM)
        return

    spec = next((t for t in LEGEND_TOGGLES if t["name"] == name), None)
    addr = get_final_address(LEGEND_EXPR + spec["off"])
    if addr is None:
        lbl_status.config(text=f"{name} 寻址失败", fg="red")
        return
    if not poke_hex(addr, spec["lock"], 1):
        lbl_status.config(text=f"{name} 写入失败", fg="red")
        return
    ev = threading.Event()
    LEGEND_UI["locks"][name] = ev
    threading.Thread(target=legend_lock_loop, args=(ev, addr, spec["lock"], 1),
                     daemon=True).start()
    legend_paint()
    lbl_status.config(
        text=f"{name} 已开启（锁定 0x{spec['lock']}，每 {int(LOCK_INTERVAL * 1000)}ms 回写）",
        fg=DECRYPT_GREEN)

def legend_on_toggle(name):
    threading.Thread(target=legend_toggle, args=(name,), daemon=True).start()

def legend_spray_click():
    if not _need_link():
        return
    e = legend_spray_entry()
    if e is None:
        lbl_status.config(text="找不到「开启喷雾」功能", fg="red")
        return
    threading.Thread(target=_legend_spray_worker, args=(e,), daemon=True).start()

def _legend_spray_worker(e):
    lock_do(e)          # 与解密页同一个开关：状态、回写、按钮都共用
    legend_paint()

def legend_lock_value(title, off, size, hexval):
    """下拉型：写入目标值并持续锁定。返回 True/False"""
    addr = get_final_address(LEGEND_EXPR + off)
    if addr is None:
        lbl_status.config(text=f"{title} 寻址失败", fg="red")
        return False
    if not poke_hex(addr, hexval, size):
        lbl_status.config(text=f"{title} 写入失败", fg="red")
        return False
    ev = LEGEND_UI["locks"].get(title)
    if ev is not None:
        ev.set()
    ev = threading.Event()
    LEGEND_UI["locks"][title] = ev
    threading.Thread(target=legend_lock_loop, args=(ev, addr, hexval, size),
                     daemon=True).start()
    return True

# 两个下拉共用一套逻辑：title / 表 / 地址 / 字节数 / 控件键 / 前置开关
LEGEND_BEAST_SEL = {"title": "指定圣兽", "table": LEGEND_BEASTS, "off": "264EA",
                    "size": 1, "combo": "combo", "gate": "蓝宝石未交付"}
LEGEND_LOC_SEL = {"title": "圣兽地点", "table": LEGEND_LOCS, "off": LEGEND_LOC_EXPR,
                  "size": 2, "combo": "loc_combo", "gate": None}

def legend_sel_apply(sel, idx):
    name, val = sel["table"][idx]
    if legend_lock_value(sel["title"], sel["off"], sel["size"], val):
        LEGEND_UI["sel"][sel["title"]] = idx
        legend_paint()
        lbl_status.config(text=f"{sel['title']} 已锁定：{name}（{val}）", fg=DECRYPT_GREEN)

def legend_sel_changed(sel, event=None):
    if not _need_link():
        return
    cb = LEGEND_UI.get(sel["combo"])
    if sel["gate"] and sel["gate"] not in LEGEND_UI["locks"]:
        lbl_status.config(text="请先开启「%s」" % sel["gate"], fg="red")
        try:
            cb.current(0)
        except Exception:
            pass
        return
    idx = cb.current() if cb is not None else -1
    if idx <= 0:                              # 「未指定」= 解除锁定
        ev = LEGEND_UI["locks"].pop(sel["title"], None)
        if ev is not None:
            ev.set()
        LEGEND_UI["sel"].pop(sel["title"], None)
        legend_paint()
        lbl_status.config(text=f"{sel['title']} 已解除（只停回写，数值保持现状）", fg=FG_DIM)
        return
    threading.Thread(target=legend_sel_apply, args=(sel, idx - 1), daemon=True).start()

def legend_read():
    if not _need_link():
        return
    threading.Thread(target=legend_read_worker, daemon=True).start()

def legend_read_worker():
    lbl = LEGEND_UI["lbl"]
    addr = get_final_address(LEGEND_EXPR + "28558")
    data = read_raw(addr, 13) if addr is not None else None
    if not data or len(data) < 13:
        for k in lbl:
            lbl[k].config(text="--", fg="red")
        for _w in LEGEND_UI.get("iv_lbls", {}).values():
            _w.config(text="--", fg="red")
        lbl_status.config(text="传说圣兽 读取失败", fg="red")
        return

    ivs4 = int.from_bytes(data[0:4], "little")
    pid = int.from_bytes(data[4:8], "little")
    sp = data[8]
    hp = int.from_bytes(data[10:12], "little")    # 28562..28563
    lv = data[12]                                  # 28564

    if "sp" in lbl:
        lbl["sp"].config(text=LEGEND_SPECIES.get("%02X" % sp, "未知（%02X）" % sp),
                         fg=FG_TEXT)
    if "lv" in lbl: lbl["lv"].config(text=str(lv), fg=FG_TEXT)
    if "nature" in lbl:
        lbl["nature"].config(text=NATURE_NAMES[pid % 25], fg=FG_TEXT)
    if "pid" in lbl: lbl["pid"].config(text="%08X" % pid, fg=FG_TEXT)
    if "hp" in lbl: lbl["hp"].config(text=str(hp), fg=FG_TEXT)

    ivs = {"hp_iv": ivs4 & 31, "atk": (ivs4 >> 5) & 31, "def": (ivs4 >> 10) & 31,
           "spe": (ivs4 >> 15) & 31, "spa": (ivs4 >> 20) & 31, "spd": (ivs4 >> 25) & 31}
    for k, v in ivs.items():
        w = LEGEND_UI.get("iv_lbls", {}).get(k)
        if w is not None:
            w.config(text=str(v), fg=FG_TEXT)

    # 地点（两种字节序都认）
    loc_name = None
    if "loc" in lbl:
        la = get_final_address(LEGEND_EXPR + LEGEND_LOC_EXPR)
        ld = read_raw(la, 2) if la is not None else None
        if not ld or len(ld) < 2:
            lbl["loc"].config(text="读取失败", fg="red")
        else:
            le = "%04X" % int.from_bytes(ld[:2], "little")
            bf = "%02X%02X" % (ld[0], ld[1])
            hit = next(((n, c) for n, c in LEGEND_LOCS if c.upper() in (le, bf)), None)
            if hit:
                loc_name = hit[0]
                lbl["loc"].config(text=hit[0], fg=FG_TEXT)
            else:
                lbl["loc"].config(text="未知（内存 %s，值 %s）" % (bf, le), fg=FG_DIM)

    shiny_flag = False
    if "shiny" in lbl:
        ts_addr = get_final_address(LEGEND_EXPR + "244EE")
        ts = read_raw(ts_addr, 4) if ts_addr is not None else None
        if not ts or len(ts) < 4:
            lbl["shiny"].config(text="--", fg=FG_DIM)
        else:
            tid = int.from_bytes(ts[0:2], "little")
            sid = int.from_bytes(ts[2:4], "little")
            sv = tid ^ sid ^ (pid >> 16) ^ (pid & 0xFFFF)
            shiny_flag = sv < 8
            lbl["shiny"].config(text="是" if sv < 8 else "否",
                                fg=DECRYPT_GREEN if sv < 8 else FG_TEXT)

    # 精灵图
    if LEGEND_UI.get("img") is not None:
        img = party_sprite(_nat3(sp), shiny_flag, 64)
        LEGEND_UI["img"].config(image=img if img is not None else "")
        LEGEND_UI["img_ref"] = img

    _tail = "，位置 %s" % loc_name if loc_name else ""
    lbl_status.config(
        text="传说圣兽 已读取（%s%s）" % ("闪光" if shiny_flag else "非闪光", _tail),
        fg=DECRYPT_GREEN)

def open_legend():
    if not _need_link():
        return
    if LEGEND_UI["win"] is not None:
        LEGEND_UI["win"].lift()
        return

    win = tk.Toplevel(root)
    win.title("传说圣兽")
    win.configure(bg=BG_WIN)
    win.transient(root)
    apply_icon(win)
    win.withdraw()
    LEGEND_UI["win"] = win
    LEGEND_UI["btns"] = {}
    LEGEND_UI["labels"] = {}
    LEGEND_UI["lbl"] = {}
    LEGEND_UI["iv_lbls"] = {}
    LEGEND_UI["img"] = None
    LEGEND_UI["img_ref"] = None

    body = tk.Frame(win, bg=BG_WIN)
    body.pack(fill="both", expand=True, padx=10, pady=(2, 8))

    # ---------------- 上：功能（两列） ----------------
    g_mod = make_group(body, "功能")
    g_mod.pack(fill="x", pady=(8, 8))

    m = tk.Frame(g_mod.inner, bg=BG_WIN)
    m.pack(fill="x", padx=10, pady=(6, 6))
    m.columnconfigure(0, weight=1)
    m.columnconfigure(1, weight=1)

    def cell(r, c):
        f = tk.Frame(m, bg=BG_WIN)
        f.grid(row=r, column=c, sticky="ew", pady=1,
               padx=(0, 10) if c == 0 else (10, 0))
        return f

    # 左列：蓝宝石未交付 / 指定圣兽 / 圣兽地点
    c00 = cell(0, 0)
    lb = tk.Label(c00, text="蓝宝石未交付", bg=BG_WIN, fg=FG_TEXT,
                  font=FONT_UI, anchor="w")
    lb.pack(side=tk.LEFT)
    LEGEND_UI["labels"]["蓝宝石未交付"] = lb
    tb = ttk.Button(c00, text="开启", width=6, style="Compact.TButton",
                    command=lambda: legend_on_toggle("蓝宝石未交付"))
    tb.pack(side=tk.RIGHT)
    LEGEND_UI["btns"]["蓝宝石未交付"] = tb

    c01 = cell(0, 1)
    lb = tk.Label(c01, text="圣兽未抓", bg=BG_WIN, fg=FG_TEXT,
                  font=FONT_UI, anchor="w")
    lb.pack(side=tk.LEFT)
    LEGEND_UI["labels"]["圣兽未抓"] = lb
    tb = ttk.Button(c01, text="开启", width=6, style="Compact.TButton",
                    command=lambda: legend_on_toggle("圣兽未抓"))
    tb.pack(side=tk.RIGHT)
    LEGEND_UI["btns"]["圣兽未抓"] = tb

    c10 = cell(1, 0)
    lb = tk.Label(c10, text="指定圣兽", bg=BG_WIN, fg=FG_TEXT,
                  font=FONT_UI, anchor="w")
    lb.pack(side=tk.LEFT)
    LEGEND_UI["labels"]["指定圣兽"] = lb
    cb = ttk.Combobox(c10, values=["未指定"] + [n for n, _ in LEGEND_BEASTS],
                      state="readonly", width=16)
    cb.pack(side=tk.RIGHT)
    cb.bind("<<ComboboxSelected>>", lambda e: legend_sel_changed(LEGEND_BEAST_SEL, e))
    cb.set("未指定")
    _COMBO_CAP[cb] = 8          # エンテイ/ライコウ/スイクン 就这几个字，别被长名字撑宽
    LEGEND_UI["combo"] = cb

    c11 = cell(1, 1)
    lb = tk.Label(c11, text="开启喷雾", bg=BG_WIN, fg=FG_TEXT,
                  font=FONT_UI, anchor="w")
    lb.pack(side=tk.LEFT)
    LEGEND_UI["labels"]["开启喷雾"] = lb
    sb = ttk.Button(c11, text="开启", width=6, style="Compact.TButton",
                    command=legend_spray_click)
    sb.pack(side=tk.RIGHT)
    LEGEND_UI["spray_btn"] = sb

    c20 = cell(2, 0)
    lb = tk.Label(c20, text="圣兽地点", bg=BG_WIN, fg=FG_TEXT,
                  font=FONT_UI, anchor="w")
    lb.pack(side=tk.LEFT)
    LEGEND_UI["labels"]["圣兽地点"] = lb

    cb2 = ttk.Combobox(c20, values=["未指定"] + [n for n, _ in LEGEND_LOCS],
                       state="readonly", width=16)
    cb2.pack(side=tk.RIGHT)
    cb2.bind("<<ComboboxSelected>>", lambda e: legend_sel_changed(LEGEND_LOC_SEL, e))
    cb2.set("未指定")
    _COMBO_CAP[cb2] = 14        # 地点名上限，超出只在下拉列表里完整显示
    LEGEND_UI["loc_combo"] = cb2

    # 重新打开时，恢复还在锁定中的选择
    if "指定圣兽" in LEGEND_UI["locks"]:
        idx = LEGEND_UI["sel"].get("指定圣兽", -1)
        cb.current(idx + 1 if idx >= 0 else 0)
    if "圣兽地点" in LEGEND_UI["locks"]:
        idx = LEGEND_UI["sel"].get("圣兽地点", -1)
        cb2.current(idx + 1 if idx >= 0 else 0)

    # ---------------- 下：信息卡片 ----------------
    g_info = make_group(body, "精灵信息")
    g_info.pack(fill="both", expand=True)

    head = tk.Frame(g_info.inner, bg=BG_WIN)
    head.pack(fill="x", padx=10, pady=(6, 2))
    ttk.Button(head, text="读取", width=6, style="Compact.TButton",
               command=legend_read).pack(side=tk.RIGHT)

    card = tk.Frame(g_info.inner, bg=BG_WIN)
    card.pack(fill="both", expand=True, padx=10, pady=(2, 10))

    img_box = tk.Frame(card, bg="#F7F7F7", width=96, height=96,
                       highlightthickness=1, highlightbackground=BORDER_GRAY)
    img_box.pack(side=tk.LEFT, padx=(0, 14), anchor="center")
    img_box.pack_propagate(False)
    img = tk.Label(img_box, bg="#F7F7F7", bd=0)
    img.place(relx=0.5, rely=0.5, anchor="center")
    LEGEND_UI["img"] = img

    mid = tk.Frame(card, bg=BG_WIN)
    mid.pack(side=tk.LEFT, fill="y")      # 不拉伸：个体值列紧跟在数值后面
    mid.columnconfigure(1, weight=1)
    for i, (key, cap) in enumerate((("shiny", "闪光"), ("sp", "种类"),
                                    ("pid", "PID"), ("lv", "等级"),
                                    ("hp", "血量"), ("nature", "性格"),
                                    ("loc", "位置"))):
        tk.Label(mid, text=cap, bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
                 anchor="w").grid(row=i, column=0, sticky="w", pady=2,
                                    padx=(0, 10))
        v = tk.Label(mid, text="--", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI, anchor="w")
        v.grid(row=i, column=1, sticky="w", pady=2)
        LEGEND_UI["lbl"][key] = v

    # 个体值单独一列，最右
    ivbox = tk.Frame(card, bg=BG_WIN)
    ivbox.pack(side=tk.LEFT, fill="y", padx=(14, 0), pady=2)
    tk.Label(ivbox, text="个体值", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
             anchor="w").pack(fill="x")
    iv_grid = tk.Frame(ivbox, bg=BG_WIN)
    iv_grid.pack(fill="x", pady=(2, 0))
    for _i, (_k, _cap) in enumerate((("hp_iv", "HP"), ("atk", "攻击"), ("def", "防御"),
                                     ("spa", "特攻"), ("spd", "特防"), ("spe", "速度"))):
        tk.Label(iv_grid, text=_cap, bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
                 anchor="w", width=5).grid(row=_i, column=0, sticky="w", pady=1)
        _v = tk.Label(iv_grid, text="--", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                      anchor="w", width=3)
        _v.grid(row=_i, column=1, sticky="w", pady=1)
        LEGEND_UI["iv_lbls"][_k] = _v

    def on_close():
        LEGEND_UI["win"] = None
        try:
            win.destroy()
        except Exception:
            pass

    win.protocol("WM_DELETE_WINDOW", on_close)
    win._fixed_w = {"zh": 440, "_default": 480}   # 中文 440、日/英 480；切语言时也会按这个重算
    center_over_root(win, win._fixed_w.get(LANG, 480), None)
    win.deiconify()
    legend_paint()


ENCOUNTER_TABS = [
    {"name": "全局遭遇", "items": [
        # 普通开关：4 字节指令替换
        {"name": "闪光",
         "expr": "[[main+041F8688]+4AD0]+4354A",
         "off": "7821E20A", "on": "E209E009"},
        # 遭遇种族：6 字节写入 = 4 字节常量 + 2 字节指令（0x8840 是原版读结构体的指令）
        # 火红 / 叶绿地址不同，expr_lg 只在叶绿卡带上生效
        {"name": "遭遇种族", "type": "select", "search": True, "width": 14,
         "expr": "[[main+041F8688]+4AD0]+85F58",
         "expr_lg": "[[main+041F8688]+4AD0]+85F2C",
         "default": "884018206878", "size": 6,
         "options": ([("关闭", "884018206878")]
                     + [(n, species6_value(i))
                        for i, n in enumerate(SPECIES6_NAMES.strip().splitlines())])},
        # 下拉直接写入：选“默认”就等于关闭
        {"name": "性格", "type": "select",
         "expr": "[[main+041F8688]+4AD0]+40CB6", "default": "0E05",
         "options": [
             ("默认", "0E05"),
             ("勤奋", "2500"), ("怕寂寞", "2501"), ("勇敢", "2502"),
             ("固执", "2503"), ("顽皮", "2504"), ("大胆", "2505"),
             ("坦率", "2506"), ("悠闲", "2507"), ("淘气", "2508"),
             ("乐天", "2509"), ("胆小", "250A"), ("急躁", "250B"),
             ("认真", "250C"), ("爽朗", "250D"), ("天真", "250E"),
             ("内敛", "250F"), ("慢吞吞", "2510"), ("冷静", "2511"),
             ("害羞", "2512"), ("马虎", "2513"), ("温和", "2514"),
             ("温顺", "2515"), ("自大", "2516"), ("慎重", "2517"),
             ("浮躁", "2518"),
         ]},
        {"name": "性别", "type": "select",
         "expr": "[[main+041F8688]+4AD0]+43534", "default": "7821",
         "options": [("默认", "7821"), ("♀", "2100"), ("♂", "21FF")]},
        # 等级：输入 1~100，开启写 21xx，关闭恢复默认
        # 火红 / 叶绿地址不同，expr_lg 只在叶绿卡带上生效
        {"name": "LV", "type": "level",
         "expr": "[[main+041F8688]+4AD0]+85F5E",
         "expr_lg": "[[main+041F8688]+4AD0]+85F32",
         "default": "1C29", "prefix": "21", "max": 100},
    ]},
    {"name": "石室遭遇", "items": [
        {"name": "伊莱斯石室", "type": "seq", "hint": "A ？",
         "expr": "[[main+041F8688]+4AD0]+38AE48", "count": 12,
         "default": "00000000000000000000001B", "options": ROOM_OPTIONS},
        {"name": "那藏石室", "type": "seq", "hint": "C H U O",
         "expr": "[[main+041F8688]+4AD0]+38AE54", "count": 12,
         "default": "02020203030307070714140E", "options": ROOM_OPTIONS},
        {"name": "由格石室", "type": "seq", "hint": "N S I E",
         "expr": "[[main+041F8688]+4AD0]+38AE60", "count": 12,
         "default": "0D0D0D0D1212121208080404", "options": ROOM_OPTIONS},
        {"name": "阿利波卡石室", "type": "seq", "hint": "P L J R Q",
         "expr": "[[main+041F8688]+4AD0]+38AE6C", "count": 12,
         "default": "0F0F0B0B0909111111101010", "options": ROOM_OPTIONS},
        {"name": "科斗石室", "type": "seq", "hint": "Y T G F K",
         "expr": "[[main+041F8688]+4AD0]+38AE78", "count": 12,
         "default": "181813130606060505050A0A", "options": ROOM_OPTIONS},
        {"name": "阿努泽石室", "type": "seq", "hint": "V W X M B",
         "expr": "[[main+041F8688]+4AD0]+38AE84", "count": 12,
         "default": "15151516161617170C0C0101", "options": ROOM_OPTIONS},
        {"name": "澳利弗石室", "type": "seq", "hint": "Z ！",
         "expr": "[[main+041F8688]+4AD0]+38AE90", "count": 12,
         "default": "19191919191919191919191A", "options": ROOM_OPTIONS},
    ]},
    {"name": "变幻洞窟", "items": [
        {"name": "变幻洞窟", "type": "select", "requires": "decrypt",
         "color": "#6600FF",
         "expr": "[[main+041F8688]+49A0]+264D0", "default": "00",
         "options": [
             ("超音蝠", "00"), ("咪利羊", "01"), ("长尾怪手", "02"),
             ("榛果球", "03"), ("壶壶", "04"), ("熊宝宝", "05"),
             ("戴鲁比", "06"), ("惊角鹿", "07"), ("图图犬", "08"),
         ]},
    ]},
]

# ---------- 解密 ----------
# 点一下把两处指令改成“开”的值；成功后解锁需解密的功能
DECRYPT_PATCHES = [
    {"expr": "[[main+041F8688]+4AD0]+4F020", "on": "2100"},
    {"expr": "[[main+041F8688]+4AD0]+4F0F8", "on": "2400"},
]

# ---------- 解密页：金钱 ----------
MONEY_EXPR = "[[main+041F8688]+49A0]+25718"
MONEY_SIZE = 4
MONEY_MAX = 999999

COIN_EXPR = "[[main+041F8688]+49A0]+2571C"
COIN_SIZE = 2
COIN_MAX = 9999

# 解密页里的“数值读写”字段（标签、地址、字节数、上限）
VALUE_FIELDS = [
    {"key": "money", "label": "金钱", "expr": MONEY_EXPR, "size": MONEY_SIZE, "max": MONEY_MAX},
    {"key": "coin",  "label": "代币", "expr": COIN_EXPR,  "size": COIN_SIZE,  "max": COIN_MAX},
]

# ---------- 图鉴（Gen3 位图） ----------
# 位布局来自 PKHeX 的 SAV3：bit = 物种 - 1，字节 = bit // 8，位 = bit % 8（低位优先）
# 所以一个字节管 8 个物种，取值 01/02/04/08/10/20/40/80 对应这 8 只
# 捕获 1 份，看见 3 份（游戏会在三处镜像，必须一起改）
DEX_CAUGHT_EXPR = "[[main+041F8688]+49A0]+2450C"
DEX_SEEN_EXPRS = [
    "[[main+041F8688]+49A0]+24540",
    "[[main+041F8688]+49A0]+25A80",
    "[[main+041F8688]+49A0]+28EA0",
]
DEX_BYTES = 52            # 0x34 = 416 位，足够 386 个物种
DEX_SPECIES_MAX = 386

# 两种目标：捕获 / 看见
DEX_TARGETS = [
    {"key": "caught", "exprs": [DEX_CAUGHT_EXPR]},
    {"key": "seen",   "exprs": DEX_SEEN_EXPRS},
]

# ---------- 训练家（同一块连续内存，两种取值） ----------
# 26408 起 23 个 dword（92 字节）+ 末尾 1 字节 = 93 字节
TRAINER_EXPR = "[[main+041F8688]+49A0]+26408"
TRAINER_LEN = 93

BLOCK_FEATURES = [
    {"key": "trainer_beaten", "label": "全训练家已战",
     "expr": TRAINER_EXPR, "len": TRAINER_LEN,
     # FE + 91×FF + 7F：首字节 bit0 与末字节 bit7 逐位语义
     "payload": bytes([0xFE]) + bytes([0xFF]) * 91 + bytes([0x7F])},
    {"key": "trainer_rematch", "label": "全训练家再战",
     "expr": TRAINER_EXPR, "len": TRAINER_LEN,
     "payload": bytes(TRAINER_LEN)},
    # 野外道具重置：263E5..263FC 连续 24 字节，全零即启用
    {"key": "wild_reset", "label": "野外道具重置",
     "expr": "[[main+041F8688]+49A0]+263E5", "len": 24,
     "payload": bytes(24)},
]

# ---------- 锁定型（持续回写，关闭不还原） ----------
LOCK_FEATURES = [
    {"name": "开启喷雾", "patches": [
        ("[[main+041F8688]+49A0]+264C8", "FA", 1)]},
    {"name": "山洞常亮", "patches": [
        ("[[main+041F8688]+49A0]+254B8", "00", 1),
        ("[[main+041F8688]+49A0]+26468", "0140", 2)]},
    {"name": "狩猎地带球MAX", "patches": [
        ("[[main+041F8688]+49A0]+39908", "63", 1)]},
    {"name": "狩猎地步数MAX", "patches": [
        ("[[main+041F8688]+49A0]+3990A", "03E7", 2)]},
    {"name": "对战搜寻器无限使用", "patches": [
        ("[[main+041F8688]+49A0]+25AC0", "64", 1)]},
]

# ---------- 玩家信息 ----------
# 名字/对手为 7 字节文本；这个地址决定显示哪张形象图
PLAYER_ICON_EXPR = "[[main+041F8688]+49A0]+244EC"
PLAYER_ICON_FILES = {"00": "00.png", "01": "01.png"}
PLAYER_ICON = {"img": None}      # 当前显示的图片（防回收）
PLAYER_IDENT_BOXES = []          # 玩家信息里"标签+数值"的标签框，语言切换时按最长标签调宽

# kind: text=7字节文本 / u16 / u32 / hms2（时:分）/ hms3（时:分:秒）
PLAYER_FIELDS = [
    {"key": "name", "label": "名字", "kind": "text",
     "expr": "[[main+041F8688]+49A0]+244E4", "len": 7},
    {"key": "tid", "label": "TID", "kind": "u16",
     "expr": "[[main+041F8688]+49A0]+244EE"},
    {"key": "sid", "label": "SID", "kind": "u16",
     "expr": "[[main+041F8688]+49A0]+244F0"},
    {"key": "rival", "label": "对手", "kind": "text",
     "expr": "[[main+041F8688]+49A0]+28ED4", "len": 7},
    {"key": "play_time", "label": "游戏时间", "kind": "hms2", "exprs": [
        "[[main+041F8688]+49A0]+244F2", "[[main+041F8688]+49A0]+244F4"]},
    {"key": "hall_time", "label": "名人堂时间", "kind": "hms3", "exprs": [
        "[[main+041F8688]+49A0]+2668E", "[[main+041F8688]+49A0]+2668D",
        "[[main+041F8688]+49A0]+2668C"]},
    {"key": "save_count", "label": "存档次数", "expr": "[[main+041F8688]+49A0]+26688"},
    {"key": "steps", "label": "移动步数", "expr": "[[main+041F8688]+49A0]+2669C"},
    {"key": "battle_all", "label": "对战总数", "expr": "[[main+041F8688]+49A0]+266A4"},
    {"key": "battle_mon", "label": "精灵对战总数", "expr": "[[main+041F8688]+49A0]+266A8"},
    {"key": "battle_trainer", "label": "训练家对战总数", "expr": "[[main+041F8688]+49A0]+266AC"},
    {"key": "hall_count", "label": "名人堂总数", "expr": "[[main+041F8688]+49A0]+266B0"},
    {"key": "caught_total", "label": "精灵捕获总数", "expr": "[[main+041F8688]+49A0]+266B4"},
    {"key": "fish_battle", "label": "垂钓对战总数", "expr": "[[main+041F8688]+49A0]+266B8"},
    {"key": "hatch", "label": "孵化总数", "expr": "[[main+041F8688]+49A0]+266BC"},
    {"key": "evolve", "label": "精灵进化总数", "expr": "[[main+041F8688]+49A0]+266C0"},
    {"key": "center_use", "label": "精灵中心使用次数", "expr": "[[main+041F8688]+49A0]+266C4"},
    {"key": "safari_join", "label": "狩猎地带参加次数", "expr": "[[main+041F8688]+49A0]+266CC"},
    {"key": "cut_use", "label": "居合斩使用次数", "expr": "[[main+041F8688]+49A0]+266D0"},
    {"key": "rock_smash", "label": "碎岩使用次数", "expr": "[[main+041F8688]+49A0]+266D4"},
    {"key": "trade", "label": "精灵交换次数", "expr": "[[main+041F8688]+49A0]+266DC"},
    {"key": "link_win", "label": "联机对战胜利次数", "expr": "[[main+041F8688]+49A0]+266E4"},
    {"key": "link_lose", "label": "联机对战失败次数", "expr": "[[main+041F8688]+49A0]+266E8"},
    {"key": "link_draw", "label": "联机对战平局次数", "expr": "[[main+041F8688]+49A0]+266EC"},
    {"key": "splash_use", "label": "使用跃起次数", "expr": "[[main+041F8688]+49A0]+266F0"},
    {"key": "struggle_use", "label": "使用挣扎次数", "expr": "[[main+041F8688]+49A0]+266F4"},
    {"key": "slot_bonus", "label": "老虎机奖励次数", "expr": "[[main+041F8688]+49A0]+266F8"},
    {"key": "slot_streak", "label": "老虎机连续奖励次数", "expr": "[[main+041F8688]+49A0]+266FC"},
    {"key": "buy_item", "label": "道具购买次数", "expr": "[[main+041F8688]+49A0]+26720"},
    {"key": "dex_view", "label": "查看图鉴次数", "expr": "[[main+041F8688]+49A0]+2672C"},
    {"key": "medal", "label": "获得奖章次数", "expr": "[[main+041F8688]+49A0]+26730"},
    {"key": "jump_down", "label": "跳台次数", "expr": "[[main+041F8688]+49A0]+26734"},
]

# 形象：读 1 字节，按值选 image\ 下的图片
PLAYER_FACE_EXPR = "[[main+041F8688]+49A0]+244EC"
PLAYER_FACE_FILES = {0: "00.png", 1: "01.png"}
_face_cache = {}

# 没写 kind 的默认是 u32（4 字节十进制）
for _pf in PLAYER_FIELDS:
    _pf.setdefault("kind", "u32")

# 字节值（十进制索引）→ 日文字符；索引 0 为空
CHAR_MAP = [
    "",     "あ",     "い",     "う",     "え",     "お",     "か",     "き",
    "く",     "け",     "こ",     "さ",     "し",     "す",     "せ",     "そ",
    "た",     "ち",     "つ",     "て",     "と",     "な",     "に",     "ぬ",
    "ね",     "の",     "は",     "ひ",     "ふ",     "へ",     "ほ",     "ま",
    "み",     "む",     "め",     "も",     "や",     "ゆ",     "よ",     "ら",
    "り",     "る",     "れ",     "ろ",     "わ",     "を",     "ん",     "ぁ",
    "ぃ",     "ぅ",     "ぇ",     "ぉ",     "ゃ",     "ゅ",     "ょ",     "が",
    "ぎ",     "ぐ",     "げ",     "ご",     "ざ",     "じ",     "ず",     "ぜ",
    "ぞ",     "だ",     "ぢ",     "づ",     "で",     "ど",     "ば",     "び",
    "ぶ",     "べ",     "ぼ",     "ぱ",     "ぴ",     "ぷ",     "ぺ",     "ぽ",
    "っ",     "ア",     "イ",     "ウ",     "エ",     "オ",     "カ",     "キ",
    "ク",     "ケ",     "コ",     "サ",     "シ",     "ス",     "セ",     "ソ",
    "タ",     "チ",     "ツ",     "テ",     "ト",     "ナ",     "ニ",     "ヌ",
    "ネ",     "ノ",     "ハ",     "ヒ",     "フ",     "ヘ",     "ホ",     "マ",
    "ミ",     "ム",     "メ",     "モ",     "ヤ",     "ユ",     "ヨ",     "ラ",
    "リ",     "ル",     "レ",     "ロ",     "ワ",     "ヲ",     "ン",     "ァ",
    "ィ",     "ゥ",     "ェ",     "ォ",     "ャ",     "ュ",     "ョ",     "ガ",
    "ギ",     "グ",     "ゲ",     "ゴ",     "ザ",     "ジ",     "ズ",     "ゼ",
    "ゾ",     "ダ",     "ヂ",     "ヅ",     "デ",     "ド",     "バ",     "ビ",
    "ブ",     "ベ",     "ボ",     "パ",     "ピ",     "プ",     "ペ",     "ポ",
    "ッ",     "0",     "1",     "2",     "3",     "4",     "5",     "6",
    "7",     "8",     "9",     "！",     "？",     "。",     "ー",     "・",
    "…",     "『",     "』",     "「",     "」",     "♂",     "♀",     "円",
    ".",     "×",     "/",     "A",     "B",     "C",     "D",     "E",
    "F",     "G",     "H",     "I",     "J",     "K",     "L",     "M",
    "N",     "O",     "P",     "Q",     "R",     "S",     "T",     "U",
    "V",     "W",     "X",     "Y",     "Z",     "a",     "b",     "c",
    "d",     "e",     "f",     "g",     "h",     "i",     "j",     "k",
    "l",     "m",     "n",     "o",     "p",     "q",     "r",     "s",
    "t",     "u",     "v",     "w",     "x",     "y",     "z",     "▶",
    ":",     "Ä",     "Ö",     "Ü",     "ä",     "ö",     "ü",     "",
    "",     "",     "",     "",     "",     "",     "",     "",

]

def char_text(data):
    """7 字节 → 名字文本；0x00 / 0xFF 视为结束"""
    out = []
    for b in data:
        if b in (0, 0xFF):
            break
        out.append(CHAR_MAP[b] if 0 <= b < len(CHAR_MAP) else "?")
    text = "".join(out).strip()
    return text if text else "-"


# ---------- 培育屋 ----------
# type: lock=锁定（开启后持续回写，关闭不还原）/ shot=单点发送
BREED_FEATURES = [
    {"name": "第一个满级", "type": "lock",
     "expr": "[[main+041F8688]+49A0]+28492", "value": "FF", "size": 1},
    {"name": "第二个满级", "type": "lock",
     "expr": "[[main+041F8688]+49A0]+2851E", "value": "FF", "size": 1},
    {"name": "快速出蛋", "type": "shot",
     "expr": "[[main+041F8688]+49A0]+28521", "value": "FF", "size": 1},
    {"name": "快速孵化（21步）", "type": "lock",
     "expr": "[[main+041F8688]+49A0]+28522", "value": "FE", "size": 1},
    {"name": "免费领走", "type": "lock",
     "expr": "[[main+041F8688]+49A0]+36FF2", "value": "0000", "size": 2,
     "ver_expr": {"fr": "[[main+041F8688]+49A0]+36FF2",
                  "lg": "[[main+041F8688]+49A0]+37000"}},
]

# ---------- 老虎机 ----------
SLOT_PAYOUT_EXPR = "[[main+041F8688]+49A0]+2DB0"
SLOT_PAYOUT_SIZE = 2
SLOT_PAYOUT_MAX = 9999

SLOT_FEATURES = [
    {"name": "已下注", "type": "lock", "patches": [
        ("[[main+041F8688]+49A0]+2D6E", "03", 1)]},
    {"name": "必定777", "type": "lock", "patches": [
        ("[[main+041F8688]+49A0]+2D74", "00", 1),
        ("[[main+041F8688]+49A0]+2D78", "00", 1),
        ("[[main+041F8688]+49A0]+2D7C", "00", 1),
        ("[[main+041F8688]+49A0]+2D80", "06", 1),
        ("[[main+041F8688]+49A0]+2D82", "0A", 1),
        ("[[main+041F8688]+49A0]+2D84", "13", 1)]},
    {"name": "赔付", "type": "input",
     "expr": "[[main+041F8688]+49A0]+2DB0", "size": 2, "max": 9999},
    {"name": "免费兑奖", "type": "lock", "patches": [
        ("[[main+041F8688]+49A0]+2648C", "0000", 2)]},
]

# ---------- 对战功能 ----------
# lock = 锁定（开启后每 100ms 回写；关闭只停回写，不还原数值）
# shot = 单点发送一次
# pick = 一排选项按钮，选中后持续锁定该值；「关闭」只停锁定、不写值
# toggle = 开/关各一个值（关的时候会把 off 写回去）
BATTLE_MINE = [
    {"name": "秒杀", "type": "combo",
     "on": [("[[main+041F8688]+49A0]+23F2E", "09", 1),
            ("[[main+041F8688]+49A0]+23BEA", "40", 1),
            ("[[main+041F8688]+49A0]+23C9A", "40", 1)],
     "off": [("[[main+041F8688]+49A0]+23F2E", "01", 1),
             ("[[main+041F8688]+49A0]+23BEA", "00", 1),
             ("[[main+041F8688]+49A0]+23C9A", "00", 1)]},
    {"name": "100% 命中", "type": "lock", "patches": [
        ("[[main+041F8688]+49A0]+23D5C", "08", 1),
        ("[[main+041F8688]+49A0]+23D64", "08", 1)]},
    {"name": "无硬直", "type": "lock", "patches": [
        ("[[main+041F8688]+49A0]+23B92", "00", 1),
        ("[[main+041F8688]+49A0]+23C42", "00", 1)]},
    {"name": "消除状态", "type": "lock", "patches": [
        ("[[main+041F8688]+49A0]+23B90", "00", 1),
        ("[[main+041F8688]+49A0]+23C40", "00", 1)]},
    {"name": "连击次数最大", "type": "shot", "patches": [
        ("[[main+041F8688]+49A0]+23CCE", "09", 1)]},
    {"name": "对战结果", "type": "pick",
     "exprs": ["[[main+041F8688]+49A0]+23DE6"],
     "options": [("关闭", None), ("胜利", "01"), ("逃走", "04"), ("捕获", "07")]},
]

BATTLE_FOE = [
    {"name": "对方不攻击", "type": "toggle", "size": 2,
     "expr": "[[main+041F8688]+4AD0]+18C70", "on": "2801", "off": "2A00"},
    {"name": "无法逃跑", "type": "shot", "patches": [
        ("[[main+041F8688]+49A0]+23BEB", "04", 1)]},
    {"name": "硬直", "type": "lock", "patches": [
        ("[[main+041F8688]+49A0]+23BEA", "40", 1),
        ("[[main+041F8688]+49A0]+23C9A", "40", 1)]},
    {"name": "连击次数 0", "type": "shot", "patches": [
        ("[[main+041F8688]+49A0]+23CCE", "00", 1)]},
    {"name": "其他状态", "type": "pick",
     "exprs": ["[[main+041F8688]+49A0]+23BE8",
               "[[main+041F8688]+49A0]+23C98"],
     "options": [("关闭", None), ("混乱", "05"), ("畏缩", "08")]},
    {"name": "对战天气", "type": "dropdown",
     "expr": "[[main+041F8688]+49A0]+23E78",
     "options": [("无", "00"), ("下雨", "01"), ("大雨", "02"),
                 ("沙尘暴", "08"), ("日光", "20"), ("冰雹", "80"),
                 ("全部", "FF")]},
]

# 对战页顶部那一行（和「训练家队伍」按钮同一行）
# 捕获训练家精灵：单点写 04 即可，不用锁；每次战斗都要点一次。
#   注意：该位置若是 1C，战斗会卡死，所以只写 04、不要反复乱写。
# 血条加速：0C03 关 / 0B03 开（两字节小端，照 xlsx 写法）
# 这两条日版火红/叶绿地址相同（xlsx 日版表里各只有一行），所以不写 ver。
BATTLE_TOP = [
    {"name": "捕获训练家精灵", "type": "shot", "verify": True,
     "hint": "进入战斗后点击一次使用", "patches": [
        ("[[main+041F8688]+49A0]+22AA8", "04", 1)]},
    {"name": "血条加速", "type": "toggle", "size": 2,
     "hint": "高血量对战有效",
     "on": "0B03", "off": "0C03",
     "expr": "[[main+041F8688]+4AD0]+4D3E4"},
]

# ---------- 对战精灵信息 ----------
# 每只精灵 0x58 字节，四只依次相接：我方1 → 敌方1 → 我方2 → 敌方2
# ---------- 对战精灵信息 ----------
# 每只精灵 0x58 字节，四只依次相接：我方1 → 敌方1 → 我方2 → 敌方2
BATTLE_MON_STRIDE = 0x58
BATTLE_MON_SIDES = [
    {"key": "mine", "label": "我方精灵", "blocks": [
        {"key": "mine1", "label": "精灵 1", "base": "[[main+041F8688]+49A0]+23B40"},
        {"key": "mine2", "label": "精灵 2", "base": "[[main+041F8688]+49A0]+23BF0"},
    ]},
    {"key": "foe", "label": "敌方精灵", "blocks": [
        {"key": "foe1", "label": "精灵 1", "base": "[[main+041F8688]+49A0]+23B98"},
        {"key": "foe2", "label": "精灵 2", "base": "[[main+041F8688]+49A0]+23C48"},
    ]},
]

BATTLE_MON_STATUS = [
    ("无", "00"), ("睡眠", "02"), ("中毒", "08"), ("灼烧", "10"),
    ("冻结", "20"), ("麻痹", "40"), ("剧毒", "80"), ("全部", "FF"),
]
# ---------- 训练家队伍（加密的 0x64 字节结构） ----------
PARTY_BASE = "[[main+041F8688]+49A0]+23F88"
PARTY_STRIDE = 0x64
PARTY_COUNT = 6

# ---------- 队伍（精灵修改页里的 6 只，也是加密 0x64） ----------
TEAM_BASE_JP = "[[main+041F8688]+49A0]+241E0"
TEAM_BASE_US = "[[main+041F8688]+49A0]+24280"
TEAM_UI = {"cells": []}          # 6 个格子：frame / icon / cap / img


def team_base_expr():
    """队伍地址：美版 +24280，日版 +241E0"""
    return TEAM_BASE_US if is_us() else TEAM_BASE_JP

# 性格 = PID % 25
NATURE_NAMES = ["勤奋", "怕寂寞", "勇敢", "固执", "顽皮", "大胆", "坦率", "悠闲",
                "淘气", "乐天", "胆小", "急躁", "认真", "爽朗", "天真", "内敛",
                "慢吞吞", "冷静", "害羞", "马虎", "温和", "温顺", "自大", "慎重",
                "浮躁"]

# 解密：四个 12 字节块的还原顺序（索引 = PID % 24）
BLOCK_ORDER = [
    (0, 1, 2, 3), (0, 1, 3, 2), (0, 2, 1, 3), (0, 3, 1, 2),
    (0, 2, 3, 1), (0, 3, 2, 1), (1, 0, 2, 3), (1, 0, 3, 2),
    (2, 0, 1, 3), (3, 0, 1, 2), (2, 0, 3, 1), (3, 0, 2, 1),
    (1, 2, 0, 3), (1, 3, 0, 2), (2, 1, 0, 3), (3, 1, 0, 2),
    (2, 3, 0, 1), (3, 2, 0, 1), (1, 2, 3, 0), (1, 3, 2, 0),
    (2, 1, 3, 0), (3, 1, 2, 0), (2, 3, 1, 0), (3, 2, 1, 0),
]


# ---------- 背包 ----------
# 每格 4 字节：u16 道具 ID(+0) + u16 数量(+2)；口袋之间首尾相接
# 电脑 30 → 背包 42 → 重要 30 → 精灵球 13 → 招式学习 58 → 树果 43
# 自检：25720+30*4=25798、25798+42*4=25840、25840+30*4=258B8
#       258B8+13*4=258EC、258EC+58*4=259D4、259D4+43*4=25A80
BAG_POCKETS = [
    {"key": "items", "label": "背包道具", "cat": "道具", "icon": "13.png",
     "base": "[[main+041F8688]+49A0]+25798", "slots": 42},
    {"key": "key",   "label": "重要道具", "cat": "重要道具", "icon": "271.png",
     "base": "[[main+041F8688]+49A0]+25840", "slots": 30},
    {"key": "ball",  "label": "精灵球",   "cat": "精灵球", "icon": "4.png",
     "base": "[[main+041F8688]+49A0]+258B8", "slots": 13},
    {"key": "tm",    "label": "招式学习", "cat": "招式学习器盒", "icon": "293.png",
     "base": "[[main+041F8688]+49A0]+258EC", "slots": 58},
    {"key": "berry", "label": "树果",     "cat": "树果袋", "icon": "142.png",
     "base": "[[main+041F8688]+49A0]+259D4", "slots": 43},
    {"key": "pc",    "label": "电脑道具", "cat": "道具", "icon": "pc.png",
     "base": "[[main+041F8688]+49A0]+25720", "slots": 30},
]

# 每格字节布局：interleaved = ID 在 +0、数量在 +2（火红实测）
#               split       = 全部 ID 排一起、后面才是数量表（备用）
BAG_LAYOUT = "interleaved"
BAG_QTY_MAX = 999      # 数量框上限
BAG_KEY_QTY_MAX = 999  # 重要道具的数量上限（想改回“只能 1 个”就改成 1）
BAG_LIST_H = 376       # 格子列表可视高度（像素）= 表头 23 + 13 行×27 + 边框 2


# 道具表：一行「HEX<Tab>名称<Tab>分类」
ITEM_TABLE = """0000	(无)	精灵球
0001	大师球	精灵球
0002	高级球	精灵球
0003	超级球	精灵球
0004	精灵球	精灵球
0005	狩猎球	精灵球
0006	捕网球	精灵球
0007	潜水球	精灵球
0008	巢穴球	精灵球
0009	重复球	精灵球
000A	计时球	精灵球
000B	豪华球	精灵球
000C	纪念球	精灵球
000D	伤药	道具
000E	解毒药	道具
000F	灼伤药	道具
0010	解冻药	道具
0011	解眠药	道具
0012	解麻药	道具
0013	全复药	道具
0014	全满药	道具
0015	厉害伤药	道具
0016	好伤药	道具
0017	万灵药	道具
0018	活力碎片	道具
0019	活力块	道具
001A	美味之水	道具
001B	劲爽汽水	道具
001C	果汁牛奶	道具
001D	哞哞鲜奶	道具
001E	元气粉	道具
001F	元气根	道具
0020	万能粉	道具
0021	复活草	道具
0022	ＰＰ单项小补剂	道具
0023	ＰＰ单项全补剂	道具
0024	ＰＰ多项小补剂	道具
0025	ＰＰ多项全补剂	道具
0026	釜炎仙贝	道具
0027	蓝色玻璃哨	道具
0028	黄色玻璃哨	道具
0029	红色玻璃哨	道具
002A	黑色玻璃哨	道具
002B	白色玻璃哨	道具
002C	树果汁	道具
002D	圣灰	道具
002E	浅滩海盐	道具
002F	浅滩贝壳	道具
0030	红色碎片	道具
0031	蓝色碎片	道具
0032	黄色碎片	道具
0033	绿色碎片	道具
003F	ＨＰ增强剂	道具
0040	攻击增强剂	道具
0041	防御增强剂	道具
0042	速度增强剂	道具
0043	特攻增强剂	道具
0044	神奇糖果	道具
0045	ＰＰ提升剂	道具
0046	特防增强剂	道具
0047	ＰＰ极限提升剂	道具
0049	能力防守	道具
004A	要害攻击	道具
004B	力量强化	道具
004C	防御强化	道具
004D	速度强化	道具
004E	命中强化	道具
004F	特殊强化	道具
0050	皮皮玩偶	道具
0051	向尾喵的尾巴	道具
0053	白银喷雾	道具
0054	黄金喷雾	道具
0055	离洞绳	道具
0056	除虫喷雾	道具
005D	日之石	道具
005E	月之石	道具
005F	火之石	道具
0060	雷之石	道具
0061	水之石	道具
0062	叶之石	道具
0067	小蘑菇	道具
0068	大蘑菇	道具
006A	珍珠	道具
006B	大珍珠	道具
006C	星星沙子	道具
006D	星星碎片	道具
006E	金珠	道具
006F	心之鳞片	道具
0079	橙色邮件	道具
007A	港口邮件	道具
007B	闪亮邮件	道具
007C	机械邮件	道具
007D	木纹邮件	道具
007E	波涛邮件	道具
007F	珠宝邮件	道具
0080	影子邮件	道具
0081	热带邮件	道具
0082	梦境邮件	道具
0083	奇迹邮件	道具
0084	复古邮件	道具
0085	樱子果	树果袋
0086	零余果	树果袋
0087	桃桃果	树果袋
0088	莓莓果	树果袋
0089	利木果	树果袋
008A	苹野果	树果袋
008B	橙橙果	树果袋
008C	柿仔果	树果袋
008D	木子果	树果袋
008E	文柚果	树果袋
008F	勿花果	树果袋
0090	异奇果	树果袋
0091	芒芒果	树果袋
0092	乐芭果	树果袋
0093	芭亚果	树果袋
0094	蔓莓果	树果袋
0095	墨莓果	树果袋
0096	蕉香果	树果袋
0097	西梨果	树果袋
0098	凰梨果	树果袋
0099	榴石果	树果袋
009A	藻根果	树果袋
009B	比巴果	树果袋
009C	哈密果	树果袋
009D	萄葡果	树果袋
009E	茄番果	树果袋
009F	玉黍果	树果袋
00A0	岳竹果	树果袋
00A1	茸丹果	树果袋
00A2	檬柠果	树果袋
00A3	刺角果	树果袋
00A4	椰木果	树果袋
00A5	瓜西果	树果袋
00A6	金枕果	树果袋
00A7	靛莓果	树果袋
00A8	枝荔果	树果袋
00A9	龙睛果	树果袋
00AA	沙鳞果	树果袋
00AB	龙火果	树果袋
00AC	杏仔果	树果袋
00AD	兰萨果	树果袋
00AE	星桃果	树果袋
00AF	谜芝果	树果袋
00B3	光粉	道具
00B4	白色香草	道具
00B5	强制锻炼器	道具
00B6	学习装置	道具
00B7	先制之爪	道具
00B8	安抚之铃	道具
00B9	心灵香草	道具
00BA	讲究头带	道具
00BB	王者之证	道具
00BC	银粉	道具
00BD	护符金币	道具
00BE	洁净之符	道具
00BF	心之水滴	道具
00C0	深海之牙	道具
00C1	深海鳞片	道具
00C2	烟雾球	道具
00C3	不变之石	道具
00C4	气势头带	道具
00C5	幸运蛋	道具
00C6	焦点镜	道具
00C7	金属膜	道具
00C8	吃剩的东西	道具
00C9	龙之鳞片	道具
00CA	电气球	道具
00CB	柔软沙子	道具
00CC	硬石头	道具
00CD	奇迹种子	道具
00CE	黑色眼镜	道具
00CF	黑带	道具
00D0	磁铁	道具
00D1	神秘水滴	道具
00D2	锐利鸟嘴	道具
00D3	毒针	道具
00D4	不融冰	道具
00D5	诅咒之符	道具
00D6	弯曲的汤匙	道具
00D7	木炭	道具
00D8	龙之牙	道具
00D9	丝绸围巾	道具
00DA	升级数据	道具
00DB	贝壳之铃	道具
00DC	海潮薰香	道具
00DD	悠闲薰香	道具
00DE	吉利拳	道具
00DF	金属粉	道具
00E0	粗骨头	道具
00E1	大葱	道具
00FE	红色头巾	道具
00FF	蓝色头巾	道具
0100	粉红头巾	道具
0101	绿色头巾	道具
0102	黄色头巾	道具
0103	音速自行车	重要道具
0104	代币盒	重要道具
0105	蓝卡	重要道具
0106	破旧钓竿	重要道具
0107	好钓竿	重要道具
0108	厉害钓竿	重要道具
0109	船票	重要道具
010A	华丽大赛参加证	重要道具
010C	吼吼鲸喷壶	重要道具
010D	得文的物品	重要道具
010E	集灰袋	重要道具
010F	地下钥匙	重要道具
0110	越野自行车	重要道具
0111	宝可方块盒	重要道具
0112	给大吾的信	重要道具
0113	无限船票	重要道具
0114	红色宝珠	重要道具
0115	蓝色宝珠	重要道具
0116	探测器	重要道具
0117	ＧＯＧＯ护目镜	重要道具
0118	陨石	重要道具
0119	１号客房的钥匙	重要道具
011A	２号客房的钥匙	重要道具
011B	４号客房的钥匙	重要道具
011C	６号客房的钥匙	重要道具
011D	仓库钥匙	重要道具
011E	根桩化石	重要道具
011F	爪子化石	重要道具
0120	得文侦测镜	重要道具
0121	招式学习器０１	招式学习器盒
0122	招式学习器０２	招式学习器盒
0123	招式学习器０３	招式学习器盒
0124	招式学习器０４	招式学习器盒
0125	招式学习器０５	招式学习器盒
0126	招式学习器０６	招式学习器盒
0127	招式学习器０７	招式学习器盒
0128	招式学习器０８	招式学习器盒
0129	招式学习器０９	招式学习器盒
012A	招式学习器１０	招式学习器盒
012B	招式学习器１１	招式学习器盒
012C	招式学习器１２	招式学习器盒
012D	招式学习器１３	招式学习器盒
012E	招式学习器１４	招式学习器盒
012F	招式学习器１５	招式学习器盒
0130	招式学习器１６	招式学习器盒
0131	招式学习器１７	招式学习器盒
0132	招式学习器１８	招式学习器盒
0133	招式学习器１９	招式学习器盒
0134	招式学习器２０	招式学习器盒
0135	招式学习器２１	招式学习器盒
0136	招式学习器２２	招式学习器盒
0137	招式学习器２３	招式学习器盒
0138	招式学习器２４	招式学习器盒
0139	招式学习器２５	招式学习器盒
013A	招式学习器２６	招式学习器盒
013B	招式学习器２７	招式学习器盒
013C	招式学习器２８	招式学习器盒
013D	招式学习器２９	招式学习器盒
013E	招式学习器３０	招式学习器盒
013F	招式学习器３１	招式学习器盒
0140	招式学习器３２	招式学习器盒
0141	招式学习器３３	招式学习器盒
0142	招式学习器３４	招式学习器盒
0143	招式学习器３５	招式学习器盒
0144	招式学习器３６	招式学习器盒
0145	招式学习器３７	招式学习器盒
0146	招式学习器３８	招式学习器盒
0147	招式学习器３９	招式学习器盒
0148	招式学习器４０	招式学习器盒
0149	招式学习器４１	招式学习器盒
014A	招式学习器４２	招式学习器盒
014B	招式学习器４３	招式学习器盒
014C	招式学习器４４	招式学习器盒
014D	招式学习器４５	招式学习器盒
014E	招式学习器４６	招式学习器盒
014F	招式学习器４７	招式学习器盒
0150	招式学习器４８	招式学习器盒
0151	招式学习器４９	招式学习器盒
0152	招式学习器５０	招式学习器盒
0153	秘传学习器０１	招式学习器盒
0154	秘传学习器０２	招式学习器盒
0155	秘传学习器０３	招式学习器盒
0156	秘传学习器０４	招式学习器盒
0157	秘传学习器０５	招式学习器盒
0158	秘传学习器０６	招式学习器盒
0159	秘传学习器０７	招式学习器盒
015A	秘传学习器０８	招式学习器盒
015D	包裹	重要道具
015E	宝可梦之笛	重要道具
015F	秘密钥匙	重要道具
0160	兑换券	重要道具
0161	金假牙	重要道具
0162	秘密琥珀	重要道具
0163	钥匙卡	重要道具
0164	电梯钥匙	重要道具
0165	贝壳化石	重要道具
0166	甲壳化石	重要道具
0167	西尔佛检视镜	重要道具
0168	自行车	重要道具
0169	城镇地图	重要道具
016A	对战搜寻器	重要道具
016B	声音记录器	重要道具
016C	招式学习器盒	重要道具
016D	树果袋	重要道具
016E	教学电视	重要道具
016F	三岛通行船券	重要道具
0170	七彩通行船券	重要道具
0171	茶	重要道具
0172	神秘船票	重要道具
0173	极光船票	重要道具
0174	粉末收集瓶	重要道具
0175	红宝石	重要道具
0176	蓝宝石	重要道具"""

def parse_items(text):
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        out.append((parts[0].strip().upper(), parts[1].strip(), parts[2].strip()))
    return out

ITEMS = parse_items(ITEM_TABLE)

# ---------- 特性表（pokefirered 源码 + 中文名） ----------
ABILITY_NAMES = [
    "(无)",     "恶臭",     "降雨",     "加速",     "战斗盔甲",     "结实",     "湿气",     "柔软",     "沙隐",
    "静电",     "蓄电",     "储水",     "迟钝",     "无关天气",     "复眼",     "不眠",     "变色",     "免疫",
    "引火",     "鳞粉",     "我行我素",     "吸盘",     "威吓",     "踩影",     "粗糙皮肤",     "神奇守护",     "飘浮",
    "孢子",     "同步",     "恒净之躯",     "自然回复",     "避雷针",     "天恩",     "悠游自如",     "叶绿素",     "发光",
    "复制",     "大力士",     "毒刺",     "精神力",     "熔岩铠甲",     "水幕",     "磁力",     "隔音",     "雨盘",
    "扬沙",     "压迫感",     "厚脂肪",     "早起",     "火焰之躯",     "逃跑",     "锐利目光",     "怪力钳",     "捡拾",
    "懒惰",     "活力",     "迷人之躯",     "正电",     "负电",     "阴晴不定",     "黏着",     "蜕皮",     "毅力",
    "神奇鳞片",     "污泥浆",     "茂盛",     "猛火",     "激流",     "虫之预感",     "坚硬脑袋",     "日照",     "沙穴",
    "干劲",     "白色烟雾",     "瑜伽之力",     "硬壳盔甲",     "杂音",     "气闸", 
]

# 种族 ID（游戏内部编号）-> 特性1 / 特性2
SPECIES_ABILITY = """
0 0 0
1 65 0
2 65 0
3 65 0
4 66 0
5 66 0
6 66 0
7 67 0
8 67 0
9 67 0
10 19 0
11 61 0
12 14 0
13 19 0
14 61 0
15 68 0
16 51 0
17 51 0
18 51 0
19 50 62
20 50 62
21 51 0
22 51 0
23 22 61
24 22 61
25 9 0
26 9 0
27 8 0
28 8 0
29 38 0
30 38 0
31 38 0
32 38 0
33 38 0
34 38 0
35 56 0
36 56 0
37 18 0
38 18 0
39 56 0
40 56 0
41 39 0
42 39 0
43 34 0
44 34 0
45 34 0
46 27 0
47 27 0
48 14 0
49 19 0
50 8 71
51 8 71
52 53 0
53 7 0
54 6 13
55 6 13
56 72 0
57 72 0
58 22 18
59 22 18
60 11 6
61 11 6
62 11 6
63 28 39
64 28 39
65 28 39
66 62 0
67 62 0
68 62 0
69 34 0
70 34 0
71 34 0
72 29 64
73 29 64
74 69 5
75 69 5
76 69 5
77 50 18
78 50 18
79 12 20
80 12 20
81 42 5
82 42 5
83 51 39
84 50 48
85 50 48
86 47 0
87 47 0
88 1 60
89 1 60
90 75 0
91 75 0
92 26 0
93 26 0
94 26 0
95 69 5
96 15 0
97 15 0
98 52 75
99 52 75
100 43 9
101 43 9
102 34 0
103 34 0
104 69 31
105 69 31
106 7 0
107 51 0
108 20 12
109 26 0
110 26 0
111 31 69
112 31 69
113 30 32
114 34 0
115 48 0
116 33 0
117 38 0
118 33 41
119 33 41
120 35 30
121 35 30
122 43 0
123 68 0
124 12 0
125 9 0
126 49 0
127 52 0
128 22 0
129 33 0
130 22 0
131 11 75
132 7 0
133 50 0
134 11 0
135 10 0
136 18 0
137 36 0
138 33 75
139 33 75
140 33 4
141 33 4
142 69 46
143 17 47
144 46 0
145 46 0
146 46 0
147 61 0
148 61 0
149 39 0
150 46 0
151 28 0
152 65 0
153 65 0
154 65 0
155 66 0
156 66 0
157 66 0
158 67 0
159 67 0
160 67 0
161 50 51
162 50 51
163 15 51
164 15 51
165 68 48
166 68 48
167 68 15
168 68 15
169 39 0
170 10 35
171 10 35
172 9 0
173 56 0
174 56 0
175 55 32
176 55 32
177 28 48
178 28 48
179 9 0
180 9 0
181 9 0
182 34 0
183 47 37
184 47 37
185 5 69
186 11 6
187 34 0
188 34 0
189 34 0
190 50 53
191 34 0
192 34 0
193 3 14
194 6 11
195 6 11
196 28 0
197 28 0
198 15 0
199 12 20
200 26 0
201 26 0
202 23 0
203 39 48
204 5 0
205 5 0
206 32 50
207 52 8
208 69 5
209 22 50
210 22 22
211 38 33
212 68 0
213 5 0
214 68 62
215 39 51
216 53 0
217 62 0
218 40 49
219 40 49
220 12 0
221 12 0
222 55 30
223 55 0
224 21 0
225 72 55
226 33 11
227 51 5
228 48 18
229 48 18
230 33 0
231 53 0
232 5 0
233 36 0
234 22 0
235 20 0
236 62 0
237 22 0
238 12 0
239 9 0
240 49 0
241 47 0
242 30 32
243 46 0
244 46 0
245 46 0
246 62 0
247 61 0
248 45 0
249 46 0
250 46 0
251 30 0
252 0 0
253 0 0
254 0 0
255 0 0
256 0 0
257 0 0
258 0 0
259 0 0
260 0 0
261 0 0
262 0 0
263 0 0
264 0 0
265 0 0
266 0 0
267 0 0
268 0 0
269 0 0
270 0 0
271 0 0
272 0 0
273 0 0
274 0 0
275 0 0
276 0 0
277 65 0
278 65 0
279 65 0
280 66 0
281 66 0
282 66 0
283 67 0
284 67 0
285 67 0
286 50 0
287 22 0
288 53 0
289 53 0
290 19 0
291 61 0
292 68 0
293 61 0
294 19 0
295 33 44
296 33 44
297 33 44
298 34 48
299 34 48
300 34 48
301 14 0
302 3 0
303 25 0
304 62 0
305 62 0
306 27 0
307 27 0
308 20 0
309 51 0
310 51 0
311 33 0
312 22 0
313 41 12
314 41 12
315 56 0
316 56 0
317 16 0
318 26 0
319 26 0
320 5 42
321 73 0
322 51 0
323 12 0
324 12 0
325 33 0
326 52 75
327 52 75
328 33 0
329 63 0
330 24 0
331 24 0
332 52 71
333 26 26
334 26 26
335 47 62
336 47 62
337 9 31
338 9 31
339 12 0
340 40 0
341 47 0
342 47 0
343 47 0
344 8 0
345 8 0
346 39 0
347 39 0
348 26 0
349 26 0
350 47 37
351 47 20
352 47 20
353 57 0
354 58 0
355 52 22
356 74 0
357 74 0
358 30 0
359 30 0
360 23 0
361 26 0
362 46 0
363 30 38
364 54 0
365 72 0
366 54 0
367 64 60
368 64 60
369 34 0
370 43 0
371 43 0
372 43 0
373 75 0
374 33 0
375 33 0
376 46 0
377 15 0
378 15 0
379 61 0
380 17 0
381 33 69
382 5 69
383 5 69
384 5 69
385 59 0
386 35 68
387 12 0
388 21 0
389 21 0
390 4 0
391 4 0
392 28 36
393 28 36
394 28 36
395 69 0
396 69 0
397 22 0
398 29 0
399 29 0
400 29 0
401 29 0
402 29 0
403 29 0
404 2 0
405 70 0
406 77 0
407 26 0
408 26 0
409 32 0
410 46 0
411 26 0
"""

def _parse_pairs(text, n):
    out = {}
    for line in text.splitlines():
        p = line.split()
        if len(p) != n:
            continue
        out[int(p[0])] = tuple(int(x) for x in p[1:])
    return out

SPEC_ABIL = _parse_pairs(SPECIES_ABILITY, 3)

# ---------- 精灵名表（按游戏内部种族号，来自 DEX.html） ----------
SPECIES_INTERNAL = """
1 妙蛙种子
2 妙蛙草
3 妙蛙花
4 小火龙
5 火恐龙
6 喷火龙
7 杰尼龟
8 卡咪龟
9 水箭龟
10 绿毛虫
11 铁甲蛹
12 巴大蝶
13 独角虫
14 铁壳蛹
15 大针蜂
16 波波
17 比比鸟
18 大比鸟
19 小拉达
20 拉达
21 烈雀
22 大嘴雀
23 阿柏蛇
24 阿柏怪
25 皮卡丘
26 雷丘
27 穿山鼠
28 穿山王
29 尼多兰
30 尼多娜
31 尼多后
32 尼多朗
33 尼多力诺
34 尼多王
35 皮皮
36 皮可西
37 六尾
38 九尾
39 胖丁
40 胖可丁
41 超音蝠
42 大嘴蝠
43 走路草
44 臭臭花
45 霸王花
46 派拉斯
47 派拉斯特
48 毛球
49 摩鲁蛾
50 地鼠
51 三地鼠
52 喵喵
53 猫老大
54 可达鸭
55 哥达鸭
56 猴怪
57 火暴猴
58 卡蒂狗
59 风速狗
60 蚊香蝌蚪
61 蚊香君
62 蚊香泳士
63 凯西
64 勇基拉
65 胡地
66 腕力
67 豪力
68 怪力
69 喇叭芽
70 口呆花
71 大食花
72 玛瑙水母
73 毒刺水母
74 小拳石
75 隆隆石
76 隆隆岩
77 小火马
78 烈焰马
79 呆呆兽
80 呆壳兽
81 小磁怪
82 三合一磁怪
83 大葱鸭
84 嘟嘟
85 嘟嘟利
86 小海狮
87 白海狮
88 臭泥
89 臭臭泥
90 大舌贝
91 刺甲贝
92 鬼斯
93 鬼斯通
94 耿鬼
95 大岩蛇
96 催眠貘
97 引梦貘人
98 大钳蟹
99 巨钳蟹
100 霹雳电球
101 顽皮雷弹
102 蛋蛋
103 椰蛋树
104 卡拉卡拉
105 嘎啦嘎啦
106 飞腿郎
107 快拳郎
108 大舌头
109 瓦斯弹
110 双弹瓦斯
111 独角犀牛
112 钻角犀兽
113 吉利蛋
114 蔓藤怪
115 袋兽
116 墨海马
117 海刺龙
118 角金鱼
119 金鱼王
120 海星星
121 宝石海星
122 魔墙人偶
123 飞天螳螂
124 迷唇姐
125 电击兽
126 鸭嘴火兽
127 凯罗斯
128 肯泰罗
129 鲤鱼王
130 暴鲤龙
131 拉普拉斯
132 百变怪
133 伊布
134 水伊布
135 雷伊布
136 火伊布
137 多边兽
138 菊石兽
139 多刺菊石兽
140 化石盔
141 镰刀盔
142 化石翼龙
143 卡比兽
144 急冻鸟
145 闪电鸟
146 火焰鸟
147 迷你龙
148 哈克龙
149 快龙
150 超梦
151 梦幻
152 菊草叶
153 月桂叶
154 大竺葵
155 火球鼠
156 火岩鼠
157 火暴兽
158 小锯鳄
159 蓝鳄
160 大力鳄
161 尾立
162 大尾立
163 咕咕
164 猫头夜鹰
165 芭瓢虫
166 安瓢虫
167 圆丝蛛
168 阿利多斯
169 叉字蝠
170 灯笼鱼
171 电灯怪
172 皮丘
173 皮宝宝
174 宝宝丁
175 波克比
176 波克基古
177 天然雀
178 天然鸟
179 咩利羊
180 茸茸羊
181 电龙
182 美丽花
183 玛力露
184 玛力露丽
185 树才怪
186 蚊香蛙皇
187 毽子草
188 毽子花
189 毽子棉
190 长尾怪手
191 向日种子
192 向日花怪
193 蜻蜻蜓
194 乌波
195 沼王
196 太阳伊布
197 月亮伊布
198 黑暗鸦
199 呆呆王
200 梦妖
201 未知图腾（A）
202 果然翁
203 麒麟奇
204 榛果球
205 佛烈托斯
206 土龙弟弟
207 天蝎
208 大钢蛇
209 布鲁
210 布鲁皇
211 千针鱼
212 巨钳螳螂
213 壶壶
214 赫拉克罗斯
215 狃拉
216 熊宝宝
217 圈圈熊
218 熔岩虫
219 熔岩蜗牛
220 小山猪
221 长毛猪
222 太阳珊瑚
223 铁炮鱼
224 章鱼桶
225 信使鸟
226 巨翅飞鱼
227 盔甲鸟
228 戴鲁比
229 黑鲁加
230 刺龙王
231 小小象
232 顿甲
233 多边兽２型
234 惊角鹿
235 图图犬
236 无畏小子
237 战舞郎
238 迷唇娃
239 电击怪
240 鸭嘴宝宝
241 大奶罐
242 幸福蛋
243 雷公
244 炎帝
245 水君
246 幼基拉斯
247 沙基拉斯
248 班基拉斯
249 洛奇亚
250 凤王
251 时拉比
277 木守宫
278 森林蜥蜴
279 蜥蜴王
280 火稚鸡
281 力壮鸡
282 火焰鸡
283 水跃鱼
284 沼跃鱼
285 巨沼怪
286 土狼犬
287 大狼犬
288 蛇纹熊
289 直冲熊
290 刺尾虫
291 甲壳茧
292 狩猎凤蝶
293 盾甲茧
294 毒粉蛾
295 莲叶童子
296 莲帽小童
297 乐天河童
298 橡实果
299 长鼻叶
300 狡猾天狗
301 土居忍士
302 铁面忍者
303 脱壳忍者
304 傲骨燕
305 大王燕
306 蘑蘑菇
307 斗笠菇
308 晃晃斑
309 长翅鸥
310 大嘴鸥
311 溜溜糖球
312 雨翅蛾
313 吼吼鲸
314 吼鲸王
315 向尾喵
316 优雅猫
317 变隐龙
318 天秤偶
319 念力土偶
320 朝北鼻
321 煤炭龟
322 勾魂眼
323 泥泥鳅
324 鲶鱼王
325 爱心鱼
326 龙虾小兵
327 铁螯龙虾
328 丑丑鱼
329 美纳斯
330 利牙鱼
331 巨牙鲨
332 大颚蚁
333 超音波幼虫
334 沙漠蜻蜓
335 幕下力士
336 铁掌力士
337 落雷兽
338 雷电兽
339 呆火驼
340 喷火驼
341 海豹球
342 海魔狮
343 帝牙海狮
344 刺球仙人掌
345 梦歌仙人掌
346 雪童子
347 冰鬼护
348 月石
349 太阳岩
350 露力丽
351 跳跳猪
352 噗噗猪
353 正电拍拍
354 负电拍拍
355 大嘴娃
356 玛沙那
357 恰雷姆
358 青绵鸟
359 七夕青鸟
360 小果然
361 夜巡灵
362 彷徨夜灵
363 毒蔷薇
364 懒人獭
365 过动猿
366 请假王
367 溶食兽
368 吞食兽
369 热带龙
370 咕妞妞
371 吼爆弹
372 爆音怪
373 珍珠贝
374 猎斑鱼
375 樱花鱼
376 阿勃梭鲁
377 怨影娃娃
378 诅咒娃娃
379 饭匙蛇
380 猫鼬斩
381 古空棘鱼
382 可可多拉
383 可多拉
384 波士可多拉
385 飘浮泡泡
386 电萤虫
387 甜甜萤
388 触手百合
389 摇篮百合
390 太古羽虫
391 太古盔甲
392 拉鲁拉丝
393 奇鲁莉安
394 沙奈朵
395 宝贝龙
396 甲壳龙
397 暴飞龙
398 铁哑铃
399 金属怪
400 巨金怪
401 雷吉洛克
402 雷吉艾斯
403 雷吉斯奇鲁
404 盖欧卡
405 固拉多
406 烈空坐
407 拉帝亚斯
408 拉帝欧斯
409 基拉祈
410 代欧奇希斯
411 风铃铃
413 未知图腾（B）
414 未知图腾（C）
415 未知图腾（D）
416 未知图腾（E）
417 未知图腾（F）
418 未知图腾（G）
419 未知图腾（H）
420 未知图腾（I）
421 未知图腾（J）
422 未知图腾（K）
423 未知图腾（L）
424 未知图腾（M）
425 未知图腾（N）
426 未知图腾（O）
427 未知图腾（P）
428 未知图腾（Q）
429 未知图腾（R）
430 未知图腾（S）
431 未知图腾（T）
432 未知图腾（U）
433 未知图腾（V）
434 未知图腾（W）
435 未知图腾（X）
436 未知图腾（Y）
437 未知图腾（Z）
438 未知图腾（!）
439 未知图腾（?）
"""

def _parse_names(text):
    out = {}
    for line in text.splitlines():
        p = line.split(None, 1)
        if len(p) == 2 and p[0].isdigit():
            out[int(p[0])] = p[1].strip()
    return out

# ---------- 成长曲线（pokefirered species_info.h） ----------
SPECIES_GROWTH = """
1 3
2 3
3 3
4 3
5 3
6 3
7 3
8 3
9 3
10 0
11 0
12 0
13 0
14 0
15 0
16 3
17 3
18 3
19 0
20 0
21 0
22 0
23 0
24 0
25 0
26 0
27 0
28 0
29 3
30 3
31 3
32 3
33 3
34 3
35 4
36 4
37 0
38 0
39 4
40 4
41 0
42 0
43 3
44 3
45 3
46 0
47 0
48 0
49 0
50 0
51 0
52 0
53 0
54 0
55 0
56 0
57 0
58 5
59 5
60 3
61 3
62 3
63 3
64 3
65 3
66 3
67 3
68 3
69 3
70 3
71 3
72 5
73 5
74 3
75 3
76 3
77 0
78 0
79 0
80 0
81 0
82 0
83 0
84 0
85 0
86 0
87 0
88 0
89 0
90 5
91 5
92 3
93 3
94 3
95 0
96 0
97 0
98 0
99 0
100 0
101 0
102 5
103 5
104 0
105 0
106 0
107 0
108 0
109 0
110 0
111 5
112 5
113 4
114 0
115 0
116 0
117 0
118 0
119 0
120 5
121 5
122 0
123 0
124 0
125 0
126 0
127 5
128 5
129 5
130 5
131 5
132 0
133 0
134 0
135 0
136 0
137 0
138 0
139 0
140 0
141 0
142 5
143 5
144 5
145 5
146 5
147 5
148 5
149 5
150 5
151 3
152 3
153 3
154 3
155 3
156 3
157 3
158 3
159 3
160 3
161 0
162 0
163 0
164 0
165 4
166 4
167 4
168 4
169 0
170 5
171 5
172 0
173 4
174 4
175 4
176 4
177 0
178 0
179 3
180 3
181 3
182 3
183 4
184 4
185 0
186 3
187 3
188 3
189 3
190 4
191 3
192 3
193 0
194 0
195 0
196 0
197 0
198 3
199 0
200 4
201 0
202 0
203 0
204 0
205 0
206 0
207 3
208 0
209 4
210 4
211 0
212 0
213 3
214 5
215 3
216 0
217 0
218 0
219 0
220 5
221 5
222 4
223 0
224 0
225 4
226 5
227 5
228 5
229 5
230 0
231 0
232 0
233 0
234 5
235 4
236 0
237 0
238 0
239 0
240 0
241 5
242 4
243 5
244 5
245 5
246 5
247 5
248 5
249 5
250 5
251 3
277 3
278 3
279 3
280 3
281 3
282 3
283 3
284 3
285 3
286 0
287 0
288 0
289 0
290 0
291 0
292 0
293 0
294 0
295 3
296 3
297 3
298 3
299 3
300 3
301 1
302 1
303 1
304 3
305 3
306 2
307 2
308 4
309 0
310 0
311 0
312 0
313 2
314 2
315 4
316 4
317 3
318 0
319 0
320 0
321 0
322 3
323 0
324 0
325 4
326 2
327 2
328 1
329 1
330 5
331 5
332 3
333 3
334 3
335 2
336 2
337 5
338 5
339 0
340 0
341 3
342 3
343 3
344 3
345 3
346 0
347 0
348 4
349 4
350 4
351 4
352 4
353 0
354 0
355 4
356 0
357 0
358 1
359 1
360 0
361 4
362 4
363 3
364 5
365 5
366 5
367 2
368 2
369 5
370 3
371 3
372 3
373 1
374 1
375 1
376 3
377 4
378 4
379 2
380 1
381 5
382 5
383 5
384 5
385 0
386 1
387 2
388 1
389 1
390 1
391 1
392 5
393 5
394 5
395 5
396 5
397 5
398 5
399 5
400 5
401 5
402 5
403 5
404 5
405 5
406 5
407 5
408 5
409 5
410 5
411 4
"""

GROWTH_RATE = {int(l.split()[0]): int(l.split()[1])
               for l in SPECIES_GROWTH.splitlines() if len(l.split()) == 2}

# ---------- 性别比例（0=只公 254=只母 255=无性别，其余=母性阈值） ----------
SPECIES_GENDER = """
1 32
2 32
3 32
4 32
5 32
6 32
7 32
8 32
9 32
10 128
11 128
12 128
13 128
14 128
15 128
16 128
17 128
18 128
19 128
20 128
21 128
22 128
23 128
24 128
25 128
26 128
27 128
28 128
29 254
30 254
31 254
32 0
33 0
34 0
35 191
36 191
37 191
38 191
39 191
40 191
41 128
42 128
43 128
44 128
45 128
46 128
47 128
48 128
49 128
50 128
51 128
52 128
53 128
54 128
55 128
56 128
57 128
58 64
59 64
60 128
61 128
62 128
63 64
64 64
65 64
66 64
67 64
68 64
69 128
70 128
71 128
72 128
73 128
74 128
75 128
76 128
77 128
78 128
79 128
80 128
81 255
82 255
83 128
84 128
85 128
86 128
87 128
88 128
89 128
90 128
91 128
92 128
93 128
94 128
95 128
96 128
97 128
98 128
99 128
100 255
101 255
102 128
103 128
104 128
105 128
106 0
107 0
108 128
109 128
110 128
111 128
112 128
113 254
114 128
115 254
116 128
117 128
118 128
119 128
120 255
121 255
122 128
123 128
124 254
125 64
126 64
127 128
128 0
129 128
130 128
131 128
132 255
133 32
134 32
135 32
136 32
137 255
138 32
139 32
140 32
141 32
142 32
143 32
144 255
145 255
146 255
147 128
148 128
149 128
150 255
151 255
152 32
153 32
154 32
155 32
156 32
157 32
158 32
159 32
160 32
161 128
162 128
163 128
164 128
165 128
166 128
167 128
168 128
169 128
170 128
171 128
172 128
173 191
174 191
175 32
176 32
177 128
178 128
179 128
180 128
181 128
182 128
183 128
184 128
185 128
186 128
187 128
188 128
189 128
190 128
191 128
192 128
193 128
194 128
195 128
196 32
197 32
198 128
199 128
200 128
201 255
202 128
203 128
204 128
205 128
206 128
207 128
208 128
209 191
210 191
211 128
212 128
213 128
214 128
215 128
216 128
217 128
218 128
219 128
220 128
221 128
222 191
223 128
224 128
225 128
226 128
227 128
228 128
229 128
230 128
231 128
232 128
233 255
234 128
235 128
236 0
237 0
238 254
239 64
240 64
241 254
242 254
243 255
244 255
245 255
246 128
247 128
248 128
249 255
250 255
251 255
277 32
278 32
279 32
280 32
281 32
282 32
283 32
284 32
285 32
286 128
287 128
288 128
289 128
290 128
291 128
292 128
293 128
294 128
295 128
296 128
297 128
298 128
299 128
300 128
301 128
302 128
303 255
304 128
305 128
306 128
307 128
308 128
309 128
310 128
311 128
312 128
313 128
314 128
315 191
316 191
317 128
318 255
319 255
320 128
321 128
322 128
323 128
324 128
325 191
326 128
327 128
328 128
329 128
330 128
331 128
332 128
333 128
334 128
335 64
336 64
337 128
338 128
339 128
340 128
341 128
342 128
343 128
344 128
345 128
346 128
347 128
348 255
349 255
350 191
351 128
352 128
353 128
354 128
355 128
356 128
357 128
358 128
359 128
360 128
361 128
362 128
363 128
364 128
365 128
366 128
367 128
368 128
369 128
370 128
371 128
372 128
373 128
374 128
375 128
376 128
377 128
378 128
379 128
380 128
381 32
382 128
383 128
384 128
385 128
386 0
387 254
388 32
389 32
390 32
391 32
392 128
393 128
394 128
395 128
396 128
397 128
398 255
399 255
400 255
401 255
402 255
403 255
404 255
405 255
406 255
407 254
408 0
409 255
410 255
411 128
"""

GENDER_RATE = {int(l.split()[0]): int(l.split()[1])
               for l in SPECIES_GENDER.splitlines() if len(l.split()) == 2}

# ---------- 相遇地点（PKHeX text_rsefrlg_00000_zh-Hans） ----------
LOCATION_TABLE = """
0	未白镇
1	古玫镇
2	武斗镇
3	釜炎镇
4	秋叶镇
5	绿茵镇
6	暮水镇
7	橙华市
8	凯那市
9	紫堇市
10	卡那兹市
11	茵郁市
12	水静市
13	绿岭市
14	琉璃市
15	彩悠市
16	101号道路
17	102号道路
18	103号道路
19	104号道路
20	105号水路
21	106号水路
22	107号水路
23	108号水路
24	109号水路
25	110号道路
26	111号道路
27	112号道路
28	113号道路
29	114号道路
30	115号道路
31	116号道路
32	117号道路
33	118号道路
34	119号道路
35	120号道路
36	121号道路
37	122号水路
38	123号道路
39	124号水路
40	125号水路
41	126号水路
42	127号水路
43	128号水路
44	129号水路
45	130号水路
46	131号水路
47	132号水路
48	133号水路
49	134号水路
50	水下 (124号水路)
51	水下 (126号水路)
52	水下 (127号水路)
53	水下 (128号水路)
54	水下 (琉璃市)
55	石之洞窟
56	烟囱山
57	狩猎地带 (红蓝绿宝石)
58	对战塔 (红蓝宝石) / 对战开拓区 (绿宝石)
59	橙华森林
60	卡绿隧道
61	弃船
62	新紫堇
63	流星瀑布
64	流星瀑布 (未使用)
65	送神山
66	秘密指挥部
67	浅滩洞穴
68	海底洞窟
69	水下 (海底洞窟)
70	冠军之路 (红蓝绿宝石)
71	幻之岛
72	觉醒神殿
73	南方孤岛
74	烈焰小径
75	烈焰小径 (未使用)
76	凹凸山道
77	凹凸山道 (未使用)
78	布告石室
79	水下 (134号水路)
80	天旱石窟
81	小岛洞穴
82	沙漠遗迹
83	古代坟墓
84	货车内
85	天空之柱
86	秘密基地
87	码头
88	真新镇
89	常青市
90	深灰市
91	华蓝市
92	紫苑镇
93	枯叶市
94	玉虹市
95	浅红市
96	红莲岛
97	石英高原
98	金黄市
99	4号道路 (宝可梦中心)
100	10号道路 (宝可梦中心)
101	1号道路
102	2号道路
103	3号道路
104	4号道路
105	5号道路
106	6号道路
107	7号道路
108	8号道路
109	9号道路
110	10号道路
111	11号道路
112	12号道路
113	13号道路
114	14号道路
115	15号道路
116	16号道路
117	17号道路
118	18号道路
119	19号水路
120	20号水路
121	21号水路
122	22号道路
123	23号道路
124	24号道路
125	25号道路
126	常青森林
127	月见山
128	圣特安努号
129	地下通道 (5-6号道路)
130	地下通道 (7-8号道路)
131	地鼠洞穴
132	冠军之路 (关都)
133	火箭队基地
134	西尔佛公司
135	宝可梦屋
136	狩猎地带 (关都)
137	宝可梦联盟
138	岩山隧道
139	双子岛
140	宝可梦塔
141	华蓝洞窟
142	无人发电站
143	第1岛
144	第2岛
145	第3岛
146	第4岛
147	第5岛
148	第7岛
149	第6岛
150	热气之路
151	宝物海滩
152	边缘海岬
153	索桥
154	第3岛码头
155	6号七之岛
156	7号七之岛
157	8号七之岛
158	9号七之岛
159	豪华度假区
160	水之迷宫
161	第５岛空地
162	回忆之塔
163	外岛
164	绿之步道
165	水之步道
166	遗迹山谷
167	训练家之塔 (外围)
168	溪谷入口
169	七宝溪谷
170	阿斯卡纳遗迹
171	22号七之岛
172	23号七之岛
173	24号七之岛
174	肚脐岩 (火红叶绿)
175	灯火山
176	果实森林
177	冻瀑洞窟
178	火箭队仓库
179	训练家之塔
180	点之穴
181	不归之穴
182	标志之林
183	变幻洞窟 (火红叶绿)
184	阿斯卡纳石室
185	第3岛隧道
186	阿斯卡纳的钥匙
187	诞生之岛 (火红叶绿)
188	伊莱斯石室
189	那藏石室
190	由格石室
191	阿利波卡石室
192	科斗石室
193	阿努泽石室
194	澳利弗石室
195	灯火温泉
196	玉虹百货公司 (火红叶绿) / 特殊区域 (绿宝石)
197	海洋队基地
198	熔岩队基地
199	幻影之塔
200	诞生之岛 (绿宝石)
201	边境的小岛
202	工匠之穴
203	海之窟
204	水下 (海之窟)
205	陆之窟
206	水下 (105号水路)
207	水下 (125号水路)
208	水下 (129号水路)
209	沙漠的地下道
210	变幻洞窟 (绿宝石)
211	肚脐岩 (绿宝石)
212	训练家之丘
213	
214	
215	
216	
217	
218	
219	
220	
221	
222	
223	
224	
225	
226	
227	
228	
229	
230	
231	
232	
233	
234	
235	
236	
237	
238	
239	
240	
241	
242	
243	
244	
245	
246	
247	
248	
249	
250	
251	
252	
253	(礼物蛋)
254	(游戏内交换)
255	(命运的相遇)
"""

LOC_NAMES = {}
for _line in LOCATION_TABLE.splitlines():
    _p = _line.split("\t", 1)
    if len(_p) == 2 and _p[0].isdigit():
        LOC_NAMES[int(_p[0])] = _p[1].strip()

# ---------- 名字表（日文 / 英文，来自 DEX.html） ----------
JP_NAME_TABLE = """
1	フシギダネ
2	フシギソウ
3	フシギバナ
4	ヒトカゲ
5	リザード
6	リザードン
7	ゼニガメ
8	カメール
9	カメックス
10	キャタピー
11	トランセル
12	バタフリー
13	ビードル
14	コクーン
15	スピアー
16	ポッポ
17	ピジョン
18	ピジョット
19	コラッタ
20	ラッタ
21	オニスズメ
22	オニドリル
23	アーボ
24	アーボック
25	ピカチュウ
26	ライチュウ
27	サンド
28	サンドパン
29	ニドラン♀
30	ニドリーナ
31	ニドクイン
32	ニドラン♂
33	ニドリーノ
34	ニドキング
35	ピッピ
36	ピクシー
37	ロコン
38	キュウコン
39	プリン
40	プクリン
41	ズバット
42	ゴルバット
43	ナゾノクサ
44	クサイハナ
45	ラフレシア
46	パラス
47	パラセクト
48	コンパン
49	モルフォン
50	ディグダ
51	ダグトリオ
52	ニャース
53	ペルシアン
54	コダック
55	ゴルダック
56	マンキー
57	オコリザル
58	ガーディ
59	ウインディ
60	ニョロモ
61	ニョロゾ
62	ニョロボン
63	ケーシィ
64	ユンゲラー
65	フーディン
66	ワンリキー
67	ゴーリキー
68	カイリキー
69	マダツボミ
70	ウツドン
71	ウツボット
72	メノクラゲ
73	ドククラゲ
74	イシツブテ
75	ゴローン
76	ゴローニャ
77	ポニータ
78	ギャロップ
79	ヤドン
80	ヤドラン
81	コイル
82	レアコイル
83	カモネギ
84	ドードー
85	ドードリオ
86	パウワウ
87	ジュゴン
88	ベトベター
89	ベトベトン
90	シェルダー
91	パルシェン
92	ゴース
93	ゴースト
94	ゲンガー
95	イワーク
96	スリープ
97	スリーパー
98	クラブ
99	キングラー
100	ビリリダマ
101	マルマイン
102	タマタマ
103	ナッシー
104	カラカラ
105	ガラガラ
106	サワムラー
107	エビワラー
108	ベロリンガ
109	ドガース
110	マタドガス
111	サイホーン
112	サイドン
113	ラッキー
114	モンジャラ
115	ガルーラ
116	タッツー
117	シードラ
118	トサキント
119	アズマオウ
120	ヒトデマン
121	スターミー
122	バリヤード
123	ストライク
124	ルージュラ
125	エレブー
126	ブーバー
127	カイロス
128	ケンタロス
129	コイキング
130	ギャラドス
131	ラプラス
132	メタモン
133	イーブイ
134	シャワーズ
135	サンダース
136	ブースター
137	ポリゴン
138	オムナイト
139	オムスター
140	カブト
141	カブトプス
142	プテラ
143	カビゴン
144	フリーザー
145	サンダー
146	ファイヤー
147	ミニリュウ
148	ハクリュー
149	カイリュー
150	ミュウツー
151	ミュウ
152	チコリータ
153	ベイリーフ
154	メガニウム
155	ヒノアラシ
156	マグマラシ
157	バクフーン
158	ワニノコ
159	アリゲイツ
160	オーダイル
161	オタチ
162	オオタチ
163	ホーホー
164	ヨルノズク
165	レディバ
166	レディアン
167	イトマル
168	アリアドス
169	クロバット
170	チョンチー
171	ランターン
172	ピチュー
173	ピィ
174	ププリン
175	トゲピー
176	トゲチック
177	ネイティ
178	ネイティオ
179	メリープ
180	モココ
181	デンリュウ
182	キレイハナ
183	マリル
184	マリルリ
185	ウソッキー
186	ニョロトノ
187	ハネッコ
188	ポポッコ
189	ワタッコ
190	エイパム
191	ヒマナッツ
192	キマワリ
193	ヤンヤンマ
194	ウパー
195	ヌオー
196	エーフィ
197	ブラッキー
198	ヤミカラス
199	ヤドキング
200	ムウマ
201	アンノーン（Ａ）
202	ソーナンス
203	キリンリキ
204	クヌギダマ
205	フォレトス
206	ノコッチ
207	グライガー
208	ハガネール
209	ブルー
210	グランブル
211	ハリーセン
212	ハッサム
213	ツボツボ
214	ヘラクロス
215	ニューラ
216	ヒメグマ
217	リングマ
218	マグマッグ
219	マグカルゴ
220	ウリムー
221	イノムー
222	サニーゴ
223	テッポウオ
224	オクタン
225	デリバード
226	マンタイン
227	エアームド
228	デルビル
229	ヘルガー
230	キングドラ
231	ゴマゾウ
232	ドンファン
233	ポリゴン２
234	オドシシ
235	ドーブル
236	バルキー
237	カポエラー
238	ムチュール
239	エレキッド
240	ブビィ
241	ミルタンク
242	ハピナス
243	ライコウ
244	エンテイ
245	スイクン
246	ヨーギラス
247	サナギラス
248	バンギラス
249	ルギア
250	ホウオウ
251	セレビィ
277	キモリ
278	ジュプトル
279	ジュカイン
280	アチャモ
281	ワカシャモ
282	バシャーモ
283	ミズゴロウ
284	ヌマクロー
285	ラグラージ
286	ポチエナ
287	グラエナ
288	ジグザグマ
289	マッスグマ
290	ケムッソ
291	カラサリス
292	アゲハント
293	マユルド
294	ドクケイル
295	ハスボー
296	ハスブレロ
297	ルンパッパ
298	タネボー
299	コノハナ
300	ダーテング
301	ツチニン
302	テッカニン
303	ヌケニン
304	スバメ
305	オオスバメ
306	キノココ
307	キノガッサ
308	パッチール
309	キャモメ
310	ペリッパー
311	アメタマ
312	アメモース
313	ホエルコ
314	ホエルオー
315	エネコ
316	エネコロロ
317	カクレオン
318	ヤジロン
319	ネンドール
320	ノズパス
321	コータス
322	ヤミラミ
323	ドジョッチ
324	ナマズン
325	ラブカス
326	ヘイガニ
327	シザリガー
328	ヒンバス
329	ミロカロス
330	キバニア
331	サメハダー
332	ナックラー
333	ビブラーバ
334	フライゴン
335	マクノシタ
336	ハリテヤマ
337	ラクライ
338	ライボルト
339	ドンメル
340	バクーダ
341	タマザラシ
342	トドグラー
343	トドゼルガ
344	サボネア
345	ノクタス
346	ユキワラシ
347	オニゴーリ
348	ルナトーン
349	ソルロック
350	ルリリ
351	バネブー
352	ブーピッグ
353	プラスル
354	マイナン
355	クチート
356	アサナン
357	チャーレム
358	チルット
359	チルタリス
360	ソーナノ
361	ヨマワル
362	サマヨール
363	ロゼリア
364	ナマケロ
365	ヤルキモノ
366	ケッキング
367	ゴクリン
368	マルノーム
369	トロピウス
370	ゴニョニョ
371	ドゴーム
372	バクオング
373	パールル
374	ハンテール
375	サクラビス
376	アブソル
377	カゲボウズ
378	ジュペッタ
379	ハブネーク
380	ザングース
381	ジーランス
382	ココドラ
383	コドラ
384	ボスゴドラ
385	ポワルン
386	バルビート
387	イルミーゼ
388	リリーラ
389	ユレイドル
390	アノプス
391	アーマルド
392	ラルトス
393	キルリア
394	サーナイト
395	タツベイ
396	コモルー
397	ボーマンダ
398	ダンバル
399	メタング
400	メタグロス
401	レジロック
402	レジアイス
403	レジスチル
404	カイオーガ
405	グラードン
406	レックウザ
407	ラティアス
408	ラティオス
409	ジラーチ
410	デオキシス
411	チリーン
413	アンノーン（Ｂ）
414	アンノーン（Ｃ）
415	アンノーン（Ｄ）
416	アンノーン（Ｅ）
417	アンノーン（Ｆ）
418	アンノーン（Ｇ）
419	アンノーン（Ｈ）
420	アンノーン（Ｉ）
421	アンノーン（Ｊ）
422	アンノーン（Ｋ）
423	アンノーン（Ｌ）
424	アンノーン（Ｍ）
425	アンノーン（Ｎ）
426	アンノーン（Ｏ）
427	アンノーン（Ｐ）
428	アンノーン（Ｑ）
429	アンノーン（Ｒ）
430	アンノーン（Ｓ）
431	アンノーン（Ｔ）
432	アンノーン（Ｕ）
433	アンノーン（Ｖ）
434	アンノーン（Ｗ）
435	アンノーン（Ｘ）
436	アンノーン（Ｙ）
437	アンノーン（Ｚ）
438	アンノーン（！）
439	アンノーン（？）
"""

EN_NAME_TABLE = """
1	Bulbasaur
2	Ivysaur
3	Venusaur
4	Charmander
5	Charmeleon
6	Charizard
7	Squirtle
8	Wartortle
9	Blastoise
10	Caterpie
11	Metapod
12	Butterfree
13	Weedle
14	Kakuna
15	Beedrill
16	Pidgey
17	Pidgeotto
18	Pidgeot
19	Rattata
20	Raticate
21	Spearow
22	Fearow
23	Ekans
24	Arbok
25	Pikachu
26	Raichu
27	Sandshrew
28	Sandslash
29	Nidoran♀
30	Nidorina
31	Nidoqueen
32	Nidoran♂
33	Nidorino
34	Nidoking
35	Clefairy
36	Clefable
37	Vulpix
38	Ninetales
39	Jigglypuff
40	Wigglytuff
41	Zubat
42	Golbat
43	Oddish
44	Gloom
45	Vileplume
46	Paras
47	Parasect
48	Venonat
49	Venomoth
50	Diglett
51	Dugtrio
52	Meowth
53	Persian
54	Psyduck
55	Golduck
56	Mankey
57	Primeape
58	Growlithe
59	Arcanine
60	Poliwag
61	Poliwhirl
62	Poliwrath
63	Abra
64	Kadabra
65	Alakazam
66	Machop
67	Machoke
68	Machamp
69	Bellsprout
70	Weepinbell
71	Victreebel
72	Tentacool
73	Tentacruel
74	Geodude
75	Graveler
76	Golem
77	Ponyta
78	Rapidash
79	Slowpoke
80	Slowbro
81	Magnemite
82	Magneton
83	Farfetch’d
84	Doduo
85	Dodrio
86	Seel
87	Dewgong
88	Grimer
89	Muk
90	Shellder
91	Cloyster
92	Gastly
93	Haunter
94	Gengar
95	Onix
96	Drowzee
97	Hypno
98	Krabby
99	Kingler
100	Voltorb
101	Electrode
102	Exeggcute
103	Exeggutor
104	Cubone
105	Marowak
106	Hitmonlee
107	Hitmonchan
108	Lickitung
109	Koffing
110	Weezing
111	Rhyhorn
112	Rhydon
113	Chansey
114	Tangela
115	Kangaskhan
116	Horsea
117	Seadra
118	Goldeen
119	Seaking
120	Staryu
121	Starmie
122	Mr. Mime
123	Scyther
124	Jynx
125	Electabuzz
126	Magmar
127	Pinsir
128	Tauros
129	Magikarp
130	Gyarados
131	Lapras
132	Ditto
133	Eevee
134	Vaporeon
135	Jolteon
136	Flareon
137	Porygon
138	Omanyte
139	Omastar
140	Kabuto
141	Kabutops
142	Aerodactyl
143	Snorlax
144	Articuno
145	Zapdos
146	Moltres
147	Dratini
148	Dragonair
149	Dragonite
150	Mewtwo
151	Mew
152	Chikorita
153	Bayleef
154	Meganium
155	Cyndaquil
156	Quilava
157	Typhlosion
158	Totodile
159	Croconaw
160	Feraligatr
161	Sentret
162	Furret
163	Hoothoot
164	Noctowl
165	Ledyba
166	Ledian
167	Spinarak
168	Ariados
169	Crobat
170	Chinchou
171	Lanturn
172	Pichu
173	Cleffa
174	Igglybuff
175	Togepi
176	Togetic
177	Natu
178	Xatu
179	Mareep
180	Flaaffy
181	Ampharos
182	Bellossom
183	Marill
184	Azumarill
185	Sudowoodo
186	Politoed
187	Hoppip
188	Skiploom
189	Jumpluff
190	Aipom
191	Sunkern
192	Sunflora
193	Yanma
194	Wooper
195	Quagsire
196	Espeon
197	Umbreon
198	Murkrow
199	Slowking
200	Misdreavus
201	Unown(A)
202	Wobbuffet
203	Girafarig
204	Pineco
205	Forretress
206	Dunsparce
207	Gligar
208	Steelix
209	Snubbull
210	Granbull
211	Qwilfish
212	Scizor
213	Shuckle
214	Heracross
215	Sneasel
216	Teddiursa
217	Ursaring
218	Slugma
219	Magcargo
220	Swinub
221	Piloswine
222	Corsola
223	Remoraid
224	Octillery
225	Delibird
226	Mantine
227	Skarmory
228	Houndour
229	Houndoom
230	Kingdra
231	Phanpy
232	Donphan
233	Porygon2
234	Stantler
235	Smeargle
236	Tyrogue
237	Hitmontop
238	Smoochum
239	Elekid
240	Magby
241	Miltank
242	Blissey
243	Raikou
244	Entei
245	Suicune
246	Larvitar
247	Pupitar
248	Tyranitar
249	Lugia
250	Ho-Oh
251	Celebi
277	Treecko
278	Grovyle
279	Sceptile
280	Torchic
281	Combusken
282	Blaziken
283	Mudkip
284	Marshtomp
285	Swampert
286	Poochyena
287	Mightyena
288	Zigzagoon
289	Linoone
290	Wurmple
291	Silcoon
292	Beautifly
293	Cascoon
294	Dustox
295	Lotad
296	Lombre
297	Ludicolo
298	Seedot
299	Nuzleaf
300	Shiftry
301	Nincada
302	Ninjask
303	Shedinja
304	Taillow
305	Swellow
306	Shroomish
307	Breloom
308	Spinda
309	Wingull
310	Pelipper
311	Surskit
312	Masquerain
313	Wailmer
314	Wailord
315	Skitty
316	Delcatty
317	Kecleon
318	Baltoy
319	Claydol
320	Nosepass
321	Torkoal
322	Sableye
323	Barboach
324	Whiscash
325	Luvdisc
326	Corphish
327	Crawdaunt
328	Feebas
329	Milotic
330	Carvanha
331	Sharpedo
332	Trapinch
333	Vibrava
334	Flygon
335	Makuhita
336	Hariyama
337	Electrike
338	Manectric
339	Numel
340	Camerupt
341	Spheal
342	Sealeo
343	Walrein
344	Cacnea
345	Cacturne
346	Snorunt
347	Glalie
348	Lunatone
349	Solrock
350	Azurill
351	Spoink
352	Grumpig
353	Plusle
354	Minun
355	Mawile
356	Meditite
357	Medicham
358	Swablu
359	Altaria
360	Wynaut
361	Duskull
362	Dusclops
363	Roselia
364	Slakoth
365	Vigoroth
366	Slaking
367	Gulpin
368	Swalot
369	Tropius
370	Whismur
371	Loudred
372	Exploud
373	Clamperl
374	Huntail
375	Gorebyss
376	Absol
377	Shuppet
378	Banette
379	Seviper
380	Zangoose
381	Relicanth
382	Aron
383	Lairon
384	Aggron
385	Castform
386	Volbeat
387	Illumise
388	Lileep
389	Cradily
390	Anorith
391	Armaldo
392	Ralts
393	Kirlia
394	Gardevoir
395	Bagon
396	Shelgon
397	Salamence
398	Beldum
399	Metang
400	Metagross
401	Regirock
402	Regice
403	Registeel
404	Kyogre
405	Groudon
406	Rayquaza
407	Latias
408	Latios
409	Jirachi
410	Deoxys
411	Chimecho
413	Unown(B)
414	Unown(C)
415	Unown(D)
416	Unown(E)
417	Unown(F)
418	Unown(G)
419	Unown(H)
420	Unown(I)
421	Unown(J)
422	Unown(K)
423	Unown(L)
424	Unown(M)
425	Unown(N)
426	Unown(O)
427	Unown(P)
428	Unown(Q)
429	Unown(R)
430	Unown(S)
431	Unown(T)
432	Unown(U)
433	Unown(V)
434	Unown(W)
435	Unown(X)
436	Unown(Y)
437	Unown(Z)
438	Unown(!)
439	Unown(?)
"""

def _parse_tab_names(text):
    out = {}
    for line in text.splitlines():
        p = line.split("\t", 1)
        if len(p) == 2 and p[0].isdigit():
            out[int(p[0])] = p[1]
    return out

# ---------- 其他语言名字表（PKHeX text_Species_*） ----------
FR_NAME_TABLE = """
1	Bulbizarre
2	Herbizarre
3	Florizarre
4	Salamèche
5	Reptincel
6	Dracaufeu
7	Carapuce
8	Carabaffe
9	Tortank
10	Chenipan
11	Chrysacier
12	Papilusion
13	Aspicot
14	Coconfort
15	Dardargnan
16	Roucool
17	Roucoups
18	Roucarnage
19	Rattata
20	Rattatac
21	Piafabec
22	Rapasdepic
23	Abo
24	Arbok
25	Pikachu
26	Raichu
27	Sabelette
28	Sablaireau
29	Nidoran♀
30	Nidorina
31	Nidoqueen
32	Nidoran♂
33	Nidorino
34	Nidoking
35	Mélofée
36	Mélodelfe
37	Goupix
38	Feunard
39	Rondoudou
40	Grodoudou
41	Nosferapti
42	Nosferalto
43	Mystherbe
44	Ortide
45	Rafflesia
46	Paras
47	Parasect
48	Mimitoss
49	Aéromite
50	Taupiqueur
51	Triopikeur
52	Miaouss
53	Persian
54	Psykokwak
55	Akwakwak
56	Férosinge
57	Colossinge
58	Caninos
59	Arcanin
60	Ptitard
61	Têtarte
62	Tartard
63	Abra
64	Kadabra
65	Alakazam
66	Machoc
67	Machopeur
68	Mackogneur
69	Chétiflor
70	Boustiflor
71	Empiflor
72	Tentacool
73	Tentacruel
74	Racaillou
75	Gravalanch
76	Grolem
77	Ponyta
78	Galopa
79	Ramoloss
80	Flagadoss
81	Magnéti
82	Magnéton
83	Canarticho
84	Doduo
85	Dodrio
86	Otaria
87	Lamantine
88	Tadmorv
89	Grotadmorv
90	Kokiyas
91	Crustabri
92	Fantominus
93	Spectrum
94	Ectoplasma
95	Onix
96	Soporifik
97	Hypnomade
98	Krabby
99	Krabboss
100	Voltorbe
101	Électrode
102	Noeunoeuf
103	Noadkoko
104	Osselait
105	Ossatueur
106	Kicklee
107	Tygnon
108	Excelangue
109	Smogo
110	Smogogo
111	Rhinocorne
112	Rhinoféros
113	Leveinard
114	Saquedeneu
115	Kangourex
116	Hypotrempe
117	Hypocéan
118	Poissirène
119	Poissoroy
120	Stari
121	Staross
122	M. Mime
123	Insécateur
124	Lippoutou
125	Élektek
126	Magmar
127	Scarabrute
128	Tauros
129	Magicarpe
130	Léviator
131	Lokhlass
132	Métamorph
133	Évoli
134	Aquali
135	Voltali
136	Pyroli
137	Porygon
138	Amonita
139	Amonistar
140	Kabuto
141	Kabutops
142	Ptéra
143	Ronflex
144	Artikodin
145	Électhor
146	Sulfura
147	Minidraco
148	Draco
149	Dracolosse
150	Mewtwo
151	Mew
152	Germignon
153	Macronium
154	Méganium
155	Héricendre
156	Feurisson
157	Typhlosion
158	Kaiminus
159	Crocrodil
160	Aligatueur
161	Fouinette
162	Fouinar
163	Hoothoot
164	Noarfang
165	Coxy
166	Coxyclaque
167	Mimigal
168	Migalos
169	Nostenfer
170	Loupio
171	Lanturn
172	Pichu
173	Mélo
174	Toudoudou
175	Togepi
176	Togetic
177	Natu
178	Xatu
179	Wattouat
180	Lainergie
181	Pharamp
182	Joliflor
183	Marill
184	Azumarill
185	Simularbre
186	Tarpaud
187	Granivol
188	Floravol
189	Cotovol
190	Capumain
191	Tournegrin
192	Héliatronc
193	Yanma
194	Axoloto
195	Maraiste
196	Mentali
197	Noctali
198	Cornèbre
199	Roigada
200	Feuforêve
201	Zarbi
202	Qulbutoké
203	Girafarig
204	Pomdepik
205	Foretress
206	Insolourdo
207	Scorplane
208	Steelix
209	Snubbull
210	Granbull
211	Qwilfish
212	Cizayox
213	Caratroc
214	Scarhino
215	Farfuret
216	Teddiursa
217	Ursaring
218	Limagma
219	Volcaropod
220	Marcacrin
221	Cochignon
222	Corayon
223	Rémoraid
224	Octillery
225	Cadoizo
226	Démanta
227	Airmure
228	Malosse
229	Démolosse
230	Hyporoi
231	Phanpy
232	Donphan
233	Porygon2
234	Cerfrousse
235	Queulorior
236	Debugant
237	Kapoera
238	Lippouti
239	Élekid
240	Magby
241	Écrémeuh
242	Leuphorie
243	Raikou
244	Entei
245	Suicune
246	Embrylex
247	Ymphect
248	Tyranocif
249	Lugia
250	Ho-Oh
251	Celebi
277	Arcko
278	Massko
279	Jungko
280	Poussifeu
281	Galifeu
282	Braségali
283	Gobou
284	Flobio
285	Laggron
286	Medhyèna
287	Grahyèna
288	Zigzaton
289	Linéon
290	Chenipotte
291	Armulys
292	Charmillon
293	Blindalys
294	Papinox
295	Nénupiot
296	Lombre
297	Ludicolo
298	Grainipiot
299	Pifeuil
300	Tengalice
301	Ningale
302	Ninjask
303	Munja
304	Nirondelle
305	Hélédelle
306	Balignon
307	Chapignon
308	Spinda
309	Goélise
310	Bekipan
311	Arakdo
312	Maskadra
313	Wailmer
314	Wailord
315	Skitty
316	Delcatty
317	Kecleon
318	Balbuto
319	Kaorine
320	Tarinor
321	Chartor
322	Ténéfix
323	Barloche
324	Barbicha
325	Lovdisc
326	Écrapince
327	Colhomard
328	Barpau
329	Milobellus
330	Carvanha
331	Sharpedo
332	Kraknoix
333	Vibraninf
334	Libégon
335	Makuhita
336	Hariyama
337	Dynavolt
338	Élecsprint
339	Chamallot
340	Camérupt
341	Obalie
342	Phogleur
343	Kaimorse
344	Cacnea
345	Cacturne
346	Stalgamin
347	Oniglali
348	Séléroc
349	Solaroc
350	Azurill
351	Spoink
352	Groret
353	Posipi
354	Négapi
355	Mysdibule
356	Méditikka
357	Charmina
358	Tylton
359	Altaria
360	Okéoké
361	Skelénox
362	Téraclope
363	Rosélia
364	Parecool
365	Vigoroth
366	Monaflèmit
367	Gloupti
368	Avaltout
369	Tropius
370	Chuchmur
371	Ramboum
372	Brouhabam
373	Coquiperl
374	Serpang
375	Rosabyss
376	Absol
377	Polichombr
378	Branette
379	Séviper
380	Mangriff
381	Relicanth
382	Galekid
383	Galegon
384	Galeking
385	Morphéo
386	Muciole
387	Lumivole
388	Lilia
389	Vacilys
390	Anorith
391	Armaldo
392	Tarsal
393	Kirlia
394	Gardevoir
395	Draby
396	Drackhaus
397	Drattak
398	Terhal
399	Métang
400	Métalosse
401	Regirock
402	Regice
403	Registeel
404	Kyogre
405	Groudon
406	Rayquaza
407	Latias
408	Latios
409	Jirachi
410	Deoxys
411	Éoko
413	Zarbi
414	Zarbi
415	Zarbi
416	Zarbi
417	Zarbi
418	Zarbi
419	Zarbi
420	Zarbi
421	Zarbi
422	Zarbi
423	Zarbi
424	Zarbi
425	Zarbi
426	Zarbi
427	Zarbi
428	Zarbi
429	Zarbi
430	Zarbi
431	Zarbi
432	Zarbi
433	Zarbi
434	Zarbi
435	Zarbi
436	Zarbi
437	Zarbi
438	Zarbi
439	Zarbi
"""

IT_NAME_TABLE = """
1	Bulbasaur
2	Ivysaur
3	Venusaur
4	Charmander
5	Charmeleon
6	Charizard
7	Squirtle
8	Wartortle
9	Blastoise
10	Caterpie
11	Metapod
12	Butterfree
13	Weedle
14	Kakuna
15	Beedrill
16	Pidgey
17	Pidgeotto
18	Pidgeot
19	Rattata
20	Raticate
21	Spearow
22	Fearow
23	Ekans
24	Arbok
25	Pikachu
26	Raichu
27	Sandshrew
28	Sandslash
29	Nidoran♀
30	Nidorina
31	Nidoqueen
32	Nidoran♂
33	Nidorino
34	Nidoking
35	Clefairy
36	Clefable
37	Vulpix
38	Ninetales
39	Jigglypuff
40	Wigglytuff
41	Zubat
42	Golbat
43	Oddish
44	Gloom
45	Vileplume
46	Paras
47	Parasect
48	Venonat
49	Venomoth
50	Diglett
51	Dugtrio
52	Meowth
53	Persian
54	Psyduck
55	Golduck
56	Mankey
57	Primeape
58	Growlithe
59	Arcanine
60	Poliwag
61	Poliwhirl
62	Poliwrath
63	Abra
64	Kadabra
65	Alakazam
66	Machop
67	Machoke
68	Machamp
69	Bellsprout
70	Weepinbell
71	Victreebel
72	Tentacool
73	Tentacruel
74	Geodude
75	Graveler
76	Golem
77	Ponyta
78	Rapidash
79	Slowpoke
80	Slowbro
81	Magnemite
82	Magneton
83	Farfetch’d
84	Doduo
85	Dodrio
86	Seel
87	Dewgong
88	Grimer
89	Muk
90	Shellder
91	Cloyster
92	Gastly
93	Haunter
94	Gengar
95	Onix
96	Drowzee
97	Hypno
98	Krabby
99	Kingler
100	Voltorb
101	Electrode
102	Exeggcute
103	Exeggutor
104	Cubone
105	Marowak
106	Hitmonlee
107	Hitmonchan
108	Lickitung
109	Koffing
110	Weezing
111	Rhyhorn
112	Rhydon
113	Chansey
114	Tangela
115	Kangaskhan
116	Horsea
117	Seadra
118	Goldeen
119	Seaking
120	Staryu
121	Starmie
122	Mr. Mime
123	Scyther
124	Jynx
125	Electabuzz
126	Magmar
127	Pinsir
128	Tauros
129	Magikarp
130	Gyarados
131	Lapras
132	Ditto
133	Eevee
134	Vaporeon
135	Jolteon
136	Flareon
137	Porygon
138	Omanyte
139	Omastar
140	Kabuto
141	Kabutops
142	Aerodactyl
143	Snorlax
144	Articuno
145	Zapdos
146	Moltres
147	Dratini
148	Dragonair
149	Dragonite
150	Mewtwo
151	Mew
152	Chikorita
153	Bayleef
154	Meganium
155	Cyndaquil
156	Quilava
157	Typhlosion
158	Totodile
159	Croconaw
160	Feraligatr
161	Sentret
162	Furret
163	Hoothoot
164	Noctowl
165	Ledyba
166	Ledian
167	Spinarak
168	Ariados
169	Crobat
170	Chinchou
171	Lanturn
172	Pichu
173	Cleffa
174	Igglybuff
175	Togepi
176	Togetic
177	Natu
178	Xatu
179	Mareep
180	Flaaffy
181	Ampharos
182	Bellossom
183	Marill
184	Azumarill
185	Sudowoodo
186	Politoed
187	Hoppip
188	Skiploom
189	Jumpluff
190	Aipom
191	Sunkern
192	Sunflora
193	Yanma
194	Wooper
195	Quagsire
196	Espeon
197	Umbreon
198	Murkrow
199	Slowking
200	Misdreavus
201	Unown
202	Wobbuffet
203	Girafarig
204	Pineco
205	Forretress
206	Dunsparce
207	Gligar
208	Steelix
209	Snubbull
210	Granbull
211	Qwilfish
212	Scizor
213	Shuckle
214	Heracross
215	Sneasel
216	Teddiursa
217	Ursaring
218	Slugma
219	Magcargo
220	Swinub
221	Piloswine
222	Corsola
223	Remoraid
224	Octillery
225	Delibird
226	Mantine
227	Skarmory
228	Houndour
229	Houndoom
230	Kingdra
231	Phanpy
232	Donphan
233	Porygon2
234	Stantler
235	Smeargle
236	Tyrogue
237	Hitmontop
238	Smoochum
239	Elekid
240	Magby
241	Miltank
242	Blissey
243	Raikou
244	Entei
245	Suicune
246	Larvitar
247	Pupitar
248	Tyranitar
249	Lugia
250	Ho-Oh
251	Celebi
277	Treecko
278	Grovyle
279	Sceptile
280	Torchic
281	Combusken
282	Blaziken
283	Mudkip
284	Marshtomp
285	Swampert
286	Poochyena
287	Mightyena
288	Zigzagoon
289	Linoone
290	Wurmple
291	Silcoon
292	Beautifly
293	Cascoon
294	Dustox
295	Lotad
296	Lombre
297	Ludicolo
298	Seedot
299	Nuzleaf
300	Shiftry
301	Nincada
302	Ninjask
303	Shedinja
304	Taillow
305	Swellow
306	Shroomish
307	Breloom
308	Spinda
309	Wingull
310	Pelipper
311	Surskit
312	Masquerain
313	Wailmer
314	Wailord
315	Skitty
316	Delcatty
317	Kecleon
318	Baltoy
319	Claydol
320	Nosepass
321	Torkoal
322	Sableye
323	Barboach
324	Whiscash
325	Luvdisc
326	Corphish
327	Crawdaunt
328	Feebas
329	Milotic
330	Carvanha
331	Sharpedo
332	Trapinch
333	Vibrava
334	Flygon
335	Makuhita
336	Hariyama
337	Electrike
338	Manectric
339	Numel
340	Camerupt
341	Spheal
342	Sealeo
343	Walrein
344	Cacnea
345	Cacturne
346	Snorunt
347	Glalie
348	Lunatone
349	Solrock
350	Azurill
351	Spoink
352	Grumpig
353	Plusle
354	Minun
355	Mawile
356	Meditite
357	Medicham
358	Swablu
359	Altaria
360	Wynaut
361	Duskull
362	Dusclops
363	Roselia
364	Slakoth
365	Vigoroth
366	Slaking
367	Gulpin
368	Swalot
369	Tropius
370	Whismur
371	Loudred
372	Exploud
373	Clamperl
374	Huntail
375	Gorebyss
376	Absol
377	Shuppet
378	Banette
379	Seviper
380	Zangoose
381	Relicanth
382	Aron
383	Lairon
384	Aggron
385	Castform
386	Volbeat
387	Illumise
388	Lileep
389	Cradily
390	Anorith
391	Armaldo
392	Ralts
393	Kirlia
394	Gardevoir
395	Bagon
396	Shelgon
397	Salamence
398	Beldum
399	Metang
400	Metagross
401	Regirock
402	Regice
403	Registeel
404	Kyogre
405	Groudon
406	Rayquaza
407	Latias
408	Latios
409	Jirachi
410	Deoxys
411	Chimecho
413	Unown
414	Unown
415	Unown
416	Unown
417	Unown
418	Unown
419	Unown
420	Unown
421	Unown
422	Unown
423	Unown
424	Unown
425	Unown
426	Unown
427	Unown
428	Unown
429	Unown
430	Unown
431	Unown
432	Unown
433	Unown
434	Unown
435	Unown
436	Unown
437	Unown
438	Unown
439	Unown
"""

DE_NAME_TABLE = """
1	Bisasam
2	Bisaknosp
3	Bisaflor
4	Glumanda
5	Glutexo
6	Glurak
7	Schiggy
8	Schillok
9	Turtok
10	Raupy
11	Safcon
12	Smettbo
13	Hornliu
14	Kokuna
15	Bibor
16	Taubsi
17	Tauboga
18	Tauboss
19	Rattfratz
20	Rattikarl
21	Habitak
22	Ibitak
23	Rettan
24	Arbok
25	Pikachu
26	Raichu
27	Sandan
28	Sandamer
29	Nidoran♀
30	Nidorina
31	Nidoqueen
32	Nidoran♂
33	Nidorino
34	Nidoking
35	Piepi
36	Pixi
37	Vulpix
38	Vulnona
39	Pummeluff
40	Knuddeluff
41	Zubat
42	Golbat
43	Myrapla
44	Duflor
45	Giflor
46	Paras
47	Parasek
48	Bluzuk
49	Omot
50	Digda
51	Digdri
52	Mauzi
53	Snobilikat
54	Enton
55	Entoron
56	Menki
57	Rasaff
58	Fukano
59	Arkani
60	Quapsel
61	Quaputzi
62	Quappo
63	Abra
64	Kadabra
65	Simsala
66	Machollo
67	Maschock
68	Machomei
69	Knofensa
70	Ultrigaria
71	Sarzenia
72	Tentacha
73	Tentoxa
74	Kleinstein
75	Georok
76	Geowaz
77	Ponita
78	Gallopa
79	Flegmon
80	Lahmus
81	Magnetilo
82	Magneton
83	Porenta
84	Dodu
85	Dodri
86	Jurob
87	Jugong
88	Sleima
89	Sleimok
90	Muschas
91	Austos
92	Nebulak
93	Alpollo
94	Gengar
95	Onix
96	Traumato
97	Hypno
98	Krabby
99	Kingler
100	Voltobal
101	Lektrobal
102	Owei
103	Kokowei
104	Tragosso
105	Knogga
106	Kicklee
107	Nockchan
108	Schlurp
109	Smogon
110	Smogmog
111	Rihorn
112	Rizeros
113	Chaneira
114	Tangela
115	Kangama
116	Seeper
117	Seemon
118	Goldini
119	Golking
120	Sterndu
121	Starmie
122	Pantimos
123	Sichlor
124	Rossana
125	Elektek
126	Magmar
127	Pinsir
128	Tauros
129	Karpador
130	Garados
131	Lapras
132	Ditto
133	Evoli
134	Aquana
135	Blitza
136	Flamara
137	Porygon
138	Amonitas
139	Amoroso
140	Kabuto
141	Kabutops
142	Aerodactyl
143	Relaxo
144	Arktos
145	Zapdos
146	Lavados
147	Dratini
148	Dragonir
149	Dragoran
150	Mewtu
151	Mew
152	Endivie
153	Lorblatt
154	Meganie
155	Feurigel
156	Igelavar
157	Tornupto
158	Karnimani
159	Tyracroc
160	Impergator
161	Wiesor
162	Wiesenior
163	Hoothoot
164	Noctuh
165	Ledyba
166	Ledian
167	Webarak
168	Ariados
169	Iksbat
170	Lampi
171	Lanturn
172	Pichu
173	Pii
174	Fluffeluff
175	Togepi
176	Togetic
177	Natu
178	Xatu
179	Voltilamm
180	Waaty
181	Ampharos
182	Blubella
183	Marill
184	Azumarill
185	Mogelbaum
186	Quaxo
187	Hoppspross
188	Hubelupf
189	Papungha
190	Griffel
191	Sonnkern
192	Sonnflora
193	Yanma
194	Felino
195	Morlord
196	Psiana
197	Nachtara
198	Kramurx
199	Laschoking
200	Traunfugil
201	Icognito
202	Woingenau
203	Girafarig
204	Tannza
205	Forstellka
206	Dummisel
207	Skorgla
208	Stahlos
209	Snubbull
210	Granbull
211	Baldorfish
212	Scherox
213	Pottrott
214	Skaraborn
215	Sniebel
216	Teddiursa
217	Ursaring
218	Schneckmag
219	Magcargo
220	Quiekel
221	Keifel
222	Corasonn
223	Remoraid
224	Octillery
225	Botogel
226	Mantax
227	Panzaeron
228	Hunduster
229	Hundemon
230	Seedraking
231	Phanpy
232	Donphan
233	Porygon2
234	Damhirplex
235	Farbeagle
236	Rabauz
237	Kapoera
238	Kussilla
239	Elekid
240	Magby
241	Miltank
242	Heiteira
243	Raikou
244	Entei
245	Suicune
246	Larvitar
247	Pupitar
248	Despotar
249	Lugia
250	Ho-Oh
251	Celebi
277	Geckarbor
278	Reptain
279	Gewaldro
280	Flemmli
281	Jungglut
282	Lohgock
283	Hydropi
284	Moorabbel
285	Sumpex
286	Fiffyen
287	Magnayen
288	Zigzachs
289	Geradaks
290	Waumpel
291	Schaloko
292	Papinella
293	Panekon
294	Pudox
295	Loturzel
296	Lombrero
297	Kappalores
298	Samurzel
299	Blanas
300	Tengulist
301	Nincada
302	Ninjask
303	Ninjatom
304	Schwalbini
305	Schwalboss
306	Knilz
307	Kapilz
308	Pandir
309	Wingull
310	Pelipper
311	Gehweiher
312	Maskeregen
313	Wailmer
314	Wailord
315	Eneco
316	Enekoro
317	Kecleon
318	Puppance
319	Lepumentas
320	Nasgnet
321	Qurtel
322	Zobiris
323	Schmerbe
324	Welsar
325	Liebiskus
326	Krebscorps
327	Krebutack
328	Barschwa
329	Milotic
330	Kanivanha
331	Tohaido
332	Knacklion
333	Vibrava
334	Libelldra
335	Makuhita
336	Hariyama
337	Frizelbliz
338	Voltenso
339	Camaub
340	Camerupt
341	Seemops
342	Seejong
343	Walraisa
344	Tuska
345	Noktuska
346	Schneppke
347	Firnontor
348	Lunastein
349	Sonnfel
350	Azurill
351	Spoink
352	Groink
353	Plusle
354	Minun
355	Flunkifer
356	Meditie
357	Meditalis
358	Wablu
359	Altaria
360	Isso
361	Zwirrlicht
362	Zwirrklop
363	Roselia
364	Bummelz
365	Muntier
366	Letarking
367	Schluppuck
368	Schlukwech
369	Tropius
370	Flurmel
371	Krakeelo
372	Krawumms
373	Perlu
374	Aalabyss
375	Saganabyss
376	Absol
377	Shuppet
378	Banette
379	Vipitis
380	Sengo
381	Relicanth
382	Stollunior
383	Stollrak
384	Stolloss
385	Formeo
386	Volbeat
387	Illumise
388	Liliep
389	Wielie
390	Anorith
391	Armaldo
392	Trasla
393	Kirlia
394	Guardevoir
395	Kindwurm
396	Draschel
397	Brutalanda
398	Tanhel
399	Metang
400	Metagross
401	Regirock
402	Regice
403	Registeel
404	Kyogre
405	Groudon
406	Rayquaza
407	Latias
408	Latios
409	Jirachi
410	Deoxys
411	Palimpalim
413	Icognito
414	Icognito
415	Icognito
416	Icognito
417	Icognito
418	Icognito
419	Icognito
420	Icognito
421	Icognito
422	Icognito
423	Icognito
424	Icognito
425	Icognito
426	Icognito
427	Icognito
428	Icognito
429	Icognito
430	Icognito
431	Icognito
432	Icognito
433	Icognito
434	Icognito
435	Icognito
436	Icognito
437	Icognito
438	Icognito
439	Icognito
"""

ES_NAME_TABLE = IT_NAME_TABLE  # 内容与意大利语表完全相同（同为英文名），共用一份

LANG_NAMES_TABLE = {
    3: _parse_tab_names(FR_NAME_TABLE),
    4: _parse_tab_names(IT_NAME_TABLE),
    5: _parse_tab_names(DE_NAME_TABLE),
    6: _parse_tab_names(ES_NAME_TABLE),
}

JP_NAMES = _parse_tab_names(JP_NAME_TABLE)
EN_NAMES = _parse_tab_names(EN_NAME_TABLE)

def _strip_form_name(name):
    """去掉未知图腾等名字尾巴的（Ａ）/（B）"""
    name = name.strip()
    out = []
    depth = 0
    for ch in name:
        if ch in "（(":
            depth += 1
            continue
        if ch in "）)":
            depth = max(0, depth - 1)
            continue
        if depth == 0:
            out.append(ch)
    return "".join(out).strip()


def default_nick(sid, lang):
    """按语言取默认名字（1日 2英 3法 4意 5德 6西）"""
    if lang == 2:
        name = EN_NAMES.get(sid, "")
    elif lang in LANG_NAMES_TABLE:
        table = LANG_NAMES_TABLE.get(lang) or {}
        name = table.get(sid, "") or EN_NAMES.get(sid, "")
    else:
        name = JP_NAMES.get(sid, "")
    return _strip_form_name(name)

INTERNAL_NAMES = _parse_names(SPECIES_INTERNAL)

def mon_name(sid):
    """游戏内部种族号 -> 中文名（队伍/对战精灵用）"""
    if sid in INTERNAL_NAMES:
        return INTERNAL_NAMES[sid]
    if 1 <= sid <= DEX_SPECIES_MAX:
        return species_name(sid)
    return f"#{sid}"

def ability_name(sid, slot):
    """slot: 0=特性1 1=特性2"""
    a1, a2 = SPEC_ABIL.get(sid, (0, 0))
    aid = a2 if (slot and a2) else a1
    if 0 <= aid < len(ABILITY_NAMES):
        return ABILITY_NAMES[aid]
    return f"#{aid}"


# 招式表：一行「HEX<Tab>名称」，来自 waza.csv
MOVE_TABLE = """0001	拍击
0002	空手劈
0003	连环巴掌
0004	连续拳
0005	百万吨重拳
0006	聚宝功
0007	火焰拳
0008	冰冻拳
0009	雷电拳
000A	抓
000B	夹住
000C	极落钳
000D	旋风刀
000E	剑舞
000F	居合劈
0010	起风
0011	翅膀攻击
0012	吹飞
0013	飞翔
0014	绑紧
0015	摔打
0016	藤鞭
0017	踩踏
0018	二连踢
0019	百万吨重踢
001A	飞踢
001B	回旋踢
001C	泼沙
001D	头锤
001E	角撞
001F	乱击
0020	角钻
0021	撞击
0022	泰山压顶
0023	紧束
0024	猛撞
0025	大闹一番
0026	舍身冲撞
0027	摇尾巴
0028	毒针
0029	双针
002A	飞弹针
002B	瞪眼
002C	咬住
002D	叫声
002E	吼叫
002F	唱歌
0030	超音波
0031	音爆
0032	定身法
0033	溶解液
0034	火花
0035	喷射火焰
0036	白雾
0037	水枪
0038	水炮
0039	冲浪
003A	冰冻光束
003B	暴风雪
003C	幻象光线
003D	泡沫光线
003E	极光束
003F	破坏光线
0040	啄
0041	啄钻
0042	深渊翻滚
0043	踢倒
0044	双倍奉还
0045	地球上投
0046	怪力
0047	吸取
0048	超级吸取
0049	寄生种子
004A	生长
004B	飞叶快刀
004C	日光束
004D	毒粉
004E	麻痹粉
004F	催眠粉
0050	花瓣舞
0051	吐丝
0052	龙之怒
0053	火焰旋涡
0054	电击
0055	十万伏特
0056	电磁波
0057	打雷
0058	落石
0059	地震
005A	地裂
005B	挖洞
005C	剧毒
005D	念力
005E	精神强念
005F	催眠术
0060	瑜伽姿势
0061	高速移动
0062	电光一闪
0063	愤怒
0064	瞬间移动
0065	黑夜魔影
0066	模仿
0067	刺耳声
0068	影子分身
0069	自我再生
006A	变硬
006B	变小
006C	烟幕
006D	奇异之光
006E	缩入壳中
006F	变圆
0070	屏障
0071	光墙
0072	黑雾
0073	反射壁
0074	聚气
0075	忍耐
0076	挥指
0077	鹦鹉学舌
0078	玉石俱碎
0079	炸蛋
007A	舌舔
007B	浊雾
007C	污泥攻击
007D	骨棒
007E	大字爆炎
007F	攀瀑
0080	贝壳夹击
0081	高速星星
0082	火箭头锤
0083	尖刺加农炮
0084	缠绕
0085	瞬间失忆
0086	折弯汤匙
0087	生蛋
0088	飞膝踢
0089	大蛇瞪眼
008A	食梦
008B	毒瓦斯
008C	投球
008D	汲取
008E	恶魔之吻
008F	神鸟猛击
0090	变身
0091	泡沫
0092	迷昏拳
0093	蘑菇孢子
0094	闪光
0095	精神波
0096	跃起
0097	溶化
0098	蟹钳锤
0099	大爆炸
009A	乱抓
009B	骨头回力镖
009C	睡觉
009D	岩崩
009E	终结门牙
009F	棱角化
00A0	纹理
00A1	三重攻击
00A2	愤怒门牙
00A3	劈开
00A4	替身
00A5	挣扎
00A6	写生
00A7	三连踢
00A8	小偷
00A9	蛛网
00AA	心之眼
00AB	恶梦
00AC	火焰轮
00AD	打鼾
00AE	咒术
00AF	抓狂
00B0	纹理２
00B1	气旋攻击
00B2	棉孢子
00B3	绝处逢生
00B4	怨恨
00B5	细雪
00B6	守住
00B7	音速拳
00B8	可怕面孔
00B9	出奇一击
00BA	天使之吻
00BB	腹鼓
00BC	污泥炸弹
00BD	掷泥
00BE	章鱼桶炮
00BF	撒菱
00C0	电磁炮
00C1	识破
00C2	同命
00C3	终焉之歌
00C4	冰冻之风
00C5	看穿
00C6	骨棒乱打
00C7	锁定
00C8	逆鳞
00C9	沙暴
00CA	终极吸取
00CB	挺住
00CC	撒娇
00CD	滚动
00CE	点到为止
00CF	虚张声势
00D0	喝牛奶
00D1	电光
00D2	连斩
00D3	钢翼
00D4	黑色目光
00D5	迷人
00D6	梦话
00D7	治愈铃声
00D8	报恩
00D9	礼物
00DA	迁怒
00DB	神秘守护
00DC	分担痛楚
00DD	神圣之火
00DE	震级
00DF	爆裂拳
00E0	超级角击
00E1	龙息
00E2	接棒
00E3	再来一次
00E4	追打
00E5	高速旋转
00E6	甜甜香气
00E7	铁尾
00E8	金属爪
00E9	借力摔
00EA	晨光
00EB	光合作用
00EC	月光
00ED	觉醒力量
00EE	十字劈
00EF	龙卷风
00F0	求雨
00F1	大晴天
00F2	咬碎
00F3	镜面反射
00F4	自我暗示
00F5	神速
00F6	原始之力
00F7	暗影球
00F8	预知未来
00F9	碎岩
00FA	潮旋
00FB	围攻
00FC	击掌奇袭
00FD	吵闹
00FE	蓄力
00FF	喷出
0100	吞下
0101	热风
0102	冰雹
0103	无理取闹
0104	吹捧
0105	磷火
0106	临别礼物
0107	硬撑
0108	真气拳
0109	清醒
010A	看我嘛
010B	自然之力
010C	充电
010D	挑衅
010E	帮助
010F	戏法
0110	扮演
0111	祈愿
0112	借助
0113	扎根
0114	蛮力
0115	魔法反射
0116	回收利用
0117	报复
0118	劈瓦
0119	哈欠
011A	拍落
011B	蛮干
011C	喷火
011D	特性互换
011E	封印
011F	焕然一新
0120	怨念
0121	化为己用
0122	秘密之力
0123	潜水
0124	猛推
0125	保护色
0126	萤火
0127	洁净光芒
0128	薄雾球
0129	羽毛舞
012A	摇晃舞
012B	火焰踢
012C	玩泥巴
012D	冰球
012E	尖刺臂
012F	偷懒
0130	巨声
0131	剧毒牙
0132	撕裂爪
0133	爆炸烈焰
0134	加农水炮
0135	彗星拳
0136	惊吓
0137	气象球
0138	芳香治疗
0139	假哭
013A	空气利刃
013B	过热
013C	气味侦测
013D	岩石封锁
013E	银色旋风
013F	金属音
0140	草笛
0141	挠痒
0142	宇宙力量
0143	喷水
0144	信号光束
0145	暗影拳
0146	神通力
0147	冲天拳
0148	流沙深渊
0149	绝对零度
014A	浊流
014B	种子机关枪
014C	燕返
014D	冰锥
014E	铁壁
014F	挡路
0150	长嚎
0151	龙爪
0152	疯狂植物
0153	健美
0154	弹跳
0155	泥巴射击
0156	毒尾
0157	渴望
0158	伏特攻击
0159	魔法叶
015A	玩水
015B	冥想
015C	叶刃
015D	龙之舞
015E	岩石爆击
015F	电击波
0160	水之波动
0161	破灭之愿
0162	精神突进
"""

def parse_moves(text):
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        out[parts[0].strip().upper()] = parts[1].strip()
    return out

MOVES = parse_moves(MOVE_TABLE)

def move_name(hx):
    """招式 HEX → 中文名；表里没有就显示未知"""
    return MOVES.get(f"{hx:04X}", f"未知 {hx:04X}")

# 招式下拉用：索引 0 = （无），其余按 HEX 排序
MOVE_LIST = sorted(MOVES.items())
MOVE_INDEX = {hx: i for i, (hx, _) in enumerate(MOVE_LIST)}
MOVE_BY_ID = {int(hx, 16): nm for hx, nm in MOVE_LIST}

# ---- PKHeX 合法性数据（来自 PKHeX.Core/Resources，勿手改）----

TM_MOVES = [264, 337, 352, 347, 46, 92, 258, 339, 331, 237, 241, 269, 58, 59, 63, 113, 182, 240, 202, 219, 218, 76, 231, 85, 87, 89, 216, 91, 94, 247, 280, 104, 115, 351, 53, 188, 201, 126, 317, 332, 259, 263, 290, 156, 213, 168, 211, 285, 289, 315]

HM_MOVES = [15, 19, 57, 70, 148, 249, 127, 291]

TUTOR_MOVES = [5, 14, 25, 34, 38, 68, 69, 102, 118, 135, 138, 86, 153, 157, 164, 223, 205, 244, 173, 196, 203, 189, 8, 207, 214, 129, 111, 9, 7, 210]

LVL_FR_TEXT = (
    "0:33@1;1:33@1,45@4,73@7,22@10,77@15,79@15,75@20,230@25,74@32,235@39,76@46;2:33@1,45@1,73@1,45@4,73@7"
    ",22@10,77@15,79@15,75@22,230@29,74@38,235@47,76@56;3:33@1,45@1,73@1,22@1,45@4,73@7,22@10,77@15,79@15"
    ",75@22,230@29,74@41,235@53,76@65;4:10@1,45@1,52@7,232@13,108@19,184@25,53@31,163@37,82@43,83@49;5:10"
    "@1,45@1,52@1,52@7,232@13,108@20,184@27,53@34,163@41,82@48,83@55;6:257@1,10@1,45@1,52@1,232@1,52@7,23"
    "2@13,108@20,184@27,53@34,17@36,163@44,82@54,83@64;7:33@1,39@4,145@7,110@10,55@13,44@18,229@23,182@28"
    ",240@33,130@40,56@47;8:33@1,39@1,145@1,39@4,145@7,110@10,55@13,44@19,229@25,182@31,240@37,130@45,56@"
    "53;9:33@1,39@1,145@1,110@1,39@4,145@7,110@10,55@13,44@19,229@25,182@31,240@42,130@55,56@68;10:33@1,8"
    "1@1;11:106@1,106@7;12:93@1,93@10,77@13,78@14,79@15,48@18,18@23,16@28,60@34,219@40,318@47;13:40@1,81@"
    "1;14:106@1,106@7;15:31@1,31@10,116@15,41@20,99@25,228@30,42@35,97@40,283@45;16:33@1,28@5,16@9,98@13,"
    "18@19,17@25,297@31,97@39,119@47;17:33@1,28@1,16@1,28@5,16@9,98@13,18@20,17@27,297@34,97@43,119@52;18"
    ":33@1,28@1,16@1,98@1,28@5,16@9,98@13,18@20,17@27,297@34,97@48,119@62;19:33@1,39@1,98@7,158@13,116@20"
    ",228@27,162@34,283@41;20:33@1,39@1,98@1,98@7,158@13,184@20,228@30,162@40,283@50;21:64@1,45@1,43@7,31"
    "@13,228@19,332@25,119@31,65@37,97@43;22:64@1,45@1,43@1,31@1,43@7,31@13,228@26,119@32,65@40,97@47;23:"
    "35@1,43@1,40@8,44@13,137@20,103@25,51@32,254@37,256@37,255@37,114@44;24:35@1,43@1,40@1,44@1,40@8,44@"
    "13,137@20,103@28,51@38,254@46,256@46,255@46,114@56;25:84@1,45@1,39@6,86@8,98@11,104@15,21@20,85@26,9"
    "7@33,87@41,113@50;26:84@1,39@1,98@1,85@1;27:10@1,111@6,28@11,40@17,163@23,129@30,154@37,328@45,201@5"
    "3;28:10@1,111@1,28@1,111@6,28@11,40@17,163@24,129@33,154@42,328@52,201@62;29:45@1,10@1,39@8,24@12,40"
    "@17,44@20,270@23,154@30,260@38,242@47;30:45@1,10@1,39@8,24@12,40@18,44@22,270@26,154@34,260@43,242@5"
    "3;31:10@1,39@1,24@1,40@1,34@22,276@43;32:43@1,64@1,116@8,24@12,40@17,30@20,270@23,31@30,260@38,32@47"
    ";33:43@1,64@1,116@8,24@12,40@18,30@22,270@26,31@34,260@43,32@53;34:64@1,116@1,24@1,40@1,37@22,224@43"
    ";35:1@1,45@1,227@5,47@9,3@13,266@17,107@21,111@25,118@29,322@33,236@37,113@41,309@45;36:47@1,3@1,107"
    "@1,118@1;37:52@1,39@5,46@9,98@13,261@17,109@21,286@25,53@29,219@33,288@37,83@41;38:52@1,98@1,109@1,2"
    "19@1,83@45;39:47@1,111@4,1@9,50@14,205@19,3@24,156@29,34@34,102@39,304@44,38@49;40:47@1,50@1,111@1,3"
    "@1;41:141@1,310@6,48@11,44@16,17@21,109@26,314@31,212@36,305@41,114@46;42:103@1,141@1,310@1,48@1,310"
    "@6,48@11,44@16,17@21,109@28,314@35,212@42,305@49,114@56;43:71@1,230@7,77@14,78@16,79@18,51@23,236@32"
    ",80@39;44:71@1,230@1,77@1,230@7,77@14,78@16,79@18,51@24,236@35,80@44;45:71@1,312@1,78@1,72@1,80@44;4"
    "6:10@1,78@7,77@13,141@19,147@25,163@31,74@37,202@43,312@49;47:10@1,78@1,77@1,78@7,77@13,141@19,147@2"
    "7,163@35,74@43,202@51,312@59;48:33@1,50@1,193@1,48@9,93@17,77@20,141@25,78@28,60@33,79@36,94@41;49:3"
    "18@1,33@1,50@1,193@1,48@1,48@9,93@17,77@20,141@25,78@28,16@31,60@36,79@42,94@52;50:28@1,10@1,45@5,22"
    "2@9,91@17,154@21,189@25,163@33,89@41,90@49;51:161@1,10@1,28@1,45@1,45@5,222@9,91@17,154@21,189@25,32"
    "8@26,163@38,89@51,90@64;52:10@1,45@1,44@10,6@18,185@25,103@31,154@36,163@40,252@43,207@45;53:10@1,45"
    "@1,44@1,44@10,6@18,185@25,103@34,154@42,163@49,252@55,207@61;54:346@1,10@1,39@5,50@10,93@16,103@23,2"
    "44@31,154@40,56@50;55:346@1,10@1,39@1,50@1,39@5,50@10,93@16,103@23,244@31,154@44,56@58;56:10@1,43@1,"
    "67@6,2@11,154@16,116@21,69@26,238@31,207@36,103@41,37@46;57:10@1,43@1,67@1,99@1,67@6,2@11,154@16,116"
    "@21,69@26,99@28,238@35,207@44,103@53,37@62;58:44@1,46@1,52@7,43@13,316@19,36@25,172@31,270@37,97@43,"
    "53@49;59:44@1,46@1,52@1,316@1,245@49;60:145@1,95@7,55@13,3@19,240@25,34@31,187@37,56@43;61:145@1,95@"
    "1,55@1,95@7,55@13,3@19,240@27,34@35,187@43,56@51;62:55@1,95@1,3@1,66@1,66@35,170@51;63:100@1;64:100@"
    "1,134@1,93@1,93@16,50@18,60@21,115@23,105@25,248@30,272@33,94@36,271@43;65:100@1,134@1,93@1,93@16,50"
    "@18,60@21,115@23,105@25,248@30,347@33,94@36,271@43;66:67@1,43@1,116@7,2@13,69@19,193@22,279@25,233@3"
    "1,66@37,238@40,184@43,223@49;67:67@1,43@1,116@1,116@7,2@13,69@19,193@22,279@25,233@33,66@41,238@46,1"
    "84@51,223@59;68:67@1,43@1,116@1,116@7,2@13,69@19,193@22,279@25,233@33,66@41,238@46,184@51,223@59;69:"
    "22@1,74@6,35@11,79@15,77@17,78@19,51@23,230@30,75@37,21@45;70:22@1,74@1,35@1,74@6,35@11,79@15,77@17,"
    "78@19,51@24,230@33,75@42,21@54;71:254@1,255@1,256@1,22@1,79@1,230@1,75@1;72:40@1,48@6,132@12,51@19,6"
    "1@25,35@30,112@36,103@43,56@49;73:40@1,48@1,132@1,48@6,132@12,51@19,61@25,35@30,112@38,103@47,56@55;"
    "74:33@1,111@1,300@6,88@11,222@16,120@21,205@26,350@31,89@36,153@41,38@46;75:33@1,111@1,300@1,88@1,30"
    "0@6,88@11,222@16,120@21,205@29,350@37,89@45,153@53,38@62;76:33@1,111@1,300@1,88@1,300@6,88@11,222@16"
    ",120@21,205@29,350@37,89@45,153@53,38@62;77:98@1,45@5,39@9,52@14,23@19,83@25,36@31,97@38,340@45,126@"
    "53;78:98@1,45@1,39@1,52@1,45@5,39@9,52@14,23@19,83@25,36@31,97@38,31@40,340@50,126@63;79:174@1,281@1"
    ",33@1,45@6,55@13,93@17,50@24,29@29,133@36,94@40,244@47;80:174@1,281@1,33@1,45@1,45@6,55@13,93@17,50@"
    "24,29@29,133@36,110@37,94@44,244@55;81:319@1,33@1,84@6,48@11,49@16,86@21,209@26,199@32,129@38,103@44"
    ",192@50;82:319@1,33@1,84@1,48@1,84@6,48@11,49@16,86@21,209@26,199@35,161@44,103@53,192@62;83:64@1,28"
    "@6,43@11,31@16,282@21,210@26,14@31,97@36,163@41,206@46;84:64@1,45@1,228@9,31@13,161@21,99@25,253@33,"
    "65@37,97@45;85:64@1,45@1,228@1,31@1,228@9,31@13,161@21,99@25,253@38,65@47,97@60;86:29@1,45@9,196@17,"
    "62@21,156@29,36@37,58@41,219@49;87:324@1,29@1,45@1,196@1,62@1,45@9,196@17,62@21,156@29,329@34,36@42,"
    "58@51,219@64;88:139@1,1@1,106@4,50@8,124@13,107@19,103@26,151@34,188@43,262@53;89:139@1,1@1,106@1,10"
    "6@4,50@8,124@13,107@19,103@26,151@34,188@47,262@61;90:33@1,110@1,333@8,48@15,62@22,182@29,43@36,128@"
    "43,58@50;91:110@1,48@1,62@1,182@1,191@36,131@43;92:95@1,122@1,180@8,174@13,101@16,109@21,138@28,194@"
    "33,247@36,171@41,212@48;93:95@1,122@1,180@1,180@8,174@13,101@16,109@21,325@25,138@31,194@39,247@45,1"
    "71@53,212@64;94:95@1,122@1,180@1,180@8,174@13,101@16,109@21,325@25,138@31,194@39,247@45,171@53,212@6"
    "4;95:33@1,103@1,20@8,88@12,106@19,99@23,225@30,201@34,21@41,231@45,328@52,38@56;96:1@1,95@1,50@7,93@"
    "11,29@17,139@21,96@27,94@31,244@37,207@41,248@47;97:171@1,1@1,95@1,50@1,93@1,50@7,93@11,29@17,139@21"
    ",96@29,94@35,244@43,207@49,248@57;98:145@1,43@5,11@12,106@16,341@23,23@27,12@34,182@38,152@45,175@49"
    ";99:232@1,145@1,43@1,11@1,106@1,43@5,11@12,106@16,341@23,23@27,12@38,182@42,152@57,175@65;100:268@1,"
    "33@1,103@8,49@15,209@21,120@27,205@32,113@37,129@42,153@46,243@49;101:268@1,33@1,103@1,49@1,103@8,49"
    "@15,209@21,120@27,205@34,113@41,129@48,153@54,243@59;102:140@1,253@1,95@1,115@7,73@13,93@19,78@25,77"
    "@31,79@37,76@43;103:140@1,95@1,93@1,23@19,121@31;104:45@1,39@5,125@9,29@13,43@17,116@21,155@25,99@29"
    ",206@33,37@37,198@41,38@45;105:45@1,39@1,125@1,29@1,39@5,125@9,29@13,43@17,116@21,155@25,99@32,206@3"
    "9,37@46,198@53,38@61;106:279@1,24@1,96@6,27@11,26@16,280@20,116@21,136@26,170@31,193@36,203@41,25@46"
    ",179@51;107:279@1,4@1,97@7,228@13,183@20,9@26,8@26,7@26,327@32,5@38,197@44,68@50;108:122@1,48@7,111@"
    "12,282@18,23@23,35@29,50@34,21@40,103@45,287@51;109:139@1,33@1,123@9,120@17,124@21,108@25,114@33,153"
    "@41,194@45,262@49;110:139@1,33@1,123@1,120@1,123@9,120@17,124@21,108@25,114@33,153@44,194@51,262@58;"
    "111:30@1,39@1,23@10,31@15,184@24,350@29,32@38,36@43,89@52,224@57;112:30@1,39@1,23@1,31@1,23@10,31@15"
    ",184@24,350@29,32@38,36@46,89@58,224@66;113:1@1,45@1,39@5,287@9,135@13,3@17,107@23,47@29,121@35,111@"
    "41,113@49,38@57;114:275@1,132@1,79@4,71@10,74@13,77@19,22@22,20@28,72@31,78@37,21@40,321@46;115:4@1,"
    "43@1,44@7,39@13,252@19,5@25,99@31,203@37,146@43,179@49;116:145@1,108@8,43@15,55@22,239@29,97@36,56@4"
    "3,349@50;117:145@1,108@1,43@1,55@1,108@8,43@15,55@22,239@29,97@40,56@51,349@62;118:64@1,39@1,346@1,4"
    "8@10,30@15,175@24,31@29,127@38,32@43,97@52,224@57;119:64@1,39@1,346@1,48@1,48@10,30@15,175@24,31@29,"
    "127@41,32@49,97@61,224@69;120:33@1,106@1,55@6,229@10,105@15,293@19,129@24,61@28,107@33,113@37,322@42"
    ",56@46;121:55@1,229@1,105@1,129@1,109@33;122:112@1,93@5,164@8,96@12,3@15,113@19,115@19,345@22,227@26"
    ",60@29,278@33,271@36,272@40,94@43,226@47,219@50;123:98@1,43@1,116@6,228@11,206@16,97@21,17@26,163@31"
    ",14@36,104@41,210@46;124:1@1,122@1,142@1,181@1,142@9,181@13,3@21,8@25,212@35,313@41,34@51,195@57,59@"
    "67;125:98@1,43@1,9@1,9@9,113@17,129@25,103@36,85@47,87@58;126:52@1,43@1,123@1,7@1,43@7,123@13,7@19,1"
    "08@25,241@33,53@41,109@49,126@57;127:11@1,116@1,20@7,69@13,106@19,279@25,280@31,12@37,66@43,14@49;12"
    "8:33@1,39@1,99@4,30@8,184@13,228@19,207@26,156@34,37@43,36@53;129:150@1,33@15,175@30;130:37@1,44@20,"
    "82@25,43@30,239@35,56@40,240@45,349@50,63@55;131:55@1,45@1,47@1,54@7,34@13,109@19,195@25,58@31,240@3"
    "7,219@43,56@49,329@55;132:144@1;133:33@1,39@1,270@1,28@8,45@16,98@23,44@30,226@36,36@42;134:33@1,39@"
    "1,270@1,28@8,55@16,98@23,44@30,62@36,114@42,151@47,56@52;135:33@1,39@1,270@1,28@8,84@16,98@23,24@30,"
    "42@36,86@42,97@47,87@52;136:33@1,39@1,270@1,28@8,52@16,98@23,44@30,83@36,123@42,43@47,53@52;137:176@"
    "1,33@1,160@1,97@9,60@12,105@20,159@24,199@32,161@36,278@44,192@48;138:132@1,110@1,44@13,55@19,341@25"
    ",43@31,182@37,321@43,246@49,56@55;139:132@1,110@1,44@1,55@1,44@13,55@19,341@25,43@31,182@37,131@40,3"
    "21@46,246@55,56@65;140:10@1,106@1,71@13,43@19,341@25,28@31,203@37,319@43,72@49,246@55;141:210@1,10@1"
    ",106@1,71@1,43@1,71@13,43@19,341@25,28@31,203@37,163@40,319@46,72@55,246@65;142:17@1,97@8,44@15,48@2"
    "2,246@29,184@36,36@43,63@50;143:33@1,133@5,111@9,187@13,29@17,281@21,156@25,173@29,34@33,214@37,335@"
    "41,343@45,205@49,63@53;144:16@1,181@1,54@13,97@25,170@37,58@49,115@61,59@73,329@85;145:64@1,84@1,86@"
    "13,97@25,197@37,65@49,268@61,113@73,87@85;146:17@1,52@1,83@13,97@25,203@37,53@49,219@61,257@73,143@8"
    "5;147:35@1,43@1,86@8,239@15,82@22,21@29,97@36,219@43,200@50,63@57;148:35@1,43@1,86@1,239@1,86@8,239@"
    "15,82@22,21@29,97@38,219@47,200@56,63@65;149:35@1,43@1,86@1,239@1,86@8,239@15,82@22,21@29,97@38,219@"
    "47,17@55,200@61,63@75;150:93@1,50@1,112@11,54@22,129@33,105@44,219@55,94@66,244@77,248@88,133@99;151"
    ":1@1,144@10,5@20,118@30,94@40,246@50;152:33@1,45@1,75@8,115@12,77@15,235@22,34@29,113@36,219@43,76@5"
    "0;153:33@1,45@1,75@1,115@1,75@8,115@12,77@15,235@23,34@31,113@39,219@47,76@55;154:33@1,45@1,75@1,115"
    "@1,75@8,115@12,77@15,235@23,34@31,113@41,219@51,76@61;155:33@1,43@1,108@6,52@12,98@19,172@27,129@36,"
    "53@46;156:33@1,43@1,108@1,108@6,52@12,98@21,172@31,129@42,53@54;157:33@1,43@1,108@1,52@1,108@6,52@12"
    ",98@21,172@31,129@45,53@60;158:10@1,43@1,99@7,55@13,44@20,184@27,163@35,103@43,56@52;159:10@1,43@1,9"
    "9@1,99@7,55@13,44@21,184@28,163@37,103@45,56@55;160:10@1,43@1,99@1,55@1,99@7,55@13,44@21,184@28,163@"
    "38,103@47,56@58;161:10@1,111@4,98@7,154@12,270@17,21@24,266@31,156@40,133@49;162:10@1,111@1,98@1,111"
    "@4,98@7,154@12,270@19,21@28,266@37,156@48,133@59;163:33@1,45@1,193@6,64@11,95@16,115@22,36@28,93@34,"
    "138@48;164:33@1,45@1,193@1,64@1,193@6,64@11,95@16,115@25,36@33,93@41,138@57;165:33@1,48@8,4@15,113@2"
    "2,115@22,219@22,226@29,129@36,97@43,38@50;166:33@1,48@1,48@8,4@15,113@24,115@24,219@24,226@33,129@42"
    ",97@51,38@60;167:40@1,81@1,184@6,132@11,101@17,141@23,154@30,169@37,97@45,94@53;168:40@1,81@1,184@1,"
    "132@1,184@6,132@11,101@17,141@25,154@34,169@43,97@53,94@63;169:103@1,141@1,310@1,48@1,310@6,48@11,44"
    "@16,17@21,109@28,314@35,212@42,305@49,114@56;170:145@1,86@1,48@5,175@13,55@17,209@25,109@29,36@37,56"
    "@41,268@49;171:145@1,86@1,48@1,48@5,175@13,55@17,209@25,109@32,36@43,56@50,268@61;172:84@1,204@1,39@"
    "6,86@8,186@11;173:1@1,204@1,227@4,47@8,186@13,345@17;174:47@1,204@1,111@4,1@9,186@14;175:45@1,204@1,"
    "118@4,186@9,281@13,227@17,246@21,266@25,273@29,219@33,38@37,226@41;176:345@1,45@1,204@1,118@1,186@1,"
    "118@4,186@9,281@13,227@17,246@21,266@25,273@29,219@33,38@37,226@41;177:64@1,43@1,101@10,100@20,273@3"
    "0,248@30,109@40,94@50;178:64@1,43@1,101@10,100@20,273@35,248@35,109@50,94@65;179:33@1,45@1,84@9,86@1"
    "6,178@23,113@30,87@37;180:33@1,45@1,84@1,84@9,86@18,178@27,113@36,87@45;181:33@1,45@1,84@1,86@1,84@9"
    ",86@18,178@27,9@30,113@42,87@57;182:71@1,230@1,78@1,345@1,80@44,76@55;183:33@1,111@3,39@6,55@10,205@"
    "15,61@21,38@28,240@36,56@45;184:33@1,111@1,39@1,55@1,111@3,39@6,55@10,205@15,61@24,38@34,240@45,56@5"
    "7;185:88@1,102@1,175@9,67@17,157@25,335@33,185@41,21@49,38@57;186:55@1,95@1,3@1,195@1,195@35,207@51;"
    "187:150@1,235@5,39@5,33@10,77@13,78@15,79@17,73@20,178@25,72@30;188:150@1,235@1,39@1,33@1,235@5,39@5"
    ",33@10,77@13,78@15,79@17,73@22,178@29,72@36;189:150@1,235@1,39@1,33@1,235@5,39@5,33@10,77@13,78@15,7"
    "9@17,73@22,178@33,72@44;190:10@1,39@1,28@6,310@13,226@18,321@25,154@31,129@38,103@43,97@50;191:71@1,"
    "74@6,72@13,275@18,283@25,241@30,235@37,202@42;192:71@1,1@1,74@6,75@13,275@18,331@25,241@30,80@37,76@"
    "42;193:33@1,193@1,98@6,104@12,49@17,95@23,197@28,253@34,17@39,48@45,103@50;194:55@1,39@1,21@11,341@1"
    "6,133@21,281@31,89@36,240@41,54@51,114@51;195:55@1,39@1,21@11,341@16,133@23,281@35,89@42,240@49,54@6"
    "1,114@61;196:33@1,39@1,270@1,28@8,93@16,98@23,129@30,60@36,244@42,94@47,234@52;197:33@1,39@1,270@1,2"
    "8@8,228@16,98@23,109@30,185@36,212@42,103@47,236@52;198:64@1,310@9,228@14,114@22,101@27,185@35,269@4"
    "0,212@48;199:174@1,281@1,33@1,45@6,55@13,93@17,50@24,29@29,207@36,94@40,244@47;200:45@1,149@1,180@6,"
    "310@11,109@17,212@23,60@30,220@37,195@45,288@53;201:237@1;202:68@1,243@1,219@1,194@1;203:33@1,45@1,3"
    "10@7,93@13,23@19,316@25,97@31,226@37,60@43,242@49;204:33@1,182@1,120@8,36@15,229@22,117@29,153@36,19"
    "1@43,38@50;205:33@1,182@1,120@1,120@8,36@15,229@22,117@29,192@31,153@39,191@49,38@59;206:99@1,111@4,"
    "281@11,137@14,205@21,180@24,228@31,103@34,36@41,175@44,283@51;207:40@1,28@6,106@13,98@20,185@28,163@"
    "36,103@44,12@52;208:33@1,103@1,20@8,88@12,106@19,99@23,225@30,201@34,21@41,231@45,242@52,38@56;209:3"
    "3@1,184@1,39@4,204@8,44@13,122@19,46@26,99@34,36@43,242@53;210:33@1,184@1,39@4,204@8,44@13,122@19,46"
    "@28,99@38,36@49,242@61;211:191@1,33@1,40@1,106@9,107@9,55@13,42@21,279@25,36@33,56@37,194@45;212:98@"
    "1,43@1,116@6,228@11,206@16,97@21,232@26,163@31,14@36,334@41,210@46;213:132@1,110@1,35@9,227@14,219@2"
    "3,117@28,156@37;214:33@1,43@1,30@6,203@11,31@17,280@23,68@30,36@37,179@45,224@53;215:10@1,43@1,269@1"
    ",98@8,103@15,185@22,154@29,97@36,196@43,163@50,251@57,232@64;216:10@1,43@1,122@7,154@13,313@19,185@2"
    "5,156@31,163@37,173@43,37@49;217:10@1,43@1,122@1,154@1,122@7,154@13,313@19,185@25,156@31,163@37,173@"
    "43,37@49;218:281@1,123@1,52@8,88@15,106@22,133@29,53@36,157@43,34@50;219:281@1,123@1,52@1,88@1,52@8,"
    "88@15,106@22,133@29,53@36,157@48,34@60;220:33@1,316@1,181@10,203@19,36@28,54@37,59@46,133@55;221:30@"
    "1,316@1,181@1,203@1,181@10,203@19,36@28,31@33,54@42,59@56,133@70;222:33@1,106@6,145@12,105@17,287@17"
    ",61@23,131@28,350@34,243@39,246@45;223:55@1,199@11,60@22,62@22,61@22,116@33,58@44,63@55;224:55@1,132"
    "@11,60@22,62@22,61@22,190@25,116@38,58@54,63@70;225:217@1;226:33@1,145@1,48@8,61@15,36@22,97@29,17@3"
    "6,352@43,109@50;227:43@1,64@1,28@10,129@13,97@16,31@26,314@29,211@32,191@42,319@45;228:43@1,52@1,336"
    "@7,123@13,46@19,44@25,316@31,185@37,53@43,242@49;229:43@1,52@1,336@1,336@7,123@13,46@19,44@27,316@35"
    ",185@43,53@51,242@59;230:145@1,108@1,43@1,55@1,108@8,43@15,55@22,239@29,97@40,56@51,349@62;231:316@1"
    ",33@1,45@1,111@9,175@17,36@25,205@33,203@41,38@49;232:316@1,30@1,45@1,111@9,175@17,31@25,205@33,229@"
    "41,89@49;233:176@1,33@1,160@1,97@9,60@12,105@20,111@24,199@32,161@36,278@44,192@48;234:33@1,43@7,310"
    "@11,95@17,23@21,28@27,272@31,36@37,109@41,347@47;235:166@1,166@11,166@21,166@31,166@41,166@51,166@61"
    ",166@71,166@81,166@91;236:33@1;237:279@1,27@1,116@7,228@13,98@19,167@20,229@25,68@31,97@37,197@43,28"
    "3@49;238:1@1,122@1,186@9,181@13,93@21,47@25,212@33,313@37,94@45,195@49,59@57;239:98@1,43@1,9@9,113@1"
    "7,129@25,103@33,85@41,87@49;240:52@1,43@7,123@13,7@19,108@25,241@31,53@37,109@43,126@49;241:33@1,45@"
    "4,111@8,23@13,208@19,117@26,205@34,34@43,215@53;242:1@1,45@1,39@4,287@7,135@10,3@13,107@18,47@23,121"
    "@28,111@33,113@40,38@47;243:44@1,43@1,84@11,46@21,98@31,209@41,115@51,242@61,87@71,347@81;244:44@1,4"
    "3@1,52@11,46@21,83@31,23@41,53@51,207@61,126@71,347@81;245:44@1,43@1,61@11,240@21,16@31,62@41,54@51,"
    "243@61,56@71,347@81;246:44@1,43@1,201@8,103@15,157@22,37@29,184@36,242@43,89@50,63@57;247:44@1,43@1,"
    "201@1,103@1,201@8,103@15,157@22,37@29,184@38,242@47,89@56,63@65;248:44@1,43@1,201@1,103@1,201@8,103@"
    "15,157@22,37@29,184@38,242@47,89@61,63@75;249:18@1,219@11,16@22,105@33,56@44,240@55,129@66,177@77,24"
    "6@88,248@99;250:18@1,219@11,16@22,105@33,126@44,241@55,129@66,221@77,246@88,248@99;251:73@1,93@1,105"
    "@1,215@1,219@10,246@20,248@30,226@40,195@50;252:1@1,43@1,71@6,98@11,228@16,103@21,72@26,97@31,21@36,"
    "197@41,202@46;253:1@1,43@1,71@1,98@1,71@6,98@11,210@16,228@17,103@23,348@29,97@35,21@41,197@47,206@5"
    "3;254:1@1,43@1,71@1,98@1,71@6,98@11,210@16,228@17,103@23,348@29,97@35,21@43,197@51,206@59;255:10@1,4"
    "5@1,116@7,52@10,64@16,28@19,83@25,98@28,163@34,119@37,53@43;256:10@1,45@1,116@1,52@1,116@7,52@13,24@"
    "16,64@17,28@21,339@28,98@32,163@39,119@43,327@50;257:7@1,10@1,45@1,116@1,52@1,116@7,52@13,24@16,64@1"
    "7,28@21,339@28,98@32,299@36,163@42,119@49,327@59;258:33@1,45@1,189@6,55@10,117@15,193@19,300@24,36@2"
    "8,250@33,182@37,56@42,283@46;259:33@1,45@1,189@1,55@1,189@6,55@10,117@15,341@16,193@20,300@25,36@31,"
    "330@37,182@42,89@46,283@53;260:33@1,45@1,189@1,55@1,189@6,55@10,117@15,341@16,193@20,300@25,36@31,33"
    "0@39,182@46,89@52,283@61;261:33@1,336@5,28@9,44@13,316@17,46@21,207@25,184@29,36@33,269@37,242@41,16"
    "8@45;262:33@1,336@1,28@1,44@1,336@5,28@9,44@13,316@17,46@22,207@27,184@32,36@37,269@42,242@47,168@52"
    ";263:33@1,45@1,39@5,29@9,28@13,316@17,300@21,42@25,343@29,175@33,156@37,187@41;264:33@1,45@1,39@1,29"
    "@1,39@5,29@9,28@13,316@17,300@23,154@29,343@35,163@41,156@47,187@53;265:33@1,81@1,40@5;266:106@1,106"
    "@7;267:71@1,71@10,16@13,78@17,234@20,72@24,18@27,213@31,318@34,202@38;268:106@1,106@7;269:93@1,93@10"
    ",16@13,182@17,236@20,60@24,18@27,113@31,318@34,92@38;270:310@1,45@3,71@7,267@13,54@21,240@31,72@43;2"
    "71:310@1,45@3,71@7,267@13,252@19,154@25,346@31,168@37,253@43,56@49;272:310@1,45@1,71@1,267@1;273:117"
    "@1,106@3,74@7,267@13,235@21,241@31,153@43;274:1@1,106@3,74@7,267@13,252@19,259@25,185@31,13@37,207@4"
    "3,326@49;275:1@1,106@1,74@1,267@1;276:64@1,45@1,116@4,98@8,17@13,104@19,283@26,332@34,97@43;277:64@1"
    ",45@1,116@1,98@1,116@4,98@8,17@13,104@19,283@28,332@38,97@49;278:45@1,55@1,48@7,17@13,54@21,98@31,22"
    "8@43,97@55;279:45@1,55@1,346@1,17@1,55@3,48@7,17@13,54@21,182@25,254@33,256@33,255@47,56@61;280:45@1"
    ",93@6,104@11,100@16,347@21,94@26,286@31,248@36,95@41,138@46;281:345@1,45@1,93@1,104@1,100@1,93@6,104"
    "@11,100@16,347@21,94@26,286@33,248@40,95@47,138@54;282:45@1,93@1,104@1,100@1,93@6,104@11,100@16,347@"
    "21,94@26,286@33,248@42,95@51,138@60;283:145@1,98@7,230@13,346@19,61@25,97@31,54@37,114@37;284:145@1,"
    "98@1,230@1,346@1,98@7,230@13,346@19,16@26,184@33,78@40,318@47,18@53;285:71@1,33@4,78@7,73@10,72@16,2"
    "9@22,77@28,74@36,202@45,147@54;286:71@1,33@1,78@1,73@1,33@4,78@7,73@10,72@16,29@22,183@23,68@28,327@"
    "36,170@45,223@54;287:10@1,281@1,227@7,303@13,185@19,133@25,343@31,68@37,175@43;288:10@1,116@1,227@1,"
    "253@1,227@7,253@13,154@19,203@25,163@31,68@37,264@43,179@49;289:10@1,281@1,227@1,303@1,227@7,303@13,"
    "185@19,133@25,343@31,207@36,68@37,175@43;290:10@1,106@1,141@5,28@9,154@14,170@19,206@25,189@31,232@3"
    "8,91@45;291:10@1,106@1,141@1,28@1,141@5,28@9,154@14,170@19,104@20,210@20,103@20,14@25,163@31,97@38,2"
    "26@45;292:10@1,106@1,141@5,28@9,154@14,170@19,180@25,109@31,247@38,288@45;293:1@1,253@5,310@11,336@1"
    "5,48@21,23@25,103@31,46@35,156@41,214@41,304@45;294:1@1,253@1,310@1,336@1,253@5,310@11,336@15,48@23,"
    "23@29,103@37,46@43,156@51,214@51,304@57;295:1@1,253@1,310@1,336@1,253@5,310@11,336@15,48@23,23@29,10"
    "3@37,63@40,46@45,156@55,214@55,304@63;296:33@1,116@1,28@4,292@10,233@13,252@19,18@22,282@28,265@31,1"
    "87@37,203@40,69@46,179@49;297:33@1,116@1,28@1,292@1,28@4,292@10,233@13,252@19,18@22,282@29,265@33,18"
    "7@40,203@44,69@51,179@55;298:150@1,204@3,39@6,145@10,21@15,55@21;299:33@1,106@7,88@13,335@16,86@22,1"
    "57@28,201@31,156@37,192@43,199@46;300:45@1,33@1,39@3,213@7,47@13,3@15,274@19,204@25,185@27,343@31,21"
    "5@37,38@39;301:45@1,213@1,47@1,3@1;302:43@1,10@1,193@5,101@9,310@13,154@17,252@21,197@25,185@29,282@"
    "33,109@37,247@41,212@45;303:310@1,313@6,44@11,230@16,11@21,185@26,226@31,242@36,334@41,254@46,256@46"
    ",255@46;304:33@1,106@4,189@7,29@10,232@13,334@17,46@21,36@25,231@29,182@34,319@39,38@44;305:33@1,106"
    "@1,189@1,29@1,106@4,189@7,29@10,232@13,334@17,46@21,36@25,231@29,182@37,319@45,38@53;306:33@1,106@1,"
    "189@1,29@1,106@4,189@7,29@10,232@13,334@17,46@21,36@25,231@29,182@37,319@50,38@63;307:117@1,96@4,93@"
    "9,197@12,237@17,207@20,170@25,347@28,136@33,244@36,179@41,105@44;308:7@1,9@1,8@1,117@1,96@1,93@1,197"
    "@1,96@4,93@9,197@12,237@17,207@20,170@25,347@28,136@33,244@36,179@47,105@56;309:33@1,86@4,43@9,336@1"
    "2,98@17,209@20,316@25,46@28,44@33,87@36,268@41;310:33@1,86@1,43@1,336@1,86@4,43@9,336@12,98@17,209@2"
    "0,316@25,46@31,44@39,87@45,268@53;311:45@1,86@4,98@10,270@13,209@19,227@22,313@28,268@31,87@37,226@4"
    "0,97@47;312:45@1,86@4,98@10,270@13,209@19,227@22,204@28,268@31,87@37,226@40,97@47;313:33@1,109@5,104"
    "@9,236@13,98@17,294@21,324@25,182@29,270@33,38@37;314:33@1,230@5,204@9,236@13,98@17,273@21,227@25,26"
    "0@29,270@33,343@37;315:71@1,74@5,40@9,78@13,72@17,73@21,345@25,320@29,202@33,230@37,275@41,92@45,80@"
    "49,312@53,235@57;316:1@1,281@6,139@9,124@14,133@17,227@23,92@28,254@34,255@34,256@34,188@39;317:1@1,"
    "281@1,139@1,124@1,281@6,139@9,124@14,133@17,227@23,34@26,92@31,254@40,255@40,256@40,188@48;318:43@1,"
    "44@1,99@7,116@13,184@16,242@22,103@28,36@31,207@37,97@43;319:43@1,44@1,99@1,116@1,99@7,116@13,184@16"
    ",242@22,103@28,163@33,269@38,207@43,130@48,97@53;320:150@1,45@5,55@10,205@14,250@19,310@23,352@28,54"
    "@32,156@37,323@41,133@46,56@50;321:150@1,45@1,55@1,205@1,45@5,55@10,205@14,250@19,310@23,352@28,54@3"
    "2,156@37,323@44,133@52,56@59;322:45@1,33@1,52@11,222@19,116@25,36@29,133@31,89@35,53@41,38@49;323:45"
    "@1,33@1,52@1,222@1,52@11,222@19,116@25,36@29,133@31,157@33,89@37,284@45,90@55;324:52@1,123@4,174@7,1"
    "08@14,83@17,34@20,182@27,53@30,334@33,133@40,175@43,257@46;325:150@1,149@7,316@10,60@16,244@19,109@2"
    "5,277@28,94@34,156@37,173@37,340@43;326:150@1,149@1,316@1,60@1,149@7,316@10,60@16,244@19,109@25,277@"
    "28,94@37,156@43,173@43,340@55;327:33@1,253@5,185@12,60@16,95@23,146@27,298@34,244@38,38@45,175@49,37"
    "@56;328:44@1,28@9,185@17,328@25,242@33,91@41,201@49,63@57;329:44@1,28@1,185@1,328@1,28@9,185@17,328@"
    "25,242@33,225@35,103@41,201@49,63@57;330:44@1,28@1,185@1,328@1,28@9,185@17,328@25,242@33,225@35,103@"
    "41,201@53,63@65;331:40@1,43@1,71@5,74@9,73@13,28@17,42@21,275@25,185@29,191@33,302@37,178@41,201@45,"
    "194@49;332:279@1,40@1,43@1,71@1,74@1,71@5,74@9,73@13,28@17,42@21,275@25,185@29,191@35,302@41,178@47,"
    "201@53,194@59;333:64@1,45@1,310@8,47@11,31@18,219@21,54@28,36@31,119@38,287@41,195@48;334:64@1,45@1,"
    "310@1,47@1,310@8,47@11,31@18,219@21,54@28,36@31,225@35,349@40,287@45,195@54,143@59;335:10@1,43@4,98@"
    "7,14@10,210@13,163@19,228@25,306@31,269@37,197@46,206@55;336:35@1,122@7,44@10,342@16,103@19,137@25,2"
    "42@28,305@34,207@37,114@43;337:33@1,106@1,93@7,88@13,95@19,149@25,322@31,94@37,248@43,153@49;338:33@"
    "1,106@1,93@7,88@13,83@19,149@25,322@31,157@37,76@43,153@49;339:189@1,300@6,346@6,55@11,222@16,133@21"
    ",156@26,173@26,89@31,248@36,90@41;340:321@1,189@1,300@1,346@1,300@6,346@6,55@11,222@16,133@21,156@26"
    ",173@26,89@36,248@46,90@56;341:145@1,106@7,11@10,43@13,61@19,182@22,282@25,269@31,152@34,14@37,242@4"
    "3,12@46;342:145@1,106@1,11@1,43@1,106@7,11@10,43@13,61@19,182@22,282@25,269@33,152@38,14@43,242@51,1"
    "2@56;343:93@1,106@3,229@5,189@7,60@11,317@15,120@19,246@25,201@31,322@37,153@45;344:100@1,93@1,106@1"
    ",229@1,106@3,229@5,189@7,60@11,317@15,120@19,246@25,201@31,63@36,322@42,153@55;345:310@1,132@8,51@15"
    ",275@22,109@29,133@36,246@43,254@50,255@50,256@50;346:310@1,132@1,51@1,275@1,132@8,51@15,275@22,109@"
    "29,133@36,246@48,254@60,255@60,256@60;347:10@1,106@7,300@13,55@19,232@25,182@31,246@37,210@43,163@49"
    ",350@55;348:10@1,106@1,300@1,55@1,106@7,300@13,55@19,232@25,182@31,246@37,210@46,163@55,350@64;349:1"
    "50@1,33@15,175@30;350:55@1,35@5,346@10,287@15,352@20,239@25,105@30,240@35,56@40,213@45,219@50;351:33"
    "@1,55@10,52@10,181@10,240@20,241@20,258@20,311@30;352:168@1,39@1,310@1,122@1,10@1,20@4,185@7,154@12,"
    "60@17,103@24,163@31,164@40,246@49;353:282@1,103@8,101@13,174@20,180@25,261@32,185@37,247@44,289@49,2"
    "88@56;354:282@1,103@1,101@1,174@1,103@8,101@13,174@20,180@25,261@32,185@39,247@48,289@55,288@64;355:"
    "43@1,101@1,50@5,193@12,310@16,109@23,228@27,174@34,261@38,212@45,248@49;356:20@1,43@1,101@1,50@1,50@"
    "5,193@12,310@16,109@23,228@27,174@34,325@37,261@41,212@51,248@58;357:43@1,16@1,74@7,75@11,23@17,230@"
    "21,18@27,345@31,34@37,76@41,235@47;358:35@1,45@6,310@9,93@14,36@17,253@22,281@25,149@30,38@33,215@38"
    ",219@41,94@46;359:10@1,43@5,269@9,98@13,13@17,44@21,14@26,104@31,163@36,248@41,195@46;360:150@1,204@"
    "1,227@1,68@15,243@15,219@15,194@15;361:181@1,43@1,104@7,44@10,196@16,29@19,182@25,242@28,58@34,258@3"
    "7,59@43;362:181@1,43@1,104@1,44@1,104@7,44@10,196@16,29@19,182@25,242@28,58@34,258@42,59@53,329@61;3"
    "63:181@1,45@1,111@1,55@1,227@7,301@13,34@19,62@25,258@31,156@37,173@37,59@43,329@49;364:181@1,45@1,1"
    "11@1,55@1,227@7,301@13,34@19,62@25,258@31,156@39,173@39,59@47,329@55;365:181@1,45@1,111@1,55@1,227@7"
    ",301@13,34@19,62@25,258@31,156@39,173@39,59@50,329@61;366:128@1,55@1,250@1,334@1;367:250@1,44@8,103@"
    "15,352@22,184@29,242@36,226@43,56@50;368:250@1,93@8,97@15,352@22,133@29,94@36,226@43,56@50;369:33@1,"
    "106@1,55@8,317@15,281@22,36@29,300@36,246@43,156@50,38@57,56@64;370:33@1,204@4,55@12,97@16,36@24,213"
    "@28,186@36,175@40,219@48;371:99@1,44@5,43@9,29@17,116@21,52@25,225@33,184@37,242@41,337@49,38@53;372"
    ":99@1,44@1,43@1,29@1,44@5,43@9,29@17,116@21,52@25,182@30,225@38,184@47,242@56,337@69,38@78;373:99@1,"
    "44@1,43@1,29@1,44@5,43@9,29@17,116@21,52@25,182@30,225@38,184@47,19@50,242@61,337@79,38@93;374:36@1;"
    "375:36@1,93@20,232@20,184@26,228@32,94@38,334@44,309@50,97@56,63@62;376:36@1,93@1,232@1,184@1,93@20,"
    "232@20,184@26,228@32,94@38,334@44,309@55,97@66,63@77;377:153@1,88@9,174@17,276@25,246@33,334@41,192@"
    "49,199@57,63@65;378:153@1,196@9,174@17,276@25,246@33,133@41,192@49,199@57,63@65;379:153@1,232@9,174@"
    "17,276@25,246@33,334@41,133@41,192@49,199@57,63@65;380:149@1,273@5,270@10,219@15,225@20,346@25,287@3"
    "0,296@35,94@40,105@45,204@50;381:149@1,262@5,270@10,219@15,225@20,182@25,287@30,295@35,94@40,105@45,"
    "349@50;382:352@1,184@5,246@15,34@20,347@30,58@35,56@45,156@50,329@60,38@65,323@75;383:341@1,184@5,24"
    "6@15,163@20,339@30,89@35,126@45,156@50,90@60,76@65,284@75;384:239@1,184@5,246@15,337@20,349@30,242@3"
    "5,19@45,156@50,245@60,200@65,63@75;385:273@1,93@1,156@5,129@10,270@15,94@20,287@25,156@30,38@35,248@"
    "40,322@45,353@50;386:43@1,35@1,101@5,100@10,269@15,228@20,94@25,276@30,322@35,192@40,354@45,63@50")

LVL_LG_TEXT = (
    "0:33@1;1:33@1,45@4,73@7,22@10,77@15,79@15,75@20,230@25,74@32,235@39,76@46;2:33@1,45@1,73@1,45@4,73@7"
    ",22@10,77@15,79@15,75@22,230@29,74@38,235@47,76@56;3:33@1,45@1,73@1,22@1,45@4,73@7,22@10,77@15,79@15"
    ",75@22,230@29,74@41,235@53,76@65;4:10@1,45@1,52@7,232@13,108@19,184@25,53@31,163@37,82@43,83@49;5:10"
    "@1,45@1,52@1,52@7,232@13,108@20,184@27,53@34,163@41,82@48,83@55;6:257@1,10@1,45@1,52@1,232@1,52@7,23"
    "2@13,108@20,184@27,53@34,17@36,163@44,82@54,83@64;7:33@1,39@4,145@7,110@10,55@13,44@18,229@23,182@28"
    ",240@33,130@40,56@47;8:33@1,39@1,145@1,39@4,145@7,110@10,55@13,44@19,229@25,182@31,240@37,130@45,56@"
    "53;9:33@1,39@1,145@1,110@1,39@4,145@7,110@10,55@13,44@19,229@25,182@31,240@42,130@55,56@68;10:33@1,8"
    "1@1;11:106@1,106@7;12:93@1,93@10,77@13,78@14,79@15,48@18,18@23,16@28,60@34,219@40,318@47;13:40@1,81@"
    "1;14:106@1,106@7;15:31@1,31@10,116@15,41@20,99@25,228@30,42@35,97@40,283@45;16:33@1,28@5,16@9,98@13,"
    "18@19,17@25,297@31,97@39,119@47;17:33@1,28@1,16@1,28@5,16@9,98@13,18@20,17@27,297@34,97@43,119@52;18"
    ":33@1,28@1,16@1,98@1,28@5,16@9,98@13,18@20,17@27,297@34,97@48,119@62;19:33@1,39@1,98@7,158@13,116@20"
    ",228@27,162@34,283@41;20:33@1,39@1,98@1,98@7,158@13,184@20,228@30,162@40,283@50;21:64@1,45@1,43@7,31"
    "@13,228@19,332@25,119@31,65@37,97@43;22:64@1,45@1,43@1,31@1,43@7,31@13,228@26,119@32,65@40,97@47;23:"
    "35@1,43@1,40@8,44@13,137@20,103@25,51@32,254@37,256@37,255@37,114@44;24:35@1,43@1,40@1,44@1,40@8,44@"
    "13,137@20,103@28,51@38,254@46,256@46,255@46,114@56;25:84@1,45@1,39@6,86@8,98@11,104@15,21@20,85@26,9"
    "7@33,87@41,113@50;26:84@1,39@1,98@1,85@1;27:10@1,111@6,28@11,40@17,163@23,129@30,154@37,328@45,201@5"
    "3;28:10@1,111@1,28@1,111@6,28@11,40@17,163@24,129@33,154@42,328@52,201@62;29:45@1,10@1,39@8,24@12,40"
    "@17,44@20,270@23,154@30,260@38,242@47;30:45@1,10@1,39@8,24@12,40@18,44@22,270@26,154@34,260@43,242@5"
    "3;31:10@1,39@1,24@1,40@1,34@22,276@43;32:43@1,64@1,116@8,24@12,40@17,30@20,270@23,31@30,260@38,32@47"
    ";33:43@1,64@1,116@8,24@12,40@18,30@22,270@26,31@34,260@43,32@53;34:64@1,116@1,24@1,40@1,37@22,224@43"
    ";35:1@1,45@1,227@5,47@9,3@13,266@17,107@21,111@25,118@29,322@33,236@37,113@41,309@45;36:47@1,3@1,107"
    "@1,118@1;37:52@1,39@5,46@9,98@13,261@17,109@21,286@25,53@29,219@33,288@37,83@41;38:52@1,98@1,109@1,2"
    "19@1,83@45;39:47@1,111@4,1@9,50@14,205@19,3@24,156@29,34@34,102@39,304@44,38@49;40:47@1,50@1,111@1,3"
    "@1;41:141@1,310@6,48@11,44@16,17@21,109@26,314@31,212@36,305@41,114@46;42:103@1,141@1,310@1,48@1,310"
    "@6,48@11,44@16,17@21,109@28,314@35,212@42,305@49,114@56;43:71@1,230@7,77@14,78@16,79@18,51@23,236@32"
    ",80@39;44:71@1,230@1,77@1,230@7,77@14,78@16,79@18,51@24,236@35,80@44;45:71@1,312@1,78@1,72@1,80@44;4"
    "6:10@1,78@7,77@13,141@19,147@25,163@31,74@37,202@43,312@49;47:10@1,78@1,77@1,78@7,77@13,141@19,147@2"
    "7,163@35,74@43,202@51,312@59;48:33@1,50@1,193@1,48@9,93@17,77@20,141@25,78@28,60@33,79@36,94@41;49:3"
    "18@1,33@1,50@1,193@1,48@1,48@9,93@17,77@20,141@25,78@28,16@31,60@36,79@42,94@52;50:28@1,10@1,45@5,22"
    "2@9,91@17,154@21,189@25,163@33,89@41,90@49;51:161@1,28@1,10@1,45@1,45@5,222@9,91@17,154@21,189@25,32"
    "8@26,163@38,89@51,90@64;52:10@1,45@1,44@10,6@18,185@25,103@31,154@36,163@40,252@43,207@45;53:10@1,45"
    "@1,44@1,44@10,6@18,185@25,103@34,154@42,163@49,252@55,207@61;54:346@1,10@1,39@5,50@10,93@16,103@23,2"
    "44@31,154@40,56@50;55:346@1,10@1,39@1,50@1,39@5,50@10,93@16,103@23,244@31,154@44,56@58;56:10@1,43@1,"
    "67@6,2@11,154@16,116@21,69@26,238@31,207@36,103@41,37@46;57:10@1,43@1,67@1,99@1,67@6,2@11,154@16,116"
    "@21,69@26,99@28,238@35,207@44,103@53,37@62;58:44@1,46@1,52@7,43@13,316@19,36@25,172@31,270@37,97@43,"
    "53@49;59:44@1,46@1,52@1,316@1,245@49;60:145@1,95@7,55@13,3@19,240@25,34@31,187@37,56@43;61:145@1,95@"
    "1,55@1,95@7,55@13,3@19,240@27,34@35,187@43,56@51;62:55@1,95@1,3@1,66@1,66@35,170@51;63:100@1;64:100@"
    "1,134@1,93@1,93@16,50@18,60@21,115@23,105@25,248@30,272@33,94@36,271@43;65:100@1,134@1,93@1,93@16,50"
    "@18,60@21,115@23,105@25,248@30,347@33,94@36,271@43;66:67@1,43@1,116@7,2@13,69@19,193@22,279@25,233@3"
    "1,66@37,238@40,184@43,223@49;67:67@1,43@1,116@1,116@7,2@13,69@19,193@22,279@25,233@33,66@41,238@46,1"
    "84@51,223@59;68:67@1,43@1,116@1,116@7,2@13,69@19,193@22,279@25,233@33,66@41,238@46,184@51,223@59;69:"
    "22@1,74@6,35@11,79@15,77@17,78@19,51@23,230@30,75@37,21@45;70:22@1,74@1,35@1,74@6,35@11,79@15,77@17,"
    "78@19,51@24,230@33,75@42,21@54;71:254@1,255@1,256@1,22@1,79@1,230@1,75@1;72:40@1,48@6,132@12,51@19,6"
    "1@25,35@30,112@36,103@43,56@49;73:40@1,48@1,132@1,48@6,132@12,51@19,61@25,35@30,112@38,103@47,56@55;"
    "74:33@1,111@1,300@6,88@11,222@16,120@21,205@26,350@31,89@36,153@41,38@46;75:33@1,111@1,300@1,88@1,30"
    "0@6,88@11,222@16,120@21,205@29,350@37,89@45,153@53,38@62;76:33@1,111@1,300@1,88@1,300@6,88@11,222@16"
    ",120@21,205@29,350@37,89@45,153@53,38@62;77:98@1,45@5,39@9,52@14,23@19,83@25,36@31,97@38,340@45,126@"
    "53;78:98@1,45@1,39@1,52@1,45@5,39@9,52@14,23@19,83@25,36@31,97@38,31@40,340@50,126@63;79:174@1,281@1"
    ",33@1,45@6,55@13,93@17,50@24,29@29,133@36,94@40,244@47;80:174@1,281@1,33@1,45@1,45@6,55@13,93@17,50@"
    "24,29@29,133@36,110@37,94@44,244@55;81:319@1,33@1,84@6,48@11,49@16,86@21,209@26,199@32,129@38,103@44"
    ",192@50;82:319@1,33@1,84@1,48@1,84@6,48@11,49@16,86@21,209@26,199@35,161@44,103@53,192@62;83:64@1,28"
    "@6,43@11,31@16,282@21,210@26,14@31,97@36,163@41,206@46;84:64@1,45@1,228@9,31@13,161@21,99@25,253@33,"
    "65@37,97@45;85:64@1,45@1,228@1,31@1,228@9,31@13,161@21,99@25,253@38,65@47,97@60;86:29@1,45@9,196@17,"
    "62@21,156@29,36@37,58@41,219@49;87:324@1,29@1,45@1,196@1,62@1,45@9,196@17,62@21,156@29,329@34,36@42,"
    "58@51,219@64;88:139@1,1@1,106@4,50@8,124@13,107@19,103@26,151@34,188@43,262@53;89:139@1,1@1,106@1,10"
    "6@4,50@8,124@13,107@19,103@26,151@34,188@47,262@61;90:33@1,110@1,333@8,48@15,62@22,182@29,43@36,128@"
    "43,58@50;91:110@1,48@1,62@1,182@1,191@36,131@43;92:95@1,122@1,180@8,174@13,101@16,109@21,138@28,194@"
    "33,247@36,171@41,212@48;93:95@1,122@1,180@1,180@8,174@13,101@16,109@21,325@25,138@31,194@39,247@45,1"
    "71@53,212@64;94:95@1,122@1,180@1,180@8,174@13,101@16,109@21,325@25,138@31,194@39,247@45,171@53,212@6"
    "4;95:33@1,103@1,20@8,88@12,106@19,99@23,225@30,201@34,21@41,231@45,328@52,38@56;96:1@1,95@1,50@7,93@"
    "11,29@17,139@21,96@27,94@31,244@37,207@41,248@47;97:171@1,1@1,95@1,50@1,93@1,50@7,93@11,29@17,139@21"
    ",96@29,94@35,244@43,207@49,248@57;98:145@1,43@5,11@12,106@16,341@23,23@27,12@34,182@38,152@45,175@49"
    ";99:232@1,145@1,43@1,11@1,106@1,43@5,11@12,106@16,341@23,23@27,12@38,182@42,152@57,175@65;100:268@1,"
    "33@1,103@8,49@15,209@21,120@27,205@32,113@37,129@42,153@46,243@49;101:268@1,33@1,103@1,49@1,103@8,49"
    "@15,209@21,120@27,205@34,113@41,129@48,153@54,243@59;102:140@1,253@1,95@1,115@7,73@13,93@19,78@25,77"
    "@31,79@37,76@43;103:140@1,95@1,93@1,23@19,121@31;104:45@1,39@5,125@9,29@13,43@17,116@21,155@25,99@29"
    ",206@33,37@37,198@41,38@45;105:45@1,39@1,125@1,29@1,39@5,125@9,29@13,43@17,116@21,155@25,99@32,206@3"
    "9,37@46,198@53,38@61;106:279@1,24@1,96@6,27@11,26@16,280@20,116@21,136@26,170@31,193@36,203@41,25@46"
    ",179@51;107:279@1,4@1,97@7,228@13,183@20,9@26,8@26,7@26,327@32,5@38,197@44,68@50;108:122@1,48@7,111@"
    "12,282@18,23@23,35@29,50@34,21@40,103@45,287@51;109:139@1,33@1,123@9,120@17,124@21,108@25,114@33,153"
    "@41,194@45,262@49;110:139@1,33@1,123@1,120@1,123@9,120@17,124@21,108@25,114@33,153@44,194@51,262@58;"
    "111:30@1,39@1,23@10,31@15,184@24,350@29,32@38,36@43,89@52,224@57;112:30@1,39@1,23@1,31@1,23@10,31@15"
    ",184@24,350@29,32@38,36@46,89@58,224@66;113:1@1,45@1,39@5,287@9,135@13,3@17,107@23,47@29,121@35,111@"
    "41,113@49,38@57;114:275@1,132@1,79@4,71@10,74@13,77@19,22@22,20@28,72@31,78@37,21@40,321@46;115:4@1,"
    "43@1,44@7,39@13,252@19,5@25,99@31,203@37,146@43,179@49;116:145@1,108@8,43@15,55@22,239@29,97@36,56@4"
    "3,349@50;117:145@1,108@1,43@1,55@1,108@8,43@15,55@22,239@29,97@40,56@51,349@62;118:64@1,39@1,346@1,4"
    "8@10,30@15,175@24,31@29,127@38,32@43,97@52,224@57;119:64@1,39@1,346@1,48@1,48@10,30@15,175@24,31@29,"
    "127@41,32@49,97@61,224@69;120:33@1,106@1,55@6,229@10,105@15,293@19,129@24,61@28,107@33,113@37,322@42"
    ",56@46;121:55@1,229@1,105@1,129@1,109@33;122:112@1,93@5,164@8,96@12,3@15,113@19,115@19,345@22,227@26"
    ",60@29,278@33,271@36,272@40,94@43,226@47,219@50;123:98@1,43@1,116@6,228@11,206@16,97@21,17@26,163@31"
    ",14@36,104@41,210@46;124:1@1,122@1,142@1,181@1,142@9,181@13,3@21,8@25,212@35,313@41,34@51,195@57,59@"
    "67;125:98@1,43@1,9@1,9@9,113@17,129@25,103@36,85@47,87@58;126:52@1,43@1,123@1,7@1,43@7,123@13,7@19,1"
    "08@25,241@33,53@41,109@49,126@57;127:11@1,116@1,20@7,69@13,106@19,279@25,280@31,12@37,66@43,14@49;12"
    "8:33@1,39@1,99@4,30@8,184@13,228@19,207@26,156@34,37@43,36@53;129:150@1,33@15,175@30;130:37@1,44@20,"
    "82@25,43@30,239@35,56@40,240@45,349@50,63@55;131:55@1,45@1,47@1,54@7,34@13,109@19,195@25,58@31,240@3"
    "7,219@43,56@49,329@55;132:144@1;133:33@1,39@1,270@1,28@8,45@16,98@23,44@30,226@36,36@42;134:33@1,39@"
    "1,270@1,28@8,55@16,98@23,44@30,62@36,114@42,151@47,56@52;135:33@1,39@1,270@1,28@8,84@16,98@23,24@30,"
    "42@36,86@42,97@47,87@52;136:33@1,39@1,270@1,28@8,52@16,98@23,44@30,83@36,123@42,43@47,53@52;137:176@"
    "1,33@1,160@1,97@9,60@12,105@20,159@24,199@32,161@36,278@44,192@48;138:132@1,110@1,44@13,55@19,341@25"
    ",43@31,182@37,321@43,246@49,56@55;139:132@1,110@1,44@1,55@1,44@13,55@19,341@25,43@31,182@37,131@40,3"
    "21@46,246@55,56@65;140:10@1,106@1,71@13,43@19,341@25,28@31,203@37,319@43,72@49,246@55;141:210@1,10@1"
    ",106@1,71@1,43@1,71@13,43@19,341@25,28@31,203@37,163@40,319@46,72@55,246@65;142:17@1,97@8,44@15,48@2"
    "2,246@29,184@36,36@43,63@50;143:33@1,133@5,111@9,187@13,29@17,281@21,156@25,173@29,34@33,214@37,335@"
    "41,343@45,205@49,63@53;144:16@1,181@1,54@13,97@25,170@37,58@49,115@61,59@73,329@85;145:64@1,84@1,86@"
    "13,97@25,197@37,65@49,268@61,113@73,87@85;146:17@1,52@1,83@13,97@25,203@37,53@49,219@61,257@73,143@8"
    "5;147:35@1,43@1,86@8,239@15,82@22,21@29,97@36,219@43,200@50,63@57;148:35@1,43@1,86@1,239@1,86@8,239@"
    "15,82@22,21@29,97@38,219@47,200@56,63@65;149:35@1,43@1,86@1,239@1,86@8,239@15,82@22,21@29,97@38,219@"
    "47,17@55,200@61,63@75;150:93@1,50@1,112@11,54@22,129@33,105@44,219@55,94@66,244@77,248@88,133@99;151"
    ":1@1,144@10,5@20,118@30,94@40,246@50;152:33@1,45@1,75@8,115@12,77@15,235@22,34@29,113@36,219@43,76@5"
    "0;153:33@1,45@1,75@1,115@1,75@8,115@12,77@15,235@23,34@31,113@39,219@47,76@55;154:33@1,45@1,75@1,115"
    "@1,75@8,115@12,77@15,235@23,34@31,113@41,219@51,76@61;155:33@1,43@1,108@6,52@12,98@19,172@27,129@36,"
    "53@46;156:33@1,43@1,108@1,108@6,52@12,98@21,172@31,129@42,53@54;157:33@1,43@1,108@1,52@1,108@6,52@12"
    ",98@21,172@31,129@45,53@60;158:10@1,43@1,99@7,55@13,44@20,184@27,163@35,103@43,56@52;159:10@1,43@1,9"
    "9@1,99@7,55@13,44@21,184@28,163@37,103@45,56@55;160:10@1,43@1,99@1,55@1,99@7,55@13,44@21,184@28,163@"
    "38,103@47,56@58;161:10@1,111@4,98@7,154@12,270@17,21@24,266@31,156@40,133@49;162:10@1,111@1,98@1,111"
    "@4,98@7,154@12,270@19,21@28,266@37,156@48,133@59;163:33@1,45@1,193@6,64@11,95@16,115@22,36@28,93@34,"
    "138@48;164:33@1,45@1,193@1,64@1,193@6,64@11,95@16,115@25,36@33,93@41,138@57;165:33@1,48@8,4@15,113@2"
    "2,115@22,219@22,226@29,129@36,97@43,38@50;166:33@1,48@1,48@8,4@15,113@24,115@24,219@24,226@33,129@42"
    ",97@51,38@60;167:40@1,81@1,184@6,132@11,101@17,141@23,154@30,169@37,97@45,94@53;168:40@1,81@1,184@1,"
    "132@1,184@6,132@11,101@17,141@25,154@34,169@43,97@53,94@63;169:103@1,141@1,310@1,48@1,310@6,48@11,44"
    "@16,17@21,109@28,314@35,212@42,305@49,114@56;170:145@1,86@1,48@5,175@13,55@17,209@25,109@29,36@37,56"
    "@41,268@49;171:145@1,86@1,48@1,48@5,175@13,55@17,209@25,109@32,36@43,56@50,268@61;172:84@1,204@1,39@"
    "6,86@8,186@11;173:1@1,204@1,227@4,47@8,186@13,345@17;174:47@1,204@1,111@4,1@9,186@14;175:45@1,204@1,"
    "118@4,186@9,281@13,227@17,246@21,266@25,273@29,219@33,38@37,226@41;176:345@1,45@1,204@1,118@1,186@1,"
    "118@4,186@9,281@13,227@17,246@21,266@25,273@29,219@33,38@37,226@41;177:64@1,43@1,101@10,100@20,273@3"
    "0,248@30,109@40,94@50;178:64@1,43@1,101@10,100@20,273@35,248@35,109@50,94@65;179:33@1,45@1,84@9,86@1"
    "6,178@23,113@30,87@37;180:33@1,45@1,84@1,84@9,86@18,178@27,113@36,87@45;181:33@1,45@1,84@1,86@1,84@9"
    ",86@18,178@27,9@30,113@42,87@57;182:71@1,230@1,78@1,345@1,80@44,76@55;183:33@1,111@3,39@6,55@10,205@"
    "15,61@21,38@28,240@36,56@45;184:33@1,111@1,39@1,55@1,111@3,39@6,55@10,205@15,61@24,38@34,240@45,56@5"
    "7;185:88@1,102@1,175@9,67@17,157@25,335@33,185@41,21@49,38@57;186:55@1,95@1,3@1,195@1,195@35,207@51;"
    "187:150@1,235@5,39@5,33@10,77@13,78@15,79@17,73@20,178@25,72@30;188:150@1,235@1,39@1,33@1,235@5,39@5"
    ",33@10,77@13,78@15,79@17,73@22,178@29,72@36;189:150@1,235@1,39@1,33@1,235@5,39@5,33@10,77@13,78@15,7"
    "9@17,73@22,178@33,72@44;190:10@1,39@1,28@6,310@13,226@18,321@25,154@31,129@38,103@43,97@50;191:71@1,"
    "74@6,72@13,275@18,283@25,241@30,235@37,202@42;192:71@1,1@1,74@6,75@13,275@18,331@25,241@30,80@37,76@"
    "42;193:33@1,193@1,98@6,104@12,49@17,95@23,197@28,253@34,17@39,48@45,103@50;194:55@1,39@1,21@11,341@1"
    "6,133@21,281@31,89@36,240@41,54@51,114@51;195:55@1,39@1,21@11,341@16,133@23,281@35,89@42,240@49,54@6"
    "1,114@61;196:33@1,39@1,270@1,28@8,93@16,98@23,129@30,60@36,244@42,94@47,234@52;197:33@1,39@1,270@1,2"
    "8@8,228@16,98@23,109@30,185@36,212@42,103@47,236@52;198:64@1,310@9,228@14,114@22,101@27,185@35,269@4"
    "0,212@48;199:174@1,281@1,33@1,45@6,55@13,93@17,50@24,29@29,207@36,94@40,244@47;200:45@1,149@1,180@6,"
    "310@11,109@17,212@23,60@30,220@37,195@45,288@53;201:237@1;202:68@1,243@1,219@1,194@1;203:33@1,45@1,3"
    "10@7,93@13,23@19,316@25,97@31,226@37,60@43,242@49;204:33@1,182@1,120@8,36@15,229@22,117@29,153@36,19"
    "1@43,38@50;205:33@1,182@1,120@1,120@8,36@15,229@22,117@29,192@31,153@39,191@49,38@59;206:99@1,111@4,"
    "281@11,137@14,205@21,180@24,228@31,103@34,36@41,175@44,283@51;207:40@1,28@6,106@13,98@20,185@28,163@"
    "36,103@44,12@52;208:33@1,103@1,20@8,88@12,106@19,99@23,225@30,201@34,21@41,231@45,242@52,38@56;209:3"
    "3@1,184@1,39@4,204@8,44@13,122@19,46@26,99@34,36@43,242@53;210:33@1,184@1,39@4,204@8,44@13,122@19,46"
    "@28,99@38,36@49,242@61;211:191@1,33@1,40@1,106@9,107@9,55@13,42@21,279@25,36@33,56@37,194@45;212:98@"
    "1,43@1,116@6,228@11,206@16,97@21,232@26,163@31,14@36,334@41,210@46;213:132@1,110@1,35@9,227@14,219@2"
    "3,117@28,156@37;214:33@1,43@1,30@6,203@11,31@17,280@23,68@30,36@37,179@45,224@53;215:10@1,43@1,269@1"
    ",98@8,103@15,185@22,154@29,97@36,196@43,163@50,251@57,232@64;216:10@1,43@1,122@7,154@13,313@19,185@2"
    "5,156@31,163@37,173@43,37@49;217:10@1,43@1,122@1,154@1,122@7,154@13,313@19,185@25,156@31,163@37,173@"
    "43,37@49;218:281@1,123@1,52@8,88@15,106@22,133@29,53@36,157@43,34@50;219:281@1,123@1,52@1,88@1,52@8,"
    "88@15,106@22,133@29,53@36,157@48,34@60;220:33@1,316@1,181@10,203@19,36@28,54@37,59@46,133@55;221:30@"
    "1,316@1,181@1,203@1,181@10,203@19,36@28,31@33,54@42,59@56,133@70;222:33@1,106@6,145@12,105@17,287@17"
    ",61@23,131@28,350@34,243@39,246@45;223:55@1,199@11,60@22,62@22,61@22,116@33,58@44,63@55;224:55@1,132"
    "@11,60@22,62@22,61@22,190@25,116@38,58@54,63@70;225:217@1;226:33@1,145@1,48@8,61@15,36@22,97@29,17@3"
    "6,352@43,109@50;227:43@1,64@1,28@10,129@13,97@16,31@26,314@29,211@32,191@42,319@45;228:43@1,52@1,336"
    "@7,123@13,46@19,44@25,316@31,185@37,53@43,242@49;229:43@1,52@1,336@1,336@7,123@13,46@19,44@27,316@35"
    ",185@43,53@51,242@59;230:145@1,108@1,43@1,55@1,108@8,43@15,55@22,239@29,97@40,56@51,349@62;231:316@1"
    ",33@1,45@1,111@9,175@17,36@25,205@33,203@41,38@49;232:316@1,30@1,45@1,111@9,175@17,31@25,205@33,229@"
    "41,89@49;233:176@1,33@1,160@1,97@9,60@12,105@20,111@24,199@32,161@36,278@44,192@48;234:33@1,43@7,310"
    "@11,95@17,23@21,28@27,272@31,36@37,109@41,347@47;235:166@1,166@11,166@21,166@31,166@41,166@51,166@61"
    ",166@71,166@81,166@91;236:33@1;237:279@1,27@1,116@7,228@13,98@19,167@20,229@25,68@31,97@37,197@43,28"
    "3@49;238:1@1,122@1,186@9,181@13,93@21,47@25,212@33,313@37,94@45,195@49,59@57;239:98@1,43@1,9@9,113@1"
    "7,129@25,103@33,85@41,87@49;240:52@1,43@7,123@13,7@19,108@25,241@31,53@37,109@43,126@49;241:33@1,45@"
    "4,111@8,23@13,208@19,117@26,205@34,34@43,215@53;242:1@1,45@1,39@4,287@7,135@10,3@13,107@18,47@23,121"
    "@28,111@33,113@40,38@47;243:44@1,43@1,84@11,46@21,98@31,209@41,115@51,242@61,87@71,347@81;244:44@1,4"
    "3@1,52@11,46@21,83@31,23@41,53@51,207@61,126@71,347@81;245:44@1,43@1,61@11,240@21,16@31,62@41,54@51,"
    "243@61,56@71,347@81;246:44@1,43@1,201@8,103@15,157@22,37@29,184@36,242@43,89@50,63@57;247:44@1,43@1,"
    "201@1,103@1,201@8,103@15,157@22,37@29,184@38,242@47,89@56,63@65;248:44@1,43@1,201@1,103@1,201@8,103@"
    "15,157@22,37@29,184@38,242@47,89@61,63@75;249:18@1,219@11,16@22,105@33,56@44,240@55,129@66,177@77,24"
    "6@88,248@99;250:18@1,219@11,16@22,105@33,126@44,241@55,129@66,221@77,246@88,248@99;251:73@1,93@1,105"
    "@1,215@1,219@10,246@20,248@30,226@40,195@50;252:1@1,43@1,71@6,98@11,228@16,103@21,72@26,97@31,21@36,"
    "197@41,202@46;253:1@1,43@1,71@1,98@1,71@6,98@11,210@16,228@17,103@23,348@29,97@35,21@41,197@47,206@5"
    "3;254:1@1,43@1,71@1,98@1,71@6,98@11,210@16,228@17,103@23,348@29,97@35,21@43,197@51,206@59;255:10@1,4"
    "5@1,116@7,52@10,64@16,28@19,83@25,98@28,163@34,119@37,53@43;256:10@1,45@1,116@1,52@1,116@7,52@13,24@"
    "16,64@17,28@21,339@28,98@32,163@39,119@43,327@50;257:7@1,10@1,45@1,116@1,52@1,116@7,52@13,24@16,64@1"
    "7,28@21,339@28,98@32,299@36,163@42,119@49,327@59;258:33@1,45@1,189@6,55@10,117@15,193@19,300@24,36@2"
    "8,250@33,182@37,56@42,283@46;259:33@1,45@1,189@1,55@1,189@6,55@10,117@15,341@16,193@20,300@25,36@31,"
    "330@37,182@42,89@46,283@53;260:33@1,45@1,189@1,55@1,189@6,55@10,117@15,341@16,193@20,300@25,36@31,33"
    "0@39,182@46,89@52,283@61;261:33@1,336@5,28@9,44@13,316@17,46@21,207@25,184@29,36@33,269@37,242@41,16"
    "8@45;262:33@1,336@1,28@1,44@1,336@5,28@9,44@13,316@17,46@22,207@27,184@32,36@37,269@42,242@47,168@52"
    ";263:33@1,45@1,39@5,29@9,28@13,316@17,300@21,42@25,343@29,175@33,156@37,187@41;264:33@1,45@1,39@1,29"
    "@1,39@5,29@9,28@13,316@17,300@23,154@29,343@35,163@41,156@47,187@53;265:33@1,81@1,40@5;266:106@1,106"
    "@7;267:71@1,71@10,16@13,78@17,234@20,72@24,18@27,213@31,318@34,202@38;268:106@1,106@7;269:93@1,93@10"
    ",16@13,182@17,236@20,60@24,18@27,113@31,318@34,92@38;270:310@1,45@3,71@7,267@13,54@21,240@31,72@43;2"
    "71:310@1,45@3,71@7,267@13,252@19,154@25,346@31,168@37,253@43,56@49;272:310@1,45@1,71@1,267@1;273:117"
    "@1,106@3,74@7,267@13,235@21,241@31,153@43;274:1@1,106@3,74@7,267@13,252@19,259@25,185@31,13@37,207@4"
    "3,326@49;275:1@1,106@1,74@1,267@1;276:64@1,45@1,116@4,98@8,17@13,104@19,283@26,332@34,97@43;277:64@1"
    ",45@1,116@1,98@1,116@4,98@8,17@13,104@19,283@28,332@38,97@49;278:45@1,55@1,48@7,17@13,54@21,98@31,22"
    "8@43,97@55;279:45@1,55@1,346@1,17@1,55@3,48@7,17@13,54@21,182@25,254@33,256@33,255@47,56@61;280:45@1"
    ",93@6,104@11,100@16,347@21,94@26,286@31,248@36,95@41,138@46;281:345@1,45@1,93@1,104@1,100@1,93@6,104"
    "@11,100@16,347@21,94@26,286@33,248@40,95@47,138@54;282:45@1,93@1,104@1,100@1,93@6,104@11,100@16,347@"
    "21,94@26,286@33,248@42,95@51,138@60;283:145@1,98@7,230@13,346@19,61@25,97@31,54@37,114@37;284:145@1,"
    "98@1,230@1,346@1,98@7,230@13,346@19,16@26,184@33,78@40,318@47,18@53;285:71@1,33@4,78@7,73@10,72@16,2"
    "9@22,77@28,74@36,202@45,147@54;286:71@1,33@1,78@1,73@1,33@4,78@7,73@10,72@16,29@22,183@23,68@28,327@"
    "36,170@45,223@54;287:10@1,281@1,227@7,303@13,185@19,133@25,343@31,68@37,175@43;288:10@1,116@1,227@1,"
    "253@1,227@7,253@13,154@19,203@25,163@31,68@37,264@43,179@49;289:10@1,281@1,227@1,303@1,227@7,303@13,"
    "185@19,133@25,343@31,207@36,68@37,175@43;290:10@1,106@1,141@5,28@9,154@14,170@19,206@25,189@31,232@3"
    "8,91@45;291:10@1,106@1,141@1,28@1,141@5,28@9,154@14,170@19,104@20,210@20,103@20,14@25,163@31,97@38,2"
    "26@45;292:10@1,106@1,141@5,28@9,154@14,170@19,180@25,109@31,247@38,288@45;293:1@1,253@5,310@11,336@1"
    "5,48@21,23@25,103@31,46@35,156@41,214@41,304@45;294:1@1,253@1,310@1,336@1,253@5,310@11,336@15,48@23,"
    "23@29,103@37,46@43,156@51,214@51,304@57;295:1@1,253@1,310@1,336@1,253@5,310@11,336@15,48@23,23@29,10"
    "3@37,63@40,46@45,156@55,214@55,304@63;296:33@1,116@1,28@4,292@10,233@13,252@19,18@22,282@28,265@31,1"
    "87@37,203@40,69@46,179@49;297:33@1,116@1,28@1,292@1,28@4,292@10,233@13,252@19,18@22,282@29,265@33,18"
    "7@40,203@44,69@51,179@55;298:150@1,204@3,39@6,145@10,21@15,55@21;299:33@1,106@7,88@13,335@16,86@22,1"
    "57@28,201@31,156@37,192@43,199@46;300:45@1,33@1,39@3,213@7,47@13,3@15,274@19,204@25,185@27,343@31,21"
    "5@37,38@39;301:45@1,213@1,47@1,3@1;302:43@1,10@1,193@5,101@9,310@13,154@17,252@21,197@25,185@29,282@"
    "33,109@37,247@41,212@45;303:310@1,313@6,44@11,230@16,11@21,185@26,226@31,242@36,334@41,254@46,256@46"
    ",255@46;304:33@1,106@4,189@7,29@10,232@13,334@17,46@21,36@25,231@29,182@34,319@39,38@44;305:33@1,106"
    "@1,189@1,29@1,106@4,189@7,29@10,232@13,334@17,46@21,36@25,231@29,182@37,319@45,38@53;306:33@1,106@1,"
    "189@1,29@1,106@4,189@7,29@10,232@13,334@17,46@21,36@25,231@29,182@37,319@50,38@63;307:117@1,96@4,93@"
    "9,197@12,237@17,207@20,170@25,347@28,136@33,244@36,179@41,105@44;308:7@1,9@1,8@1,117@1,96@1,93@1,197"
    "@1,96@4,93@9,197@12,237@17,207@20,170@25,347@28,136@33,244@36,179@47,105@56;309:33@1,86@4,43@9,336@1"
    "2,98@17,209@20,316@25,46@28,44@33,87@36,268@41;310:33@1,86@1,43@1,336@1,86@4,43@9,336@12,98@17,209@2"
    "0,316@25,46@31,44@39,87@45,268@53;311:45@1,86@4,98@10,270@13,209@19,227@22,313@28,268@31,87@37,226@4"
    "0,97@47;312:45@1,86@4,98@10,270@13,209@19,227@22,204@28,268@31,87@37,226@40,97@47;313:33@1,109@5,104"
    "@9,236@13,98@17,294@21,324@25,182@29,270@33,38@37;314:33@1,230@5,204@9,236@13,98@17,273@21,227@25,26"
    "0@29,270@33,343@37;315:71@1,74@5,40@9,78@13,72@17,73@21,345@25,320@29,202@33,230@37,275@41,92@45,80@"
    "49,312@53,235@57;316:1@1,281@6,139@9,124@14,133@17,227@23,92@28,254@34,255@34,256@34,188@39;317:1@1,"
    "281@1,139@1,124@1,281@6,139@9,124@14,133@17,227@23,34@26,92@31,254@40,255@40,256@40,188@48;318:43@1,"
    "44@1,99@7,116@13,184@16,242@22,103@28,36@31,207@37,97@43;319:43@1,44@1,99@1,116@1,99@7,116@13,184@16"
    ",242@22,103@28,163@33,269@38,207@43,130@48,97@53;320:150@1,45@5,55@10,205@14,250@19,310@23,352@28,54"
    "@32,156@37,323@41,133@46,56@50;321:150@1,45@1,55@1,205@1,45@5,55@10,205@14,250@19,310@23,352@28,54@3"
    "2,156@37,323@44,133@52,56@59;322:45@1,33@1,52@11,222@19,116@25,36@29,133@31,89@35,53@41,38@49;323:45"
    "@1,33@1,52@1,222@1,52@11,222@19,116@25,36@29,133@31,157@33,89@37,284@45,90@55;324:52@1,123@4,174@7,1"
    "08@14,83@17,34@20,182@27,53@30,334@33,133@40,175@43,257@46;325:150@1,149@7,316@10,60@16,244@19,109@2"
    "5,277@28,94@34,156@37,173@37,340@43;326:150@1,149@1,316@1,60@1,149@7,316@10,60@16,244@19,109@25,277@"
    "28,94@37,156@43,173@43,340@55;327:33@1,253@5,185@12,60@16,95@23,146@27,298@34,244@38,38@45,175@49,37"
    "@56;328:44@1,28@9,185@17,328@25,242@33,91@41,201@49,63@57;329:44@1,28@1,185@1,328@1,28@9,185@17,328@"
    "25,242@33,225@35,103@41,201@49,63@57;330:44@1,28@1,185@1,328@1,28@9,185@17,328@25,242@33,225@35,103@"
    "41,201@53,63@65;331:40@1,43@1,71@5,74@9,73@13,28@17,42@21,275@25,185@29,191@33,302@37,178@41,201@45,"
    "194@49;332:279@1,40@1,43@1,71@1,74@1,71@5,74@9,73@13,28@17,42@21,275@25,185@29,191@35,302@41,178@47,"
    "201@53,194@59;333:64@1,45@1,310@8,47@11,31@18,219@21,54@28,36@31,119@38,287@41,195@48;334:64@1,45@1,"
    "310@1,47@1,310@8,47@11,31@18,219@21,54@28,36@31,225@35,349@40,287@45,195@54,143@59;335:10@1,43@4,98@"
    "7,14@10,210@13,163@19,228@25,306@31,269@37,197@46,206@55;336:35@1,122@7,44@10,342@16,103@19,137@25,2"
    "42@28,305@34,207@37,114@43;337:33@1,106@1,93@7,88@13,95@19,149@25,322@31,94@37,248@43,153@49;338:33@"
    "1,106@1,93@7,88@13,83@19,149@25,322@31,157@37,76@43,153@49;339:189@1,300@6,346@6,55@11,222@16,133@21"
    ",156@26,173@26,89@31,248@36,90@41;340:321@1,189@1,300@1,346@1,300@6,346@6,55@11,222@16,133@21,156@26"
    ",173@26,89@36,248@46,90@56;341:145@1,106@7,11@10,43@13,61@19,182@22,282@25,269@31,152@34,14@37,242@4"
    "3,12@46;342:145@1,106@1,11@1,43@1,106@7,11@10,43@13,61@19,182@22,282@25,269@33,152@38,14@43,242@51,1"
    "2@56;343:93@1,106@3,229@5,189@7,60@11,317@15,120@19,246@25,201@31,322@37,153@45;344:100@1,93@1,106@1"
    ",229@1,106@3,229@5,189@7,60@11,317@15,120@19,246@25,201@31,63@36,322@42,153@55;345:310@1,132@8,51@15"
    ",275@22,109@29,133@36,246@43,254@50,255@50,256@50;346:310@1,132@1,51@1,275@1,132@8,51@15,275@22,109@"
    "29,133@36,246@48,254@60,255@60,256@60;347:10@1,106@7,300@13,55@19,232@25,182@31,246@37,210@43,163@49"
    ",350@55;348:10@1,106@1,300@1,55@1,106@7,300@13,55@19,232@25,182@31,246@37,210@46,163@55,350@64;349:1"
    "50@1,33@15,175@30;350:55@1,35@5,346@10,287@15,352@20,239@25,105@30,240@35,56@40,213@45,219@50;351:33"
    "@1,55@10,52@10,181@10,240@20,241@20,258@20,311@30;352:168@1,39@1,310@1,122@1,10@1,20@4,185@7,154@12,"
    "60@17,103@24,163@31,164@40,246@49;353:282@1,103@8,101@13,174@20,180@25,261@32,185@37,247@44,289@49,2"
    "88@56;354:282@1,103@1,101@1,174@1,103@8,101@13,174@20,180@25,261@32,185@39,247@48,289@55,288@64;355:"
    "43@1,101@1,50@5,193@12,310@16,109@23,228@27,174@34,261@38,212@45,248@49;356:20@1,43@1,101@1,50@1,50@"
    "5,193@12,310@16,109@23,228@27,174@34,325@37,261@41,212@51,248@58;357:43@1,16@1,74@7,75@11,23@17,230@"
    "21,18@27,345@31,34@37,76@41,235@47;358:35@1,45@6,310@9,93@14,36@17,253@22,281@25,149@30,38@33,215@38"
    ",219@41,94@46;359:10@1,43@5,269@9,98@13,13@17,44@21,14@26,104@31,163@36,248@41,195@46;360:150@1,204@"
    "1,227@1,68@15,243@15,219@15,194@15;361:181@1,43@1,104@7,44@10,196@16,29@19,182@25,242@28,58@34,258@3"
    "7,59@43;362:181@1,43@1,104@1,44@1,104@7,44@10,196@16,29@19,182@25,242@28,58@34,258@42,59@53,329@61;3"
    "63:181@1,45@1,111@1,55@1,227@7,301@13,34@19,62@25,258@31,156@37,173@37,59@43,329@49;364:181@1,45@1,1"
    "11@1,55@1,227@7,301@13,34@19,62@25,258@31,156@39,173@39,59@47,329@55;365:181@1,45@1,111@1,55@1,227@7"
    ",301@13,34@19,62@25,258@31,156@39,173@39,59@50,329@61;366:128@1,55@1,250@1,334@1;367:250@1,44@8,103@"
    "15,352@22,184@29,242@36,226@43,56@50;368:250@1,93@8,97@15,352@22,133@29,94@36,226@43,56@50;369:33@1,"
    "106@1,55@8,317@15,281@22,36@29,300@36,246@43,156@50,38@57,56@64;370:33@1,204@4,55@12,97@16,36@24,213"
    "@28,186@36,175@40,219@48;371:99@1,44@5,43@9,29@17,116@21,52@25,225@33,184@37,242@41,337@49,38@53;372"
    ":99@1,44@1,43@1,29@1,44@5,43@9,29@17,116@21,52@25,182@30,225@38,184@47,242@56,337@69,38@78;373:99@1,"
    "44@1,43@1,29@1,44@5,43@9,29@17,116@21,52@25,182@30,225@38,184@47,19@50,242@61,337@79,38@93;374:36@1;"
    "375:36@1,93@20,232@20,184@26,228@32,94@38,334@44,309@50,97@56,63@62;376:36@1,93@1,232@1,184@1,93@20,"
    "232@20,184@26,228@32,94@38,334@44,309@55,97@66,63@77;377:153@1,88@9,174@17,276@25,246@33,334@41,192@"
    "49,199@57,63@65;378:153@1,196@9,174@17,276@25,246@33,133@41,192@49,199@57,63@65;379:153@1,232@9,174@"
    "17,276@25,246@33,334@41,133@41,192@49,199@57,63@65;380:149@1,273@5,270@10,219@15,225@20,346@25,287@3"
    "0,296@35,94@40,105@45,204@50;381:149@1,262@5,270@10,219@15,225@20,182@25,287@30,295@35,94@40,105@45,"
    "349@50;382:352@1,184@5,246@15,34@20,347@30,58@35,56@45,156@50,329@60,38@65,323@75;383:341@1,184@5,24"
    "6@15,163@20,339@30,89@35,126@45,156@50,90@60,76@65,284@75;384:239@1,184@5,246@15,337@20,349@30,242@3"
    "5,19@45,156@50,245@60,200@65,63@75;385:273@1,93@1,156@5,129@10,270@15,94@20,287@25,156@30,38@35,248@"
    "40,322@45,353@50;386:43@1,35@1,101@5,100@10,282@15,191@20,94@25,289@30,334@35,133@35,105@40,354@45,6"
    "8@50,243@50")

EGG3_TEXT = (
    "1:113,130,219,204,80,345,320,174;4:187,246,157,44,200,251,14,349;7:243,114,54,193,175,287,300,281;16"
    ":228,185,193,211,314;19:103,172,154,44,68,179,253,207;21:185,206,184,98,161,310,143;23:228,21,180,25"
    "1,305;27:175,219,68,229,157,232,14,306;29:48,50,36,116,204,68,251;32:68,50,48,36,133,93,251;37:185,9"
    "5,175,180,50,336,244,257;41:98,228,185,16,18,174;43:14,75,175,235,204,275;46:206,103,68,60,175,230,1"
    "13,228;48:226,103,202,324;50:185,103,246,228,251,253,157;52:180,204,95,133,244,274;54:95,60,193,113,"
    "248,94,238,287;56:157,193,96,68,179,251,279,265;58:34,219,242,37,83,336,257;60:54,150,61,114,170,346"
    ",301;63:227,112,282,7,9,8;66:113,96,27,227,265,68,157;69:14,227,115,235,141,275,345;72:62,243,229,11"
    "4,219,109;74:5,157,335;77:172,37,24,95,204,38;79:219,187,248,23,300,214,173;83:211,193,119,16,98,175"
    ",297,174;84:98,48,114,185,175,283;86:122,195,50,32,21,227,252,333;88:114,212,122,286,174,325,153;90:"
    "61,36,112,229,103,333;92:149,195,114,310,261,288,153;95:157,175,153,335;96:112,274,272,7,9,8;98:91,1"
    "14,133,175,21,282,14;102:235,236,115,246,244,275,174;104:157,246,187,103,130,195,14;108:187,222,34,1"
    "74,265,214,173,164;109:103,149,60,194,220,261;111:242,179,157,68,222,14,174,306;113:217,118,215,312,"
    "164;114:175,93,72,115,133,73,267;115:23,193,116,219,50,68,306,164;116:175,62,190,50,150,82,225;118:6"
    "0,114,56,214,300;122:248,95,102,244,252,271;123:68,219,226,13,179,113,203,318;127:31,175,206,185;131"
    ":193,164,321,287,349,174,214,32;133:204,175,203,174,321,273;138:61,62,21,48,114,157,191;140:61,62,22"
    "9,91,175,282,109;142:18,228,193,211,225,174;143:122,204,38,174,90,164;147:113,54,114,48,225,349;152:"
    "22,73,68,246,175,267,275,320;155:154,98,179,37,193,343,336,306;158:242,37,56,246,157,300,346,337;161"
    ":38,228,163,116,179,164,271,274;163:119,48,185,17,18,143,297;165:60,117,318;167:60,50,49,226,228,324"
    ";170:175,103,133;172:179,117,217,227,3,273,268;173:217,118,133,187,150,102,273,164;174:195,217,185,2"
    "73,313;175:217,119,64,193,248,164,244;177:114,65,98,185,211,244,297,287;179:36,34,219,103,115,316,26"
    "8;183:113,217,133,248,187,195,48,164;185:120;187:93,227,38,115,133,270,244;190:68,103,228,97,180,21,"
    "3,251;191:320,227,73,267,174,270;193:18,179,141,324,318;194:34,246,219,174,300,254,256,255;198:18,65"
    ",119,17,143,109,297,195;200:103,194,244,286;203:36,133,193,248,251,244,273,277;204:115,42,175,129,68"
    ",328;206:117,246,157,44,29,310,174;207:232,17,13,68,328;209:118,185,115,217,242,215,173,265;211:175,"
    "114,61,48,310;213:230;214:106,117,175,206;215:68,180,193,115,44,306,252;216:242,36,69,68,232,313,281"
    ",214;218:151,257;220:36,44,34,157,246,341,333,38;222:157,103,54,133,112,275,109,333;223:62,190,48,11"
    "4,103,86,350;225:62,98,248,150,229,301;226:239,56,114,21,300,157;227:65,228,18,143,174;228:83,99,228"
    ",68,180,179,251,261;231:116,34,246,173,68,90;234:180,50,44,207,244,326;236:229,136,183,170,270;238:9"
    "6,244,252,273,8;239:2,112,27,96,238,7,8;240:2,5,112,103,238,9;241:217,179,69,203,244,174,270,214;246"
    ":228,23,200,116,246,349,174;252:242,300,283,73,225,306;255:68,179,203,207,157,265;258:287,253,174,23"
    ",301,243;261:310,305,343,43,281;263:204,228,164,321,271;270:235,75,230,73,175,55;273:73,133,98,13,36"
    ",206;276:228,48,287,119,99,143;278:54,239,97,16,346;280:50,261,212,262,194;283:193,341,60,56,170;285"
    ":313,207,204,206,270;287:228,163,34,173,306,174,214;290:203,185,16,318;293:36,173,207,326,265;296:18"
    "5,197,193,270,238,279,223,68;298:227,47,287,21,321;299:222,205,153;300:270,244,253,313,273,226,164,3"
    "21;302:244,105,236;303:14,206,305,244,246,321;304:283,34,23,265;307:7,9,8,193,252,226,223;309:242,29"
    ",253,174,129;311:164,273;312:164,273;313:226,318,271;314:226,318,74;315:191,235,42,178;316:138,151,1"
    "23,220;318:56,38,37;320:38,37,207,173,214,174,90,321;322:336,184,34,205,111,23;324:284,203,214,281;3"
    "25:248,326,164,271;327:227,157,274,50,226,273,271,265;328:116,98,16;331:320,51,298,223,68;333:97,114"
    ",228,99;335:175,24,13,68,46,174;336:254,256,255,34;339:37,250,209;341:300,283,34,246;345:112,105,243"
    ",157;347:229,282,14,157;349:243,225,300,95,113,109;351:248,244;352:50,277,271;353:50,194,193,310,286"
    ";355:286,194,220,288,262,185;357:29,21,13,73,267;358:50,174,95,138;359:226,185,38,277,174,164;361:33"
    "5,191;363:346,254,256,255,281,157,174,90;366:287,300,34,48,112,109;369:222,130,346,133,214,157;370:1"
    "50,48,346,300;371:56,37,82,239,349")

TMHM_TEXT = (
    "0,e41e0884350720,e41e0884350720,e41e0886354730,a61ea4cc510623,a61ea4cc510623,ae5ea4ce514633,3b01e00c"
    "c533265,3b01e00cc533265,3b01e00ce537275,0,0,40be80b43f4620,0,0,843e88c4354620,87e8084130620,87e80841"
    "30620,87e8084134620,843e02add33e20,a43e02add37e30,87e8084130620,87e8084134620,213f088e570620,213f088"
    "e574620,e01e02cdd38221,e03e02cdd3c221,a43ed0ce510621,a43ed0ce514621,a43e8a8dd33624,a43e8a8dd33624,b4"
    "3ffeefd37e35,a43e0a8dd33624,a43e0a8dd33624,b43f7eefd37e35,611e27fdfbb62d,611e27fdfbf62d,21e248c59063"
    "0,21e248c594630,611e27fdbbb625,611e27fdbbf625,17f88a4170e20,17f88a4174e20,441e0884350720,441e0884350"
    "720,441e0884354720,c43e888c350720,c43e888c354720,40be0894350620,40be8894354620,843ec88e110620,843ec8"
    "8e114620,453f82add30e24,453f82add34e34,3f01e80cc53326d,3f01e80cc53726d,a23ec0cfd30ea1,a23ec0cfd34ea1"
    ",a23ea48c510630,a23ea48c514630,3103e009c133264,3b03e00de133265,3b03e40de1372e5,41bf03b45b8e29,41bf03"
    "b45b8e29,41bf03b45bce29,a03e64ce1306a1,a03e64ce1306a1,a03e64ce1346a1,443e0884350720,443e0884350720,4"
    "43e0884354720,3143e0884173264,3143e0884177264,a01e74ce110621,a01e74ce110621,a01e74ce114631,221e24847"
    "10620,221e2484714620,2709e24be5b366c,2f09e24fe5b766d,400e0385930620,400e0385934620,c7e8084510620,87e"
    "8084110620,87f8084114e20,3103e00841b3264,3103e00841b7264,3f6e8d970e20,a03f6ecd974e21,2101e0084133264"
    ",2101f0084137264,1bf08b4970e20,1bf08b4970e20,a1bf08f5974e21,a01f508e510e30,41bf01f41b8e29,41bf01f41b"
    "ce29,2b43e408c133264,2b43e408c137264,402f0285938a20,402f028593ca20,60be0994358720,60be099435c720,a03"
    "ef4ce513621,a03ef4ce517621,a03e40c61306a1,a03e40c61306a1,b43e76eff37625,403f2ea5930e20,403f2ea5934e2"
    "0,a03e768fd33630,b43e76cfd37631,e19e76f7fbf66d,c43e0884354720,b43ef6eff37675,3101e0084133264,3101e00"
    "84137264,3101e0084133264,3101e0084137264,3500e019593b264,3508e019593f264,41bf03f5bbce29,847e80841346"
    "20,40bf01f413fa6d,e03e02d5d3c221,a03e24d4514621,a43e40ce1346a1,b01e7687f37624,0,3b01f3487937a74,3b01"
    "e0295db7274,0,1e00ac530620,3101e00ac537674,401e02add34630,21e24ac534630,402e82b5f37620,3903e50841332"
    "64,3903e5084137264,1903ed08c173264,3943ed0cc177264,a87ff486534e32,301e76f7b37625,884e9184137674,c84e"
    "928593c630,8a4eb4841b4630,1101e2685db7664,1101e2685db7664,3bc5ef6c7db7677,e18ff7f7fbfeed,3ffffffffff"
    "ffff,441e01847d8720,e41e01847d8720,e41e01867dc720,61ea48c110620,a61ea4cc110631,a61ea4ce114631,3141e8"
    "0cc533265,3b41e80cc533275,3b41e80ce537277,143e06ecf31625,b43e06edf37625,487e81b4130620,487e81b413462"
    "0,403e81cc3d8621,403e81cc3dc621,403e089c350620,403e089c354620,97f88a4174e20,3501e0285933264,3501e028"
    "5937264,401e0285d38220,401e27bc7b8624,401e27bc3b8624,c01e27b43b8624,c85ea7f43bc625,40fe81b4378628,48"
    "fe81b437c628,401e0285d38220,e01e02c5d38221,e01e02c5d3c221,441e08843d4720,3b01e00cc533265,3b01e00cc53"
    "7265,a03e50ce110e29,3b03e00de137265,401e8084350720,401e8084350720,401e8084354720,a53e82edf30e25,441e"
    "08843d8720,441e08843dc720,407e80b4350620,3d01e188e533264,3f01e58ce537265,449e01bc53c628,451f00bc534e"
    "20,97f80a4130e28,2f09e24fe5b766d,41bf82b5930e28,0,0,e0be03b7d38628,a01e118e358620,a01e118e35c620,a03"
    "e66aff3362c,a47ed88e530620,a41f508e514e30,a23f2eefb30eb5,a23f6eeff34eb5,3101e0aa4133264,a47e90841346"
    "20,e01e588e190620,a43e40ce1346a1,b53f80ec533e69,a43f80ce130eb1,a43fc0ce134eb1,821e2584118620,a21e758"
    "611c620,a01e518e13b270,a01e518e13f270,b01e51be1bb66c,3103e2494137624,3103e2c94137724,83e8084133265,3"
    "101e8086133264,8c7f9084110e30,833f2ca4710e30,a33f2ca4714e30,3101e0084137264,a01e5086510630,a01e50865"
    "14630,402e82b5f37620,40be03b7f38638,0,a03e00c61306a0,a03e10ce1306a0,40be01b413b26c,c03e02d5938221,80"
    "3e24d4510621,b01e52e7f37625,e19e76f7fbf66d,e40e138dd34638,e40e358c734638,3940e118c53767c,801f10ce134"
    "e20,801f10ce134e20,b41ff6cfd37e37,3b8ce93b7dff67c,ea4eb7b7bfc638,448e93b43fc62c,e41ec0cc7d0721,e41ec"
    "0cc7d0721,e41ec0ce7d4733,a61ee48c110620,a61ee4cc1106a1,a61ee4ce1146b1,3b01e408c533264,3b01e408e53326"
    "4,3b01e40ce537275,813f00ac530e30,a13f00ac534e30,943e02add33624,b43e02add37634,0,0,403e80b43d4620,0,4"
    "03e88b435c620,503e0084373764,3f03e00c4373764,3f03e00c4377765,c01e00ac350720,e43f40ec354720,e43fc0ec3"
    "54720,87e8084130620,87e8084134620,87e8284133264,187e8284137264,41bf03b49b8e28,41bf03b49b8e28,41bf03b"
    "49bce28,403e00a4373624,403e80a4377624,411e08843d0720,e51e08c47d47a1,a41ea6e5b336a5,a41ea6e7b33eb5,a4"
    "1ea6e7b37eb5,440e90ac350620,443e90ac354620,442e90ac354620,1e26a4333634,a21f26e6333e34,a21f26e6337e34"
    ",b01e40ce1306a1,b01e40ce1346a1,1101e0084533264,a01f5287910e20,401e02adfb362c,e01e02adfb762c,c53fc2fc"
    "130e2d,a01f7cc4335e21,a41ed28e530634,a41ed28e530634,b41ef6cff37e37,e01e41f41386a9,e01e41f413c6a9,603"
    "e0285d30230,603e0285d34230,401e0285d38220,401e0285d38220,403e82e5b78625,403e82e5b78625,441e08a435072"
    "0,a11e0aa4371724,a11e0aa4375724,3103f0084133a64,3b03f4086137a74,3b01e4086133274,3b01e4086137274,a21e"
    "748e110620,a21e748e114630,a21e2c84510620,41bf03b4538e28,41bf03b453ce29,e1be42fc1b062d,a01e508e354620"
    ",a85e508e354620,a85e748e754622,441e1084350721,641e1084354721,87e80843b1620,887ea4867b5632,a03ea6edf7"
    "3e35,a13e0c8e570e20,408e51b61bd228,428e75b639c628,3101e5086133264,3b01e5086137264,1b41ec8cc133a64,3b"
    "41ec8cc137a64,408e51be339620,e08e51be33d620,1e1884350720,a01e5886354720,841ed0cc110624,a41ed0ce51462"
    "4,3101e0084133264,3101e00845b7264,403e36a5b33664,e5bee6edf33625,41bf02b5930e28,41bf02b5934e28,41bf00"
    "b4133e28,e1bf40b6137e29,ec5e80863d4730,419f03b41b8e28,e53fb6a5d37e6c,0,401e00a41bb264,401f00a61bfa64"
    ",3b01e4086533264,3b01e4086533274,3b01e4086537274,3101e0084133264,3111e4084137264,3101e00b41b7264,390"
    "1e50861b726c,3101e00841b3264,a41ee4c4130632,a41ee4c4130632,ac5ee4c6534632,0,e40ed9f613c620,e40ed9f61"
    "3c620,a00e52cf994621,a00e02c79b7261,a00ed2c79b4621,35c5e93b7bbd63e,35c5e93b7bbd63e,3b00e42c79b727c,a"
    "60ef6cff946b2,3ba0eb6c7f376b6,408e93b59bc62c,e58fc3f5bbde2d")

TUTOR_TEXT = (
    "0,25b4409a,25b4409a,25b4409a,37b4e0ff,37b4e0ff,37b4e0ff,5fdc0fd,5fdc0fd,5fdc0fd,0,0,3944490,0,0,2394"
    "4092,3b44090,3b44090,3b44090,7bc48b8,7bc48b8,3b44090,3b44090,1946098,1946098,fb5c8fd,fb5c8fd,27b5e0f"
    "a,27b5e0fa,5b440b8,5b440b8,3dfce0fd,5b440b8,5b440b8,3dfce0fd,1df7cffd,1df7cffd,3944098,3944098,1df7c"
    "cfd,1df7ccfd,3944090,3944090,1944092,1944092,194409a,219440ba,219440ba,3944090,3944090,1b46098,1b460"
    "98,7be4498,7be4498,3fec0fd,23fec0fd,1ff6e1fd,1ff6e1fd,3944098,3944098,59c4098,5fc41fd,5fcc1fd,19d6cd"
    "fd,19d6cdfd,19d6cdfd,19f4e1fd,19f4e1fd,19f4e1fd,1944092,1944092,194409a,19c4092,19c4092,15b5f1f9,15b"
    "5f1f9,35b5f1fd,3944098,3944098,3be4c98,23feccfd,3954890,3954890,3b6409a,3b44098,3b44098,19c4098,19c4"
    "098,19f4d088,19f4d088,39c5090,39c5090,1965480,1965480,19d6d5fd,1b67098,19d6cdfd,19d6cdfd,21bc409a,21"
    "bc409a,3955880,3955880,1975490,1975490,19bce0ff,19bce0ff,3b4e1fd,1bf4e1fd,1dffe4ff,1955080,1955080,1"
    "bd60ba,39bde0ff,5bfcffd,196409a,39fce0fd,39c4090,39c4090,39c4090,39c4090,39e4890,39e4c90,19f64dfd,23"
    "9440b2,1fec5fd,1bf4c8fd,19b4c0fd,219460da,19c4098,0,19c4898,19c4498,0,3b44098,3bc4098,3b44898,3b4409"
    "8,39e4c90,19d6098,19d60d8,19d6098,219d60de,3946090,1dffe1fd,3bc4090,3b44890,3b44090,39c4898,39c4898,"
    "3bfcc898,1bfecdfd,3fffffff,1b440ba,21b440ba,21b440ba,7b54098,27b54098,3fb5e0fd,1fce0ff,21fce0ff,21fc"
    "e0ff,3ff5c098,3ff5c098,3b44490,3b44490,bd5c093,bd5c093,1944098,1944098,3944090,1944890,1944890,7b548"
    "fd,5bf4ffd,5bf4cfd,7b74ffd,7b74ffd,3964c90,3964c90,7944898,1f94c8fd,1f94c8fd,1944092,7fdc0dd,7fdc0dd"
    ",1df7f0fd,5bcc1fd,5944092,5944092,5944092,3ff4cdfd,1944092,1944092,3944490,5f5c098,5f5c0fd,3b64498,3"
    "b64498,3be4c90,23feccfd,7964c90,0,0,3b64c98,59570b8,59570b8,5b76cb8,239464b2,5b57098,1df4c9fd,1df4e9"
    "fd,79d4892,239440b2,5b56098,219460fa,27fec4b2,3ff5c1ff,3ff5e1ff,5b56098,5b56098,5bc6098,5bc6098,5b57"
    "098,7b44890,7b448d0,3bc40fd,3bc4098,3b460b0,3b444b8,3b444b8,39c4098,5b540b8,5b560b8,79e4c90,3b64c98,"
    "0,3b460fc,3b460fc,1fec5fd,1bf4c8fd,19b4c0fd,1dffe9fd,5bdcffd,3b64898,3b64098,3be4098,1b46098,1b46098"
    ",31b4e8fd,3be4c98,3b64c90,7b64592,2bb4c0ff,2bb4c0ff,2bb4c0ff,3b460ff,3bb4e0ff,3bb4e0ff,5bd4098,5fde0"
    "fd,5fde0fd,1b640b8,1b640b8,27bd4898,27bd4898,0,0,3944090,0,3944090,19c409a,19fcc09a,19fcc1ff,595509a"
    ",27b7509e,27b7509e,3b440b0,3b440b0,3bc4090,3bc4090,1dfe4c98,1dfe4c98,1dfe4c98,39e4090,39e4090,194409"
    "a,29b4c0ff,39fce0fd,39fce0fd,39fce0fd,21b44090,23b44092,21b44490,1dffc0fd,1dffe0fd,1dffe0fd,19f4e1fd"
    ",19f4e1fd,7bd4098,1df5f898,7bf4c98,7bf4c98,39f6c5fd,9fee0ff,25b56098,25b56098,3dfde8fd,1bf6c5fd,1bf6"
    "e5fd,3b44898,3b44898,fb5c9fd,fb5c9fd,bf6c9fd,bf6c9fd,23b6409a,1df5d4b8,1df5d4b8,23bc4090,23bc4090,59"
    "d4098,59d4098,5b56098,5b57098,1b47098,39e4498,1bfec4fd,1fffe5fd,1b46098,3b46098,33b46098,29b4c0fb,29"
    "b4c0ff,3b64498,3b64498,3ffde8ff,23b44098,7977498,7977498,1bc4090,1bc6090,21bc40ba,23bc40ba,1b67490,1"
    "b67490,1b66098,1b66098,21b4609a,21b460da,39c4090,3be4098,79e4898,3fffe9fd,19e4c98,1be4d98,19e4498,19"
    "fee5fd,21b4409a,59f4490,23be6cba,0,19c4098,59d5098,5bd6098,5bd6098,5bd6098,19c4098,3bc4098,3bc4098,1"
    "be6098,39e4090,21b46098,25b56098,27b56098,0,2ffff098,2ffff098,1df7f8fd,dfff8fd,df7f8fd,23be4c98,23be"
    "4c98,7be6898,3fb7e8ff,23be6898,1ffecd98,1bfeecfd")


# ---- PKHeX 合法性数据（来自 PKHeX.Core/Resources，已转成紧凑文本）----
_SHIFT3 = (
    25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25, 25,
    25, 25, 25, 25, 28, 28, 31, 31, 112, 112, 112, 28, 28, 21, 21, 77, 77, 77, 11, 11,
    11, 77, 77, 77, 39, 39, 52, 21, 15, 15, 20, 52, 78, 78, 78, 49, 49, 28, 28, 42,
    42, 73, 73, 48, 51, 51, 12, 12, -7, -7, 17, 17, -3, 26, 26, -19, 4, 4, 4, 13,
    13, 25, 25, 45, 43, 11, 11, -16, -16, -15, -15, -25, -25, 43, 43, 43, 43, -21, -21, 34,
    -35, 24, 24, 6, 6, 12, 53, 17, 0, -15, -15, -22, -22, -22, 7, 7, 7, 12, -45, 24,
    24, 24, 24, 24, 24, 24, 24, 24, 27, 27, 22, 22, 22, 24, 24,
)

# 全国图鉴号(252~386) -> 3 代内部号；反向表用于内部号 -> 全国号
_NAT3_TO_INT = {252 + _i: 252 + _i + _v for _i, _v in enumerate(_SHIFT3)}
_INT3_TO_NAT = {_v: _k for _k, _v in _NAT3_TO_INT.items()}


def _nat3(sid):
    """内部种族号 -> 全国图鉴号（252+ 不是固定偏移，按 PKHeX 的表换算）"""
    if 413 <= sid <= 439:
        return 201
    if sid >= 277:
        return _INT3_TO_NAT.get(sid, sid - 25)
    return sid


def _parse_lvl_text(text):
    out = {}
    for part in text.split(";"):
        if not part:
            continue
        sid_s, body = part.split(":", 1)
        pairs = []
        for chunk in body.split(","):
            m_s, lv_s = chunk.split("@")
            pairs.append((int(m_s), int(lv_s)))
        out[int(sid_s)] = tuple(pairs)
    return out


def _parse_move_text(text):
    out = {}
    for part in text.split(";"):
        if not part:
            continue
        sid_s, body = part.split(":", 1)
        out[int(sid_s)] = frozenset(int(x) for x in body.split(","))
    return out


LVL_TABLE = {4: _parse_lvl_text(LVL_FR_TEXT), 5: _parse_lvl_text(LVL_LG_TEXT)}
EGG_TABLE = _parse_move_text(EGG3_TEXT)
TMHM_TABLE = [int(x, 16) for x in TMHM_TEXT.split(",")]
TUTOR_TABLE = [int(x, 16) for x in TUTOR_TEXT.split(",")]
TM_INDEX = {m: i for i, m in enumerate(TM_MOVES)}
HM_INDEX = {m: i for i, m in enumerate(HM_MOVES)}
TUTOR_INDEX = {m: i for i, m in enumerate(TUTOR_MOVES)}
MOVE_VALUES = ["（无）"] + [name for _, name in MOVE_LIST]


def items_of(cat):
    """某个分类下的 (名称, HEX) 列表，按 HEX 排序"""
    return [(name, hx) for hx, name, c in ITEMS if c == cat]

# 物种中文名（1~386），来源 PKHeX 的 zh-Hans 名称表
SPECIES_NAMES = """妙蛙种子
妙蛙草
妙蛙花
小火龙
火恐龙
喷火龙
杰尼龟
卡咪龟
水箭龟
绿毛虫
铁甲蛹
巴大蝶
独角虫
铁壳蛹
大针蜂
波波
比比鸟
大比鸟
小拉达
拉达
烈雀
大嘴雀
阿柏蛇
阿柏怪
皮卡丘
雷丘
穿山鼠
穿山王
尼多兰
尼多娜
尼多后
尼多朗
尼多力诺
尼多王
皮皮
皮可西
六尾
九尾
胖丁
胖可丁
超音蝠
大嘴蝠
走路草
臭臭花
霸王花
派拉斯
派拉斯特
毛球
摩鲁蛾
地鼠
三地鼠
喵喵
猫老大
可达鸭
哥达鸭
猴怪
火暴猴
卡蒂狗
风速狗
蚊香蝌蚪
蚊香君
蚊香泳士
凯西
勇基拉
胡地
腕力
豪力
怪力
喇叭芽
口呆花
大食花
玛瑙水母
毒刺水母
小拳石
隆隆石
隆隆岩
小火马
烈焰马
呆呆兽
呆壳兽
小磁怪
三合一磁怪
大葱鸭
嘟嘟
嘟嘟利
小海狮
白海狮
臭泥
臭臭泥
大舌贝
刺甲贝
鬼斯
鬼斯通
耿鬼
大岩蛇
催眠貘
引梦貘人
大钳蟹
巨钳蟹
霹雳电球
顽皮雷弹
蛋蛋
椰蛋树
卡拉卡拉
嘎啦嘎啦
飞腿郎
快拳郎
大舌头
瓦斯弹
双弹瓦斯
独角犀牛
钻角犀兽
吉利蛋
蔓藤怪
袋兽
墨海马
海刺龙
角金鱼
金鱼王
海星星
宝石海星
魔墙人偶
飞天螳螂
迷唇姐
电击兽
鸭嘴火兽
凯罗斯
肯泰罗
鲤鱼王
暴鲤龙
拉普拉斯
百变怪
伊布
水伊布
雷伊布
火伊布
多边兽
菊石兽
多刺菊石兽
化石盔
镰刀盔
化石翼龙
卡比兽
急冻鸟
闪电鸟
火焰鸟
迷你龙
哈克龙
快龙
超梦
梦幻
菊草叶
月桂叶
大竺葵
火球鼠
火岩鼠
火暴兽
小锯鳄
蓝鳄
大力鳄
尾立
大尾立
咕咕
猫头夜鹰
芭瓢虫
安瓢虫
圆丝蛛
阿利多斯
叉字蝠
灯笼鱼
电灯怪
皮丘
皮宝宝
宝宝丁
波克比
波克基古
天然雀
天然鸟
咩利羊
茸茸羊
电龙
美丽花
玛力露
玛力露丽
树才怪
蚊香蛙皇
毽子草
毽子花
毽子棉
长尾怪手
向日种子
向日花怪
蜻蜻蜓
乌波
沼王
太阳伊布
月亮伊布
黑暗鸦
呆呆王
梦妖
未知图腾
果然翁
麒麟奇
榛果球
佛烈托斯
土龙弟弟
天蝎
大钢蛇
布鲁
布鲁皇
千针鱼
巨钳螳螂
壶壶
赫拉克罗斯
狃拉
熊宝宝
圈圈熊
熔岩虫
熔岩蜗牛
小山猪
长毛猪
太阳珊瑚
铁炮鱼
章鱼桶
信使鸟
巨翅飞鱼
盔甲鸟
戴鲁比
黑鲁加
刺龙王
小小象
顿甲
多边兽２型
惊角鹿
图图犬
无畏小子
战舞郎
迷唇娃
电击怪
鸭嘴宝宝
大奶罐
幸福蛋
雷公
炎帝
水君
幼基拉斯
沙基拉斯
班基拉斯
洛奇亚
凤王
时拉比
木守宫
森林蜥蜴
蜥蜴王
火稚鸡
力壮鸡
火焰鸡
水跃鱼
沼跃鱼
巨沼怪
土狼犬
大狼犬
蛇纹熊
直冲熊
刺尾虫
甲壳茧
狩猎凤蝶
盾甲茧
毒粉蛾
莲叶童子
莲帽小童
乐天河童
橡实果
长鼻叶
狡猾天狗
傲骨燕
大王燕
长翅鸥
大嘴鸥
拉鲁拉丝
奇鲁莉安
沙奈朵
溜溜糖球
雨翅蛾
蘑蘑菇
斗笠菇
懒人獭
过动猿
请假王
土居忍士
铁面忍者
脱壳忍者
咕妞妞
吼爆弹
爆音怪
幕下力士
铁掌力士
露力丽
朝北鼻
向尾喵
优雅猫
勾魂眼
大嘴娃
可可多拉
可多拉
波士可多拉
玛沙那
恰雷姆
落雷兽
雷电兽
正电拍拍
负电拍拍
电萤虫
甜甜萤
毒蔷薇
溶食兽
吞食兽
利牙鱼
巨牙鲨
吼吼鲸
吼鲸王
呆火驼
喷火驼
煤炭龟
跳跳猪
噗噗猪
晃晃斑
大颚蚁
超音波幼虫
沙漠蜻蜓
刺球仙人掌
梦歌仙人掌
青绵鸟
七夕青鸟
猫鼬斩
饭匙蛇
月石
太阳岩
泥泥鳅
鲶鱼王
龙虾小兵
铁螯龙虾
天秤偶
念力土偶
触手百合
摇篮百合
太古羽虫
太古盔甲
丑丑鱼
美纳斯
飘浮泡泡
变隐龙
怨影娃娃
诅咒娃娃
夜巡灵
彷徨夜灵
热带龙
风铃铃
阿勃梭鲁
小果然
雪童子
冰鬼护
海豹球
海魔狮
帝牙海狮
珍珠贝
猎斑鱼
樱花鱼
古空棘鱼
爱心鱼
宝贝龙
甲壳龙
暴飞龙
铁哑铃
金属怪
巨金怪
雷吉洛克
雷吉艾斯
雷吉斯奇鲁
拉帝亚斯
拉帝欧斯
盖欧卡
固拉多
烈空坐
基拉祈
代欧奇希斯"""

def species_name(num):
    """1~386 → 中文名；越界返回编号本身"""
    if 1 <= num <= len(SPECIES_NAMES.splitlines()):
        return SPECIES_NAMES.splitlines()[num - 1]
    return f"#{num}"


# 图鉴备份放这里（pyw 同目录的 backup 文件夹），定义见下方 BASE_DIR

# 游戏信息读取：地址、字节数、显示方式
INFO_FIELDS = [
    ("code", "[[main+041F8688]+4AD0]+AC", 4, "text"),   # 编号：4 字节 ASCII
    ("rom",  "[[main+041F8688]+4AD0]+BC", 1, "hex"),    # 版本：1 字节 hex
    ("crc",  "[[main+041F8688]+4AD0]+BD", 1, "hex"),    # CRC：1 字节 hex
]

for _f in FEATURES:
    if _f.get("type") in ("counter", "duo"):
        continue          # 数值型 / 二选一没有单一的 on-off，不需要 patches
    if "patches" not in _f:
        # 锁定型没有 off，用 .get 兜住
        _f["patches"] = [{"expr": _f["expr"], "on": _f["on"], "off": _f.get("off")}]


def ver_ok(ver):
    """版本过滤：没写 ver 的两个版本都用；lg 只给叶绿，fr 只给火红"""
    if ver == "lg":
        return is_leafgreen()
    if ver == "fr":
        return not is_leafgreen()
    return True


def active_patches(feat):
    """按当前运行的游戏版本筛选指针"""
    return [p for p in feat.get("patches", ()) if ver_ok(p.get("ver"))]

# 两栏排版：第二栏从「经验共享」开始（按名字查找，以后增删功能会自动跟随）
COL_SPLIT = next((i for i, f in enumerate(FEATURES) if f["name"] == "经验共享"),
                 len(FEATURES) // 2)
# ==========================================

switch_socket = None
main_base = 0
feature_states = {}
feature_labels = []     # 功能名称 Label，开启时改颜色用
DUO_ACTIVE = {}         # duo 型（二选一）：index -> 当前选中的选项文字（None = 关闭）
DUO_WIDGETS = {}        # duo 型：index -> {选项文字: 按钮}
about_win = None
info_labels = {}

lock_jobs = {}              # index -> threading.Event：正在锁定的功能
io_lock = threading.Lock()   # 串行化 socket 收发，锁定线程和按钮线程不能同时读写
pointer_ok = False          # 探测结果：Switch 端是否支持 pointerAll / pointerPeek
teleport_job = {"event": None}   # 传送门正在锁定时存放 threading.Event
shop_job = {"event": None}       # 杂货店正在锁定时存放 threading.Event
shop_free_state = {"on": False}   # 商店 0 元购当前是否已开启
ENC_ROWS = []        # 遭遇定制的所有行：{"item", "btn", "label", "active", "job"}
ENC_SEARCH = []      # 需要搜索下拉的 (combo, 全部选项)；make_searchable 定义后才能接
connecting = {"on": False}      # 连接线程是否正在跑（防连点）
PLAYER_BUTTONS = []  # 玩家信息页的按钮（连接/解密后启用）
PLAYER_LABELS = {}   # key -> 值 Label
PLAYER_FACE_LABEL = None   # 形象图片的 Label
decrypt_done = {"done": False}   # 是否已点过解密
teleport_watch = {"event": None, "items": None, "cur": None}   # 当前地点的轮询线程 + 上次渲染的下拉表

# ---- 字体 ----
# 注意：真实的字体对象要等 root 建好才能创建（见下方“字体”一节），
# 这里先占位。千万不要写 (None, 9)：tkinter 会把它拼成 "{None 9}"，
# 被当成名叫 None 的字体，Tk 只能乱猜一个回退字体，中英文混排就会发虚。
FONT_UI = None
FONT_TITLE = None    # 分组框标题专用（比正文小一号）
BG_WIN = "#ffffff"  
FG_TEXT = "#000000"
FG_DIM = "#666666"
FG_ACTIVE = "#FD7E14"    # 功能已开启时的高亮色
FG_HINT = "#E40B20"      # 说明文字高亮色
FG_LINK = "#1A6FD4"      # 超链接文字
DECRYPT_GREEN = "#1B8A2F"  # 已解密标识
BORDER_GRAY = "#dcdcdc"   # 分组框线条颜色（Win11 风格浅灰）
TITLE_INDENT = 10         # 分组框标题左侧缩进

# ---- 图标 ----
# 图标放在 FRLG.pyw 同目录的 image\ 文件夹里，即 image\icon.ico
if getattr(sys, "frozen", False):                       # 打包成 exe 之后
    BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()

ICON_DIR = os.path.join(BASE_DIR, "image")
ICON_ICO = os.path.join(ICON_DIR, "icon.ico")
ICON_PNG = os.path.join(ICON_DIR, "icon.png")   # 可选：有 png 时才画到关于窗口正文里
BACKUP_DIR = os.path.join(BASE_DIR, "backup")   # 图鉴备份目录

# 打包成 exe 后：_MEIPASS 是临时解包目录，配置和备份必须放到 exe 同目录，
# 否则退出就没了（图片/图标仍然从 _MEIPASS 读）。
APP_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else BASE_DIR
if getattr(sys, "frozen", False):
    CONFIG_FILE = os.path.join(APP_DIR, "config.json")
    BACKUP_DIR = os.path.join(APP_DIR, "backup")
else:
    # 非 exe：配置固定在脚本同目录，和重启后的工作目录无关
    CONFIG_FILE = os.path.join(APP_DIR, "config.json")

_icon_refs = []   # 存住 PhotoImage 的引用，否则被回收后图标会消失

# 菜单条配色（模仿 Windows 原生菜单栏，不引入新字体）
BG_BAR = "#f0f0f0"
BG_BAR_HOVER = "#e5f3fb"
FG_BAR_HOVER = "#000000"

# ---------- 配置文件读写 ----------

def _sha1_hex(data):
    """纯 Python SHA1（小写十六进制）。

    备份/图鉴存档只做完整性校验，用自带的实现可以不带 OpenSSL
    （libcrypto-3.dll ≈ 5.7MB），打包体积小一截。
    """
    if isinstance(data, str):
        data = data.encode("utf-8")
    h0, h1, h2, h3, h4 = 0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0
    ml = len(data) * 8
    data = data + b"\x80" + b"\x00" * ((56 - (len(data) + 1) % 64) % 64) + ml.to_bytes(8, "big")
    for off in range(0, len(data), 64):
        w = [int.from_bytes(data[off + i:off + i + 4], "big") for i in range(0, 64, 4)]
        for i in range(16, 80):
            x = w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16]
            w.append(((x << 1) | (x >> 31)) & 0xFFFFFFFF)
        a, b, c, d, e = h0, h1, h2, h3, h4
        for i in range(80):
            if i < 20:
                f = (b & c) | ((~b) & d)
                k = 0x5A827999
            elif i < 40:
                f = b ^ c ^ d
                k = 0x6ED9EBA1
            elif i < 60:
                f = (b & c) | (b & d) | (c & d)
                k = 0x8F1BBCDC
            else:
                f = b ^ c ^ d
                k = 0xCA62C1D6
            tmp = ((((a << 5) | (a >> 27)) & 0xFFFFFFFF) + f + e + k + w[i]) & 0xFFFFFFFF
            e, d, c, b, a = d, c, ((b << 30) | (b >> 2)) & 0xFFFFFFFF, a, tmp
        h0 = (h0 + a) & 0xFFFFFFFF
        h1 = (h1 + b) & 0xFFFFFFFF
        h2 = (h2 + c) & 0xFFFFFFFF
        h3 = (h3 + d) & 0xFFFFFFFF
        h4 = (h4 + e) & 0xFFFFFFFF
    return "%08x%08x%08x%08x%08x" % (h0, h1, h2, h3, h4)


def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}

def save_config(data):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    except Exception:
        pass

def load_ip():
    return load_config().get("ip", DEFAULT_IP)

def save_ip(ip):
    data = load_config()
    data["ip"] = ip
    save_config(data)


# ---------------- 多语言（zh / ja / en） ----------------
LANG = str(load_config().get("lang", "zh")).lower()
if LANG not in ("zh", "ja", "en"):
    LANG = "zh"
# 三语言翻译表：原来放在 lang_data.json，现直接内置在代码里，不再依赖外部文件。
# 内容是 JSON 文本，结构与原 lang_data.json 一致（title/species/items/moves/abilities/natures/areas/ui/seg）。
LANG_DATA_SRC = r'''{
"title": {
"zh": "Switch 口袋妖怪 火红/叶绿(JP/EN)修改器 by露易娘 for emu&sys-botbase",
"ja": "Switch ポケモン ファイアレッド/リーフグリーン(JP/EN) チート by 露易娘 for emu&sys-botbase",
"en": "Switch Pokémon FireRed/LeafGreen (JP/EN) Cheats by Ruimusume for emu&sys-botbase"
},
"species": {
"妙蛙种子": {
"ja": "フシギダネ",
"en": "Bulbasaur",
"src": "table"
},
"妙蛙草": {
"ja": "フシギソウ",
"en": "Ivysaur",
"src": "table"
},
"妙蛙花": {
"ja": "フシギバナ",
"en": "Venusaur",
"src": "table"
},
"小火龙": {
"ja": "ヒトカゲ",
"en": "Charmander",
"src": "table"
},
"火恐龙": {
"ja": "リザード",
"en": "Charmeleon",
"src": "table"
},
"喷火龙": {
"ja": "リザードン",
"en": "Charizard",
"src": "table"
},
"杰尼龟": {
"ja": "ゼニガメ",
"en": "Squirtle",
"src": "table"
},
"卡咪龟": {
"ja": "カメール",
"en": "Wartortle",
"src": "table"
},
"水箭龟": {
"ja": "カメックス",
"en": "Blastoise",
"src": "table"
},
"绿毛虫": {
"ja": "キャタピー",
"en": "Caterpie",
"src": "table"
},
"铁甲蛹": {
"ja": "トランセル",
"en": "Metapod",
"src": "table"
},
"巴大蝶": {
"ja": "バタフリー",
"en": "Butterfree",
"src": "table"
},
"独角虫": {
"ja": "ビードル",
"en": "Weedle",
"src": "table"
},
"铁壳蛹": {
"ja": "コクーン",
"en": "Kakuna",
"src": "table"
},
"大针蜂": {
"ja": "スピアー",
"en": "Beedrill",
"src": "table"
},
"波波": {
"ja": "ポッポ",
"en": "Pidgey",
"src": "table"
},
"比比鸟": {
"ja": "ピジョン",
"en": "Pidgeotto",
"src": "table"
},
"大比鸟": {
"ja": "ピジョット",
"en": "Pidgeot",
"src": "table"
},
"小拉达": {
"ja": "コラッタ",
"en": "Rattata",
"src": "table"
},
"拉达": {
"ja": "ラッタ",
"en": "Raticate",
"src": "table"
},
"烈雀": {
"ja": "オニスズメ",
"en": "Spearow",
"src": "table"
},
"大嘴雀": {
"ja": "オニドリル",
"en": "Fearow",
"src": "table"
},
"阿柏蛇": {
"ja": "アーボ",
"en": "Ekans",
"src": "table"
},
"阿柏怪": {
"ja": "アーボック",
"en": "Arbok",
"src": "table"
},
"皮卡丘": {
"ja": "ピカチュウ",
"en": "Pikachu",
"src": "table"
},
"雷丘": {
"ja": "ライチュウ",
"en": "Raichu",
"src": "table"
},
"穿山鼠": {
"ja": "サンド",
"en": "Sandshrew",
"src": "table"
},
"穿山王": {
"ja": "サンドパン",
"en": "Sandslash",
"src": "table"
},
"尼多兰": {
"ja": "ニドラン♀",
"en": "Nidoran♀",
"src": "table"
},
"尼多娜": {
"ja": "ニドリーナ",
"en": "Nidorina",
"src": "table"
},
"尼多后": {
"ja": "ニドクイン",
"en": "Nidoqueen",
"src": "table"
},
"尼多朗": {
"ja": "ニドラン♂",
"en": "Nidoran♂",
"src": "table"
},
"尼多力诺": {
"ja": "ニドリーノ",
"en": "Nidorino",
"src": "table"
},
"尼多王": {
"ja": "ニドキング",
"en": "Nidoking",
"src": "table"
},
"皮皮": {
"ja": "ピッピ",
"en": "Clefairy",
"src": "table"
},
"皮可西": {
"ja": "ピクシー",
"en": "Clefable",
"src": "table"
},
"六尾": {
"ja": "ロコン",
"en": "Vulpix",
"src": "table"
},
"九尾": {
"ja": "キュウコン",
"en": "Ninetales",
"src": "table"
},
"胖丁": {
"ja": "プリン",
"en": "Jigglypuff",
"src": "table"
},
"胖可丁": {
"ja": "プクリン",
"en": "Wigglytuff",
"src": "table"
},
"超音蝠": {
"ja": "ズバット",
"en": "Zubat",
"src": "table"
},
"大嘴蝠": {
"ja": "ゴルバット",
"en": "Golbat",
"src": "table"
},
"走路草": {
"ja": "ナゾノクサ",
"en": "Oddish",
"src": "table"
},
"臭臭花": {
"ja": "クサイハナ",
"en": "Gloom",
"src": "table"
},
"霸王花": {
"ja": "ラフレシア",
"en": "Vileplume",
"src": "table"
},
"派拉斯": {
"ja": "パラス",
"en": "Paras",
"src": "table"
},
"派拉斯特": {
"ja": "パラセクト",
"en": "Parasect",
"src": "table"
},
"毛球": {
"ja": "コンパン",
"en": "Venonat",
"src": "table"
},
"摩鲁蛾": {
"ja": "モルフォン",
"en": "Venomoth",
"src": "table"
},
"地鼠": {
"ja": "ディグダ",
"en": "Diglett",
"src": "table"
},
"三地鼠": {
"ja": "ダグトリオ",
"en": "Dugtrio",
"src": "table"
},
"喵喵": {
"ja": "ニャース",
"en": "Meowth",
"src": "table"
},
"猫老大": {
"ja": "ペルシアン",
"en": "Persian",
"src": "table"
},
"可达鸭": {
"ja": "コダック",
"en": "Psyduck",
"src": "table"
},
"哥达鸭": {
"ja": "ゴルダック",
"en": "Golduck",
"src": "table"
},
"猴怪": {
"ja": "マンキー",
"en": "Mankey",
"src": "table"
},
"火暴猴": {
"ja": "オコリザル",
"en": "Primeape",
"src": "table"
},
"卡蒂狗": {
"ja": "ガーディ",
"en": "Growlithe",
"src": "table"
},
"风速狗": {
"ja": "ウインディ",
"en": "Arcanine",
"src": "table"
},
"蚊香蝌蚪": {
"ja": "ニョロモ",
"en": "Poliwag",
"src": "table"
},
"蚊香君": {
"ja": "ニョロゾ",
"en": "Poliwhirl",
"src": "table"
},
"蚊香泳士": {
"ja": "ニョロボン",
"en": "Poliwrath",
"src": "table"
},
"凯西": {
"ja": "ケーシィ",
"en": "Abra",
"src": "table"
},
"勇基拉": {
"ja": "ユンゲラー",
"en": "Kadabra",
"src": "table"
},
"胡地": {
"ja": "フーディン",
"en": "Alakazam",
"src": "table"
},
"腕力": {
"ja": "ワンリキー",
"en": "Machop",
"src": "table"
},
"豪力": {
"ja": "ゴーリキー",
"en": "Machoke",
"src": "table"
},
"怪力": {
"ja": "カイリキー",
"en": "Machamp",
"src": "table"
},
"喇叭芽": {
"ja": "マダツボミ",
"en": "Bellsprout",
"src": "table"
},
"口呆花": {
"ja": "ウツドン",
"en": "Weepinbell",
"src": "table"
},
"大食花": {
"ja": "ウツボット",
"en": "Victreebel",
"src": "table"
},
"玛瑙水母": {
"ja": "メノクラゲ",
"en": "Tentacool",
"src": "table"
},
"毒刺水母": {
"ja": "ドククラゲ",
"en": "Tentacruel",
"src": "table"
},
"小拳石": {
"ja": "イシツブテ",
"en": "Geodude",
"src": "table"
},
"隆隆石": {
"ja": "ゴローン",
"en": "Graveler",
"src": "table"
},
"隆隆岩": {
"ja": "ゴローニャ",
"en": "Golem",
"src": "table"
},
"小火马": {
"ja": "ポニータ",
"en": "Ponyta",
"src": "table"
},
"烈焰马": {
"ja": "ギャロップ",
"en": "Rapidash",
"src": "table"
},
"呆呆兽": {
"ja": "ヤドン",
"en": "Slowpoke",
"src": "table"
},
"呆壳兽": {
"ja": "ヤドラン",
"en": "Slowbro",
"src": "table"
},
"小磁怪": {
"ja": "コイル",
"en": "Magnemite",
"src": "table"
},
"三合一磁怪": {
"ja": "レアコイル",
"en": "Magneton",
"src": "table"
},
"大葱鸭": {
"ja": "カモネギ",
"en": "Farfetch’d",
"src": "table"
},
"嘟嘟": {
"ja": "ドードー",
"en": "Doduo",
"src": "table"
},
"嘟嘟利": {
"ja": "ドードリオ",
"en": "Dodrio",
"src": "table"
},
"小海狮": {
"ja": "パウワウ",
"en": "Seel",
"src": "table"
},
"白海狮": {
"ja": "ジュゴン",
"en": "Dewgong",
"src": "table"
},
"臭泥": {
"ja": "ベトベター",
"en": "Grimer",
"src": "table"
},
"臭臭泥": {
"ja": "ベトベトン",
"en": "Muk",
"src": "table"
},
"大舌贝": {
"ja": "シェルダー",
"en": "Shellder",
"src": "table"
},
"刺甲贝": {
"ja": "パルシェン",
"en": "Cloyster",
"src": "table"
},
"鬼斯": {
"ja": "ゴース",
"en": "Gastly",
"src": "table"
},
"鬼斯通": {
"ja": "ゴースト",
"en": "Haunter",
"src": "table"
},
"耿鬼": {
"ja": "ゲンガー",
"en": "Gengar",
"src": "table"
},
"大岩蛇": {
"ja": "イワーク",
"en": "Onix",
"src": "table"
},
"催眠貘": {
"ja": "スリープ",
"en": "Drowzee",
"src": "table"
},
"引梦貘人": {
"ja": "スリーパー",
"en": "Hypno",
"src": "table"
},
"大钳蟹": {
"ja": "クラブ",
"en": "Krabby",
"src": "table"
},
"巨钳蟹": {
"ja": "キングラー",
"en": "Kingler",
"src": "table"
},
"霹雳电球": {
"ja": "ビリリダマ",
"en": "Voltorb",
"src": "table"
},
"顽皮雷弹": {
"ja": "マルマイン",
"en": "Electrode",
"src": "table"
},
"蛋蛋": {
"ja": "タマタマ",
"en": "Exeggcute",
"src": "table"
},
"椰蛋树": {
"ja": "ナッシー",
"en": "Exeggutor",
"src": "table"
},
"卡拉卡拉": {
"ja": "カラカラ",
"en": "Cubone",
"src": "table"
},
"嘎啦嘎啦": {
"ja": "ガラガラ",
"en": "Marowak",
"src": "table"
},
"飞腿郎": {
"ja": "サワムラー",
"en": "Hitmonlee",
"src": "table"
},
"快拳郎": {
"ja": "エビワラー",
"en": "Hitmonchan",
"src": "table"
},
"大舌头": {
"ja": "ベロリンガ",
"en": "Lickitung",
"src": "table"
},
"瓦斯弹": {
"ja": "ドガース",
"en": "Koffing",
"src": "table"
},
"双弹瓦斯": {
"ja": "マタドガス",
"en": "Weezing",
"src": "table"
},
"独角犀牛": {
"ja": "サイホーン",
"en": "Rhyhorn",
"src": "table"
},
"钻角犀兽": {
"ja": "サイドン",
"en": "Rhydon",
"src": "table"
},
"吉利蛋": {
"ja": "ラッキー",
"en": "Chansey",
"src": "table"
},
"蔓藤怪": {
"ja": "モンジャラ",
"en": "Tangela",
"src": "table"
},
"袋兽": {
"ja": "ガルーラ",
"en": "Kangaskhan",
"src": "table"
},
"墨海马": {
"ja": "タッツー",
"en": "Horsea",
"src": "table"
},
"海刺龙": {
"ja": "シードラ",
"en": "Seadra",
"src": "table"
},
"角金鱼": {
"ja": "トサキント",
"en": "Goldeen",
"src": "table"
},
"金鱼王": {
"ja": "アズマオウ",
"en": "Seaking",
"src": "table"
},
"海星星": {
"ja": "ヒトデマン",
"en": "Staryu",
"src": "table"
},
"宝石海星": {
"ja": "スターミー",
"en": "Starmie",
"src": "table"
},
"魔墙人偶": {
"ja": "バリヤード",
"en": "Mr. Mime",
"src": "table"
},
"飞天螳螂": {
"ja": "ストライク",
"en": "Scyther",
"src": "table"
},
"迷唇姐": {
"ja": "ルージュラ",
"en": "Jynx",
"src": "table"
},
"电击兽": {
"ja": "エレブー",
"en": "Electabuzz",
"src": "table"
},
"鸭嘴火兽": {
"ja": "ブーバー",
"en": "Magmar",
"src": "table"
},
"凯罗斯": {
"ja": "カイロス",
"en": "Pinsir",
"src": "table"
},
"肯泰罗": {
"ja": "ケンタロス",
"en": "Tauros",
"src": "table"
},
"鲤鱼王": {
"ja": "コイキング",
"en": "Magikarp",
"src": "table"
},
"暴鲤龙": {
"ja": "ギャラドス",
"en": "Gyarados",
"src": "table"
},
"拉普拉斯": {
"ja": "ラプラス",
"en": "Lapras",
"src": "table"
},
"百变怪": {
"ja": "メタモン",
"en": "Ditto",
"src": "table"
},
"伊布": {
"ja": "イーブイ",
"en": "Eevee",
"src": "table"
},
"水伊布": {
"ja": "シャワーズ",
"en": "Vaporeon",
"src": "table"
},
"雷伊布": {
"ja": "サンダース",
"en": "Jolteon",
"src": "table"
},
"火伊布": {
"ja": "ブースター",
"en": "Flareon",
"src": "table"
},
"多边兽": {
"ja": "ポリゴン",
"en": "Porygon",
"src": "table"
},
"菊石兽": {
"ja": "オムナイト",
"en": "Omanyte",
"src": "table"
},
"多刺菊石兽": {
"ja": "オムスター",
"en": "Omastar",
"src": "table"
},
"化石盔": {
"ja": "カブト",
"en": "Kabuto",
"src": "table"
},
"镰刀盔": {
"ja": "カブトプス",
"en": "Kabutops",
"src": "table"
},
"化石翼龙": {
"ja": "プテラ",
"en": "Aerodactyl",
"src": "table"
},
"卡比兽": {
"ja": "カビゴン",
"en": "Snorlax",
"src": "table"
},
"急冻鸟": {
"ja": "フリーザー",
"en": "Articuno",
"src": "table"
},
"闪电鸟": {
"ja": "サンダー",
"en": "Zapdos",
"src": "table"
},
"火焰鸟": {
"ja": "ファイヤー",
"en": "Moltres",
"src": "table"
},
"迷你龙": {
"ja": "ミニリュウ",
"en": "Dratini",
"src": "table"
},
"哈克龙": {
"ja": "ハクリュー",
"en": "Dragonair",
"src": "table"
},
"快龙": {
"ja": "カイリュー",
"en": "Dragonite",
"src": "table"
},
"超梦": {
"ja": "ミュウツー",
"en": "Mewtwo",
"src": "table"
},
"梦幻": {
"ja": "ミュウ",
"en": "Mew",
"src": "table"
},
"菊草叶": {
"ja": "チコリータ",
"en": "Chikorita",
"src": "table"
},
"月桂叶": {
"ja": "ベイリーフ",
"en": "Bayleef",
"src": "table"
},
"大竺葵": {
"ja": "メガニウム",
"en": "Meganium",
"src": "table"
},
"火球鼠": {
"ja": "ヒノアラシ",
"en": "Cyndaquil",
"src": "table"
},
"火岩鼠": {
"ja": "マグマラシ",
"en": "Quilava",
"src": "table"
},
"火暴兽": {
"ja": "バクフーン",
"en": "Typhlosion",
"src": "table"
},
"小锯鳄": {
"ja": "ワニノコ",
"en": "Totodile",
"src": "table"
},
"蓝鳄": {
"ja": "アリゲイツ",
"en": "Croconaw",
"src": "table"
},
"大力鳄": {
"ja": "オーダイル",
"en": "Feraligatr",
"src": "table"
},
"尾立": {
"ja": "オタチ",
"en": "Sentret",
"src": "table"
},
"大尾立": {
"ja": "オオタチ",
"en": "Furret",
"src": "table"
},
"咕咕": {
"ja": "ホーホー",
"en": "Hoothoot",
"src": "table"
},
"猫头夜鹰": {
"ja": "ヨルノズク",
"en": "Noctowl",
"src": "table"
},
"芭瓢虫": {
"ja": "レディバ",
"en": "Ledyba",
"src": "table"
},
"安瓢虫": {
"ja": "レディアン",
"en": "Ledian",
"src": "table"
},
"圆丝蛛": {
"ja": "イトマル",
"en": "Spinarak",
"src": "table"
},
"阿利多斯": {
"ja": "アリアドス",
"en": "Ariados",
"src": "table"
},
"叉字蝠": {
"ja": "クロバット",
"en": "Crobat",
"src": "table"
},
"灯笼鱼": {
"ja": "チョンチー",
"en": "Chinchou",
"src": "table"
},
"电灯怪": {
"ja": "ランターン",
"en": "Lanturn",
"src": "table"
},
"皮丘": {
"ja": "ピチュー",
"en": "Pichu",
"src": "table"
},
"皮宝宝": {
"ja": "ピィ",
"en": "Cleffa",
"src": "table"
},
"宝宝丁": {
"ja": "ププリン",
"en": "Igglybuff",
"src": "table"
},
"波克比": {
"ja": "トゲピー",
"en": "Togepi",
"src": "table"
},
"波克基古": {
"ja": "トゲチック",
"en": "Togetic",
"src": "table"
},
"天然雀": {
"ja": "ネイティ",
"en": "Natu",
"src": "table"
},
"天然鸟": {
"ja": "ネイティオ",
"en": "Xatu",
"src": "table"
},
"咩利羊": {
"ja": "メリープ",
"en": "Mareep",
"src": "table"
},
"茸茸羊": {
"ja": "モココ",
"en": "Flaaffy",
"src": "table"
},
"电龙": {
"ja": "デンリュウ",
"en": "Ampharos",
"src": "table"
},
"美丽花": {
"ja": "キレイハナ",
"en": "Bellossom",
"src": "table"
},
"玛力露": {
"ja": "マリル",
"en": "Marill",
"src": "table"
},
"玛力露丽": {
"ja": "マリルリ",
"en": "Azumarill",
"src": "table"
},
"树才怪": {
"ja": "ウソッキー",
"en": "Sudowoodo",
"src": "table"
},
"蚊香蛙皇": {
"ja": "ニョロトノ",
"en": "Politoed",
"src": "table"
},
"毽子草": {
"ja": "ハネッコ",
"en": "Hoppip",
"src": "table"
},
"毽子花": {
"ja": "ポポッコ",
"en": "Skiploom",
"src": "table"
},
"毽子棉": {
"ja": "ワタッコ",
"en": "Jumpluff",
"src": "table"
},
"长尾怪手": {
"ja": "エイパム",
"en": "Aipom",
"src": "table"
},
"向日种子": {
"ja": "ヒマナッツ",
"en": "Sunkern",
"src": "table"
},
"向日花怪": {
"ja": "キマワリ",
"en": "Sunflora",
"src": "table"
},
"蜻蜻蜓": {
"ja": "ヤンヤンマ",
"en": "Yanma",
"src": "table"
},
"乌波": {
"ja": "ウパー",
"en": "Wooper",
"src": "table"
},
"沼王": {
"ja": "ヌオー",
"en": "Quagsire",
"src": "table"
},
"太阳伊布": {
"ja": "エーフィ",
"en": "Espeon",
"src": "table"
},
"月亮伊布": {
"ja": "ブラッキー",
"en": "Umbreon",
"src": "table"
},
"黑暗鸦": {
"ja": "ヤミカラス",
"en": "Murkrow",
"src": "table"
},
"呆呆王": {
"ja": "ヤドキング",
"en": "Slowking",
"src": "table"
},
"梦妖": {
"ja": "ムウマ",
"en": "Misdreavus",
"src": "table"
},
"未知图腾（A）": {
"ja": "アンノーン（Ａ）",
"en": "Unown(A)",
"src": "table"
},
"果然翁": {
"ja": "ソーナンス",
"en": "Wobbuffet",
"src": "table"
},
"麒麟奇": {
"ja": "キリンリキ",
"en": "Girafarig",
"src": "table"
},
"榛果球": {
"ja": "クヌギダマ",
"en": "Pineco",
"src": "table"
},
"佛烈托斯": {
"ja": "フォレトス",
"en": "Forretress",
"src": "table"
},
"土龙弟弟": {
"ja": "ノコッチ",
"en": "Dunsparce",
"src": "table"
},
"天蝎": {
"ja": "グライガー",
"en": "Gligar",
"src": "table"
},
"大钢蛇": {
"ja": "ハガネール",
"en": "Steelix",
"src": "table"
},
"布鲁": {
"ja": "ブルー",
"en": "Snubbull",
"src": "table"
},
"布鲁皇": {
"ja": "グランブル",
"en": "Granbull",
"src": "table"
},
"千针鱼": {
"ja": "ハリーセン",
"en": "Qwilfish",
"src": "table"
},
"巨钳螳螂": {
"ja": "ハッサム",
"en": "Scizor",
"src": "table"
},
"壶壶": {
"ja": "ツボツボ",
"en": "Shuckle",
"src": "table"
},
"赫拉克罗斯": {
"ja": "ヘラクロス",
"en": "Heracross",
"src": "table"
},
"狃拉": {
"ja": "ニューラ",
"en": "Sneasel",
"src": "table"
},
"熊宝宝": {
"ja": "ヒメグマ",
"en": "Teddiursa",
"src": "table"
},
"圈圈熊": {
"ja": "リングマ",
"en": "Ursaring",
"src": "table"
},
"熔岩虫": {
"ja": "マグマッグ",
"en": "Slugma",
"src": "table"
},
"熔岩蜗牛": {
"ja": "マグカルゴ",
"en": "Magcargo",
"src": "table"
},
"小山猪": {
"ja": "ウリムー",
"en": "Swinub",
"src": "table"
},
"长毛猪": {
"ja": "イノムー",
"en": "Piloswine",
"src": "table"
},
"太阳珊瑚": {
"ja": "サニーゴ",
"en": "Corsola",
"src": "table"
},
"铁炮鱼": {
"ja": "テッポウオ",
"en": "Remoraid",
"src": "table"
},
"章鱼桶": {
"ja": "オクタン",
"en": "Octillery",
"src": "table"
},
"信使鸟": {
"ja": "デリバード",
"en": "Delibird",
"src": "table"
},
"巨翅飞鱼": {
"ja": "マンタイン",
"en": "Mantine",
"src": "table"
},
"盔甲鸟": {
"ja": "エアームド",
"en": "Skarmory",
"src": "table"
},
"戴鲁比": {
"ja": "デルビル",
"en": "Houndour",
"src": "table"
},
"黑鲁加": {
"ja": "ヘルガー",
"en": "Houndoom",
"src": "table"
},
"刺龙王": {
"ja": "キングドラ",
"en": "Kingdra",
"src": "table"
},
"小小象": {
"ja": "ゴマゾウ",
"en": "Phanpy",
"src": "table"
},
"顿甲": {
"ja": "ドンファン",
"en": "Donphan",
"src": "table"
},
"多边兽２型": {
"ja": "ポリゴン２",
"en": "Porygon2",
"src": "table"
},
"惊角鹿": {
"ja": "オドシシ",
"en": "Stantler",
"src": "table"
},
"图图犬": {
"ja": "ドーブル",
"en": "Smeargle",
"src": "table"
},
"无畏小子": {
"ja": "バルキー",
"en": "Tyrogue",
"src": "table"
},
"战舞郎": {
"ja": "カポエラー",
"en": "Hitmontop",
"src": "table"
},
"迷唇娃": {
"ja": "ムチュール",
"en": "Smoochum",
"src": "table"
},
"电击怪": {
"ja": "エレキッド",
"en": "Elekid",
"src": "table"
},
"鸭嘴宝宝": {
"ja": "ブビィ",
"en": "Magby",
"src": "table"
},
"大奶罐": {
"ja": "ミルタンク",
"en": "Miltank",
"src": "table"
},
"幸福蛋": {
"ja": "ハピナス",
"en": "Blissey",
"src": "table"
},
"雷公": {
"ja": "ライコウ",
"en": "Raikou",
"src": "table"
},
"炎帝": {
"ja": "エンテイ",
"en": "Entei",
"src": "table"
},
"水君": {
"ja": "スイクン",
"en": "Suicune",
"src": "table"
},
"幼基拉斯": {
"ja": "ヨーギラス",
"en": "Larvitar",
"src": "table"
},
"沙基拉斯": {
"ja": "サナギラス",
"en": "Pupitar",
"src": "table"
},
"班基拉斯": {
"ja": "バンギラス",
"en": "Tyranitar",
"src": "table"
},
"洛奇亚": {
"ja": "ルギア",
"en": "Lugia",
"src": "table"
},
"凤王": {
"ja": "ホウオウ",
"en": "Ho-Oh",
"src": "table"
},
"时拉比": {
"ja": "セレビィ",
"en": "Celebi",
"src": "table"
},
"木守宫": {
"ja": "キモリ",
"en": "Treecko",
"src": "table"
},
"森林蜥蜴": {
"ja": "ジュプトル",
"en": "Grovyle",
"src": "table"
},
"蜥蜴王": {
"ja": "ジュカイン",
"en": "Sceptile",
"src": "table"
},
"火稚鸡": {
"ja": "アチャモ",
"en": "Torchic",
"src": "table"
},
"力壮鸡": {
"ja": "ワカシャモ",
"en": "Combusken",
"src": "table"
},
"火焰鸡": {
"ja": "バシャーモ",
"en": "Blaziken",
"src": "table"
},
"水跃鱼": {
"ja": "ミズゴロウ",
"en": "Mudkip",
"src": "table"
},
"沼跃鱼": {
"ja": "ヌマクロー",
"en": "Marshtomp",
"src": "table"
},
"巨沼怪": {
"ja": "ラグラージ",
"en": "Swampert",
"src": "table"
},
"土狼犬": {
"ja": "ポチエナ",
"en": "Poochyena",
"src": "table"
},
"大狼犬": {
"ja": "グラエナ",
"en": "Mightyena",
"src": "table"
},
"蛇纹熊": {
"ja": "ジグザグマ",
"en": "Zigzagoon",
"src": "table"
},
"直冲熊": {
"ja": "マッスグマ",
"en": "Linoone",
"src": "table"
},
"刺尾虫": {
"ja": "ケムッソ",
"en": "Wurmple",
"src": "table"
},
"甲壳茧": {
"ja": "カラサリス",
"en": "Silcoon",
"src": "table"
},
"狩猎凤蝶": {
"ja": "アゲハント",
"en": "Beautifly",
"src": "table"
},
"盾甲茧": {
"ja": "マユルド",
"en": "Cascoon",
"src": "table"
},
"毒粉蛾": {
"ja": "ドクケイル",
"en": "Dustox",
"src": "table"
},
"莲叶童子": {
"ja": "ハスボー",
"en": "Lotad",
"src": "table"
},
"莲帽小童": {
"ja": "ハスブレロ",
"en": "Lombre",
"src": "table"
},
"乐天河童": {
"ja": "ルンパッパ",
"en": "Ludicolo",
"src": "table"
},
"橡实果": {
"ja": "タネボー",
"en": "Seedot",
"src": "table"
},
"长鼻叶": {
"ja": "コノハナ",
"en": "Nuzleaf",
"src": "table"
},
"狡猾天狗": {
"ja": "ダーテング",
"en": "Shiftry",
"src": "table"
},
"土居忍士": {
"ja": "ツチニン",
"en": "Nincada",
"src": "table"
},
"铁面忍者": {
"ja": "テッカニン",
"en": "Ninjask",
"src": "table"
},
"脱壳忍者": {
"ja": "ヌケニン",
"en": "Shedinja",
"src": "table"
},
"傲骨燕": {
"ja": "スバメ",
"en": "Taillow",
"src": "table"
},
"大王燕": {
"ja": "オオスバメ",
"en": "Swellow",
"src": "table"
},
"蘑蘑菇": {
"ja": "キノココ",
"en": "Shroomish",
"src": "table"
},
"斗笠菇": {
"ja": "キノガッサ",
"en": "Breloom",
"src": "table"
},
"晃晃斑": {
"ja": "パッチール",
"en": "Spinda",
"src": "table"
},
"长翅鸥": {
"ja": "キャモメ",
"en": "Wingull",
"src": "table"
},
"大嘴鸥": {
"ja": "ペリッパー",
"en": "Pelipper",
"src": "table"
},
"溜溜糖球": {
"ja": "アメタマ",
"en": "Surskit",
"src": "table"
},
"雨翅蛾": {
"ja": "アメモース",
"en": "Masquerain",
"src": "table"
},
"吼吼鲸": {
"ja": "ホエルコ",
"en": "Wailmer",
"src": "table"
},
"吼鲸王": {
"ja": "ホエルオー",
"en": "Wailord",
"src": "table"
},
"向尾喵": {
"ja": "エネコ",
"en": "Skitty",
"src": "table"
},
"优雅猫": {
"ja": "エネコロロ",
"en": "Delcatty",
"src": "table"
},
"变隐龙": {
"ja": "カクレオン",
"en": "Kecleon",
"src": "table"
},
"天秤偶": {
"ja": "ヤジロン",
"en": "Baltoy",
"src": "table"
},
"念力土偶": {
"ja": "ネンドール",
"en": "Claydol",
"src": "table"
},
"朝北鼻": {
"ja": "ノズパス",
"en": "Nosepass",
"src": "table"
},
"煤炭龟": {
"ja": "コータス",
"en": "Torkoal",
"src": "table"
},
"勾魂眼": {
"ja": "ヤミラミ",
"en": "Sableye",
"src": "table"
},
"泥泥鳅": {
"ja": "ドジョッチ",
"en": "Barboach",
"src": "table"
},
"鲶鱼王": {
"ja": "ナマズン",
"en": "Whiscash",
"src": "table"
},
"爱心鱼": {
"ja": "ラブカス",
"en": "Luvdisc",
"src": "table"
},
"龙虾小兵": {
"ja": "ヘイガニ",
"en": "Corphish",
"src": "table"
},
"铁螯龙虾": {
"ja": "シザリガー",
"en": "Crawdaunt",
"src": "table"
},
"丑丑鱼": {
"ja": "ヒンバス",
"en": "Feebas",
"src": "table"
},
"美纳斯": {
"ja": "ミロカロス",
"en": "Milotic",
"src": "table"
},
"利牙鱼": {
"ja": "キバニア",
"en": "Carvanha",
"src": "table"
},
"巨牙鲨": {
"ja": "サメハダー",
"en": "Sharpedo",
"src": "table"
},
"大颚蚁": {
"ja": "ナックラー",
"en": "Trapinch",
"src": "table"
},
"超音波幼虫": {
"ja": "ビブラーバ",
"en": "Vibrava",
"src": "table"
},
"沙漠蜻蜓": {
"ja": "フライゴン",
"en": "Flygon",
"src": "table"
},
"幕下力士": {
"ja": "マクノシタ",
"en": "Makuhita",
"src": "table"
},
"铁掌力士": {
"ja": "ハリテヤマ",
"en": "Hariyama",
"src": "table"
},
"落雷兽": {
"ja": "ラクライ",
"en": "Electrike",
"src": "table"
},
"雷电兽": {
"ja": "ライボルト",
"en": "Manectric",
"src": "table"
},
"呆火驼": {
"ja": "ドンメル",
"en": "Numel",
"src": "table"
},
"喷火驼": {
"ja": "バクーダ",
"en": "Camerupt",
"src": "table"
},
"海豹球": {
"ja": "タマザラシ",
"en": "Spheal",
"src": "table"
},
"海魔狮": {
"ja": "トドグラー",
"en": "Sealeo",
"src": "table"
},
"帝牙海狮": {
"ja": "トドゼルガ",
"en": "Walrein",
"src": "table"
},
"刺球仙人掌": {
"ja": "サボネア",
"en": "Cacnea",
"src": "table"
},
"梦歌仙人掌": {
"ja": "ノクタス",
"en": "Cacturne",
"src": "table"
},
"雪童子": {
"ja": "ユキワラシ",
"en": "Snorunt",
"src": "table"
},
"冰鬼护": {
"ja": "オニゴーリ",
"en": "Glalie",
"src": "table"
},
"月石": {
"ja": "ルナトーン",
"en": "Lunatone",
"src": "table"
},
"太阳岩": {
"ja": "ソルロック",
"en": "Solrock",
"src": "table"
},
"露力丽": {
"ja": "ルリリ",
"en": "Azurill",
"src": "table"
},
"跳跳猪": {
"ja": "バネブー",
"en": "Spoink",
"src": "table"
},
"噗噗猪": {
"ja": "ブーピッグ",
"en": "Grumpig",
"src": "table"
},
"正电拍拍": {
"ja": "プラスル",
"en": "Plusle",
"src": "table"
},
"负电拍拍": {
"ja": "マイナン",
"en": "Minun",
"src": "table"
},
"大嘴娃": {
"ja": "クチート",
"en": "Mawile",
"src": "table"
},
"玛沙那": {
"ja": "アサナン",
"en": "Meditite",
"src": "table"
},
"恰雷姆": {
"ja": "チャーレム",
"en": "Medicham",
"src": "table"
},
"青绵鸟": {
"ja": "チルット",
"en": "Swablu",
"src": "table"
},
"七夕青鸟": {
"ja": "チルタリス",
"en": "Altaria",
"src": "table"
},
"小果然": {
"ja": "ソーナノ",
"en": "Wynaut",
"src": "table"
},
"夜巡灵": {
"ja": "ヨマワル",
"en": "Duskull",
"src": "table"
},
"彷徨夜灵": {
"ja": "サマヨール",
"en": "Dusclops",
"src": "table"
},
"毒蔷薇": {
"ja": "ロゼリア",
"en": "Roselia",
"src": "table"
},
"懒人獭": {
"ja": "ナマケロ",
"en": "Slakoth",
"src": "table"
},
"过动猿": {
"ja": "ヤルキモノ",
"en": "Vigoroth",
"src": "table"
},
"请假王": {
"ja": "ケッキング",
"en": "Slaking",
"src": "table"
},
"溶食兽": {
"ja": "ゴクリン",
"en": "Gulpin",
"src": "table"
},
"吞食兽": {
"ja": "マルノーム",
"en": "Swalot",
"src": "table"
},
"热带龙": {
"ja": "トロピウス",
"en": "Tropius",
"src": "table"
},
"咕妞妞": {
"ja": "ゴニョニョ",
"en": "Whismur",
"src": "table"
},
"吼爆弹": {
"ja": "ドゴーム",
"en": "Loudred",
"src": "table"
},
"爆音怪": {
"ja": "バクオング",
"en": "Exploud",
"src": "table"
},
"珍珠贝": {
"ja": "パールル",
"en": "Clamperl",
"src": "table"
},
"猎斑鱼": {
"ja": "ハンテール",
"en": "Huntail",
"src": "table"
},
"樱花鱼": {
"ja": "サクラビス",
"en": "Gorebyss",
"src": "table"
},
"阿勃梭鲁": {
"ja": "アブソル",
"en": "Absol",
"src": "table"
},
"怨影娃娃": {
"ja": "カゲボウズ",
"en": "Shuppet",
"src": "table"
},
"诅咒娃娃": {
"ja": "ジュペッタ",
"en": "Banette",
"src": "table"
},
"饭匙蛇": {
"ja": "ハブネーク",
"en": "Seviper",
"src": "table"
},
"猫鼬斩": {
"ja": "ザングース",
"en": "Zangoose",
"src": "table"
},
"古空棘鱼": {
"ja": "ジーランス",
"en": "Relicanth",
"src": "table"
},
"可可多拉": {
"ja": "ココドラ",
"en": "Aron",
"src": "table"
},
"可多拉": {
"ja": "コドラ",
"en": "Lairon",
"src": "table"
},
"波士可多拉": {
"ja": "ボスゴドラ",
"en": "Aggron",
"src": "table"
},
"飘浮泡泡": {
"ja": "ポワルン",
"en": "Castform",
"src": "table"
},
"电萤虫": {
"ja": "バルビート",
"en": "Volbeat",
"src": "table"
},
"甜甜萤": {
"ja": "イルミーゼ",
"en": "Illumise",
"src": "table"
},
"触手百合": {
"ja": "リリーラ",
"en": "Lileep",
"src": "table"
},
"摇篮百合": {
"ja": "ユレイドル",
"en": "Cradily",
"src": "table"
},
"太古羽虫": {
"ja": "アノプス",
"en": "Anorith",
"src": "table"
},
"太古盔甲": {
"ja": "アーマルド",
"en": "Armaldo",
"src": "table"
},
"拉鲁拉丝": {
"ja": "ラルトス",
"en": "Ralts",
"src": "table"
},
"奇鲁莉安": {
"ja": "キルリア",
"en": "Kirlia",
"src": "table"
},
"沙奈朵": {
"ja": "サーナイト",
"en": "Gardevoir",
"src": "table"
},
"宝贝龙": {
"ja": "タツベイ",
"en": "Bagon",
"src": "table"
},
"甲壳龙": {
"ja": "コモルー",
"en": "Shelgon",
"src": "table"
},
"暴飞龙": {
"ja": "ボーマンダ",
"en": "Salamence",
"src": "table"
},
"铁哑铃": {
"ja": "ダンバル",
"en": "Beldum",
"src": "table"
},
"金属怪": {
"ja": "メタング",
"en": "Metang",
"src": "table"
},
"巨金怪": {
"ja": "メタグロス",
"en": "Metagross",
"src": "table"
},
"雷吉洛克": {
"ja": "レジロック",
"en": "Regirock",
"src": "table"
},
"雷吉艾斯": {
"ja": "レジアイス",
"en": "Regice",
"src": "table"
},
"雷吉斯奇鲁": {
"ja": "レジスチル",
"en": "Registeel",
"src": "table"
},
"盖欧卡": {
"ja": "カイオーガ",
"en": "Kyogre",
"src": "table"
},
"固拉多": {
"ja": "グラードン",
"en": "Groudon",
"src": "table"
},
"烈空坐": {
"ja": "レックウザ",
"en": "Rayquaza",
"src": "table"
},
"拉帝亚斯": {
"ja": "ラティアス",
"en": "Latias",
"src": "table"
},
"拉帝欧斯": {
"ja": "ラティオス",
"en": "Latios",
"src": "table"
},
"基拉祈": {
"ja": "ジラーチ",
"en": "Jirachi",
"src": "table"
},
"代欧奇希斯": {
"ja": "デオキシス",
"en": "Deoxys",
"src": "table"
},
"风铃铃": {
"ja": "チリーン",
"en": "Chimecho",
"src": "table"
},
"未知图腾（B）": {
"ja": "アンノーン（Ｂ）",
"en": "Unown(B)",
"src": "table"
},
"未知图腾（C）": {
"ja": "アンノーン（Ｃ）",
"en": "Unown(C)",
"src": "table"
},
"未知图腾（D）": {
"ja": "アンノーン（Ｄ）",
"en": "Unown(D)",
"src": "table"
},
"未知图腾（E）": {
"ja": "アンノーン（Ｅ）",
"en": "Unown(E)",
"src": "table"
},
"未知图腾（F）": {
"ja": "アンノーン（Ｆ）",
"en": "Unown(F)",
"src": "table"
},
"未知图腾（G）": {
"ja": "アンノーン（Ｇ）",
"en": "Unown(G)",
"src": "table"
},
"未知图腾（H）": {
"ja": "アンノーン（Ｈ）",
"en": "Unown(H)",
"src": "table"
},
"未知图腾（I）": {
"ja": "アンノーン（Ｉ）",
"en": "Unown(I)",
"src": "table"
},
"未知图腾（J）": {
"ja": "アンノーン（Ｊ）",
"en": "Unown(J)",
"src": "table"
},
"未知图腾（K）": {
"ja": "アンノーン（Ｋ）",
"en": "Unown(K)",
"src": "table"
},
"未知图腾（L）": {
"ja": "アンノーン（Ｌ）",
"en": "Unown(L)",
"src": "table"
},
"未知图腾（M）": {
"ja": "アンノーン（Ｍ）",
"en": "Unown(M)",
"src": "table"
},
"未知图腾（N）": {
"ja": "アンノーン（Ｎ）",
"en": "Unown(N)",
"src": "table"
},
"未知图腾（O）": {
"ja": "アンノーン（Ｏ）",
"en": "Unown(O)",
"src": "table"
},
"未知图腾（P）": {
"ja": "アンノーン（Ｐ）",
"en": "Unown(P)",
"src": "table"
},
"未知图腾（Q）": {
"ja": "アンノーン（Ｑ）",
"en": "Unown(Q)",
"src": "table"
},
"未知图腾（R）": {
"ja": "アンノーン（Ｒ）",
"en": "Unown(R)",
"src": "table"
},
"未知图腾（S）": {
"ja": "アンノーン（Ｓ）",
"en": "Unown(S)",
"src": "table"
},
"未知图腾（T）": {
"ja": "アンノーン（Ｔ）",
"en": "Unown(T)",
"src": "table"
},
"未知图腾（U）": {
"ja": "アンノーン（Ｕ）",
"en": "Unown(U)",
"src": "table"
},
"未知图腾（V）": {
"ja": "アンノーン（Ｖ）",
"en": "Unown(V)",
"src": "table"
},
"未知图腾（W）": {
"ja": "アンノーン（Ｗ）",
"en": "Unown(W)",
"src": "table"
},
"未知图腾（X）": {
"ja": "アンノーン（Ｘ）",
"en": "Unown(X)",
"src": "table"
},
"未知图腾（Y）": {
"ja": "アンノーン（Ｙ）",
"en": "Unown(Y)",
"src": "table"
},
"未知图腾（Z）": {
"ja": "アンノーン（Ｚ）",
"en": "Unown(Z)",
"src": "table"
},
"未知图腾（!）": {
"ja": "アンノーン（！）",
"en": "Unown(!)",
"src": "table"
},
"未知图腾（?）": {
"ja": "アンノーン（？）",
"en": "Unown(?)",
"src": "table"
}
},
"items": {
"(无)": {
"ja": "(なし)",
"en": "(None)",
"src": "table"
},
"大师球": {
"ja": "マスターボール",
"en": "Master Ball",
"src": "table"
},
"高级球": {
"ja": "ハイパーボール",
"en": "Ultra Ball",
"src": "table"
},
"超级球": {
"ja": "スーパーボール",
"en": "Great Ball",
"src": "table"
},
"精灵球": {
"ja": "モンスターボール",
"en": "Poké Ball",
"src": "table"
},
"狩猎球": {
"ja": "サファリボール",
"en": "Safari Ball",
"src": "table"
},
"捕网球": {
"ja": "ネットボール",
"en": "Net Ball",
"src": "table"
},
"潜水球": {
"ja": "ダイブボール",
"en": "Dive Ball",
"src": "table"
},
"巢穴球": {
"ja": "ネストボール",
"en": "Nest Ball",
"src": "table"
},
"重复球": {
"ja": "リピートボール",
"en": "Repeat Ball",
"src": "table"
},
"计时球": {
"ja": "タイマーボール",
"en": "Timer Ball",
"src": "table"
},
"豪华球": {
"ja": "ゴージャスボール",
"en": "Luxury Ball",
"src": "table"
},
"纪念球": {
"ja": "プレミアボール",
"en": "Premier Ball",
"src": "table"
},
"伤药": {
"ja": "キズぐすり",
"en": "Potion",
"src": "table"
},
"解毒药": {
"ja": "どくけし",
"en": "Antidote",
"src": "table"
},
"灼伤药": {
"ja": "やけどなおし",
"en": "Burn Heal",
"src": "table"
},
"解冻药": {
"ja": "こおりなおし",
"en": "Ice Heal",
"src": "table"
},
"解眠药": {
"ja": "ねむけざまし",
"en": "Awakening",
"src": "table"
},
"解麻药": {
"ja": "まひなおし",
"en": "Parlyz Heal",
"src": "table"
},
"全复药": {
"ja": "かいふくのくすり",
"en": "Full Restore",
"src": "table"
},
"全满药": {
"ja": "まんたんのくすり",
"en": "Max Potion",
"src": "table"
},
"厉害伤药": {
"ja": "すごいキズぐすり",
"en": "Hyper Potion",
"src": "table"
},
"好伤药": {
"ja": "いいキズぐすり",
"en": "Super Potion",
"src": "table"
},
"万灵药": {
"ja": "なんでもなおし",
"en": "Full Heal",
"src": "table"
},
"活力碎片": {
"ja": "げんきのかけら",
"en": "Revive",
"src": "table"
},
"活力块": {
"ja": "げんきのかたまり",
"en": "Max Revive",
"src": "table"
},
"美味之水": {
"ja": "おいしいみず",
"en": "Fresh Water",
"src": "table"
},
"劲爽汽水": {
"ja": "サイコソーダ",
"en": "Soda Pop",
"src": "table"
},
"果汁牛奶": {
"ja": "ミックスオレ",
"en": "Lemonade",
"src": "table"
},
"哞哞鲜奶": {
"ja": "モーモーミルク",
"en": "Moomoo Milk",
"src": "table"
},
"元气粉": {
"ja": "ちからのこな",
"en": "EnergyPowder",
"src": "table"
},
"元气根": {
"ja": "ちからのねっこ",
"en": "Energy Root",
"src": "table"
},
"万能粉": {
"ja": "ばんのうごな",
"en": "Heal Powder",
"src": "table"
},
"复活草": {
"ja": "ふっかつそう",
"en": "Revival Herb",
"src": "table"
},
"ＰＰ单项小补剂": {
"ja": "ピーピーエイド",
"en": "Ether",
"src": "table"
},
"ＰＰ单项全补剂": {
"ja": "ピーピーリカバー",
"en": "Max Ether",
"src": "table"
},
"ＰＰ多项小补剂": {
"ja": "ピーピーエイダー",
"en": "Elixir",
"src": "table"
},
"ＰＰ多项全补剂": {
"ja": "ピーピーマックス",
"en": "Max Elixir",
"src": "table"
},
"釜炎仙贝": {
"ja": "フエンせんべい",
"en": "Lava Cookie",
"src": "table"
},
"蓝色玻璃哨": {
"ja": "あおいビードロ",
"en": "Blue Flute",
"src": "table"
},
"黄色玻璃哨": {
"ja": "きいろビードロ",
"en": "Yellow Flute",
"src": "table"
},
"红色玻璃哨": {
"ja": "あかいビードロ",
"en": "Red Flute",
"src": "table"
},
"黑色玻璃哨": {
"ja": "くろいビードロ",
"en": "Black Flute",
"src": "table"
},
"白色玻璃哨": {
"ja": "しろいビードロ",
"en": "White Flute",
"src": "table"
},
"树果汁": {
"ja": "きのみジュース",
"en": "Berry Juice",
"src": "table"
},
"圣灰": {
"ja": "せいなるはい",
"en": "Sacred Ash",
"src": "table"
},
"浅滩海盐": {
"ja": "あさせのしお",
"en": "Shoal Salt",
"src": "table"
},
"浅滩贝壳": {
"ja": "あさせのかいがら",
"en": "Shoal Shell",
"src": "table"
},
"红色碎片": {
"ja": "あかいかけら",
"en": "Red Shard",
"src": "table"
},
"蓝色碎片": {
"ja": "あおいかけら",
"en": "Blue Shard",
"src": "table"
},
"黄色碎片": {
"ja": "きいろいかけら",
"en": "Yellow Shard",
"src": "table"
},
"绿色碎片": {
"ja": "みどりのかけら",
"en": "Green Shard",
"src": "table"
},
"ＨＰ增强剂": {
"ja": "マックスアップ",
"en": "HP Up",
"src": "table"
},
"攻击增强剂": {
"ja": "タウリン",
"en": "Protein",
"src": "table"
},
"防御增强剂": {
"ja": "ブロムヘキシン",
"en": "Iron",
"src": "table"
},
"速度增强剂": {
"ja": "インドメタシン",
"en": "Carbos",
"src": "table"
},
"特攻增强剂": {
"ja": "リゾチウム",
"en": "Calcium",
"src": "table"
},
"神奇糖果": {
"ja": "ふしぎなアメ",
"en": "Rare Candy",
"src": "table"
},
"ＰＰ提升剂": {
"ja": "ポイントアップ",
"en": "PP Up",
"src": "table"
},
"特防增强剂": {
"ja": "キトサン",
"en": "Zinc",
"src": "table"
},
"ＰＰ极限提升剂": {
"ja": "ポイントマックス",
"en": "PP Max",
"src": "table"
},
"能力防守": {
"ja": "エフェクトガード",
"en": "Guard Spec.",
"src": "table"
},
"要害攻击": {
"ja": "クリティカッター",
"en": "Dire Hit",
"src": "table"
},
"力量强化": {
"ja": "プラスパワー",
"en": "X Attack",
"src": "table"
},
"防御强化": {
"ja": "ディフェンダー",
"en": "X Defend",
"src": "table"
},
"速度强化": {
"ja": "スピーダー",
"en": "X Speed",
"src": "table"
},
"命中强化": {
"ja": "ヨクアタール",
"en": "X Accuracy",
"src": "table"
},
"特殊强化": {
"ja": "スペシャルアップ",
"en": "X Special",
"src": "table"
},
"皮皮玩偶": {
"ja": "ピッピにんぎょう",
"en": "Poké Doll",
"src": "table"
},
"向尾喵的尾巴": {
"ja": "エネコのシッポ",
"en": "Fluffy Tail",
"src": "table"
},
"白银喷雾": {
"ja": "シルバースプレー",
"en": "Super Repel",
"src": "table"
},
"黄金喷雾": {
"ja": "ゴールドスプレー",
"en": "Max Repel",
"src": "table"
},
"离洞绳": {
"ja": "あなぬけのヒモ",
"en": "Escape Rope",
"src": "table"
},
"除虫喷雾": {
"ja": "むしよけスプレー",
"en": "Repel",
"src": "table"
},
"日之石": {
"ja": "たいようのいし",
"en": "Sun Stone",
"src": "table"
},
"月之石": {
"ja": "つきのいし",
"en": "Moon Stone",
"src": "table"
},
"火之石": {
"ja": "ほのおのいし",
"en": "Fire Stone",
"src": "table"
},
"雷之石": {
"ja": "かみなりのいし",
"en": "Thunder Stone",
"src": "table"
},
"水之石": {
"ja": "みずのいし",
"en": "Water Stone",
"src": "table"
},
"叶之石": {
"ja": "リーフのいし",
"en": "Leaf Stone",
"src": "table"
},
"小蘑菇": {
"ja": "ちいさなキノコ",
"en": "TinyMushroom",
"src": "table"
},
"大蘑菇": {
"ja": "おおきなキノコ",
"en": "Big Mushroom",
"src": "table"
},
"珍珠": {
"ja": "しんじゅ",
"en": "Pearl",
"src": "table"
},
"大珍珠": {
"ja": "おおきなしんじゅ",
"en": "Big Pearl",
"src": "table"
},
"星星沙子": {
"ja": "ほしのすな",
"en": "Stardust",
"src": "table"
},
"星星碎片": {
"ja": "ほしのかけら",
"en": "Star Piece",
"src": "table"
},
"金珠": {
"ja": "きんのたま",
"en": "Nugget",
"src": "table"
},
"心之鳞片": {
"ja": "ハートのウロコ",
"en": "Heart Scale",
"src": "table"
},
"橙色邮件": {
"ja": "オレンジメール",
"en": "Orange Mail",
"src": "table"
},
"港口邮件": {
"ja": "ハーバーメール",
"en": "Harbor Mail",
"src": "table"
},
"闪亮邮件": {
"ja": "キラキラメール",
"en": "Glitter Mail",
"src": "table"
},
"机械邮件": {
"ja": "メカニカルメール",
"en": "Mech Mail",
"src": "table"
},
"木纹邮件": {
"ja": "ウッディメール",
"en": "Wood Mail",
"src": "table"
},
"波涛邮件": {
"ja": "クロスメール",
"en": "Wave Mail",
"src": "table"
},
"珠宝邮件": {
"ja": "トレジャーメール",
"en": "Bead Mail",
"src": "table"
},
"影子邮件": {
"ja": "シャドーメール",
"en": "Shadow Mail",
"src": "table"
},
"热带邮件": {
"ja": "トロピカルメール",
"en": "Tropic Mail",
"src": "table"
},
"梦境邮件": {
"ja": "ドリームメール",
"en": "Dream Mail",
"src": "table"
},
"奇迹邮件": {
"ja": "ミラクルメール",
"en": "Fab Mail",
"src": "table"
},
"复古邮件": {
"ja": "レトロメール",
"en": "Retro Mail",
"src": "table"
},
"樱子果": {
"ja": "クラボのみ",
"en": "Cheri Berry",
"src": "table"
},
"零余果": {
"ja": "カゴのみ",
"en": "Chesto Berry",
"src": "table"
},
"桃桃果": {
"ja": "モモンのみ",
"en": "Pecha Berry",
"src": "table"
},
"莓莓果": {
"ja": "チーゴのみ",
"en": "Rawst Berry",
"src": "table"
},
"利木果": {
"ja": "ナナシのみ",
"en": "Aspear Berry",
"src": "table"
},
"苹野果": {
"ja": "ヒメリのみ",
"en": "Leppa Berry",
"src": "table"
},
"橙橙果": {
"ja": "オレンのみ",
"en": "Oran Berry",
"src": "table"
},
"柿仔果": {
"ja": "キーのみ",
"en": "Persim Berry",
"src": "table"
},
"木子果": {
"ja": "ラムのみ",
"en": "Lum Berry",
"src": "table"
},
"文柚果": {
"ja": "オボンのみ",
"en": "Sitrus Berry",
"src": "table"
},
"勿花果": {
"ja": "フィラのみ",
"en": "Figy Berry",
"src": "table"
},
"异奇果": {
"ja": "ウイのみ",
"en": "Wiki Berry",
"src": "table"
},
"芒芒果": {
"ja": "マゴのみ",
"en": "Mago Berry",
"src": "table"
},
"乐芭果": {
"ja": "バンジのみ",
"en": "Aguav Berry",
"src": "table"
},
"芭亚果": {
"ja": "イアのみ",
"en": "Iapapa Berry",
"src": "table"
},
"蔓莓果": {
"ja": "ズリのみ",
"en": "Razz Berry",
"src": "table"
},
"墨莓果": {
"ja": "ブリーのみ",
"en": "Bluk Berry",
"src": "table"
},
"蕉香果": {
"ja": "ナナのみ",
"en": "Nanab Berry",
"src": "table"
},
"西梨果": {
"ja": "セシナのみ",
"en": "Wepear Berry",
"src": "table"
},
"凰梨果": {
"ja": "パイルのみ",
"en": "Pinap Berry",
"src": "table"
},
"榴石果": {
"ja": "ザロクのみ",
"en": "Pomeg Berry",
"src": "table"
},
"藻根果": {
"ja": "ネコブのみ",
"en": "Kelpsy Berry",
"src": "table"
},
"比巴果": {
"ja": "タポルのみ",
"en": "Qualot Berry",
"src": "table"
},
"哈密果": {
"ja": "ロメのみ",
"en": "Hondew Berry",
"src": "table"
},
"萄葡果": {
"ja": "ウブのみ",
"en": "Grepa Berry",
"src": "table"
},
"茄番果": {
"ja": "マトマのみ",
"en": "Tamato Berry",
"src": "table"
},
"玉黍果": {
"ja": "モコシのみ",
"en": "Cornn Berry",
"src": "table"
},
"岳竹果": {
"ja": "ゴスのみ",
"en": "Magost Berry",
"src": "table"
},
"茸丹果": {
"ja": "ラブタのみ",
"en": "Rabuta Berry",
"src": "table"
},
"檬柠果": {
"ja": "ノメルのみ",
"en": "Nomel Berry",
"src": "table"
},
"刺角果": {
"ja": "ノワキのみ",
"en": "Spelon Berry",
"src": "table"
},
"椰木果": {
"ja": "シーヤのみ",
"en": "Pamtre Berry",
"src": "table"
},
"瓜西果": {
"ja": "カイスのみ",
"en": "Watmel Berry",
"src": "table"
},
"金枕果": {
"ja": "ドリのみ",
"en": "Durin Berry",
"src": "table"
},
"靛莓果": {
"ja": "ベリブのみ",
"en": "Belue Berry",
"src": "table"
},
"枝荔果": {
"ja": "チイラのみ",
"en": "Liechi Berry",
"src": "table"
},
"龙睛果": {
"ja": "リュガのみ",
"en": "Ganlon Berry",
"src": "table"
},
"沙鳞果": {
"ja": "カムラのみ",
"en": "Salac Berry",
"src": "table"
},
"龙火果": {
"ja": "ヤタピのみ",
"en": "Petaya Berry",
"src": "table"
},
"杏仔果": {
"ja": "ズアのみ",
"en": "Apicot Berry",
"src": "table"
},
"兰萨果": {
"ja": "サンのみ",
"en": "Lansat Berry",
"src": "table"
},
"星桃果": {
"ja": "スターのみ",
"en": "Starf Berry",
"src": "table"
},
"谜芝果": {
"ja": "ナゾのみ",
"en": "Enigma Berry",
"src": "table"
},
"光粉": {
"ja": "ひかりのこな",
"en": "BrightPowder",
"src": "table"
},
"白色香草": {
"ja": "しろいハーブ",
"en": "White Herb",
"src": "table"
},
"强制锻炼器": {
"ja": "きょうせいギプス",
"en": "Macho Brace",
"src": "table"
},
"学习装置": {
"ja": "がくしゅうそうち",
"en": "Exp. Share",
"src": "table"
},
"先制之爪": {
"ja": "せんせいのツメ",
"en": "Quick Claw",
"src": "table"
},
"安抚之铃": {
"ja": "やすらぎのすず",
"en": "Soothe Bell",
"src": "table"
},
"心灵香草": {
"ja": "メンタルハーブ",
"en": "Mental Herb",
"src": "table"
},
"讲究头带": {
"ja": "こだわりハチマキ",
"en": "Choice Band",
"src": "table"
},
"王者之证": {
"ja": "おうじゃのしるし",
"en": "King's Rock",
"src": "table"
},
"银粉": {
"ja": "ぎんのこな",
"en": "SilverPowder",
"src": "table"
},
"护符金币": {
"ja": "おまもりこばん",
"en": "Amulet Coin",
"src": "table"
},
"洁净之符": {
"ja": "きよめのおふだ",
"en": "Cleanse Tag",
"src": "table"
},
"心之水滴": {
"ja": "こころのしずく",
"en": "Soul Dew",
"src": "table"
},
"深海之牙": {
"ja": "しんかいのキバ",
"en": "DeepSeaTooth",
"src": "table"
},
"深海鳞片": {
"ja": "しんかいのウロコ",
"en": "DeepSeaScale",
"src": "table"
},
"烟雾球": {
"ja": "けむりだま",
"en": "Smoke Ball",
"src": "table"
},
"不变之石": {
"ja": "かわらずのいし",
"en": "Everstone",
"src": "table"
},
"气势头带": {
"ja": "きあいのハチマキ",
"en": "Focus Band",
"src": "table"
},
"幸运蛋": {
"ja": "しあわせタマゴ",
"en": "Lucky Egg",
"src": "table"
},
"焦点镜": {
"ja": "ピントレンズ",
"en": "Scope Lens",
"src": "table"
},
"金属膜": {
"ja": "メタルコート",
"en": "Metal Coat",
"src": "table"
},
"吃剩的东西": {
"ja": "たべのこし",
"en": "Leftovers",
"src": "table"
},
"龙之鳞片": {
"ja": "りゅうのウロコ",
"en": "Dragon Scale",
"src": "table"
},
"电气球": {
"ja": "でんきだま",
"en": "Light Ball",
"src": "table"
},
"柔软沙子": {
"ja": "やわらかいすな",
"en": "Soft Sand",
"src": "table"
},
"硬石头": {
"ja": "かたいいし",
"en": "Hard Stone",
"src": "table"
},
"奇迹种子": {
"ja": "きせきのタネ",
"en": "Miracle Seed",
"src": "table"
},
"黑色眼镜": {
"ja": "くろいメガネ",
"en": "BlackGlasses",
"src": "table"
},
"黑带": {
"ja": "くろおび",
"en": "Black Belt",
"src": "table"
},
"磁铁": {
"ja": "じしゃく",
"en": "Magnet",
"src": "table"
},
"神秘水滴": {
"ja": "しんぴのしずく",
"en": "Mystic Water",
"src": "table"
},
"锐利鸟嘴": {
"ja": "するどいくちばし",
"en": "Sharp Beak",
"src": "table"
},
"毒针": {
"ja": "どくバリ",
"en": "Poison Barb",
"src": "table"
},
"不融冰": {
"ja": "とけないこおり",
"en": "NeverMeltIce",
"src": "table"
},
"诅咒之符": {
"ja": "のろいのおふだ",
"en": "Spell Tag",
"src": "table"
},
"弯曲的汤匙": {
"ja": "まがったスプーン",
"en": "TwistedSpoon",
"src": "table"
},
"木炭": {
"ja": "もくたん",
"en": "Charcoal",
"src": "table"
},
"龙之牙": {
"ja": "りゅうのキバ",
"en": "Dragon Fang",
"src": "table"
},
"丝绸围巾": {
"ja": "シルクのスカーフ",
"en": "Silk Scarf",
"src": "table"
},
"升级数据": {
"ja": "アップグレード",
"en": "Up-Grade",
"src": "table"
},
"贝壳之铃": {
"ja": "かいがらのすず",
"en": "Shell Bell",
"src": "table"
},
"海潮薰香": {
"ja": "うしおのおこう",
"en": "Sea Incense",
"src": "table"
},
"悠闲薰香": {
"ja": "のんきのおこう",
"en": "Lax Incense",
"src": "table"
},
"吉利拳": {
"ja": "ラッキーパンチ",
"en": "Lucky Punch",
"src": "table"
},
"金属粉": {
"ja": "メタルパウダー",
"en": "Metal Powder",
"src": "table"
},
"粗骨头": {
"ja": "ふといホネ",
"en": "Thick Club",
"src": "table"
},
"大葱": {
"ja": "ながねぎ",
"en": "Stick",
"src": "table"
},
"红色头巾": {
"ja": "あかいバンダナ",
"en": "Red Scarf",
"src": "table"
},
"蓝色头巾": {
"ja": "あおいバンダナ",
"en": "Blue Scarf",
"src": "table"
},
"粉红头巾": {
"ja": "ピンクのバンダナ",
"en": "Pink Scarf",
"src": "table"
},
"绿色头巾": {
"ja": "みどりのバンダナ",
"en": "Green Scarf",
"src": "table"
},
"黄色头巾": {
"ja": "きいろのバンダナ",
"en": "Yellow Scarf",
"src": "table"
},
"音速自行车": {
"ja": "マッハじてんしゃ",
"en": "Mach Bike",
"src": "table"
},
"代币盒": {
"ja": "コインケース",
"en": "Coin Case",
"src": "table"
},
"蓝卡": {
"ja": "ダウンジングマシン",
"en": "Itemfinder",
"src": "table"
},
"破旧钓竿": {
"ja": "ボロのつりざお",
"en": "Old Rod",
"src": "table"
},
"好钓竿": {
"ja": "いいつりざお",
"en": "Good Rod",
"src": "table"
},
"厉害钓竿": {
"ja": "すごいつりざお",
"en": "Super Rod",
"src": "table"
},
"船票": {
"ja": "ふねのチケット",
"en": "S.S. Ticket",
"src": "table"
},
"华丽大赛参加证": {
"ja": "コンテストパス",
"en": "Contest Pass",
"src": "table"
},
"吼吼鲸喷壶": {
"ja": "ホエルコじょうろ",
"en": "Wailmer Pail",
"src": "table"
},
"得文的物品": {
"ja": "デボンのにもつ",
"en": "Devon Goods",
"src": "table"
},
"集灰袋": {
"ja": "はいぶくろ",
"en": "Soot Sack",
"src": "table"
},
"地下钥匙": {
"ja": "ちかのカギ",
"en": "Basement Key",
"src": "table"
},
"越野自行车": {
"ja": "ダートじてんしゃ",
"en": "Acro Bike",
"src": "table"
},
"宝可方块盒": {
"ja": "ポロックケース",
"en": "Pokéblock Case",
"src": "table"
},
"给大吾的信": {
"ja": "ダイゴへのてがみ",
"en": "Letter",
"src": "table"
},
"无限船票": {
"ja": "むげんのチケット",
"en": "Eon Ticket",
"src": "table"
},
"红色宝珠": {
"ja": "べにいろのたま",
"en": "Red Orb",
"src": "table"
},
"蓝色宝珠": {
"ja": "あいいろのたま",
"en": "Blue Orb",
"src": "table"
},
"探测器": {
"ja": "たんちき",
"en": "Scanner",
"src": "table"
},
"ＧＯＧＯ护目镜": {
"ja": "ゴーゴーゴーグル",
"en": "Go-Goggles",
"src": "table"
},
"陨石": {
"ja": "いんせき",
"en": "Meteorite",
"src": "table"
},
"１号客房的钥匙": {
"ja": "１ごうしつのカギ",
"en": "Rm. 1 Key",
"src": "table"
},
"２号客房的钥匙": {
"ja": "２ごうしつのカギ",
"en": "Rm. 2 Key",
"src": "table"
},
"４号客房的钥匙": {
"ja": "４ごうしつのカギ",
"en": "Rm. 4 Key",
"src": "table"
},
"６号客房的钥匙": {
"ja": "６ごうしつのカギ",
"en": "Rm. 6 Key",
"src": "table"
},
"仓库钥匙": {
"ja": "そうこのカギ",
"en": "Storage Key",
"src": "table"
},
"根桩化石": {
"ja": "ねっこのカセキ",
"en": "Root Fossil",
"src": "table"
},
"爪子化石": {
"ja": "ツメのカセキ",
"en": "Claw Fossil",
"src": "table"
},
"得文侦测镜": {
"ja": "デボンスコープ",
"en": "Devon Scope",
"src": "table"
},
"招式学习器０１": {
"ja": "わざマシン０１",
"en": "TM01",
"src": "table"
},
"招式学习器０２": {
"ja": "わざマシン０２",
"en": "TM02",
"src": "table"
},
"招式学习器０３": {
"ja": "わざマシン０３",
"en": "TM03",
"src": "table"
},
"招式学习器０４": {
"ja": "わざマシン０４",
"en": "TM04",
"src": "table"
},
"招式学习器０５": {
"ja": "わざマシン０５",
"en": "TM05",
"src": "table"
},
"招式学习器０６": {
"ja": "わざマシン０６",
"en": "TM06",
"src": "table"
},
"招式学习器０７": {
"ja": "わざマシン０７",
"en": "TM07",
"src": "table"
},
"招式学习器０８": {
"ja": "わざマシン０８",
"en": "TM08",
"src": "table"
},
"招式学习器０９": {
"ja": "わざマシン０９",
"en": "TM09",
"src": "table"
},
"招式学习器１０": {
"ja": "わざマシン１０",
"en": "TM10",
"src": "table"
},
"招式学习器１１": {
"ja": "わざマシン１１",
"en": "TM11",
"src": "table"
},
"招式学习器１２": {
"ja": "わざマシン１２",
"en": "TM12",
"src": "table"
},
"招式学习器１３": {
"ja": "わざマシン１３",
"en": "TM13",
"src": "table"
},
"招式学习器１４": {
"ja": "わざマシン１４",
"en": "TM14",
"src": "table"
},
"招式学习器１５": {
"ja": "わざマシン１５",
"en": "TM15",
"src": "table"
},
"招式学习器１６": {
"ja": "わざマシン１６",
"en": "TM16",
"src": "table"
},
"招式学习器１７": {
"ja": "わざマシン１７",
"en": "TM17",
"src": "table"
},
"招式学习器１８": {
"ja": "わざマシン１８",
"en": "TM18",
"src": "table"
},
"招式学习器１９": {
"ja": "わざマシン１９",
"en": "TM19",
"src": "table"
},
"招式学习器２０": {
"ja": "わざマシン２０",
"en": "TM20",
"src": "table"
},
"招式学习器２１": {
"ja": "わざマシン２１",
"en": "TM21",
"src": "table"
},
"招式学习器２２": {
"ja": "わざマシン２２",
"en": "TM22",
"src": "table"
},
"招式学习器２３": {
"ja": "わざマシン２３",
"en": "TM23",
"src": "table"
},
"招式学习器２４": {
"ja": "わざマシン２４",
"en": "TM24",
"src": "table"
},
"招式学习器２５": {
"ja": "わざマシン２５",
"en": "TM25",
"src": "table"
},
"招式学习器２６": {
"ja": "わざマシン２６",
"en": "TM26",
"src": "table"
},
"招式学习器２７": {
"ja": "わざマシン２７",
"en": "TM27",
"src": "table"
},
"招式学习器２８": {
"ja": "わざマシン２８",
"en": "TM28",
"src": "table"
},
"招式学习器２９": {
"ja": "わざマシン２９",
"en": "TM29",
"src": "table"
},
"招式学习器３０": {
"ja": "わざマシン３０",
"en": "TM30",
"src": "table"
},
"招式学习器３１": {
"ja": "わざマシン３１",
"en": "TM31",
"src": "table"
},
"招式学习器３２": {
"ja": "わざマシン３２",
"en": "TM32",
"src": "table"
},
"招式学习器３３": {
"ja": "わざマシン３３",
"en": "TM33",
"src": "table"
},
"招式学习器３４": {
"ja": "わざマシン３４",
"en": "TM34",
"src": "table"
},
"招式学习器３５": {
"ja": "わざマシン３５",
"en": "TM35",
"src": "table"
},
"招式学习器３６": {
"ja": "わざマシン３６",
"en": "TM36",
"src": "table"
},
"招式学习器３７": {
"ja": "わざマシン３７",
"en": "TM37",
"src": "table"
},
"招式学习器３８": {
"ja": "わざマシン３８",
"en": "TM38",
"src": "table"
},
"招式学习器３９": {
"ja": "わざマシン３９",
"en": "TM39",
"src": "table"
},
"招式学习器４０": {
"ja": "わざマシン４０",
"en": "TM40",
"src": "table"
},
"招式学习器４１": {
"ja": "わざマシン４１",
"en": "TM41",
"src": "table"
},
"招式学习器４２": {
"ja": "わざマシン４２",
"en": "TM42",
"src": "table"
},
"招式学习器４３": {
"ja": "わざマシン４３",
"en": "TM43",
"src": "table"
},
"招式学习器４４": {
"ja": "わざマシン４４",
"en": "TM44",
"src": "table"
},
"招式学习器４５": {
"ja": "わざマシン４５",
"en": "TM45",
"src": "table"
},
"招式学习器４６": {
"ja": "わざマシン４６",
"en": "TM46",
"src": "table"
},
"招式学习器４７": {
"ja": "わざマシン４７",
"en": "TM47",
"src": "table"
},
"招式学习器４８": {
"ja": "わざマシン４８",
"en": "TM48",
"src": "table"
},
"招式学习器４９": {
"ja": "わざマシン４９",
"en": "TM49",
"src": "table"
},
"招式学习器５０": {
"ja": "わざマシン５０",
"en": "TM50",
"src": "table"
},
"秘传学习器０１": {
"ja": "ひでんマシン０１",
"en": "HM01",
"src": "table"
},
"秘传学习器０２": {
"ja": "ひでんマシン０２",
"en": "HM02",
"src": "table"
},
"秘传学习器０３": {
"ja": "ひでんマシン０３",
"en": "HM03",
"src": "table"
},
"秘传学习器０４": {
"ja": "ひでんマシン０４",
"en": "HM04",
"src": "table"
},
"秘传学习器０５": {
"ja": "ひでんマシン０５",
"en": "HM05",
"src": "table"
},
"秘传学习器０６": {
"ja": "ひでんマシン０６",
"en": "HM06",
"src": "table"
},
"秘传学习器０７": {
"ja": "ひでんマシン０７",
"en": "HM07",
"src": "table"
},
"秘传学习器０８": {
"ja": "ひでんマシン０８",
"en": "HM08",
"src": "table"
},
"包裹": {
"ja": "おとどけもの",
"en": "Oak's Parcel",
"src": "table"
},
"宝可梦之笛": {
"ja": "ポケモンのふえ",
"en": "Poké Flute",
"src": "table"
},
"秘密钥匙": {
"ja": "ひみつのカギ",
"en": "Secret Key",
"src": "table"
},
"兑换券": {
"ja": "ひきかえけん",
"en": "Bike Voucher",
"src": "table"
},
"金假牙": {
"ja": "きんのいれば",
"en": "Gold Teeth",
"src": "table"
},
"秘密琥珀": {
"ja": "ひみつのコハク",
"en": "Old Amber",
"src": "table"
},
"钥匙卡": {
"ja": "カードキー",
"en": "Card Key",
"src": "table"
},
"电梯钥匙": {
"ja": "エレベータのカギ",
"en": "Lift Key",
"src": "table"
},
"贝壳化石": {
"ja": "かいのカセキ",
"en": "Helix Fossil",
"src": "table"
},
"甲壳化石": {
"ja": "こうらのカセキ",
"en": "Dome Fossil",
"src": "table"
},
"西尔佛检视镜": {
"ja": "シルフスコープ",
"en": "Silph Scope",
"src": "table"
},
"自行车": {
"ja": "じてんしゃ",
"en": "Bicycle",
"src": "table"
},
"城镇地图": {
"ja": "タウンマップ",
"en": "Town Map",
"src": "table"
},
"对战搜寻器": {
"ja": "バトルサーチャー",
"en": "Vs. Seeker",
"src": "table"
},
"声音记录器": {
"ja": "ボイスチェッカー",
"en": "Fame Checker",
"src": "table"
},
"招式学习器盒": {
"ja": "わざマシンケース",
"en": "TM Case",
"src": "table"
},
"树果袋": {
"ja": "きのみぶくろ",
"en": "Berry Pouch",
"src": "table"
},
"教学电视": {
"ja": "おしえテレビ",
"en": "Teachy TV",
"src": "table"
},
"三岛通行船券": {
"ja": "トライパス",
"en": "Tri-Pass",
"src": "table"
},
"七彩通行船券": {
"ja": "レインボーパス",
"en": "Rainbow Pass",
"src": "table"
},
"茶": {
"ja": "おちゃ",
"en": "Tea",
"src": "table"
},
"神秘船票": {
"ja": "しんぴのチケット",
"en": "MysticTicket",
"src": "table"
},
"极光船票": {
"ja": "オーロラチケット",
"en": "AuroraTicket",
"src": "table"
},
"粉末收集瓶": {
"ja": "こないれ",
"en": "Powder Jar",
"src": "table"
},
"红宝石": {
"ja": "ルビー",
"en": "Ruby",
"src": "table"
},
"蓝宝石": {
"ja": "サファイア",
"en": "Sapphire",
"src": "table"
},
"关闭": {
"ja": "とじる",
"en": "CANCEL",
"src": "table"
}
},
"moves": {
"拍击": {
"ja": "はたく",
"en": "Pound",
"src": "table"
},
"空手劈": {
"ja": "からてチョップ",
"en": "Karate Chop",
"src": "table"
},
"连环巴掌": {
"ja": "おうふくビンタ",
"en": "Double Slap",
"src": "table"
},
"连续拳": {
"ja": "れんぞくパンチ",
"en": "Comet Punch",
"src": "table"
},
"百万吨重拳": {
"ja": "メガトンパンチ",
"en": "Mega Punch",
"src": "table"
},
"聚宝功": {
"ja": "ネコにこばん",
"en": "Pay Day",
"src": "table"
},
"火焰拳": {
"ja": "ほのおのパンチ",
"en": "Fire Punch",
"src": "table"
},
"冰冻拳": {
"ja": "れいとうパンチ",
"en": "Ice Punch",
"src": "table"
},
"雷电拳": {
"ja": "かみなりパンチ",
"en": "Thunder Punch",
"src": "table"
},
"抓": {
"ja": "ひっかく",
"en": "Scratch",
"src": "table"
},
"夹住": {
"ja": "はさむ",
"en": "Vise Grip",
"src": "table"
},
"极落钳": {
"ja": "ハサミギロチン",
"en": "Guillotine",
"src": "table"
},
"旋风刀": {
"ja": "かまいたち",
"en": "Razor Wind",
"src": "table"
},
"剑舞": {
"ja": "つるぎのまい",
"en": "Swords Dance",
"src": "table"
},
"居合劈": {
"ja": "いあいぎり",
"en": "Cut",
"src": "table"
},
"起风": {
"ja": "かぜおこし",
"en": "Gust",
"src": "table"
},
"翅膀攻击": {
"ja": "つばさでうつ",
"en": "Wing Attack",
"src": "table"
},
"吹飞": {
"ja": "ふきとばし",
"en": "Whirlwind",
"src": "table"
},
"飞翔": {
"ja": "そらをとぶ",
"en": "Fly",
"src": "table"
},
"绑紧": {
"ja": "しめつける",
"en": "Bind",
"src": "table"
},
"摔打": {
"ja": "たたきつける",
"en": "Slam",
"src": "table"
},
"藤鞭": {
"ja": "つるのムチ",
"en": "Vine Whip",
"src": "table"
},
"踩踏": {
"ja": "ふみつけ",
"en": "Stomp",
"src": "table"
},
"二连踢": {
"ja": "にどげり",
"en": "Double Kick",
"src": "table"
},
"百万吨重踢": {
"ja": "メガトンキック",
"en": "Mega Kick",
"src": "table"
},
"飞踢": {
"ja": "とびげり",
"en": "Jump Kick",
"src": "table"
},
"回旋踢": {
"ja": "まわしげり",
"en": "Rolling Kick",
"src": "table"
},
"泼沙": {
"ja": "すなかけ",
"en": "Sand Attack",
"src": "table"
},
"头锤": {
"ja": "ずつき",
"en": "Headbutt",
"src": "table"
},
"角撞": {
"ja": "つのでつく",
"en": "Horn Attack",
"src": "table"
},
"乱击": {
"ja": "みだれづき",
"en": "Fury Attack",
"src": "table"
},
"角钻": {
"ja": "つのドリル",
"en": "Horn Drill",
"src": "table"
},
"撞击": {
"ja": "たいあたり",
"en": "Tackle",
"src": "table"
},
"泰山压顶": {
"ja": "のしかかり",
"en": "Body Slam",
"src": "table"
},
"紧束": {
"ja": "まきつく",
"en": "Wrap",
"src": "table"
},
"猛撞": {
"ja": "とっしん",
"en": "Take Down",
"src": "table"
},
"大闹一番": {
"ja": "あばれる",
"en": "Thrash",
"src": "table"
},
"舍身冲撞": {
"ja": "すてみタックル",
"en": "Double-Edge",
"src": "table"
},
"摇尾巴": {
"ja": "しっぽをふる",
"en": "Tail Whip",
"src": "table"
},
"毒针": {
"ja": "どくばり",
"en": "Poison Sting",
"src": "table"
},
"双针": {
"ja": "ダブルニードル",
"en": "Twineedle",
"src": "table"
},
"飞弹针": {
"ja": "ミサイルばり",
"en": "Pin Missile",
"src": "table"
},
"瞪眼": {
"ja": "にらみつける",
"en": "Leer",
"src": "table"
},
"咬住": {
"ja": "かみつく",
"en": "Bite",
"src": "table"
},
"叫声": {
"ja": "なきごえ",
"en": "Growl",
"src": "table"
},
"吼叫": {
"ja": "ほえる",
"en": "Roar",
"src": "table"
},
"唱歌": {
"ja": "うたう",
"en": "Sing",
"src": "table"
},
"超音波": {
"ja": "ちょうおんぱ",
"en": "Supersonic",
"src": "table"
},
"音爆": {
"ja": "ソニックブーム",
"en": "Sonic Boom",
"src": "table"
},
"定身法": {
"ja": "かなしばり",
"en": "Disable",
"src": "table"
},
"溶解液": {
"ja": "ようかいえき",
"en": "Acid",
"src": "table"
},
"火花": {
"ja": "ひのこ",
"en": "Ember",
"src": "table"
},
"喷射火焰": {
"ja": "かえんほうしゃ",
"en": "Flamethrower",
"src": "table"
},
"白雾": {
"ja": "しろいきり",
"en": "Mist",
"src": "table"
},
"水枪": {
"ja": "みずでっぽう",
"en": "Water Gun",
"src": "table"
},
"水炮": {
"ja": "ハイドロポンプ",
"en": "Hydro Pump",
"src": "table"
},
"冲浪": {
"ja": "なみのり",
"en": "Surf",
"src": "table"
},
"冰冻光束": {
"ja": "れいとうビーム",
"en": "Ice Beam",
"src": "table"
},
"暴风雪": {
"ja": "ふぶき",
"en": "Blizzard",
"src": "table"
},
"幻象光线": {
"ja": "サイケこうせん",
"en": "Psybeam",
"src": "table"
},
"泡沫光线": {
"ja": "バブルこうせん",
"en": "Bubble Beam",
"src": "table"
},
"极光束": {
"ja": "オーロラビーム",
"en": "Aurora Beam",
"src": "table"
},
"破坏光线": {
"ja": "はかいこうせん",
"en": "Hyper Beam",
"src": "table"
},
"啄": {
"ja": "つつく",
"en": "Peck",
"src": "table"
},
"啄钻": {
"ja": "ドリルくちばし",
"en": "Drill Peck",
"src": "table"
},
"深渊翻滚": {
"ja": "じごくぐるま",
"en": "Submission",
"src": "table"
},
"踢倒": {
"ja": "けたぐり",
"en": "Low Kick",
"src": "table"
},
"双倍奉还": {
"ja": "カウンター",
"en": "Counter",
"src": "table"
},
"地球上投": {
"ja": "ちきゅうなげ",
"en": "Seismic Toss",
"src": "table"
},
"怪力": {
"ja": "かいりき",
"en": "Strength",
"src": "table"
},
"吸取": {
"ja": "すいとる",
"en": "Absorb",
"src": "table"
},
"超级吸取": {
"ja": "メガドレイン",
"en": "Mega Drain",
"src": "table"
},
"寄生种子": {
"ja": "やどりぎのタネ",
"en": "Leech Seed",
"src": "table"
},
"生长": {
"ja": "せいちょう",
"en": "Growth",
"src": "table"
},
"飞叶快刀": {
"ja": "はっぱカッター",
"en": "Razor Leaf",
"src": "table"
},
"日光束": {
"ja": "ソーラービーム",
"en": "Solar Beam",
"src": "table"
},
"毒粉": {
"ja": "どくのこな",
"en": "Poison Powder",
"src": "table"
},
"麻痹粉": {
"ja": "しびれごな",
"en": "Stun Spore",
"src": "table"
},
"催眠粉": {
"ja": "ねむりごな",
"en": "Sleep Powder",
"src": "table"
},
"花瓣舞": {
"ja": "はなびらのまい",
"en": "Petal Dance",
"src": "table"
},
"吐丝": {
"ja": "いとをはく",
"en": "String Shot",
"src": "table"
},
"龙之怒": {
"ja": "りゅうのいかり",
"en": "Dragon Rage",
"src": "table"
},
"火焰旋涡": {
"ja": "ほのおのうず",
"en": "Fire Spin",
"src": "table"
},
"电击": {
"ja": "でんきショック",
"en": "Thunder Shock",
"src": "table"
},
"十万伏特": {
"ja": "１０まんボルト",
"en": "Thunderbolt",
"src": "table"
},
"电磁波": {
"ja": "でんじは",
"en": "Thunder Wave",
"src": "table"
},
"打雷": {
"ja": "かみなり",
"en": "Thunder",
"src": "table"
},
"落石": {
"ja": "いわおとし",
"en": "Rock Throw",
"src": "table"
},
"地震": {
"ja": "じしん",
"en": "Earthquake",
"src": "table"
},
"地裂": {
"ja": "じわれ",
"en": "Fissure",
"src": "table"
},
"挖洞": {
"ja": "あなをほる",
"en": "Dig",
"src": "table"
},
"剧毒": {
"ja": "どくどく",
"en": "Toxic",
"src": "table"
},
"念力": {
"ja": "ねんりき",
"en": "Confusion",
"src": "table"
},
"精神强念": {
"ja": "サイコキネシス",
"en": "Psychic",
"src": "table"
},
"催眠术": {
"ja": "さいみんじゅつ",
"en": "Hypnosis",
"src": "table"
},
"瑜伽姿势": {
"ja": "ヨガのポーズ",
"en": "Meditate",
"src": "table"
},
"高速移动": {
"ja": "こうそくいどう",
"en": "Agility",
"src": "table"
},
"电光一闪": {
"ja": "でんこうせっか",
"en": "Quick Attack",
"src": "table"
},
"愤怒": {
"ja": "いかり",
"en": "Rage",
"src": "table"
},
"瞬间移动": {
"ja": "テレポート",
"en": "Teleport",
"src": "table"
},
"黑夜魔影": {
"ja": "ナイトヘッド",
"en": "Night Shade",
"src": "table"
},
"模仿": {
"ja": "ものまね",
"en": "Mimic",
"src": "table"
},
"刺耳声": {
"ja": "いやなおと",
"en": "Screech",
"src": "table"
},
"影子分身": {
"ja": "かげぶんしん",
"en": "Double Team",
"src": "table"
},
"自我再生": {
"ja": "じこさいせい",
"en": "Recover",
"src": "table"
},
"变硬": {
"ja": "かたくなる",
"en": "Harden",
"src": "table"
},
"变小": {
"ja": "ちいさくなる",
"en": "Minimize",
"src": "table"
},
"烟幕": {
"ja": "えんまく",
"en": "Smokescreen",
"src": "table"
},
"奇异之光": {
"ja": "あやしいひかり",
"en": "Confuse Ray",
"src": "table"
},
"缩入壳中": {
"ja": "からにこもる",
"en": "Withdraw",
"src": "table"
},
"变圆": {
"ja": "まるくなる",
"en": "Defense Curl",
"src": "table"
},
"屏障": {
"ja": "バリアー",
"en": "Barrier",
"src": "table"
},
"光墙": {
"ja": "ひかりのかべ",
"en": "Light Screen",
"src": "table"
},
"黑雾": {
"ja": "くろいきり",
"en": "Haze",
"src": "table"
},
"反射壁": {
"ja": "リフレクター",
"en": "Reflect",
"src": "table"
},
"聚气": {
"ja": "きあいだめ",
"en": "Focus Energy",
"src": "table"
},
"忍耐": {
"ja": "がまん",
"en": "Bide",
"src": "table"
},
"挥指": {
"ja": "ゆびをふる",
"en": "Metronome",
"src": "table"
},
"鹦鹉学舌": {
"ja": "オウムがえし",
"en": "Mirror Move",
"src": "table"
},
"玉石俱碎": {
"ja": "じばく",
"en": "Self-Destruct",
"src": "table"
},
"炸蛋": {
"ja": "タマゴばくだん",
"en": "Egg Bomb",
"src": "table"
},
"舌舔": {
"ja": "したでなめる",
"en": "Lick",
"src": "table"
},
"浊雾": {
"ja": "スモッグ",
"en": "Smog",
"src": "table"
},
"污泥攻击": {
"ja": "ヘドロこうげき",
"en": "Sludge",
"src": "table"
},
"骨棒": {
"ja": "ホネこんぼう",
"en": "Bone Club",
"src": "table"
},
"大字爆炎": {
"ja": "だいもんじ",
"en": "Fire Blast",
"src": "table"
},
"攀瀑": {
"ja": "たきのぼり",
"en": "Waterfall",
"src": "table"
},
"贝壳夹击": {
"ja": "からではさむ",
"en": "Clamp",
"src": "table"
},
"高速星星": {
"ja": "スピードスター",
"en": "Swift",
"src": "table"
},
"火箭头锤": {
"ja": "ロケットずつき",
"en": "Skull Bash",
"src": "table"
},
"尖刺加农炮": {
"ja": "とげキャノン",
"en": "Spike Cannon",
"src": "table"
},
"缠绕": {
"ja": "からみつく",
"en": "Constrict",
"src": "table"
},
"瞬间失忆": {
"ja": "ドわすれ",
"en": "Amnesia",
"src": "table"
},
"折弯汤匙": {
"ja": "スプーンまげ",
"en": "Kinesis",
"src": "table"
},
"生蛋": {
"ja": "タマゴうみ",
"en": "Soft-Boiled",
"src": "table"
},
"飞膝踢": {
"ja": "とびひざげり",
"en": "High Jump Kick",
"src": "table"
},
"大蛇瞪眼": {
"ja": "へびにらみ",
"en": "Glare",
"src": "table"
},
"食梦": {
"ja": "ゆめくい",
"en": "Dream Eater",
"src": "table"
},
"毒瓦斯": {
"ja": "どくガス",
"en": "Poison Gas",
"src": "table"
},
"投球": {
"ja": "たまなげ",
"en": "Barrage",
"src": "table"
},
"汲取": {
"ja": "きゅうけつ",
"en": "Leech Life",
"src": "table"
},
"恶魔之吻": {
"ja": "あくまのキッス",
"en": "Lovely Kiss",
"src": "table"
},
"神鸟猛击": {
"ja": "ゴッドバード",
"en": "Sky Attack",
"src": "table"
},
"变身": {
"ja": "へんしん",
"en": "Transform",
"src": "table"
},
"泡沫": {
"ja": "あわ",
"en": "Bubble",
"src": "table"
},
"迷昏拳": {
"ja": "ピヨピヨパンチ",
"en": "Dizzy Punch",
"src": "table"
},
"蘑菇孢子": {
"ja": "キノコのほうし",
"en": "Spore",
"src": "table"
},
"闪光": {
"ja": "フラッシュ",
"en": "Flash",
"src": "table"
},
"精神波": {
"ja": "サイコウェーブ",
"en": "Psywave",
"src": "table"
},
"跃起": {
"ja": "はねる",
"en": "Splash",
"src": "table"
},
"溶化": {
"ja": "とける",
"en": "Acid Armor",
"src": "table"
},
"蟹钳锤": {
"ja": "クラブハンマー",
"en": "Crabhammer",
"src": "table"
},
"大爆炸": {
"ja": "だいばくはつ",
"en": "Explosion",
"src": "table"
},
"乱抓": {
"ja": "みだれひっかき",
"en": "Fury Swipes",
"src": "table"
},
"骨头回力镖": {
"ja": "ホネブーメラン",
"en": "Bonemerang",
"src": "table"
},
"睡觉": {
"ja": "ねむる",
"en": "Rest",
"src": "table"
},
"岩崩": {
"ja": "いわなだれ",
"en": "Rock Slide",
"src": "table"
},
"终结门牙": {
"ja": "ひっさつまえば",
"en": "Hyper Fang",
"src": "table"
},
"棱角化": {
"ja": "かくばる",
"en": "Sharpen",
"src": "table"
},
"纹理": {
"ja": "テクスチャー",
"en": "Conversion",
"src": "table"
},
"三重攻击": {
"ja": "トライアタック",
"en": "Tri Attack",
"src": "table"
},
"愤怒门牙": {
"ja": "いかりのまえば",
"en": "Super Fang",
"src": "table"
},
"劈开": {
"ja": "きりさく",
"en": "Slash",
"src": "table"
},
"替身": {
"ja": "みがわり",
"en": "Substitute",
"src": "table"
},
"挣扎": {
"ja": "わるあがき",
"en": "Struggle",
"src": "table"
},
"写生": {
"ja": "スケッチ",
"en": "Sketch",
"src": "table"
},
"三连踢": {
"ja": "トリプルキック",
"en": "Triple Kick",
"src": "table"
},
"小偷": {
"ja": "どろぼう",
"en": "Thief",
"src": "table"
},
"蛛网": {
"ja": "クモのす",
"en": "Spider Web",
"src": "table"
},
"心之眼": {
"ja": "こころのめ",
"en": "Mind Reader",
"src": "table"
},
"恶梦": {
"ja": "あくむ",
"en": "Nightmare",
"src": "table"
},
"火焰轮": {
"ja": "かえんぐるま",
"en": "Flame Wheel",
"src": "table"
},
"打鼾": {
"ja": "いびき",
"en": "Snore",
"src": "table"
},
"咒术": {
"ja": "のろい",
"en": "Curse",
"src": "table"
},
"抓狂": {
"ja": "じたばた",
"en": "Flail",
"src": "table"
},
"纹理２": {
"ja": "テクスチャー２",
"en": "Conversion 2",
"src": "table"
},
"气旋攻击": {
"ja": "エアロブラスト",
"en": "Aeroblast",
"src": "table"
},
"棉孢子": {
"ja": "わたほうし",
"en": "Cotton Spore",
"src": "table"
},
"绝处逢生": {
"ja": "きしかいせい",
"en": "Reversal",
"src": "table"
},
"怨恨": {
"ja": "うらみ",
"en": "Spite",
"src": "table"
},
"细雪": {
"ja": "こなゆき",
"en": "Powder Snow",
"src": "table"
},
"守住": {
"ja": "まもる",
"en": "Protect",
"src": "table"
},
"音速拳": {
"ja": "マッハパンチ",
"en": "Mach Punch",
"src": "table"
},
"可怕面孔": {
"ja": "こわいかお",
"en": "Scary Face",
"src": "table"
},
"出奇一击": {
"ja": "だましうち",
"en": "Feint Attack",
"src": "table"
},
"天使之吻": {
"ja": "てんしのキッス",
"en": "Sweet Kiss",
"src": "table"
},
"腹鼓": {
"ja": "はらだいこ",
"en": "Belly Drum",
"src": "table"
},
"污泥炸弹": {
"ja": "ヘドロばくだん",
"en": "Sludge Bomb",
"src": "table"
},
"掷泥": {
"ja": "どろかけ",
"en": "Mud-Slap",
"src": "table"
},
"章鱼桶炮": {
"ja": "オクタンほう",
"en": "Octazooka",
"src": "table"
},
"撒菱": {
"ja": "まきびし",
"en": "Spikes",
"src": "table"
},
"电磁炮": {
"ja": "でんじほう",
"en": "Zap Cannon",
"src": "table"
},
"识破": {
"ja": "みやぶる",
"en": "Foresight",
"src": "table"
},
"同命": {
"ja": "みちづれ",
"en": "Destiny Bond",
"src": "table"
},
"终焉之歌": {
"ja": "ほろびのうた",
"en": "Perish Song",
"src": "table"
},
"冰冻之风": {
"ja": "こごえるかぜ",
"en": "Icy Wind",
"src": "table"
},
"看穿": {
"ja": "みきり",
"en": "Detect",
"src": "table"
},
"骨棒乱打": {
"ja": "ボーンラッシュ",
"en": "Bone Rush",
"src": "table"
},
"锁定": {
"ja": "ロックオン",
"en": "Lock-On",
"src": "table"
},
"逆鳞": {
"ja": "げきりん",
"en": "Outrage",
"src": "table"
},
"沙暴": {
"ja": "すなあらし",
"en": "Sandstorm",
"src": "table"
},
"终极吸取": {
"ja": "ギガドレイン",
"en": "Giga Drain",
"src": "table"
},
"挺住": {
"ja": "こらえる",
"en": "Endure",
"src": "table"
},
"撒娇": {
"ja": "あまえる",
"en": "Charm",
"src": "table"
},
"滚动": {
"ja": "ころがる",
"en": "Rollout",
"src": "table"
},
"点到为止": {
"ja": "みねうち",
"en": "False Swipe",
"src": "table"
},
"虚张声势": {
"ja": "いばる",
"en": "Swagger",
"src": "table"
},
"喝牛奶": {
"ja": "ミルクのみ",
"en": "Milk Drink",
"src": "table"
},
"电光": {
"ja": "スパーク",
"en": "Spark",
"src": "table"
},
"连斩": {
"ja": "れんぞくぎり",
"en": "Fury Cutter",
"src": "table"
},
"钢翼": {
"ja": "はがねのつばさ",
"en": "Steel Wing",
"src": "table"
},
"黑色目光": {
"ja": "くろいまなざし",
"en": "Mean Look",
"src": "table"
},
"迷人": {
"ja": "メロメロ",
"en": "Attract",
"src": "table"
},
"梦话": {
"ja": "ねごと",
"en": "Sleep Talk",
"src": "table"
},
"治愈铃声": {
"ja": "いやしのすず",
"en": "Heal Bell",
"src": "table"
},
"报恩": {
"ja": "おんがえし",
"en": "Return",
"src": "table"
},
"礼物": {
"ja": "プレゼント",
"en": "Present",
"src": "table"
},
"迁怒": {
"ja": "やつあたり",
"en": "Frustration",
"src": "table"
},
"神秘守护": {
"ja": "しんぴのまもり",
"en": "Safeguard",
"src": "table"
},
"分担痛楚": {
"ja": "いたみわけ",
"en": "Pain Split",
"src": "table"
},
"神圣之火": {
"ja": "せいなるほのお",
"en": "Sacred Fire",
"src": "table"
},
"震级": {
"ja": "マグニチュード",
"en": "Magnitude",
"src": "table"
},
"爆裂拳": {
"ja": "ばくれつパンチ",
"en": "Dynamic Punch",
"src": "table"
},
"超级角击": {
"ja": "メガホーン",
"en": "Megahorn",
"src": "table"
},
"龙息": {
"ja": "りゅうのいぶき",
"en": "Dragon Breath",
"src": "table"
},
"接棒": {
"ja": "バトンタッチ",
"en": "Baton Pass",
"src": "table"
},
"再来一次": {
"ja": "アンコール",
"en": "Encore",
"src": "table"
},
"追打": {
"ja": "おいうち",
"en": "Pursuit",
"src": "table"
},
"高速旋转": {
"ja": "こうそくスピン",
"en": "Rapid Spin",
"src": "table"
},
"甜甜香气": {
"ja": "あまいかおり",
"en": "Sweet Scent",
"src": "table"
},
"铁尾": {
"ja": "アイアンテール",
"en": "Iron Tail",
"src": "table"
},
"金属爪": {
"ja": "メタルクロー",
"en": "Metal Claw",
"src": "table"
},
"借力摔": {
"ja": "あてみなげ",
"en": "Vital Throw",
"src": "table"
},
"晨光": {
"ja": "あさのひざし",
"en": "Morning Sun",
"src": "table"
},
"光合作用": {
"ja": "こうごうせい",
"en": "Synthesis",
"src": "table"
},
"月光": {
"ja": "つきのひかり",
"en": "Moonlight",
"src": "table"
},
"觉醒力量": {
"ja": "めざめるパワー",
"en": "Hidden Power",
"src": "table"
},
"十字劈": {
"ja": "クロスチョップ",
"en": "Cross Chop",
"src": "table"
},
"龙卷风": {
"ja": "たつまき",
"en": "Twister",
"src": "table"
},
"求雨": {
"ja": "あまごい",
"en": "Rain Dance",
"src": "table"
},
"大晴天": {
"ja": "にほんばれ",
"en": "Sunny Day",
"src": "table"
},
"咬碎": {
"ja": "かみくだく",
"en": "Crunch",
"src": "table"
},
"镜面反射": {
"ja": "ミラーコート",
"en": "Mirror Coat",
"src": "table"
},
"自我暗示": {
"ja": "じこあんじ",
"en": "Psych Up",
"src": "table"
},
"神速": {
"ja": "しんそく",
"en": "Extreme Speed",
"src": "table"
},
"原始之力": {
"ja": "げんしのちから",
"en": "Ancient Power",
"src": "table"
},
"暗影球": {
"ja": "シャドーボール",
"en": "Shadow Ball",
"src": "table"
},
"预知未来": {
"ja": "みらいよち",
"en": "Future Sight",
"src": "table"
},
"碎岩": {
"ja": "いわくだき",
"en": "Rock Smash",
"src": "table"
},
"潮旋": {
"ja": "うずしお",
"en": "Whirlpool",
"src": "table"
},
"围攻": {
"ja": "ふくろだたき",
"en": "Beat Up",
"src": "table"
},
"击掌奇袭": {
"ja": "ねこだまし",
"en": "Fake Out",
"src": "table"
},
"吵闹": {
"ja": "さわぐ",
"en": "Uproar",
"src": "table"
},
"蓄力": {
"ja": "たくわえる",
"en": "Stockpile",
"src": "table"
},
"喷出": {
"ja": "はきだす",
"en": "Spit Up",
"src": "table"
},
"吞下": {
"ja": "のみこむ",
"en": "Swallow",
"src": "table"
},
"热风": {
"ja": "ねっぷう",
"en": "Heat Wave",
"src": "table"
},
"冰雹": {
"ja": "あられ",
"en": "Hail",
"src": "table"
},
"无理取闹": {
"ja": "いちゃもん",
"en": "Torment",
"src": "table"
},
"吹捧": {
"ja": "おだてる",
"en": "Flatter",
"src": "table"
},
"磷火": {
"ja": "おにび",
"en": "Will-O-Wisp",
"src": "table"
},
"临别礼物": {
"ja": "おきみやげ",
"en": "Memento",
"src": "table"
},
"硬撑": {
"ja": "からげんき",
"en": "Facade",
"src": "table"
},
"真气拳": {
"ja": "きあいパンチ",
"en": "Focus Punch",
"src": "table"
},
"清醒": {
"ja": "きつけ",
"en": "Smelling Salts",
"src": "table"
},
"看我嘛": {
"ja": "このゆびとまれ",
"en": "Follow Me",
"src": "table"
},
"自然之力": {
"ja": "しぜんのちから",
"en": "Nature Power",
"src": "table"
},
"充电": {
"ja": "じゅうでん",
"en": "Charge",
"src": "table"
},
"挑衅": {
"ja": "ちょうはつ",
"en": "Taunt",
"src": "table"
},
"帮助": {
"ja": "てだすけ",
"en": "Helping Hand",
"src": "table"
},
"戏法": {
"ja": "トリック",
"en": "Trick",
"src": "table"
},
"扮演": {
"ja": "なりきり",
"en": "Role Play",
"src": "table"
},
"祈愿": {
"ja": "ねがいごと",
"en": "Wish",
"src": "table"
},
"借助": {
"ja": "ねこのて",
"en": "Assist",
"src": "table"
},
"扎根": {
"ja": "ねをはる",
"en": "Ingrain",
"src": "table"
},
"蛮力": {
"ja": "ばかぢから",
"en": "Superpower",
"src": "table"
},
"魔法反射": {
"ja": "マジックコート",
"en": "Magic Coat",
"src": "table"
},
"回收利用": {
"ja": "リサイクル",
"en": "Recycle",
"src": "table"
},
"报复": {
"ja": "リベンジ",
"en": "Revenge",
"src": "table"
},
"劈瓦": {
"ja": "かわらわり",
"en": "Brick Break",
"src": "table"
},
"哈欠": {
"ja": "あくび",
"en": "Yawn",
"src": "table"
},
"拍落": {
"ja": "はたきおとす",
"en": "Knock Off",
"src": "table"
},
"蛮干": {
"ja": "がむしゃら",
"en": "Endeavor",
"src": "table"
},
"喷火": {
"ja": "ふんか",
"en": "Eruption",
"src": "table"
},
"特性互换": {
"ja": "スキルスワップ",
"en": "Skill Swap",
"src": "table"
},
"封印": {
"ja": "ふういん",
"en": "Imprison",
"src": "table"
},
"焕然一新": {
"ja": "リフレッシュ",
"en": "Refresh",
"src": "table"
},
"怨念": {
"ja": "おんねん",
"en": "Grudge",
"src": "table"
},
"化为己用": {
"ja": "よこどり",
"en": "Snatch",
"src": "table"
},
"秘密之力": {
"ja": "ひみつのちから",
"en": "Secret Power",
"src": "table"
},
"潜水": {
"ja": "ダイビング",
"en": "Dive",
"src": "table"
},
"猛推": {
"ja": "つっぱり",
"en": "Arm Thrust",
"src": "table"
},
"保护色": {
"ja": "ほごしょく",
"en": "Camouflage",
"src": "table"
},
"萤火": {
"ja": "ほたるび",
"en": "Tail Glow",
"src": "table"
},
"洁净光芒": {
"ja": "ラスターパージ",
"en": "Luster Purge",
"src": "table"
},
"薄雾球": {
"ja": "ミストボール",
"en": "Mist Ball",
"src": "table"
},
"羽毛舞": {
"ja": "フェザーダンス",
"en": "Feather Dance",
"src": "table"
},
"摇晃舞": {
"ja": "フラフラダンス",
"en": "Teeter Dance",
"src": "table"
},
"火焰踢": {
"ja": "ブレイズキック",
"en": "Blaze Kick",
"src": "table"
},
"玩泥巴": {
"ja": "どろあそび",
"en": "Mud Sport",
"src": "table"
},
"冰球": {
"ja": "アイスボール",
"en": "Ice Ball",
"src": "table"
},
"尖刺臂": {
"ja": "ニードルアーム",
"en": "Needle Arm",
"src": "table"
},
"偷懒": {
"ja": "なまける",
"en": "Slack Off",
"src": "table"
},
"巨声": {
"ja": "ハイパーボイス",
"en": "Hyper Voice",
"src": "table"
},
"剧毒牙": {
"ja": "どくどくのキバ",
"en": "Poison Fang",
"src": "table"
},
"撕裂爪": {
"ja": "ブレイククロー",
"en": "Crush Claw",
"src": "table"
},
"爆炸烈焰": {
"ja": "ブラストバーン",
"en": "Blast Burn",
"src": "table"
},
"加农水炮": {
"ja": "ハイドロカノン",
"en": "Hydro Cannon",
"src": "table"
},
"彗星拳": {
"ja": "コメットパンチ",
"en": "Meteor Mash",
"src": "table"
},
"惊吓": {
"ja": "おどろかす",
"en": "Astonish",
"src": "table"
},
"气象球": {
"ja": "ウェザーボール",
"en": "Weather Ball",
"src": "table"
},
"芳香治疗": {
"ja": "アロマセラピー",
"en": "Aromatherapy",
"src": "table"
},
"假哭": {
"ja": "うそなき",
"en": "Fake Tears",
"src": "table"
},
"空气利刃": {
"ja": "エアカッター",
"en": "Air Cutter",
"src": "table"
},
"过热": {
"ja": "オーバーヒート",
"en": "Overheat",
"src": "table"
},
"气味侦测": {
"ja": "かぎわける",
"en": "Odor Sleuth",
"src": "table"
},
"岩石封锁": {
"ja": "がんせきふうじ",
"en": "Rock Tomb",
"src": "table"
},
"银色旋风": {
"ja": "ぎんいろのかぜ",
"en": "Silver Wind",
"src": "table"
},
"金属音": {
"ja": "きんぞくおん",
"en": "Metal Sound",
"src": "table"
},
"草笛": {
"ja": "くさぶえ",
"en": "Grass Whistle",
"src": "table"
},
"挠痒": {
"ja": "くすぐる",
"en": "Tickle",
"src": "table"
},
"宇宙力量": {
"ja": "コスモパワー",
"en": "Cosmic Power",
"src": "table"
},
"喷水": {
"ja": "しおふき",
"en": "Water Spout",
"src": "table"
},
"信号光束": {
"ja": "シグナルビーム",
"en": "Signal Beam",
"src": "table"
},
"暗影拳": {
"ja": "シャドーパンチ",
"en": "Shadow Punch",
"src": "table"
},
"神通力": {
"ja": "じんつうりき",
"en": "Extrasensory",
"src": "table"
},
"冲天拳": {
"ja": "スカイアッパー",
"en": "Sky Uppercut",
"src": "table"
},
"流沙深渊": {
"ja": "すなじごく",
"en": "Sand Tomb",
"src": "table"
},
"绝对零度": {
"ja": "ぜったいれいど",
"en": "Sheer Cold",
"src": "table"
},
"浊流": {
"ja": "だくりゅう",
"en": "Muddy Water",
"src": "table"
},
"种子机关枪": {
"ja": "タネマシンガン",
"en": "Bullet Seed",
"src": "table"
},
"燕返": {
"ja": "つばめがえし",
"en": "Aerial Ace",
"src": "table"
},
"冰锥": {
"ja": "つららばり",
"en": "Icicle Spear",
"src": "table"
},
"铁壁": {
"ja": "てっぺき",
"en": "Iron Defense",
"src": "table"
},
"挡路": {
"ja": "とおせんぼう",
"en": "Block",
"src": "table"
},
"长嚎": {
"ja": "とおぼえ",
"en": "Howl",
"src": "table"
},
"龙爪": {
"ja": "ドラゴンクロー",
"en": "Dragon Claw",
"src": "table"
},
"疯狂植物": {
"ja": "ハードプラント",
"en": "Frenzy Plant",
"src": "table"
},
"健美": {
"ja": "ビルドアップ",
"en": "Bulk Up",
"src": "table"
},
"弹跳": {
"ja": "とびはねる",
"en": "Bounce",
"src": "table"
},
"泥巴射击": {
"ja": "マッドショット",
"en": "Mud Shot",
"src": "table"
},
"毒尾": {
"ja": "ポイズンテール",
"en": "Poison Tail",
"src": "table"
},
"渴望": {
"ja": "ほしがる",
"en": "Covet",
"src": "table"
},
"伏特攻击": {
"ja": "ボルテッカー",
"en": "Volt Tackle",
"src": "table"
},
"魔法叶": {
"ja": "マジカルリーフ",
"en": "Magical Leaf",
"src": "table"
},
"玩水": {
"ja": "みずあそび",
"en": "Water Sport",
"src": "table"
},
"冥想": {
"ja": "めいそう",
"en": "Calm Mind",
"src": "table"
},
"叶刃": {
"ja": "リーフブレード",
"en": "Leaf Blade",
"src": "table"
},
"龙之舞": {
"ja": "りゅうのまい",
"en": "Dragon Dance",
"src": "table"
},
"岩石爆击": {
"ja": "ロックブラスト",
"en": "Rock Blast",
"src": "table"
},
"电击波": {
"ja": "でんげきは",
"en": "Shock Wave",
"src": "table"
},
"水之波动": {
"ja": "みずのはどう",
"en": "Water Pulse",
"src": "table"
},
"破灭之愿": {
"ja": "はめつのねがい",
"en": "Doom Desire",
"src": "table"
},
"精神突进": {
"ja": "サイコブースト",
"en": "Psycho Boost",
"src": "table"
}
},
"abilities": {
"(无)": {
"ja": "(なし)",
"en": "(None)",
"src": "table"
},
"恶臭": {
"ja": "あくしゅう",
"en": "Stench",
"src": "table"
},
"降雨": {
"ja": "あめふらし",
"en": "Drizzle",
"src": "table"
},
"加速": {
"ja": "かそく",
"en": "Speed Boost",
"src": "table"
},
"战斗盔甲": {
"ja": "カブトアーマー",
"en": "Battle Armor",
"src": "table"
},
"结实": {
"ja": "がんじょう",
"en": "Sturdy",
"src": "table"
},
"湿气": {
"ja": "しめりけ",
"en": "Damp",
"src": "table"
},
"柔软": {
"ja": "じゅうなん",
"en": "Limber",
"src": "table"
},
"沙隐": {
"ja": "すながくれ",
"en": "Sand Veil",
"src": "table"
},
"静电": {
"ja": "せいでんき",
"en": "Static",
"src": "table"
},
"蓄电": {
"ja": "ちくでん",
"en": "Volt Absorb",
"src": "table"
},
"储水": {
"ja": "ちょすい",
"en": "Water Absorb",
"src": "table"
},
"迟钝": {
"ja": "どんかん",
"en": "Oblivious",
"src": "table"
},
"无关天气": {
"ja": "ノーてんき",
"en": "Cloud Nine",
"src": "table"
},
"复眼": {
"ja": "ふくがん",
"en": "Compound Eyes",
"src": "table"
},
"不眠": {
"ja": "ふみん",
"en": "Insomnia",
"src": "table"
},
"变色": {
"ja": "へんしょく",
"en": "Color Change",
"src": "table"
},
"免疫": {
"ja": "めんえき",
"en": "Immunity",
"src": "table"
},
"引火": {
"ja": "もらいび",
"en": "Flash Fire",
"src": "table"
},
"鳞粉": {
"ja": "りんぷん",
"en": "Shield Dust",
"src": "table"
},
"我行我素": {
"ja": "マイペース",
"en": "Own Tempo",
"src": "table"
},
"吸盘": {
"ja": "きゅうばん",
"en": "Suction Cups",
"src": "table"
},
"威吓": {
"ja": "いかく",
"en": "Intimidate",
"src": "table"
},
"踩影": {
"ja": "かげふみ",
"en": "Shadow Tag",
"src": "table"
},
"粗糙皮肤": {
"ja": "さめはだ",
"en": "Rough Skin",
"src": "table"
},
"神奇守护": {
"ja": "ふしぎなまもり",
"en": "Wonder Guard",
"src": "table"
},
"飘浮": {
"ja": "ふゆう",
"en": "Levitate",
"src": "table"
},
"孢子": {
"ja": "ほうし",
"en": "Effect Spore",
"src": "table"
},
"同步": {
"ja": "シンクロ",
"en": "Synchronize",
"src": "table"
},
"恒净之躯": {
"ja": "クリアボディ",
"en": "Clear Body",
"src": "table"
},
"自然回复": {
"ja": "しぜんかいふく",
"en": "Natural Cure",
"src": "table"
},
"避雷针": {
"ja": "ひらいしん",
"en": "Lightning Rod",
"src": "table"
},
"天恩": {
"ja": "てんのめぐみ",
"en": "Serene Grace",
"src": "table"
},
"悠游自如": {
"ja": "すいすい",
"en": "Swift Swim",
"src": "table"
},
"叶绿素": {
"ja": "ようりょくそ",
"en": "Chlorophyll",
"src": "table"
},
"发光": {
"ja": "はっこう",
"en": "Illuminate",
"src": "table"
},
"复制": {
"ja": "トレース",
"en": "Trace",
"src": "table"
},
"大力士": {
"ja": "ちからもち",
"en": "Huge Power",
"src": "table"
},
"毒刺": {
"ja": "どくのトゲ",
"en": "Poison Point",
"src": "table"
},
"精神力": {
"ja": "せいしんりょく",
"en": "Inner Focus",
"src": "table"
},
"熔岩铠甲": {
"ja": "マグマのよろい",
"en": "Magma Armor",
"src": "table"
},
"水幕": {
"ja": "みずのベール",
"en": "Water Veil",
"src": "table"
},
"磁力": {
"ja": "じりょく",
"en": "Magnet Pull",
"src": "table"
},
"隔音": {
"ja": "ぼうおん",
"en": "Soundproof",
"src": "table"
},
"雨盘": {
"ja": "あめうけざら",
"en": "Rain Dish",
"src": "table"
},
"扬沙": {
"ja": "すなおこし",
"en": "Sand Stream",
"src": "table"
},
"压迫感": {
"ja": "プレッシャー",
"en": "Pressure",
"src": "table"
},
"厚脂肪": {
"ja": "あついしぼう",
"en": "Thick Fat",
"src": "table"
},
"早起": {
"ja": "はやおき",
"en": "Early Bird",
"src": "table"
},
"火焰之躯": {
"ja": "ほのおのからだ",
"en": "Flame Body",
"src": "table"
},
"逃跑": {
"ja": "にげあし",
"en": "Run Away",
"src": "table"
},
"锐利目光": {
"ja": "するどいめ",
"en": "Keen Eye",
"src": "table"
},
"怪力钳": {
"ja": "かいりきバサミ",
"en": "Hyper Cutter",
"src": "table"
},
"捡拾": {
"ja": "ものひろい",
"en": "Pickup",
"src": "table"
},
"懒惰": {
"ja": "なまけ",
"en": "Truant",
"src": "table"
},
"活力": {
"ja": "はりきり",
"en": "Hustle",
"src": "table"
},
"迷人之躯": {
"ja": "メロメロボディ",
"en": "Cute Charm",
"src": "table"
},
"正电": {
"ja": "プラス",
"en": "Plus",
"src": "table"
},
"负电": {
"ja": "マイナス",
"en": "Minus",
"src": "table"
},
"阴晴不定": {
"ja": "てんきや",
"en": "Forecast",
"src": "table"
},
"黏着": {
"ja": "ねんちゃく",
"en": "Sticky Hold",
"src": "table"
},
"蜕皮": {
"ja": "だっぴ",
"en": "Shed Skin",
"src": "table"
},
"毅力": {
"ja": "こんじょう",
"en": "Guts",
"src": "table"
},
"神奇鳞片": {
"ja": "ふしぎなうろこ",
"en": "Marvel Scale",
"src": "table"
},
"污泥浆": {
"ja": "ヘドロえき",
"en": "Liquid Ooze",
"src": "table"
},
"茂盛": {
"ja": "しんりょく",
"en": "Overgrow",
"src": "table"
},
"猛火": {
"ja": "もうか",
"en": "Blaze",
"src": "table"
},
"激流": {
"ja": "げきりゅう",
"en": "Torrent",
"src": "table"
},
"虫之预感": {
"ja": "むしのしらせ",
"en": "Swarm",
"src": "table"
},
"坚硬脑袋": {
"ja": "いしあたま",
"en": "Rock Head",
"src": "table"
},
"日照": {
"ja": "ひでり",
"en": "Drought",
"src": "table"
},
"沙穴": {
"ja": "ありじごく",
"en": "Arena Trap",
"src": "table"
},
"干劲": {
"ja": "やるき",
"en": "Vital Spirit",
"src": "table"
},
"白色烟雾": {
"ja": "しろいけむり",
"en": "White Smoke",
"src": "table"
},
"瑜伽之力": {
"ja": "ヨガパワー",
"en": "Pure Power",
"src": "table"
},
"硬壳盔甲": {
"ja": "シェルアーマー",
"en": "Shell Armor",
"src": "table"
},
"杂音": {
"ja": "そうおん",
"en": "Cacophony",
"src": "table"
},
"气闸": {
"ja": "エアロック",
"en": "Air Lock",
"src": "table"
}
},
"natures": {
"勤奋": {
"ja": "がんばりや",
"en": "Hardy",
"src": "table"
},
"怕寂寞": {
"ja": "さみしがり",
"en": "Lonely",
"src": "table"
},
"勇敢": {
"ja": "ゆうかん",
"en": "Brave",
"src": "table"
},
"固执": {
"ja": "いじっぱり",
"en": "Adamant",
"src": "table"
},
"顽皮": {
"ja": "やんちゃ",
"en": "Naughty",
"src": "table"
},
"大胆": {
"ja": "ずぶとい",
"en": "Bold",
"src": "table"
},
"坦率": {
"ja": "すなお",
"en": "Docile",
"src": "table"
},
"悠闲": {
"ja": "のんき",
"en": "Relaxed",
"src": "table"
},
"淘气": {
"ja": "わんぱく",
"en": "Impish",
"src": "table"
},
"乐天": {
"ja": "のうてんき",
"en": "Lax",
"src": "table"
},
"胆小": {
"ja": "おくびょう",
"en": "Timid",
"src": "table"
},
"急躁": {
"ja": "せっかち",
"en": "Hasty",
"src": "table"
},
"认真": {
"ja": "まじめ",
"en": "Serious",
"src": "table"
},
"爽朗": {
"ja": "ようき",
"en": "Jolly",
"src": "table"
},
"天真": {
"ja": "むじゃき",
"en": "Naive",
"src": "table"
},
"内敛": {
"ja": "ひかえめ",
"en": "Modest",
"src": "table"
},
"慢吞吞": {
"ja": "おっとり",
"en": "Mild",
"src": "table"
},
"冷静": {
"ja": "れいせい",
"en": "Quiet",
"src": "table"
},
"害羞": {
"ja": "てれや",
"en": "Bashful",
"src": "table"
},
"马虎": {
"ja": "うっかりや",
"en": "Rash",
"src": "table"
},
"温和": {
"ja": "おだやか",
"en": "Calm",
"src": "table"
},
"温顺": {
"ja": "おとなしい",
"en": "Gentle",
"src": "table"
},
"自大": {
"ja": "なまいき",
"en": "Sassy",
"src": "table"
},
"慎重": {
"ja": "しんちょう",
"en": "Careful",
"src": "table"
},
"浮躁": {
"ja": "きまぐれ",
"en": "Quirky",
"src": "table"
}
},
"areas": {
"对战中心": {
"ja": "バトルセンター",
"en": "BATTLE LINK CENTER",
"src": "table"
},
"交换中心": {
"ja": "トレードセンター",
"en": "TRADE CENTER",
"src": "table"
},
"四路交换中心": {
"ja": "四路トレードセンター",
"en": "4-WAY TRADE CENTER",
"src": "table"
},
"四路对战中心": {
"ja": "四路バトルセンター",
"en": "4-WAY BATTLE CENTER",
"src": "table"
},
"联机房": {
"ja": "ユニオン　ルーム",
"en": "UNION ROOM",
"src": "table"
},
"常青森林": {
"ja": "トキワのもり",
"en": "Viridian Forest",
"src": "table"
},
"月见山 1F": {
"ja": "オツキミやま　1F",
"en": "MT. MOON 1F",
"src": "table"
},
"月见山 B1F": {
"ja": "オツキミやま　B1F",
"en": "MT. MOON B1F",
"src": "table"
},
"月见山 B2F": {
"ja": "オツキミやま　B2F",
"en": "MT. MOON B2F",
"src": "table"
},
"圣特安努号 码头": {
"ja": "サント・アンヌごう　みなと",
"en": "S.S. ANNE PORT",
"src": "table"
},
"圣特安努号 1F": {
"ja": "サント・アンヌごう　1F",
"en": "S.S. ANNE 1F",
"src": "table"
},
"圣特安努号 2F": {
"ja": "サント・アンヌごう　2F",
"en": "S.S. ANNE 2F",
"src": "table"
},
"圣特安努号 甲板过道": {
"ja": "サント・アンヌごう　デッキ通路",
"en": "S.S. ANNE DECK CORRIDOR",
"src": "table"
},
"圣特安努号 B1F": {
"ja": "サント・アンヌごう　B1F",
"en": "S.S. ANNE B1F",
"src": "table"
},
"圣特安努号 甲板": {
"ja": "サント・アンヌごう　デッキ",
"en": "S.S. ANNE DECK",
"src": "table"
},
"圣特安努号 厨房": {
"ja": "サント・アンヌごう　キッチン",
"en": "S.S. ANNE KITCHEN",
"src": "table"
},
"圣特安努号 3F 船长室": {
"ja": "サント・アンヌごう　3F　船長室",
"en": "S.S. ANNE 3F CAPTAIN'S ROOM",
"src": "table"
},
"圣特安努号 1F 房间1": {
"ja": "サント・アンヌごう　1F　へや1",
"en": "S.S. ANNE 1F ROOM 1",
"src": "table"
},
"圣特安努号 1F 房间2": {
"ja": "サント・アンヌごう　1F　へや2",
"en": "S.S. ANNE 1F ROOM 2",
"src": "table"
},
"圣特安努号 1F 房间3": {
"ja": "サント・アンヌごう　1F　へや3",
"en": "S.S. ANNE 1F ROOM 3",
"src": "table"
},
"圣特安努号 1F 房间4": {
"ja": "サント・アンヌごう　1F　へや4",
"en": "S.S. ANNE 1F ROOM 4",
"src": "table"
},
"圣特安努号 1F 房间5": {
"ja": "サント・アンヌごう　1F　へや5",
"en": "S.S. ANNE 1F ROOM 5",
"src": "table"
},
"圣特安努号 1F 房间7": {
"ja": "サント・アンヌごう　1F　へや7",
"en": "S.S. ANNE 1F ROOM 7",
"src": "table"
},
"圣特安努号 2F 房间1": {
"ja": "サント・アンヌごう　2F　へや1",
"en": "S.S. ANNE 2F ROOM 1",
"src": "table"
},
"圣特安努号 2F 房间2": {
"ja": "サント・アンヌごう　2F　へや2",
"en": "S.S. ANNE 2F ROOM 2",
"src": "table"
},
"圣特安努号 2F 房间3": {
"ja": "サント・アンヌごう　2F　へや3",
"en": "S.S. ANNE 2F ROOM 3",
"src": "table"
},
"圣特安努号 2F 房间4": {
"ja": "サント・アンヌごう　2F　へや4",
"en": "S.S. ANNE 2F ROOM 4",
"src": "table"
},
"圣特安努号 2F 房间5": {
"ja": "サント・アンヌごう　2F　へや5",
"en": "S.S. ANNE 2F ROOM 5",
"src": "table"
},
"圣特安努号 2F 房间6": {
"ja": "サント・アンヌごう　2F　へや6",
"en": "S.S. ANNE 2F ROOM 6",
"src": "table"
},
"圣特安努号 B1F 房间1": {
"ja": "サント・アンヌごう　B1F　へや1",
"en": "S.S. ANNE B1F ROOM 1",
"src": "table"
},
"圣特安努号 B1F 房间2": {
"ja": "サント・アンヌごう　B1F　へや2",
"en": "S.S. ANNE B1F ROOM 2",
"src": "table"
},
"圣特安努号 B1F 房间3": {
"ja": "サント・アンヌごう　B1F　へや3",
"en": "S.S. ANNE B1F ROOM 3",
"src": "table"
},
"圣特安努号 B1F 房间4": {
"ja": "サント・アンヌごう　B1F　へや4",
"en": "S.S. ANNE B1F ROOM 4",
"src": "table"
},
"圣特安努号 B1F 房间5": {
"ja": "サント・アンヌごう　B1F　へや5",
"en": "S.S. ANNE B1F ROOM 5",
"src": "table"
},
"圣特安努号 1F 恢复精灵": {
"ja": "サント・アンヌごう　1F　ポケモンを回復",
"en": "S.S. ANNE 1F HEAL POKéMON",
"src": "table"
},
"地下通道 1F（尼多朗♂/尼多兰♀）": {
"ja": "ちかつうろ　1F（ニドラン♂/ニドラン♀）",
"en": "UNDERGROUND PATH 1F（Nidoran♂/Nidoran♀）",
"src": "table"
},
"地下通道 B1F（5-6号道路）": {
"ja": "ちかつうろ　B1F（5-6ばん　どうろ）",
"en": "UNDERGROUND PATH B1F (ROUTE 5-6)",
"src": "table"
},
"地下通道1F（6号道路）": {
"ja": "ちかつうろ　1F（6ばん　どうろ）",
"en": "UNDERGROUND PATH 1F (ROUTE 6)",
"src": "table"
},
"地下通道1F（7号道路）": {
"ja": "ちかつうろ　1F（7ばん　どうろ）",
"en": "UNDERGROUND PATH 1F (ROUTE 7)",
"src": "table"
},
"地下通道 B1F（7-8号道路）": {
"ja": "ちかつうろ　B1F（7-8ばん　どうろ）",
"en": "UNDERGROUND PATH B1F (ROUTE 7-8)",
"src": "table"
},
"地下通道 -8号道路": {
"ja": "ちかつうろ　1F（8ばん　どうろ）",
"en": "UNDERGROUND PATH 1F (ROUTE 8)",
"src": "table"
},
"地鼠洞穴 1F（2号道路）": {
"ja": "ディグダのあな　1F（2ばん　どうろ）",
"en": "DIGLETT'S CAVE 1F (ROUTE 2)",
"src": "table"
},
"地鼠洞穴 B1F": {
"ja": "ディグダのあな　B1F",
"en": "DIGLETT'S CAVE B1F",
"src": "table"
},
"地鼠洞穴 1F（枯叶市）": {
"ja": "ディグダのあな　1F（クチバシティ）",
"en": "DIGLETT'S CAVE 1F (VERMILION CITY)",
"src": "table"
},
"冠军之路 1F": {
"ja": "チャンピオンロード　1F",
"en": "VICTORY ROAD 1F",
"src": "table"
},
"冠军之路 2F": {
"ja": "チャンピオンロード　2F",
"en": "VICTORY ROAD 2F",
"src": "table"
},
"冠军之路 3F": {
"ja": "チャンピオンロード　3F",
"en": "VICTORY ROAD 3F",
"src": "table"
},
"火箭队仓库 B1F": {
"ja": "ロケットだんそうこ　B1F",
"en": "ROCKET WAREHOUSE B1F",
"src": "table"
},
"火箭队仓库 B2F": {
"ja": "ロケットだんそうこ　B2F",
"en": "ROCKET WAREHOUSE B2F",
"src": "table"
},
"火箭队仓库 B3F": {
"ja": "ロケットだんそうこ　B3F",
"en": "ROCKET WAREHOUSE B3F",
"src": "table"
},
"火箭队仓库 B4F": {
"ja": "ロケットだんそうこ　B4F",
"en": "ROCKET WAREHOUSE B4F",
"src": "table"
},
"火箭队仓库 电梯": {
"ja": "ロケットだんそうこ　エレベーター",
"en": "ROCKET WAREHOUSE ELEVATOR",
"src": "table"
},
"西尔佛公司 1F": {
"ja": "シルフカンパニー　1Ｆ",
"en": "SILPH CO. 1F",
"src": "table"
},
"西尔佛公司 2F": {
"ja": "シルフカンパニー　2Ｆ",
"en": "SILPH CO. 2F",
"src": "table"
},
"西尔佛公司 3F": {
"ja": "シルフカンパニー　3Ｆ",
"en": "SILPH CO. 3F",
"src": "table"
},
"西尔佛公司 4F": {
"ja": "シルフカンパニー　4Ｆ",
"en": "SILPH CO. 4F",
"src": "table"
},
"西尔佛公司 5F": {
"ja": "シルフカンパニー　5Ｆ",
"en": "SILPH CO. 5F",
"src": "table"
},
"西尔佛公司 6F": {
"ja": "シルフカンパニー　6Ｆ",
"en": "SILPH CO. 6F",
"src": "table"
},
"西尔佛公司 7F": {
"ja": "シルフカンパニー　7Ｆ",
"en": "SILPH CO. 7F",
"src": "table"
},
"西尔佛公司 8F": {
"ja": "シルフカンパニー　8Ｆ",
"en": "SILPH CO. 8F",
"src": "table"
},
"西尔佛公司 9F": {
"ja": "シルフカンパニー　9Ｆ",
"en": "SILPH CO. 9F",
"src": "table"
},
"西尔佛公司 10F": {
"ja": "シルフカンパニー　10Ｆ",
"en": "SILPH CO. 10F",
"src": "table"
},
"西尔佛公司 11F": {
"ja": "シルフカンパニー　11Ｆ",
"en": "SILPH CO. 11F",
"src": "table"
},
"西尔佛公司 电梯": {
"ja": "シルフカンパニー　エレベーター",
"en": "SILPH CO. ELEVATOR",
"src": "table"
},
"精灵屋 1F": {
"ja": "ポケモンやしき　1F",
"en": "POKéMON MANSION 1F",
"src": "table"
},
"精灵屋 2F": {
"ja": "ポケモンやしき　2F",
"en": "POKéMON MANSION 2F",
"src": "table"
},
"精灵屋 3F": {
"ja": "ポケモンやしき　3F",
"en": "POKéMON MANSION 3F",
"src": "table"
},
"精灵屋 B1F": {
"ja": "ポケモンやしき　B1F",
"en": "POKéMON MANSION B1F",
"src": "table"
},
"狩猎地带  中央": {
"ja": "サファリゾーン　ちゅうおう",
"en": "SAFARI ZONE CENTER AREA",
"src": "table"
},
"狩猎地带 第1地区": {
"ja": "サファリゾーン　だい1　エリア",
"en": "SAFARI ZONE AREA 1",
"src": "table"
},
"狩猎地带 第2地区": {
"ja": "サファリゾーン　だい2　エリア",
"en": "SAFARI ZONE AREA 2",
"src": "table"
},
"狩猎地带 第3地区": {
"ja": "サファリゾーン　だい3　エリア",
"en": "SAFARI ZONE AREA 3",
"src": "table"
},
"狩猎地带 中央休息室": {
"ja": "サファリゾーン　ちゅうおう　きゅうけい　ハウス",
"en": "SAFARI ZONE  CENTER AREA REST HOUSE",
"src": "table"
},
"狩猎地带 第1地区休息室": {
"ja": "サファリゾーン　だい1　エリア　きゅうけい　ハウス",
"en": "SAFARI ZONE AREA 1 REST HOUSE",
"src": "table"
},
"狩猎地带 第2地区休息室": {
"ja": "サファリゾーン　だい2　エリア　きゅうけい　ハウス",
"en": "SAFARI ZONE AREA 2 REST HOUSE",
"src": "table"
},
"狩猎地带 第3地区休息室": {
"ja": "サファリゾーン　だい3　エリア　きゅうけい　ハウス",
"en": "SAFARI ZONE AREA 3 REST HOUSE",
"src": "table"
},
"最深处的宝藏屋": {
"ja": "いちばん　おくち　の　トレジャー　ハウス",
"en": "SAFARI ZONE SECRET HOUSE",
"src": "table"
},
"华蓝洞窟 1F": {
"ja": "ハナダのどうくつ　1F",
"en": "CERULEAN CAVE 1F",
"src": "table"
},
"华蓝洞窟 2F": {
"ja": "ハナダのどうくつ　2F",
"en": "CERULEAN CAVE 2F",
"src": "table"
},
"华蓝洞窟（超梦）": {
"ja": "ハナダのどうくつ（ミュウツー）",
"en": "CERULEAN CAVE(MEWTWO)",
"src": "table"
},
"精灵联盟（冰）": {
"ja": "ポケモンリーグ（こおり）",
"en": "POKéMON LEAGUE(ICE)",
"src": "table"
},
"精灵联盟（格斗）": {
"ja": "ポケモンリーグ（かくとう）",
"en": "POKéMON LEAGUE(FIGHTING)",
"src": "table"
},
"精灵联盟（幽灵）": {
"ja": "ポケモンリーグ（ゴースト）",
"en": "POKéMON LEAGUE(GHOST)",
"src": "table"
},
"精灵联盟（龙）": {
"ja": "ポケモンリーグ（ドラゴン）",
"en": "POKéMON LEAGUE(DRAGON)",
"src": "table"
},
"精灵联盟（对手）": {
"ja": "ポケモンリーグ（相手）",
"en": "POKéMON LEAGUE(RIVALS)",
"src": "table"
},
"精灵联盟（名人堂）": {
"ja": "ポケモンリーグ 殿堂入り",
"en": "POKéMON LEAGUE (Hall of Fame)",
"src": "table"
},
"岩山隧道 1F": {
"ja": "イワヤマトンネル　1F",
"en": "ROCK TUNNEL 1F",
"src": "table"
},
"岩山隧道 B1F": {
"ja": "イワヤマトンネル　B1F",
"en": "ROCK TUNNEL B1F",
"src": "table"
},
"双子岛 1F": {
"ja": "ふだごじま　1F",
"en": "SEAFOAM ISLANDS 1F",
"src": "table"
},
"双子岛 B1F": {
"ja": "ふだごじま　B1F",
"en": "SEAFOAM ISLANDS B1F",
"src": "table"
},
"双子岛 B2F": {
"ja": "ふだごじま　B2F",
"en": "SEAFOAM ISLANDS B2F",
"src": "table"
},
"双子岛 B3F": {
"ja": "ふだごじま　B3F",
"en": "SEAFOAM ISLANDS B3F",
"src": "table"
},
"双子岛 B4F（急冻鸟）": {
"ja": "ふだごじま　B4F（フリーザー）",
"en": "SEAFOAM ISLANDS B4F (ARTICUNO)",
"src": "table"
},
"精灵塔 1F": {
"ja": "ポケモンタワー　1F",
"en": "POKéMON TOWER 1F",
"src": "table"
},
"精灵塔 2F": {
"ja": "ポケモンタワー　2F",
"en": "POKéMON TOWER 2F",
"src": "table"
},
"精灵塔 3F": {
"ja": "ポケモンタワー　3F",
"en": "POKéMON TOWER 3F",
"src": "table"
},
"精灵塔 4F": {
"ja": "ポケモンタワー　4F",
"en": "POKéMON TOWER 4F",
"src": "table"
},
"精灵塔 5F": {
"ja": "ポケモンタワー　5F",
"en": "POKéMON TOWER 5F",
"src": "table"
},
"精灵塔 6F": {
"ja": "ポケモンタワー　6F",
"en": "POKéMON TOWER 6F",
"src": "table"
},
"精灵塔 7F": {
"ja": "ポケモンタワー　7F",
"en": "POKéMON TOWER 7F",
"src": "table"
},
"无人发电厂": {
"ja": "むじんはつでんしょ",
"en": "POWER PLANT",
"src": "table"
},
"灯火山↗洞窟 B4F": {
"ja": "ともしびやま↗洞窟 B4F",
"en": "MT. EMBER↗Cave B4F",
"src": "table"
},
"灯火山 外面": {
"ja": "ともしびやま　そと",
"en": "MT. EMBER OUTSIDE",
"src": "table"
},
"灯火山↖洞窟": {
"ja": "ともしびやま↖洞窟",
"en": "MT. EMBER ↖Cave",
"src": "table"
},
"灯火山↖洞窟过道": {
"ja": "ともしびやま↖洞窟の通路",
"en": "MT. EMBER↖Cave Passage",
"src": "table"
},
"灯火山↖洞窟 2F": {
"ja": "ともしびやま↖洞窟 2F",
"en": "MT. EMBER ↖Cave 2F",
"src": "table"
},
"灯火山（火焰鸟）": {
"ja": "ともしびやま（ファイヤー）",
"en": "MT. EMBER(MOLTRES)",
"src": "table"
},
"灯火山（红宝石所在地）": {
"ja": "ともしびやま（ルビー場所）",
"en": "MT. EMBER (Ruby Location)",
"src": "table"
},
"灯火山↗洞窟 1F": {
"ja": "ともしびやま↗洞窟 1F",
"en": "MT. EMBER↗Cave 1F",
"src": "table"
},
"灯火山↗洞窟 B1F": {
"ja": "ともしびやま↗洞窟 B1F",
"en": "MT. EMBER↗Cave B1F",
"src": "table"
},
"灯火山↗洞窟 B2F": {
"ja": "ともしびやま↗洞窟 B2F",
"en": "MT. EMBER↗Cave B2F",
"src": "table"
},
"灯火山↗洞窟 B3F": {
"ja": "ともしびやま↗洞窟 B3F",
"en": "MT. EMBER↗Cave B3F",
"src": "table"
},
"灯火山↗洞窟 B3F↘": {
"ja": "ともしびやま↗洞窟 B3F↘",
"en": "MT. EMBER↗Cave B3F↘",
"src": "table"
},
"灯火山↗洞窟 B3F↘ 2F": {
"ja": "ともしびやま↗洞窟 B3F↘ 2F",
"en": "MT. EMBER↗Cave B3F↘ 2F",
"src": "table"
},
"树果森林": {
"ja": "きのみのもり",
"en": "BERRY FOREST",
"src": "table"
},
"冻瀑洞窟 入口": {
"ja": "いてだきのどうくつ　いりぐち",
"en": "ICEFALL CAVE Entrance",
"src": "table"
},
"冻瀑洞窟 里面": {
"ja": "いてだきのどうくつ　なか",
"en": "ICEFALL CAVE Inside",
"src": "table"
},
"冻瀑洞窟 B1F": {
"ja": "いてだきのどうくつ　B1F",
"en": "ICEFALL CAVE B1F",
"src": "table"
},
"冻瀑洞窟 深处": {
"ja": "いてだきのどうくつ　おく",
"en": "ICEFALL CAVE Depths",
"src": "table"
},
"火箭队仓库（第5岛空地）": {
"ja": "ロケットだんそうこ（5のしま　あきち）",
"en": "ROCKET WAREHOUSE (FIVE ISLE MEADOW)",
"src": "table"
},
"点之穴 1F": {
"ja": "てんのあな　1F",
"en": "DOTTED HOLE 1F",
"src": "table"
},
"点之穴 B1F": {
"ja": "てんのあな　B1F",
"en": "DOTTED HOLE B1F",
"src": "table"
},
"点之穴 B2F": {
"ja": "てんのあな　B2F",
"en": "DOTTED HOLE B2F",
"src": "table"
},
"点之穴 B3F": {
"ja": "てんのあな　B3F",
"en": "DOTTED HOLE B3F",
"src": "table"
},
"点之穴 B4F": {
"ja": "てんのあな　B4F",
"en": "DOTTED HOLE B4F",
"src": "table"
},
"点之穴 B5F（蓝宝石）": {
"ja": "てんのあな　B5F（サファイア）",
"en": "DOTTED HOLE B5F (Sapphire)",
"src": "table"
},
"标志之林": {
"ja": "しるしのはやし",
"en": "Pattern Bush",
"src": "table"
},
"变幻洞窟": {
"ja": "へんげのどうくつ",
"en": "ALTERING CAVE",
"src": "table"
},
"肚脐岩 外面": {
"ja": "へそのいわ　そと",
"en": "NAVEL ROCK OUTSIDE",
"src": "table"
},
"训练家之塔 1F": {
"ja": "トレーナータワー　1F",
"en": "TRAINER TOWER 1F",
"src": "table"
},
"训练家之塔 2F": {
"ja": "トレーナータワー　2F",
"en": "TRAINER TOWER 2F",
"src": "table"
},
"训练家之塔 3F": {
"ja": "トレーナータワー　3F",
"en": "TRAINER TOWER 3F",
"src": "table"
},
"训练家之塔 4F": {
"ja": "トレーナータワー　4F",
"en": "TRAINER TOWER 4F",
"src": "table"
},
"训练家之塔 屋顶": {
"ja": "トレーナータワー 　おくじょう",
"en": "TRAINER TOWER ROOF",
"src": "table"
},
"训练家之塔 5F": {
"ja": "トレーナータワー　5F",
"en": "TRAINER TOWER 5F",
"src": "table"
},
"训练家之塔 6F": {
"ja": "トレーナータワー　6F",
"en": "TRAINER TOWER 6F",
"src": "table"
},
"训练家之塔 7F": {
"ja": "トレーナータワー　7F",
"en": "TRAINER TOWER 7F",
"src": "table"
},
"训练家之塔 8F": {
"ja": "トレーナータワー　8F",
"en": "TRAINER TOWER 8F",
"src": "table"
},
"训练家之塔 B1前台": {
"ja": "トレーナータワー　B1　受付",
"en": "TRAINER TOWER B1Reception",
"src": "table"
},
"训练家之塔 电梯": {
"ja": "トレーナータワー　エレベーター",
"en": "TRAINER TOWER ELEVATOR",
"src": "table"
},
"不归之穴": {
"ja": "かえらずのあな",
"en": "Lost Cave",
"src": "table"
},
"不归之穴 盛明": {
"ja": "かえらずのあな　モリアキ",
"en": "LOST CAVE Lawson",
"src": "table"
},
"不归之穴 美里": {
"ja": "かえらずのあな　ミサト",
"en": "LOST CAVE Laura",
"src": "table"
},
"不归之穴（秋穗&丝绸围巾）": {
"ja": "かえらずのあな（アキホ&シルクのスカーフ）",
"en": "LOST CAVE (Selphy&Silk Scarf)",
"src": "table"
},
"不归之穴（悠闲薰香）": {
"ja": "かえらずのあな（のんきのおこう）",
"en": "LOST CAVE (Lax Incense)",
"src": "table"
},
"不归之穴（海潮薰香）": {
"ja": "かえらずのあな（うしおのおこう）",
"en": "LOST CAVE (Sea Incense)",
"src": "table"
},
"不归之穴（活力块）": {
"ja": "かえらずのあな（げんきのかたまり）",
"en": "LOST CAVE (Max Revive)",
"src": "table"
},
"不归之穴（神奇糖果）": {
"ja": "かえらずのあな（ふしぎなアメ）",
"en": "LOST CAVE (Rare Candy)",
"src": "table"
},
"伊莱斯石室": {
"ja": "イレスのせきしつ",
"en": "Monean Chamber",
"src": "table"
},
"那藏石室": {
"ja": "ナザンのせきしつ",
"en": "Liptoo Chamber",
"src": "table"
},
"由格石室": {
"ja": "ユゴのせきしつ",
"en": "Weepth Chamber",
"src": "table"
},
"阿利波卡石室": {
"ja": "アレボカのせきしつ",
"en": "Dilford Chamber",
"src": "table"
},
"科斗石室": {
"ja": "コトーのせきしつ",
"en": "Scufib Chamber",
"src": "table"
},
"阿努泽石室": {
"ja": "アヌザのせきしつ",
"en": "Rixy Chamber",
"src": "table"
},
"澳利弗石室": {
"ja": "オリフのせきしつ",
"en": "Viapois Chamber",
"src": "table"
},
"第3岛隧道": {
"ja": "３のしま よこあな",
"en": "Three Isle Path",
"src": "table"
},
"阿斯卡纳的钥匙": {
"ja": "アスカナのかぎ",
"en": "Tanoby Key",
"src": "table"
},
"肚脐岩": {
"ja": "へそのいわ",
"en": "NAVEL ROCK",
"src": "table"
},
"肚脐岩（凤王）": {
"ja": "へそのいわ（ホウオウ）",
"en": "NAVEL ROCK(HO-OH)",
"src": "table"
},
"肚脐岩（洛奇亚）": {
"ja": "へそのいわ（ルギア）",
"en": "NAVEL ROCK(LUGIA)",
"src": "table"
},
"肚脐岩 ↖B1F": {
"ja": "へそのいわ　↖B1F",
"en": "NAVEL ROCK ↖B1F",
"src": "table"
},
"肚脐岩 ↖1F": {
"ja": "へそのいわ　↖1F",
"en": "NAVEL ROCK ↖1F",
"src": "table"
},
"肚脐岩 ↖2F": {
"ja": "へそのいわ　↖2F",
"en": "NAVEL ROCK ↖2F",
"src": "table"
},
"肚脐岩 ↖3F": {
"ja": "へそのいわ　↖3F",
"en": "NAVEL ROCK ↖3F",
"src": "table"
},
"肚脐岩 B3F": {
"ja": "へそのいわ　B3F",
"en": "NAVEL ROCK B3F",
"src": "table"
},
"肚脐岩 B4F": {
"ja": "へそのいわ　B4F",
"en": "NAVEL ROCK B4F",
"src": "table"
},
"肚脐岩 B5F": {
"ja": "へそのいわ　B5F",
"en": "NAVEL ROCK B5F",
"src": "table"
},
"肚脐岩 B6F": {
"ja": "へそのいわ　B6F",
"en": "NAVEL ROCK B6F",
"src": "table"
},
"肚脐岩 B7F": {
"ja": "へそのいわ　B7F",
"en": "NAVEL ROCK B7F",
"src": "table"
},
"肚脐岩 B8F": {
"ja": "へそのいわ　B8F",
"en": "NAVEL ROCK B8F",
"src": "table"
},
"肚脐岩 B9F": {
"ja": "へそのいわ　B9F",
"en": "NAVEL ROCK B9F",
"src": "table"
},
"肚脐岩 B10F": {
"ja": "へそのいわ　B10F",
"en": "NAVEL ROCK B10F",
"src": "table"
},
"肚脐岩 B11F": {
"ja": "へそのいわ　B11F",
"en": "NAVEL ROCK B11F",
"src": "table"
},
"肚脐岩 B12F": {
"ja": "へそのいわ　B12F",
"en": "NAVEL ROCK B12F",
"src": "table"
},
"肚脐岩 B13F": {
"ja": "へそのいわ　B13F",
"en": "NAVEL ROCK B13F",
"src": "table"
},
"肚脐岩 B1F": {
"ja": "へそのいわ　B1F",
"en": "NAVEL ROCK B1F",
"src": "table"
},
"肚脐岩 B2F": {
"ja": "へそのいわ　B2F",
"en": "NAVEL ROCK B2F",
"src": "table"
},
"诞生之岛": {
"ja": "たんじょうのしま",
"en": "BIRTH ISLAND",
"src": "table"
},
"灯火温泉": {
"ja": "ともしびおんせん",
"en": "Ember Spa",
"src": "table"
},
"诞生之岛 码头": {
"ja": "たんじょうのしま　みなと",
"en": "BIRTH ISLAND PORT",
"src": "table"
},
"肚脐岩船港": {
"ja": "へそのいわ　せんこう",
"en": "NAVEL ROCK SHIP PORT",
"src": "table"
},
"真新镇": {
"ja": "マサラタウン",
"en": "Pallet Town",
"src": "table"
},
"常青市": {
"ja": "トキワシティ",
"en": "Viridian City",
"src": "table"
},
"深灰市": {
"ja": "ニビシティ",
"en": "Pewter City",
"src": "table"
},
"华蓝市": {
"ja": "ハナダシティ",
"en": "Cerulean City",
"src": "table"
},
"紫苑镇": {
"ja": "シオンタウン",
"en": "Lavender Town",
"src": "table"
},
"枯叶市": {
"ja": "クチバシティ",
"en": "Vermilion City",
"src": "table"
},
"玉虹市": {
"ja": "タマムシシティ",
"en": "Celadon City",
"src": "table"
},
"浅红市": {
"ja": "セキチクシティ",
"en": "Fuchsia City",
"src": "table"
},
"红莲岛": {
"ja": "グレンじま",
"en": "Cinnabar Island",
"src": "table"
},
"石英高原": {
"ja": "セキエイこうげん",
"en": "Indigo Plateau",
"src": "table"
},
"金黄市": {
"ja": "ヤマブキシティ",
"en": "Saffron City",
"src": "table"
},
"第1岛": {
"ja": "１のしま",
"en": "One Island",
"src": "table"
},
"第2岛": {
"ja": "２のしま",
"en": "Two Island",
"src": "table"
},
"第3岛": {
"ja": "３のしま",
"en": "Three Island",
"src": "table"
},
"第4岛": {
"ja": "４のしま",
"en": "Four Island",
"src": "table"
},
"第5岛": {
"ja": "５のしま",
"en": "Five Island",
"src": "table"
},
"第7岛": {
"ja": "７のしま",
"en": "Seven Island",
"src": "table"
},
"第6岛": {
"ja": "６のしま",
"en": "Six Island",
"src": "table"
},
"1号道路": {
"ja": "１ばんどうろ",
"en": "Route 1",
"src": "table"
},
"2号道路": {
"ja": "２ばんどうろ",
"en": "Route 2",
"src": "table"
},
"3号道路": {
"ja": "３ばんどうろ",
"en": "Route 3",
"src": "table"
},
"4号道路": {
"ja": "４ばんどうろ",
"en": "Route 4",
"src": "table"
},
"5号道路": {
"ja": "５ばんどうろ",
"en": "Route 5",
"src": "table"
},
"6号道路": {
"ja": "６ばんどうろ",
"en": "Route 6",
"src": "table"
},
"7号道路": {
"ja": "７ばんどうろ",
"en": "Route 7",
"src": "table"
},
"8号道路": {
"ja": "８ばんどうろ",
"en": "Route 8",
"src": "table"
},
"9号道路": {
"ja": "９ばんどうろ",
"en": "Route 9",
"src": "table"
},
"10号道路": {
"ja": "１０ばんどうろ",
"en": "Route 10",
"src": "table"
},
"11号道路": {
"ja": "１１ばんどうろ",
"en": "Route 11",
"src": "table"
},
"12号道路": {
"ja": "１２ばんどうろ",
"en": "Route 12",
"src": "table"
},
"13号道路": {
"ja": "１３ばんどうろ",
"en": "Route 13",
"src": "table"
},
"14号道路": {
"ja": "１４ばんどうろ",
"en": "Route 14",
"src": "table"
},
"15号道路": {
"ja": "１５ばんどうろ",
"en": "Route 15",
"src": "table"
},
"16号道路": {
"ja": "１６ばんどうろ",
"en": "Route 16",
"src": "table"
},
"17号道路": {
"ja": "１７ばんどうろ",
"en": "Route 17",
"src": "table"
},
"18号道路": {
"ja": "１８ばんどうろ",
"en": "Route 18",
"src": "table"
},
"19号水路": {
"ja": "１９ばんすいどう",
"en": "Route 19",
"src": "table"
},
"20号水路": {
"ja": "２０ばんすいどう",
"en": "Route 20",
"src": "table"
},
"21号水路": {
"ja": "２１ばんすいどう",
"en": "Route 21",
"src": "table"
},
"22号道路": {
"ja": "２２ばんどうろ",
"en": "Route 22",
"src": "table"
},
"23号道路": {
"ja": "２３ばんどうろ",
"en": "Route 23",
"src": "table"
},
"24号道路": {
"ja": "２４ばんどうろ",
"en": "Route 24",
"src": "table"
},
"25号道路": {
"ja": "２５ばんどうろ",
"en": "Route 25",
"src": "table"
},
"热气之路": {
"ja": "ほてりのみち",
"en": "Kindle Road",
"src": "table"
},
"宝物海滩": {
"ja": "たからのはま",
"en": "Treasure Beach",
"src": "table"
},
"边缘海岬": {
"ja": "きわのみさき",
"en": "Cape Brink",
"src": "table"
},
"索桥": {
"ja": "きずなばし",
"en": "Bond Bridge",
"src": "table"
},
"第3岛码头": {
"ja": "３のしま みなと",
"en": "Three Isle Port",
"src": "table"
},
"6号 七之岛": {
"ja": "6ばん　ななしま",
"en": "SEVII ISLE 6",
"src": "table"
},
"7号 七之岛": {
"ja": "7ばん　ななしま",
"en": "SEVII ISLE 7",
"src": "table"
},
"8号 七之岛": {
"ja": "8ばん　ななしま",
"en": "SEVII ISLE 8",
"src": "table"
},
"9号 七之岛": {
"ja": "9ばん　ななしま",
"en": "SEVII ISLE 9",
"src": "table"
},
"豪华度假区": {
"ja": "ゴージャスリゾート",
"en": "Resort Gorgeous",
"src": "table"
},
"水之迷宫": {
"ja": "みずのめいろ",
"en": "Water Labyrinth",
"src": "table"
},
"第5岛空地": {
"ja": "5のしま　あきち",
"en": "FIVE ISLE MEADOW",
"src": "table"
},
"回忆之塔": {
"ja": "おもいでのとう",
"en": "Memorial Pillar",
"src": "table"
},
"外岛": {
"ja": "はずれのしま",
"en": "Outcast Island",
"src": "table"
},
"绿之步道": {
"ja": "みどりのさんぽみち",
"en": "Green Path",
"src": "table"
},
"水之步道": {
"ja": "みずのさんぽみち",
"en": "Water Path",
"src": "table"
},
"遗迹山谷": {
"ja": "いせきのたに",
"en": "Ruin Valley",
"src": "table"
},
"训练家之塔 外": {
"ja": "トレーナータワー　外",
"en": "TRAINER TOWER OUTSIDE",
"src": "table"
},
"溪谷入口": {
"ja": "けいこくいりぐち",
"en": "Canyon Entrance",
"src": "table"
},
"七宝溪谷": {
"ja": "しっぽうけいこく",
"en": "Sevault Canyon",
"src": "table"
},
"阿斯卡纳遗迹": {
"ja": "アスカナいせき",
"en": "Tanoby Ruins",
"src": "table"
},
"主角家": {
"ja": "自分の家",
"en": "OWN HOME",
"src": "table"
},
"主角房间": {
"ja": "自分の部屋",
"en": "OWN ROOM",
"src": "table"
},
"对手家": {
"ja": "相手の家",
"en": "RIVALS HOUSE",
"src": "table"
},
"大木研究所": {
"ja": "オーキド研究所",
"en": "PROFESSOR OAK'S LABORATORY",
"src": "table"
},
"常青市房子": {
"ja": "トキワシティ　住民の家",
"en": "VIRIDIAN HOUSE",
"src": "table"
},
"常青道馆": {
"ja": "トキワジム",
"en": "VIRIDIAN GYM",
"src": "table"
},
"常青市学校": {
"ja": "トキワシティ学校",
"en": "VIRIDIAN SCHOOL",
"src": "table"
},
"常青市友好商店": {
"ja": "トキワシティ　フレンドリィショップ",
"en": "VIRIDIAN POKé MART",
"src": "table"
},
"常青市精灵中心": {
"ja": "トキワシティ　ポケモンセンター",
"en": "VIRIDIAN POKéCENTER",
"src": "table"
},
"常青市精灵中心 2F": {
"ja": "トキワシティ　ポケモンセンター 2F",
"en": "VIRIDIAN POKéCENTER 2F",
"src": "table"
},
"深灰科学博物馆 1F": {
"ja": "ニビ　かがく　はくぶつかん 1F",
"en": "PEWTER MUSEUM 1F",
"src": "table"
},
"深灰科学博物馆 2F": {
"ja": "ニビ　かがく　はくぶつかん 2F",
"en": "PEWTER MUSEUM 2F",
"src": "table"
},
"深灰道馆": {
"ja": "ニビジム",
"en": "PEWTER GYM",
"src": "table"
},
"深灰市友好商店": {
"ja": "トキワシティ　フレンドリィショップ",
"en": "PEWTER POKé MART",
"src": "table"
},
"深灰市房子 1": {
"ja": "ニビシティ　住民の家 1",
"en": "PEWTER HOUSE  1",
"src": "table"
},
"深灰市精灵中心": {
"ja": "ニビシティ　ポケモンセンター",
"en": "PEWTER POKéCENTER",
"src": "table"
},
"深灰市精灵中心 2F": {
"ja": "ニビシティ　ポケモンセンター 2F",
"en": "PEWTER POKéCENTER 2F",
"src": "table"
},
"深灰市房子 2": {
"ja": "ニビシティ　住民の家 2",
"en": "PEWTER HOUSE  2",
"src": "table"
},
"华蓝市房子 1": {
"ja": "ハナダシティ　住民の家 1",
"en": "CERULEAN HOUSE 1",
"src": "table"
},
"华蓝市入侵的房子": {
"ja": "ハナダシティ　侵入された家",
"en": "THE INVADED HOUSE",
"src": "table"
},
"华蓝市房子（迷唇姐）": {
"ja": "ハナダシティ　住民の家（ルージュラ）",
"en": "CERULEAN HOUSE (Jynx)",
"src": "table"
},
"华蓝市精灵中心": {
"ja": "ハナダシティ　ポケモンセンター",
"en": "CERULEAN POKéCENTER",
"src": "table"
},
"华蓝市精灵中心 2F": {
"ja": "ハナダシティ　ポケモンセンター 2F",
"en": "CERULEAN POKéCENTER 2F",
"src": "table"
},
"华蓝道馆": {
"ja": "ハナダジム",
"en": "CERULEAN GYM",
"src": "table"
},
"奇迹自行车店": {
"ja": "ミラクル・サイクル",
"en": "MIRACLE CYCLE",
"src": "table"
},
"华蓝市友好商店": {
"ja": "ハナダシティ　フレンドリィショップ",
"en": "CERULEAN POKé MART",
"src": "table"
},
"华蓝市房子 2": {
"ja": "ハナダシティ　住民の家 2",
"en": "CERULEAN HOUSE 2",
"src": "table"
},
"华蓝市房子 3": {
"ja": "ハナダシティ　住民の家 3",
"en": "CERULEAN HOUSE 3",
"src": "table"
},
"紫苑镇精灵中心": {
"ja": "シオンタウン　ポケモンセンター",
"en": "LAVENDER POKéCENTER",
"src": "table"
},
"紫苑镇精灵中心 2F": {
"ja": "シオンタウン　ポケモンセンター 2F",
"en": "LAVENDER POKéCENTER 2F",
"src": "table"
},
"爱的义工 精灵之家": {
"ja": "あいのボランティア　ポケモンハウス",
"en": "Lavender Volunteer Pokémon House",
"src": "table"
},
"紫苑镇房子 2": {
"ja": "シオンタウン　住民の家 2",
"en": "LAVENDER HOUSE 2",
"src": "table"
},
"紫苑镇精灵改名房子": {
"ja": "シオンタウン　ニックネーム変えた家",
"en": "POKéMON RENICKNAME HOUSE",
"src": "table"
},
"紫苑镇友好商店": {
"ja": "シオンタウン　フレンドリィショップ",
"en": "LAVENDER POKé MART",
"src": "table"
},
"枯叶市房子（破旧钓竿）": {
"ja": "クチバシティ　住民の家（ボロのつりざお）",
"en": "VERMILION HOUSE (Old Rod)",
"src": "table"
},
"枯叶市精灵中心": {
"ja": "クチバシティ　ポケモンセンター",
"en": "VERMILION POKéCENTER",
"src": "table"
},
"枯叶市精灵中心 2F": {
"ja": "クチバシティ　ポケモンセンター 2F",
"en": "VERMILION POKéCENTER 2F",
"src": "table"
},
"精灵爱好者俱乐部": {
"ja": "ポケモン　だいすき　クラブ",
"en": "POKéMON LOVER'S CLUB",
"src": "table"
},
"枯叶市房子（大葱鸭）": {
"ja": "クチバシティ　住民の家（カモネギ）",
"en": "VERMILION HOUSE (Farfetch'd)",
"src": "table"
},
"枯叶市友好商店": {
"ja": "クチバシティ　フレンドリィショップ",
"en": "VERMILION POKé MART",
"src": "table"
},
"枯叶道馆": {
"ja": "クチバジム",
"en": "VERMILION GYM",
"src": "table"
},
"枯叶市房子 3": {
"ja": "クチバシティ　住民の家 3",
"en": "VERMILION HOUSE 3",
"src": "table"
},
"玉虹百货公司 1F": {
"ja": "タマムシデパート 1F",
"en": "CELADON DEPARTMENT STORE 1F",
"src": "table"
},
"玉虹百货公司 2F": {
"ja": "タマムシデパート 2F",
"en": "CELADON DEPARTMENT STORE 2F",
"src": "table"
},
"玉虹百货公司 3F": {
"ja": "タマムシデパート 3F",
"en": "CELADON DEPARTMENT STORE 3F",
"src": "table"
},
"玉虹百货公司 4F": {
"ja": "タマムシデパート 4F",
"en": "CELADON DEPARTMENT STORE 4F",
"src": "table"
},
"玉虹百货公司 5F": {
"ja": "タマムシデパート 5F",
"en": "CELADON DEPARTMENT STORE 5F",
"src": "table"
},
"玉虹百货公司 电梯": {
"ja": "タマムシデパート　エレベーター",
"en": "CELADON DEPARTMENT STORE ELEVATOR",
"src": "table"
},
"玉虹大厦 1F": {
"ja": "タマムシ　マンション 1F",
"en": "CELADON CONDOMINIUMS 1F",
"src": "table"
},
"玉虹大厦 2F": {
"ja": "タマムシ　マンション 2F",
"en": "CELADON CONDOMINIUMS 2F",
"src": "table"
},
"玉虹大厦 3F": {
"ja": "タマムシ　マンション 3F",
"en": "CELADON CONDOMINIUMS 3F",
"src": "table"
},
"玉虹大厦 4F": {
"ja": "タマムシ　マンション 4F",
"en": "CELADON CONDOMINIUMS 4F",
"src": "table"
},
"玉虹大厦 5F": {
"ja": "タマムシ　マンション 5F",
"en": "CELADON CONDOMINIUMS 5F",
"src": "table"
},
"玉虹市精灵中心": {
"ja": "タマムシシティ　ポケモンセンター",
"en": "CELEDON POKéCENTER",
"src": "table"
},
"玉虹市精灵中心 2F": {
"ja": "タマムシシティ　ポケモンセンター 2F",
"en": "CELEDON POKéCENTER 2F",
"src": "table"
},
"火箭游戏城": {
"ja": "ロケット　ゲーム　コーナー",
"en": "ROCKET GAME CORNER",
"src": "table"
},
"火箭游戏城兑奖室": {
"ja": "ロケット　ゲーム　コーナー　こうかんしつ",
"en": "ROCKET GAME CORNER REDEMPTION ROOM",
"src": "table"
},
"玉虹道馆": {
"ja": "タマムシジム",
"en": "CELADON GYM",
"src": "table"
},
"玉虹市餐厅": {
"ja": "タマムシシティ　レストラン",
"en": "CELEDON DINER",
"src": "table"
},
"玉虹市房子 1": {
"ja": "タマムシシティ　住民の家 1",
"en": "CELEDON HOUSE 1",
"src": "table"
},
"玉虹市旅馆": {
"ja": "タマムシシティ　りょかん",
"en": "CELEDON HOTEL",
"src": "table"
},
"狩猎地带入口处": {
"ja": "サファリゾーン　ゲート",
"en": "SAFARI ZONE GATE",
"src": "table"
},
"浅红市友好商店": {
"ja": "セキチクシティ　フレンドリィショップ",
"en": "FUCHSIA POKé MART",
"src": "table"
},
"浅红市房间": {
"ja": "セキチクシティ 部屋",
"en": "FUCHSIA ROOM",
"src": "table"
},
"浅红道馆": {
"ja": "セキチクジム",
"en": "FUCHSIA GYM",
"src": "table"
},
"浅红市房子 1": {
"ja": "セキチクシティ　住民の家 1",
"en": "FUCHSIA HOUSE 1",
"src": "table"
},
"浅红市精灵中心": {
"ja": "セキチクシティ　ポケモンセンター",
"en": "FUCHSIA POKéCENTER",
"src": "table"
},
"浅红市精灵中心 2F": {
"ja": "セキチクシティ　ポケモンセンター 2F",
"en": "FUCHSIA POKéCENTER 2F",
"src": "table"
},
"浅红市园长的家": {
"ja": "セキチクシティ　えんちょうの　いえ",
"en": "FUCHSIA WARDEN'S HOME",
"src": "table"
},
"浅红市房子 2": {
"ja": "セキチクシティ　住民の家 2",
"en": "FUCHSIA HOUSE 2",
"src": "table"
},
"浅红市房子 3": {
"ja": "セキチクシティ　住民の家 3",
"en": "FUCHSIA HOUSE 3",
"src": "table"
},
"红莲道馆": {
"ja": "グレンジム",
"en": "CINNABAR GYM",
"src": "table"
},
"精灵研究所": {
"ja": "ポケモン　けんきゅうじょ",
"en": "POKéMON LAB",
"src": "table"
},
"精灵研究所 接待室": {
"ja": "ポケモン　ラボ　おうせつしつ",
"en": "POKéMON LAB Meeting Room",
"src": "table"
},
"精灵研究所 研究室": {
"ja": "ポケモン　ラボ　けんきゅうしつ",
"en": "POKéMON LAB R & D Room",
"src": "table"
},
"精灵研究所 实验室": {
"ja": "ポケモン　ラボ　じっけんしつ",
"en": "POKéMON LAB Testing Room",
"src": "table"
},
"红莲岛精灵中心": {
"ja": "グレンじま　ポケモンセンター",
"en": "CINNABAR POKéCENTER",
"src": "table"
},
"红莲岛精灵中心 2F": {
"ja": "グレンじま　ポケモンセンター 2F",
"en": "CINNABAR POKéCENTER 2F",
"src": "table"
},
"红莲岛友好商店": {
"ja": "グレンじま　フレンドリィショップ",
"en": "CINNABAR POKé MART",
"src": "table"
},
"精灵联盟": {
"ja": "ポケモンリーグ",
"en": "POKéMON LEAGUE",
"src": "table"
},
"精灵联盟 2F": {
"ja": "ポケモンリーグ 2F",
"en": "POKéMON LEAGUE 2F",
"src": "table"
},
"金黄市房子 1": {
"ja": "ヤマブキシティ　住民の家 1",
"en": "SAFFRON HOUSE 1",
"src": "table"
},
"金黄市房子 1 2F": {
"ja": "ヤマブキシティ　住民の家 1 2F",
"en": "SAFFRON HOUSE 1 2F",
"src": "table"
},
"格斗道场": {
"ja": "かくとう　どうじょう",
"en": "FIGHTING DOJO",
"src": "table"
},
"金黄道馆": {
"ja": "ヤマブキジム",
"en": "SAFFRON GYM",
"src": "table"
},
"金黄市房子 2": {
"ja": "ヤマブキシティ　住民の家 2",
"en": "SAFFRON HOUSE 2",
"src": "table"
},
"金黄市友好商店": {
"ja": "ヤマブキシティ　フレンドリィショップ",
"en": "SAFFRON POKé MART",
"src": "table"
},
"金黄市精灵中心": {
"ja": "ヤマブキシティ　ポケモンセンター",
"en": "SAFFRON POKéCENTER",
"src": "table"
},
"金黄市精灵中心 2F": {
"ja": "ヤマブキシティ　ポケモンセンター 2F",
"en": "SAFFRON POKéCENTER 2F",
"src": "table"
},
"超能力大叔的家": {
"ja": "エスパー　おやじの　いえ",
"en": "MR. PSYCHIC'S HOUSE",
"src": "table"
},
"精灵训练家粉丝俱乐部": {
"ja": "ポケモン　トレーナー　ファンクラブ",
"en": "POKéMON TRAINER FAN CLUB",
"src": "table"
},
"2号道路 - 常青森林 过道": {
"ja": "2ばん　どうろ - トキワのもり　パス",
"en": "ROUTE 2 - VIRIDIAN FOREST PATH",
"src": "table"
},
"2号道路房子（魔墙人偶）": {
"ja": "2ばん　どうろ　住民の家（バリヤード）",
"en": "ROUTE 2 HOUSE (Mr. Mime)",
"src": "table"
},
"2号道路右侧过道": {
"ja": "2ばん　どうろ　右側パス",
"en": "ROUTE 2 RIGHT PATH",
"src": "table"
},
"常青森林 - 深灰市 过道": {
"ja": "トキワのもり - ニビシティ　パス",
"en": "VIRIDIAN FOREST - PEWTER CITY PATH",
"src": "table"
},
"2号道路精灵中心": {
"ja": "4ばん　どうろ　ポケモンセンター",
"en": "ROUTE 4 POKéCENTER",
"src": "table"
},
"2号道路精灵中心 2F": {
"ja": "4ばん　どうろ　ポケモンセンター 2F",
"en": "ROUTE 4 POKéCENTER 2F",
"src": "table"
},
"5号道路 培育屋": {
"ja": "5ばん　どうろ　そだてや",
"en": "ROUTE 5 POKéMON DAY CARE",
"src": "table"
},
"5号道路 - 金黄市 过道": {
"ja": "5ばん　どうろ - ヤマブキシティ　パス",
"en": "ROUTE 5 - SAFFRON CITY PATH",
"src": "table"
},
"6号道路 - 金黄市 过道": {
"ja": "6ばん　どうろ - ヤマブキシティ　パス",
"en": "ROUTE 6 - SAFFRON CITY PATH",
"src": "table"
},
"6号道路无人房": {
"ja": "6ばん　どうろ無人住宅",
"en": "ROUTE 6 UNUSED HOUSE",
"src": "table"
},
"7号道路 - 金黄市 过道": {
"ja": "7ばん　どうろ - ヤマブキシティ　パス",
"en": "ROUTE 7 - SAFFRON CITY PATH",
"src": "table"
},
"8号道路 - 金黄市 过道": {
"ja": "8ばん　どうろ - ヤマブキシティ　パス",
"en": "ROUTE 8 - SAFFRON CITY PATH",
"src": "table"
},
"10号道路精灵中心": {
"ja": "10ばん　どうろ　ポケモンセンター",
"en": "ROUTE 10 POKéCENTER",
"src": "table"
},
"10号道路精灵中心 2F": {
"ja": "10ばん　どうろ　ポケモンセンター 2F",
"en": "ROUTE 10 POKéCENTER 2F",
"src": "table"
},
"11号道路 过道": {
"ja": "11ばん　どうろ　パス",
"en": "ROUTE 11 PATH",
"src": "table"
},
"11号道路 过道 2F（尼多力诺/尼多娜）": {
"ja": "11ばん　どうろ　パス 2F（ニドリーノ/ニドリーナ）",
"en": "ROUTE 11 PATH 2F (Nidorino/Nidorina)",
"src": "table"
},
"12号道路 过道": {
"ja": "12ばん　どうろ　パス",
"en": "ROUTE 12 PATH",
"src": "table"
},
"12号道路 过道 2F": {
"ja": "12ばん　どうろ　パス 2F",
"en": "ROUTE 12 PATH 3F",
"src": "table"
},
"12号道路房子": {
"ja": "12ばん　どうろ　住民の家",
"en": "ROUTE 12 HOUSE",
"src": "table"
},
"15号道路 过道": {
"ja": "15ばん　どうろ　パス",
"en": "ROUTE 15 PATH",
"src": "table"
},
"15号道路 过道 2F": {
"ja": "15ばん　どうろ　パス 2F",
"en": "ROUTE 15 PATH 2F",
"src": "table"
},
"16号道路房子": {
"ja": "16ばん　どうろ　住民の家",
"en": "ROUTE 16 HOUSE",
"src": "table"
},
"16号道路 过道": {
"ja": "16ばん　どうろ　パス",
"en": "ROUTE 16 PATH",
"src": "table"
},
"16号道路 过道 2F": {
"ja": "16ばん　どうろ　パス 2F",
"en": "ROUTE 16 PATH 2F",
"src": "table"
},
"18号道路 过道": {
"ja": "18ばん　どうろ　パス",
"en": "ROUTE 18 PATH",
"src": "table"
},
"18号道路 过道 2F（大舌头）": {
"ja": "18ばん　どうろ　パス 2F（ベロリンガ）",
"en": "ROUTE 18 PATH 2F (Lickitung)",
"src": "table"
},
"19号道路无人房": {
"ja": "19ばん　どうろ無人住宅",
"en": "ROUTE 19 UNUSED HOUSE",
"src": "table"
},
"23-23号道路 过道": {
"ja": "22 - 23ばん　どうろ　パス",
"en": "ROUTE 22 - 23 PATH",
"src": "table"
},
"23号道路无人房": {
"ja": "23ばん　どうろ無人住宅",
"en": "ROUTE 23 UNUSED HOUSE",
"src": "table"
},
"25号道路 海角小屋": {
"ja": "235ばん　どうろ　みさきのこや",
"en": "ROUTE 25 SEA COTTAGE",
"src": "table"
},
"第7岛房子": {
"ja": "7のしま　住民の家",
"en": "SEVEN ISLAND HOUSE",
"src": "table"
},
"第7岛（箱子挡住的房间）": {
"ja": "7のしま（箱で塞がれた部屋）",
"en": "SEVEN ISLAND (Box-blocked room)",
"src": "table"
},
"第7岛友好商店": {
"ja": "7のしま　フレンドリィショップ",
"en": "SEVEN ISLAND POKé MART",
"src": "table"
},
"第7岛精灵中心": {
"ja": "7のしま　ポケモンセンター",
"en": "SEVEN ISLAND POKéCENTER",
"src": "table"
},
"第7岛精灵中心 2F": {
"ja": "7のしま　ポケモンセンター 2F",
"en": "SEVEN ISLAND POKéCENTER 2F",
"src": "table"
},
"第7岛无人房": {
"ja": "7のしま　どうろ無人住宅",
"en": "SEVEN ISLAND UNUSED HOUSE",
"src": "table"
},
"第7岛船港": {
"ja": "7のしま　せんこう",
"en": "SEVEN ISLAND SHIP PORT",
"src": "table"
},
"精灵网络中心": {
"ja": "ポケモンネットワークセンター",
"en": "POKéCENTER NET CENTER",
"src": "table"
},
"精灵网络中心 2F": {
"ja": "1のしま　ポケモンセンター 2F",
"en": "POKéCENTER NET CENTER 2F",
"src": "table"
},
"第1岛房子 1": {
"ja": "1のしま　住民の家 1",
"en": "ONE ISLAND HOUSE 1",
"src": "table"
},
"第1岛房子 2": {
"ja": "1のしま　住民の家 2",
"en": "ONE ISLAND HOUSE 2",
"src": "table"
},
"第1岛船港": {
"ja": "1のしま　せんこう",
"en": "ONE ISLAND SHIP PORT",
"src": "table"
},
"欢乐游戏城": {
"ja": "たのしい　ゲームコーナー",
"en": "JOYFUL GAME CORNER",
"src": "table"
},
"第2岛 回忆技能房子": {
"ja": "2のしま　思い出し技　へや",
"en": "TWO ISLAND Relearn Move ROOM",
"src": "table"
},
"第2岛精灵中心": {
"ja": "2のしま　ポケモンセンター",
"en": "TWO ISLAND POKéCENTER",
"src": "table"
},
"第2岛精灵中心 2F": {
"ja": "2のしま　ポケモンセンター 2F",
"en": "TWO ISLAND POKéCENTER 2F",
"src": "table"
},
"第2岛船港": {
"ja": "2のしま　せんこう",
"en": "TWO ISLAND SHIP PORT",
"src": "table"
},
"第3岛房子 1": {
"ja": "3のしま　住民の家 1",
"en": "THREE ISLAND HOUSE 1",
"src": "table"
},
"第3岛精灵中心": {
"ja": "3のしま　ポケモンセンター",
"en": "THREE ISLAND POKéCENTER",
"src": "table"
},
"第3岛精灵中心 2F": {
"ja": "3のしま　ポケモンセンター 2F",
"en": "THREE ISLAND POKéCENTER 2F",
"src": "table"
},
"第3岛友好商店": {
"ja": "3のしま　フレンドリィショップ",
"en": "THREE ISLAND POKé MART",
"src": "table"
},
"第3岛房子 2": {
"ja": "3のしま　住民の家 2",
"en": "THREE ISLAND HOUSE 2",
"src": "table"
},
"第3岛房子 3": {
"ja": "3のしま　住民の家 3",
"en": "THREE ISLAND HOUSE 3",
"src": "table"
},
"第3岛房子 4": {
"ja": "3のしま　住民の家 4",
"en": "THREE ISLAND HOUSE 4",
"src": "table"
},
"第3岛房子 5": {
"ja": "3のしま　住民の家 5",
"en": "THREE ISLAND HOUSE 5",
"src": "table"
},
"第4岛 培育屋": {
"ja": "4のしま　そだてや",
"en": "FOUR ISLAND POKéMON DAY CARE",
"src": "table"
},
"第4岛精灵中心": {
"ja": "4のしま　ポケモンセンター",
"en": "FOUR ISLAND POKéCENTER",
"src": "table"
},
"第4岛精灵中心 2F": {
"ja": "4のしま　ポケモンセンター 2F",
"en": "FOUR ISLAND POKéCENTER 2F",
"src": "table"
},
"第4岛房子 1": {
"ja": "4のしま　住民の家 1",
"en": "FOUR ISLAND HOUSE 1",
"src": "table"
},
"第4岛科拿的家": {
"ja": "4のしま　カンナの　いえ",
"en": "FOUR ISLAND LORELEI'S HOME",
"src": "table"
},
"第4岛船港": {
"ja": "4のしま　せんこう",
"en": "FOUR ISLAND SHIP PORT",
"src": "table"
},
"第4岛房子 2": {
"ja": "4のしま　住民の家 2",
"en": "FOUR ISLAND HOUSE 2",
"src": "table"
},
"第4岛友好商店": {
"ja": "4のしま　フレンドリィショップ",
"en": "FOUR ISLAND POKé MART",
"src": "table"
},
"第5岛精灵中心": {
"ja": "5のしま　ポケモンセンター",
"en": "FIVE ISLAND POKéCENTER",
"src": "table"
},
"第5岛精灵中心 2F": {
"ja": "5のしま　ポケモンセンター 2F",
"en": "FIVE ISLAND POKéCENTER 2F",
"src": "table"
},
"第5岛船港": {
"ja": "5のしま　せんこう",
"en": "FIVE ISLAND SHIP PORT",
"src": "table"
},
"第5岛房子 1": {
"ja": "5のしま　住民の家 1",
"en": "FIVE ISLAND HOUSE 1",
"src": "table"
},
"第5岛房子 2": {
"ja": "5のしま　住民の家 2",
"en": "FIVE ISLAND HOUSE 2",
"src": "table"
},
"第6岛精灵中心": {
"ja": "6のしま　ポケモンセンター",
"en": "SIX ISLAND POKéCENTER",
"src": "table"
},
"第6岛精灵中心 2F": {
"ja": "6のしま　ポケモンセンター 2F",
"en": "SIX ISLAND POKéCENTER 2F",
"src": "table"
},
"第6岛船港": {
"ja": "6のしま　せんこう",
"en": "SIX ISLAND SHIP PORT",
"src": "table"
},
"第6岛房子 1": {
"ja": "6のしま　住民の家 1",
"en": "SIX ISLAND HOUSE 1",
"src": "table"
},
"第6岛友好商店": {
"ja": "6のしま　フレンドリィショップ",
"en": "SIX ISLAND POKé MART",
"src": "table"
},
"第3岛船港": {
"ja": "3のしま　せんこう",
"en": "THREE ISLAND SHIP PORT",
"src": "table"
},
"秋穗的家": {
"ja": "アキホの　おうち",
"en": "SELPHY HOME",
"src": "table"
},
"祈祷师家": {
"ja": "きわのみさき　きとうし",
"en": "CAPE BRINK CHANNELER",
"src": "table"
},
"水之步道（赫拉克罗斯长度）": {
"ja": "みずのさんぽみち（ヘラクロスの高さ）",
"en": "WATER PATH (Heracross Height)",
"src": "table"
},
"水之步道房子": {
"ja": "みずのさんぽみち　住民の家",
"en": "WATER PATH HOUSE",
"src": "table"
},
"七宝溪谷房子": {
"ja": "しっぽうけいこく　住民の家",
"en": "SEVAULT CANYON HOUSE",
"src": "table"
},
"19号道路": {
"ja": "19ばん　どうろ",
"en": "ROUTE 19",
"src": "table"
},
"20号道路": {
"ja": "20ばん　どうろ",
"en": "ROUTE 20",
"src": "table"
},
"21号道路": {
"ja": "21ばん　どうろ",
"en": "ROUTE 21",
"src": "table"
},
"未白镇": {
"ja": "ミシロタウン",
"en": "Littleroot Town"
},
"古玫镇": {
"ja": "コトキタウン",
"en": "Oldale Town"
},
"武斗镇": {
"ja": "ムロタウン",
"en": "Dewford Town"
},
"釜炎镇": {
"ja": "フエンタウン",
"en": "Lavaridge Town"
},
"秋叶镇": {
"ja": "ハジツゲタウン",
"en": "Fallarbor Town"
},
"绿茵镇": {
"ja": "シダケタウン",
"en": "Verdanturf Town"
},
"暮水镇": {
"ja": "キナギタウン",
"en": "Pacifidlog Town"
},
"橙华市": {
"ja": "トウカシティ",
"en": "Petalburg City"
},
"凯那市": {
"ja": "カイナシティ",
"en": "Slateport City"
},
"紫堇市": {
"ja": "キンセツシティ",
"en": "Mauville City"
},
"卡那兹市": {
"ja": "カナズミシティ",
"en": "Rustboro City"
},
"茵郁市": {
"ja": "ヒワマキシティ",
"en": "Fortree City"
},
"水静市": {
"ja": "ミナモシティ",
"en": "Lilycove City"
},
"绿岭市": {
"ja": "トクサネシティ",
"en": "Mossdeep City"
},
"琉璃市": {
"ja": "ルネシティ",
"en": "Sootopolis City"
},
"彩悠市": {
"ja": "サイユウシティ",
"en": "Ever Grande City"
},
"101号道路": {
"ja": "１０１ばんどうろ",
"en": "Route 101"
},
"102号道路": {
"ja": "１０２ばんどうろ",
"en": "Route 102"
},
"103号道路": {
"ja": "１０３ばんどうろ",
"en": "Route 103"
},
"104号道路": {
"ja": "１０４ばんどうろ",
"en": "Route 104"
},
"105号水路": {
"ja": "１０５ばんすいどう",
"en": "Route 105"
},
"106号水路": {
"ja": "１０６ばんすいどう",
"en": "Route 106"
},
"107号水路": {
"ja": "１０７ばんすいどう",
"en": "Route 107"
},
"108号水路": {
"ja": "１０８ばんすいどう",
"en": "Route 108"
},
"109号水路": {
"ja": "１０９ばんすいどう",
"en": "Route 109"
},
"110号道路": {
"ja": "１１０ばんどうろ",
"en": "Route 110"
},
"111号道路": {
"ja": "１１１ばんどうろ",
"en": "Route 111"
},
"112号道路": {
"ja": "１１２ばんどうろ",
"en": "Route 112"
},
"113号道路": {
"ja": "１１３ばんどうろ",
"en": "Route 113"
},
"114号道路": {
"ja": "１１４ばんどうろ",
"en": "Route 114"
},
"115号道路": {
"ja": "１１５ばんどうろ",
"en": "Route 115"
},
"116号道路": {
"ja": "１１６ばんどうろ",
"en": "Route 116"
},
"117号道路": {
"ja": "１１７ばんどうろ",
"en": "Route 117"
},
"118号道路": {
"ja": "１１８ばんどうろ",
"en": "Route 118"
},
"119号道路": {
"ja": "１１９ばんどうろ",
"en": "Route 119"
},
"120号道路": {
"ja": "１２０ばんどうろ",
"en": "Route 120"
},
"121号道路": {
"ja": "１２１ばんどうろ",
"en": "Route 121"
},
"122号水路": {
"ja": "１２２ばんすいどう",
"en": "Route 122"
},
"123号道路": {
"ja": "１２３ばんどうろ",
"en": "Route 123"
},
"124号水路": {
"ja": "１２４ばんすいどう",
"en": "Route 124"
},
"125号水路": {
"ja": "１２５ばんすいどう",
"en": "Route 125"
},
"126号水路": {
"ja": "１２６ばんすいどう",
"en": "Route 126"
},
"127号水路": {
"ja": "１２７ばんすいどう",
"en": "Route 127"
},
"128号水路": {
"ja": "１２８ばんすいどう",
"en": "Route 128"
},
"129号水路": {
"ja": "１２９ばんすいどう",
"en": "Route 129"
},
"130号水路": {
"ja": "１３０ばんすいどう",
"en": "Route 130"
},
"131号水路": {
"ja": "１３１ばんすいどう",
"en": "Route 131"
},
"132号水路": {
"ja": "１３２ばんすいどう",
"en": "Route 132"
},
"133号水路": {
"ja": "１３３ばんすいどう",
"en": "Route 133"
},
"134号水路": {
"ja": "１３４ばんすいどう",
"en": "Route 134"
},
"水下 (124号水路)": {
"ja": "すいちゅう (１２４番水道)",
"en": "Underwater (Route 124)"
},
"水下 (126号水路)": {
"ja": "すいちゅう (１２６番水道)",
"en": "Underwater (Route 126)"
},
"水下 (127号水路)": {
"ja": "すいちゅう (１２７番水道)",
"en": "Underwater (Route 127)"
},
"水下 (128号水路)": {
"ja": "すいちゅう (１２８番水道)",
"en": "Underwater (Route 128)"
},
"水下 (琉璃市)": {
"ja": "すいちゅう (ルネシティ)",
"en": "Underwater (Sootopolis City)"
},
"石之洞窟": {
"ja": "いしのどうくつ",
"en": "Granite Cave"
},
"烟囱山": {
"ja": "えんとつやま",
"en": "Mt. Chimney"
},
"狩猎地带 (红蓝绿宝石)": {
"ja": "サファリゾーン (RSE)",
"en": "Safari Zone (RSE)"
},
"对战塔 (红蓝宝石) / 对战开拓区 (绿宝石)": {
"ja": "バトルタワー (RS) / バトルフロンティア (E)",
"en": "Battle Tower (RS) / Battle Frontier (E)"
},
"橙华森林": {
"ja": "トウカのもり",
"en": "Petalburg Woods"
},
"卡绿隧道": {
"ja": "カナシダトンネル",
"en": "Rusturf Tunnel"
},
"弃船": {
"ja": "すてられぶね",
"en": "Abandoned Ship"
},
"新紫堇": {
"ja": "ニューキンセツ",
"en": "New Mauville"
},
"流星瀑布": {
"ja": "りゅうせいのたき",
"en": "Meteor Falls"
},
"流星瀑布 (未使用)": {
"ja": "りゅうせいのたき (未使用)",
"en": "Meteor Falls (unused)"
},
"送神山": {
"ja": "おくりびやま",
"en": "Mt. Pyre"
},
"秘密指挥部": {
"ja": "アジト",
"en": "Hideout"
},
"浅滩洞穴": {
"ja": "あさせのほらあな",
"en": "Shoal Cave"
},
"海底洞窟": {
"ja": "かいていどうくつ",
"en": "Seafloor Cavern"
},
"水下 (海底洞窟)": {
"ja": "すいちゅう (かいていどうくつ)",
"en": "Underwater (Seafloor Cavern)"
},
"冠军之路 (红蓝绿宝石)": {
"ja": "チャンピオンロード (RSE)",
"en": "Victory Road (RSE)"
},
"幻之岛": {
"ja": "まぼろしじま",
"en": "Mirage Island"
},
"觉醒神殿": {
"ja": "めざめのほこら",
"en": "Cave of Origin"
},
"南方孤岛": {
"ja": "みなみのことう",
"en": "Southern Island"
},
"烈焰小径": {
"ja": "ほのおのぬけみち",
"en": "Fiery Path"
},
"烈焰小径 (未使用)": {
"ja": "ほのおのぬけみち (未使用)",
"en": "Fiery Path (unused)"
},
"凹凸山道": {
"ja": "デコボコさんどう",
"en": "Jagged Pass"
},
"凹凸山道 (未使用)": {
"ja": "デコボコさんどう (未使用)",
"en": "Jagged Pass (unused)"
},
"布告石室": {
"ja": "おふれのせきしつ",
"en": "Sealed Chamber"
},
"水下 (134号水路)": {
"ja": "すいちゅう (１３４番水道)",
"en": "Underwater (Route 134)"
},
"天旱石窟": {
"ja": "ひでりのいわと",
"en": "Scorched Slab"
},
"小岛洞穴": {
"ja": "こじまのよこあな",
"en": "Island Cave"
},
"沙漠遗迹": {
"ja": "さばくいせき",
"en": "Desert Ruins"
},
"古代坟墓": {
"ja": "こだいづか",
"en": "Ancient Tomb"
},
"货车内": {
"ja": "トラックのなか",
"en": "Inside of Truck"
},
"天空之柱": {
"ja": "そらのはしら",
"en": "Sky Pillar"
},
"秘密基地": {
"ja": "ひみつきち",
"en": "Secret Base"
},
"码头": {
"ja": "れんらくせん",
"en": "Ferry"
},
"4号道路 (宝可梦中心)": {
"ja": "４ばんどうろ (ポケモンセンター)",
"en": "Route 4 (Pokémon Center)"
},
"10号道路 (宝可梦中心)": {
"ja": "１０ばんどうろ (ポケモンセンター)",
"en": "Route 10 (Pokémon Center)"
},
"月见山": {
"ja": "オツキミやま",
"en": "Mt. Moon"
},
"圣特安努号": {
"ja": "サント・アンヌごう",
"en": "S.S. Anne"
},
"地下通道 (5-6号道路)": {
"ja": "ちかつうろ (ハナダ～クチバ間)",
"en": "Underground Path (Routes 5-6)"
},
"地下通道 (7-8号道路)": {
"ja": "ちかつうろ (シオン～タマムシ間)",
"en": "Underground Path (Routes 7-8)"
},
"地鼠洞穴": {
"ja": "ディグダのあな",
"en": "Diglett's Cave"
},
"冠军之路 (关都)": {
"ja": "チャンピオンロード (FRLG)",
"en": "Victory Road (Kanto)"
},
"火箭队基地": {
"ja": "ロケットだんアジト",
"en": "Rocket Hideout"
},
"西尔佛公司": {
"ja": "シルフカンパニー",
"en": "Silph Co."
},
"宝可梦屋": {
"ja": "ポケモンやしき",
"en": "Pokémon Mansion"
},
"狩猎地带 (关都)": {
"ja": "サファリゾーン (FRLG)",
"en": "Safari Zone (Kanto)"
},
"宝可梦联盟": {
"ja": "ポケモンリーグ",
"en": "Pokémon League"
},
"岩山隧道": {
"ja": "イワヤマトンネル",
"en": "Rock Tunnel"
},
"双子岛": {
"ja": "ふたごじま",
"en": "Seafoam Islands"
},
"宝可梦塔": {
"ja": "ポケモンタワー",
"en": "Pokémon Tower"
},
"华蓝洞窟": {
"ja": "ハナダのどうくつ",
"en": "Cerulean Cave"
},
"无人发电站": {
"ja": "むじんはつでんしょ",
"en": "Power Plant"
},
"6号七之岛": {
"ja": "６ばん ななしま",
"en": "Sevii Isle 6"
},
"7号七之岛": {
"ja": "７ばん ななしま",
"en": "Sevii Isle 7"
},
"8号七之岛": {
"ja": "８ばん ななしま",
"en": "Sevii Isle 8"
},
"9号七之岛": {
"ja": "９ばん ななしま",
"en": "Sevii Isle 9"
},
"第５岛空地": {
"ja": "５のしま　あきち",
"en": "Five Isle Meadow"
},
"训练家之塔 (外围)": {
"ja": "トレーナータワー (外部)",
"en": "Trainer Tower (exterior)"
},
"22号七之岛": {
"ja": "２２ばん ななしま",
"en": "Sevii Isle 22"
},
"23号七之岛": {
"ja": "２３ばん ななしま",
"en": "Sevii Isle 23"
},
"24号七之岛": {
"ja": "２４ばん ななしま",
"en": "Sevii Isle 24"
},
"肚脐岩 (火红叶绿)": {
"ja": "へそのいわ (FRLG)",
"en": "Navel Rock (FRLG)"
},
"灯火山": {
"ja": "ともしびやま",
"en": "Mt. Ember"
},
"果实森林": {
"ja": "きのみのもり",
"en": "Berry Forest"
},
"冻瀑洞窟": {
"ja": "いてだきのどうくつ",
"en": "Icefall Cave"
},
"火箭队仓库": {
"ja": "ロケットだんそうこ",
"en": "Rocket Warehouse"
},
"训练家之塔": {
"ja": "トレーナータワー",
"en": "Trainer Tower"
},
"点之穴": {
"ja": "てんのあな",
"en": "Dotted Hole"
},
"变幻洞窟 (火红叶绿)": {
"ja": "へんげのどうくつ (FRLG)",
"en": "Altering Cave (FRLG)"
},
"阿斯卡纳石室": {
"ja": "アスカナのせきしつ",
"en": "Tanoby Chambers"
},
"诞生之岛 (火红叶绿)": {
"ja": "たんじょうのしま (FRLG)",
"en": "Birth Island (FRLG)"
},
"玉虹百货公司 (火红叶绿) / 特殊区域 (绿宝石)": {
"ja": "タマムシデパート (FRLG) / あかみどりとくしゅ (E)",
"en": "Celadon Dept. (FRLG) / Special Area (E)"
},
"海洋队基地": {
"ja": "アクアだん アジト",
"en": "Aqua Hideout"
},
"熔岩队基地": {
"ja": "マグマだん アジト",
"en": "Magma Hideout"
},
"幻影之塔": {
"ja": "げんえいのとう",
"en": "Mirage Tower"
},
"诞生之岛 (绿宝石)": {
"ja": "たんじょうのしま (E)",
"en": "Birth Island (E)"
},
"边境的小岛": {
"ja": "さいはてのことう",
"en": "Faraway Island"
},
"工匠之穴": {
"ja": "アトリエのあな",
"en": "Artisan Cave"
},
"海之窟": {
"ja": "うみのどうくつ",
"en": "Marine Cave"
},
"水下 (海之窟)": {
"ja": "すいちゅう (うみのどうくつ)",
"en": "Underwater (Marine Cave)"
},
"陆之窟": {
"ja": "りくのどうくつ",
"en": "Terra Cave"
},
"水下 (105号水路)": {
"ja": "すいちゅう (うみのどうくつ；１０５番水道)",
"en": "Underwater (Route 105)"
},
"水下 (125号水路)": {
"ja": "すいちゅう (うみのどうくつ；１２５番水道)",
"en": "Underwater (Route 125)"
},
"水下 (129号水路)": {
"ja": "すいちゅう (うみのどうくつ；１２９番水道)",
"en": "Underwater (Route 129)"
},
"沙漠的地下道": {
"ja": "さばくのちかどう",
"en": "Desert Underpass"
},
"变幻洞窟 (绿宝石)": {
"ja": "へんげのどうくつ (E)",
"en": "Altering Cave (E)"
},
"肚脐岩 (绿宝石)": {
"ja": "へそのいわ (E)",
"en": "Navel Rock (E)"
},
"训练家之丘": {
"ja": "トレーナーヒル",
"en": "Trainer Hill"
},
"(礼物蛋)": {
"ja": "(もらったタマゴ)",
"en": "(Gift Egg)"
},
"(游戏内交换)": {
"ja": "(ゲーム内交換)",
"en": "(In-game Trade)"
},
"(命运的相遇)": {
"ja": "(運命的な出会い)",
"en": "(Fateful Encounter)"
}
},
"ui": {
"解密": {
"ja": "Decrypt",
"en": "Decrypt",
"src": "user"
},
"启用": {
"ja": "オン",
"en": "On",
"src": "user"
},
"关闭": {
"ja": "オフ",
"en": "Off",
"src": "user"
},
"锁定": {
"ja": "ロック",
"en": "Lock",
"src": "user"
},
"解除锁定": {
"ja": "ロック解除",
"en": "Unlock",
"src": "glossary"
},
"读取": {
"ja": "ロード",
"en": "Load",
"src": "user"
},
"写入": {
"ja": "セット",
"en": "Set",
"src": "user"
},
"基础功能": {
"ja": "基本機能",
"en": "Basic",
"src": "user"
},
"解密功能": {
"ja": "Decrypt",
"en": "Decrypt",
"src": "user"
},
"背包修改": {
"ja": "アイテム編集",
"en": "itemEditor",
"src": "user"
},
"精灵修改": {
"ja": "ポケモン編集",
"en": "Pokémon Editor",
"src": "user"
},
"信息": {
"ja": "info",
"en": "info",
"src": "user"
},
"编号": {
"ja": "ID",
"en": "ID",
"src": "user"
},
"版本": {
"ja": "Ver",
"en": "Ver",
"src": "user"
},
"CRC": {
"ja": "CRC",
"en": "CRC",
"src": "glossary"
},
"传送门": {
"ja": "テレポート",
"en": "Teleport",
"src": "user"
},
"进入设施可到达指定位置": {
"ja": "施設に入ると指定位置に移動します",
"en": "Enter Facility to reach location",
"src": "glossary"
},
"全国图鉴": {
"ja": "全国図鑑",
"en": "National Dex",
"src": "user"
},
"对话加速": {
"ja": "テキスト速い",
"en": "Faster Text",
"src": "user"
},
"移动加速": {
"ja": "移動加速",
"en": "Fast Move",
"src": "user"
},
"穿墙": {
"ja": "壁抜け",
"en": "No Clip",
"src": "user"
},
"地面道具不消失": {
"ja": "場所アイテム消えない",
"en": "Ground Items Stay",
"src": "user"
},
"降低遭遇": {
"ja": "遭遇率ダウン",
"en": "Lower Encounter",
"src": "user"
},
"不遭遇": {
"ja": "遭遇なし",
"en": "No Encounters",
"src": "user"
},
"经验共享": {
"ja": "EXP共有",
"en": "EXP Share",
"src": "user"
},
"对方不攻击": {
"ja": "敵攻撃なし",
"en": "Enemy No Attack",
"src": "user"
},
"精灵听话": {
"ja": "ポケモン従順",
"en": "Pokémon Obey",
"src": "user"
},
"无条件学习TM/HM": {
"ja": "わざおぼえ無制限",
"en": "Learn Any TM/HM",
"src": "user"
},
"无条件用秘传": {
"ja": "ひでん使う無制限",
"en": "Use Any HM",
"src": "user"
},
"杂货店": {
"ja": "コンビニ",
"en": "General Store",
"src": "user"
},
"100%捕获": {
"ja": "100%捕獲",
"en": "100% Catch",
"src": "user"
},
"100%捕获（扔球后）": {
"ja": "100%捕獲（投げ後）",
"en": "100% Catch (After Throw)",
"src": "user"
},
"性格": {
"ja": "性格",
"en": "Nature",
"src": "user"
},
"LV": {
"ja": "LV",
"en": "LV",
"src": "glossary"
},
"对战天气": {
"ja": "バトル天気",
"en": "Weather",
"src": "user"
},
"训练家队伍": {
"ja": "トレ手持ち",
"en": "Trainer Team",
"src": "user"
},
"无法逃跑": {
"ja": "逃げない",
"en": "No Escape",
"src": "user"
},
"导出pk3": {
"ja": "Dump",
"en": "Dump",
"src": "user"
},
"异常状态": {
"ja": "異常状態",
"en": "Status",
"src": "glossary"
},
"攻击": {
"ja": "攻撃",
"en": "ATK",
"src": "user"
},
"防御": {
"ja": "防御",
"en": "DEF",
"src": "user"
},
"速度": {
"ja": "素早さ",
"en": "SPE",
"src": "user"
},
"特攻": {
"ja": "特攻",
"en": "SPA",
"src": "user"
},
"特防": {
"ja": "特防",
"en": "SPD",
"src": "user"
},
"其他功能": {
"ja": "その他",
"en": "Misc",
"src": "user"
},
"金钱": {
"ja": "おこづかい",
"en": "₽",
"src": "user"
},
"代币": {
"ja": "コイン",
"en": "Coins",
"src": "user"
},
"全训练家已战": {
"ja": "全トレーナー撃破済み",
"en": "Defeated All Trainers",
"src": "user"
},
"全训练家再战": {
"ja": "全トレーナー再戦",
"en": "Rematch All Trainers",
"src": "user"
},
"开启喷雾": {
"ja": "スプレー有効",
"en": "Spray On",
"src": "user"
},
"山洞常亮": {
"ja": "洞窟明るい",
"en": "No Dark Cave",
"src": "user"
},
"对战搜寻器无限使用": {
"ja": "バトルサーチャー無限使用",
"en": "VS. Seeker Infinite Use",
"src": "user"
},
"游戏时间": {
"ja": "プレイ時間",
"en": "Play Time",
"src": "user"
},
"名人堂时间": {
"ja": "殿堂入り時間",
"en": "Hall of Fame Time",
"src": "user"
},
"存档次数": {
"ja": "セーブ回数",
"en": "Save Count",
"src": "user"
},
"移动步数": {
"ja": "移動歩数",
"en": "Steps Taken",
"src": "user"
},
"跳台次数": {
"ja": "段差飛び降り回数",
"en": "Ledge Jumps",
"src": "user"
},
"对战总数": {
"ja": "総対戦数",
"en": "Total Battles",
"src": "user"
},
"查看图鉴次数": {
"ja": "図鑑閲覧回数",
"en": "Pokédex Views",
"src": "user"
},
"精灵中心使用次数": {
"ja": "ポケセンター利用回数",
"en": "PokéCenter Visits",
"src": "user"
},
"狩猎地带参加次数": {
"ja": "サファリ参加回数",
"en": "Safari Zone Visits",
"src": "user"
},
"还原": {
"ja": "リセット",
"en": "Reset",
"src": "user"
},
"单人模式": {
"ja": "シングルモード",
"en": "Single Mode",
"src": "user"
},
"双人模式": {
"ja": "ダブルモード",
"en": "Double Mode",
"src": "user"
},
"淘汰模式": {
"ja": "ノックアウトモード",
"en": "Knockout Mode",
"src": "user"
},
"混合模式": {
"ja": "ミックスモード",
"en": "Mixed Mode",
"src": "user"
},
"第7岛住宅移除箱子": {
"ja": "7のしまへや箱を削除",
"en": "Remove Box (7 Island House)",
"src": "user"
},
"快速钓鱼": {
"ja": "釣り速い",
"en": "Fast Fishing",
"src": "user"
},
"钓鱼上钩（提示失败）": {
"ja": "釣り上げる（釣れない時）",
"en": "Fishing Hit(No Bite)",
"src": "user"
},
"无硬直": {
"ja": "反動なし",
"en": "No Recoil",
"src": "user"
},
"消除状态": {
"ja": "状態消除",
"en": "Clear Status",
"src": "user"
},
"连击次数最大": {
"ja": "連撃最大",
"en": "Max Hits",
"src": "user"
},
"对战结果": {
"ja": "対戦結果",
"en": "Battle Result",
"src": "user"
},
"胜利": {
"ja": "勝利",
"en": "Win",
"src": "user"
},
"逃跑": {
"ja": "逃げる",
"en": "Run",
"src": "glossary"
},
"硬直": {
"ja": "反動",
"en": "Recoil",
"src": "user"
},
"其他状态": {
"ja": "ほかの状態",
"en": "Other Status",
"src": "user"
},
"混乱": {
"ja": "こんらん",
"en": "Confusion",
"src": "user"
},
"畏缩": {
"ja": "ひるみ",
"en": "Flinch",
"src": "user"
},
"老虎机": {
"ja": "スロットマシーン",
"en": "Slot Machine",
"src": "user"
},
"已下注": {
"ja": "BET",
"en": "Wager",
"src": "user"
},
"赔付": {
"ja": "出玉",
"en": "Payout",
"src": "user"
},
"培育屋": {
"ja": "育て屋",
"en": "DayCare",
"src": "user"
},
"第一个满级": {
"ja": "スロット1 MAX Lv",
"en": "Slot 1 Max Lv",
"src": "user"
},
"第二个满级": {
"ja": "スロット2 MAX Lv",
"en": "Slot 2 Max Lv",
"src": "user"
},
"快速出蛋": {
"ja": "タマゴ入手が速い",
"en": "Get Egg Fast",
"src": "user"
},
"快速孵化": {
"ja": "高速孵化",
"en": "Quick Hatch",
"src": "glossary"
},
"免费领走": {
"ja": "無料で引き取る",
"en": "Take Free",
"src": "user"
},
"道具": {
"ja": "アイテム",
"en": "Item",
"src": "user"
},
"数量": {
"ja": "コ",
"en": "Count",
"src": "user"
},
"读取队伍": {
"ja": "パーティ読み",
"en": "Load Party",
"src": "user"
},
"位置": {
"en": "Slot",
"ja": "場所",
"src": "manual"
},
"写入队伍": {
"ja": "パーティ書込",
"en": "Save Party",
"src": "glossary"
},
"精灵信息": {
"ja": "ポケモンデータ",
"en": "Pokémon info",
"src": "user"
},
"昵称": {
"ja": "ニックネーム",
"en": "Nickname",
"src": "user"
},
"合法性": {
"ja": "合法性",
"en": "Legality",
"src": "glossary"
},
"闪光": {
"ja": "色違い",
"en": "Shiny",
"src": "user"
},
"基础": {
"ja": "メイン",
"en": "Main",
"src": "glossary"
},
"Lv": {
"ja": "Lv",
"en": "Lv",
"src": "glossary"
},
"持有物": {
"ja": "持ち物",
"en": "Held Item",
"src": "user"
},
"特性": {
"ja": "特性",
"en": "Ability",
"src": "user"
},
"亲密度": {
"ja": "なつき度",
"en": "Friendship",
"src": "user"
},
"数值": {
"ja": "ステータス",
"en": "Stats",
"src": "glossary"
},
"个体值": {
"ja": "個体",
"en": "IVs",
"src": "user"
},
"努力值": {
"ja": "努力",
"en": "EVs",
"src": "user"
},
"招式": {
"ja": "わざ",
"en": "Moves",
"src": "user"
},
"训练家": {
"ja": "トレーナー情報",
"en": "Trainer Info",
"src": "glossary"
},
"名字": {
"ja": "名前",
"en": "Name",
"src": "user"
},
"PID": {
"ja": "PID",
"en": "PID",
"src": "glossary"
},
"TID": {
"ja": "TID",
"en": "TID",
"src": "glossary"
},
"SID": {
"ja": "SID",
"en": "SID",
"src": "glossary"
},
"免通讯进化": {
"ja": "通信進化不要",
"en": "No Trade Evo",
"src": "user"
},
"妙蛙种子": {
"ja": "フシギダネ",
"en": "Bulbasaur",
"src": "glossary"
},
"杰尼龟": {
"ja": "ゼニガメ",
"en": "Squirtle",
"src": "glossary"
},
"小火龙": {
"ja": "ヒトカゲ",
"en": "Charmander",
"src": "glossary"
},
"化石": {
"ja": "化石",
"en": "Fossil",
"src": "glossary"
},
"月见山（甲壳化石）": {
"ja": "オツキミやま（こうらのカセキ）",
"en": "MT. MOON (Dome Fossil)",
"src": "glossary"
},
"月见山（贝壳化石）": {
"ja": "オツキミやま（かいのカセキ）",
"en": "MT. MOON (Helix Fossil)",
"src": "glossary"
},
"火焰鸟": {
"ja": "ファイヤー",
"en": "Moltres",
"src": "user"
},
"闪电鸟": {
"ja": "サンダー",
"en": "Zapdos",
"src": "user"
},
"急冻鸟": {
"ja": "フリーザー",
"en": "Articuno",
"src": "user"
},
"超梦": {
"ja": "ミュウツー",
"en": "Mewtwo",
"src": "user"
},
"洛奇亚": {
"ja": "ルギア",
"en": "Lugia",
"src": "user"
},
"凤王": {
"ja": "ホウオウ",
"en": "Ho-Oh",
"src": "user"
},
"代欧奇希斯": {
"ja": "デオキシス",
"en": "Deoxys",
"src": "user"
},
"2号道路 - 魔墙人偶": {
"ja": "1番道路 - バリヤード",
"en": "Route 2 - Mr. Mime",
"src": "user"
},
"华蓝市 - 迷唇姐": {
"ja": "ハナダシティ - ルージュラ",
"en": "Cerulean City - Jynx",
"src": "user"
},
"12号道路 - 卡比兽": {
"ja": "12番道路 - カビゴン",
"en": "Route 12 - Snorlax",
"src": "user"
},
"16号道路 - 卡比兽": {
"ja": "16番道路 - カビゴン",
"en": "Route 16 - Snorlax",
"src": "user"
},
"格斗道场 - 飞腿郎": {
"ja": "格闘道場 - サワムラー",
"en": "Fighting Dojo - Hitmonlee",
"src": "glossary"
},
"格斗道场 - 飞腿郎/快拳郎": {
"ja": "格闘道場 - サワムラー/エビワラー",
"en": "Fighting Dojo - Hitmonlee/Hitmonchan",
"src": "user"
},
"西尔佛公司7F - 拉普拉斯": {
"ja": "シルフカンパニー7Ｆ - ラプラス",
"en": "Silph Co. 7F - Lapras",
"src": "user"
},
"地下通道 - 尼多朗/尼多兰": {
"ja": "地下通路 - ニドラン♂/ニドラン♀",
"en": "UG Path - Nidoran♂/Nidoran♀",
"src": "user"
},
"枯叶市 - 大葱鸭": {
"ja": "クチバシティ - カモネギ",
"en": "Vermilion City - Farfetch’d",
"src": "user"
},
"玉虹大厦顶楼 - 伊布": {
"ja": "タマムシマンション - イーブイ",
"en": "Celadon Condominiums - Eevee",
"src": "user"
},
"水之迷宫 - 波克比": {
"ja": "みずのめいろ - トゲピー",
"en": "Water Labyrinth - Togepi",
"src": "user"
},
"精灵研究所 - 小海狮": {
"ja": "ポケモン研究所 - パウワウ",
"en": "POKéMON Lab - Seel",
"src": "user"
},
"雷公": {
"ja": "ライコウ",
"en": "Raikou",
"src": "user"
},
"炎帝": {
"ja": "エンテイ",
"en": "Entei",
"src": "user"
},
"水君": {
"ja": "スイクン",
"en": "Suicune",
"src": "user"
},
"所在地": {
"ja": "所在地",
"en": "Location",
"src": "glossary"
},
"遭遇功能": {
"ja": "遭遇チート",
"en": "Encounters",
"src": "user"
},
"对战功能": {
"ja": "対戦チート",
"en": "Battle",
"src": "user"
},
"精灵事件": {
"ja": "ポケモンイベント",
"en": "Pokémon Events",
"src": "user"
},
"E+卡复刻": {
"ja": "カードe+復刻",
"en": "e-Reader Cards",
"src": "user"
},
"临时解锁可看全国图鉴": {
"ja": "全国図鑑を一時的に解放",
"en": "Temporarily unlocks the National Dex",
"src": "user"
},
"室内骑车&跑步": {
"ja": "室内バイク＆ランニング",
"en": "Indoor Bike & Run",
"src": "user"
},
"无视训练家": {
"ja": "トレーナー無視",
"en": "Ignore Trainers",
"src": "user"
},
"室内可飞天": {
"ja": "室内でそらをとぶ",
"en": "Fly Indoors",
"src": "user"
},
"伊布进化太阳": {
"ja": "進化エーフィ",
"en": "Eevee → Espeon",
"src": "user"
},
"伊布进化月亮": {
"ja": "進化ブラッキー",
"en": "Eevee → Umbreon",
"src": "user"
},
"亲密度>220": {
"ja": "なつき>220",
"en": "Friendship>220",
"src": "user"
},
"升级": {
"ja": "Lv+",
"en": "Lv+",
"src": "user"
},
"支持未开启全国图鉴进化": {
"ja": "全国図鑑未解禁でも進化可能",
"en": "Supports evolution without the National Pokédex unlocked",
"src": "user"
},
"可进化精灵有": {
"ja": "進化できるポケモン",
"en": "Evolvable Pokémon",
"src": "manual"
},
"开启": {
"ja": "オン",
"en": "On",
"src": "user"
},
"保存": {
"en": "Save",
"ja": "セット",
"src": "manual"
},
"删除": {
"ja": "削除",
"en": "Delete",
"src": "user"
},
"恢复": {
"ja": "復元",
"en": "Restore",
"src": "user"
},
"导出 pk3": {
"ja": "pk3 書き出し",
"en": "Export pk3",
"src": "user"
},
"导入 pk3": {
"ja": "pk3 読み込み",
"en": "Import pk3",
"src": "user"
},
"确定": {
"ja": "OK",
"en": "OK",
"src": "user"
},
"取消": {
"ja": "キャンセル",
"en": "Cancel",
"src": "user"
},
"提示": {
"ja": "お知らせ",
"en": "Notice",
"src": "user"
},
"确认": {
"ja": "確認",
"en": "Confirm",
"src": "manual"
},
"覆盖确认": {
"ja": "上書き確認",
"en": "Overwrite?",
"src": "user"
},
"删除确认": {
"ja": "削除確認",
"en": "Delete?",
"src": "user"
},
"读取箱子": {
"ja": "ボックス読み",
"en": "Load Box",
"src": "user"
},
"队伍": {
"ja": "手持ち",
"en": "Team",
"src": "user"
},
"箱子": {
"ja": "ボックス",
"en": "Box",
"src": "user"
},
"合法性检查": {
"ja": "合法性チェック",
"en": "Legality Check",
"src": "user"
},
"商店": {
"ja": "ショップ",
"en": "Shop",
"src": "manual"
},
"精灵编辑": {
"ja": "ポケモン編集",
"en": "Pokémon Editor",
"src": "user"
},
"玩家信息": {
"ja": "プレイヤー情報",
"en": "Player Info",
"src": "user"
},
"传说圣兽": {
"ja": "伝説のポケモン",
"en": "Legendary Beasts",
"src": "user"
},
"图鉴编辑": {
"ja": "図鑑編集",
"en": "Pokédex Editor",
"src": "user"
},
"跳过标题": {
"ja": "Skipタイトル",
"en": "Skip Title",
"src": "user"
},
"连接模拟器": {
"ja": "エミュ接続",
"en": "Connect Emulator",
"src": "user"
},
"模拟器开启GDB端口设置6543": {
"ja": "エミュのGDBポートは6543に設定",
"en": "Set the emulator's GDB port to 6543",
"src": "user"
},
"正在连接模拟器…": {
"ja": "エミュに接続中…",
"en": "Connecting to emulator…",
"src": "user"
},
"模拟器连接失败：{e}": {
"ja": "エミュ接続失敗：{e}",
"en": "Emulator connection failed: {e}",
"src": "final"
},
"已连上 GDB，等待游戏加载（最长 {n} 秒）…": {
"ja": "GDB接続済み、ゲーム読み込み待ち（最大 {n} 秒）…",
"en": "GDB connected, waiting for the game (up to {n}s)…",
"src": "final"
},
"已连接模拟器【{label}】（{ms}ms，GDB {host}:{port}，main 0x{main}）": {
"ja": "エミュ接続【{label}】（{ms}ms、GDB {host}:{port}、main 0x{main}）",
"en": "Emulator connected [{label}] ({ms}ms, GDB {host}:{port}, main 0x{main})",
"src": "final"
},
"语言": {
"ja": "言語",
"en": "Language",
"src": "user"
},
"日本語": {
"ja": "日本語",
"en": "Japanese",
"src": "user"
},
"English": {
"ja": "English",
"en": "English",
"src": "manual"
},
"请先连接 Switch": {
"ja": "先にSwitchへ接続してください",
"en": "Connect to Switch first",
"src": "user"
},
"请先连接 Switch！": {
"ja": "先にSwitchへ接続してください！",
"en": "Connect to Switch first!",
"src": "user"
},
"寻址失败": {
"ja": "アドレス取得失敗",
"en": "Address lookup failed",
"src": "user"
},
"写入失败": {
"ja": "書き込み失敗",
"en": "Write failed",
"src": "manual"
},
"读取失败": {
"ja": "読み込み失敗",
"en": "Read failed",
"src": "user"
},
"已开启": {
"ja": "オン",
"en": "On",
"src": "user"
},
"已关闭": {
"ja": "オフ",
"en": "Off",
"src": "user"
},
"已禁用": {
"ja": "無効化しました",
"en": "Disabled",
"src": "manual"
},
"已还原": {
"ja": "復元しました",
"en": "Restored",
"src": "manual"
},
"已写入": {
"ja": "書き込み完了",
"en": "Written",
"src": "manual"
},
"已读取": {
"ja": "読み込み完了",
"en": "Loaded",
"src": "manual"
},
"已删除": {
"ja": "削除しました",
"en": "Deleted",
"src": "manual"
},
"已清空": {
"ja": "クリアしました",
"en": "Cleared",
"src": "manual"
},
"美版未映射": {
"ja": "US版未対応",
"en": "No US mapping",
"src": "user"
},
"未知": {
"ja": "不明",
"en": "Unknown",
"src": "manual"
},
"空槽位": {
"ja": "空きスロット",
"en": "Empty slot",
"src": "manual"
},
"默认": {
"ja": "初期設定",
"en": "Default",
"src": "user"
},
"无": {
"ja": "なし",
"en": "None",
"src": "user"
},
"全部": {
"ja": "すべて",
"en": "ALL",
"src": "user"
},
"其他": {
"ja": "その他",
"en": "Other",
"src": "manual"
},
"关闭锁定": {
"ja": "ロック解除",
"en": "Unlock",
"src": "manual"
},
"锁定中": {
"ja": "ロック中",
"en": "Locked",
"src": "manual"
},
"只写一次": {
"ja": "1回だけ書き込み",
"en": "Write once",
"src": "user"
},
"回写锁定": {
"ja": "継続書き込み",
"en": "Continuous write",
"src": "user"
},
"等级": {
"ja": "レベル",
"en": "Level",
"src": "user"
},
"经验": {
"ja": "経験値",
"en": "EXP",
"src": "user"
},
"性别": {
"ja": "性別",
"en": "Gender",
"src": "user"
},
"精灵球": {
"ja": "モンスターボール",
"en": "Poké Ball",
"src": "user"
},
"相遇等级": {
"ja": "出会いレベル",
"en": "Met Level",
"src": "user"
},
"相遇地点": {
"ja": "出会い場所",
"en": "Met Location",
"src": "user"
},
"命中注定相遇": {
"ja": "運命の出会い",
"en": "Fateful Encounter",
"src": "user"
},
"训练家名": {
"ja": "親名",
"en": "OT Name",
"src": "user"
},
"种族": {
"ja": "種族",
"en": "Species",
"src": "user"
},
"形态": {
"ja": "フォルム",
"en": "Form",
"src": "manual"
},
"提升": {
"ja": "上げ",
"en": "Up",
"src": "user"
},
"当前地区": {
"ja": "現在地",
"en": "Current Area",
"src": "manual"
},
"区域": {
"ja": "エリア",
"en": "Area",
"src": "manual"
},
"选择": {
"ja": "選択",
"en": "Select",
"src": "manual"
},
"搜索": {
"ja": "検索",
"en": "Search",
"src": "manual"
},
"随机": {
"ja": "ランダム",
"en": "Random",
"src": "user"
},
"对战中": {
"ja": "対戦中",
"en": "In battle",
"src": "manual"
},
"已连接": {
"ja": "接続済み",
"en": "Connected",
"src": "manual"
},
"已断开": {
"ja": "切断しました",
"en": "Disconnected",
"src": "manual"
},
"解密完成": {
"ja": "解読完了",
"en": "Decryption complete",
"src": "manual"
},
"关于": {
"ja": "情報",
"en": "About",
"src": "user"
},
"连接": {
"ja": "接続",
"en": "Connect",
"src": "user"
},
"断开": {
"ja": "切断",
"en": "Disconnect",
"src": "user"
},
"已解密": {
"ja": "解読済み",
"en": "Decrypted",
"src": "user"
},
"功能": {
"ja": "機能",
"en": "Features",
"src": "user"
},
"金额": {
"ja": "金額",
"en": "Amount",
"src": "user"
},
"免费购物": {
"ja": "無料購入",
"en": "Free Shopping",
"src": "user"
},
"商店购物可通过此功能自定义，请进入商店购买界面后进行锁定": {
"ja": "店の購入をカスタマイズ。購入画面でロックしてください。",
"en": "Customize shop purchases here; enter the buy menu, then lock.",
"src": "user"
},
"选择区域点击启用，进入设施可到达指定位置": {
"ja": "エリアを選んで有効化。施設に入ると指定位置へ移動します。",
"en": "Pick an area and enable; enter a facility to teleport there.",
"src": "user"
},
"选择区域点击启用": {
"ja": "エリアを選んで有効化",
"en": "Pick an area and enable",
"src": "manual2"
},
"未解密": {
"ja": "未解読",
"en": "Not decrypted",
"src": "manual2"
},
"解密后可解锁更多功能使用": {
"ja": "Decryptするとさらに機能が使えます",
"en": "Decrypt to unlock more features",
"src": "user"
},
"已选择": {
"ja": "選択済み",
"en": "Selected",
"src": "manual2"
},
"开关": {
"ja": "スイッチ",
"en": "Switch",
"src": "manual2"
},
"100% 命中": {
"ja": "必中",
"en": "Never Miss",
"src": "user"
},
"11号道路过道2F - 尼多力诺/尼多娜": {
"ja": "11番道路 2F - ニドリーノ/ニドリーナ",
"en": "Route 11 Gate 2F - Nidorino/Nidorina",
"src": "user"
},
"18号道路过道2F - 大舌头": {
"ja": "18番道路 2F - ベロリンガ",
"en": "Route 18 Gate 2F - Lickitung",
"src": "user"
},
"4号道路精灵中心 - 购买鲤鱼王": {
"ja": "4番道路 センター - コイキング購入",
"en": "Route 4 Center - Buy Magikarp",
"src": "user"
},
"使用挣扎次数": {
"ja": "わるあがき回数",
"en": "Struggle Uses",
"src": "user"
},
"使用跃起次数": {
"ja": "はねる回数",
"en": "Splash Uses",
"src": "user"
},
"免费兑奖": {
"ja": "無料景品",
"en": "Free Prize",
"src": "user"
},
"初始御三家功能": {
"ja": "御三家機能",
"en": "Starter Features",
"src": "user"
},
"化石相关": {
"ja": "化石関連",
"en": "Fossils",
"src": "user"
},
"可对所在石室自定义未知图腾的形态": {
"ja": "石室のアンノーン形態を変更",
"en": "Customize Unown forms in this chamber",
"src": "user"
},
"名人堂总数": {
"ja": "殿堂入り回数",
"en": "Hall of Fame Count",
"src": "user"
},
"图板解谜": {
"ja": "パズルボード",
"en": "Puzzle Board",
"src": "user"
},
"垂钓对战总数": {
"ja": "釣り対戦数",
"en": "Fishing Battles",
"src": "user"
},
"备份": {
"ja": "バックアップ",
"en": "Backup",
"src": "user"
},
"孵化总数": {
"ja": "孵化数",
"en": "Eggs Hatched",
"src": "user"
},
"对手": {
"ja": "ライバル",
"en": "Rival",
"src": "user"
},
"居合斩使用次数": {
"ja": "いあいぎり回数",
"en": "Cut Uses",
"src": "user"
},
"展示台秘密琥珀": {
"ja": "展示台のひみつのコハク",
"en": "Display Amber",
"src": "user"
},
"御三家选择": {
"ja": "御三家選択",
"en": "Starter Choice",
"src": "user"
},
"必定777": {
"ja": "必ず777",
"en": "Always 777",
"src": "user"
},
"快速孵化（21步）": {
"ja": "高速孵化（21歩）",
"en": "Fast Hatch (21 steps)",
"src": "user"
},
"恢复桌面精灵球": {
"ja": "研究所ボールを戻す",
"en": "Restore Starter Balls",
"src": "user"
},
"我方": {
"ja": "味方",
"en": "Ally",
"src": "user"
},
"我方精灵": {
"ja": "味方ポケモン",
"en": "Ally Pokémon",
"src": "user"
},
"捕获训练家精灵": {
"ja": "トレのポケモンを捕獲",
"en": "Catch Trainer's Pokémon",
"src": "user"
},
"招式学习": {
"ja": "わざマシン",
"en": "TMs",
"src": "user"
},
"捕获": {
"ja": "捕獲",
"en": "Catch",
"src": "user"
},
"操作": {
"ja": "操作",
"en": "Action",
"src": "user"
},
"敌方": {
"ja": "敵",
"en": "Foe",
"src": "user"
},
"敌方精灵": {
"ja": "敵ポケモン",
"en": "Foe Pokémon",
"src": "user"
},
"无限拿御三家": {
"ja": "御三家無限入手",
"en": "Infinite Starters",
"src": "user"
},
"无限获得秘密琥珀": {
"ja": "コハク無限",
"en": "Infinite Amber",
"src": "user"
},
"月见山（甲壳化石）左": {
"ja": "おつきみやま（かいの化石）左",
"en": "Mt. Moon (Dome Fossil) Left",
"src": "user"
},
"月见山（贝壳化石）右": {
"ja": "おつきみやま（こうら化石）右",
"en": "Mt. Moon (Helix Fossil) Right",
"src": "user"
},
"树果": {
"ja": "きのみ",
"en": "Berries",
"src": "user"
},
"格斗道场 - 飞腿郎/快拳郎 地面显示": {
"ja": "格闘道場 - サワムラー/エビワラー(ボール)",
"en": "Fighting Dojo - Hitmonlee/Hitmonchan Ground",
"src": "user"
},
"洞窟遭遇": {
"ja": "洞窟遭遇",
"en": "Cave Encounters",
"src": "user"
},
"状态": {
"ja": "状態",
"en": "Status",
"src": "user"
},
"狩猎地带球MAX": {
"ja": "サファリボールMAX",
"en": "Safari Balls MAX",
"src": "user"
},
"狩猎地步数MAX": {
"ja": "サファリ歩数MAX",
"en": "Safari Steps MAX",
"src": "user"
},
"玉虹市的游戏城功能": {
"ja": "ロケット　ゲーム　コーナー",
"en": "ROCKET GAME CORNER",
"src": "user"
},
"电脑道具": {
"ja": "PCどうぐ",
"en": "PC Items",
"src": "user"
},
"碎岩使用次数": {
"ja": "いわくだき回数",
"en": "Rock Smash Uses",
"src": "user"
},
"秒杀": {
"ja": "一撃必殺",
"en": "One-Hit KO",
"src": "user"
},
"精灵": {
"ja": "ポケモン",
"en": "Pokémon",
"src": "user"
},
"精灵 1": {
"ja": "ポケモン 1",
"en": "Pokémon 1",
"src": "user"
},
"精灵 2": {
"ja": "ポケモン 2",
"en": "Pokémon 2",
"src": "user"
},
"精灵交换次数": {
"ja": "交換回数",
"en": "Trades",
"src": "user"
},
"精灵再战（开启后移动人物出现）": {
"ja": "ポケモン再戦（移動で再現）",
"en": "Pokémon Rematch (move to spawn)",
"src": "user"
},
"精灵塔-嘎啦嘎啦": {
"ja": "ポケモンタワー - ガラガラ",
"en": "Pokémon Tower - Marowak",
"src": "user"
},
"精灵对战总数": {
"ja": "ポケモン対戦数",
"en": "Pokémon Battles",
"src": "user"
},
"精灵捕获总数": {
"ja": "ポケモン捕獲数",
"en": "Pokémon Caught",
"src": "user"
},
"精灵研究所 - 藤蔓怪": {
"ja": "ポケモン研究所 - モンジャラ",
"en": "POKéMON Lab - Tangela",
"src": "user"
},
"精灵研究所 - 顽皮弹": {
"ja": "ポケモン研究所 - マルマイン",
"en": "POKéMON Lab - Electrode",
"src": "user"
},
"精灵研究所复活 - 化石翼龙": {
"ja": "ポケモン研究所復活 - プテラ",
"en": "POKéMON Lab Revival - Aerodactyl",
"src": "user"
},
"精灵获取": {
"ja": "ポケモン入手",
"en": "Pokémon Acquisition",
"src": "user"
},
"精灵进化总数": {
"ja": "進化回数",
"en": "Evolutions",
"src": "user"
},
"老虎机奖励次数": {
"ja": "スロットボーナス回数",
"en": "Slot Bonus Count",
"src": "user"
},
"老虎机连续奖励次数": {
"ja": "スロット連続ボーナス回数",
"en": "Slot Streak Count",
"src": "user"
},
"联机对战失败次数": {
"ja": "通信対戦敗北数",
"en": "Link Losses",
"src": "user"
},
"联机对战平局次数": {
"ja": "通信対戦引き分け数",
"en": "Link Draws",
"src": "user"
},
"联机对战胜利次数": {
"ja": "通信対戦勝利数",
"en": "Link Wins",
"src": "user"
},
"背包道具": {
"ja": "どうぐ",
"en": "Items",
"src": "user"
},
"获得奖章次数": {
"ja": "リボン獲得数",
"en": "Ribbons Earned",
"src": "user"
},
"血条加速": {
"ja": "HPゲージ高速",
"en": "Fast HP Gauge",
"src": "user"
},
"西尔佛公司11F - 大师球": {
"ja": "シルフカンパニー 11F - マスターボール",
"en": "Silph Co. 11F - Master Ball",
"src": "user"
},
"训练家对战总数": {
"ja": "トレーナー対戦数",
"en": "Trainer Battles",
"src": "user"
},
"连击次数 0": {
"ja": "連続攻撃 0",
"en": "Combo 0",
"src": "user"
},
"逃走": {
"ja": "逃げる",
"en": "Run",
"src": "user"
},
"道具购买次数": {
"ja": "アイテム購入数",
"en": "Items Bought",
"src": "user"
},
"遭遇定制": {
"ja": "遭遇カスタム",
"en": "Custom Encounters",
"src": "user"
},
"遭遇种族": {
"ja": "出現ポケモン",
"en": "Encounter Species",
"src": "user"
},
"重要道具": {
"ja": "大切なもの",
"en": "Key Items",
"src": "user"
},
"野外道具重置": {
"ja": "フィールドアイテムリセット",
"en": "Reset Field Items",
"src": "user"
},
"Switch 口袋妖怪 火红/叶绿(JP/EN)修改器 by露易娘 for emu&sys-botbase": {
"ja": "Switch ポケモン ファイアレッド/リーフグリーン(JP/EN) チート by 露易娘 for emu&sys-botbase",
"en": "Switch Pokémon FireRed/LeafGreen (JP/EN) Cheats by Ruimusume for emu&sys-botbase",
"src": "user"
},
"当前地区：{name}": {
"ja": "現在地：{name}",
"en": "Current Area: {name}",
"src": "user"
},
"当前地区：--": {
"ja": "現在地：--",
"en": "Current Area: --",
"src": "user"
},
"当前地区：-": {
"ja": "現在地：-",
"en": "Current Area: -",
"src": "user"
},
"已用 {used} / {total} 格": {
"ja": "使用中 {used} / {total}",
"en": "{used} / {total} used",
"src": "user"
},
"已选择 {name}（{value}）": {
"en": "Selected {name} ({value})",
"ja": "選択しました {name}（{value}）",
"src": "manual"
},
"Switch 口袋妖怪 火红/叶绿(JP/EN)修改器": {
"ja": "Switch ポケモン ファイアレッド/リーフグリーン(JP/EN) チート",
"en": "Switch Pokémon FireRed/LeafGreen (JP/EN) Cheats",
"src": "user"
},
"扔出精灵球后点击生效": {
"ja": "ボール投げ後タップで発動",
"en": "Activates on tap after throwing a Poké Ball",
"src": "user"
},
"出现「没钓到」时的对话框使用": {
"ja": "「つれないなあ」表示で使う",
"en": "Use on the (No Bite) dialog",
"src": "user"
},
"可选择御三家的时候使用": {
"ja": "御三家を選択できるときに使用",
"en": "Use the starter Pokémon",
"src": "user"
},
"深灰科学博物馆展示台上的秘密琥珀": {
"ja": "ニビ科学博物館の展示台にあるひみつのコハク",
"en": "Pewter Museum of Science display stand: Old Amber",
"src": "user"
},
"与深灰科学博物馆展示台旁的研究员对话获得": {
"ja": "博物館の研究員に話しかけて入手",
"en": "Obtain by talking to the museum researcher",
"src": "user"
},
"开启后需要进出场景出现": {
"ja": "エリア出入りで再現",
"en": "Restores on area enter/exit",
"src": "user"
},
"代欧奇希斯的三角解谜\n开启后进出场景对着发光的三角\n原地按 11 次 A 键完成解谜触发对战": {
"ja": "デオキシスの三角パズル\n光る三角にAを11回押すと対戦発生",
"en": "Deoxys triangle puzzle: A ×11 on glowing triangle → battle",
"src": "user"
},
"蓝宝石未交付": {
"ja": "サファイア未渡し",
"en": "Sapphire not delivered",
"src": "user"
},
"圣兽未抓": {
"ja": "伝説のポケモン未捕獲",
"en": "Legendary beast not caught",
"src": "user"
},
"指定圣兽": {
"ja": "指定ポケモン",
"en": "Specify legendary beast",
"src": "user"
},
"圣兽地点": {
"ja": "ポケモン場所",
"en": "Legendary beast location",
"src": "user"
},
"非闪光": {
"ja": "非色違い",
"en": "Not shiny",
"src": "user"
},
"未指定": {
"ja": "未指定",
"en": "Not specified",
"src": "user"
},
"种类": {
"ja": "種族",
"en": "Species",
"src": "user"
},
"血量": {
"ja": "HP",
"en": "HP",
"src": "user"
},
"全局遭遇": {
"ja": "全局遭遇",
"en": "Global encounter",
"src": "user"
},
"自大": {
"ja": "なまいき",
"en": "Sassy",
"src": "user"
},
"石室遭遇": {
"ja": "せきしつ遭遇",
"en": "CHAMBER Encounter",
"src": "user"
},
"伊莱斯石室": {
"ja": "イレスのせきしつ",
"en": "MONEAN CHAMBER",
"src": "user"
},
"那藏石室": {
"ja": "ナザンのせきしつ",
"en": "LIPTOO CHAMBER",
"src": "user"
},
"由格石室": {
"ja": "ユゴのせきしつ",
"en": "WEEPTH CHAMBER",
"src": "user"
},
"阿利波卡石室": {
"ja": "アレボカのせきしつ",
"en": "DILFORD CHAMBER",
"src": "user"
},
"科斗石室": {
"ja": "コトーのせきしつ",
"en": "SCUFIB CHAMBER",
"src": "user"
},
"阿努泽石室": {
"ja": "アヌザのせきしつ",
"en": "RIXY CHAMBER",
"src": "user"
},
"澳利弗石室": {
"ja": "オリフのせきしつ",
"en": "VIAPOIS CHAMBER",
"src": "user"
},
"变幻洞窟": {
"ja": "へんげのどうくつ",
"en": "ALTERING CAVE",
"src": "user"
},
"超音蝠": {
"ja": "ズバット",
"en": "Zubat",
"src": "user"
},
"咪利羊": {
"ja": "メリープ",
"en": "Mareep",
"src": "user"
},
"长尾怪手": {
"ja": "エイパム",
"en": "Aipom",
"src": "user"
},
"榛果球": {
"ja": "クヌギダマ",
"en": "Pineco",
"src": "user"
},
"壶壶": {
"ja": "ツボツボ",
"en": "Shuckle",
"src": "user"
},
"熊宝宝": {
"ja": "ヒメグマ",
"en": "Teddiursa",
"src": "user"
},
"戴鲁比": {
"ja": "デルビル",
"en": "Houndour",
"src": "user"
},
"惊角鹿": {
"ja": "オドシシ",
"en": "Stantler",
"src": "user"
},
"图图犬": {
"ja": "ドーブル",
"en": "Smeargle",
"src": "user"
},
"下雨": {
"ja": "あめ",
"en": "Rain",
"src": "user"
},
"大雨": {
"ja": "おおあめ",
"en": "Downpour",
"src": "user"
},
"沙尘暴": {
"ja": "すなあらし",
"en": "Sandstorm",
"src": "user"
},
"日光": {
"ja": "ひざし",
"en": "Sunlight",
"src": "user"
},
"冰雹": {
"ja": "あられ",
"en": "Hail",
"src": "user"
},
"进入战斗后点击一次使用": {
"ja": "対戦時に使用",
"en": "Use in battle",
"src": "user"
},
"高血量对战有效": {
"ja": "高HP戦闘で有効",
"en": "Works in high-HP battles",
"src": "user"
},
"睡眠": {
"ja": "ねむり",
"en": "Sleep",
"src": "user"
},
"中毒": {
"ja": "どく",
"en": "Poison",
"src": "user"
},
"灼烧": {
"ja": "やけど",
"en": "Burn",
"src": "user"
},
"冻结": {
"ja": "こおり",
"en": "Freeze",
"src": "user"
},
"麻痹": {
"ja": "まひ",
"en": "Paralysis",
"src": "user"
},
"剧毒": {
"ja": "どくどく",
"en": "Toxic",
"src": "user"
},
"招式学习器盒": {
"ja": "わざマシンケース",
"en": "TM Case",
"src": "user"
},
"树果袋": {
"ja": "きのみぶくろ",
"en": "Berry Pouch",
"src": "user"
},
"大师球": {
"ja": "マスターボール",
"en": "Master Ball",
"src": "user"
},
"高级球": {
"ja": "ハイパーボール",
"en": "Ultra Ball",
"src": "user"
},
"超级球": {
"ja": "スーパーボール",
"en": "Great Ball",
"src": "user"
},
"狩猎球": {
"ja": "サファリボール",
"en": "Safari Ball",
"src": "user"
},
"捕网球": {
"ja": "ネットボール",
"en": "Net Ball",
"src": "user"
},
"潜水球": {
"ja": "ダイブボール",
"en": "Dive Ball",
"src": "user"
},
"巢穴球": {
"ja": "ネストボール",
"en": "Nest Ball",
"src": "user"
},
"重复球": {
"ja": "リピートボール",
"en": "Repeat Ball",
"src": "user"
},
"计时球": {
"ja": "タイマーボール",
"en": "Timer Ball",
"src": "user"
},
"豪华球": {
"ja": "ゴージャスボール",
"en": "Luxury Ball",
"src": "user"
},
"纪念球": {
"ja": "プレミアボール",
"en": "Premier Ball",
"src": "user"
},
"火红": {
"ja": "ファイアレッド",
"en": "FireRed",
"src": "user"
},
"叶绿": {
"ja": "リーフグリーン",
"en": "LeafGreen",
"src": "user"
},
"未知图腾": {
"ja": "アンノーン",
"en": "Unown",
"src": "user"
},
"♂": {
"ja": "♂",
"en": "♂",
"src": "user"
},
"♀": {
"ja": "♀",
"en": "♀",
"src": "user"
},
"男": {
"ja": "♂",
"en": "♂",
"src": "user"
},
"女": {
"ja": "♀",
"en": "♀",
"src": "user"
},
"{name} 寻址失败（{off}）": {
"en": "{name}: address lookup failed ({off})",
"ja": "{name}：アドレス取得失敗（{off}）",
"src": "final"
},
"{name} 已关闭（只停止锁定，数值保持现状，{cost}ms）": {
"en": "{name} off (lock stopped only; value kept, {cost}ms)",
"ja": "{name} オフ（ロック停止のみ、値は保持、{cost}ms）",
"src": "final"
},
"{name} 还原失败（{off}）": {
"en": "{name}: restore failed ({off})",
"ja": "{name}：復元失敗（{off}）",
"src": "final"
},
"{name} 已关闭（已写回 {len(saved)} 处备份，{cost}ms）": {
"en": "{name} off (wrote back {len(saved)} backups, {cost}ms)",
"ja": "{name} オフ（{len(saved)} 箇所のバックアップを書き戻し、{cost}ms）",
"src": "final"
},
"{name} 读取失败（{off}）": {
"en": "{name}: read failed ({off})",
"ja": "{name}：読み込み失敗（{off}）",
"src": "final"
},
"{name} 写入失败（{off}）": {
"en": "{name}: write failed ({off})",
"ja": "{name}：書き込み失敗（{off}）",
"src": "final"
},
"没有备份文件": {
"en": "No backup file",
"ja": "バックアップがありません",
"src": "final"
},
"还原失败": {
"en": "Restore failed",
"ja": "復元失敗",
"src": "final"
},
"{name} 寻址失败": {
"en": "{name}: address lookup failed",
"ja": "{name}：アドレス取得失敗",
"src": "final"
},
"{name} 已关闭（{msg}，备份文件已删除，{cost}ms）": {
"en": "{name} off ({msg}, backup deleted, {cost}ms)",
"ja": "{name} オフ（{msg}、バックアップ削除、{cost}ms）",
"src": "final"
},
"{name} 读取失败": {
"en": "{name}: read failed",
"ja": "{name}：読み込み失敗",
"src": "final"
},
"{name} 写入失败": {
"en": "{name}: write failed",
"ja": "{name}：書き込み失敗",
"src": "final"
},
"；已自动关闭同字节的 ": {
"en": "; auto-closed same-byte: ",
"ja": "；同バイトを自動解除：",
"src": "final"
},
"{name} 已开启（{detail}，每 {int(LOCK_INTERVAL * 1000)}ms 回写{extra}，{cost}ms）": {
"en": "{name} on ({detail}, rewrite every {int(LOCK_INTERVAL * 1000)}ms{extra}, {cost}ms)",
"ja": "{name} オン（{detail}、{int(LOCK_INTERVAL * 1000)}ms ごとに書き戻し{extra}、{cost}ms）",
"src": "final"
},
"找不到「开启喷雾」功能": {
"en": "Spray feature not found",
"ja": "スプレー機能が見つかりません",
"src": "final"
},
"{title} 寻址失败": {
"en": "{title}: address lookup failed",
"ja": "{title}：アドレス取得失敗",
"src": "final"
},
"{title} 写入失败": {
"en": "{title}: write failed",
"ja": "{title}：書き込み失敗",
"src": "final"
},
"{sel['title']} 已锁定：{name}（{val}）": {
"en": "{sel['title']} locked: {name} ({val})",
"ja": "{sel['title']} ロック：{name}（{val}）",
"src": "final"
},
"请先开启「%s」": {
"en": "Enable \"%s\" first",
"ja": "先に「%s」を有効にしてください",
"src": "final"
},
"未知（%02X）": {
"en": "Unknown (%02X)",
"ja": "不明（%02X）",
"src": "final"
},
"是": {
"en": "Yes",
"ja": "はい",
"src": "final"
},
"否": {
"en": "No",
"ja": "いいえ",
"src": "final"
},
"円": {
"en": "円",
"ja": "円",
"src": "final"
},
"未知 {hx}": {
"en": "Unknown {hx}",
"ja": "不明 {hx}",
"src": "final"
},
"（无）": {
"en": "(None)",
"ja": "（なし）",
"src": "final"
},
"日版火红": {
"en": "JP FireRed",
"ja": "日本版 ファイアレッド",
"src": "final"
},
"日版叶绿": {
"en": "JP LeafGreen",
"ja": "日本版 リーフグリーン",
"src": "final"
},
"美版火红": {
"en": "US FireRed",
"ja": "北米版 ファイアレッド",
"src": "final"
},
"美版叶绿": {
"en": "US LeafGreen",
"ja": "北米版 リーフグリーン",
"src": "final"
},
"未知版本": {
"en": "Unknown version",
"ja": "不明なバージョン",
"src": "final"
},
"正在处理 {feat['name']}...": {
"en": "Processing {feat['name']}...",
"ja": "{feat['name']} を処理中...",
"src": "final"
},
"{feat['name']} 已还原原版（{write_val}，{cost}ms）": {
"en": "{feat['name']} restored original ({write_val}, {cost}ms)",
"ja": "{feat['name']} を元に戻しました（{write_val}、{cost}ms）",
"src": "final"
},
"请先在下拉框里选择地点": {
"en": "Select a location first",
"ja": "先に場所を選択してください",
"src": "final"
},
"已选择 {teleport_name()}（{value}）": {
"en": "Selected {teleport_name()} ({value})",
"ja": "選択しました {teleport_name()}（{value}）",
"src": "final"
},
"请先在下拉框里选择道具": {
"en": "Select an item first",
"ja": "先にアイテムを選択してください",
"src": "final"
},
"已选择 {SHOP_LIST[idx][0]}（{SHOP_LIST[idx][1]}）": {
"en": "Selected {SHOP_LIST[idx][0]} ({SHOP_LIST[idx][1]})",
"ja": "選択しました {SHOP_LIST[idx][0]}（{SHOP_LIST[idx][1]}）",
"src": "final"
},
"写入失败：商店 0 元购": {
"en": "Shop free: write failed",
"ja": "ショップ無料：書き込み失敗",
"src": "final"
},
"商店 0 元购 {state_text}（{cost}ms）": {
"en": "Shop free {state_text} ({cost}ms)",
"ja": "ショップ無料 {state_text}（{cost}ms）",
"src": "final"
},
"写入失败：{item['name']}": {
"en": "Write failed: {item['name']}",
"ja": "書き込み失敗：{item['name']}",
"src": "final"
},
"原始值": {
"en": "Original",
"ja": "元の値",
"src": "final"
},
"写入失败：{name}": {
"en": "Write failed: {name}",
"ja": "書き込み失敗：{name}",
"src": "final"
},
"{name} 已发送 {value}（{cost}ms）": {
"en": "{name} sent {value} ({cost}ms)",
"ja": "{name} を送信 {value}（{cost}ms）",
"src": "final"
},
"{name} 已解除锁定（数值保持当前，不还原）": {
"en": "{name} unlocked (value kept)",
"ja": "{name} のロック解除（値は保持）",
"src": "final"
},
"{feat['name']} 已解除锁定（数值保持现状，不还原）": {
"en": "{feat['name']} unlocked (value kept)",
"ja": "{feat['name']} のロック解除（値は保持）",
"src": "final"
},
"{feat['name']} 锁定中（每 {int(LOCK_INTERVAL * 1000)}ms 回写，首写 {cost_ms}ms）": {
"en": "{feat['name']} locking (rewrite every {int(LOCK_INTERVAL * 1000)}ms, first write {cost_ms}ms)",
"ja": "{feat['name']} ロック中（{int(LOCK_INTERVAL * 1000)}ms ごとに書き戻し、初回 {cost_ms}ms）",
"src": "final"
},
"{spec['label']}请输入数字": {
"en": "{spec['label']}: enter a number",
"ja": "{spec['label']}：数字を入力してください",
"src": "final"
},
"{spec['label']}写入失败": {
"en": "{spec['label']}: write failed",
"ja": "{spec['label']}：書き込み失敗",
"src": "final"
},
"{spec['label']}已写入 {val}（{cost}ms）": {
"en": "{spec['label']} written: {val} ({cost}ms)",
"ja": "{spec['label']} を書き込み：{val}（{cost}ms）",
"src": "final"
},
"精灵捕获总数：请输入数字": {
"en": "Caught total: enter a number",
"ja": "捕獲数：数字を入力してください",
"src": "final"
},
"无 {key}.png": {
"en": "No {key}.png",
"ja": "{key}.png がありません",
"src": "final"
},
"未知 {val}": {
"en": "Unknown {val}",
"ja": "不明 {val}",
"src": "final"
},
"{b['label']} 写入失败": {
"en": "{b['label']}: write failed",
"ja": "{b['label']}：書き込み失敗",
"src": "final"
},
"{b['label']} 读取失败": {
"en": "{b['label']}: read failed",
"ja": "{b['label']}：読み込み失敗",
"src": "final"
},
"备份失败：{e}": {
"en": "Backup failed: {e}",
"ja": "バックアップ失敗：{e}",
"src": "final"
},
"选择「{b['label']}」的备份": {
"en": "Select \"{b['label']}\" backup",
"ja": "「{b['label']}」のバックアップを選択",
"src": "final"
},
"二进制备份": {
"en": "Binary backup",
"ja": "バイナリバックアップ",
"src": "final"
},
"所有文件": {
"en": "All files",
"ja": "すべてのファイル",
"src": "final"
},
"恢复失败：{e}": {
"en": "Restore failed: {e}",
"ja": "復元失敗：{e}",
"src": "final"
},
"寻址失败：{name}": {
"en": "Address lookup failed: {name}",
"ja": "アドレス取得失敗：{name}",
"src": "final"
},
"{item['name']} 寻址失败": {
"en": "{item['name']}: address lookup failed",
"ja": "{item['name']}：アドレス取得失敗",
"src": "final"
},
"{item['name']} 写入失败": {
"en": "{item['name']}: write failed",
"ja": "{item['name']}：書き込み失敗",
"src": "final"
},
"读失败": {
"en": "Read failed",
"ja": "読み込み失敗",
"src": "final"
},
"{item['name']} 回读{at}：": {
"en": "{item['name']} read-back{at}: ",
"ja": "{item['name']} 読み戻し{at}：",
"src": "final"
},
"（已写入）": {
"en": "(written)",
"ja": "（書き込み完了）",
"src": "final"
},
"{name} 已发送（{cost}ms）": {
"en": "{name} sent ({cost}ms)",
"ja": "{name} を送信（{cost}ms）",
"src": "final"
},
"{name} {'已开启' if on else '已关闭'}（{val}，{tail}，{cost}ms）": {
"en": "{name} {'on' if on else 'off'} ({val}, {tail}, {cost}ms)",
"ja": "{name} {'オン' if on else 'オフ'}（{val}、{tail}、{cost}ms）",
"src": "final"
},
"{name} 已关闭锁定": {
"en": "{name}: lock released",
"ja": "{name}：ロック解除",
"src": "final"
},
"{name} → {label}（{val}，锁定中，{cost}ms）": {
"en": "{name} → {label} ({val}, locking, {cost}ms)",
"ja": "{name} → {label}（{val}、ロック中、{cost}ms）",
"src": "final"
},
"{spec['label']} 读取失败": {
"en": "{spec['label']}: read failed",
"ja": "{spec['label']}：読み込み失敗",
"src": "final"
},
"未知{mid}": {
"en": "Unknown {mid}",
"ja": "不明 {mid}",
"src": "final"
},
"{spec['label']} 已读取（{cost}ms）": {
"en": "{spec['label']} loaded ({cost}ms)",
"ja": "{spec['label']} を読み込み（{cost}ms）",
"src": "final"
},
"HP 请填数字": {
"en": "HP must be a number",
"ja": "HP は数字で入力してください",
"src": "final"
},
"{spec['label']} 寻址失败": {
"en": "{spec['label']}: address lookup failed",
"ja": "{spec['label']}：アドレス取得失敗",
"src": "final"
},
"{spec['label']} 写入 HP 失败": {
"en": "{spec['label']}: HP write failed",
"ja": "{spec['label']}：HP 書き込み失敗",
"src": "final"
},
"{spec['label']} HP 已写入 {val}（{cost}ms）": {
"en": "{spec['label']} HP written: {val} ({cost}ms)",
"ja": "{spec['label']} HP を書き込み：{val}（{cost}ms）",
"src": "final"
},
"{spec['label']} 招式写入失败": {
"en": "{spec['label']}: move write failed",
"ja": "{spec['label']}：わざ書き込み失敗",
"src": "final"
},
"{spec['label']} 招式 {i + 1} → {name}（{hx}，{cost}ms）": {
"en": "{spec['label']} move {i + 1} → {name} ({hx}, {cost}ms)",
"ja": "{spec['label']} わざ {i + 1} → {name}（{hx}、{cost}ms）",
"src": "final"
},
"PP 只能是数字": {
"en": "PP must be a number",
"ja": "PP は数字のみ",
"src": "final"
},
"{spec['label']} 写入 PP 失败": {
"en": "{spec['label']}: PP write failed",
"ja": "{spec['label']}：PP 書き込み失敗",
"src": "final"
},
"{spec['label']} PP 已写入 {'/'.join((str(val) for val in vals))}（{cost}ms）": {
"en": "{spec['label']} PP written: {'/'.join((str(val) for val in vals))} ({cost}ms)",
"ja": "{spec['label']} PP を書き込み：{'/'.join((str(val) for val in vals))}（{cost}ms）",
"src": "final"
},
"{spec['label']} 状态写入失败": {
"en": "{spec['label']}: status write failed",
"ja": "{spec['label']}：状態書き込み失敗",
"src": "final"
},
"{spec['label']} 异常状态 → {name}（{hx}，{cost}ms）": {
"en": "{spec['label']} status → {name} ({hx}, {cost}ms)",
"ja": "{spec['label']} 状態異常 → {name}（{hx}、{cost}ms）",
"src": "final"
},
"招式 {i + 1}": {
"en": "Move {i + 1}",
"ja": "わざ {i + 1}",
"src": "final"
},
"训练家队伍 寻址失败": {
"en": "Trainer team: address lookup failed",
"ja": "トレーナー手持ち：アドレス取得失敗",
"src": "final"
},
"训练家队伍已读取 {got}/{PARTY_COUNT} 只（{cost}ms）": {
"en": "Trainer team loaded {got}/{PARTY_COUNT} ({cost}ms)",
"ja": "トレーナー手持ちを {got}/{PARTY_COUNT} 匹読み込み（{cost}ms）",
"src": "final"
},
"已导出 {path}": {
"en": "Exported {path}",
"ja": "{path} を書き出しました",
"src": "final"
},
"导出失败": {
"en": "Export failed",
"ja": "書き出し失敗",
"src": "final"
},
"箱子 寻址失败": {
"en": "Box: address lookup failed",
"ja": "ボックス：アドレス取得失敗",
"src": "final"
},
"箱子 {want + 1} 已读取 {got}/{BOX_SLOTS} 格（{cost}ms）": {
"en": "Box {want + 1} loaded {got}/{BOX_SLOTS} slots ({cost}ms)",
"ja": "ボックス {want + 1} を {got}/{BOX_SLOTS} 枠読み込み（{cost}ms）",
"src": "final"
},
"队伍 寻址失败": {
"en": "Team: address lookup failed",
"ja": "手持ち：アドレス取得失敗",
"src": "final"
},
"队伍已读取 {got}/{PARTY_COUNT} 只（{cost}ms）": {
"en": "Team loaded {got}/{PARTY_COUNT} ({cost}ms)",
"ja": "手持ちを {got}/{PARTY_COUNT} 匹読み込み（{cost}ms）",
"src": "final"
},
"请先点「读取队伍」": {
"en": "Click \"Load Team\" first",
"ja": "先に「手持ちをロード」を押してください",
"src": "final"
},
"已载入队伍第 {i + 1} 只": {
"en": "Loaded team slot {i + 1}",
"ja": "手持ち {i + 1} 匹目を読み込みました",
"src": "final"
},
"队伍第 {i + 1} 只写入失败": {
"en": "Team slot {i + 1}: write failed",
"ja": "手持ち {i + 1} 匹目：書き込み失敗",
"src": "final"
},
"队伍第 {i + 1} 只本来就是空的": {
"en": "Team slot {i + 1} was already empty",
"ja": "手持ち {i + 1} 匹目は元から空です",
"src": "final"
},
"队伍第 {i + 1} 只删除失败": {
"en": "Team slot {i + 1}: delete failed",
"ja": "手持ち {i + 1} 匹目：削除失敗",
"src": "final"
},
"队伍第 {i + 1} 只已清空": {
"en": "Team slot {i + 1} cleared",
"ja": "手持ち {i + 1} 匹目を空にしました",
"src": "final"
},
"这只还没有读取到数据": {
"en": "No data loaded for this slot",
"ja": "この枠はまだ読み込まれていません",
"src": "final"
},
"导出队伍 pk3": {
"en": "Export team pk3",
"ja": "手持ち pk3 を書き出す",
"src": "final"
},
"已导出 {os.path.basename(path)}": {
"en": "Exported {os.path.basename(path)}",
"ja": "{os.path.basename(path)} を書き出しました",
"src": "final"
},
"学习器": {
"en": "TM",
"ja": "わざマシン",
"src": "final"
},
"秘传机": {
"en": "HM",
"ja": "ひでんマシン",
"src": "final"
},
"教学": {
"en": "Tutor",
"ja": "教え",
"src": "final"
},
"遗传": {
"en": "Egg move",
"ja": "遺伝",
"src": "final"
},
"种族编号 {sid} 有效": {
"en": "Species ID {sid} is valid",
"ja": "種族ID {sid} は有効",
"src": "final"
},
"种族编号 {sid} 不在火红叶绿有效范围": {
"en": "Species ID {sid} out of FRLG range",
"ja": "種族ID {sid} はFRLGの範囲外",
"src": "final"
},
"等级与经验一致（Lv.{lv}，EXP {info.get('exp', 0)}）": {
"en": "Level matches EXP (Lv.{lv}, EXP {info.get('exp', 0)})",
"ja": "レベルと経験値が一致（Lv.{lv}、EXP {info.get('exp', 0)}）",
"src": "final"
},
"等级 {lv} 超出 1~100": {
"en": "Level {lv} is outside 1-100",
"ja": "レベル {lv} は 1〜100 の範囲外",
"src": "final"
},
"经验值超过 100 级上限": {
"en": "EXP exceeds the level-100 cap",
"ja": "経験値がレベル100の上限を超えています",
"src": "final"
},
"努力值单项超过 255": {
"en": "An EV stat exceeds 255",
"ja": "努力値の1項目が255を超えています",
"src": "final"
},
"努力值总和 {tot} 超过 510": {
"en": "Total EVs {tot} exceed 510",
"ja": "努力値の合計 {tot} が510を超えています",
"src": "final"
},
"努力值总和 {tot} / 510": {
"en": "Total EVs {tot} / 510",
"ja": "努力値合計 {tot} / 510",
"src": "final"
},
"特性位与 PID 一致": {
"en": "Ability slot matches PID",
"ja": "特性スロットが PID と一致",
"src": "final"
},
"未知图腾形态与 PID 匹配": {
"en": "Unown form matches PID",
"ja": "アンノーンの形が PID と一致",
"src": "final"
},
"未知图腾形态与 PID 不匹配": {
"en": "Unown form does not match PID",
"ja": "アンノーンの形が PID と不一致",
"src": "final"
},
"语言：{LANG_NAMES[lang - 1]}": {
"en": "Language: {LANG_NAMES[lang - 1]}",
"ja": "言語：{LANG_NAMES[lang - 1]}",
"src": "final"
},
"第 {i + 1} 格：空槽位": {
"en": "Slot {i + 1}: empty",
"ja": "{i + 1} 枠目：空き",
"src": "final"
},
"未知{mv}": {
"en": "Unknown {mv}",
"ja": "不明 {mv}",
"src": "final"
},
"{p['label']} 寻址失败": {
"en": "{p['label']}: address lookup failed",
"ja": "{p['label']}：アドレス取得失敗",
"src": "final"
},
"{item['name']} 已发送 {item['value']}（{cost}ms）": {
"en": "{item['name']} sent {item['value']} ({cost}ms)",
"ja": "{item['name']} を送信 {item['value']}（{cost}ms）",
"src": "final"
},
"版本 {APP_VERSION}": {
"en": "Version {APP_VERSION}",
"ja": "バージョン {APP_VERSION}",
"src": "final"
},
"箱子 {i + 1}": {
"en": "Box {i + 1}",
"ja": "ボックス {i + 1}",
"src": "final"
},
"{label} 寻址失败": {
"en": "{label}: address lookup failed",
"ja": "{label}：アドレス取得失敗",
"src": "final"
},
"禁用R键帮助 {'已禁用' if turning_on else '已还原'}（{val}，{cost}ms）": {
"en": "Disable R Help {'disabled' if turning_on else 'restored'} ({val}, {cost}ms)",
"ja": "Rヘルプ無効化 {'無効' if turning_on else '復元'}（{val}、{cost}ms）",
"src": "final"
},
"{name}：没找到备份，只停了锁定": {
"en": "{name}: no backup found; lock stopped only",
"ja": "{name}：バックアップが見つからず、ロックのみ停止",
"src": "final"
},
"{name} 备份文件写入失败，已取消开启": {
"en": "{name}: backup write failed; cancelled",
"ja": "{name}：バックアップ書き込み失敗。中止しました",
"src": "final"
},
"，备份文件 backup\\%s": {
"en": ", backup file backup\\%s",
"ja": "、バックアップ backup\\%s",
"src": "final"
},
"{name} 已开启（{len(targets)} 处，每 {int(LOCK_INTERVAL * 1000)}ms 回写{extra2}，关闭写回备份，{cost}ms）": {
"en": "{name} enabled ({len(targets)} places, rewrite every {int(LOCK_INTERVAL * 1000)}ms{extra2}, closing writes back backup, {cost}ms)",
"ja": "{name} を有効化（{len(targets)} 箇所、{int(LOCK_INTERVAL * 1000)}ms ごとに書き戻し{extra2}、終了時にバックアップを復元、{cost}ms）",
"src": "final"
},
"已停止锁定（数值保持现状）": {
"en": "Lock stopped (value kept)",
"ja": "ロック停止（値は保持）",
"src": "final"
},
"写回备份 0x%02X": {
"en": "Wrote back backup 0x%02X",
"ja": "バックアップを書き戻し 0x%02X",
"src": "final"
},
"上一个操作还没完成，请稍候…": {
"en": "Previous action is still running, please wait…",
"ja": "前の操作が完了していません。お待ちください…",
"src": "final"
},
"{name} 关闭失败：{msg}": {
"en": "{name}: close failed: {msg}",
"ja": "{name}：終了に失敗：{msg}",
"src": "final"
},
"只锁定 0x%s（关闭只停回写）": {
"en": "Locking 0x%s only (closing stops rewrite)",
"ja": "0x%s のみロック（終了時は書き戻し停止のみ）",
"src": "final"
},
"备份原值 0x%02X，锁定 0x%s": {
"en": "Backed up original 0x%02X, locking 0x%s",
"ja": "元の値 0x%02X をバックアップ、0x%s をロック",
"src": "final"
},
"{name} 已关闭（只停回写，数值保持现状）": {
"en": "{name} disabled (rewrite stopped; value kept)",
"ja": "{name} を終了（書き戻し停止、値は保持）",
"src": "final"
},
"{sel['title']} 已解除（只停回写，数值保持现状）": {
"ja": "{sel['title']} を解除（書き戻し停止、値は保持）",
"en": "{sel['title']} cleared (rewrite stopped; value kept)",
"src": "final"
},
"{name} 已开启（锁定 0x{spec['lock']}，每 {int(LOCK_INTERVAL * 1000)}ms 回写）": {
"en": "{name} enabled (locking 0x{spec['lock']}, rewrite every {int(LOCK_INTERVAL * 1000)}ms)",
"ja": "{name} を有効化（0x{spec['lock']} をロック、{int(LOCK_INTERVAL * 1000)}ms ごとに書き戻し）",
"src": "final"
},
"传说圣兽 读取失败": {
"en": "Legendary beasts: read failed",
"ja": "伝説の獣：読み込み失敗",
"src": "final"
},
"未知（内存 %s，值 %s）": {
"en": "Unknown (memory %s, value %s)",
"ja": "不明（メモリ %s、値 %s）",
"src": "final"
},
"，位置 %s": {
"en": ", position %s",
"ja": "、位置 %s",
"src": "final"
},
"传说圣兽 已读取（%s%s）": {
"en": "Legendary beasts loaded (%s%s)",
"ja": "伝説の獣を読み込みました（%s%s）",
"src": "final"
},
"寻址失败: {feat['name']} → {bad['expr']}": {
"en": "Address lookup failed: {feat['name']} → {bad['expr']}",
"ja": "アドレス取得失敗：{feat['name']} → {bad['expr']}",
"src": "final"
},
"写入失败: {feat['name']} @ 0x{fail[0]} (值 {fail[1]})": {
"en": "Write failed: {feat['name']} @ 0x{fail[0]} (value {fail[1]})",
"ja": "書き込み失敗：{feat['name']} @ 0x{fail[0]}（値 {fail[1]}）",
"src": "final"
},
"{feat['name']} {'已开启' if feature_states[index] else '已关闭'}（{len(plan)} 处，{cost_ms}ms）": {
"en": "{feat['name']} {'on' if feature_states[index] else 'off'} ({len(plan)} places, {cost_ms}ms)",
"ja": "{feat['name']} {'オン' if feature_states[index] else 'オフ'}（{len(plan)} 箇所、{cost_ms}ms）",
"src": "final"
},
"寻址失败: {feat['name']}": {
"en": "Address lookup failed: {feat['name']}",
"ja": "アドレス取得失敗：{feat['name']}",
"src": "final"
},
"写入失败: {feat['name']} @ 0x{addr}": {
"en": "Write failed: {feat['name']} @ 0x{addr}",
"ja": "書き込み失敗：{feat['name']} @ 0x{addr}",
"src": "final"
},
"寻址失败: {feat['name']} → {feat['expr']}": {
"en": "Address lookup failed: {feat['name']} → {feat['expr']}",
"ja": "アドレス取得失敗：{feat['name']} → {feat['expr']}",
"src": "final"
},
"读取失败: {feat['name']}": {
"en": "Read failed: {feat['name']}",
"ja": "読み込み失敗：{feat['name']}",
"src": "final"
},
"写入失败: 传送门 → {name}": {
"en": "Write failed: Teleport → {name}",
"ja": "書き込み失敗：テレポート → {name}",
"src": "final"
},
"传送门 → {name}（{value}）锁定中，每 {int(LOCK_INTERVAL * 1000)}ms 回写": {
"en": "Teleport → {name} ({value}) locking, rewrite every {int(LOCK_INTERVAL * 1000)}ms",
"ja": "テレポート → {name}（{value}）ロック中、{int(LOCK_INTERVAL * 1000)}ms ごとに書き戻し",
"src": "final"
},
"传送门 已解除锁定（数值保持当前，不还原）": {
"en": "Teleport unlocked (value kept)",
"ja": "テレポートのロック解除（値は保持）",
"src": "final"
},
"美版未提供该地址的映射：{expr.rsplit('+', 1)[-1]}": {
"en": "No US mapping for this address: {expr.rsplit('+', 1)[-1]}",
"ja": "US版のマッピングがありません：{expr.rsplit('+', 1)[-1]}",
"src": "final"
},
"写入失败：杂货店（请确认已进入购买界面）": {
"en": "Shop: write failed (open the buy menu first)",
"ja": "ショップ：書き込み失敗（購入画面を開いてください）",
"src": "final"
},
"杂货店锁定：{shop_item_name()}（{item}）金额 {money} 数量 {qty}": {
"en": "Shop locked: {shop_item_name()} ({item}) price {money} qty {qty}",
"ja": "ショップロック：{shop_item_name()}（{item}）金額 {money} コ {qty}",
"src": "final"
},
"杂货店 已解除锁定（数值保持当前，不还原）": {
"en": "Shop unlocked (values kept)",
"ja": "ショップのロック解除（値は保持）",
"src": "final"
},
"{item['name']} → {name}（不修改数值）": {
"en": "{item['name']} → {name} (value unchanged)",
"ja": "{item['name']} → {name}（値は変更しない）",
"src": "final"
},
"已关闭（恢复默认）": {
"en": "Off (restored default)",
"ja": "オフ（初期設定に戻す）",
"src": "final"
},
"等级请输入 0~{limit}（0 = 恢复默认）": {
"en": "Enter level 0-{limit} (0 = restore default)",
"ja": "レベルは 0〜{limit} で入力（0 = 初期設定）",
"src": "final"
},
"已恢复默认（输入 0）": {
"en": "Restored default (input 0)",
"ja": "初期設定に戻しました（0 入力）",
"src": "final"
},
"已开启（{lvl} 级 → {target}）": {
"en": "On (Lv.{lvl} → {target})",
"ja": "オン（Lv.{lvl} → {target}）",
"src": "final"
},
"寻址失败: {feat['name']}（请确认游戏已加载）": {
"en": "Address lookup failed: {feat['name']} (is the game loaded?)",
"ja": "アドレス取得失敗：{feat['name']}（ゲームが読み込まれていますか？）",
"src": "final"
},
"E+卡复刻是日版专属功能，美版（BPRE/BPGE）无法使用": {
"en": "e-Reader cards are JP-only; unavailable on US (BPRE/BPGE)",
"ja": "カードe+復刻は日本版専用です。US版（BPRE/BPGE）では使用できません",
"src": "final"
},
"「{name}」需要先点「解密」才能使用": {
"en": "\"{name}\" requires Decrypt first",
"ja": "「{name}」は先に「Decrypt」が必要です",
"src": "final"
},
"{spec['label']}读取失败（地址不可读）": {
"en": "{spec['label']}: read failed (address unreadable)",
"ja": "{spec['label']}：読み込み失敗（アドレスが読めません）",
"src": "final"
},
"精灵捕获总数 寻址失败": {
"en": "Caught total: address lookup failed",
"ja": "捕獲数：アドレス取得失敗",
"src": "final"
},
"精灵捕获总数 写入失败": {
"en": "Caught total: write failed",
"ja": "捕獲数：書き込み失敗",
"src": "final"
},
"精灵捕获总数 已写入 {val}（0x{val}，4 字节，{cost}ms）": {
"en": "Caught total written: {val} (0x{val}, 4 bytes, {cost}ms)",
"ja": "捕獲数を書き込み：{val}（0x{val}、4バイト、{cost}ms）",
"src": "final"
},
"玩家信息已刷新（{len(PLAYER_FIELDS)} 项，{cost}ms）": {
"en": "Player info refreshed ({len(PLAYER_FIELDS)} fields, {cost}ms)",
"ja": "プレイヤー情報を更新（{len(PLAYER_FIELDS)} 項目、{cost}ms）",
"src": "final"
},
"玩家信息已刷新，{fails} 项读取失败（{cost}ms）": {
"en": "Player info refreshed, {fails} fields failed ({cost}ms)",
"ja": "プレイヤー情報を更新、{fails} 項目が失敗（{cost}ms）",
"src": "final"
},
"缺少 image/{fname}": {
"en": "Missing image/{fname}",
"ja": "image/{fname} がありません",
"src": "final"
},
"{b['label']} 已写入，但回读不一致": {
"en": "{b['label']} written, but read-back differs",
"ja": "{b['label']} を書き込みましたが、読み戻しが一致しません",
"src": "final"
},
"{b['label']} 已写入 {b['len']} 字节（{cost}ms）": {
"en": "{b['label']} written: {b['len']} bytes ({cost}ms)",
"ja": "{b['label']} を書き込み：{b['len']} バイト（{cost}ms）",
"src": "final"
},
"{b['label']} 已备份 → backup/{name}": {
"en": "{b['label']} backed up → backup/{name}",
"ja": "{b['label']} をバックアップ → backup/{name}",
"src": "final"
},
"恢复失败：不是本工具的备份文件": {
"en": "Restore failed: not a backup from this tool",
"ja": "復元失敗：このツールのバックアップではありません",
"src": "final"
},
"恢复失败：清单损坏（{e}）": {
"en": "Restore failed: manifest corrupted ({e})",
"ja": "復元失敗：マニフェストが破損（{e}）",
"src": "final"
},
"恢复失败：长度不符（{len(data)}）": {
"en": "Restore failed: length mismatch ({len(data)})",
"ja": "復元失敗：長さが不一致（{len(data)}）",
"src": "final"
},
"恢复失败：SHA1 校验不通过": {
"en": "Restore failed: SHA1 mismatch",
"ja": "復元失敗：SHA1 が一致しません",
"src": "final"
},
"恢复失败：写入出错": {
"en": "Restore failed: write error",
"ja": "復元失敗：書き込みエラー",
"src": "final"
},
"恢复完成，但回读不一致": {
"en": "Restored, but read-back differs",
"ja": "復元しましたが、読み戻しが一致しません",
"src": "final"
},
"{b['label']} 已恢复 {b['len']} 字节（{cost}ms）": {
"en": "{b['label']} restored: {b['len']} bytes ({cost}ms)",
"ja": "{b['label']} を復元：{b['len']} バイト（{cost}ms）",
"src": "final"
},
"{name} 已解除锁定（数值不还原）": {
"en": "{name} unlocked (value kept)",
"ja": "{name} のロック解除（値は保持）",
"src": "final"
},
"{name} 锁定中（{len(plan)} 处，每 {int(LOCK_INTERVAL * 1000)}ms 回写，首写 {cost}ms）": {
"en": "{name} locking ({len(plan)} places, rewrite every {int(LOCK_INTERVAL * 1000)}ms, first write {cost}ms)",
"ja": "{name} ロック中（{len(plan)} 箇所、{int(LOCK_INTERVAL * 1000)}ms ごとに書き戻し、初回 {cost}ms）",
"src": "final"
},
"{name} {'已启用' if on else '已关闭'}（{len(patches)} 处，{cost}ms）": {
"en": "{name} {'enabled' if on else 'disabled'} ({len(patches)} places, {cost}ms)",
"ja": "{name} {'有効' if on else '無効'}（{len(patches)} 箇所、{cost}ms）",
"src": "final"
},
"（被覆盖或未写入）": {
"en": "(overwritten or not written)",
"ja": "（上書きまたは未書き込み）",
"src": "final"
},
"{name} 锁定中（{len(patches)} 处，每 {int(LOCK_INTERVAL * 1000)}ms 回写，首写 {cost}ms）": {
"en": "{name} locking ({len(patches)} places, rewrite every {int(LOCK_INTERVAL * 1000)}ms, first write {cost}ms)",
"ja": "{name} ロック中（{len(patches)} 箇所、{int(LOCK_INTERVAL * 1000)}ms ごとに書き戻し、初回 {cost}ms）",
"src": "final"
},
"（空）": {
"en": "(empty)",
"ja": "なし",
"src": "final"
},
"训练家队伍读取失败（一只也没读到）": {
"en": "Trainer team read failed (none found)",
"ja": "トレーナー手持ちの読み込み失敗（0匹）",
"src": "final"
},
"PK3 文件": {
"en": "PK3 files",
"ja": "PK3 ファイル",
"src": "final"
},
"队伍第 {i + 1} 只（右键队伍格子选目标写入）": {
"en": "Team slot {i + 1} (right-click a slot to choose target)",
"ja": "手持ち {i + 1} 匹目（右クリックで書き込み先を選択）",
"src": "final"
},
"左边还没有载入宝可梦（右键格子 → 读取到编辑器）": {
"en": "No Pokémon loaded (right-click a slot → Load)",
"ja": "ポケモンが未読み込み（右クリック → ロード）",
"src": "final"
},
"第 {slot + 1} 格 · ": {
"en": "Slot {slot + 1} · ",
"ja": "{slot + 1} 枠目 · ",
"src": "final"
},
"等级与经验不符：经验对应 Lv.{calc}，当前 Lv.{lv}": {
"en": "Level/EXP mismatch: EXP implies Lv.{calc}, current Lv.{lv}",
"ja": "レベルと経験値が不一致：経験値は Lv.{calc}、現在は Lv.{lv}",
"src": "final"
},
"特性位与 PID 不一致（应为 PID & 1）": {
"en": "Ability slot does not match PID (should be PID & 1)",
"ja": "特性スロットが PID と不一致（PID & 1 のはず）",
"src": "final"
},
"该种族只有一个特性，特性位应为 0": {
"en": "Single-ability species; the slot should be 0",
"ja": "この種族は特性が1つなので、特性スロットは 0 のはず",
"src": "final"
},
"特性位正确（单特性种族）": {
"en": "Ability slot OK (single-ability)",
"ja": "特性スロットは正常（単特性の種族）",
"src": "final"
},
"语言值 {lang} 非法": {
"en": "Language value {lang} is invalid",
"ja": "言語値 {lang} が不正",
"src": "final"
},
"版本值 {game} 不是火红/叶绿": {
"en": "Game value {game} is not FireRed/LeafGreen",
"ja": "バージョン値 {game} はファイアレッド/リーフグリーンではありません",
"src": "final"
},
"精灵球编号 {ball} 异常": {
"en": "Ball ID {ball} looks wrong",
"ja": "ボール番号 {ball} が異常",
"src": "final"
},
"标记为蛋，但等级高于 5": {
"en": "Marked as egg but level is above 5",
"ja": "タマゴなのにレベルが5を超えています",
"src": "final"
},
"蛋标记与等级相符": {
"en": "Egg flag agrees with level",
"ja": "タマゴの印とレベルが一致",
"src": "final"
},
"招式重复：": {
"en": "Duplicate moves: ",
"ja": "わざの重複：",
"src": "final"
},
"「{nm}」升级需 Lv.{need}，学习器/教学/遗传都不支持": {
"en": "\"{nm}\" needs Lv.{need} to learn; TM/tutor/egg move not supported",
"ja": "「{nm}」は Lv.{need} で習得。わざマシン/教え/遺伝では習得できません",
"src": "final"
},
"「{nm}」无法通过升级/学习器/秘传机/教学/遗传获得": {
"en": "\"{nm}\" cannot be learned by level/TM/HM/tutor/egg",
"ja": "「{nm}」はレベルアップ/わざマシン/ひでん/教え/遺伝では習得できません",
"src": "final"
},
"没有任何招式": {
"en": "No moves",
"ja": "わざがありません",
"src": "final"
},
"招式全部可学：": {
"en": "All moves learnable: ",
"ja": "すべてのわざを習得可能：",
"src": "final"
},
"「{nm}」只能靠遗传获得（需为蛋孵化）": {
"en": "\"{nm}\" is egg-move only (must be hatched)",
"ja": "「{nm}」は遺伝でのみ習得（タマゴ孵化が必要）",
"src": "final"
},
"昵称超过 10 个字符": {
"en": "Nickname exceeds 10 characters",
"ja": "ニックネームが10文字を超えています",
"src": "final"
},
"训练家名超过 7 个字符": {
"en": "OT name exceeds 7 characters",
"ja": "トレーナー名が7文字を超えています",
"src": "final"
},
"PID/IV 关联：{_m}（符合 3 代 RNG）": {
"en": "PID/IV correlation: {_m} (matches Gen 3 RNG)",
"ja": "PID/IV の関連：{_m}（第3世代 RNG に一致）",
"src": "final"
},
"PID/IV 关联：未匹配 Method 1/2/4（定点/蛋/其他方式也正常）": {
"en": "PID/IV correlation: no Method 1/2/4 match (normal for static/egg)",
"ja": "PID/IV の関連：Method 1/2/4 に一致せず（固定/タマゴ等では正常）",
"src": "final"
},
"未发现明显问题（招式/个体已按 PKHeX 数据校验）": {
"en": "No obvious problems (moves/IVs verified against PKHeX data)",
"ja": "目立った問題はありません（わざ/個体値は PKHeX データで検証済み）",
"src": "final"
},
"发现 {errs['n']} 处确定性问题": {
"en": "Found {errs['n']} definite issues",
"ja": "{errs['n']} 件の問題を検出",
"src": "final"
},
"发现 {warns['n']} 处可疑项": {
"en": "Found {warns['n']} suspicious items",
"ja": "{warns['n']} 件の疑わしい項目を検出",
"src": "final"
},
"请先点「读取箱子」": {
"en": "Click \"Load Box\" first",
"ja": "先に「ボックスをロード」を押してください",
"src": "final"
},
"第 {i + 1} 格 · 空槽位": {
"en": "Slot {i + 1} · empty",
"ja": "{i + 1} 枠目 · 空き",
"src": "final"
},
"第 {i + 1} 格是空的，可以添加": {
"en": "Slot {i + 1} is empty; you can add one",
"ja": "{i + 1} 枠目は空です。追加できます",
"src": "final"
},
"  蛋": {
"en": "  Egg",
"ja": "  タマゴ",
"src": "final"
},
"已读取第 {i + 1} 格到编辑器": {
"en": "Loaded slot {i + 1} into the editor",
"ja": "{i + 1} 枠目をエディタに読み込みました",
"src": "final"
},
"第 {i + 1} 格写入失败": {
"en": "Slot {i + 1}: write failed",
"ja": "{i + 1} 枠目：書き込み失敗",
"src": "final"
},
"第 {i + 1} 格回读不一致，请检查": {
"en": "Slot {i + 1} read-back differs, please check",
"ja": "{i + 1} 枠目の読み戻しが一致しません。確認してください",
"src": "final"
},
"第 {i + 1} 格本来就是空的": {
"en": "Slot {i + 1} was already empty",
"ja": "{i + 1} 枠目は元から空です",
"src": "final"
},
"第 {i + 1} 格删除失败": {
"en": "Slot {i + 1}: delete failed",
"ja": "{i + 1} 枠目：削除失敗",
"src": "final"
},
"第 {i + 1} 格已清空": {
"en": "Slot {i + 1} cleared",
"ja": "{i + 1} 枠目を空にしました",
"src": "final"
},
"导入失败": {
"en": "Import failed",
"ja": "読み込み失敗",
"src": "final"
},
"文件只有 {len(data)} 字节": {
"en": "File is only {len(data)} bytes",
"ja": "ファイルは {len(data)} バイトしかありません",
"src": "final"
},
"导入的 pk3（右键格子选目标写入）": {
"en": "Imported pk3 (right-click a slot to write)",
"ja": "読み込んだ pk3（右クリックで書き込み先を選択）",
"src": "final"
},
"已导入 {os.path.basename(path)}": {
"en": "Imported {os.path.basename(path)}",
"ja": "{os.path.basename(path)} を読み込みました",
"src": "final"
},
"请先连接 Switch，再点分类读取": {
"en": "Connect to Switch, then load a category",
"ja": "先にSwitchへ接続し、カテゴリを読み込んでください",
"src": "final"
},
"正在读取 {p['label']} …": {
"en": "Loading {p['label']} …",
"ja": "{p['label']} を読み込み中 …",
"src": "final"
},
"{p['label']} 读取失败（地址不可读）": {
"en": "{p['label']}: read failed (address unreadable)",
"ja": "{p['label']}：読み込み失敗（アドレスが読めません）",
"src": "final"
},
"第 {i + 1} 格是空的，没有可写入的内容": {
"en": "Slot {i + 1} is empty; nothing to write",
"ja": "{i + 1} 枠目は空です。書き込む内容がありません",
"src": "final"
},
"第 {i + 1} 格 → {name} ×{qty}（{cost}ms）": {
"en": "Slot {i + 1} → {name} ×{qty} ({cost}ms)",
"ja": "{i + 1} 枠目 → {name} ×{qty}（{cost}ms）",
"src": "final"
},
"赔付请先输入数字": {
"en": "Enter a number for payout",
"ja": "払い戻しは数字を入力してください",
"src": "final"
},
"赔付写入失败": {
"en": "Payout: write failed",
"ja": "払い戻し：書き込み失敗",
"src": "final"
},
"赔付 已发送 {val}（{cost}ms）": {
"en": "Payout sent: {val} ({cost}ms)",
"ja": "払い戻しを送信：{val}（{cost}ms）",
"src": "final"
},
"图鉴读取失败（请确认游戏已加载）": {
"en": "Pokédex read failed (is the game loaded?)",
"ja": "図鑑の読み込み失敗（ゲームが読み込まれていますか？）",
"src": "final"
},
"全遇见": {
"en": "Seen all",
"ja": "全見つけ",
"src": "final"
},
"全未遇": {
"en": "None seen",
"ja": "全未見",
"src": "final"
},
"全捕获": {
"en": "Caught all",
"ja": "全捕獲",
"src": "final"
},
"全未捕": {
"en": "None caught",
"ja": "全未獲",
"src": "final"
},
"见": {
"en": "Seen",
"ja": "見",
"src": "final"
},
"捕": {
"en": "Caught",
"ja": "捕",
"src": "final"
},
"已备份 → backup/{name}": {
"en": "Backed up → backup/{name}",
"ja": "バックアップ → backup/{name}",
"src": "final"
},
"选择图鉴备份": {
"en": "Select Pokédex backup",
"ja": "図鑑バックアップを選択",
"src": "final"
},
"图鉴备份": {
"en": "Pokédex backup",
"ja": "図鑑バックアップ",
"src": "final"
},
"导入失败：{e}": {
"en": "Import failed: {e}",
"ja": "読み込み失敗：{e}",
"src": "final"
},
"导入失败：不是本工具的图鉴备份": {
"en": "Import failed: not a Pokédex backup from this tool",
"ja": "読み込み失敗：このツールの図鑑バックアップではありません",
"src": "final"
},
"导入失败：清单损坏（{e}）": {
"en": "Import failed: manifest corrupted ({e})",
"ja": "読み込み失敗：マニフェストが破損（{e}）",
"src": "final"
},
"导入失败：数据长度不符（{len(payload)}）": {
"en": "Import failed: data length mismatch ({len(payload)})",
"ja": "読み込み失敗：データ長が不一致（{len(payload)}）",
"src": "final"
},
"导入失败：SHA1 校验不通过": {
"en": "Import failed: SHA1 mismatch",
"ja": "読み込み失敗：SHA1 が一致しません",
"src": "final"
},
"已载入 {tag}（TID 与当前不同）": {
"en": "Loaded {tag} (TID differs from current)",
"ja": "{tag} を読み込みました（TID が現在と異なります）",
"src": "final"
},
"已载入 {tag}，点「保存」写入": {
"en": "Loaded {tag}; click Save to write",
"ja": "{tag} を読み込みました。「保存」で書き込みます",
"src": "final"
},
"保存失败：遇见写入失败": {
"en": "Save failed: seen write failed",
"ja": "保存失敗：出会いの書き込みに失敗",
"src": "final"
},
"保存失败：捕获写入失败": {
"en": "Save failed: caught write failed",
"ja": "保存失敗：捕獲の書き込みに失敗",
"src": "final"
},
"已写入，但回读校验不一致": {
"en": "Written, but read-back verification differs",
"ja": "書き込みましたが、読み戻し検証が一致しません",
"src": "final"
},
"已保存并校验（遇见 {dex_count(s)} / 捕获 {dex_count(c)}）": {
"en": "Saved and verified (seen {dex_count(s)} / caught {dex_count(c)})",
"ja": "保存して検証済み（出会い {dex_count(s)} / 捕獲 {dex_count(c)}）",
"src": "final"
},
"导入": {
"en": "Import",
"ja": "読み込み",
"src": "final"
},
"解密失败：寻址失败（请确认游戏已加载）": {
"en": "Decrypt failed: address lookup failed (is the game loaded?)",
"ja": "解読失敗：アドレス取得失敗（ゲームが読み込まれていますか？）",
"src": "final"
},
"解密失败：写入 0x{addr} 失败": {
"en": "Decrypt failed: write to 0x{addr} failed",
"ja": "解読失敗：0x{addr} への書き込みに失敗",
"src": "final"
},
"解密完成（{cost}ms），请保存记录后按 ABXY 重启游戏": {
"en": "Decrypt complete ({cost}ms). Save, then press ABXY to restart the game.",
"ja": "解読完了（{cost}ms）。セーブしてから ABXY でゲームを再起動してください",
"src": "final"
},
"解密完成，请保存好记录\n按下ABXY重启游戏生效": {
"en": "Decrypt Complete! Be sure to save your record.\nthen press ABXY to restart and apply.",
"ja": "解読完了！記録ちゃんとセーブしてね\nABXY で再起動すると有効になります",
"src": "final"
},
"正在连接…": {
"en": "Connecting…",
"ja": "接続中…",
"src": "final"
},
"连接出错：{e}": {
"en": "Connection error: {e}",
"ja": "接続エラー：{e}",
"src": "final"
},
"连接失败：{e}": {
"en": "Connection failed: {e}",
"ja": "接続失敗：{e}",
"src": "final"
},
"已连接【{version_label()}】（{connect_ms}ms，往返 {rtt_ms}ms，指针命令 {'开' if pointer_ok else '关'}）": {
"en": "Connected [{version_label()}] ({connect_ms}ms, RTT {rtt_ms}ms, pointer cmds {'on' if pointer_ok else 'off'})",
"ja": "接続しました【{version_label()}】（{connect_ms}ms、往復 {rtt_ms}ms、ポインタコマンド {'オン' if pointer_ok else 'オフ'}）",
"src": "final"
},
"已断开连接": {
"en": "Disconnected",
"ja": "切断しました",
"src": "final"
},
"网站": {
"en": "Website",
"ja": "サイト",
"src": "final"
},
"作者": {
"en": "Author",
"ja": "作者",
"src": "final"
},
"露易娘": {
"en": "Ruimusume",
"ja": "露易娘",
"src": "final"
},
"支持": {
"en": "Support",
"ja": "支援",
"src": "final"
},
"时鹏亮": {
"en": "Shi Pengliang",
"ja": "時鵬亮",
"src": "final"
},
"给任意控件挂一个悬停说明（Tk 没有内置 tooltip，用无边框 Toplevel 实现）": {
"en": "Attach a hover tooltip to any widget (Tk has no built-in tooltip)",
"ja": "任意のウィジェットにホバー説明を付ける（Tk に tooltip は無い）",
"src": "final"
},
"已用 0 / 0 格": {
"en": "0 / 0 slots used",
"ja": "0 / 0 使用中",
"src": "final"
},
"已切换到箱子 {i + 1}，读取一只后显示检查结果": {
"en": "Switched to Box {i + 1}; load one to see the check result",
"ja": "ボックス {i + 1} に切替。1匹読み込むと検査結果を表示します",
"src": "final"
},
"已切换到箱子 {i + 1}（连接后点「读取箱子」载入）": {
"en": "Switched to Box {i + 1} (connect and click Load Box)",
"ja": "ボックス {i + 1} に切替（接続して「ボックスをロード」）",
"src": "final"
},
"右键箱子格子 →「读取」，这里显示合法性检查结果": {
"en": "Right-click a box slot → Read; the legality check appears here",
"ja": "ボックスの枠を右クリック →「読み込み」で、ここに合法性チェックの結果が出ます",
"src": "final"
},
"还原（全部 FF）": {
"en": "Restore (all FF)",
"ja": "復元（全て FF）",
"src": "final"
},
"{label} 写入失败 @ +{off}": {
"en": "{label}: write failed @ +{off}",
"ja": "{label}：書き込み失敗 @ +{off}",
"src": "final"
},
"{label} 已写入（{ECARD_SIZE} 字节，{cost}ms）": {
"en": "{label} written ({ECARD_SIZE} bytes, {cost}ms)",
"ja": "{label} を書き込み（{ECARD_SIZE} バイト、{cost}ms）",
"src": "final"
},
"禁用R键帮助 寻址失败": {
"en": "Disable R Help: address lookup failed",
"ja": "Rヘルプ無効化：アドレス取得失敗",
"src": "final"
},
"禁用R键帮助 写入失败（{val}）": {
"en": "Disable R Help: write failed ({val})",
"ja": "Rヘルプ無効化：書き込み失敗（{val}）",
"src": "final"
},
"跳过标题 寻址失败：{bad['expr']}": {
"en": "Skip Title: address lookup failed: {bad['expr']}",
"ja": "タイトルスキップ：アドレス取得失敗：{bad['expr']}",
"src": "final"
},
"跳过标题 写入失败 @ 0x{fail[0]}（{fail[1]}）": {
"en": "Skip Title: write failed @ 0x{fail[0]} ({fail[1]})",
"ja": "タイトルスキップ：書き込み失敗 @ 0x{fail[0]}（{fail[1]}）",
"src": "final"
},
"跳过标题 {'已开启' if turning_on else '已关闭'}（{len(plan)} 处，{cost}ms）": {
"en": "Skip Title {'enabled' if turning_on else 'disabled'} ({len(plan)} places, {cost}ms)",
"ja": "タイトルスキップ {'有効' if turning_on else '無効'}（{len(plan)} 箇所、{cost}ms）",
"src": "final"
},
"开": {
"en": "On",
"ja": "オン",
"src": "final"
},
"关": {
"en": "Off",
"ja": "オフ",
"src": "final"
},
"第 {n} 格": {
"ja": "第 {n} 枠",
"en": "Slot {n}",
"src": "user"
},
"第 {n} 格：空槽位": {
"ja": "第 {n} 枠：空きスロット",
"en": "Slot {n}: empty",
"src": "user"
},
"已切换到箱子 {n}，读取一只后显示检查结果": {
"ja": "ボックス {n} に切り替えました。1匹読み込むと結果を表示します",
"en": "Switched to Box {n}; read one Pokémon to see results",
"src": "user"
},
"种族编号 {n} 有效": {
"ja": "種族番号 {n} は有効",
"en": "Species ID {n} is valid",
"src": "user"
},
"种族编号 {n} 不在火红叶绿有效范围": {
"ja": "種族番号 {n} は FRLG の有効範囲外",
"en": "Species ID {n} is outside the FRLG range",
"src": "user"
},
"等级与经验一致（Lv.{lv}，EXP {exp}）": {
"ja": "レベルと経験値が一致（Lv.{lv}、EXP {exp}）",
"en": "Level and EXP agree (Lv.{lv}, EXP {exp})",
"src": "user"
},
"语言：{lang}": {
"ja": "言語：{lang}",
"en": "Language: {lang}",
"src": "user"
},
"版本 / 精灵球：{g} / {b}": {
"ja": "バージョン / ボール：{g} / {b}",
"en": "Game / Ball: {g} / {b}",
"src": "user"
},
"相遇等级 {m} 高于当前等级 {lv}": {
"ja": "遭遇レベル {m} が現在のレベル {lv} より高い",
"en": "Met level {m} is higher than current level {lv}",
"src": "user"
},
"相遇等级 {m} ≤ Lv.{lv}": {
"ja": "遭遇レベル {m} ≤ Lv.{lv}",
"en": "Met level {m} ≤ Lv.{lv}",
"src": "user"
},
"招式重复：{list}": {
"ja": "わざが重複：{list}",
"en": "Duplicate moves: {list}",
"src": "user"
},
"「{move}」升级需 Lv.{lv}，学习器/教学/遗传都不支持": {
"ja": "「{move}」は Lv.{lv} で習得。わざマシン/教え/遺伝では不可",
"en": "{move} needs Lv.{lv}; not available via TM/tutor/egg",
"src": "user"
},
"「{move}」无法通过升级/学习器/秘传机/教学/遗传获得": {
"ja": "「{move}」はレベルアップ/わざマシン/ひでん/教え/遺伝では習得できません",
"en": "{move} cannot be learned by level/TM/HM/tutor/egg",
"src": "user"
},
"招式全部可学：{list}": {
"ja": "わざはすべて習得可能：{list}",
"en": "All moves learnable: {list}",
"src": "user"
},
"「{move}」只能靠遗传获得（需为蛋孵化）": {
"ja": "「{move}」は遺伝でのみ習得（タマゴ孵化が必要）",
"en": "{move} is egg-only (must be hatched)",
"src": "user"
},
"PID/IV 关联：{m}（符合 3 代 RNG）": {
"ja": "PID/IV の関連：{m}（第3世代RNGに一致）",
"en": "PID/IV correlation: {m} (matches Gen 3 RNG)",
"src": "user"
},
"发现 {n} 处确定性问题": {
"ja": "{n} 件の明確な問題を検出",
"en": "{n} definite problem(s) found",
"src": "user"
},
"发现 {n} 处可疑项": {
"ja": "{n} 件の不審な点を検出",
"en": "{n} suspicious item(s)",
"src": "user"
},
"第 {n} 格：{name} Lv.{lv}": {
"ja": "第 {n} 枠：{name} Lv.{lv}",
"en": "Slot {n}: {name} Lv.{lv}",
"src": "user"
},
"第 {n} 格：（空）": {
"ja": "第 {n} 枠：（空）",
"en": "Slot {n}: (empty)",
"src": "user"
},
"第 {n} 格 · {name} Lv.{lv}": {
"ja": "第 {n} 枠 · {name} Lv.{lv}",
"en": "Slot {n} · {name} Lv.{lv}",
"src": "user"
},
"队伍第 {n} 只：{name} Lv.{lv}": {
"ja": "手持ち {n} 匹目：{name} Lv.{lv}",
"en": "Party #{n}: {name} Lv.{lv}",
"src": "user"
},
"队伍第 {n} 只：（空）": {
"ja": "手持ち {n} 匹目：（空）",
"en": "Party #{n}: (empty)",
"src": "user"
},
"已写入队伍第 {n} 只：{a} Lv.{la}（{ms}ms）": {
"ja": "手持ち {n} 匹目に書き込みました：{a} Lv.{la}（{ms}ms）",
"en": "Written to party #{n}: {a} Lv.{la} ({ms}ms)",
"src": "user"
},
"确定删除队伍第 {n} 只的 {a} 吗？": {
"ja": "手持ち {n} 匹目の {a} を削除しますか？",
"en": "Delete {a} from party #{n}?",
"src": "user"
},
"队伍第 {n} 只本来就是空的": {
"ja": "手持ち {n} 匹目はもともと空です",
"en": "Party #{n} is already empty",
"src": "user"
},
"已写入第 {n} 格：{a} Lv.{la}（{ms}ms）": {
"ja": "第 {n} 枠に書き込みました：{a} Lv.{la}（{ms}ms）",
"en": "Written to slot {n}: {a} Lv.{la} ({ms}ms)",
"src": "user"
},
"第 {n} 格回读不一致，请检查": {
"ja": "第 {n} 枠の読み戻しが一致しません。確認してください",
"en": "Slot {n} read-back mismatch; please check",
"src": "user"
},
"第 {n} 格本来就是空的": {
"ja": "第 {n} 枠はもともと空です",
"en": "Slot {n} is already empty",
"src": "user"
},
"确定删除第 {n} 格的 {a} 吗？": {
"ja": "第 {n} 枠の {a} を削除しますか？",
"en": "Delete {a} in slot {n}?",
"src": "user"
},
"{label} 已读 {n} 格：{unknown} 格 ID 未知、{odd} 格数量异常（字节布局可能不对）": {
"ja": "{label}：{n} 枠読み込み。ID 不明 {unknown} 枠、数量異常 {odd} 枠（バイト配置が違う可能性）",
"en": "{label}: read {n} slots; {unknown} unknown IDs, {odd} odd quantities (layout may be wrong)",
"src": "user"
},
"{label} 已读 {n} 格（{ms}ms）": {
"ja": "{label}：{n} 枠読み込み（{ms}ms）",
"en": "{label}: read {n} slots ({ms}ms)",
"src": "user"
},
"遇见 {n} 只 · 捕获 {m} 只": {
"ja": "出会い {n} 匹 · 捕獲 {m} 匹",
"en": "Seen {n} · Caught {m}",
"src": "user"
},
"第 {n} 格已有：{a} Lv.{la}\n确定覆盖成 {b} 吗？": {
"ja": "第 {n} 枠には既に {a} Lv.{la} がいます\n{b} で上書きしますか？",
"en": "Slot {n} already has {a} Lv.{la}\nOverwrite with {b}?",
"src": "user"
},
"队伍第 {n} 只已有：{a} Lv.{la}\n确定覆盖成 {b} Lv.{lb} 吗？\n（只写 0x50 数据块，能力值/HP 保持原样，升级或去精灵中心后会重算）": {
"ja": "手持ち {n} 匹目には既に {a} Lv.{la} がいます\n{b} Lv.{lb} で上書きしますか？\n（0x50 のデータのみ書き込み。能力値/HP はそのままで、レベルアップかポケモンセンターで再計算されます）",
"en": "Party #{n} already has {a} Lv.{la}\nOverwrite with {b} Lv.{lb}?\n(Only the 0x50 block is written; stats/HP stay as-is and recalc after level-up or at a Pokemon Center)",
"src": "user"
},
"热气之路(测试)": {
"ja": "ほてりのみち(テスト)",
"en": "KINDLE ROAD(test)",
"src": "user"
},
"名人堂后捕获数不足 60 可在这里修改\n以便获得正式全国图鉴Flag": {
"ja": "殿堂入り後、捕獲数60未満はここで変更\n正式な全国図鑑フラグを取得できる",
"en": "After Hall of Fame: if caught < 60\nchange here for official National Dex flag",
"src": "user"
},
"移除帮助": {
"ja": "ヘルプ削除",
"en": "Delete Help",
"src": "user"
},
"已连接模拟器【{label}】（已进入存档，版本已识别）": {
"ja": "エミュ接続【{label}】（セーブ読み込み済み、バージョン識別済み）",
"en": "Emulator connected [{label}] (save loaded, version detected)",
"src": "final"
},
"等待游戏启动…（映射 {n} 段）": {
"ja": "ゲーム起動待ち…（マッピング {n} 段）",
"en": "Waiting for game to start… ({n} mappings)",
"src": "final"
},
"已取消连接模拟器": {
"ja": "エミュ接続を中止しました",
"en": "Emulator connection cancelled",
"src": "final"
},
"已连接模拟器（{ms}ms，功能已解锁，版本后台识别中…）": {
"ja": "エミュ接続（{ms}ms、機能は使用可能、バージョンはバックグラウンドで識別中…）",
"en": "Emulator connected ({ms}ms, features unlocked, detecting version in background…)",
"src": "final"
},
"等待模拟器开启 GDB 端口 {port}…（点「断开」可取消）": {
"ja": "エミュの GDB ポート {port} を待機中…（「切断」で中止できます）",
"en": "Waiting for the emulator GDB port {port}… (press Disconnect to cancel)",
"src": "final"
},
"已连上 GDB，等待游戏加载…（点「断开」可取消）": {
"ja": "GDB 接続済み、ゲーム読み込み待ち…（「切断」で中止できます）",
"en": "GDB connected, waiting for the game… (press Disconnect to cancel)",
"src": "final"
},
"等待模拟器 / 游戏加载…（点「断开」可取消）": {
"ja": "エミュ / ゲームの読み込み待ち…（「切断」で中止できます）",
"en": "Waiting for emulator / game… (press Disconnect to cancel)",
"src": "final"
},
"内置翻译表读取失败：{e}": {
"ja": "内蔵の翻訳テーブルの読み込みに失敗：{e}",
"en": "Failed to load built-in translations: {e}",
"src": "final"
}
},
"seg": {
"寻址失败": {
"en": "address lookup failed",
"ja": "アドレス取得失敗"
},
"写入失败": {
"en": "write failed",
"ja": "書き込み失敗"
},
"读取失败": {
"en": "read failed",
"ja": "読み込み失敗"
},
"已开启": {
"en": "on",
"ja": "オン"
},
"已关闭": {
"en": "off",
"ja": "オフ"
},
"已发送": {
"en": "sent",
"ja": "送信しました"
},
"已写入": {
"en": "written",
"ja": "書き込み完了"
},
"已读取": {
"en": "loaded",
"ja": "読み込み完了"
},
"已导出": {
"en": "exported",
"ja": "書き出しました"
},
"已备份": {
"en": "backed up",
"ja": "バックアップ完了"
},
"已恢复": {
"en": "restored",
"ja": "復元しました"
},
"已选择": {
"en": "selected",
"ja": "選択しました"
},
"已载入": {
"en": "loaded",
"ja": "読み込みました"
},
"已锁定": {
"en": "locked",
"ja": "ロックしました"
},
"已解除锁定": {
"en": "unlocked",
"ja": "ロック解除"
},
"已关闭锁定": {
"en": "lock released",
"ja": "ロック解除"
},
"已还原原版": {
"en": "restored original",
"ja": "元に戻しました"
},
"已恢复默认": {
"en": "restored default",
"ja": "初期設定に戻しました"
},
"锁定中": {
"en": "locking",
"ja": "ロック中"
},
"回读": {
"en": "read-back",
"ja": "読み戻し"
},
"读失败": {
"en": "read failed",
"ja": "読み込み失敗"
},
"原始值": {
"en": "original",
"ja": "元の値"
},
"（无）": {
"en": "(None)",
"ja": "（なし）"
},
"未知": {
"en": "unknown",
"ja": "不明"
},
"未知版本": {
"en": "unknown version",
"ja": "不明なバージョン"
},
"是": {
"en": "Yes",
"ja": "はい"
},
"否": {
"en": "No",
"ja": "いいえ"
},
"円": {
"en": "円",
"ja": "円"
},
"日版火红": {
"en": "JP FireRed",
"ja": "日本版 ファイアレッド"
},
"日版叶绿": {
"en": "JP LeafGreen",
"ja": "日本版 リーフグリーン"
},
"美版火红": {
"en": "US FireRed",
"ja": "北米版 ファイアレッド"
},
"美版叶绿": {
"en": "US LeafGreen",
"ja": "北米版 リーフグリーン"
},
"正在处理": {
"en": "Processing",
"ja": "処理中"
},
"请先在下拉框里选择地点": {
"en": "Select a location first",
"ja": "先に場所を選んでください"
},
"请先在下拉框里选择道具": {
"en": "Select an item first",
"ja": "先にアイテムを選んでください"
},
"请输入数字": {
"en": "Enter a number",
"ja": "数字を入力してください"
},
"精灵捕获总数：请输入数字": {
"en": "Caught total: enter a number",
"ja": "捕獲数：数字を入力してください"
},
"请先点「读取队伍」": {
"en": "Click \"Load Team\" first",
"ja": "先に「手持ちをロード」を押してください"
},
"请先开启「%s」": {
"en": "Enable \"%s\" first",
"ja": "先に「%s」を有効にしてください"
},
"找不到「开启喷雾」功能": {
"en": "Spray feature not found",
"ja": "スプレー機能が見つかりません"
},
"上一个操作还没完成，请稍候…": {
"en": "Previous action is still running, please wait…",
"ja": "前の操作が完了していません。お待ちください…"
},
"没有备份文件": {
"en": "No backup file",
"ja": "バックアップがありません"
},
"还原失败": {
"en": "restore failed",
"ja": "復元失敗"
},
"写回备份": {
"en": "wrote backup",
"ja": "バックアップを書き戻しました"
},
"备份失败": {
"en": "backup failed",
"ja": "バックアップ失敗"
},
"恢复失败": {
"en": "restore failed",
"ja": "復元失敗"
},
"恢复失败：不是本工具的备份文件": {
"en": "Restore failed: not a backup from this tool",
"ja": "復元失敗：このツールのバックアップではありません"
},
"恢复失败：SHA1 校验不通过": {
"en": "Restore failed: SHA1 mismatch",
"ja": "復元失敗：SHA1 が一致しません"
},
"恢复失败：写入出错": {
"en": "Restore failed: write error",
"ja": "復元失敗：書き込みエラー"
},
"恢复完成，但回读不一致": {
"en": "Restored, but read-back differs",
"ja": "復元しましたが読み戻しが一致しません"
},
"二进制备份": {
"en": "Binary backup",
"ja": "バイナリバックアップ"
},
"所有文件": {
"en": "All files",
"ja": "すべてのファイル"
},
"选择「": {
"en": "Select \"",
"ja": "「"
},
"」的备份": {
"en": "\" backup",
"ja": "」のバックアップ"
},
"学习器": {
"en": "TM",
"ja": "わざマシン"
},
"秘传机": {
"en": "HM",
"ja": "ひでんマシン"
},
"教学": {
"en": "Tutor",
"ja": "教え技"
},
"遗传": {
"en": "Egg move",
"ja": "遺伝技"
},
"有效": {
"en": "valid",
"ja": "有効"
},
"不在火红叶绿有效范围": {
"en": "out of FRLG range",
"ja": "FRLGの範囲外"
},
"等级与经验一致": {
"en": "Level matches EXP",
"ja": "レベルと経験値が一致"
},
"等级与经验不符：经验对应": {
"en": "Level/EXP mismatch: EXP is for",
"ja": "レベルと経験値が不一致：経験値は"
},
"当前": {
"en": "current",
"ja": "現在"
},
"超出 1~100": {
"en": "out of 1-100",
"ja": "1〜100 の範囲外"
},
"经验值超过 100 级上限": {
"en": "EXP exceeds level 100 cap",
"ja": "経験値がレベル100上限を超えています"
},
"努力值单项超过 255": {
"en": "EV above 255",
"ja": "努力値が255を超えています"
},
"努力值总和": {
"en": "EV total",
"ja": "努力値合計"
},
"超过 510": {
"en": "above 510",
"ja": "510を超えています"
},
"特性位与 PID 一致": {
"en": "Ability bit matches PID",
"ja": "特性ビットがPIDと一致"
},
"特性位与 PID 不一致（应为 PID & 1）": {
"en": "Ability bit does not match PID (should be PID & 1)",
"ja": "特性ビットがPIDと不一致（PID & 1 であるべき）"
},
"该种族只有一个特性，特性位应为 0": {
"en": "This species has one ability; bit should be 0",
"ja": "この種族は特性1つのため、ビットは0であるべき"
},
"特性位正确（单特性种族）": {
"en": "Ability bit correct (single-ability species)",
"ja": "特性ビット正常（単一特性）"
},
"未知图腾形态与 PID 匹配": {
"en": "Unown form matches PID",
"ja": "アンノーンのフォルムがPIDと一致"
},
"未知图腾形态与 PID 不匹配": {
"en": "Unown form does not match PID",
"ja": "アンノーンのフォルムがPIDと不一致"
},
"语言": {
"en": "Language",
"ja": "言語"
},
"等级": {
"en": "Level",
"ja": "レベル"
},
"种族编号": {
"en": "Species ID",
"ja": "種族ID"
},
"格": {
"en": "slot",
"ja": "枠"
},
"只": {
"en": "",
"ja": ""
},
"第": {
"en": "",
"ja": ""
},
"队伍第": {
"en": "Team slot",
"ja": "手持ち"
},
"箱子": {
"en": "Box",
"ja": "ボックス"
},
"队伍": {
"en": "Team",
"ja": "手持ち"
},
"传送门": {
"en": "Teleport",
"ja": "テレポート"
},
"杂货店": {
"en": "Shop",
"ja": "ショップ"
},
"商店 0 元购": {
"en": "Shop free",
"ja": "ショップ無料"
},
"写入失败：商店 0 元购": {
"en": "Shop free: write failed",
"ja": "ショップ無料：書き込み失敗"
},
"写入失败：杂货店（请确认已进入购买界面）": {
"en": "Shop: write failed (open the buy menu first)",
"ja": "ショップ：書き込み失敗（購入画面を開いてください）"
},
"杂货店锁定：": {
"en": "Shop locked: ",
"ja": "ショップロック："
},
"）金额": {
"en": ") price ",
"ja": "）金額 "
},
"数量": {
"en": "qty ",
"ja": "コ "
},
"杂货店 已解除锁定（数值保持当前，不还原）": {
"en": "Shop unlocked (values kept)",
"ja": "ショップのロック解除（値は保持）"
},
"传送门 已解除锁定（数值保持当前，不还原）": {
"en": "Teleport unlocked (value kept)",
"ja": "テレポートのロック解除（値は保持）"
},
"锁定中（": {
"en": "locking (",
"ja": "ロック中（"
},
"锁定中（每": {
"en": "locking (every ",
"ja": "ロック中（"
},
"ms 回写": {
"en": "ms rewrite",
"ja": "ms 書き戻し"
},
"ms 回写，首写": {
"en": "ms rewrite, first write ",
"ja": "ms 書き戻し、初回 "
},
"ms 回写）": {
"en": "ms rewrite)",
"ja": "ms 書き戻し）"
},
"）锁定中，每": {
"en": ") locking, every ",
"ja": "）ロック中、"
},
"处，每": {
"en": " places, every ",
"ja": " 箇所、"
},
"处，": {
"en": " places, ",
"ja": " 箇所、"
},
"已开启（": {
"en": " on (",
"ja": " オン（"
},
"已关闭（": {
"en": " off (",
"ja": " オフ（"
},
"已关闭（只停止锁定，数值保持现状，": {
"en": " off (lock stopped; value unchanged, ",
"ja": " オフ（ロック停止、値は保持、"
},
"已关闭（只停回写，数值保持现状）": {
"en": " off (rewrite stopped; value kept)",
"ja": " オフ（書き戻し停止、値は保持）"
},
"已开启（锁定": {
"en": " on (locked ",
"ja": " オン（ロック "
},
"已解除（只停回写，数值保持现状）": {
"en": " released (rewrite stopped; value kept)",
"ja": " 解除（書き戻し停止、値は保持）"
},
"已解除锁定（数值保持当前，不还原）": {
"en": " unlocked (value kept)",
"ja": " ロック解除（値は保持）"
},
"已解除锁定（数值保持现状，不还原）": {
"en": " unlocked (value kept)",
"ja": " ロック解除（値は保持）"
},
"已解除锁定（数值不还原）": {
"en": " unlocked (value kept)",
"ja": " ロック解除（値は保持）"
},
"吗？": {
"en": "?",
"ja": "？"
},
"（空）": {
"en": "(empty)",
"ja": "（空）"
},
"确定覆盖成": {
"en": "Overwrite with ",
"ja": "上書きします："
},
"确定删除队伍第": {
"en": "Delete team slot #",
"ja": "手持ち #"
},
"只已有：": {
"en": " already has: ",
"ja": " は既に："
},
"只本来就是空的": {
"en": " is already empty",
"ja": " は空です"
},
"只已清空": {
"en": " cleared",
"ja": " を空にしました"
},
"只删除失败": {
"en": " delete failed",
"ja": " の削除に失敗"
},
"只写入失败": {
"en": " write failed",
"ja": " の書き込みに失敗"
},
"这只还没有读取到数据": {
"en": "No data loaded for this slot",
"ja": "この枠はまだ読み込まれていません"
},
"左边还没有载入宝可梦（右键格子 → 读取到编辑器）": {
"en": "No Pokémon loaded (right-click a slot → Load)",
"ja": "ポケモン未読み込み（右クリック→ロード）"
},
"训练家队伍 寻址失败": {
"en": "Trainer team: address lookup failed",
"ja": "トレーナー手持ち：アドレス取得失敗"
},
"训练家队伍读取失败（一只也没读到）": {
"en": "Trainer team read failed (none found)",
"ja": "トレーナー手持ち読み込み失敗（0匹）"
},
"训练家队伍已读取": {
"en": "Trainer team loaded",
"ja": "トレーナー手持ち読み込み完了"
},
"箱子 寻址失败": {
"en": "Box: address lookup failed",
"ja": "ボックス：アドレス取得失敗"
},
"队伍 寻址失败": {
"en": "Team: address lookup failed",
"ja": "手持ち：アドレス取得失敗"
},
"队伍已读取": {
"en": "Team loaded",
"ja": "手持ち読み込み完了"
},
"导出失败": {
"en": "Export failed",
"ja": "書き出し失敗"
},
"导出队伍 pk3": {
"en": "Export team pk3",
"ja": "手持ちpk3を書き出す"
},
"HP 请填数字": {
"en": "HP must be a number",
"ja": "HPは数字で入力してください"
},
"写入 HP 失败": {
"en": "HP write failed",
"ja": "HP書き込み失敗"
},
"HP 已写入": {
"en": "HP written",
"ja": "HP書き込み完了"
},
"招式写入失败": {
"en": "Move write failed",
"ja": "わざ書き込み失敗"
},
"PP 只能是数字": {
"en": "PP must be a number",
"ja": "PPは数字のみ"
},
"写入 PP 失败": {
"en": "PP write failed",
"ja": "PP書き込み失敗"
},
"PP 已写入": {
"en": "PP written",
"ja": "PP書き込み完了"
},
"状态写入失败": {
"en": "Status write failed",
"ja": "状態書き込み失敗"
},
"异常状态 →": {
"en": "Status → ",
"ja": "状態異常 → "
},
"没找到备份，只停了锁定": {
"en": "no backup found; lock stopped only",
"ja": "バックアップなし。ロックのみ停止"
},
"备份文件写入失败，已取消开启": {
"en": "backup write failed; cancelled",
"ja": "バックアップ書き込み失敗。中止しました"
},
"已停止锁定（数值保持现状）": {
"en": "lock stopped (value kept)",
"ja": "ロック停止（値は保持）"
},
"只锁定": {
"en": "lock only",
"ja": "ロックのみ"
},
"（关闭只停回写）": {
"en": "(closing stops rewrite only)",
"ja": "（終了時は書き戻し停止のみ）"
},
"备份原值": {
"en": "Backed up original",
"ja": "元の値をバックアップ"
},
"已自动关闭同字节的": {
"en": "auto-closed same-byte:",
"ja": "同バイトを自動解除："
},
"已关闭（已写回": {
"en": " off (wrote back ",
"ja": " オフ（書き戻し "
},
"处备份，": {
"en": " backups, ",
"ja": " 箇所、"
},
"，备份文件": {
"en": ", backup file ",
"ja": "、バックアップ "
},
"，4 字节，": {
"en": ", 4 bytes, ",
"ja": "、4バイト、"
},
"字节（": {
"en": " bytes (",
"ja": "バイト（"
},
"已写入，但回读不一致": {
"en": " written, but read-back differs",
"ja": " 書き込みましたが読み戻し不一致"
},
"（已写入）": {
"en": "(written)",
"ja": "（書き込み完了）"
},
"（被覆盖或未写入）": {
"en": "(overwritten or not written)",
"ja": "（上書きまたは未書き込み）"
},
"已发送（": {
"en": " sent (",
"ja": " 送信（"
},
"，锁定中，": {
"en": ", locking, ",
"ja": "、ロック中、"
},
"已读取（": {
"en": " loaded (",
"ja": " 読み込み（"
},
"已载入队伍第": {
"en": "Loaded team slot #",
"ja": "手持ち #"
},
"只（右键队伍格子选目标写入）": {
"en": " (right-click a team slot to write)",
"ja": "（右クリックで書き込み先を選択）"
},
"已写入队伍第": {
"en": "Wrote team slot #",
"ja": "手持ち #"
},
"只：": {
"en": ": ",
"ja": "："
},
"只的": {
"en": "'s ",
"ja": " の"
},
"已切换": {
"en": "Switched",
"ja": "切替"
},
"已刷新": {
"en": "refreshed",
"ja": "更新完了"
},
"回读不一致": {
"en": "read-back differs",
"ja": "読み戻し不一致"
},
"写入": {
"en": "write",
"ja": "書き込み"
},
"读取": {
"en": "load",
"ja": "読み込み"
},
"已": {
"en": "",
"ja": ""
},
"只停止锁定": {
"en": "lock stopped only",
"ja": "ロックのみ停止"
},
"数值保持现状": {
"en": "value unchanged",
"ja": "値は保持"
},
"数值保持当前": {
"en": "value kept",
"ja": "値は保持"
},
"不还原": {
"en": "no restore",
"ja": "復元しない"
},
"已写回": {
"en": "wrote back ",
"ja": "書き戻し "
},
"处备份": {
"en": " backups",
"ja": " 箇所"
},
"备份文件已删除": {
"en": "backup deleted",
"ja": "バックアップ削除"
},
"已取消开启": {
"en": "cancelled",
"ja": "中止しました"
},
"锁定": {
"en": "lock",
"ja": "ロック"
},
"关闭只停回写": {
"en": "closing stops rewrite only",
"ja": "終了時は書き戻し停止のみ"
},
"回写": {
"en": "rewrite",
"ja": "書き戻し"
},
"首写": {
"en": "first write",
"ja": "初回"
},
"每": {
"en": "every ",
"ja": ""
}
}
}'''

LANG_DATA = {}
LANG_LOAD_ERR = {"msg": None}     # 内置翻译表解析错误（非空时界面上会提示）
_LANG_TEMPLATES = []
_TR_CACHE = {}
_CJK = re.compile(r"[\u4e00-\u9fff]")
_KANA = re.compile(r"[\u3040-\u30ff\uac00-\ud7af]")   # 假名/韩文：说明这条已经是译文，不能当"中文原文"记

# 运行中切语言用：控件 → 中文原文 / 菜单项原文 / 原始字符宽度
_ORIG_TEXT = {}
_ORIG_MENU = {}
_ORIG_WIDTH = {}
_ORIG_COMBO = {}
_COMBO_REV = {}
_ORIG_COMBO_W = {}
_COMBO_CAP = {}
_OPEN_TOPS = []
_DEX_RETRANS = []      # 图鉴编辑器的重译回调（切语言时刷新行文字）
_ORIG_TITLES = {}
_TITLE_SRC = ""
_STATUS_SRC = {"text": None}      # 状态栏最后一次的中文原文（切语言时重译）
_MSG_WRAPPED = False
_LANG_MENU = ("简体中文", "日本語", "English")   # 语言按钮固定原文，不翻译
_HOOK_ORIG = None
_HOOKED = False


def _disp(s):
    return s if LANG == "zh" else tr(s)


_COMBO_LANG_CACHE = {}      # (控件路径, 语言) -> (显示列表, 反查表, 需要宽度)


def combo_apply_lang(w):
    """下拉：界面显示翻译，内部用 _COMBO_REV 反查回中文；并按最长项自适应宽度"""
    key = str(w)
    vals = _ORIG_COMBO.get(key)
    if not vals:
        return
    hit = _COMBO_LANG_CACHE.get((key, LANG))
    if hit is None:
        disp, rev = [], {}
        need = 0
        for v in vals:
            d = v if LANG == "zh" else tr_dynamic(v)
            disp.append(d)
            if d != v:
                rev[d] = v
            n = sum(2 if ord(ch) > 127 else 1 for ch in str(d))
            if n > need:
                need = n
        hit = (disp, rev, need)
        _COMBO_LANG_CACHE[(key, LANG)] = hit
    disp, rev, need = hit
    _COMBO_REV[w] = rev
    idx = w.current()
    try:
        if LANG == "zh":
            ow = _ORIG_COMBO_W.get(key)
            if ow and int(float(w.cget("width"))) != ow:
                w.configure(width=ow)
        else:
            try:
                cur = int(float(w.cget("width")))
            except Exception:
                cur = 0
            base = _ORIG_COMBO_W.setdefault(key, cur)
            cap = _COMBO_CAP.get(w)
            if cap:
                need = min(need, cap)
            tgt = max(base, need)
            if cur != tgt:
                w.configure(width=tgt)
    except Exception:
        pass
    # 值列表没变就不写回，省掉大量 Tk 调用（搜索过滤后也能被还原）
    try:
        same_vals = tuple(w.cget("values")) == tuple(disp)
    except Exception:
        same_vals = False
    if not same_vals:
        try:
            _HOOK_ORIG(w, values=disp)     # 绕过钩子：翻译后的列表不能再被当成“中文原文”
        except Exception:
            return
    if idx >= 0:
        try:
            w.current(idx)
        except Exception:
            pass


def combo_src(w, text):
    """下拉显示值 → 原始中文值"""
    return (_COMBO_REV.get(w) or {}).get(text, text)


def _looks_source(vals):
    """这组值是不是“中文原文”：（英/日译文再翻译不会再变）"""
    for v in vals:
        if isinstance(v, str) and _CJK.search(v):
            try:
                if tr_dynamic(v) != v:
                    return True
            except Exception:
                pass
    return False


def combo_disp(w, text):
    """原始中文值 → 当前显示值"""
    for d, s in (_COMBO_REV.get(w) or {}).items():
        if s == text:
            return d
    return text


def _install_text_hook():
    """挂钩 Widget.configure：动态写入的中文也能被记录/翻译"""
    global _HOOK_ORIG, _HOOKED
    if _HOOKED:
        return
    _HOOKED = True
    _HOOK_ORIG = tk.Widget.configure

    def configure(self, cnf=None, **kw):
        try:
            src = kw.get("text")
            if src is None and isinstance(cnf, dict):
                src = cnf.get("text")
            if isinstance(src, str) and src and _CJK.search(src):
                if src in _LANG_MENU:      # 语言菜单名字保持母语
                    return _HOOK_ORIG(self, cnf, **kw)
                # 已经是译文（再翻不会变）就不当原文记录，避免把日文当中文
                if LANG == "zh" or tr_dynamic(src) != src:
                    _ORIG_TEXT[str(self)] = src
                if LANG != "zh":
                    new = tr_dynamic(src)
                    if new != src:
                        if "text" in kw:
                            kw["text"] = new
                        elif isinstance(cnf, dict):
                            cnf = dict(cnf)
                            cnf["text"] = new
                        try:
                            if self.winfo_class() in ("TButton", "Button"):
                                _fit_width(self, new)
                        except Exception:
                            pass
        except Exception:
            pass
        return _HOOK_ORIG(self, cnf, **kw)

    tk.Widget.configure = configure
    tk.Widget.config = configure

    # 下拉框动态换值（特性列表等）也要能记录/翻译
    def configure2(self, cnf=None, **kw):
        try:
            vals = kw.get("values")
            if vals is None and isinstance(cnf, dict):
                vals = cnf.get("values")
            if isinstance(vals, (list, tuple)) and any(
                    isinstance(x, str) and _CJK.search(x) for x in vals):
                if LANG == "zh" or _looks_source(vals):
                    _ORIG_COMBO[str(self)] = list(vals)
                if LANG != "zh":
                    disp, rev = [], {}
                    for v in vals:
                        d = tr_dynamic(v) if isinstance(v, str) else v
                        disp.append(d)
                        if d != v:
                            rev[d] = v
                    _COMBO_REV[self] = rev
                    if "values" in kw:
                        kw["values"] = disp
                    elif isinstance(cnf, dict):
                        cnf = dict(cnf)
                        cnf["values"] = disp
        except Exception:
            pass
        return configure(self, cnf, **kw)

    tk.Widget.configure = configure2
    tk.Widget.config = configure2

    # 右键菜单：label 在创建时翻译（菜单每次弹出重建，不用管切换）
    for _name in ("add_command", "add_cascade", "add_checkbutton", "add_radiobutton"):
        _orig = getattr(tk.Menu, _name)

        def _wrap(fn=_orig):
            def inner(self, cnf={}, **kw):
                try:
                    if "label" in kw:
                        kw["label"] = tr_dynamic(kw["label"])
                    elif isinstance(cnf, dict) and "label" in cnf:
                        cnf = dict(cnf)
                        cnf["label"] = tr_dynamic(cnf["label"])
                except Exception:
                    pass
                return fn(self, cnf, **kw)
            return inner
        setattr(tk.Menu, _name, _wrap())

    # 新窗口（图鉴编辑/传说圣兽/训练家队伍…）建好后自动扫一遍文字
    _OrigToplevel = tk.Toplevel

    class _LocToplevel(_OrigToplevel):
        def __init__(self, *a, **kw):
            _OrigToplevel.__init__(self, *a, **kw)
            _OPEN_TOPS.append(self)
            try:
                self.after(1, self._post_build)
            except Exception:
                pass

        def _post_build(self):
            """建好后扫一遍文字；气泡提示这类自己算尺寸的窗口只翻译、不重排"""
            try:
                localize_widgets(record=True, win=self)
            except Exception:
                pass
            if getattr(self, "_no_fit", False):
                return
            try:
                _fit_toplevel(self)
            except Exception:
                pass

    tk.Toplevel = _LocToplevel



def load_lang_data():
    """翻译表已内置在 LANG_DATA_SRC（JSON 文本），直接用 json 解析

    中文界面也要读：窗口标题在顶层 title 段里。
    """
    global LANG_DATA
    LANG_LOAD_ERR["msg"] = None
    try:
        LANG_DATA = json.loads(LANG_DATA_SRC)
    except Exception as e:
        LANG_DATA = {}
        LANG_LOAD_ERR["msg"] = str(e)


def _lang_lookup(s):
    if not s:
        return None
    for key in ("ui", "species", "items", "moves", "abilities", "natures", "areas"):
        m = LANG_DATA.get(key) or {}
        ent = m.get(s)
        if ent:
            v = ent.get(LANG)
            if v:
                return v
    return None


_SPLIT_RE = re.compile(r"(\s+-\s+|[·・：:（）()／/&，,、【】]|Lv\.?\s*)")


def tr(s):
    """静态文本翻译：先整句，再按分隔符逐段"""
    if LANG == "zh" or not isinstance(s, str) or not s:
        return s
    cached = _TR_CACHE.get(s)
    if cached is not None:
        return cached
    hit = _lang_lookup(s)
    if hit:
        _TR_CACHE[s] = hit
        return hit
    if "{" in s:          # 模板句交给 tr_dynamic
        _TR_CACHE[s] = s
        return s
    parts = _SPLIT_RE.split(s)
    out = []
    all_hit = True
    for p in parts:
        if not p or not _CJK.search(p):
            out.append(p)
            continue
        t = _lang_lookup(p.strip())
        if t:
            out.append(t)
        else:
            all_hit = False
            break
    res = "".join(out) if all_hit else s
    _TR_CACHE[s] = res
    return res


def tr_status(s):
    """状态栏专用翻译：模板照常翻，占位符里的中文数据也一起翻

    例：「全国图鉴 已开启（3 处，0.8ms）」→ 日文模板 + 「全国図鑑」，
    这样切语言后整条消息不会夹着中文。
    """
    if LANG == "zh" or not isinstance(s, str) or not s:
        return s
    hit = _lang_lookup(s)
    if hit:
        return hit
    for rx, tgt in _LANG_TEMPLATES:
        m = rx.match(s)
        if not m:
            continue
        out = tgt
        for g in m.groups():
            gg = tr(g) if (g and _CJK.search(g)) else g
            out = re.sub(r"\{[^}]*\}", lambda _m, gg=gg: gg, out, count=1)
        return out
    return tr_dynamic(s)


def build_lang_templates():
    """把带 {xxx} 的句子编成正则，运行时消息才能按模板翻译"""
    if LANG == "zh":
        return
    items = []
    for zh, ent in (LANG_DATA.get("ui") or {}).items():
        tgt = ent.get(LANG)
        if not tgt or "{" not in zh:
            continue
        # 字面量越长 = 模板越具体，排在前面，避免被宽泛模板抢走
        lit_len = len(re.sub(r"\{[^}]*\}", "", zh))
        items.append((lit_len, zh, tgt))
    items.sort(key=lambda x: -x[0])
    for _n, zh, tgt in items:
        pat = re.escape(zh)
        pat = re.sub(r"\\\{[^}]*\\\}", "(.+?)", pat)
        try:
            _LANG_TEMPLATES.append((re.compile("^" + pat + "$"), tgt))
        except Exception:
            pass


def tr_dynamic(s):
    """运行时消息：精确命中 → 模板匹配 → 片段拼接 → 原样"""
    if LANG == "zh" or not isinstance(s, str) or not s:
        return s
    hit = _lang_lookup(s)
    if hit:
        return hit
    for rx, tgt in _LANG_TEMPLATES:
        m = rx.match(s)
        if not m:
            continue
        out = tgt
        for g in m.groups():
            out = re.sub(r"\{[^}]*\}", lambda _m, g=g: g, out, count=1)
        return out
    comp = _compose(s)
    return comp if comp else s


_PUNCT = {"（": "(", "）": ")", "，": ", ", "：": ": ", "！": "!",
          "？": "?", "。": ". ", "、": ", "}


def _piece(core):
    e = _lang_lookup(core)
    if e:
        return e
    seg = (LANG_DATA.get("seg") or {}).get(core)
    if seg:
        return seg.get(LANG)
    return None


def _compose(s):
    """把长消息按 {占位符} 切片，逐段用短语表拼出翻译"""
    if not LANG_DATA.get("seg"):
        return None
    parts = re.split(r"(\{[^}]*\})", s)
    out = []
    for p in parts:
        if not p:
            continue
        if p.startswith("{") and p.endswith("}"):
            out.append(p)
            continue
        lead_ws = p[:len(p) - len(p.lstrip())]
        trail_ws = p[len(p.rstrip()):]
        core = p.strip()
        if not core or not _CJK.search(core):
            out.append(p)
            continue
        lead = re.match(r"^[（），：！？、。]+", core)
        trail = re.search(r"[（），：！？、。]+$", core)
        lstr = lead.group(0) if lead else ""
        tstr = trail.group(0) if trail else ""
        mid = core[len(lstr):len(core) - (len(tstr) if tstr else 0)]
        t = _piece(mid) if mid else ""
        if t is None:
            return None
        conv = lambda ss: "".join(_PUNCT.get(ch, ch) for ch in ss)
        out.append(lead_ws + conv(lstr) + t + conv(tstr) + trail_ws)
    return "".join(out)


def _fit_width(w, text):
    """英文/日文变长后，按字符数把固定宽度的控件改宽，避免裁字"""
    try:
        cur = int(float(w.cget("width")))
    except Exception:
        return
    need = sum(2 if ord(ch) > 127 else 1 for ch in str(text))
    if need > cur:
        try:
            w.configure(width=need)
        except Exception:
            pass


def localize_widgets(record=False, win=None):
    """把界面文字换成当前语言；record=True 时顺便记住中文原文，供运行时切换"""
    base = win if win is not None else root
    def walk(w):
        try:
            cls = w.winfo_class()
            if cls in ("Label", "Button", "Checkbutton", "Radiobutton",
                       "TLabel", "TButton", "TCheckbutton", "TRadiobutton"):
                raw = w.cget("text")
                if raw:
                    # 先记原始宽度：必须在“按语言加宽”之前记，否则记到的是加宽后的值
                    if record:
                        try:
                            _ORIG_WIDTH[str(w)] = int(float(w.cget("width")))
                        except Exception:
                            pass
                    if (record and str(w) not in _ORIG_TEXT
                            and _CJK.search(raw) and not _KANA.search(raw)
                            and raw not in _LANG_MENU):
                        _ORIG_TEXT[str(w)] = raw
                    if LANG != "zh" and raw not in _LANG_MENU:
                        new = tr(raw)
                        if new != raw:
                            _HOOK_ORIG(w, text=new)
                            if cls in ("TButton", "Button"):
                                _fit_width(w, new)
            elif cls == "TCombobox":
                vals = list(w.cget("values"))
                if record and vals and str(w) not in _ORIG_COMBO:
                    if LANG == "zh" or _looks_source(vals):
                        _ORIG_COMBO[str(w)] = vals
                if LANG != "zh":
                    combo_apply_lang(w)
            elif cls == "Menu":
                for i in range(w.index("end") + 1):
                    try:
                        lbl = w.entrycget(i, "label")
                    except Exception:
                        continue
                    if record and _CJK.search(lbl):
                        _ORIG_MENU[(str(w), i)] = lbl
                    if LANG != "zh":
                        new = tr(lbl)
                        if new != lbl:
                            w.entryconfig(i, label=new)
        except Exception:
            pass
        for c in w.winfo_children():
            walk(c)

    walk(base)

    for tip in list(_TOOLTIPS):
        try:
            # src 只记一次（Tooltip 建的时候就记了中文原文），
            # 否则切到英文后再扫描会把中文原文覆盖成译文，切回中文就回不去了
            if record and not getattr(tip, "src", None):
                tip.src = tip.text
            if LANG != "zh":
                tip.text = tr(tip.src)
        except Exception:
            pass


def _wrap_messages():
    """状态栏/弹窗统一过翻译（运行时切换语言也能跟着变）"""
    global _MSG_WRAPPED
    if _MSG_WRAPPED:
        return
    _MSG_WRAPPED = True
    try:
        orig = lbl_status.config

        def _status_cfg(**kw):
            if "text" in kw:
                _STATUS_SRC["text"] = kw["text"]      # 记下中文原文
                kw["text"] = tr_status(kw["text"])
            return orig(**kw)

        lbl_status.config = _status_cfg
    except Exception:
        pass

    for _name in ("ui_info", "ui_warn", "ui_error"):
        fn = globals().get(_name)
        if fn is None:
            continue

        def _wrap(fn=fn):
            def inner(title, text, *a, **kw):
                return fn(tr_dynamic(title), tr_dynamic(text), *a, **kw)
            return inner
        globals()[_name] = _wrap()

    ask = globals().get("ui_ask")
    if ask is not None:
        def _ask_inner(title, text, *a, **kw):
            return ask(tr_dynamic(title), tr_dynamic(text), *a, **kw)
        globals()["ui_ask"] = _ask_inner


def _fit_toplevel(t):
    """弹窗按当前语言的内容重新定尺寸（换语言后文字变长不会裁切）"""
    try:
        raw = _ORIG_TITLES.get(str(t)) or t.title()
        _ORIG_TITLES[str(t)] = raw
        t.title(raw if LANG == "zh" else tr_dynamic(raw))
    except Exception:
        pass
    try:
        t.update_idletasks()
        w = max(320, t.winfo_reqwidth())
        fw = getattr(t, "_fixed_w", 0)
        if isinstance(fw, dict):
            fw = fw.get(LANG, fw.get("_default", 0))
        if fw:
            w = fw if getattr(t, "_fit_exact", False) else max(w, fw)
        h = max(200, t.winfo_reqheight())
        sw, sh = t.winfo_screenwidth(), t.winfo_screenheight()
        t.geometry(f"{min(w, sw - 40)}x{min(h, sh - 80)}")
    except Exception:
        pass


def _tune_editor():
    """精灵编辑：按语言给几个长下拉设置合适的固定宽度"""
    try:
        w = (globals().get("EDIT") or {}).get("widgets") or {}
        if not w:
            return
        if LANG == "zh":
            w["exp"].config(width=16)
            w["item"].config(width=14)
            w["metloc"].config(width=14)
            w["ball"].config(width=7)
            w["game"].config(width=5)
            w["nature"].config(width=5)
        elif LANG == "ja":
            w["exp"].config(width=12)
            w["item"].config(width=20)
            w["metloc"].config(width=22)
            w["ball"].config(width=16)
            w["game"].config(width=16)
            w["nature"].config(width=10)
        else:
            w["exp"].config(width=12)
            w["item"].config(width=20)
            w["metloc"].config(width=22)
            w["ball"].config(width=12)
            w["game"].config(width=9)
            w["nature"].config(width=9)
    except Exception:
        pass


def _tune_bag():
    """背包：语言不同时给行宽和窗口最小宽度留够位置"""
    w = 348 if LANG == "zh" else 430
    try:
        # 中文跟旧版一致，道具（背包）窗口按 550 宽显示；英/日才放宽到 700
        TAB_MIN_WIDTH["bag"] = {"zh": 550, "ja": 640}.get(LANG, 700)
    except Exception:
        pass
    try:
        # 遭遇页：日文文案长，单独给 600；其他语言保持 470
        TAB_MIN_WIDTH["enc"] = 610 if LANG == "ja" else 470
        TAB_MIN_WIDTH["event"] = 700 if LANG == "ja" else 600
    except Exception:
        pass
    try:
        for views in (globals().get("BAG_STATE") or {}).get("views", {}).values():
            for rd in views["rows"]:
                rd["widgets"][1].config(width=w)
    except Exception:
        pass


def _tune_player():
    """玩家信息：按当前语言最长的标签定标签列宽，数值列自然对齐、不会被盖住"""
    boxes = globals().get("PLAYER_IDENT_BOXES") or []
    if not boxes:
        return
    try:
        need = 0
        for b in boxes:
            try:
                lbl = b.winfo_children()[0]
                need = max(need, FONT_UI.measure(lbl.cget("text")))
            except Exception:
                pass
        w = max(62, need + 12)
        for b in boxes:
            try:
                b.configure(width=w)
            except Exception:
                pass
    except Exception:
        pass


def _tune_ecard():
    """E+卡复刻页：按实际文字宽度给按钮定宽，英文/日文不裁字"""
    btns = globals().get("ECARD_BUTTONS") or {}
    if not btns:
        return
    try:
        unit = FONT_UI.measure("0") or 7
        for b in btns.values():
            if LANG == "zh":
                w = _ORIG_WIDTH.get(str(b)) or 9
            else:
                px = FONT_UI.measure(str(b.cget("text")))
                w = int(px / unit) + 3
            b.configure(width=w)
    except Exception:
        pass


def _tune_layout():
    """按当前语言统一调整各处控件宽度"""
    _tune_editor()
    _tune_bag()
    _tune_player()
    _tune_ecard()
    _tune_party()


def apply_window_title():
    """窗口标题：优先用内置翻译表（LANG_DATA_SRC）顶层的 title 段

    "title": {"zh": "...", "ja": "...", "en": "..."}
    没有 title 段时退回 TITLE_DEFAULT（非中文再按 ui 里的同名条目翻译）。
    """
    global _TITLE_SRC
    try:
        ent = LANG_DATA.get("title") if isinstance(LANG_DATA, dict) else None
        if isinstance(ent, dict):
            val = ent.get(LANG) or ent.get("zh")
            if val:
                _TITLE_SRC = str(val)
                root.title(_TITLE_SRC)
                return
        _TITLE_SRC = TITLE_DEFAULT
        root.title(_TITLE_SRC if LANG == "zh" else tr(_TITLE_SRC))
    except Exception:
        pass


def apply_language():
    """程序 build 完之后调一次：记住中文原文，若当前非中文则直接翻译"""
    global _TITLE_SRC
    _wrap_messages()
    if not LANG_DATA:
        load_lang_data()
    if LANG != "zh" and not _LANG_TEMPLATES:
        build_lang_templates()
    localize_widgets(record=True)
    _tune_layout()
    apply_window_title()
    try:
        if LANG_LOAD_ERR.get("msg"):
            lbl_status.config(text="内置翻译表读取失败：%s" % LANG_LOAD_ERR["msg"],
                              fg="red")
    except Exception:
        pass


def switch_language_live(code):
    """运行中切语言：不重启，直接把所有控件文字重算一遍"""
    global LANG
    if code == LANG:
        return
    LANG = code
    data = load_config()
    data["lang"] = code
    save_config(data)

    _TR_CACHE.clear()
    _LANG_TEMPLATES.clear()
    if code != "zh":
        load_lang_data()
        build_lang_templates()

    for key, src in list(_ORIG_TEXT.items()):
        if src in _LANG_MENU:
            continue
        try:
            w = root.nametowidget(key)
        except Exception:
            continue
        try:
            new = src if code == "zh" else tr_dynamic(src)
            try:
                same_text = str(w.cget("text")) == new
            except Exception:
                same_text = False
            if not same_text:
                _HOOK_ORIG(w, text=new)
            ow = _ORIG_WIDTH.get(key)
            if ow:
                try:
                    if int(float(w.cget("width"))) != ow:
                        w.configure(width=ow)
                except Exception:
                    pass
            if code != "zh":
                try:
                    if w.winfo_class() in ("TButton", "Button"):
                        _fit_width(w, new)
                except Exception:
                    pass
        except Exception:
            pass

    for key in list(_ORIG_COMBO):
        try:
            w = root.nametowidget(key)
            combo_apply_lang(w)
        except Exception:
            pass

    _tune_layout()

    try:
        teleport_paint()          # 「当前地区：xxx」按新语言重画（地名要翻译）
    except Exception:
        pass

    for t in list(_OPEN_TOPS):
        try:
            if not t.winfo_exists():
                _OPEN_TOPS.remove(t)
                continue
            localize_widgets(record=True, win=t)
            if not getattr(t, "_no_fit", False):
                _fit_toplevel(t)
        except Exception:
            pass

    for _f in list(_DEX_RETRANS):
        try:
            _f()
        except Exception:
            pass

    try:
        if globals().get("_BOX_LOG", {}).get("hint_only"):
            box_log_write([("dim", BOX_LOG_HINT)])
    except Exception:
        pass

    for (key, idx), src in list(_ORIG_MENU.items()):
        try:
            w = root.nametowidget(key)
            w.entryconfig(idx, label=(src if code == "zh" else tr(src)))
        except Exception:
            pass

    for tip in list(_TOOLTIPS):
        try:
            tip.text = getattr(tip, "src", tip.text) if code == "zh" else tr(getattr(tip, "src", tip.text))
        except Exception:
            pass

    try:
        apply_window_title()
    except Exception:
        pass

    try:
        if _STATUS_SRC["text"]:          # 状态栏内容也跟着换语言
            lbl_status.config(text=_STATUS_SRC["text"])
    except Exception:
        pass

    try:
        fit_window()
    except Exception:
        pass


def set_language(code):
    """菜单点语言：当场切换"""
    try:
        switch_language_live(code)
    except Exception as e:
        ui_error("语言切换", str(e))





# 先挂上文字钩子（要在建界面之前）
_install_text_hook()

# 提前加载翻译：界面 build 过程中直接调用 tr()/tr_dynamic() 的地方（如日志）也能用
if LANG != "zh":
    load_lang_data()
    build_lang_templates()

# ==========================================================================
# 模拟器直连（GDB Stub）—— 第二种连接方式
# eden / yuzu 系模拟器自带 GDB Stub：不需要 sys-botbase，也不需要 emuhost。
# 做法：把 sys-botbase 的文本命令翻译成 GDB 包，上层功能代码一行都不用改。
# ==========================================================================
GDB_HOST = "127.0.0.1"
GDB_PORT = 6543
GDB_READY_TIMEOUT = 180.0
EMU = {"on": False, "gdb": None, "ver_stop": None}
# 「连接模拟器」正在等模拟器时这里放一个 Event：点「断开」= 取消等待
EMU_WAIT = {"cancel": None, "gdb": None}

HEX_ONLY = re.compile(r"^[0-9a-fA-F]+$")


class GdbError(Exception):
    pass


class _EmuCancelled(Exception):
    """用户点「断开」取消了「等待模拟器连接」"""
    pass


# ---- 模拟器直读：fastmem 内存镜像 + ReadProcessMemory（逻辑同 NxCheats） ----
EMU_PROC_NAMES = ("eden.exe", "yuzu.exe", "lichii.exe", "eglantine.exe",
                  "ryujinx.exe", "sudachi.exe", "suyu.exe")
_k32 = None
try:
    import ctypes
    from ctypes import wintypes as _wt
    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class _PROCESSENTRY32W(ctypes.Structure):
        _fields_ = (("dwSize", _wt.DWORD), ("cntUsage", _wt.DWORD),
                    ("th32ProcessID", _wt.DWORD),
                    ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
                    ("th32ModuleID", _wt.DWORD), ("cntThreads", _wt.DWORD),
                    ("th32ParentProcessID", _wt.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", _wt.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260))

    _k32.ReadProcessMemory.argtypes = (_wt.HANDLE, ctypes.c_void_p,
                                       ctypes.c_void_p, ctypes.c_size_t,
                                       ctypes.POINTER(ctypes.c_size_t))
    _k32.ReadProcessMemory.restype = _wt.BOOL
    _k32.WriteProcessMemory.argtypes = (_wt.HANDLE, ctypes.c_void_p,
                                        ctypes.c_void_p, ctypes.c_size_t,
                                        ctypes.POINTER(ctypes.c_size_t))
    _k32.WriteProcessMemory.restype = _wt.BOOL
    _k32.OpenProcess.argtypes = (_wt.DWORD, _wt.BOOL, _wt.DWORD)
    _k32.OpenProcess.restype = _wt.HANDLE
    _k32.CloseHandle.argtypes = (_wt.HANDLE,)
    _k32.CloseHandle.restype = _wt.BOOL
    _k32.CreateToolhelp32Snapshot.argtypes = (_wt.DWORD, _wt.DWORD)
    _k32.CreateToolhelp32Snapshot.restype = _wt.HANDLE
    _k32.Process32FirstW.argtypes = (_wt.HANDLE, ctypes.POINTER(_PROCESSENTRY32W))
    _k32.Process32FirstW.restype = _wt.BOOL
    _k32.Process32NextW.argtypes = (_wt.HANDLE, ctypes.POINTER(_PROCESSENTRY32W))
    _k32.Process32NextW.restype = _wt.BOOL
except Exception:
    _k32 = None


def _emu_find_process(*names):
    """按 exe 名找模拟器进程（任务管理器里那个名字），返回 (pid, exe) 或 (0, "")。"""
    if _k32 is None:
        return 0, ""
    TH32CS_SNAPPROCESS = 0x2
    try:
        snap = _k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    except Exception:
        return 0, ""
    if not snap or snap == _wt.HANDLE(-1).value:
        return 0, ""
    entry = _PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
    want = [n.lower() for n in names]
    found = (0, "")
    try:
        ok = _k32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            exe = entry.szExeFile
            low = exe.lower()
            if low in want or (not found[0] and any(low.startswith(w.split(".")[0])
                                                    for w in want)):
                found = (entry.th32ProcessID, exe)
                if low in want:
                    break
            ok = _k32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        try:
            _k32.CloseHandle(snap)
        except Exception:
            pass
    return found


def _bid_from_note(tail):
    """只读段末尾的 GNU build-id note：04 00 00 00 | 14 00 00 00 | 03 00 00 00 | 'GNU\\0' | 20 字节"""
    i = tail.rfind(b"GNU\x00")
    if i < 4:
        return ""
    namesz = int.from_bytes(tail[i - 12:i - 8], "little")
    descsz = int.from_bytes(tail[i - 8:i - 4], "little")
    desc = tail[i + 4:i + 4 + min(descsz, 0x20)]
    if namesz == 4 and desc and any(desc[:8]):
        return desc[:8].hex().lower()
    return ""


# eden 的 mappings 行：00008046F000 - 000080471FFF  r-x  Code ...（没有 0x 前缀）
RANGE_RE = re.compile(r"(?:0x)?([0-9A-Fa-f]+)\s*-\s*(?:0x)?([0-9A-Fa-f]+)\s+(\S+)(.*)")


class EmuGdb:
    """eden / yuzu 系模拟器 GDB Stub 客户端（按 NxCheats 的稳定流程）

    1) 连接时目标通常停在 stub 初始挂起处：先只查 info / mappings，等 main 出现，
       期间绝不提前放行；
    2) 找 main 后只发一次 c，后台线程监听停止包（T/S），游戏意外停住自动续跑；
    3) monitor "get fastmem" + ReadProcessMemory 直读模拟器宿主内存，失败退回 GDB 包；
    4) eden 的 Heap 是逻辑地址，真正可读的窗口在 alias（mappings 里没有），读写自动换算。
    """

    PACKET = 0x4000                  # qSupported 报的 PacketSize=4000（16 KB）
    CHAIN_HEAD = 0x41F8688           # FRLG：u64[main+head] → 结构体
    ROM_MID = 0x4AD0                 # u64[P+mid] → ROM 代码区
    CODE_OFF = 0xAC                  # ROM 区 + AC → 4 字节游戏代号
    GAME_CODES = (b"BPRJ", b"BPGJ", b"BPRE", b"BPGE", b"BPEE")

    def __init__(self, host=GDB_HOST, port=GDB_PORT, timeout=8.0):
        self.host, self.port = host, port
        self.timeout = timeout
        self.lock = threading.RLock()
        self.sock = None
        self.buf = b""
        self.console = []
        self.maps = []                 # [(start, end, perm, name)]，右开区间
        self.main = None
        self.heap_addr = 0
        self.heap_end = 0
        self.alias_addr = 0
        self.alias_end = 0
        self._heap_direct_cache = None
        self.tid = "-"
        self.bid = ""
        self.ready = False
        self.running = True
        self._resumed = False
        self._alive = True
        self._watch_stop = threading.Event()
        self._watch_thread = None
        self.auto_resume_count = 0
        self._code = []
        self.host_base = 0
        self.guest_size = 1 << 39
        self.hproc = None
        self.pid_host = 0
        self.proc_name = ""
        self.mirror_note = ""
        self.diag = []

    # ---------- 连接 / 关闭 ----------
    def connect(self):
        try:
            self.sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        except OSError as e:
            raise GdbError(
                "连不上模拟器 %s:%d（%s）\n\n"
                "1. 确认模拟器已经在运行游戏；\n"
                "2. 确认设置里勾上了 Enable GDB Stub；\n"
                "3. 如果模拟器开着、端口却拒绝连接，说明它的 GDB stub 已经退出，"
                "去设置里把 GDB Stub 关掉再勾上。" % (self.host, self.port, e))
        self.sock.settimeout(self.timeout)
        self.buf = b""
        self.console = []
        self._alive = True
        try:
            self.command("?", timeout=3)
        except GdbError:
            pass
        return self

    def close(self):
        """关连接：先停监听、收掉直读句柄；目标还停着先放行，再 detach。"""
        self._watch_stop.set()
        t = self._watch_thread
        if t is not None and t.is_alive() and t is not threading.current_thread():
            t.join(1.0)
        self._watch_thread = None
        if self.hproc:
            try:
                _k32.CloseHandle(self.hproc)
            except Exception:
                pass
            self.hproc = None
        try:
            if self.sock:
                if not self._resumed:
                    self._continue()
                try:
                    self.command("D", timeout=1.0)
                except Exception:
                    pass
                self.sock.close()
        except Exception:
            pass
        self.sock = None

    # ---------- RSP ----------
    def _send(self, payload):
        data = payload.encode()
        self.sock.sendall(b"$" + data + b"#" + b"%02x" % (sum(data) & 0xFF))

    def _fill(self):
        chunk = self.sock.recv(65536)
        if not chunk:
            self._alive = False
            raise GdbError("模拟器关闭了 GDB 连接")
        self.buf += chunk

    def _read_packet(self):
        while True:
            while self.buf[:1] in (b"+", b"-"):
                if self.buf[:1] == b"-":
                    raise GdbError("GDB 收到 NAK")
                self.buf = self.buf[1:]
            if b"$" not in self.buf:
                self._fill()
                continue
            start = self.buf.index(b"$")
            end = self.buf.find(b"#", start)
            if end < 0 or len(self.buf) < end + 3:
                self._fill()
                continue
            payload = self.buf[start + 1:end]
            self.buf = self.buf[end + 3:]
            try:
                self.sock.sendall(b"+")
            except OSError:
                pass
            text = payload.decode("ascii", "replace")
            # 标准控制台输出包 = O + hex（"OK" 不是 O 包）
            if (len(text) > 2 and text[0] == "O"
                    and (len(text) - 1) % 2 == 0 and HEX_ONLY.match(text[1:])):
                try:
                    self.console.append(bytes.fromhex(text[1:]).decode("utf-8", "replace"))
                except ValueError:
                    pass
                continue
            return text

    def command(self, payload, timeout=None):
        with self.lock:
            if not self.sock:
                raise GdbError("GDB 尚未连接")
            old = self.sock.gettimeout()
            try:
                if timeout is not None:
                    self.sock.settimeout(timeout)
                self._send(payload)
                return self._read_packet()
            except GdbError:
                raise
            except OSError as e:
                self._alive = False
                raise GdbError("%s 失败：%s" % (payload.split(",")[0], e))
            finally:
                try:
                    self.sock.settimeout(old)
                except OSError:
                    pass

    def monitor(self, text, timeout=8):
        """qRcmd：eden 回的是十六进制编码的文本，统一解码。"""
        self.console = []
        try:
            r = self.command("qRcmd," + text.encode().hex(), timeout=timeout)
        except GdbError:
            return ""
        if self.console:
            return "".join(self.console)
        if r and len(r) % 2 == 0 and HEX_ONLY.match(r):
            try:
                return bytes.fromhex(r).decode("utf-8", "replace")
            except ValueError:
                pass
        return r if r not in ("OK", "") else ""

    # ---------- 停止包监听（自动续跑） ----------
    def _poll_packets(self, timeout=0.2):
        """非阻塞收包：只解析已经到达的完整包，超时返回空列表。"""
        with self.lock:
            if not self.sock or not self._alive:
                return []
            out = []
            old = self.sock.gettimeout()
            try:
                self.sock.settimeout(timeout)
                try:
                    chunk = self.sock.recv(65536)
                except socket.timeout:
                    return []
                except OSError:
                    self._alive = False
                    return []
                if not chunk:
                    self._alive = False
                    return []
                self.buf += chunk
                while True:
                    while self.buf[:1] in (b"+", b"-"):
                        self.buf = self.buf[1:]
                    if not self.buf.startswith(b"$"):
                        idx = self.buf.find(b"$")
                        if idx < 0:
                            self.buf = b""
                            break
                        self.buf = self.buf[idx:]
                    end = self.buf.find(b"#", 1)
                    if end < 0 or len(self.buf) < end + 3:
                        break
                    payload = self.buf[1:end].decode("ascii", "replace")
                    self.buf = self.buf[end + 3:]
                    try:
                        self.sock.sendall(b"+")
                    except OSError:
                        pass
                    out.append(payload)
            finally:
                try:
                    self.sock.settimeout(old)
                except OSError:
                    pass
            return out

    def _start_stop_watcher(self):
        if self._watch_thread is not None and self._watch_thread.is_alive():
            return
        self._watch_stop.clear()
        self._watch_thread = threading.Thread(target=self._stop_watch_loop, daemon=True)
        self._watch_thread.start()

    def _stop_watch_loop(self):
        """放行后监听 GDB 停止包：游戏意外停住（如未映射访问）时自动再 c。"""
        while not self._watch_stop.is_set() and self._alive:
            try:
                packets = self._poll_packets(0.2)
            except Exception:
                break
            for pkt in packets:
                if not pkt:
                    continue
                if pkt[0] in "WX":              # 游戏进程结束
                    self._alive = False
                    return
                if pkt[0] not in "TS":
                    continue
                self.auto_resume_count += 1
                self.diag.append("自动继续运行 #%d（%s）"
                                 % (self.auto_resume_count, pkt[:40]))
                with self.lock:
                    try:
                        self._send("c")
                        self._resumed = True
                    except OSError:
                        self._alive = False
                        return
            if not self._watch_stop.is_set():
                self._watch_stop.wait(0.05)

    def _continue(self):
        """放行：运行中不会有回包，所以只发不等（顺手把 ack 吃掉）。"""
        with self.lock:
            try:
                self._send("c")
                try:
                    self.sock.settimeout(0.15)
                    try:
                        self.sock.recv(64)
                    except OSError:
                        pass
                finally:
                    self.sock.settimeout(self.timeout)
            except OSError:
                pass
        self.running = True
        self._resumed = True

    def _ensure_running(self):
        if getattr(self, "running", True) is False:
            return
        self._continue()

    # ---------- 地址换算（eden 的逻辑 Heap ↔ alias 窗口） ----------
    def _heap_direct(self):
        """Heap 区间在 mappings 里直接映射了吗？（Lichii 直接映射，eden 要换算到 alias）"""
        if self._heap_direct_cache is not None:
            return self._heap_direct_cache
        h0, h1 = self.heap_addr or 0, self.heap_end or 0
        if not (h0 and h1 > h0) or not self.maps:
            return False
        ok = False
        for a, b, perm, _name in self.maps:
            if perm != "Free" and "r" in perm.lower() and a < h1 and b > h0:
                ok = True
                break
        self._heap_direct_cache = ok
        return ok

    def _mirror_addr(self, addr):
        """堆地址的另一块映射窗口（Heap ↔ alias）；不在 Heap 区间就原样返回。"""
        if self._heap_direct():
            return addr
        h0, h1 = self.heap_addr or 0, self.heap_end or 0
        a0 = self.alias_addr or 0
        if h0 and h1 > h0 and h0 <= addr < h1:
            if a0:
                return addr - (h0 - a0)
            return addr - 0x100000000
        return addr

    # ---------- 直读镜像（fastmem + ReadProcessMemory） ----------
    def _open_mirror(self):
        """monitor get fastmem 拿宿主内存镜像，用 ReadProcessMemory 直读模拟器内存。"""
        self.host_base = 0
        self.guest_size = 1 << 39
        self.hproc = None
        self.pid_host = 0
        self.proc_name = ""
        self.mirror_note = ""
        if _k32 is None:
            self.mirror_note = "当前系统不支持直读镜像（无 kernel32）"
            return
        text = self.monitor("get fastmem") or self.monitor("fastmem")
        m = re.search(r"(?:0x)?([0-9A-Fa-f]{6,})\s*-\s*(?:0x)?([0-9A-Fa-f]{6,})", text)
        if not m:
            self.mirror_note = ("模拟器不支持 fastmem（拿不到内存镜像地址）：%s"
                                % ((text or "").strip()[:160] or "没有回包"))
            return
        self.host_base = int(m.group(1), 16)
        self.guest_size = max(1, int(m.group(2), 16) - self.host_base)
        pid, exe = _emu_find_process(*EMU_PROC_NAMES)
        if not pid:
            self.mirror_note = ("找不到模拟器进程（%s）——直读需要打开模拟器的进程"
                                % " / ".join(EMU_PROC_NAMES[:3]))
            return
        h = _k32.OpenProcess(0x0400 | 0x0010 | 0x0020 | 0x0008, False, pid)
        if not h:
            self.mirror_note = ("OpenProcess(%s, pid=%d) 失败：%d"
                                % (exe, pid, ctypes.get_last_error()))
            return
        self.hproc, self.pid_host, self.proc_name = h, pid, exe
        self.mirror_note = "直读镜像 0x%X（%s pid %d）" % (self.host_base, exe, pid)

    def _in_code(self, addr, size):
        for a, b in self._code:
            if addr < b and a < addr + size:
                return True
        return False

    def _rpm_at(self, addr, n):
        """从镜像的 guest 地址 addr 读 n 字节；读不到返回 None。"""
        if not self.hproc or n <= 0 or addr < 0 or addr + n > self.guest_size:
            return None
        tls = getattr(self, "_tls", None)
        if tls is None:
            tls = self._tls = threading.local()
        buf = getattr(tls, "buf", None)
        if buf is None or len(buf) < n:
            buf = ctypes.create_string_buffer(max(n, 0x10000))
            tls.buf = buf
        got = ctypes.c_size_t()
        ok = _k32.ReadProcessMemory(self.hproc, ctypes.c_void_p(self.host_base + addr),
                                    buf, n, ctypes.byref(got))
        if not ok or got.value != n:
            return None
        return ctypes.string_at(ctypes.addressof(buf), n)

    def _rpm(self, addr, n):
        """ReadProcessMemory 读镜像：先直接地址，读不到再试 alias；失败退回 GDB。"""
        if not self.hproc or n <= 0:
            return None
        data = self._rpm_at(addr, n)
        if data is not None:
            return data
        alt = self._mirror_addr(addr)
        if alt != addr:
            return self._rpm_at(alt, n)
        return None

    # ---------- 内存（有直读镜像走 RPM，失败再退回 GDB 包） ----------
    def _read_at(self, addr, size, chunk=0x1000):
        out = bytearray()
        while len(out) < size:
            n = min(chunk, size - len(out))
            r = self.command("m%x,%x" % (addr + len(out), n))
            # 以 E 开头的也可能是正常数据（如 E5 0F 0F → 'E50F0F'），
            # 真正的错误包 'E01' 是奇数长度；数据一定是偶数长度纯 hex。
            if not r or not HEX_ONLY.match(r) or len(r) % 2:
                raise GdbError("读内存失败 @0x%X：%r" % (addr + len(out), r[:24]))
            try:
                out += bytes.fromhex(r)
            except ValueError:
                raise GdbError("读 0x%X 失败：回包不是十六进制" % (addr + len(out)))
        return bytes(out)

    def _gdb_read(self, addr, size):
        """先按给的地址读；失败且是逻辑堆地址时，再换 alias 试一次。"""
        try:
            return self._read_at(addr, size)
        except GdbError:
            alt = self._mirror_addr(addr)
            if alt == addr:
                raise
            return self._read_at(alt, size)

    def read_mem(self, addr, size, chunk=None):
        data = self._rpm(addr, size)
        if data is not None:
            return data
        return self._gdb_read(addr, size)

    def _write_at(self, addr, data, chunk=0x400):
        data = bytes(data)
        done = 0
        while done < len(data):
            part = data[done:done + chunk]
            r = self.command("M%x,%x:%s" % (addr + done, len(part), part.hex().upper()))
            if r != "OK":
                raise GdbError("写内存失败 @0x%X：%r" % (addr + done, r[:40]))
            done += len(part)

    def _gdb_write(self, addr, data):
        try:
            self._write_at(addr, data)
        except GdbError:
            alt = self._mirror_addr(addr)
            if alt == addr:
                raise
            self._write_at(alt, data)

    def write_mem(self, addr, data, chunk=None):
        data = bytes(data)
        # 代码段不直写（W^X），走 GDB 包
        if self.hproc and not self._in_code(addr, len(data)):
            xs = [addr]
            alt = self._mirror_addr(addr)
            if alt != addr:
                xs.append(alt)
            for x in xs:
                if 0 <= x and x + len(data) <= self.guest_size:
                    buf = ctypes.create_string_buffer(data, len(data))
                    wrote = ctypes.c_size_t()
                    ok = _k32.WriteProcessMemory(self.hproc,
                                                 ctypes.c_void_p(self.host_base + x),
                                                 buf, len(data), ctypes.byref(wrote))
                    if ok and wrote.value == len(data):
                        return True
        self._gdb_write(addr, data)
        return True

    # ---------- 映射 / 信息 ----------
    def mappings(self):
        text = self.monitor("mappings") or ""
        self.maps = []
        for line in text.splitlines():
            m = RANGE_RE.search(line)
            if m:
                # eden 给的是闭区间，存成右开区间
                name = m.group(4).strip().split()[0] if m.group(4).strip() else "-"
                self.maps.append((int(m.group(1), 16), int(m.group(2), 16) + 1,
                                  m.group(3), name))
        self._heap_direct_cache = None
        return self.maps

    def info(self):
        return self.monitor("info") or ""

    def _read_info(self):
        """刷新 tid / heap / alias（来自 info 的 Layout）。"""
        text = self.info()
        m = re.search(r"Program Id:\s*(?:0x)?([0-9A-Fa-f]+)", text)
        if m:
            self.tid = m.group(1).lower()
        m = re.search(r"Alias:\s*(?:0x)?([0-9A-Fa-f]+)\s*-\s*(?:0x)?([0-9A-Fa-f]+)", text)
        if m:
            self.alias_addr = int(m.group(1), 16)
            self.alias_end = int(m.group(2), 16) + 1
        m = re.search(r"Heap:\s*(?:0x)?([0-9A-Fa-f]+)\s*-\s*(?:0x)?([0-9A-Fa-f]+)", text)
        if m:
            self.heap_addr = int(m.group(1), 16)
            self.heap_end = int(m.group(2), 16)
        elif not self.heap_addr:
            m = re.search(r"Heap:\s*(?:0x)?([0-9A-Fa-f]+)", text)
            if m:
                self.heap_addr = int(m.group(1), 16)
        self._heap_direct_cache = None
        return text

    def program_id(self):
        if self.tid and self.tid != "-":
            return self.tid
        try:
            m = re.search(r"Program Id:\s*(?:0x)?([0-9A-Fa-f]+)", self.info())
            if m:
                return m.group(1).lower()      # 和 sys-botbase 的 getTitleID 一致：小写
        except Exception:
            pass
        return "-"

    def heap_base(self):
        """HEAP：eden 在 info 的 Layout 里直接写了（mappings 只有 Code/CodeData/Free）"""
        if not self.heap_addr:
            try:
                self._read_info()
            except Exception:
                pass
        return self.heap_addr or None

    def build_id(self):
        """BID：优先用暂停阶段算好的缓存"""
        if self.bid:
            return self.bid
        self.bid = self._build_id_now() or ""
        return self.bid or "-"

    def _build_id_now(self):
        """BID：只读段末尾的 GNU note（最多试 4 段，窗口 64KB）"""
        if not self.main:
            return "-"
        maps = self.maps or self.mappings()
        tried = 0
        for start, end, perms, _name in sorted(maps, key=lambda r: r[0]):
            if start <= self.main or "r" not in perms.lower() or "x" in perms.lower():
                continue
            tried += 1
            if tried > 4:
                break
            size = end - start
            if size < 0x200:
                continue
            window = min(size, 0x10000)
            try:
                tail = self.read_mem(end - window, window)
            except GdbError:
                continue
            bid = _bid_from_note(tail)
            if bid:
                return bid
        return "-"

    # ---------- FRLG main 检测 / 等待游戏加载 ----------
    def _rom_code(self, base):
        """u64[main+041F8688] → +0x4AD0 → +0xAC 的 4 字节游戏代号"""
        try:
            p = int.from_bytes(self.read_mem(base + self.CHAIN_HEAD, 8), "little")
            if p < 0x10000:
                return None, None
            r = int.from_bytes(self.read_mem(p + self.ROM_MID, 8), "little")
            if r < 0x10000:
                return None, None
            return r, self.read_mem(r + self.CODE_OFF, 4)
        except Exception:
            return None, None

    def _is_mapped(self, addr):
        return any(a <= addr < b for a, b, _p, _n in self.maps)

    def prepare(self, timeout=GDB_READY_TIMEOUT, interval=1.0, note=None,
                cancel=None):
        """连上并找 main：先等模块映射出现，能验证到代号就标记 ready；
        验证不到（还停在标题/没进存档）就按模块顺序先连上，立刻放行，不干等。

        模块顺序按 NxCheats：第一个可执行段是 rtld，第二个才是游戏主模块。
        """
        end_t = time.time() + timeout
        last = None
        self.diag = []
        code_ranges = []
        while time.time() < end_t:
            if cancel is not None and cancel.is_set():
                raise _EmuCancelled()
            if not self._alive:
                raise GdbError("模拟器关闭了 GDB 连接")
            try:
                self._read_info()
                maps = self.mappings()
            except GdbError as e:
                last = e
                time.sleep(interval)
                continue

            code_ranges = sorted([r for r in maps
                                  if r[2] != "Free" and "x" in r[2].lower()],
                                 key=lambda r: r[0])
            if code_ranges:
                break
            if note:
                try:
                    note("等待游戏启动…（映射 %d 段）" % len(maps))
                except Exception:
                    pass
            last = "还没有可执行映射"
            time.sleep(interval)

        if not code_ranges:
            raise GdbError("等待超时（%s）" % (last or "游戏还没启动"))

        for start, stop, _perm, name in code_ranges:
            _r, code = self._rom_code(start)
            if code in self.GAME_CODES:
                self.main = start
                self.ready = True
                self.diag.append("main 0x%X（%s %.1f MB，代号 %r）"
                                 % (start, name, (stop - start) / 1048576.0, code))
                break

        if not self.ready:
            # 还验证不到代号（未进存档）：先按模块顺序占位，放行后由后台自动识别
            start, stop, _perm, name = (code_ranges[1] if len(code_ranges) >= 2
                                        else code_ranges[0])
            self.main = start
            self.ready = False
            self.diag.append("main 0x%X（%s %.1f MB，按模块顺序，尚未进存档）"
                             % (start, name, (stop - start) / 1048576.0))

        if not self.hproc:
            self._open_mirror()
        if self.mirror_note:
            self.diag.append(self.mirror_note)
        self._code = [(r[0], r[1]) for r in self.maps if "x" in r[2].lower()]
        # 趁目标还停着把 info 类字段全拿完（放行后 qRcmd 可能没有回包）
        try:
            self._read_info()
        except Exception:
            pass
        try:
            # BID 只为了显示；没验到代号（main 还是猜的）就不扫了，别拖慢连接
            if self.ready:
                self.bid = self._build_id_now() or ""
            else:
                self.bid = ""
            if self.bid and self.bid != "-":
                self.diag.append("BID %s" % self.bid)
        except Exception:
            self.bid = ""
        self._ensure_running()          # 只放行一次；之后由后台监听停止包自动续跑
        self._start_stop_watcher()
        return self.main

    def wait_ready(self, timeout=GDB_READY_TIMEOUT, interval=1.0):
        """兼容旧调用名：内部走 prepare()"""
        return self.prepare(timeout=timeout, interval=interval)


def is_linked():
    """已连接：Switch 走 sys-botbase，或模拟器走 GDB"""
    return switch_socket is not None or EMU.get("on", False)


def _need_link(warn=False):
    """没连上就提示并返回 False；调用处：if not _need_link(): return"""
    if is_linked():
        return True
    if warn:
        ui_warn("提示", "请先连接 Switch！")
    else:
        lbl_status.config(text="请先连接 Switch", fg="red")
    return False


def close_links():
    """关掉当前连接（Switch socket / 模拟器 GDB），两种后端一起清"""
    global switch_socket
    if switch_socket:
        try: switch_socket.close()
        except Exception: pass
        switch_socket = None
    if EMU.get("gdb") is not None:
        try: EMU["gdb"].close()
        except Exception: pass
        EMU["gdb"] = None
    EMU["on"] = False


def _stop_ver_watch():
    """停掉「等进存档」的版本识别线程（如果开着）"""
    ev = EMU.get("ver_stop")
    if ev is not None:
        ev.set()
        EMU["ver_stop"] = None


def emu_command(cmd, expect_reply=True):
    """把 sys-botbase 的文本命令翻译成 GDB 包；不认识的返回 ERROR

    注意 pokeAbsolute 的 hex 已经是「内存顺序」（poke_hex 内部按小端序列化过），
    所以这里直接顺序写入，不能再倒序一次。
    """
    g = EMU.get("gdb")
    if g is None:
        return None
    parts = cmd.split()
    if not parts:
        return None
    head = parts[0].lower()
    try:
        if head == "peekabsolute" and len(parts) >= 3:
            return g.read_mem(int(parts[1], 16), int(parts[2], 0)).hex().upper()
        if head == "pokeabsolute" and len(parts) >= 3:
            hx = parts[2][2:] if parts[2].lower().startswith("0x") else parts[2]
            g.write_mem(int(parts[1], 16), bytes.fromhex(hx))
            return "SUCCESS"
        if head == "getmainnsobase":
            return "%016X" % (g.main or 0)
        if head == "configure":
            return "SUCCESS"
        return "ERROR: 模拟器不支持 " + parts[0]
    except Exception as e:
        return "ERROR: %s" % e


def emu_chain_ready(g):
    """扫可执行段，找 FRLG 指针链能读到游戏代号的 main；返回 (base, code) 或 None"""
    try:
        maps = g.maps or g.mappings()
    except Exception:
        return None
    for start, _end, perms, _name in sorted(maps, key=lambda r: r[0]):
        if "x" not in perms.lower():
            continue
        try:
            p = int.from_bytes(g.read_mem(start + g.CHAIN_HEAD, 8), "little")
            if p < 0x10000:
                continue
            r = int.from_bytes(g.read_mem(p + g.ROM_MID, 8), "little")
            if r < 0x10000:
                continue
            code = g.read_mem(r + g.CODE_OFF, 4)
            if code in g.GAME_CODES:
                return start, code
        except Exception:
            continue
    return None


def emu_version_watch(stop_ev, g):
    """连上了但还没验到版本：后台每秒看一眼指针链，验到就补填版本/BID（不影响使用）"""
    global main_base
    while not stop_ev.wait(1.0):
        if not EMU.get("on") or EMU.get("gdb") is not g:
            return
        hit = emu_chain_ready(g)
        if not hit:
            continue
        base, code = hit
        try:
            g.main = base
            g.ready = True
            main_base = base
            lbl_main.config(text=f"0x{base:X}")
            read_game_info()
            try:
                lbl_bid.config(text=g.build_id())
            except Exception:
                pass
            for i in range(len(FEATURES)):
                set_row_enabled(i, True)
            lbl_status.config(
                text=f"已连接模拟器【{version_label()}】（已进入存档，版本已识别）",
                fg="green")
        except Exception:
            pass
        # 刷新计数/传送门失败不影响解锁
        try:
            refresh_counters()
        except Exception:
            pass
        try:
            teleport_refresh()
            teleport_watch_start()
        except Exception:
            pass
        return


# ---------- 底层通信 ----------
def send_tcp_nolock(cmd, expect_reply=True):
    """不加锁的收发：只有已经持有 io_lock 的地方才能用（读-改-写要保持原子）"""
    global switch_socket
    if EMU.get("on"):
        return emu_command(cmd, expect_reply)
    if not is_linked():
        return None
    try:
        switch_socket.sendall((cmd + "\r\n").encode())
        if not expect_reply:
            return "SUCCESS"
        return switch_socket.recv(4096).decode(errors="ignore").strip()
    except Exception as e:
        return f"ERROR: {e}"

def send_tcp(cmd, expect_reply=True):
    with io_lock:          # 同一时刻只允许一个线程收发，避免回包串掉
        return send_tcp_nolock(cmd, expect_reply)

def read_raw_nolock(addr, length):
    raw = send_tcp_nolock(f"peekAbsolute 0x{addr:X} {length}")
    if not raw or raw.startswith("ERROR") or raw in ("Null", ""):
        return None
    raw = raw.strip().replace(" ", "")
    if len(raw) % 2: raw = "0" + raw
    try:
        return bytes.fromhex(raw)
    except ValueError:
        return None

def read_raw(addr, length):
    """读 length 个字节，返回原始字节串（保持内存顺序）"""
    with io_lock:
        return read_raw_nolock(addr, length)

def read_u64(addr):
    data = read_raw(addr, 8)
    if data is None:
        return None
    return int.from_bytes(data, "little")

def parse_offsets(expr):
    clean_expr = expr.replace("0x", "").replace("[", "").replace("]", "").replace(" ", "")
    matches = re.findall(r"\+([0-9A-Fa-f]+)", clean_expr)
    if matches:
        return [int(m, 16) for m in matches]
    match_single = re.search(r"([0-9A-Fa-f]+)$", clean_expr)
    if match_single:
        return [int(match_single.group(1), 16)]
    return []

def send_config(cmd, timeout=0.25):
    """
    configure / 能力探测类命令：等一个短超时，有回包就吃掉，没有就正常继续。
    不能像普通命令那样死等 3 秒，否则一条不支持的命令就能把整个连接卡住。
    """
    global switch_socket
    if EMU.get("on"):
        return emu_command(cmd, True)
    if not is_linked():
        return None
    with io_lock:
        try:
            old = switch_socket.gettimeout()
        except Exception:
            return None
        try:
            switch_socket.settimeout(timeout)
            switch_socket.sendall((cmd + "\r\n").encode())
            try:
                return switch_socket.recv(4096).decode(errors="ignore").strip()
            except socket.timeout:
                return None
        except Exception:
            return None
        finally:
            try:
                switch_socket.settimeout(old if old is not None else 3)
            except Exception:
                pass

def pointer_args(expr):
    """[[main+A]+B]+C  →  ['0xA', '0xB', '0xC']
    pointerAll/pointerPeek 的第一参数是相对 main 的首跳，最后一跳只加偏移不跳
    """
    if "main" not in expr.lower():
        return None
    offs = parse_offsets(expr)
    if len(offs) < 2:          # 只有一级偏移，指针命令表达不了
        return None
    return [f"0x{o:X}" for o in offs]

def resolve_via_pointer(expr):
    """用 Switch 端的 pointerAll 一次走完指针链，直接拿到最终绝对地址"""
    args = pointer_args(expr)
    if not args:
        return None
    raw = send_tcp("pointerAll " + " ".join(args))
    if not raw or raw.startswith("ERROR"):
        return None
    r = raw.strip().replace("0x", "").replace("0X", "")
    if not re.fullmatch(r"[0-9A-Fa-f]{1,16}", r):
        return None
    return int(r, 16)

def probe_pointer_support():
    """连接后试一次 pointerAll：可用就全走快路径，不可用就永远用本地逐级读
    （用 0.4 秒短超时，不会卡）"""
    global pointer_ok
    pointer_ok = False
    if not USE_POINTER_CMDS or not is_linked() or not main_base:
        return
    args = pointer_args(INFO_FIELDS[0][1])
    if not args:
        return
    raw = send_config("pointerAll " + " ".join(args), timeout=0.1)
    if raw:
        r = raw.strip().replace("0x", "").replace("0X", "")
        if re.fullmatch(r"[0-9A-Fa-f]{1,16}", r):
            pointer_ok = True


# ================= 美版地址/数值映射（由 FRLG指针对照表-v5.xlsx 生成，勿手改） =================
# 日版表达式 → 美版表达式；只在检测到美版卡带时生效。
US_PTR = {
    'us_fr': {
        '[[main+041F8688]+49A0]+22AA8': '[[main+041F8688]+49A0]+22B48',
        '[[main+041F8688]+49A0]+23B40': '[[main+041F8688]+49A0]+23BE0',
        '[[main+041F8688]+49A0]+23B90': '[[main+041F8688]+49A0]+23C30',
        '[[main+041F8688]+49A0]+23B92': '[[main+041F8688]+49A0]+23C32',
        '[[main+041F8688]+49A0]+23B98': '[[main+041F8688]+49A0]+23C38',
        '[[main+041F8688]+49A0]+23BE8': '[[main+041F8688]+49A0]+23C88',
        '[[main+041F8688]+49A0]+23BEA': '[[main+041F8688]+49A0]+23C8A',
        '[[main+041F8688]+49A0]+23BEB': '[[main+041F8688]+49A0]+23C8B',
        '[[main+041F8688]+49A0]+23BF0': '[[main+041F8688]+49A0]+23C90',
        '[[main+041F8688]+49A0]+23C40': '[[main+041F8688]+49A0]+23CE0',
        '[[main+041F8688]+49A0]+23C42': '[[main+041F8688]+49A0]+23CE2',
        '[[main+041F8688]+49A0]+23C48': '[[main+041F8688]+49A0]+23CE8',
        '[[main+041F8688]+49A0]+23C98': '[[main+041F8688]+49A0]+23D38',
        '[[main+041F8688]+49A0]+23C9A': '[[main+041F8688]+49A0]+23D3A',
        '[[main+041F8688]+49A0]+23CCE': '[[main+041F8688]+49A0]+23D6E',
        '[[main+041F8688]+49A0]+23CD0': '[[main+041F8688]+49A0]+23D70',
        '[[main+041F8688]+49A0]+23D5C': '[[main+041F8688]+49A0]+23DFC',
        '[[main+041F8688]+49A0]+23D64': '[[main+041F8688]+49A0]+23E04',
        '[[main+041F8688]+49A0]+23DE6': '[[main+041F8688]+49A0]+23E86',
        '[[main+041F8688]+49A0]+23E78': '[[main+041F8688]+49A0]+23F18',
        '[[main+041F8688]+49A0]+23F2E': '[[main+041F8688]+49A0]+23FCE',
        '[[main+041F8688]+49A0]+23F88': '[[main+041F8688]+49A0]+24028',
        '[[main+041F8688]+49A0]+244E4': '[[main+041F8688]+49A0]+24584',
        '[[main+041F8688]+49A0]+244EC': '[[main+041F8688]+49A0]+2458C',
        '[[main+041F8688]+49A0]+244EE': '[[main+041F8688]+49A0]+2458E',
        '[[main+041F8688]+49A0]+244F0': '[[main+041F8688]+49A0]+24590',
        '[[main+041F8688]+49A0]+244F2': '[[main+041F8688]+49A0]+24592',
        '[[main+041F8688]+49A0]+244F4': '[[main+041F8688]+49A0]+24594',
        '[[main+041F8688]+49A0]+2450C': '[[main+041F8688]+49A0]+245AC',
        '[[main+041F8688]+49A0]+24540': '[[main+041F8688]+49A0]+245E0',
        '[[main+041F8688]+49A0]+254B8': '[[main+041F8688]+49A0]+25558',
        '[[main+041F8688]+49A0]+25718': '[[main+041F8688]+49A0]+257B8',
        '[[main+041F8688]+49A0]+2571C': '[[main+041F8688]+49A0]+257BC',
        '[[main+041F8688]+49A0]+25720': '[[main+041F8688]+49A0]+257C0',
        '[[main+041F8688]+49A0]+25798': '[[main+041F8688]+49A0]+25838',
        '[[main+041F8688]+49A0]+25840': '[[main+041F8688]+49A0]+258E0',
        '[[main+041F8688]+49A0]+258B8': '[[main+041F8688]+49A0]+25958',
        '[[main+041F8688]+49A0]+258EC': '[[main+041F8688]+49A0]+2598C',
        '[[main+041F8688]+49A0]+259D4': '[[main+041F8688]+49A0]+25A74',
        '[[main+041F8688]+49A0]+25A80': '[[main+041F8688]+49A0]+25B20',
        '[[main+041F8688]+49A0]+25AC0': '[[main+041F8688]+49A0]+25B60',
        '[[main+041F8688]+49A0]+2636D': '[[main+041F8688]+49A0]+2640D',
        '[[main+041F8688]+49A0]+2636E': '[[main+041F8688]+49A0]+2640D',
        '[[main+041F8688]+49A0]+26372': '[[main+041F8688]+49A0]+26412',
        '[[main+041F8688]+49A0]+26373': '[[main+041F8688]+49A0]+26413',
        '[[main+041F8688]+49A0]+26374': '[[main+041F8688]+49A0]+26414',
        '[[main+041F8688]+49A0]+26378': '[[main+041F8688]+49A0]+26418',
        '[[main+041F8688]+49A0]+2637B': '[[main+041F8688]+49A0]+2641B',
        '[[main+041F8688]+49A0]+263B0': '[[main+041F8688]+49A0]+26450',
        '[[main+041F8688]+49A0]+263B1': '[[main+041F8688]+49A0]+26451',
        '[[main+041F8688]+49A0]+263B2': '[[main+041F8688]+49A0]+26452',
        '[[main+041F8688]+49A0]+263B3': '[[main+041F8688]+49A0]+26453',
        '[[main+041F8688]+49A0]+263B6': '[[main+041F8688]+49A0]+26456',
        '[[main+041F8688]+49A0]+263B7': '[[main+041F8688]+49A0]+26457',
        '[[main+041F8688]+49A0]+263C3': '[[main+041F8688]+49A0]+26463',
        '[[main+041F8688]+49A0]+263C4': '[[main+041F8688]+49A0]+26464',
        '[[main+041F8688]+49A0]+263C5': '[[main+041F8688]+49A0]+26465',
        '[[main+041F8688]+49A0]+263C6': '[[main+041F8688]+49A0]+26466',
        '[[main+041F8688]+49A0]+263E5': '[[main+041F8688]+49A0]+26485',
        '[[main+041F8688]+49A0]+26408': '[[main+041F8688]+49A0]+264A8',
        '[[main+041F8688]+49A0]+26468': '[[main+041F8688]+49A0]+26508',
        '[[main+041F8688]+49A0]+2648C': '[[main+041F8688]+49A0]+2652C',
        '[[main+041F8688]+49A0]+264C8': '[[main+041F8688]+49A0]+26568',
        '[[main+041F8688]+49A0]+264D0': '[[main+041F8688]+49A0]+26570',
        '[[main+041F8688]+49A0]+264EA': '[[main+041F8688]+49A0]+2658A',
        '[[main+041F8688]+49A0]+26532': '[[main+041F8688]+49A0]+265D2',
        '[[main+041F8688]+49A0]+2653A': '[[main+041F8688]+49A0]+265DA',
        '[[main+041F8688]+49A0]+26574': '[[main+041F8688]+49A0]+26614',
        '[[main+041F8688]+49A0]+26688': '[[main+041F8688]+49A0]+26728',
        '[[main+041F8688]+49A0]+2668C': '[[main+041F8688]+49A0]+2672C',
        '[[main+041F8688]+49A0]+2668D': '[[main+041F8688]+49A0]+2672D',
        '[[main+041F8688]+49A0]+2668E': '[[main+041F8688]+49A0]+2672E',
        '[[main+041F8688]+49A0]+2669C': '[[main+041F8688]+49A0]+2673C',
        '[[main+041F8688]+49A0]+266A4': '[[main+041F8688]+49A0]+26744',
        '[[main+041F8688]+49A0]+266A8': '[[main+041F8688]+49A0]+26748',
        '[[main+041F8688]+49A0]+266AC': '[[main+041F8688]+49A0]+2674C',
        '[[main+041F8688]+49A0]+266B0': '[[main+041F8688]+49A0]+26750',
        '[[main+041F8688]+49A0]+266B4': '[[main+041F8688]+49A0]+26754',
        '[[main+041F8688]+49A0]+266B8': '[[main+041F8688]+49A0]+26758',
        '[[main+041F8688]+49A0]+266BC': '[[main+041F8688]+49A0]+2675C',
        '[[main+041F8688]+49A0]+266C0': '[[main+041F8688]+49A0]+26760',
        '[[main+041F8688]+49A0]+266C4': '[[main+041F8688]+49A0]+26764',
        '[[main+041F8688]+49A0]+266CC': '[[main+041F8688]+49A0]+2676C',
        '[[main+041F8688]+49A0]+266D0': '[[main+041F8688]+49A0]+26770',
        '[[main+041F8688]+49A0]+266D4': '[[main+041F8688]+49A0]+26774',
        '[[main+041F8688]+49A0]+266DC': '[[main+041F8688]+49A0]+2677C',
        '[[main+041F8688]+49A0]+266E4': '[[main+041F8688]+49A0]+26784',
        '[[main+041F8688]+49A0]+266E8': '[[main+041F8688]+49A0]+26788',
        '[[main+041F8688]+49A0]+266EC': '[[main+041F8688]+49A0]+2678C',
        '[[main+041F8688]+49A0]+266F0': '[[main+041F8688]+49A0]+26790',
        '[[main+041F8688]+49A0]+266F4': '[[main+041F8688]+49A0]+26794',
        '[[main+041F8688]+49A0]+266F8': '[[main+041F8688]+49A0]+26798',
        '[[main+041F8688]+49A0]+266FC': '[[main+041F8688]+49A0]+2679C',
        '[[main+041F8688]+49A0]+26720': '[[main+041F8688]+49A0]+267C0',
        '[[main+041F8688]+49A0]+2672C': '[[main+041F8688]+49A0]+267CC',
        '[[main+041F8688]+49A0]+26730': '[[main+041F8688]+49A0]+267D0',
        '[[main+041F8688]+49A0]+26734': '[[main+041F8688]+49A0]+267D4',
        '[[main+041F8688]+49A0]+28492': '[[main+041F8688]+49A0]+28532',
        '[[main+041F8688]+49A0]+2851E': '[[main+041F8688]+49A0]+285BE',
        '[[main+041F8688]+49A0]+28521': '[[main+041F8688]+49A0]+285C1',
        '[[main+041F8688]+49A0]+28522': '[[main+041F8688]+49A0]+285C2',
        '[[main+041F8688]+49A0]+28558': '[[main+041F8688]+49A0]+285F8',
        '[[main+041F8688]+49A0]+2855C': '[[main+041F8688]+49A0]+285FC',
        '[[main+041F8688]+49A0]+28560': '[[main+041F8688]+49A0]+28600',
        '[[main+041F8688]+49A0]+28562': '[[main+041F8688]+49A0]+28602',
        '[[main+041F8688]+49A0]+28564': '[[main+041F8688]+49A0]+28604',
        '[[main+041F8688]+49A0]+2856B': '[[main+041F8688]+49A0]+2860B',
        '[[main+041F8688]+49A0]+28EA0': '[[main+041F8688]+49A0]+28F40',
        '[[main+041F8688]+49A0]+28ED4': '[[main+041F8688]+49A0]+28F74',
        '[[main+041F8688]+49A0]+2924C': '[[main+041F8688]+49A0]+29314',
        '[[main+041F8688]+49A0]+31CEC': '[[main+041F8688]+49A0]+31DB8',
        '[[main+041F8688]+49A0]+3F318': '[[main+041F8688]+49A0]+3F3A4',
        '[[main+041F8688]+49A0]+36D9C': '[[main+041F8688]+49A0]+36E68',
        '[[main+041F8688]+49A0]+36DA0': '[[main+041F8688]+49A0]+36E6C',
        '[[main+041F8688]+49A0]+36FF2': '[[main+041F8688]+49A0]+370CC',
        '[[main+041F8688]+49A0]+37002': '[[main+041F8688]+49A0]+370CE',
        '[[main+041F8688]+49A0]+37868': '[[main+041F8688]+49A0]+37934',
        '[[main+041F8688]+49A0]+38620': '[[main+041F8688]+49A0]+386D4',
        '[[main+041F8688]+49A0]+39884': '[[main+041F8688]+49A0]+39938',
        '[[main+041F8688]+49A0]+39908': '[[main+041F8688]+49A0]+39990',
        '[[main+041F8688]+49A0]+3990A': '[[main+041F8688]+49A0]+39992',
        '[[main+041F8688]+49A0]+3F31E': '[[main+041F8688]+49A0]+3F3AA',
        '[[main+041F8688]+49D8]+42F2': '[[main+041F8688]+49D8]+4392',
        '[[main+041F8688]+49D8]+42FA': '[[main+041F8688]+49D8]+439A',
        '[[main+041F8688]+49D8]+4368': '[[main+041F8688]+49D8]+4408',
        '[[main+041F8688]+49D8]+436E': '[[main+041F8688]+49D8]+440E',
        '[[main+041F8688]+4AD0]+10739B': '[[main+041F8688]+4AD0]+10652B',
        '[[main+041F8688]+4AD0]+124F22': '[[main+041F8688]+4AD0]+12463A',
        '[[main+041F8688]+4AD0]+128B68': '[[main+041F8688]+4AD0]+12810C',
        '[[main+041F8688]+4AD0]+128FD4': '[[main+041F8688]+4AD0]+128578',
        '[[main+041F8688]+4AD0]+12B141': '[[main+041F8688]+4AD0]+12A70D',
        '[[main+041F8688]+4AD0]+12B161': '[[main+041F8688]+4AD0]+12A72D',
        '[[main+041F8688]+4AD0]+13A50F': '[[main+041F8688]+4AD0]+139BF3',
        '[[main+041F8688]+4AD0]+18C70': '[[main+041F8688]+4AD0]+19470',
        '[[main+041F8688]+4AD0]+20424': '[[main+041F8688]+4AD0]+20C28',
        '[[main+041F8688]+4AD0]+24BFE': '[[main+041F8688]+4AD0]+25402',
        '[[main+041F8688]+4AD0]+3058E': '[[main+041F8688]+4AD0]+30DCA',
        '[[main+041F8688]+4AD0]+30BC1C': '[[main+041F8688]+4AD0]+34BE30',
        '[[main+041F8688]+4AD0]+30BC20': '[[main+041F8688]+4AD0]+34BE34',
        '[[main+041F8688]+4AD0]+30BC32': '[[main+041F8688]+4AD0]+34BE46',
        '[[main+041F8688]+4AD0]+30BC34': '[[main+041F8688]+4AD0]+34BE48',
        '[[main+041F8688]+4AD0]+30BC36': '[[main+041F8688]+4AD0]+34BE4A',
        '[[main+041F8688]+4AD0]+37B90C': '[[main+041F8688]+4AD0]+3BBB40',
        '[[main+041F8688]+4AD0]+37B910': '[[main+041F8688]+4AD0]+3BBB44',
        '[[main+041F8688]+4AD0]+37B914': '[[main+041F8688]+4AD0]+3BBB48',
        '[[main+041F8688]+4AD0]+37B91B': '[[main+041F8688]+4AD0]+3BBB4F',
        '[[main+041F8688]+4AD0]+37B928': '[[main+041F8688]+4AD0]+3BBB5C',
        '[[main+041F8688]+4AD0]+38AE48': '[[main+041F8688]+4AD0]+3C8218',
        '[[main+041F8688]+4AD0]+38AE54': '[[main+041F8688]+4AD0]+3C8224',
        '[[main+041F8688]+4AD0]+38AE60': '[[main+041F8688]+4AD0]+3C8230',
        '[[main+041F8688]+4AD0]+38AE6C': '[[main+041F8688]+4AD0]+3C823C',
        '[[main+041F8688]+4AD0]+38AE78': '[[main+041F8688]+4AD0]+3C8248',
        '[[main+041F8688]+4AD0]+38AE84': '[[main+041F8688]+4AD0]+3C8254',
        '[[main+041F8688]+4AD0]+38AE90': '[[main+041F8688]+4AD0]+3C8260',
        '[[main+041F8688]+4AD0]+40CB6': '[[main+041F8688]+4AD0]+4155E',
        '[[main+041F8688]+4AD0]+43534': '[[main+041F8688]+4AD0]+43E54',
        '[[main+041F8688]+4AD0]+4354A': '[[main+041F8688]+4AD0]+43E6A',
        '[[main+041F8688]+4AD0]+45E4C': '[[main+041F8688]+4AD0]+46770',
        '[[main+041F8688]+4AD0]+45E50': '[[main+041F8688]+4AD0]+46774',
        '[[main+041F8688]+4AD0]+45E58': '[[main+041F8688]+4AD0]+4677C',
        '[[main+041F8688]+4AD0]+45E5C': '[[main+041F8688]+4AD0]+46780',
        '[[main+041F8688]+4AD0]+4D3E4': '[[main+041F8688]+4AD0]+4DAAC',
        '[[main+041F8688]+4AD0]+4F020': '[[main+041F8688]+4AD0]+4F80C',
        '[[main+041F8688]+4AD0]+4F0F8': '[[main+041F8688]+4AD0]+4F8E2',
        '[[main+041F8688]+4AD0]+58D70': '[[main+041F8688]+4AD0]+59458',
        '[[main+041F8688]+4AD0]+5E5A0': '[[main+041F8688]+4AD0]+5EC88',
        '[[main+041F8688]+4AD0]+5ED0A': '[[main+041F8688]+4AD0]+5F3F2',
        '[[main+041F8688]+4AD0]+84FBE': '[[main+041F8688]+4AD0]+85312',
        '[[main+041F8688]+4AD0]+85F58': '[[main+041F8688]+4AD0]+862AC',
        '[[main+041F8688]+4AD0]+85F5E': '[[main+041F8688]+4AD0]+862B2',
        '[[main+041F8688]+4AD0]+867C8': '[[main+041F8688]+4AD0]+86B1C',
        '[[main+041F8688]+4AD0]+9136': '[[main+041F8688]+4AD0]+9182',
        '[[main+041F8688]+4AD0]+9DB30': '[[main+041F8688]+4AD0]+9E07A',
        '[[main+041F8688]+4AD0]+C1F70': '[[main+041F8688]+4AD0]+C0C08',
        '[[main+041F8688]+4AD0]+C9C1A': '[[main+041F8688]+4AD0]+C88AA',
        '[[main+041F8688]+4AD0]+D336D': '[[main+041F8688]+4AD0]+D20C5',
        '[[main+041F8688]+4AD0]+F0D9A': '[[main+041F8688]+4AD0]+EFCE6',
        '[[main+041F8688]+4AD0]+F0DA4': '[[main+041F8688]+4AD0]+EFCF0',
    },
    'us_lg': {
        '[[main+041F8688]+49A0]+22AA8': '[[main+041F8688]+49A0]+22B48',
        '[[main+041F8688]+49A0]+23B40': '[[main+041F8688]+49A0]+23BE0',
        '[[main+041F8688]+49A0]+23B90': '[[main+041F8688]+49A0]+23C30',
        '[[main+041F8688]+49A0]+23B92': '[[main+041F8688]+49A0]+23C32',
        '[[main+041F8688]+49A0]+23B98': '[[main+041F8688]+49A0]+23C38',
        '[[main+041F8688]+49A0]+23BE8': '[[main+041F8688]+49A0]+23C88',
        '[[main+041F8688]+49A0]+23BEA': '[[main+041F8688]+49A0]+23C8A',
        '[[main+041F8688]+49A0]+23BEB': '[[main+041F8688]+49A0]+23C8B',
        '[[main+041F8688]+49A0]+23BF0': '[[main+041F8688]+49A0]+23C90',
        '[[main+041F8688]+49A0]+23C40': '[[main+041F8688]+49A0]+23CE0',
        '[[main+041F8688]+49A0]+23C42': '[[main+041F8688]+49A0]+23CE2',
        '[[main+041F8688]+49A0]+23C48': '[[main+041F8688]+49A0]+23CE8',
        '[[main+041F8688]+49A0]+23C98': '[[main+041F8688]+49A0]+23D38',
        '[[main+041F8688]+49A0]+23C9A': '[[main+041F8688]+49A0]+23D3A',
        '[[main+041F8688]+49A0]+23CCE': '[[main+041F8688]+49A0]+23D6E',
        '[[main+041F8688]+49A0]+23CD0': '[[main+041F8688]+49A0]+23D70',
        '[[main+041F8688]+49A0]+23D5C': '[[main+041F8688]+49A0]+23DFC',
        '[[main+041F8688]+49A0]+23D64': '[[main+041F8688]+49A0]+23E04',
        '[[main+041F8688]+49A0]+23DE6': '[[main+041F8688]+49A0]+23E86',
        '[[main+041F8688]+49A0]+23E78': '[[main+041F8688]+49A0]+23F18',
        '[[main+041F8688]+49A0]+23F2E': '[[main+041F8688]+49A0]+23FCE',
        '[[main+041F8688]+49A0]+23F88': '[[main+041F8688]+49A0]+24028',
        '[[main+041F8688]+49A0]+244E4': '[[main+041F8688]+49A0]+24584',
        '[[main+041F8688]+49A0]+244EC': '[[main+041F8688]+49A0]+2458C',
        '[[main+041F8688]+49A0]+244EE': '[[main+041F8688]+49A0]+2458E',
        '[[main+041F8688]+49A0]+244F0': '[[main+041F8688]+49A0]+24590',
        '[[main+041F8688]+49A0]+244F2': '[[main+041F8688]+49A0]+24592',
        '[[main+041F8688]+49A0]+244F4': '[[main+041F8688]+49A0]+24594',
        '[[main+041F8688]+49A0]+2450C': '[[main+041F8688]+49A0]+245AC',
        '[[main+041F8688]+49A0]+24540': '[[main+041F8688]+49A0]+245E0',
        '[[main+041F8688]+49A0]+254B8': '[[main+041F8688]+49A0]+25558',
        '[[main+041F8688]+49A0]+25718': '[[main+041F8688]+49A0]+257B8',
        '[[main+041F8688]+49A0]+2571C': '[[main+041F8688]+49A0]+257BC',
        '[[main+041F8688]+49A0]+25720': '[[main+041F8688]+49A0]+257C0',
        '[[main+041F8688]+49A0]+25798': '[[main+041F8688]+49A0]+25838',
        '[[main+041F8688]+49A0]+25840': '[[main+041F8688]+49A0]+258E0',
        '[[main+041F8688]+49A0]+258B8': '[[main+041F8688]+49A0]+25958',
        '[[main+041F8688]+49A0]+258EC': '[[main+041F8688]+49A0]+2598C',
        '[[main+041F8688]+49A0]+259D4': '[[main+041F8688]+49A0]+25A74',
        '[[main+041F8688]+49A0]+25A80': '[[main+041F8688]+49A0]+25B20',
        '[[main+041F8688]+49A0]+25AC0': '[[main+041F8688]+49A0]+25B60',
        '[[main+041F8688]+49A0]+2636D': '[[main+041F8688]+49A0]+2640D',
        '[[main+041F8688]+49A0]+2636E': '[[main+041F8688]+49A0]+2640D',
        '[[main+041F8688]+49A0]+26372': '[[main+041F8688]+49A0]+26412',
        '[[main+041F8688]+49A0]+26373': '[[main+041F8688]+49A0]+26413',
        '[[main+041F8688]+49A0]+26374': '[[main+041F8688]+49A0]+26414',
        '[[main+041F8688]+49A0]+26378': '[[main+041F8688]+49A0]+26418',
        '[[main+041F8688]+49A0]+2637B': '[[main+041F8688]+49A0]+2641B',
        '[[main+041F8688]+49A0]+263B0': '[[main+041F8688]+49A0]+26450',
        '[[main+041F8688]+49A0]+263B1': '[[main+041F8688]+49A0]+26451',
        '[[main+041F8688]+49A0]+263B2': '[[main+041F8688]+49A0]+26452',
        '[[main+041F8688]+49A0]+263B3': '[[main+041F8688]+49A0]+26453',
        '[[main+041F8688]+49A0]+263B6': '[[main+041F8688]+49A0]+26456',
        '[[main+041F8688]+49A0]+263B7': '[[main+041F8688]+49A0]+26457',
        '[[main+041F8688]+49A0]+263C3': '[[main+041F8688]+49A0]+26463',
        '[[main+041F8688]+49A0]+263C4': '[[main+041F8688]+49A0]+26464',
        '[[main+041F8688]+49A0]+263C5': '[[main+041F8688]+49A0]+26465',
        '[[main+041F8688]+49A0]+263C6': '[[main+041F8688]+49A0]+26466',
        '[[main+041F8688]+49A0]+263E5': '[[main+041F8688]+49A0]+26485',
        '[[main+041F8688]+49A0]+26408': '[[main+041F8688]+49A0]+264A8',
        '[[main+041F8688]+49A0]+26468': '[[main+041F8688]+49A0]+26508',
        '[[main+041F8688]+49A0]+2648C': '[[main+041F8688]+49A0]+2652C',
        '[[main+041F8688]+49A0]+264C8': '[[main+041F8688]+49A0]+26568',
        '[[main+041F8688]+49A0]+264D0': '[[main+041F8688]+49A0]+26570',
        '[[main+041F8688]+49A0]+264EA': '[[main+041F8688]+49A0]+2658A',
        '[[main+041F8688]+49A0]+26532': '[[main+041F8688]+49A0]+265D2',
        '[[main+041F8688]+49A0]+2653A': '[[main+041F8688]+49A0]+265DA',
        '[[main+041F8688]+49A0]+26574': '[[main+041F8688]+49A0]+26614',
        '[[main+041F8688]+49A0]+26688': '[[main+041F8688]+49A0]+26728',
        '[[main+041F8688]+49A0]+2668C': '[[main+041F8688]+49A0]+2672C',
        '[[main+041F8688]+49A0]+2668D': '[[main+041F8688]+49A0]+2672D',
        '[[main+041F8688]+49A0]+2668E': '[[main+041F8688]+49A0]+2672E',
        '[[main+041F8688]+49A0]+2669C': '[[main+041F8688]+49A0]+2673C',
        '[[main+041F8688]+49A0]+266A4': '[[main+041F8688]+49A0]+26744',
        '[[main+041F8688]+49A0]+266A8': '[[main+041F8688]+49A0]+26748',
        '[[main+041F8688]+49A0]+266AC': '[[main+041F8688]+49A0]+2674C',
        '[[main+041F8688]+49A0]+266B0': '[[main+041F8688]+49A0]+26750',
        '[[main+041F8688]+49A0]+266B4': '[[main+041F8688]+49A0]+26754',
        '[[main+041F8688]+49A0]+266B8': '[[main+041F8688]+49A0]+26758',
        '[[main+041F8688]+49A0]+266BC': '[[main+041F8688]+49A0]+2675C',
        '[[main+041F8688]+49A0]+266C0': '[[main+041F8688]+49A0]+26760',
        '[[main+041F8688]+49A0]+266C4': '[[main+041F8688]+49A0]+26764',
        '[[main+041F8688]+49A0]+266CC': '[[main+041F8688]+49A0]+2676C',
        '[[main+041F8688]+49A0]+266D0': '[[main+041F8688]+49A0]+26770',
        '[[main+041F8688]+49A0]+266D4': '[[main+041F8688]+49A0]+26774',
        '[[main+041F8688]+49A0]+266DC': '[[main+041F8688]+49A0]+2677C',
        '[[main+041F8688]+49A0]+266E4': '[[main+041F8688]+49A0]+26784',
        '[[main+041F8688]+49A0]+266E8': '[[main+041F8688]+49A0]+26788',
        '[[main+041F8688]+49A0]+266EC': '[[main+041F8688]+49A0]+2678C',
        '[[main+041F8688]+49A0]+266F0': '[[main+041F8688]+49A0]+26790',
        '[[main+041F8688]+49A0]+266F4': '[[main+041F8688]+49A0]+26794',
        '[[main+041F8688]+49A0]+266F8': '[[main+041F8688]+49A0]+26798',
        '[[main+041F8688]+49A0]+266FC': '[[main+041F8688]+49A0]+2679C',
        '[[main+041F8688]+49A0]+26720': '[[main+041F8688]+49A0]+267C0',
        '[[main+041F8688]+49A0]+2672C': '[[main+041F8688]+49A0]+267CC',
        '[[main+041F8688]+49A0]+26730': '[[main+041F8688]+49A0]+267D0',
        '[[main+041F8688]+49A0]+26734': '[[main+041F8688]+49A0]+267D4',
        '[[main+041F8688]+49A0]+28492': '[[main+041F8688]+49A0]+28532',
        '[[main+041F8688]+49A0]+2851E': '[[main+041F8688]+49A0]+285BE',
        '[[main+041F8688]+49A0]+28521': '[[main+041F8688]+49A0]+285C1',
        '[[main+041F8688]+49A0]+28522': '[[main+041F8688]+49A0]+285C2',
        '[[main+041F8688]+49A0]+28558': '[[main+041F8688]+49A0]+285F8',
        '[[main+041F8688]+49A0]+2855C': '[[main+041F8688]+49A0]+285FC',
        '[[main+041F8688]+49A0]+28560': '[[main+041F8688]+49A0]+28600',
        '[[main+041F8688]+49A0]+28562': '[[main+041F8688]+49A0]+28602',
        '[[main+041F8688]+49A0]+28564': '[[main+041F8688]+49A0]+28604',
        '[[main+041F8688]+49A0]+2856B': '[[main+041F8688]+49A0]+2860B',
        '[[main+041F8688]+49A0]+28EA0': '[[main+041F8688]+49A0]+28F40',
        '[[main+041F8688]+49A0]+28ED4': '[[main+041F8688]+49A0]+28F74',
        '[[main+041F8688]+49A0]+2924C': '[[main+041F8688]+49A0]+29314',
        '[[main+041F8688]+49A0]+31CEC': '[[main+041F8688]+49A0]+31DB8',
        '[[main+041F8688]+49A0]+3F318': '[[main+041F8688]+49A0]+3F3A4',
        '[[main+041F8688]+49A0]+36D9C': '[[main+041F8688]+49A0]+36E68',
        '[[main+041F8688]+49A0]+36DA0': '[[main+041F8688]+49A0]+36E6C',
        '[[main+041F8688]+49A0]+37000': '[[main+041F8688]+49A0]+370BE',
        '[[main+041F8688]+49A0]+37002': '[[main+041F8688]+49A0]+370CE',
        '[[main+041F8688]+49A0]+37868': '[[main+041F8688]+49A0]+37934',
        '[[main+041F8688]+49A0]+38620': '[[main+041F8688]+49A0]+386D4',
        '[[main+041F8688]+49A0]+39884': '[[main+041F8688]+49A0]+39938',
        '[[main+041F8688]+49A0]+39908': '[[main+041F8688]+49A0]+39990',
        '[[main+041F8688]+49A0]+3990A': '[[main+041F8688]+49A0]+39992',
        '[[main+041F8688]+49A0]+3F31E': '[[main+041F8688]+49A0]+3F3AA',
        '[[main+041F8688]+49D8]+42F2': '[[main+041F8688]+49D8]+4392',
        '[[main+041F8688]+49D8]+42FA': '[[main+041F8688]+49D8]+439A',
        '[[main+041F8688]+49D8]+4368': '[[main+041F8688]+49D8]+4408',
        '[[main+041F8688]+49D8]+436E': '[[main+041F8688]+49D8]+440E',
        '[[main+041F8688]+4AD0]+107373': '[[main+041F8688]+4AD0]+106503',
        '[[main+041F8688]+4AD0]+124EFA': '[[main+041F8688]+4AD0]+124612',
        '[[main+041F8688]+4AD0]+128B40': '[[main+041F8688]+4AD0]+1280E4',
        '[[main+041F8688]+4AD0]+128FAC': '[[main+041F8688]+4AD0]+128550',
        '[[main+041F8688]+4AD0]+12B119': '[[main+041F8688]+4AD0]+12A6E5',
        '[[main+041F8688]+4AD0]+12B139': '[[main+041F8688]+4AD0]+12A705',
        '[[main+041F8688]+4AD0]+13A4E7': '[[main+041F8688]+4AD0]+139BCB',
        '[[main+041F8688]+4AD0]+18C70': '[[main+041F8688]+4AD0]+19470',
        '[[main+041F8688]+4AD0]+20424': '[[main+041F8688]+4AD0]+20C28',
        '[[main+041F8688]+4AD0]+24BFE': '[[main+041F8688]+4AD0]+25402',
        '[[main+041F8688]+4AD0]+3058E': '[[main+041F8688]+4AD0]+30DCA',
        '[[main+041F8688]+4AD0]+30BBFC': '[[main+041F8688]+4AD0]+34BE10',
        '[[main+041F8688]+4AD0]+30BC00': '[[main+041F8688]+4AD0]+34BE14',
        '[[main+041F8688]+4AD0]+30BC12': '[[main+041F8688]+4AD0]+34BE26',
        '[[main+041F8688]+4AD0]+30BC14': '[[main+041F8688]+4AD0]+34BE28',
        '[[main+041F8688]+4AD0]+30BC16': '[[main+041F8688]+4AD0]+34BE2A',
        '[[main+041F8688]+4AD0]+37B8EC': '[[main+041F8688]+4AD0]+3BBB20',
        '[[main+041F8688]+4AD0]+37B8F0': '[[main+041F8688]+4AD0]+3BBB24',
        '[[main+041F8688]+4AD0]+37B8F4': '[[main+041F8688]+4AD0]+3BBB28',
        '[[main+041F8688]+4AD0]+37B8FB': '[[main+041F8688]+4AD0]+3BBB2F',
        '[[main+041F8688]+4AD0]+37B908': '[[main+041F8688]+4AD0]+3BBB3C',
        '[[main+041F8688]+4AD0]+38AE48': '[[main+041F8688]+4AD0]+3C8218',
        '[[main+041F8688]+4AD0]+38AE54': '[[main+041F8688]+4AD0]+3C8224',
        '[[main+041F8688]+4AD0]+38AE60': '[[main+041F8688]+4AD0]+3C8230',
        '[[main+041F8688]+4AD0]+38AE6C': '[[main+041F8688]+4AD0]+3C823C',
        '[[main+041F8688]+4AD0]+38AE78': '[[main+041F8688]+4AD0]+3C8248',
        '[[main+041F8688]+4AD0]+38AE84': '[[main+041F8688]+4AD0]+3C8254',
        '[[main+041F8688]+4AD0]+38AE90': '[[main+041F8688]+4AD0]+3C8260',
        '[[main+041F8688]+4AD0]+40CB6': '[[main+041F8688]+4AD0]+4155E',
        '[[main+041F8688]+4AD0]+43534': '[[main+041F8688]+4AD0]+43E54',
        '[[main+041F8688]+4AD0]+4354A': '[[main+041F8688]+4AD0]+43E6A',
        '[[main+041F8688]+4AD0]+45E4C': '[[main+041F8688]+4AD0]+46770',
        '[[main+041F8688]+4AD0]+45E50': '[[main+041F8688]+4AD0]+46774',
        '[[main+041F8688]+4AD0]+45E58': '[[main+041F8688]+4AD0]+4677C',
        '[[main+041F8688]+4AD0]+45E5C': '[[main+041F8688]+4AD0]+46780',
        '[[main+041F8688]+4AD0]+4D3E4': '[[main+041F8688]+4AD0]+4DAAC',
        '[[main+041F8688]+4AD0]+4F020': '[[main+041F8688]+4AD0]+4F80C',
        '[[main+041F8688]+4AD0]+4F0F8': '[[main+041F8688]+4AD0]+4F8E2',
        '[[main+041F8688]+4AD0]+58D70': '[[main+041F8688]+4AD0]+59458',
        '[[main+041F8688]+4AD0]+5E5A0': '[[main+041F8688]+4AD0]+5EC88',
        '[[main+041F8688]+4AD0]+5ED0A': '[[main+041F8688]+4AD0]+5F3F2',
        '[[main+041F8688]+4AD0]+84F92': '[[main+041F8688]+4AD0]+852E6',
        '[[main+041F8688]+4AD0]+85F2C': '[[main+041F8688]+4AD0]+86280',
        '[[main+041F8688]+4AD0]+85F32': '[[main+041F8688]+4AD0]+86286',
        '[[main+041F8688]+4AD0]+8679C': '[[main+041F8688]+4AD0]+86AF0',
        '[[main+041F8688]+4AD0]+9136': '[[main+041F8688]+4AD0]+9182',
        '[[main+041F8688]+4AD0]+9DB04': '[[main+041F8688]+4AD0]+9E04E',
        '[[main+041F8688]+4AD0]+C1F44': '[[main+041F8688]+4AD0]+C0BDC',
        '[[main+041F8688]+4AD0]+C9BEE': '[[main+041F8688]+4AD0]+C887E',
        '[[main+041F8688]+4AD0]+D3341': '[[main+041F8688]+4AD0]+D2099',
        '[[main+041F8688]+4AD0]+F0D72': '[[main+041F8688]+4AD0]+EFCBE',
        '[[main+041F8688]+4AD0]+F0D7C': '[[main+041F8688]+4AD0]+EFCC8',
    },
}

# 日版数值 → 美版数值：键是 (原指针, 原值)，只在美版生效。
US_VAL = {
    'us_fr': {
        ('[[main+041F8688]+4AD0]+24BFE', '223F'): '243F',
        ('[[main+041F8688]+4AD0]+24BFE', '4642'): '4644',
        ('[[main+041F8688]+4AD0]+37B914', '08192709'): '0817417D',
        ('[[main+041F8688]+4AD0]+37B928', '0837B90C'): '083BBB40',
        ('[[main+041F8688]+4AD0]+45E4C', '5E84'): '69A8',
        ('[[main+041F8688]+4AD0]+45E4C', '5E9A'): '67BE',
        ('[[main+041F8688]+4AD0]+45E4C', '5F94'): '68B8',
        ('[[main+041F8688]+4AD0]+45E50', '5E84'): '69A8',
        ('[[main+041F8688]+4AD0]+45E50', '5E9A'): '67BE',
        ('[[main+041F8688]+4AD0]+45E50', '5F94'): '68B8',
        ('[[main+041F8688]+4AD0]+45E58', '5F94'): '68B8',
        ('[[main+041F8688]+4AD0]+45E58', '5FA2'): '68C6',
        ('[[main+041F8688]+4AD0]+45E5C', '5F94'): '68B8',
        ('[[main+041F8688]+4AD0]+45E5C', '5FA2'): '68C6',
        ('[[main+041F8688]+4AD0]+9DB30', '8988'): '8A00',
        ('[[main+041F8688]+4AD0]+F0D9A', 'FBCFF70F'): 'FC35F710',
        ('[[main+041F8688]+4AD0]+F0DA4', '07C1D9'): '07C99D',
        ('[[main+041F8688]+4AD0]+F0DA4', '0F100D'): '0EFF85',
    },
    'us_lg': {
        ('[[main+041F8688]+4AD0]+24BFE', '223F'): '243F',
        ('[[main+041F8688]+4AD0]+24BFE', '4642'): '4644',
        ('[[main+041F8688]+4AD0]+37B8F4', '081926E5'): '08174159',
        ('[[main+041F8688]+4AD0]+37B908', '0837B8EC'): '083BBB20',
        ('[[main+041F8688]+4AD0]+45E4C', '5E84'): '69A8',
        ('[[main+041F8688]+4AD0]+45E4C', '5E9A'): '67BE',
        ('[[main+041F8688]+4AD0]+45E4C', '5F94'): '68B8',
        ('[[main+041F8688]+4AD0]+45E50', '5E84'): '69A8',
        ('[[main+041F8688]+4AD0]+45E50', '5E9A'): '67BE',
        ('[[main+041F8688]+4AD0]+45E50', '5F94'): '68B8',
        ('[[main+041F8688]+4AD0]+45E58', '5F94'): '68B8',
        ('[[main+041F8688]+4AD0]+45E58', '5FA2'): '68C6',
        ('[[main+041F8688]+4AD0]+45E5C', '5F94'): '68B8',
        ('[[main+041F8688]+4AD0]+45E5C', '5FA2'): '68C6',
        ('[[main+041F8688]+4AD0]+9DB04', '8988'): '8A00',
        ('[[main+041F8688]+4AD0]+F0D72', 'FBE3F70F'): 'FC49F710',
        ('[[main+041F8688]+4AD0]+F0D7C', '07C1D9'): '07C99D',
        ('[[main+041F8688]+4AD0]+F0D7C', '0F0FE5'): '0EFF5D',
    },
}

# 同一日版字节在美版被拆成不同地址：按 (表达式, 写入值) 区分
US_PTR_VAL = {
    ('[[main+041F8688]+49A0]+2636D', '18'): '[[main+041F8688]+49A0]+265DA',
}

# 美版地址与日版相同（表里填成一样，说明已确认无需翻译）
US_IDENTITY = {
    '[[main+041F8688]+49A0]+2D6E': 1,
    '[[main+041F8688]+49A0]+2D74': 1,
    '[[main+041F8688]+49A0]+2D78': 1,
    '[[main+041F8688]+49A0]+2D7C': 1,
    '[[main+041F8688]+49A0]+2D80': 1,
    '[[main+041F8688]+49A0]+2D82': 1,
    '[[main+041F8688]+49A0]+2D84': 1,
    '[[main+041F8688]+49A0]+2DB0': 1,
}


def tr_expr(expr):
    """美版：把日版表达式换成美版表达式（没登记的原样返回）"""
    if not is_us():
        return expr
    return US_PTR.get(game_version(), {}).get(expr, expr)


def tr_expr_val(expr, hexstr):
    """美版：同一日版字节对应多个美版地址时，按 (表达式, 写入值) 选"""
    if not is_us():
        return expr
    key = (expr, str(hexstr).strip().upper())
    return US_PTR_VAL.get(key, tr_expr(expr))


def tr_val(expr, hexstr):
    """美版：把日版写入值换成美版指令值（没登记的原样返回）"""
    if not is_us() or hexstr is None:
        return hexstr
    return US_VAL.get(game_version(), {}).get((expr, str(hexstr).strip().upper()), hexstr)


def us_addr_known(expr):
    """这个日版地址有没有美版对应（映射表里登记过，或表里确认过两版相同）"""
    if not is_us():
        return True
    ver = game_version()
    return (expr in US_PTR.get(ver, {})) or (expr in US_IDENTITY)


def get_final_address(expr):
    global main_base

    # 美版：先把日版表达式换成美版表达式
    expr = tr_expr(expr)

    # 快路径：让 Switch 自己走指针链，1 条命令就能拿到最终地址
    if pointer_ok:
        addr = resolve_via_pointer(expr)
        if addr is not None:
            return addr

    # 慢路径：本地逐级 peek，每跳一次一个往返
    offsets = parse_offsets(expr)
    base = main_base
    for off in offsets[:-1]:
        addr = base + off
        ptr = read_u64(addr)
        if ptr is None:
            return None
        base = ptr
    return base + offsets[-1]

def hex_size(hexstr, size=None):
    """没指定 size 时按十六进制位数推算：E0→1 字节，2000→2 字节，1FF→2 字节"""
    if size:
        return size
    h = hexstr.strip().lower().replace("0x", "")
    return max(1, (len(h) + 1) // 2)

def poke_hex_nolock(addr, hexstr, size=None):
    try:
        data = int(hexstr, 16).to_bytes(hex_size(hexstr, size), byteorder="little").hex()
    except (ValueError, OverflowError):
        return False
    reply = send_tcp_nolock(f"pokeAbsolute 0x{addr:X} 0x{data}", expect_reply=False)
    return reply == "SUCCESS"

def poke_hex(addr, hexstr, size=None):
    """把 hexstr 写成小端字节串，写到 addr。返回 True/False"""
    with io_lock:
        return poke_hex_nolock(addr, hexstr, size)


def resolve_plan(patches, key):
    """带 expr 的补丁表 → [(addr, val, size)]；有一个地址失败就返回 (None, 失败项)"""
    plan = []
    for p in patches:
        addr = get_final_address(p["expr"])
        if addr is None:
            return None, p
        plan.append((addr, tr_val(p["expr"], p[key]), p.get("size")))
    return plan, None


def write_plan(plan):
    """逐条写入；返回失败的那个 (addr, val)，全部成功返回 None"""
    for addr, val, size in plan:
        if not poke_hex(addr, val, size):
            return addr, val
    return None


def write_loop(items_fn, stop_event):
    """锁定型回写：每 LOCK_INTERVAL 重新寻址写一遍 items_fn() 给的 [(expr, val, size)]"""
    while not stop_event.is_set():
        for expr, val, size in items_fn():
            addr = get_final_address(expr)
            if addr is not None:
                poke_hex(addr, tr_val(expr, val), size)
        stop_event.wait(LOCK_INTERVAL)


def is_rom_patch(expr):
    """[+4AD0] 是 ROM 代码区：补丁写一次就生效，永远不需要回写锁定"""
    return "+4AD0" in expr.upper()


def bytes_to_text(data):
    """4 字节 ASCII 编号 → 文本；不可见字符直接丢掉"""
    chars = [chr(b) for b in data if 32 <= b < 127]
    text = "".join(chars).strip()
    return text if text else "-"

# ---------- 信息栏刷新 ----------
INFO_VALUES = {}


def read_game_info():
    """编号/版本/CRC 共用同一条指针链：合并成一次 peek（非连接时最明显）"""
    groups = {}
    for key, expr, length, mode in INFO_FIELDS:
        prefix, _, off = expr.rpartition("+")
        groups.setdefault(prefix, []).append((key, int(off, 16), length, mode))

    for prefix, items in groups.items():
        base_off = min(o for _, o, _, _ in items)
        total = max(o + ln for _, o, ln, _ in items) - base_off
        addr = get_final_address(f"{prefix}+{base_off:X}")
        data = read_raw(addr, total) if addr else None
        for key, off, length, mode in items:
            lbl = info_labels.get(key)
            if lbl is None:
                continue
            start = off - base_off
            chunk = data[start:start + length] if data else None
            if not chunk:
                lbl.config(text="Error", fg="red")
            elif mode == "text":
                text = bytes_to_text(chunk)
                INFO_VALUES[key] = text
                lbl.config(text=text, fg=FG_TEXT)
            else:
                INFO_VALUES[key] = chunk[0]
                lbl.config(text=chunk.hex().upper(), fg=FG_TEXT)


def game_version():
    """返回 jp_fr / jp_lg / us_fr / us_lg；读不到信息时按日版火红算"""
    code = str(INFO_VALUES.get("code", "")).strip().upper()
    rom = INFO_VALUES.get("rom")
    crc = INFO_VALUES.get("crc")
    if code == "BPGJ" and rom == 0x0A and crc == 0x72:
        return "jp_lg"
    if code == "BPGE" and rom == 0x0A and crc == 0x77:
        return "us_lg"
    if code == "BPRE" and rom == 0x0A and crc == 0x5E:
        return "us_fr"
    return "jp_fr"


def is_us():
    return game_version().startswith("us")


def is_leafgreen():
    """日版/美版的叶绿都算（代欧奇希斯用 410_1，也决定用哪套 lg 地址）"""
    return game_version() in ("jp_lg", "us_lg")


def version_label():
    """返回中文名；显示时由 tr_status / tr 统一翻译（状态栏要能跟着切语言）"""
    return {"jp_fr": "日版火红", "jp_lg": "日版叶绿",
            "us_fr": "美版火红", "us_lg": "美版叶绿"}.get(game_version(), "未知版本")

def clear_game_info():
    INFO_VALUES.clear()
    for key, *_ in INFO_FIELDS:
        lbl = info_labels.get(key)
        if lbl is not None:
            lbl.config(text="-", fg=FG_TEXT)

# ---------- 核心逻辑 ----------
def toggle_feature(index):
    if not _need_link(True):
        return

    t0 = time.perf_counter()
    feat = FEATURES[index]

    # 锁定型功能走另一条路：没有关值，关闭＝停止回写
    if feat.get("type") == "lock":
        toggle_lock(index, t0)
        return

    patches = active_patches(feat)
    lbl_status.config(text=f"正在处理 {feat['name']}...", fg=FG_DIM)

    current_state = feature_states[index]
    key = "off" if current_state else "on"

    # 第一步：先把所有地址都算出来。有一个失败就整体不动，
    # 避免出现"改了一半"的中间状态（比如全国图鉴两个地址只写了一个）
    plan, bad = resolve_plan(patches, key)
    if plan is None:
        lbl_status.config(text=f"寻址失败: {feat['name']} → {bad['expr']}", fg="red")
        return

    # 第二步：逐条写入
    fail = write_plan(plan)
    if fail:
        lbl_status.config(text=f"写入失败: {feat['name']} @ 0x{fail[0]:X} (值 {fail[1]})", fg="red")
        return

    feature_states[index] = not current_state
    apply_feature_state(index)
    cost_ms = (time.perf_counter() - t0) * 1000
    lbl_status.config(
        text=f"{feat['name']} {'已开启' if feature_states[index] else '已关闭'}（{len(plan)} 处，{cost_ms:.1f}ms）",
        fg="green" if feature_states[index] else FG_DIM)

def on_btn_click(index):
    threading.Thread(target=toggle_feature, args=(index,), daemon=True).start()

# ---------- 按钮 / 名字的视觉状态 ----------
def apply_feature_state(index):
    """按钮文字 = 下一步动作；名字变橙 = 当前已开启"""
    if index in DUO_WIDGETS:
        duo_apply_state(index)
        return
    btn = feature_buttons.get(index)
    if btn is None:            # 数值型没有开/关状态
        return
    active = feature_states.get(index, False)
    btn.config(text="关闭" if active else "开启")
    feature_labels[index].config(foreground=FG_ACTIVE if active else FG_TEXT)

def set_row_enabled(index, enabled):
    """启用/禁用一整行（开关型或数值型都适用）"""
    state = "normal" if enabled else "disabled"
    if index in DUO_WIDGETS:
        if not enabled:
            DUO_ACTIVE[index] = None
        duo_apply_state(index)
        return
    c = counter_widgets.get(index)
    if c is not None:
        c["minus"].config(state=state)
        c["plus"].config(state=state)
        if not enabled:
            c["value"].config(text="-", fg=FG_TEXT)
        return
    btn = feature_buttons.get(index)
    if btn is not None:
        btn.config(state=state)

# ---------- duo 型：同一地址二选一（好感 / 升级） ----------
def duo_apply_state(index):
    """当前选项蓝字，其余普通；未连接时全灰"""
    cur = DUO_ACTIVE.get(index)
    linked = is_linked()
    locked = any(DUO_ACTIVE.get(k) for k in DUO_WIDGETS)   # 四个按钮里已有一个生效
    for label, b in DUO_WIDGETS.get(index, {}).items():
        active = (label == cur)
        try:
            b.config(state="normal" if linked and (active or not locked) else "disabled",
                     style="Active.TButton" if active else "Compact.TButton")
        except tk.TclError:
            pass
    lbl = feature_labels.get(index)
    if lbl is not None:
        lbl.config(fg=FG_ACTIVE if cur else FG_TEXT)


def duo_apply_all():
    """跨行的互斥需要把两行一起重算"""
    for i in DUO_WIDGETS:
        duo_apply_state(i)


def duo_worker(index, label, val):
    """点选项写该值；再点一次同一个选项 = 还原原版"""
    if not _need_link(True):
        return

    feat = FEATURES[index]
    turning_off = (DUO_ACTIVE.get(index) == label)
    write_val = feat["off"] if turning_off else val

    addr = get_final_address(feat["expr"])
    if addr is None:
        lbl_status.config(text=f"寻址失败: {feat['name']}", fg="red")
        return

    t0 = time.perf_counter()
    # 不传 size：5E84 / 5F94 是 2 字节的 Thumb 指令，按字符串长度自动算成 2
    if not poke_hex(addr, tr_val(feat["expr"], write_val)):
        lbl_status.config(text=f"写入失败: {feat['name']} @ 0x{addr:X}", fg="red")
        return

    DUO_ACTIVE[index] = None if turning_off else label
    duo_apply_all()
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(
        text=(f"{feat['name']} 已还原原版（{write_val}，{cost:.1f}ms）"
              if turning_off else
              f"{feat['name']} → {label}（{write_val}，{cost:.1f}ms）"),
        fg=FG_DIM if turning_off else "green")


def on_duo_click(index, label, val):
    threading.Thread(target=duo_worker, args=(index, label, val),
                     daemon=True).start()

# ---------- 数值型功能（读-改-写） ----------
def refresh_counter(index):
    """读一次当前值并显示"""
    lbl = counter_widgets.get(index, {}).get("value")
    if lbl is None:
        return
    size = FEATURES[index].get("size", 1)
    addr = get_final_address(FEATURES[index]["expr"])
    data = read_raw(addr, size) if addr is not None else None
    if data is None:
        lbl.config(text="--", fg="red")
    else:
        lbl.config(text=str(int.from_bytes(data, "little")), fg=FG_TEXT)

def refresh_counters():
    for i, feat in enumerate(FEATURES):
        if feat.get("type") == "counter":
            refresh_counter(i)

def adjust_value(index, delta):
    """在内存现有值上 +delta，再写回去（和 ACNHPokerCore 的做法一致）"""
    if not _need_link(True):
        return

    t0 = time.perf_counter()
    feat = FEATURES[index]
    size = feat.get("size", 1)
    addr = get_final_address(feat["expr"])
    if addr is None:
        lbl_status.config(text=f"寻址失败: {feat['name']} → {feat['expr']}", fg="red")
        return

    # 读-改-写必须一把锁做完，否则可能和锁定回写线程交错，导致丢更新
    with io_lock:
        data = read_raw_nolock(addr, size)
        if data is None:
            lbl_status.config(text=f"读取失败: {feat['name']}", fg="red")
            return

        cur = int.from_bytes(data, "little")
        new = cur + delta * feat.get("step", 1)
        new = max(feat.get("min", 0), min(feat.get("max", (1 << (size * 8)) - 1), new))

        if not poke_hex_nolock(addr, f"{new:0{size * 2}X}", size):
            lbl_status.config(text=f"写入失败: {feat['name']} @ 0x{addr:X}", fg="red")
            return

    counter_widgets[index]["value"].config(text=str(new), fg=FG_TEXT)
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{feat['name']}: {cur} → {new}（{cost:.1f}ms）", fg="green")

def on_adjust_click(index, delta):
    threading.Thread(target=adjust_value, args=(index, delta), daemon=True).start()

# ---------- 传送门（下拉选地点 → 锁定数值） ----------
def teleport_index():
    """当前选中的下标：优先按文字反查（可搜索下拉会把列表筛短），再退回 current()"""
    txt = combo_src(tp_combo, tp_combo.get().strip())
    if txt in TP_DISPLAY:
        return TP_DISPLAY.index(txt)
    idx = tp_combo.current()
    return idx if 0 <= idx < len(TELEPORT_LIST) else -1

def teleport_value():
    idx = teleport_index()
    return TELEPORT_LIST[idx][1] if idx >= 0 else None

def teleport_name():
    idx = teleport_index()
    return TELEPORT_LIST[idx][0] if idx >= 0 else ""

def teleport_read():
    """读「当前地区」的精确值（和传送门写入地址分开）"""
    addr = get_final_address(TELEPORT_CUR_EXPR)
    return read_raw(addr, TELEPORT_SIZE) if addr is not None else None

def teleport_cur_str(data):
    """把读到的字节转成“值”的 hex 字符串（小端解码）"""
    return f"{int.from_bytes(data, 'little'):0{TELEPORT_SIZE * 2}X}"

def teleport_set_current(cur_hex):
    """记住当前地区的值，并按当前语言重画那一行（cur_hex 为 None 表示读不到）"""
    teleport_watch["cur"] = cur_hex
    teleport_paint()

def teleport_paint():
    """按 LANG 重画「当前地区：xxx」——地名先去 areas 表翻译，切语言时再调一次"""
    cur = teleport_watch.get("cur")
    name = ""
    if cur:
        name = next((n for n, v in TELEPORT_LIST if v.upper() == cur), "")
    if name:
        shown = name if LANG == "zh" else tr(name)
        text = tr_dynamic(f"当前地区：{shown}")
    else:
        text = tr_dynamic("当前地区：--")

    fg = FG_ACTIVE if teleport_job.get("event") is not None else FG_DIM
    if (text, fg) != (teleport_watch.get("text"), teleport_watch.get("fg")):
        teleport_watch["text"], teleport_watch["fg"] = text, fg
        tp_cur.config(text=text, fg=fg)

def teleport_refresh():
    data = teleport_read()
    teleport_set_current(teleport_cur_str(data) if data is not None else None)

def teleport_bytes(value):
    """把列表里的数值转成要写的 hex 字节串"""
    h = value.strip().upper().replace("0X", "")
    if not TELEPORT_RAW_BYTES:
        h = int(h, 16).to_bytes(TELEPORT_SIZE, "little").hex().upper()
    return h.rjust(TELEPORT_SIZE * 2, "0")[:TELEPORT_SIZE * 2]

def teleport_write(addr, value):
    data = teleport_bytes(value)
    return send_tcp(f"pokeAbsolute 0x{addr:X} 0x{data}", expect_reply=False) == "SUCCESS"

def teleport_loop(stop_event, value):
    while not stop_event.is_set():
        addr = get_final_address(TELEPORT_EXPR)
        if addr is not None:
            teleport_write(addr, value)
        stop_event.wait(LOCK_INTERVAL)

def teleport_stop():
    ev = teleport_job.get("event")
    if ev is not None:
        ev.set()                 # 只停回写，不写任何数值
        teleport_job["event"] = None

def teleport_enable():
    if not _need_link(True):
        return

    name = teleport_name()
    value = teleport_value()
    if value is None:
        lbl_status.config(text="请先在下拉框里选择地点", fg="red")
        return

    teleport_stop()              # 换地点/重复点，先把旧的停掉

    addr = get_final_address(TELEPORT_EXPR)
    if addr is None or not teleport_write(addr, value):
        lbl_status.config(text=f"写入失败: 传送门 → {name}", fg="red")
        return

    ev = threading.Event()
    teleport_job["event"] = ev
    threading.Thread(target=teleport_loop, args=(ev, value), daemon=True).start()

    apply_tp_state()
    teleport_refresh()           # 立即把“当前”文字换成锁定后的值与橙色
    lbl_status.config(text=f"传送门 → {name}（{value}）锁定中，每 {int(LOCK_INTERVAL * 1000)}ms 回写", fg="green")

def teleport_disable(from_ui=True):
    teleport_stop()
    apply_tp_state()
    if from_ui:
        lbl_status.config(text="传送门 已解除锁定（数值保持当前，不还原）", fg=FG_DIM)
    teleport_refresh()

def apply_tp_state():
    """按钮文字=下一步动作；没连接时整个按钮禁用"""
    active = teleport_job.get("event") is not None
    txt = "关闭" if active else "启用"
    st = "normal" if is_linked() else "disabled"
    btn_tp.config(text=txt, state=st)
    if "btn_tp2" in globals():
        try:
            btn_tp2.config(text=txt, state=st)
        except Exception:
            pass

def on_tp_click():
    if teleport_job.get("event") is not None:
        threading.Thread(target=teleport_disable, daemon=True).start()
    else:
        threading.Thread(target=teleport_enable, daemon=True).start()

def teleport_watch_start():
    """每秒读一次当前地点（变化时才刷新文字，避免闪烁）"""
    teleport_watch_stop()
    if not UI_REFRESH_MS or not is_linked():
        return
    ev = threading.Event()
    teleport_watch["event"] = ev
    teleport_watch["text"] = None
    teleport_watch["fg"] = None
    threading.Thread(target=teleport_watch_loop, args=(ev,), daemon=True).start()

def teleport_watch_stop():
    ev = teleport_watch.get("event")
    if ev is not None:
        ev.set()
        teleport_watch["event"] = None

def teleport_watch_loop(stop_event):
    # 先等一个间隔再读：连接时 teleport_refresh() 已经读过一次，避免立刻重复一次往返
    while not stop_event.wait(UI_REFRESH_MS / 1000.0):
        data = teleport_read()
        teleport_set_current(teleport_cur_str(data) if data is not None else None)

def _tp_enter(combo, sync=None):
    """输入关键字后按回车：精确命中就用它，否则取筛选结果的第一项"""
    txt = combo_src(combo, combo.get().strip())
    if txt not in TP_DISPLAY:
        disp_vals = list(combo.cget("values"))
        if not disp_vals:
            return "break"
        txt = combo_src(combo, disp_vals[0])
        combo.set(combo_disp(combo, txt))
    combo["values"] = [_disp(v) for v in TP_DISPLAY]
    if sync is not None:
        sync.set(combo_disp(sync, txt))
    on_teleport_select()
    return "break"


def on_tp_enter(event=None):
    return _tp_enter(tp_combo)

def tp_sync_text(text):
    """两个下拉（基础页 / 精灵事件页）保持一致（text 传中文原文）"""
    if "tp_combo2" in globals():
        try:
            if combo_src(tp_combo2, tp_combo2.get()) != text:
                tp_combo2.set(combo_disp(tp_combo2, text))
        except Exception:
            pass

def on_tp_select2(event=None):
    """精灵事件页的下拉：先把文本同步到主下拉，再走同一套逻辑"""
    txt = combo_src(tp_combo2, tp_combo2.get().strip())
    if txt not in TP_DISPLAY:
        return
    tp_combo.set(combo_disp(tp_combo, txt))
    on_teleport_select()

def on_tp_enter2(event=None):
    return _tp_enter(tp_combo2, sync=tp_combo)

def on_teleport_select(event=None):
    tp_sync_text(combo_src(tp_combo, tp_combo.get().strip()))
    value = teleport_value()
    if value is None:
        return
    # 名字保持中文，交给状态栏统一翻译（这样切语言时整条能重译）
    lbl_status.config(text=f"已选择 {teleport_name()}（{value}）", fg=FG_DIM)
    # 正在锁定中的话，换成新地点立即生效（不用再点一次启用）
    if teleport_job.get("event") is not None:
        threading.Thread(target=teleport_enable, daemon=True).start()

# ---------- 杂货店（道具 / 金额 / 数量 → 一键锁定） ----------
def shop_item_index():
    idx = shop_combo.current()
    return idx if 0 <= idx < len(SHOP_LIST) else -1

def shop_item_name():
    idx = shop_item_index()
    return SHOP_LIST[idx][0] if idx >= 0 else ""

def shop_item_hex():
    idx = shop_item_index()
    return SHOP_LIST[idx][1] if idx >= 0 else None

def shop_read_int(entry, limit):
    """输入框 → 整数：空/非法按 0，超过上限截到上限并回写输入框"""
    txt = entry.get().strip()
    val = int(txt) if txt.isdigit() else 0
    if val > limit:
        val = limit
        entry.delete(0, tk.END)
        entry.insert(0, str(val))
    return val

def shop_collect():
    """返回 (道具代码, 金额, 数量)；道具没选返回 None"""
    item = shop_item_hex()
    if item is None:
        return None
    return (item,
            shop_read_int(shop_money_entry, SHOP_MONEY_MAX),
            shop_read_int(shop_qty_entry, SHOP_QTY_MAX))

def shop_plan(values):
    """三项该写什么：道具 2 字节、金额 4 字节、数量 2 字节"""
    item, money, qty = values
    return [
        (SHOP_ITEM_EXPR,  item,         SHOP_ITEM_SIZE),
        (SHOP_MONEY_EXPR, f"{money:X}", SHOP_MONEY_SIZE),
        (SHOP_QTY_EXPR,   f"{qty:X}",   SHOP_QTY_SIZE),
    ]

def shop_write_once(values):
    """三项地址全部解析成功才写，避免写一半"""
    plan = shop_plan(values)
    for expr, _, _ in plan:
        if not us_addr_known(expr):
            lbl_status.config(text=f"美版未提供该地址的映射：{expr.rsplit('+', 1)[-1]}", fg="red")
            return False
    addrs = []
    for expr, _, _ in plan:
        addr = get_final_address(expr)
        if addr is None:
            return False
        addrs.append(addr)
    for (expr, val, size), addr in zip(plan, addrs):
        if not poke_hex(addr, val, size):
            return False
    return True

def shop_loop(stop_event, values):
    while not stop_event.is_set():
        for expr, val, size in shop_plan(values):
            if not us_addr_known(expr):
                continue
            addr = get_final_address(expr)
            if addr is not None:
                poke_hex(addr, tr_val(expr, val), size)
        stop_event.wait(LOCK_INTERVAL)

def shop_stop():
    ev = shop_job.get("event")
    if ev is not None:
        ev.set()                 # 只停回写，不写任何数值
        shop_job["event"] = None

def apply_shop_state():
    """按钮文字=下一步动作；没连接时禁用"""
    active = shop_job.get("event") is not None
    btn_shop.config(text="关闭" if active else "锁定",
                    state="normal" if is_linked() else "disabled")
    # 0 元购
    on = shop_free_state["on"]
    btn_free.config(text="关闭" if on else "开启",
                    state="normal" if is_linked() else "disabled")
    free_lbl.config(foreground=FG_ACTIVE if on else FG_TEXT)

def shop_enable():
    if not _need_link(True):
        return

    values = shop_collect()
    if values is None:
        lbl_status.config(text="请先在下拉框里选择道具", fg="red")
        return

    shop_stop()
    if not shop_write_once(values):
        lbl_status.config(text="写入失败：杂货店（请确认已进入购买界面）", fg="red")
        return

    ev = threading.Event()
    shop_job["event"] = ev
    threading.Thread(target=shop_loop, args=(ev, values), daemon=True).start()

    apply_shop_state()
    item, money, qty = values
    lbl_status.config(text=f"杂货店锁定：{shop_item_name()}（{item}）金额 {money} 数量 {qty}", fg="green")

def shop_disable():
    shop_stop()
    apply_shop_state()
    lbl_status.config(text="杂货店 已解除锁定（数值保持当前，不还原）", fg=FG_DIM)

def on_shop_click():
    if shop_job.get("event") is not None:
        threading.Thread(target=shop_disable, daemon=True).start()
    else:
        threading.Thread(target=shop_enable, daemon=True).start()

def on_shop_select(event=None):
    idx = shop_item_index()
    if idx < 0:
        return
    lbl_status.config(text=f"已选择 {SHOP_LIST[idx][0]}（{SHOP_LIST[idx][1]}）", fg=FG_DIM)
    # 锁定中换道具 → 立即按新道具重锁
    if shop_job.get("event") is not None:
        threading.Thread(target=shop_enable, daemon=True).start()

def on_shop_entry_change(event=None):
    """锁定状态下改金额/数量，自动按新值重锁（不用先点关闭再点锁定）"""
    if shop_job.get("event") is not None:
        threading.Thread(target=shop_enable, daemon=True).start()

# ---------- 商店 0 元购（普通开关） ----------
def toggle_shop_free():
    if not _need_link(True):
        return

    t0 = time.perf_counter()
    on = shop_free_state["on"]
    target = SHOP_FREE_OFF if on else SHOP_FREE_ON

    expr = SHOP_FREE_EXPR["lg" if is_leafgreen() else "fr"]
    addr = get_final_address(expr)
    if addr is None or not poke_hex(addr, tr_val(expr, target), 2):
        lbl_status.config(text="写入失败：商店 0 元购", fg="red")
        return

    shop_free_state["on"] = not on
    apply_shop_state()
    cost = (time.perf_counter() - t0) * 1000
    state_text = "已开启" if shop_free_state["on"] else "已关闭"
    lbl_status.config(text=f"商店 0 元购 {state_text}（{cost:.1f}ms）",
                      fg="green" if shop_free_state["on"] else FG_DIM)

def on_free_click():
    threading.Thread(target=toggle_shop_free, daemon=True).start()

# ---------- 遭遇定制（开关 / 锁定 / 单点） ----------
# 每个功能条目都登记成一条 ENC_ROWS 记录，里面存按钮/标签/状态，
# 所以可以同时摆在不同分页里，互不干扰
def enc_expr(item):
    """火红/叶绿地址不同时用 expr_lg（只在叶绿卡带上）；否则用 expr"""
    lg = item.get("expr_lg")
    if lg and is_leafgreen():
        return lg
    return item["expr"]

def enc_write(entry, value):
    """把 value 写到该条的地址；地址解析失败返回 False"""
    item = entry["item"]
    # 地址按当前卡带取：火红 expr / 叶绿 expr_lg
    expr = enc_expr(item)
    addr = get_final_address(expr)
    if addr is None:
        return False
    return poke_hex(addr, tr_val(expr, value), item.get("size"))

def enc_lock_loop(entry, stop_event, value):
    item = entry["item"]
    write_loop(lambda: [(enc_expr(item), value, item.get("size"))], stop_event)

def enc_stop(entry):
    ev = entry.get("job")
    if ev is not None:
        ev.set()                 # 只停回写，不写任何数值
        entry["job"] = None

def enc_stop_all():
    for entry in ENC_ROWS:
        enc_stop(entry)

def apply_enc_state(entry):
    """按钮文字=下一步动作；shot 型永远是“启用”；下拉型直接开关下拉"""
    item = entry["item"]
    kind = item.get("type", "toggle")
    lbl = entry["label"]
    linked = is_linked()

    if kind in ("select", "seq"):
        # requires="decrypt" 的行，要先点过解密才能选
        need_decrypt = entry["item"].get("requires") == "decrypt"
        usable = linked and (decrypt_done["done"] or not need_decrypt)
        entry["combo"].config(state=("normal" if entry["item"].get("search") else "readonly")
                             if usable else "disabled")
        lbl.config(foreground=FG_ACTIVE if entry["active"]
                   else item.get("color", FG_TEXT))
        return

    if kind == "level":
        entry["num"].config(state="normal" if linked else "disabled")
        entry["btn"].config(text="关闭" if entry["active"] else "开启",
                             state="normal" if linked else "disabled")
        lbl.config(foreground=FG_ACTIVE if entry["active"] else FG_TEXT)
        return

    btn = entry["btn"]
    if kind == "shot":
        btn.config(text="启用", state="normal" if linked else "disabled")
        lbl.config(foreground=item.get("color", FG_TEXT))
        return

    btn.config(text="关闭" if entry["active"] else "开启",
               state="normal" if linked else "disabled")
    lbl.config(foreground=FG_ACTIVE if entry["active"]
               else item.get("color", FG_TEXT))

def enc_make_row(parent, item):
    """造一行，按 type 决定右边是按钮、下拉还是输入框+按钮"""
    kind = item.get("type", "toggle")

    row = tk.Frame(parent, bg=BG_WIN)
    row.pack(fill="x", pady=1)

    lbl = tk.Label(row, text=item["name"], bg=BG_WIN,
                   fg=item.get("color", FG_TEXT),
                   font=FONT_UI, anchor="w")
    lbl.pack(side=tk.LEFT)

    # 有说明就在名字后面跟一个 ⓘ 徽章（抗锯齿图片），悬停出气泡
    if item.get("hint"):
        make_info_mark(row, item["hint"], padx=(4, 0))

    # 弹性空白，把右边的控件推到行尾
    tk.Frame(row, bg=BG_WIN).pack(side=tk.LEFT, fill="x", expand=True)

    entry = {"item": item, "label": lbl, "btn": None, "combo": None,
             "num": None, "active": False, "job": None}

    if kind in ("select", "seq"):
        names = [n for n, _ in item["options"]]
        combo = ttk.Combobox(row, values=names, state="disabled",
                             width=item.get("width", 8), height=24)
        combo.pack(side=tk.RIGHT)
        combo.bind("<<ComboboxSelected>>", lambda e: on_enc_select(entry))
        if item.get("search"):
            ENC_SEARCH.append((combo, names))
        entry["combo"] = combo

    elif kind == "level":
        limit = item.get("max", 100)
        btn = ttk.Button(row, text="开启", width=6, state="disabled",
                         style="Compact.TButton",
                         command=lambda: on_enc_level(entry))
        btn.pack(side=tk.RIGHT)
        num = ttk.Entry(row, width=4, justify="center", state="disabled")
        num.pack(side=tk.RIGHT, padx=(0, 4))

        def _num_fix(event=None, e=num, lim=limit):
            """输入超过上限就当场夹回来（和精灵编辑页的等级框一致）"""
            t = e.get().strip()
            if t.isdigit() and int(t) > lim:
                e.delete(0, tk.END)
                e.insert(0, str(lim))

        num.bind("<KeyRelease>", _num_fix)
        num.bind("<FocusOut>", _num_fix)
        entry["btn"] = btn
        entry["num"] = num

    else:
        idle_text = "启用" if kind == "shot" else "开启"
        btn = ttk.Button(row, text=idle_text, width=6, state="disabled",
                         style="Compact.TButton",
                         command=lambda: on_enc_click(entry))
        btn.pack(side=tk.RIGHT)
        entry["btn"] = btn

    ENC_ROWS.append(entry)
    return entry

def enc_place_grid(parent, items, cols=3):
    """把遭遇条目按列竖排（先填满一列再换列），行数自动算，不会丢条目"""
    box = tk.Frame(parent, bg=BG_WIN)
    box.pack(fill="x", padx=8, pady=(2, 4))
    for _c in range(cols):
        box.columnconfigure(_c, weight=1, uniform="encg")

    rows = max(1, -(-len(items) // cols))
    for i, it in enumerate(items):
        col = i // rows
        if col >= cols:
            break
        r = i % rows
        if it is None:          # 占位：只占格子不建行（用于留白对齐）
            continue
        padx = ((0, 10) if col == 0
                else ((10, 0) if col == cols - 1 else (5, 5)))
        cell = tk.Frame(box, bg=BG_WIN)
        cell.grid(row=r, column=col, sticky="ew", padx=padx, pady=1)
        enc_make_row(cell, it)
    return box

def on_enc_click(entry):
    threading.Thread(target=enc_do, args=(entry,), daemon=True).start()

def on_enc_select(entry):
    kind = entry["item"].get("type", "toggle")
    combo = entry["combo"]
    # 关键：在主线程把选择结果取下来。
    # make_searchable 会在同一个 <ComboboxSelected> 事件里还原完整列表，
    # 那时 current()/get() 会短暂变空，后台线程再去读就会读到空值（表现为「选了没反应」）。
    txt = combo.get()
    idx = combo.current()
    if kind == "seq":
        threading.Thread(target=enc_do_seq, args=(entry, idx), daemon=True).start()
    else:
        threading.Thread(target=enc_do_select, args=(entry, txt), daemon=True).start()

def on_enc_level(entry):
    threading.Thread(target=enc_do_level, args=(entry,), daemon=True).start()

def enc_write_raw(entry, hexstr):
    """按字节序列原样写入（不转小端），用于连续多字节"""
    item = entry["item"]
    addr = get_final_address(enc_expr(item))
    if addr is None:
        return False
    return send_tcp(f"pokeAbsolute 0x{addr:X} 0x{hexstr}", expect_reply=False) == "SUCCESS"

def enc_do_seq(entry, idx=None):
    """连续 N 字节统一写成同一个值；选「默认」= 写回原始字节"""
    if not _need_link(True):
        return

    item = entry["item"]
    if idx is None:
        idx = entry["combo"].current()
    if idx < 0:
        return

    label, val = item["options"][idx]
    count = item.get("count", 12)

    if val is None:
        payload = item["default"]      # 恢复原始
        is_default = True
    else:
        payload = val * count          # 同一个值重复 count 次
        is_default = False

    t0 = time.perf_counter()
    if not enc_write_raw(entry, payload):
        lbl_status.config(text=f"写入失败：{item['name']}", fg="red")
        return

    entry["active"] = not is_default
    apply_enc_state(entry)
    cost = (time.perf_counter() - t0) * 1000
    shown = "原始值" if is_default else f"{label}（{val}）×{count}"
    lbl_status.config(text=f"{item['name']} → {shown}（{cost:.1f}ms）",
                      fg="green" if entry["active"] else FG_DIM)


def enc_do_select(entry, txt=None):
    """下拉选完就写；选「默认」等于关闭"""
    if not is_linked():
        entry["label"].config(foreground=FG_TEXT)
        return

    item = entry["item"]
    # 按文本反查选项下标：可搜索下拉会把列表筛短，current() 会不可靠
    if txt is None:
        txt = entry["combo"].get()
    idx = next((i for i, (n, _) in enumerate(item["options"]) if n == txt), -1)
    if idx < 0:
        idx = entry["combo"].current()
    if idx < 0:
        return
    name, value = item["options"][idx]
    if value is None:            # 「无」：不写任何数值，只解除选择
        entry["active"] = False
        apply_enc_state(entry)
        lbl_status.config(text=f"{item['name']} → {name}（不修改数值）", fg=FG_DIM)
        return
    t0 = time.perf_counter()

    if not enc_write(entry, value):
        lbl_status.config(text=f"写入失败：{item['name']}", fg="red")
        return

    entry["active"] = value.upper() != str(item.get("default", "")).upper()
    apply_enc_state(entry)
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{item['name']} → {name}（{value}，{cost:.1f}ms）",
                      fg="green" if entry["active"] else FG_DIM)

def enc_do_level(entry):
    """输入 0 = 恢复默认 1C29；输入 1~100 = 写 21XX；已开启时点关闭也恢复默认"""
    if not _need_link(True):
        return

    item = entry["item"]
    t0 = time.perf_counter()

    if entry["active"]:
        target = item["default"]
        new_active = False
        state_text = "已关闭（恢复默认）"
    else:
        txt = entry["num"].get().strip()
        limit = item.get("max", 100)
        if not txt.isdigit() or int(txt) > limit:
            lbl_status.config(text=f"等级请输入 0~{limit}（0 = 恢复默认）", fg="red")
            return

        lvl = int(txt)
        if lvl == 0:
            target = item["default"]
            new_active = False
            state_text = "已恢复默认（输入 0）"
        else:
            # offset 默认 0；若实测发现差 1，把配置里的 "offset": -1 加上即可
            val = lvl + item.get("offset", 0)
            target = f"{item.get('prefix', '21')}{val:02X}"
            new_active = True
            state_text = f"已开启（{lvl} 级 → {target}）"

    if not enc_write(entry, target):
        lbl_status.config(text=f"写入失败：{item['name']}", fg="red")
        return

    entry["active"] = new_active
    apply_enc_state(entry)
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{item['name']} {state_text}（{cost:.1f}ms）",
                      fg="green" if new_active else FG_DIM)

def enc_do(entry):
    if not _need_link(True):
        return

    item = entry["item"]
    name = item["name"]
    kind = item.get("type", "toggle")
    t0 = time.perf_counter()

    # 单点：点几次发几次，不记录状态、不锁定
    if kind == "shot":
        value = item["value"]
        if not enc_write(entry, value):
            lbl_status.config(text=f"写入失败：{name}", fg="red")
            return
        cost = (time.perf_counter() - t0) * 1000
        lbl_status.config(text=f"{name} 已发送 {value}（{cost:.1f}ms）", fg="green")
        return

    # 锁定型：关闭 = 只停回写，不改内存
    if kind == "lock" and entry["active"]:
        enc_stop(entry)
        entry["active"] = False
        apply_enc_state(entry)
        lbl_status.config(text=f"{name} 已解除锁定（数值保持当前，不还原）", fg=FG_DIM)
        return

    target = item["value"] if kind == "lock" else (item["off"] if entry["active"] else item["on"])

    if not enc_write(entry, target):
        lbl_status.config(text=f"写入失败：{name}", fg="red")
        return

    entry["active"] = not entry["active"]

    if kind == "lock":
        ev = threading.Event()
        entry["job"] = ev
        threading.Thread(target=enc_lock_loop, args=(entry, ev, target), daemon=True).start()

    apply_enc_state(entry)
    cost = (time.perf_counter() - t0) * 1000
    state_text = "已开启" if entry["active"] else "已关闭"
    lbl_status.config(text=f"{name} {state_text}（{cost:.1f}ms）",
                      fg="green" if entry["active"] else FG_DIM)

# ---------- 锁定型功能（没有关值，持续回写） ----------
def lock_write_once(index):
    """把功能的所有地址写一遍，全部成功才返回 True"""
    plan, _bad = resolve_plan(active_patches(FEATURES[index]), "on")
    return plan is not None and write_plan(plan) is None

def lock_loop(index, stop_event):
    """开启期间每隔 LOCK_INTERVAL 秒回写一次，被游戏改掉也会立刻锁回来"""
    feat = FEATURES[index]
    write_loop(lambda: [(p["expr"], p["on"], p.get("size"))
                        for p in active_patches(feat)], stop_event)

def stop_lock(index):
    ev = lock_jobs.pop(index, None)
    if ev is not None:
        ev.set()          # 只通知线程退出，不写内存，数值保持现状

def stop_all_locks():
    for idx in list(lock_jobs.keys()):
        stop_lock(idx)
    teleport_stop()
    teleport_watch_stop()
    shop_stop()
    enc_stop_all()
    lock_stop_all()
    battle_stop_all()
    starter_stop_all_locks()        # 御三家两个开关的回写

def toggle_lock(index, t0=None):
    if t0 is None:
        t0 = time.perf_counter()
    feat = FEATURES[index]

    if feature_states.get(index):
        stop_lock(index)
        feature_states[index] = False
        apply_feature_state(index)
        lbl_status.config(text=f"{feat['name']} 已解除锁定（数值保持现状，不还原）", fg=FG_DIM)
        return

    if not lock_write_once(index):
        lbl_status.config(text=f"寻址失败: {feat['name']}（请确认游戏已加载）", fg="red")
        return

    ev = threading.Event()
    lock_jobs[index] = ev
    threading.Thread(target=lock_loop, args=(index, ev), daemon=True).start()

    feature_states[index] = True
    apply_feature_state(index)
    cost_ms = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{feat['name']} 锁定中（每 {int(LOCK_INTERVAL * 1000)}ms 回写，首写 {cost_ms:.1f}ms）", fg="green")

# ---------- 分页 ----------
# （名字, key, 是否需要先解密）
TAB_DEFS = [
    ("基础功能", "base", False),
    ("遭遇功能", "enc", False),
    ("对战功能", "battle", True),
    ("解密功能", "decrypt", True),
    ("背包修改", "bag", True),
    ("精灵事件", "event", True),
    ("精灵修改", "pokemon", True),
    ("E+卡复刻", "ecard", True),
]
TAB_LABELS = {}
TAB_PAGES = {}           # 在布局段填充
TAB_MIN_WIDTH = {"base": 580, "bag": 550, "battle": 650, "pokemon": 900, "decrypt": 700, "enc": 470, "ecard": 510}   # 背包 550、对战 650、解密 700、遭遇 470、E+卡 510（只有一排按钮）
TAB_MIN_HEIGHT = {"ecard": 200}    # E+卡页内容很少，单独给个小高度；其余页保持 320
current_tab = {"key": "base"}

def tab_blocked(key):
    """分页是否不可用：未解密，或者美版开 E+卡（日版专属）"""
    if key == "ecard" and is_us():
        return True
    for _n, k, locked in TAB_DEFS:
        if k == key and locked and not decrypt_done["done"]:
            return True
    return False


def refresh_tab_bar():
    """当前页高亮；未解密 / 美版不支持的分页显示为浅灰"""
    for _name, key, _locked in TAB_DEFS:
        lbl = TAB_LABELS.get(key)
        if lbl is None:
            continue
        active = (key == current_tab["key"])
        blocked = tab_blocked(key)
        lbl.config(bg="#EAF2FE" if active else BG_WIN,
                   fg="#2A6FDB" if active else ("#B9B9B9" if blocked else FG_DIM))

WIN_POS = {"x": None, "y": None, "w": 600}


def fit_window():
    """按当前页内容重新计算尺寸；窗口中心点保持不动"""
    root.update_idletasks()
    w = max(TAB_MIN_WIDTH.get(current_tab["key"], 600), root.winfo_reqwidth())
    h = min(max(TAB_MIN_HEIGHT.get(current_tab["key"], 320), root.winfo_reqheight()), 1050)
    if WIN_POS["x"] is None:
        root.geometry(f"{w}x{h}")
        return
    cx = WIN_POS["x"] + WIN_POS["w"] // 2
    top = WIN_POS["y"]
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    x = max(0, min(cx - w // 2, max(0, sw - w)))
    y = max(0, min(top, max(0, sh - h)))
    root.geometry(f"{w}x{h}+{x}+{y}")

def switch_tab(key):
    if key == "ecard" and is_us():
        lbl_status.config(text="E+卡复刻是日版专属功能，美版（BPRE/BPGE）无法使用", fg=FG_HINT)
        return

    for name, k, locked in TAB_DEFS:
        if k == key and locked and not decrypt_done["done"]:
            lbl_status.config(text=f"「{name}」需要先点「解密」才能使用", fg=FG_HINT)
            return

    for k, page in TAB_PAGES.items():
        if k != key:
            page.pack_forget()
    TAB_PAGES[key].pack(fill="both", expand=True)

    current_tab["key"] = key
    refresh_tab_bar()
    fit_window()

# ---------- 解密页：数值读写 ----------
def value_spec(key):
    for f in VALUE_FIELDS:
        if f["key"] == key:
            return f
    return None

def value_read(key):
    if not _need_link():
        return
    spec = value_spec(key)
    w = VALUE_WIDGETS.get(key)
    if spec is None or w is None:
        return

    addr = get_final_address(spec["expr"])
    data = read_raw(addr, spec["size"]) if addr is not None else None
    if data is None:
        lbl_status.config(text=f"{spec['label']}读取失败（地址不可读）", fg="red")
        return

    val = int.from_bytes(data, "little")
    w["entry"].config(state="normal")
    w["entry"].delete(0, tk.END)
    w["entry"].insert(0, str(val))
    lbl_status.config(text=f"{spec['label']}：{val}", fg=FG_DIM)

def value_write(key):
    if not _need_link():
        return
    spec = value_spec(key)
    w = VALUE_WIDGETS.get(key)
    if spec is None or w is None:
        return

    txt = w["entry"].get().strip()
    if not txt.isdigit():
        lbl_status.config(text=f"{spec['label']}请输入数字", fg="red")
        return

    val = min(int(txt), spec["max"])
    if str(val) != txt:
        w["entry"].delete(0, tk.END)
        w["entry"].insert(0, str(val))

    t0 = time.perf_counter()
    addr = get_final_address(spec["expr"])
    if addr is None or not poke_hex(addr, f"{val:X}", spec["size"]):
        lbl_status.config(text=f"{spec['label']}写入失败", fg="red")
        return
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{spec['label']}已写入 {val}（{cost:.1f}ms）", fg="green")

# ---------- 解密页：图鉴 ----------
def poke_raw(addr, hexstr):
    """按字节原样写入（不转小端），用于位标记"""
    return send_tcp(f"pokeAbsolute 0x{addr:X} 0x{hexstr}", expect_reply=False) == "SUCCESS"

# ---------- 图鉴读写（Gen3 位图） ----------
def dex_target(key):
    for t in DEX_TARGETS:
        if t["key"] == key:
            return t
    return None

def dex_read(key):
    """读某类标记的 52 字节原样数据；失败返回 None"""
    tgt = dex_target(key)
    addr = get_final_address(tgt["exprs"][0]) if tgt else None
    if addr is None:
        return None
    data = read_raw(addr, DEX_BYTES)
    if data is None or len(data) != DEX_BYTES:
        return None
    return data

def dex_write(key, data):
    """把 52 字节写到该目标的所有位置（“看见”有 3 处需同步）"""
    tgt = dex_target(key)
    if tgt is None or len(data) != DEX_BYTES:
        return False
    payload = data.hex().upper()
    for expr in tgt["exprs"]:
        addr = get_final_address(expr)
        if addr is None or not poke_raw(addr, payload):
            return False
    return True

def dex_bitmap_from_vars(vars_list):
    """386 个勾选状态 → 52 字节位图"""
    buf = bytearray(DEX_BYTES)
    for i, v in enumerate(vars_list):
        if v.get():
            buf[i >> 3] |= 1 << (i & 7)
    return bytes(buf)

def dex_vars_from_bitmap(data):
    """52 字节位图 → 386 个布尔值"""
    return [bool(data[i >> 3] & (1 << (i & 7))) for i in range(DEX_SPECIES_MAX)]

def dex_count(data):
    return sum(bin(b).count("1") for b in data)

# ---------- 玩家信息：一次性读取 ----------
def player_read_field(f):
    """读单个字段并格式化；失败返回 None"""
    kind = f["kind"]

    if kind == "text":
        addr = get_final_address(f["expr"])
        data = read_raw(addr, f["len"]) if addr is not None else None
        if data is None or len(data) != f["len"]:
            return None
        return char_text(data)

    if kind in ("u16", "u32"):
        size = 2 if kind == "u16" else 4
        addr = get_final_address(f["expr"])
        data = read_raw(addr, size) if addr is not None else None
        if data is None or len(data) != size:
            return None
        return str(int.from_bytes(data, "little"))

    # 时间：第一个是 2 字节的小时，后面是 1 字节的分/秒
    vals = []
    for i, e in enumerate(f["exprs"]):
        size = 2 if i == 0 else 1
        addr = get_final_address(e)
        data = read_raw(addr, size) if addr is not None else None
        if data is None or len(data) != size:
            return None
        vals.append(int.from_bytes(data, "little"))

    if kind == "hms2":
        return f"{vals[0]:02d}:{vals[1]:02d}"
    return f"{vals[0]:02d}:{vals[1]:02d}:{vals[2]:02d}"

def player_load_icon(value_hex):
    """按形象地址的字节值取图片（image/00.png 或 01.png）"""
    name = PLAYER_ICON_FILES.get(value_hex)
    if not name:
        return None
    path = os.path.join(ICON_DIR, name)
    if not os.path.exists(path):
        return None
    try:
        return tk.PhotoImage(file=path)
    except Exception:
        return None

# ---------- 精灵捕获总数（写入 4 字节） ----------
CAUGHT_TOTAL_EXPR = "[[main+041F8688]+49A0]+266B4"
CAUGHT_TOTAL_MAX = 0xFFFFFFFF


def player_write_caught():
    """写精灵捕获总数（u32），上限 4294967295 = FF FF FF FF"""
    if not _need_link():
        return

    txt = caught_entry.get().strip()
    if not txt.isdigit():
        lbl_status.config(text="精灵捕获总数：请输入数字", fg="red")
        return

    val = min(int(txt), CAUGHT_TOTAL_MAX)
    addr = get_final_address(CAUGHT_TOTAL_EXPR)
    if addr is None:
        lbl_status.config(text="精灵捕获总数 寻址失败", fg="red")
        return

    t0 = time.perf_counter()
    if not poke_hex(addr, "%08X" % val, 4):
        lbl_status.config(text="精灵捕获总数 写入失败", fg="red")
        return

    lbl = PLAYER_LABELS.get("caught_total")
    if lbl is not None:
        lbl.config(text=str(val), fg=FG_TEXT)
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(
        text=f"精灵捕获总数 已写入 {val}（0x{val:X}，4 字节，{cost:.1f}ms）",
        fg="green")


def player_read_all():
    """一次性读取全部玩家信息"""
    if not _need_link():
        return

    t0 = time.perf_counter()
    fails = 0
    for f in PLAYER_FIELDS:
        lbl = PLAYER_LABELS.get(f["key"])
        if lbl is None:
            continue
        val = player_read_field(f)
        if val is None:
            fails += 1
            lbl.config(text="--", fg="red")
        else:
            lbl.config(text=val, fg=FG_TEXT)

    player_read_face()

    # 捕获总数读数顺手填进右上角输入框，方便直接改
    try:
        ct = player_read_field({"kind": "u32", "expr": CAUGHT_TOTAL_EXPR})
        if ct is not None:
            _st = str(caught_entry.cget("state"))
            caught_entry.config(state="normal")
            caught_entry.delete(0, tk.END)
            caught_entry.insert(0, ct)
            caught_entry.config(state=_st)
    except Exception:
        pass

    cost = (time.perf_counter() - t0) * 1000
    if fails == 0:
        lbl_status.config(text=f"玩家信息已刷新（{len(PLAYER_FIELDS)} 项，{cost:.0f}ms）", fg="green")
    else:
        lbl_status.config(text=f"玩家信息已刷新，{fails} 项读取失败（{cost:.0f}ms）", fg="#C00000")

    # 形象图：读 1 字节判定 00 / 01
    addr = get_final_address(PLAYER_ICON_EXPR)
    data = read_raw(addr, 1) if addr is not None else None
    if data:
        key = f"{data[0]:02X}"
        img = player_load_icon(key)
        if img is not None:
            PLAYER_ICON["img"] = img          # 保引用，防被回收
            lbl_player_icon.config(image=img, text="")
        else:
            PLAYER_ICON["img"] = None
            lbl_player_icon.config(image="", text=f"无 {key}.png")
    else:
        PLAYER_ICON["img"] = None
        lbl_player_icon.config(image="", text="--")

def load_face_image(name):
    """从 image 目录读图片并缓存"""
    if name in _face_cache:
        return _face_cache[name]
    path = os.path.join(ICON_DIR, name)
    img = None
    if os.path.exists(path):
        try:
            img = tk.PhotoImage(file=path)
        except Exception:
            img = None
    _face_cache[name] = img
    return img

def player_read_face():
    """读形象字节，00/01 对应 image\00.png / 01.png"""
    lbl = PLAYER_FACE_LABEL
    if lbl is None or not is_linked():
        return

    if not us_addr_known(PLAYER_FACE_EXPR):
        lbl.config(image="", text="美版未映射", fg=FG_DIM)
        return

    addr = get_final_address(PLAYER_FACE_EXPR)
    data = read_raw(addr, 1) if addr is not None else None
    if data is None:
        lbl.config(image="", text="--", fg="red")
        return

    val = data[0]
    fname = PLAYER_FACE_FILES.get(val)
    if fname is None:
        lbl.config(image="", text=f"未知 {val:02X}", fg=FG_DIM)
        return

    img = load_face_image(fname)
    if img is None:
        lbl.config(image="", text=f"缺少 image/{fname}", fg="red")
        return

    lbl.config(image=img, text="", fg=FG_TEXT)

# ---------- 连续块读写（训练家） ----------
def block_read(idx):
    b = BLOCK_FEATURES[idx]
    addr = get_final_address(b["expr"])
    data = read_raw(addr, b["len"]) if addr is not None else None
    if data is None or len(data) != b["len"]:
        return None
    return data

def block_write_bytes(idx, data):
    b = BLOCK_FEATURES[idx]
    if len(data) != b["len"]:
        return False
    addr = get_final_address(b["expr"])
    if addr is None:
        return False
    return poke_raw(addr, data.hex().upper())

def block_apply(idx):
    """启用：一次性写入整块"""
    if not _need_link():
        return

    b = BLOCK_FEATURES[idx]
    t0 = time.perf_counter()
    if not block_write_bytes(idx, b["payload"]):
        lbl_status.config(text=f"{b['label']} 写入失败", fg="red")
        return

    back = block_read(idx)
    cost = (time.perf_counter() - t0) * 1000
    if back != b["payload"]:
        lbl_status.config(text=f"{b['label']} 已写入，但回读不一致", fg=FG_HINT)
        return
    lbl_status.config(text=f"{b['label']} 已写入 {b['len']} 字节（{cost:.1f}ms）", fg="green")

def block_export(idx):
    """备份：整块读出来存 .bin"""
    if not _need_link():
        return

    b = BLOCK_FEATURES[idx]
    data = block_read(idx)
    if data is None:
        lbl_status.config(text=f"{b['label']} 读取失败", fg="red")
        return

    manifest = {"app": APP_NAME, "key": b["key"], "label": b["label"],
                "len": b["len"], "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "sha1": _sha1_hex(data)}
    mjson = json.dumps(manifest, ensure_ascii=False).encode("utf-8")
    name = f"{b['key']}_" + time.strftime("%Y%m%d_%H%M%S") + ".bin"

    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        with open(os.path.join(BACKUP_DIR, name), "wb") as f:
            f.write(b"FRLGBLK1")
            f.write(struct.pack("<I", len(mjson)))
            f.write(mjson)
            f.write(data)
    except Exception as e:
        lbl_status.config(text=f"备份失败：{e}", fg="red")
        return

    lbl_status.config(text=f"{b['label']} 已备份 → backup/{name}", fg="green")

def block_import(idx):
    """恢复：选 .bin，校验后整块写回"""
    if not _need_link():
        return

    b = BLOCK_FEATURES[idx]
    os.makedirs(BACKUP_DIR, exist_ok=True)
    path = filedialog.askopenfilename(title=f"选择「{b['label']}」的备份",
                                      initialdir=BACKUP_DIR,
                                      filetypes=[("二进制备份", "*.bin"), ("所有文件", "*.*")])
    if not path:
        return

    try:
        with open(path, "rb") as f:
            blob = f.read()
    except Exception as e:
        lbl_status.config(text=f"恢复失败：{e}", fg="red")
        return

    if len(blob) < 12 or blob[:8] != b"FRLGBLK1":
        lbl_status.config(text="恢复失败：不是本工具的备份文件", fg="red")
        return

    mlen = struct.unpack_from("<I", blob, 8)[0]
    try:
        man = json.loads(blob[12:12 + mlen].decode("utf-8"))
    except Exception as e:
        lbl_status.config(text=f"恢复失败：清单损坏（{e}）", fg="red")
        return

    data = blob[12 + mlen:]
    if len(data) != b["len"]:
        lbl_status.config(text=f"恢复失败：长度不符（{len(data)}）", fg="red")
        return
    if _sha1_hex(data) != man.get("sha1"):
        lbl_status.config(text="恢复失败：SHA1 校验不通过", fg="red")
        return

    t0 = time.perf_counter()
    if not block_write_bytes(idx, data):
        lbl_status.config(text="恢复失败：写入出错", fg="red")
        return

    back = block_read(idx)
    cost = (time.perf_counter() - t0) * 1000
    if back != data:
        lbl_status.config(text="恢复完成，但回读不一致", fg=FG_HINT)
        return
    lbl_status.config(text=f"{b['label']} 已恢复 {b['len']} 字节（{cost:.1f}ms）", fg="green")

# ---------- 锁定型（持续回写） ----------
LOCK_ROWS = []

def lock_apply_state(entry):
    on = entry["job"] is not None
    entry["btn"].config(text="关闭" if on else "开启",
                        state="normal" if is_linked() else "disabled")
    entry["label"].config(foreground=FG_ACTIVE if on else FG_TEXT)

def resolve_item_patches(item):
    """把带 ver_expr 的条目换成当前版本对应的表达式（没写的原样返回）"""
    out = []
    for expr, val, size in item["patches"]:
        ve = item.get("ver_expr")
        if ve:
            expr = ve["lg" if is_leafgreen() else "fr"]
        out.append((expr, tr_val(expr, val), size))
    return out

def lock_do(entry):
    """开启：写一次后持续回写；关闭：只停线程，不改内存"""
    if not _need_link():
        return

    item = entry["item"]
    name = item["name"]

    if entry["job"] is not None:
        entry["job"].set()
        entry["job"] = None
        lock_apply_state(entry)
        lbl_status.config(text=f"{name} 已解除锁定（数值不还原）", fg=FG_DIM)
        return

    t0 = time.perf_counter()
    plan = []
    for expr, val, size in resolve_item_patches(item):
        addr = get_final_address(expr)
        if addr is None:
            lbl_status.config(text=f"寻址失败：{name}", fg="red")
            return
        plan.append((addr, val, size))

    for addr, val, size in plan:
        if not poke_hex(addr, val, size):
            lbl_status.config(text=f"写入失败：{name}", fg="red")
            return

    ev = threading.Event()
    entry["job"] = ev
    threading.Thread(target=lock_loop_entry, args=(entry, ev), daemon=True).start()

    lock_apply_state(entry)
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{name} 锁定中（{len(plan)} 处，每 {int(LOCK_INTERVAL * 1000)}ms 回写，首写 {cost:.1f}ms）", fg="green")

def lock_loop_entry(entry, ev):
    item = entry["item"]
    while not ev.is_set():
        for expr, val, size in resolve_item_patches(item):
            addr = get_final_address(expr)
            if addr is not None:
                poke_hex(addr, val, size)
        ev.wait(LOCK_INTERVAL)

def lock_stop_all():
    for e in LOCK_ROWS:
        if e["job"] is not None:
            e["job"].set()
            e["job"] = None
            lock_apply_state(e)

# ---------- 对战功能 ----------
BATTLE_ROWS = []        # {"item", "label", "btn", "buttons", "job", "active"}


def battle_apply_state():
    linked = is_linked()
    st = "normal" if linked else "disabled"
    for e in BATTLE_ROWS:
        kind = e["item"]["type"]
        lbl = e["label"]
        on = e["job"] is not None

        if kind == "pick":
            for b in e["buttons"]:
                b.config(state=st)
            if on and e["active"]:
                lbl.config(text=f"{e['item']['name']}（{e['active']}）", fg=FG_ACTIVE)
            else:
                lbl.config(text=e["item"]["name"], fg=FG_TEXT)
            continue

        if kind == "dropdown":
            e["combo"].config(state="readonly" if linked else "disabled")
            lbl.config(fg=FG_TEXT)
            continue

        btn = e["btn"]
        btn.config(state=st)
        if kind == "shot":
            btn.config(text="启用")
            lbl.config(fg=FG_TEXT)
        else:
            on = bool(e.get("active")) or e["job"] is not None
            btn.config(text="关闭" if on else "开启")
            lbl.config(fg=FG_ACTIVE if on else FG_TEXT)


def battle_stop_all():
    for e in BATTLE_ROWS:
        ev = e.get("job")
        if ev is not None:
            ev.set()
            e["job"] = None
        if e["item"]["type"] == "toggle":
            e["active"] = False
    battle_apply_state()


def battle_lock_loop(entry, ev):
    """lock 型：每 LOCK_INTERVAL 重新寻址回写（地址会随战斗变化）"""
    write_loop(lambda: battle_patches(entry["item"]), ev)


def battle_combo_loop(entry, ev):
    """组合功能：开启期间把 on 那几处一直回写"""
    write_loop(lambda: entry["item"]["on"], ev)


def battle_combo(entry):
    """组合功能（如秒杀）：启用写 on 并锁定，关闭写回 off"""
    if not _need_link():
        return

    item = entry["item"]
    name = item["name"]
    on = entry["job"] is None
    patches = item["on"] if on else item["off"]

    t0 = time.perf_counter()
    for expr, val, size in patches:
        a = get_final_address(expr)
        if a is None or not poke_hex(a, tr_val(expr, val), size):
            lbl_status.config(text=f"{name} 写入失败", fg="red")
            return

    if on:
        ev = threading.Event()
        entry["job"] = ev
        threading.Thread(target=battle_combo_loop, args=(entry, ev),
                         daemon=True).start()
    else:
        entry["job"].set()
        entry["job"] = None

    battle_apply_state()
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(
        text=f"{name} {'已启用' if on else '已关闭'}（{len(patches)} 处，{cost:.1f}ms）",
        fg=DECRYPT_GREEN if on else FG_DIM)


def battle_set_option(entry):
    """下拉型（如天气）：选中就写一次"""
    if not _need_link():
        return

    item = entry["item"]
    i = entry["combo"].current()
    if i < 0:
        return
    name, val = item["options"][i]

    addr = get_final_address(item["expr"])
    if addr is None:
        lbl_status.config(text=f"{item['name']} 寻址失败", fg="red")
        return

    t0 = time.perf_counter()
    if not poke_hex(addr, tr_val(item["expr"], val), 1):
        lbl_status.config(text=f"{item['name']} 写入失败", fg="red")
        return

    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{item['name']} → {name}（{val}，{cost:.1f}ms）",
                      fg=DECRYPT_GREEN)


def battle_patches(item):
    """patches 里可选第 4 项 ver：筛掉另一版本，返回 3 元组"""
    return [p[:3] for p in item.get("patches", ())
            if ver_ok(p[3] if len(p) > 3 else None)]


def battle_exprs(item):
    """单地址 expr，或按版本区分的 exprs_ver：返回当前版本要写的地址列表"""
    ver_list = item.get("exprs_ver")
    if not ver_list:
        return [item["expr"]]
    want = "lg" if is_leafgreen() else "fr"
    return [e for e, v in ver_list if v == want]


def battle_toggle_loop(entry, ev, val):
    item = entry["item"]
    size = item.get("size", 1)
    write_loop(lambda: [(e, val, size) for e in battle_exprs(item)], ev)


def battle_pick_loop(entry, ev, val):
    write_loop(lambda: [(e, val, 1) for e in entry["item"]["exprs"]], ev)


def battle_verify_worker(item):
    """单点写入后回读三次：确认写进去了没有、有没有被游戏立刻覆盖"""
    target = battle_patches(item)[0]
    expr, want, size = target
    samples = []
    addr = None
    for wait in (0.0, 0.15, 0.5):
        time.sleep(wait)
        data = None
        try:
            a = get_final_address(expr)
            if a is not None:
                addr = a
            data = read_raw(a, size) if a is not None else None
        except Exception:
            data = None
        samples.append("读失败" if data is None else data.hex().upper())
    ok = samples[-1].upper() == tr_val(expr, want).upper()
    at = "+" + expr.rsplit("+", 1)[-1] if addr is not None else "寻址失败"
    lbl_status.config(
        text=f"{item['name']} 回读{at}：" + " / ".join(samples)
             + ("（已写入）" if ok else "（被覆盖或未写入）"),
        fg=DECRYPT_GREEN if ok else "#C00000")


def battle_click(entry):
    """lock / shot 两种类型共用"""
    if not _need_link():
        return

    item = entry["item"]
    name = item["name"]

    if item["type"] == "shot":
        t0 = time.perf_counter()
        for expr, val, size in battle_patches(item):
            a = get_final_address(expr)
            if a is None or not poke_hex(a, tr_val(expr, val), size):
                lbl_status.config(text=f"{name} 写入失败", fg="red")
                return
        cost = (time.perf_counter() - t0) * 1000
        lbl_status.config(text=f"{name} 已发送（{cost:.1f}ms）", fg=DECRYPT_GREEN)
        if item.get("verify"):
            threading.Thread(target=battle_verify_worker, args=(item,),
                             daemon=True).start()
        return

    # lock 型：开着就关（只停回写）
    if entry["job"] is not None:
        entry["job"].set()
        entry["job"] = None
        battle_apply_state()
        lbl_status.config(text=f"{name} 已解除锁定（数值不还原）", fg=FG_DIM)
        return

    t0 = time.perf_counter()
    patches = battle_patches(item)
    for expr, val, size in patches:
        a = get_final_address(expr)
        if a is None or not poke_hex(a, tr_val(expr, val), size):
            lbl_status.config(text=f"{name} 写入失败", fg="red")
            return

    ev = threading.Event()
    entry["job"] = ev
    threading.Thread(target=battle_lock_loop, args=(entry, ev), daemon=True).start()
    battle_apply_state()
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(
        text=(f"{name} 锁定中（{len(patches)} 处，"
              f"每 {int(LOCK_INTERVAL * 1000)}ms 回写，首写 {cost:.1f}ms）"),
        fg=DECRYPT_GREEN)


def battle_toggle(entry):
    """toggle 型：ROM 补丁（+4AD0）只写一次；只有 RAM 值才持续回写"""
    if not _need_link():
        return

    item = entry["item"]
    name = item["name"]
    exprs = battle_exprs(item)
    rom = all(is_rom_patch(x) for x in exprs)
    on = not (bool(entry.get("active")) or entry["job"] is not None)
    val = item["on"] if on else item["off"]
    size = item.get("size", 1)

    t0 = time.perf_counter()
    for expr in exprs:
        a = get_final_address(expr)
        if a is None or not poke_hex(a, tr_val(expr, val), size):
            lbl_status.config(text=f"{name} 写入失败", fg="red")
            return

    entry["active"] = on
    if on and not rom:
        ev = threading.Event()
        entry["job"] = ev
        threading.Thread(target=battle_toggle_loop, args=(entry, ev, val),
                         daemon=True).start()
    elif entry["job"] is not None:
        entry["job"].set()
        entry["job"] = None

    battle_apply_state()
    cost = (time.perf_counter() - t0) * 1000
    tail = "只写一次" if rom else "回写锁定"
    lbl_status.config(
        text=f"{name} {'已开启' if on else '已关闭'}（{val}，{tail}，{cost:.1f}ms）",
        fg=DECRYPT_GREEN if on else FG_DIM)


def battle_pick(entry, label, val):
    """pick 型：选中就锁定该值；关闭（val=None）只停锁定"""
    if not _need_link():
        return

    item = entry["item"]
    name = item["name"]

    if val is None:
        if entry["job"] is not None:
            entry["job"].set()
            entry["job"] = None
        entry["active"] = None
        battle_apply_state()
        lbl_status.config(text=f"{name} 已关闭锁定", fg=FG_DIM)
        return

    t0 = time.perf_counter()
    for expr in item["exprs"]:
        a = get_final_address(expr)
        if a is None or not poke_hex(a, tr_val(expr, val), 1):
            lbl_status.config(text=f"{name} 写入失败", fg="red")
            return

    if entry["job"] is not None:
        entry["job"].set()          # 换选项：先停旧循环
    ev = threading.Event()
    entry["job"] = ev
    entry["active"] = label
    threading.Thread(target=battle_pick_loop, args=(entry, ev, val),
                     daemon=True).start()
    battle_apply_state()
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{name} → {label}（{val}，锁定中，{cost:.1f}ms）",
                      fg=DECRYPT_GREEN)


def build_battle_group(parent, title, items):
    """一栏：标题 + 若干行（锁定 / 单点 / 开关 / 多选）"""
    frame = make_group(parent, title)
    box = tk.Frame(frame.inner, bg=BG_WIN)
    box.pack(fill="x", padx=8, pady=(2, 5))

    for it in items:
        row = tk.Frame(box, bg=BG_WIN)
        row.pack(fill="x", pady=2)
        row.columnconfigure(0, weight=1)

        lbl = tk.Label(row, text=it["name"], bg=BG_WIN, fg=FG_TEXT,
                       font=FONT_UI, anchor="w")
        lbl.grid(row=0, column=0, sticky="w")

        entry = {"item": it, "label": lbl, "btn": None, "buttons": None,
                 "job": None, "active": None}

        if it["type"] == "pick":
            wrap = tk.Frame(row, bg=BG_WIN)
            wrap.grid(row=0, column=1, sticky="e")
            entry["buttons"] = []
            for label, val in it["options"]:
                b = ttk.Button(wrap, text=label, width=4, state="disabled",
                               style="Compact.TButton")
                b.pack(side=tk.LEFT, padx=(3, 0))
                b.config(command=lambda l=label, v=val, e=entry:
                         threading.Thread(target=battle_pick,
                                          args=(e, l, v), daemon=True).start())
                entry["buttons"].append(b)
            BATTLE_ROWS.append(entry)
            DEX_BUTTONS.extend(entry["buttons"])
            continue

        if it["type"] == "dropdown":
            combo = ttk.Combobox(row, values=[n for n, _ in it["options"]],
                                 state="disabled", width=9, justify="center")
            combo.grid(row=0, column=1, sticky="e")
            combo.bind("<<ComboboxSelected>>",
                       lambda e, en=entry: threading.Thread(
                           target=battle_set_option, args=(en,),
                           daemon=True).start())
            entry["combo"] = combo
            BATTLE_ROWS.append(entry)
            continue

        btn = ttk.Button(row, text=("启用" if it["type"] == "shot" else "开启"),
                         width=6, state="disabled", style="Compact.TButton")
        btn.grid(row=0, column=1, sticky="e")
        entry["btn"] = btn
        handler = {"toggle": battle_toggle, "combo": battle_combo}.get(
            it["type"], battle_click)
        btn.config(command=lambda e=entry, h=handler:
                   threading.Thread(target=h, args=(e,), daemon=True).start())
        BATTLE_ROWS.append(entry)
        DEX_BUTTONS.append(btn)

    return frame

# ---------- 对战精灵信息（每只 0x58 字节） ----------
BATTLE_MON_UI = {}
BATTLE_MON_GROUPS = {}
BATTLE_HP_MAX = 256
BATTLE_COMBO_W = 145      # 招式 / 状态下拉框宽度（像素）


def battle_mon_read(key):
    """一次 peek 读完整块，填满当前这一页"""
    if not _need_link():
        return
    spec = BATTLE_MON_UI.get(key)
    if spec is None:
        return

    t0 = time.perf_counter()
    addr = get_final_address(spec["base"])
    data = read_raw(addr, BATTLE_MON_STRIDE) if addr is not None else None
    if data is None or len(data) < BATTLE_MON_STRIDE:
        lbl_status.config(text=f"{spec['label']} 读取失败", fg="red")
        return

    def u(off, size):
        return int.from_bytes(data[off:off + size], "little")

    sid = u(0x00, 2)
    v = spec["vals"]
    v["species"].config(text=mon_name(sid) if sid else "（空）")
    v["nick"].config(text=char_text(data[0x30:0x3A]))
    v["pid"].config(text=f"{u(0x48, 4):08X}")
    v["level"].config(text=str(data[0x2A]))
    v["atk"].config(text=str(u(0x02, 2)))
    v["def"].config(text=str(u(0x04, 2)))
    v["speed"].config(text=str(u(0x06, 2)))
    v["spatk"].config(text=str(u(0x08, 2)))
    v["spdef"].config(text=str(u(0x0A, 2)))

    spec["hp"].config(state="normal")
    spec["hp"].delete(0, tk.END)
    spec["hp"].insert(0, str(u(0x28, 2)))

    for i in range(4):
        mid = u(0x0C + i * 2, 2)
        combo = spec["moves"][i]
        j = MOVE_INDEX.get(f"{mid:04X}")
        if mid == 0:
            combo.current(0)
        elif j is None:
            combo.set(f"未知{mid:04X}")
        else:
            combo.current(j + 1)

    for i in range(4):
        e = spec["pp"][i]
        e.config(state="normal")
        e.delete(0, tk.END)
        e.insert(0, str(data[0x24 + i]))

    hx = f"{data[0x4C]:02X}"
    idx = next((i for i, (_, s) in enumerate(BATTLE_MON_STATUS) if s == hx), -1)
    if idx >= 0:
        spec["status"].current(idx)
    else:
        spec["status"].set(f"未知 {hx}")

    battle_mon_apply_state()
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{spec['label']} 已读取（{cost:.1f}ms）",
                      fg=DECRYPT_GREEN)


def battle_mon_write_hp(key):
    """HP：输入 0~256，写 +0x28 的 2 字节"""
    if not _need_link():
        return
    spec = BATTLE_MON_UI.get(key)
    if spec is None:
        return

    txt = spec["hp"].get().strip()
    if not txt.isdigit():
        lbl_status.config(text="HP 请填数字", fg="red")
        return
    val = min(int(txt), BATTLE_HP_MAX)

    addr = get_final_address(spec["base"])
    if addr is None:
        lbl_status.config(text=f"{spec['label']} 寻址失败", fg="red")
        return

    t0 = time.perf_counter()
    if not poke_hex(addr + 0x28, f"{val:X}", 2):
        lbl_status.config(text=f"{spec['label']} 写入 HP 失败", fg="red")
        return

    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{spec['label']} HP 已写入 {val}（{cost:.1f}ms）",
                      fg=DECRYPT_GREEN)


def battle_mon_set_move(key, i):
    """招式下拉：选中就写这一格的 2 字节招式 ID"""
    if not _need_link():
        return
    spec = BATTLE_MON_UI.get(key)
    if spec is None:
        return

    j = spec["moves"][i].current()
    if j < 0:
        return
    if j == 0:
        hx, name = "0000", "（无）"
    else:
        hx, name = MOVE_LIST[j - 1]

    addr = get_final_address(spec["base"])
    if addr is None:
        lbl_status.config(text=f"{spec['label']} 寻址失败", fg="red")
        return

    t0 = time.perf_counter()
    if not poke_hex(addr + 0x0C + i * 2, hx, 2):
        lbl_status.config(text=f"{spec['label']} 招式写入失败", fg="red")
        return

    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(
        text=f"{spec['label']} 招式 {i + 1} → {name}（{hx}，{cost:.1f}ms）",
        fg=DECRYPT_GREEN)


def battle_mon_write_pp(key):
    """四个 PP 连着写（+0x24..+0x27）"""
    if not _need_link():
        return
    spec = BATTLE_MON_UI.get(key)
    if spec is None:
        return

    vals = []
    for e in spec["pp"]:
        t = e.get().strip()
        if t == "":
            vals.append(0)
        elif t.isdigit():
            vals.append(min(int(t), 40))
        else:
            lbl_status.config(text="PP 只能是数字", fg="red")
            return

    addr = get_final_address(spec["base"])
    if addr is None:
        lbl_status.config(text=f"{spec['label']} 寻址失败", fg="red")
        return

    t0 = time.perf_counter()
    payload = "".join(f"{val:02X}" for val in vals)
    if not poke_raw(addr + 0x24, payload):
        lbl_status.config(text=f"{spec['label']} 写入 PP 失败", fg="red")
        return

    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(
        text=f"{spec['label']} PP 已写入 {'/'.join(str(val) for val in vals)}（{cost:.1f}ms）",
        fg=DECRYPT_GREEN)


def battle_mon_set_status(key):
    """下拉选异常状态：单次写入，不做锁定"""
    if not _need_link():
        return
    spec = BATTLE_MON_UI.get(key)
    if spec is None:
        return

    i = spec["status"].current()
    if i < 0:
        return
    name, hx = BATTLE_MON_STATUS[i]

    addr = get_final_address(spec["base"])
    if addr is None:
        lbl_status.config(text=f"{spec['label']} 寻址失败", fg="red")
        return

    t0 = time.perf_counter()
    if not poke_hex(addr + 0x4C, hx, 1):
        lbl_status.config(text=f"{spec['label']} 状态写入失败", fg="red")
        return

    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{spec['label']} 异常状态 → {name}（{hx}，{cost:.1f}ms）",
                      fg=DECRYPT_GREEN)


def battle_mon_apply_state():
    linked = is_linked()
    st = "normal" if linked else "disabled"
    for spec in BATTLE_MON_UI.values():
        spec["refresh"].config(state=st)
        spec["hp_write"].config(state=st)
        spec["hp"].config(state=st)
        spec["pp_write"].config(state=st)
        for e in spec["pp"]:
            e.config(state=st)
        for combo in spec["moves"]:
            combo.config(state="readonly" if linked else "disabled")
        spec["status"].config(state="readonly" if linked else "disabled")


def clamp_num(entry, limit):
    """输入超过上限时直接压到上限（例如 PP 输 99 → 40）"""
    txt = entry.get().strip()
    if txt.isdigit() and int(txt) > limit:
        entry.delete(0, tk.END)
        entry.insert(0, str(limit))


def build_mon_page(parent, cfg):
    """一页：某只精灵的全部信息（读取按钮在分组的分页行上）"""
    key = cfg["key"]

    grid = tk.Frame(parent, bg=BG_WIN)
    grid.pack(fill="x")
    grid.columnconfigure(1, weight=1)

    spec = {"key": key, "label": cfg["label"], "base": cfg["base"],
            "vals": {}, "moves": [], "pp": [], "hp": None, "hp_write": None,
            "refresh": None, "pp_write": None, "status": None}

    def kv(r, c, text, field):
        pad_l = (16, 4) if c == 2 else (0, 4)
        tk.Label(grid, text=text, bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
                 anchor="w").grid(row=r, column=c, sticky="w", padx=pad_l, pady=1)
        lbl = tk.Label(grid, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                       anchor="w")
        lbl.grid(row=r, column=c + 1, sticky="w", padx=(0, 10), pady=1)
        spec["vals"][field] = lbl

    # 第 0 行：昵称（左）+ 精灵（右）
    kv(0, 0, "昵称", "nick")
    kv(0, 2, "精灵", "species")
    # 第 1 行：PID + 等级
    kv(1, 0, "PID", "pid")
    kv(1, 2, "等级", "level")

    # 第 2 行：HP（输入框 + 写入）+ 攻击
    tk.Label(grid, text="HP", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
             anchor="w").grid(row=2, column=0, sticky="w", padx=(0, 4), pady=1)
    hp_box = tk.Frame(grid, bg=BG_WIN)
    hp_box.grid(row=2, column=1, sticky="w", pady=1)
    hp_entry = ttk.Entry(
        hp_box, width=6, justify="center", state="disabled", validate="key",
        validatecommand=(root.register(
            lambda s: s == "" or (s.isdigit() and len(s) <= 3)), "%P"))
    hp_entry.pack(side=tk.LEFT)
    hp_entry.bind("<KeyRelease>", lambda e, w=hp_entry: clamp_num(w, BATTLE_HP_MAX))
    hp_entry.bind("<FocusOut>", lambda e, w=hp_entry: clamp_num(w, BATTLE_HP_MAX))
    hp_btn = ttk.Button(
        hp_box, text="写入", width=4, state="disabled", style="Compact.TButton",
        command=lambda: threading.Thread(target=battle_mon_write_hp,
                                         args=(key,), daemon=True).start())
    hp_btn.pack(side=tk.LEFT, padx=(4, 0))
    spec["hp"] = hp_entry
    spec["hp_write"] = hp_btn
    kv(2, 2, "攻击", "atk")

    # 第 3 行：防御 + 速度
    kv(3, 0, "防御", "def")
    kv(3, 2, "速度", "speed")
    # 第 4 行：特攻 + 特防
    kv(4, 0, "特攻", "spatk")
    kv(4, 2, "特防", "spdef")

    # 第 5~8 行：招式 + 各自 PP（第 8 行带「写入」）
    vcmd_pp = (root.register(
        lambda s: s == "" or (s.isdigit() and len(s) <= 3)), "%P")
    for i in range(4):
        r = 5 + i
        tk.Label(grid, text=f"招式 {i + 1}", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
                 anchor="w").grid(row=r, column=0, sticky="w", padx=(0, 4), pady=1)

        holder = tk.Frame(grid, bg=BG_WIN, width=BATTLE_COMBO_W, height=23)
        holder.pack_propagate(False)
        combo = ttk.Combobox(holder, values=MOVE_VALUES, state="disabled", width=8)
        combo.pack(fill="both", expand=True)
        holder.grid(row=r, column=1, columnspan=2, sticky="w", pady=1)
        combo.bind("<<ComboboxSelected>>",
                   lambda e, i=i, k=key: threading.Thread(
                       target=battle_mon_set_move, args=(k, i), daemon=True).start())
        spec["moves"].append(combo)

        pp_box = tk.Frame(grid, bg=BG_WIN)
        pp_box.grid(row=r, column=3, sticky="e", padx=(4, 0), pady=1)
        tk.Label(pp_box, text="PP", bg=BG_WIN, fg=FG_DIM, font=FONT_UI).pack(
            side=tk.LEFT, padx=(0, 2))
        e = ttk.Entry(pp_box, width=5, justify="center", state="disabled",
                      validate="key", validatecommand=vcmd_pp)
        e.pack(side=tk.LEFT)
        e.bind("<KeyRelease>", lambda ev, w=e: clamp_num(w, 40))
        e.bind("<FocusOut>", lambda ev, w=e: clamp_num(w, 40))
        spec["pp"].append(e)

    # 第 9 行：异常状态 + PP 写入
    tk.Label(grid, text="状态", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
             anchor="w").grid(row=9, column=0, sticky="w", padx=(0, 4), pady=1)
    holder = tk.Frame(grid, bg=BG_WIN, width=BATTLE_COMBO_W, height=23)
    holder.pack_propagate(False)
    combo = ttk.Combobox(holder, values=[n for n, _ in BATTLE_MON_STATUS],
                         state="disabled", width=8, justify="center")
    combo.pack(fill="both", expand=True)
    holder.grid(row=9, column=1, columnspan=2, sticky="w", pady=1)
    combo.bind("<<ComboboxSelected>>",
               lambda e: threading.Thread(target=battle_mon_set_status,
                                          args=(key,), daemon=True).start())
    spec["status"] = combo

    pw = ttk.Button(grid, text="写入", width=4, state="disabled",
                    style="Compact.TButton",
                    command=lambda: threading.Thread(target=battle_mon_write_pp,
                                                     args=(key,), daemon=True).start())
    pw.grid(row=9, column=3, sticky="e", pady=1)
    spec["pp_write"] = pw

    BATTLE_MON_UI[key] = spec
    return spec


def build_mon_group(parent, side):
    """一栏：分页标签 + 右侧「读取」；读取只作用于当前这一页"""
    frame = make_group(parent, side["label"])

    box = tk.Frame(frame.inner, bg=BG_WIN)
    box.pack(fill="x", padx=8, pady=(1, 6))

    tabs = tk.Frame(box, bg=BG_WIN)
    tabs.pack(fill="x", pady=(0, 3))

    def read_current():
        i = BATTLE_MON_GROUPS[side["key"]]["page"]
        battle_mon_read(side["blocks"][i]["key"])

    btn = ttk.Button(tabs, text="读取", width=6, state="disabled",
                     style="Compact.TButton",
                     command=lambda: threading.Thread(target=read_current,
                                                      daemon=True).start())
    btn.pack(side=tk.RIGHT)

    stack = tk.Frame(box, bg=BG_WIN)
    stack.pack(fill="x")

    pages = []
    labels = []
    for blk in side["blocks"]:
        page = tk.Frame(stack, bg=BG_WIN)
        build_mon_page(page, blk)
        BATTLE_MON_UI[blk["key"]]["refresh"] = btn
        pages.append(page)

    def show(i):
        for k, pg in enumerate(pages):
            if k == i:
                pg.pack(fill="x")
            else:
                pg.pack_forget()
        for k, lb in enumerate(labels):
            act = (k == i)
            lb.config(bg="#EAF2FE" if act else BG_WIN,
                      fg="#2A6FDB" if act else FG_DIM)
        BATTLE_MON_GROUPS[side["key"]]["page"] = i

    for i, blk in enumerate(side["blocks"]):
        lb = tk.Label(tabs, text=blk["label"], bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
                      padx=6, pady=2, cursor="hand2")
        lb.pack(side=tk.LEFT, padx=(0, 2))
        lb.bind("<Button-1>", lambda e, n=i: show(n))
        labels.append(lb)

    BATTLE_MON_GROUPS[side["key"]] = {"show": show, "labels": labels,
                                     "pages": pages, "page": 0}
    show(0)
    return frame


# ---------- 训练家队伍：Gen3 解密 ----------
PARTY_UI = {"win": None, "rows": [], "raw": {}, "names": {}}


def gen3_decrypt(raw):
    """解密 0x20~0x4F 的 48 字节：先异或，再按「字段是否合理」挑块序"""
    ek = bytearray(raw)
    if len(ek) < 0x50:
        return bytes(ek), False

    pid = int.from_bytes(ek[0:4], "little")
    otid = int.from_bytes(ek[4:8], "little")
    key = pid ^ otid

    for i in range(12):
        off = 0x20 + i * 4
        w = int.from_bytes(ek[off:off + 4], "little") ^ key
        ek[off:off + 4] = w.to_bytes(4, "little")

    src = bytes(ek[0x20:0x50])
    if not any(src):                 # 空槽位
        return bytes(ek), True

    order = BLOCK_ORDER[pid % 24]
    out = bytearray(48)
    for i in range(4):
        out[i * 12:(i + 1) * 12] = src[order[i] * 12:(order[i] + 1) * 12]
    ek[0x20:0x50] = out

    g = out[0:12]
    sp = g[0] | (g[1] << 8)
    ok = (1 <= sp <= 411) and (int.from_bytes(g[4:8], "little") < 1600000)
    return bytes(ek), ok


def gen3_summary(ek):
    """解密后的数据 → 展示用字段"""
    pid = int.from_bytes(ek[0:4], "little")
    species = int.from_bytes(ek[0x20:0x22], "little")
    if species == 0:
        return {"empty": True}

    stats = [int.from_bytes(ek[o:o + 2], "little")
             for o in (0x58, 0x5A, 0x5C, 0x60, 0x62, 0x5E)]   # HP 攻 防 特攻 特防 速
    moves = [int.from_bytes(ek[0x2C + i * 2:0x2E + i * 2], "little")
             for i in range(4)]
    iv32 = int.from_bytes(ek[0x48:0x4C], "little")
    otid = int.from_bytes(ek[4:8], "little")
    shiny = ((pid >> 16) ^ (pid & 0xFFFF)
             ^ (otid >> 16) ^ (otid & 0xFFFF)) < 8
    nick = char_text(ek[8:0x12])

    return {
        "empty": False,
        "sid": species,
        "nick": nick,
        "species": mon_name(species),
        "level": ek[0x54],
        "stats": stats,                 # HP 攻 防 速 特攻 特防
        "moves": moves,
        "nature": NATURE_NAMES[pid % 25],
        "ability": 2 if (iv32 >> 31) & 1 else 1,
        "ability_name": ability_name(species, (iv32 >> 31) & 1),
        "shiny": shiny,
    }


PARTY_ICON_DIRS = [
    os.path.join(BASE_DIR, "image", "Normal"),
    os.path.join(BASE_DIR, "image", "img", "Normal"),
    os.path.join(BASE_DIR, "image", "dex", "Normal"),
    os.path.join(BASE_DIR, "img", "Normal"),
]
PARTY_ICON_FALLBACK = [
    os.path.join(BASE_DIR, "image", "img", "pmicon"),
    os.path.join(BASE_DIR, "image", "pmicon"),
    os.path.join(BASE_DIR, "img", "pmicon"),
]
PARTY_SHINY_DIRS = [
    os.path.join(BASE_DIR, "image", "Shiny"),
    os.path.join(BASE_DIR, "image", "img", "Shiny"),
    os.path.join(BASE_DIR, "image", "dex", "Shiny"),
    os.path.join(BASE_DIR, "img", "Shiny"),
]
_PARTY_ICONS = {}


def party_sprite(species, shiny=False, size=64, suffix=""):
    """精灵图：闪光优找 Shiny，再退回 Normal / pmicon；suffix 为形态变体后缀"""
    key = (species, bool(shiny), size, suffix)
    if key in _PARTY_ICONS:
        return _PARTY_ICONS[key]
    img = None
    name = f"{species}{suffix}.png"
    dirs = (PARTY_SHINY_DIRS if shiny else []) + PARTY_ICON_DIRS + PARTY_ICON_FALLBACK
    for folder in dirs:
        path = os.path.join(folder, name)
        if os.path.exists(path):
            img = load_icon_exact(path, size)
            if img is not None:
                break
    _PARTY_ICONS[key] = img
    return img


def compose_icon(base, item, margin=1):
    """把 item 按透明通道叠到 base 右下角（不会出现灰底方块）"""
    if base is None:
        return None
    if item is None:
        return base
    bw, bh = base.width(), base.height()
    out = tk.PhotoImage(width=bw, height=bh)
    out.tk.call(out, "copy", base, "-to", 0, 0)
    x = max(0, bw - item.width() - margin)
    y = max(0, bh - item.height() - margin)
    try:
        out.tk.call(out, "copy", item, "-to", x, y,
                    "-compositingrule", "overlay")
    except tk.TclError:
        out.tk.call(out, "copy", item, "-to", x, y)
    return out


def party_show(i, ek):
    row = PARTY_UI["rows"][i]
    info = gen3_summary(ek)

    if info["empty"]:
        row["lv"].config(text="-")
        row["nature"].config(text="-")
        row["name"].config(text="-")
        row["ability"].config(text="-")
        for k in range(6):
            row["stats"][k].config(text="-")
        for k in range(4):
            row["moves"][k].config(text="-")
        row["btn"].config(state="disabled")
        row["icon"].config(image="", text="")
        PARTY_UI["names"].pop(i, None)
        return

    row["lv"].config(text=str(info["level"]))
    row["nature"].config(text=info["nature"])
    row["name"].config(text=info["species"])      # 精灵中文名（不是昵称）
    row["ability"].config(text=info["ability_name"])

    for k in range(6):
        row["stats"][k].config(text=str(info["stats"][k]))
    for k in range(4):
        row["moves"][k].config(
            text=(move_name(info["moves"][k]) if info["moves"][k] else "-"))
    row["btn"].config(state="normal")
    sprite = party_sprite(info["sid"], info.get("shiny", False))
    if sprite is None:
        row["icon"].config(image="", text="")
    else:
        row["icon"].config(image=sprite, text="")
    PARTY_UI["names"][i] = info["species"]


def party_read():
    if not _need_link():
        return
    if PARTY_UI["win"] is None:
        return

    t0 = time.perf_counter()
    base = get_final_address(PARTY_BASE)
    if base is None:
        lbl_status.config(text="训练家队伍 寻址失败", fg="red")
        return

    got = 0
    for i in range(PARTY_COUNT):
        raw = read_raw(base + i * PARTY_STRIDE, PARTY_STRIDE)
        if raw is None or len(raw) < PARTY_STRIDE:
            continue
        got += 1
        ek, _ok = gen3_decrypt(raw)
        PARTY_UI["raw"][i] = raw[:0x50]
        party_show(i, ek)

    cost = (time.perf_counter() - t0) * 1000
    if got == 0:
        lbl_status.config(text="训练家队伍读取失败（一只也没读到）", fg="red")
    else:
        lbl_status.config(
            text=f"训练家队伍已读取 {got}/{PARTY_COUNT} 只（{cost:.1f}ms）",
            fg=DECRYPT_GREEN)


def party_export(i):
    raw = PARTY_UI["raw"].get(i)
    if not raw:
        return
    name = PARTY_UI["names"].get(i) or f"slot{i + 1}"
    path = filedialog.asksaveasfilename(
        parent=PARTY_UI["win"], title="导出 pk3", defaultextension=".pk3",
        initialfile=f"{name}.pk3",
        filetypes=[("PK3 文件", "*.pk3"), ("所有文件", "*.*")])
    if not path:
        return
    try:
        with open(path, "wb") as f:
            f.write(raw)
        lbl_status.config(text=f"已导出 {path}", fg=DECRYPT_GREEN)
    except Exception as e:
        ui_error("导出失败", str(e))


def center_over_root(win, w=None, h=None):
    """把子窗口摆到主窗口正中间；超出屏幕就往回收"""
    root.update_idletasks()
    if w is None:
        w = win.winfo_reqwidth()
    if h is None:
        h = win.winfo_reqheight()
    x = root.winfo_rootx() + (root.winfo_width() - w) // 2
    y = root.winfo_rooty() + (root.winfo_height() - h) // 2
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    x = max(0, min(x, sw - w))
    y = max(0, min(y, sh - h))
    win.geometry("%dx%d+%d+%d" % (w, h, x, y))


_UI_THREAD = threading.main_thread()


def _wrap_for(text):
    """弹窗换行宽度＝最长那一行的实际宽度（封顶 420）：
    短句就不会白撑一大块，长句才折成多行。"""
    try:
        widest = max((FONT_UI.measure(ln) for ln in str(text).split("\n")), default=0)
    except Exception:
        widest = 360
    return max(160, min(widest + 2, 420))


def _ui_dialog(title, text, ask=False):
    """自绘模态对话框：居中于主窗口，按 Esc 取消 / 回车确定"""
    win = tk.Toplevel(root)
    win._no_fit = True      # 尺寸按文本自己算，别被 _fit_toplevel 拉回 320×200
    win.title(title)
    win.configure(bg=BG_WIN)
    win.transient(root)
    win.withdraw()
    win.resizable(False, False)

    tk.Label(win, text=text, bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
             justify="left", anchor="w", wraplength=_wrap_for(text)).pack(
        padx=16, pady=(12, 8))

    row = tk.Frame(win, bg=BG_WIN)
    row.pack(pady=(0, 12))
    box = {"ok": False}

    def do_ok(event=None):
        box["ok"] = True
        win.destroy()

    def do_cancel(event=None):
        win.destroy()

    ttk.Button(row, text="确定", width=8, style="Compact.TButton",
               command=do_ok).pack(side=tk.LEFT, padx=4)
    if ask:
        ttk.Button(row, text="取消", width=8, style="Compact.TButton",
                   command=do_cancel).pack(side=tk.LEFT, padx=4)

    win.bind("<Return>", do_ok)
    win.bind("<Escape>", do_cancel)
    win.update_idletasks()
    center_over_root(win)
    win.deiconify()
    win.grab_set()
    win.wait_window()
    return box["ok"]


def _ui_call(fn):
    if threading.current_thread() is _UI_THREAD:
        fn()
    else:
        root.after(0, fn)


def ui_info(title, text):
    """信息/警告/错误共用同一个对话框，只是保留三个名字方便调用"""
    _ui_call(lambda: _ui_dialog(title, text))


ui_warn = ui_info
ui_error = ui_info


def ui_ask(title, text):
    if threading.current_thread() is not _UI_THREAD:
        return messagebox.askyesno(title, text)
    return _ui_dialog(title, text, ask=True)


# 训练家队伍弹窗：各列字符宽度（英文名字/特性/招式明显更长）
_PARTY_COL_W = {
    "zh": {"nature": 8, "name": 8, "ability": 8, "move": 8},
    "ja": {"nature": 10, "name": 10, "ability": 12, "move": 14},
    "en": {"nature": 9, "name": 11, "ability": 13, "move": 14},
}


def _party_widths():
    return _PARTY_COL_W.get(LANG) or _PARTY_COL_W["zh"]


def _tune_party():
    """按语言给队伍弹窗的各列定宽；窗口开着就顺手重排一次"""
    rows = (globals().get("PARTY_UI") or {}).get("rows") or []
    if not rows:
        return
    w = _party_widths()
    try:
        for r in rows:
            r["nature"].configure(width=w["nature"])
            r["name"].configure(width=w["name"])
            r["ability"].configure(width=w["ability"])
            for mv in r["moves"]:
                mv.configure(width=w["move"])
        win = PARTY_UI.get("win")
        if win is not None and win.winfo_exists():
            win.update_idletasks()
            ww = max(750, win.winfo_reqwidth())
            center_over_root(win, ww, max(200, win.winfo_reqheight()))
    except Exception:
        pass


def open_party_window():
    if PARTY_UI["win"] is not None:
        PARTY_UI["win"].lift()
        return
    if not _need_link():
        return

    win = tk.Toplevel(root)
    win.title("训练家队伍")
    win.configure(bg=BG_WIN)
    win.transient(root)
    apply_icon(win)
    win.withdraw()

    body = tk.Frame(win, bg=BG_WIN)
    body.pack(fill="both", expand=True, padx=8, pady=8)

    PARTY_UI["rows"] = []
    PARTY_UI["raw"] = {}
    PARTY_UI["names"] = {}

    for i in range(PARTY_COUNT):
        line = tk.Frame(body, bg=BG_WIN, highlightthickness=1,
                        highlightbackground="#EDEDED")
        line.pack(fill="x", pady=1)

        # 图标占位（暂时不显示精灵图）
        icon = tk.Frame(line, bg="#F7F7F7", width=66, height=66,
                        highlightthickness=1, highlightbackground=BORDER_GRAY)
        icon.pack(side=tk.LEFT, padx=(6, 10), pady=6)
        icon.pack_propagate(False)
        icon_lbl = tk.Label(icon, bg="#F7F7F7", bd=0)
        icon_lbl.pack(expand=True)

        # Lv
        lv_box = tk.Frame(line, bg=BG_WIN)
        lv_box.pack(side=tk.LEFT, padx=(0, 16))
        tk.Label(lv_box, text="Lv", bg=BG_WIN, fg=FG_DIM, font=FONT_UI).pack(anchor="w")
        lv_val = tk.Label(lv_box, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                          anchor="w", width=4)
        lv_val.pack(anchor="w")

        # 性格 / 名字
        name_box = tk.Frame(line, bg=BG_WIN)
        name_box.pack(side=tk.LEFT, padx=(0, 16))
        nature = tk.Label(name_box, text="-", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
                          anchor="w", width=_party_widths()["nature"])
        nature.pack(anchor="w")
        name = tk.Label(name_box, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                        anchor="w", width=_party_widths()["name"])
        name.pack(anchor="w")

        # 特性
        ab_box = tk.Frame(line, bg=BG_WIN)
        ab_box.pack(side=tk.LEFT, padx=(0, 16))
        tk.Label(ab_box, text="特性", bg=BG_WIN, fg=FG_DIM, font=FONT_UI).pack(anchor="w")
        ability = tk.Label(ab_box, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                           anchor="w", width=_party_widths()["ability"])
        ability.pack(anchor="w")

        # 六项数值
        stats_box = tk.Frame(line, bg=BG_WIN)
        stats_box.pack(side=tk.LEFT, padx=(0, 14))
        stat_vals = []
        for k, head in enumerate(("HP", "ATK", "DEF", "SPA", "SPD", "SPE")):
            cell = tk.Frame(stats_box, bg=BG_WIN)
            cell.grid(row=0, column=k, padx=(0, 6))
            tk.Label(cell, text=head, bg=BG_WIN, fg=FG_DIM,
                     font=FONT_UI).pack()
            v = tk.Label(cell, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                         width=3, anchor="center")
            v.pack()
            stat_vals.append(v)

        # 四个招式（两列两行）
        moves_box = tk.Frame(line, bg=BG_WIN)
        moves_box.pack(side=tk.LEFT)
        move_vals = []
        for k in range(4):
            v = tk.Label(moves_box, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                         anchor="w", width=_party_widths()["move"])
            v.grid(row=k // 2, column=k % 2, sticky="w", padx=(0, 6))
            move_vals.append(v)

        # 导出
        ex = ttk.Button(line, text="导出pk3", width=8, state="disabled",
                        style="Compact.TButton",
                        command=lambda n=i: party_export(n))
        ex.pack(side=tk.RIGHT, padx=(6, 8))

        PARTY_UI["rows"].append({
            "lv": lv_val, "nature": nature, "name": name, "ability": ability,
            "stats": stat_vals, "moves": move_vals, "btn": ex,
            "icon": icon_lbl,
        })

    def on_close():
        PARTY_UI["win"] = None
        PARTY_UI["rows"] = []
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", on_close)
    PARTY_UI["win"] = win

    # 按内容算高度，摆到主窗口中间
    win._fixed_w = 750          # 切语言时由 _fit_toplevel 保证不小于 750
    win.update_idletasks()
    w = max(750, win.winfo_reqwidth())
    h = max(200, win.winfo_reqheight())
    center_over_root(win, w, h)
    win.resizable(False, False)
    win.deiconify()

    # 打开即读取
    threading.Thread(target=party_read, daemon=True).start()



# ---------- 箱子（30 只 × 0x50）+ 编辑器 ----------
BOX_BASE = "[[main+041F8688]+49A0]+2924C"
BOX_STRIDE = 0x50
BOX_SLOTS = 30
BOX_COLS = 6
BOX_TOTAL = 14                       # 箱子总数（火红叶绿共 14 箱）
BOX_SIZE = BOX_SLOTS * BOX_STRIDE    # 一箱占的字节数（30 × 0x50）

BALL_NAMES = ["（无）", "大师球", "高级球", "超级球", "精灵球", "狩猎球", "捕网球",
              "潜水球", "巢穴球", "重复球", "计时球", "豪华球", "纪念球"]
LANG_NAMES = ["日本語", "English", "Français", "Italiano", "Deutsch", "Español"]
GAME_CHOICES = [(4, "火红"), (5, "叶绿")]

# 386 只正式种族（1~251 关都/城都，277~411 丰缘内部号）
SPECIES_KEYS = [s for s in range(1, 412) if s <= 251 or s >= 277]
SPECIES_LABELS = ["（空）"] + [("未知图腾" if s == 201 else mon_name(s))
                              for s in SPECIES_KEYS]

# 未知图腾 28 种形态：201=A，413~437=B~Z，438=!，439=?
UNOWN_IDS = [201] + list(range(413, 438)) + [438, 439]
UNOWN_LABELS = ([chr(ord("A") + i) for i in range(26)] + ["!", "?"])

ITEM_LIST = [("0000", "（无）")] + [(hx, nm) for hx, nm, _c in ITEMS if hx != "0000"]
ITEM_INDEX = {hx: i for i, (hx, _n) in enumerate(ITEM_LIST)}

CHAR_REV = {}
for _i, _ch in enumerate(CHAR_MAP):
    if _ch and _ch not in CHAR_REV:
        CHAR_REV[_ch] = _i

BOX_UI = {"cells": [], "raw": {}, "menu": None, "index": 0, "sel": None}
EDIT = {"base": None, "slot": None, "widgets": {}, "buttons": ()}

STAT_NAMES = ("HP", "攻击", "防御", "速度", "特攻", "特防")


def exp_for_level(rate, n):
    if n <= 1:
        return 0
    if rate == 0:
        return n ** 3
    if rate == 4:
        return int(4 * n ** 3 / 5)
    if rate == 5:
        return int(5 * n ** 3 / 4)
    if rate == 3:
        return int(6 * n ** 3 / 5 - 15 * n ** 2 + 100 * n - 140)
    if rate == 1:
        if n <= 50:
            return int(n ** 3 * (100 - n) / 50)
        if n <= 68:
            return int(n ** 3 * (150 - n) / 100)
        if n <= 98:
            return int(n ** 3 * ((1911 - 10 * n) // 3) / 500)
        return int(n ** 3 * (160 - n) / 100)
    if n <= 15:
        return int(n ** 3 * ((n + 1) // 3 + 24) / 50)
    if n <= 36:
        return int(n ** 3 * (n + 14) / 50)
    return int(n ** 3 * (n // 2 + 32) / 50)


def level_from_exp(sid, exp):
    rate = GROWTH_RATE.get(sid, 0)
    lv = 1
    for n in range(2, 101):
        if exp >= exp_for_level(rate, n):
            lv = n
        else:
            break
    return lv


def gender_of(sid, pid):
    rate = GENDER_RATE.get(sid, 127)
    if rate == 255:
        return 2
    if rate == 0:
        return 0
    if rate == 254:
        return 1
    return 1 if (pid & 0xFF) < rate else 0


def is_shiny(pid, otid):
    return ((pid >> 16) ^ (pid & 0xFFFF) ^ (otid >> 16) ^ (otid & 0xFFFF)) < 8


def pid_for(sid, pid, nature=None, gender=None):
    if nature is None and gender is None:
        return pid
    base = pid
    if nature is not None:
        base = (base // 25) * 25 + nature
    if gender is None or gender == 2:
        return base & 0xFFFFFFFF
    for k in range(600):
        p = (base + 25 * k) & 0xFFFFFFFF
        if gender_of(sid, p) == gender:
            return p
    return base & 0xFFFFFFFF


def unown_letter(pid):
    """Gen3 未知图腾字母：取 PID 的四组两位，拼成 0~255 再 %28"""
    v = ((((pid >> 24) & 3) << 6) | (((pid >> 16) & 3) << 4)
         | (((pid >> 8) & 3) << 2) | (pid & 3))
    return v % 28


def unown_pid(pid, nature, form, sid=None, gender=None):
    """凑一个字母=form 的 PID（尽量保留性格/性别）"""
    for k in range(1, 500000):
        p = (pid + k) & 0xFFFFFFFF
        if (p % 25) != nature:
            continue
        if unown_letter(p) != form:
            continue
        if sid is not None and gender is not None and gender != 2 \
                and gender_of(sid, p) != gender:
            continue
        return p
    return pid


def shiny_pid(sid, pid, otid, nature=None, gender=None):
    if nature is None:
        nature = pid % 25
    base = pid // 25
    for k in range(1, 400000):
        p = (nature + 25 * (base + k)) & 0xFFFFFFFF
        if not is_shiny(p, otid):
            continue
        if gender is not None and gender != 2 and gender_of(sid, p) != gender:
            continue
        return p
    return pid


def gen3_encrypt(plain):
    ek = bytearray(plain)
    total = sum(int.from_bytes(ek[0x20 + j:0x22 + j], "little")
                for j in range(0, 48, 2)) & 0xFFFF
    ek[0x1C:0x1E] = total.to_bytes(2, "little")

    pid = int.from_bytes(ek[0:4], "little")
    otid = int.from_bytes(ek[4:8], "little")
    pos = BLOCK_ORDER[pid % 24]
    src = bytes(ek[0x20:0x50])
    out = bytearray(48)
    for i in range(4):
        out[pos[i] * 12:(pos[i] + 1) * 12] = src[i * 12:(i + 1) * 12]

    key = pid ^ otid
    for i in range(12):
        off = i * 4
        out[off:off + 4] = (int.from_bytes(out[off:off + 4], "little") ^ key).to_bytes(4, "little")
    ek[0x20:0x50] = out
    return bytes(ek)


def box_summary(ek):
    pid = int.from_bytes(ek[0:4], "little")
    otid = int.from_bytes(ek[4:8], "little")
    species = int.from_bytes(ek[0x20:0x22], "little")
    if species == 0:
        return {"empty": True}

    exp = int.from_bytes(ek[0x24:0x28], "little")
    iv32 = int.from_bytes(ek[0x48:0x4C], "little")
    origins = int.from_bytes(ek[0x46:0x48], "little")
    return {
        "empty": False,
        "sid": species,
        "name": _strip_form_name(mon_name(species)),
        "level": level_from_exp(species, exp),
        "exp": exp,
        "pid": pid,
        "otid": otid,
        "tid": otid & 0xFFFF,
        "sid_num": (otid >> 16) & 0xFFFF,
        "item": int.from_bytes(ek[0x22:0x24], "little"),
        "moves": [int.from_bytes(ek[0x2C + i * 2:0x2E + i * 2], "little")
                  for i in range(4)],
        "pp": [ek[0x34 + i] for i in range(4)],
        "ppups": ek[0x28],
        "ivs": [(iv32 >> (5 * i)) & 0x1F for i in range(6)],
        "evs": [ek[0x38 + i] for i in range(6)],
        "nature": NATURE_NAMES[pid % 25],
        "ability": (iv32 >> 31) & 1,
        "form": ((unown_letter(pid)) if species == 201
                 else (species - 412 if 413 <= species <= 439 else 0)),
        "shiny": is_shiny(pid, otid),
        "gender": gender_of(species, pid),
        "lang": ek[0x12],
        "game": (origins >> 7) & 0xF,
        "ball": (origins >> 11) & 0xF,
        "metlevel": origins & 0x7F,
        "fateful": (int.from_bytes(ek[0x4C:0x50], "little") >> 31) & 1,
        "egg": 1 if ((iv32 >> 30) & 1) else 0,
        "raw46": ek[0x46],
        "raw47": ek[0x47],
        "raw13": ek[0x13],
        "metloc": ek[0x45],
        "friend": ek[0x29],
        "otname": char_text(ek[0x14:0x1B]),
        "otgender": (origins >> 15) & 1,
        "nick": char_text(ek[8:0x12]),
    }


def box_show_cell(i, ek):
    cell = BOX_UI["cells"][i]
    info = box_summary(ek)
    BOX_UI["raw"][i] = ek[:BOX_STRIDE]

    if info["empty"]:
        cell["icon"].config(image="", text="")
        cell["img"] = None
        return
    sid = UNOWN_IDS[info["form"]] if (info["sid"] == 201 and 0 <= info["form"] < len(UNOWN_IDS)) else info["sid"]
    suffix = "_1" if (info["sid"] == 410 and is_leafgreen()) else ""
    icon = party_sprite(sid, info["shiny"], 64, suffix)
    if icon is None and suffix:
        icon = party_sprite(sid, info["shiny"], 64)
    held = item_icon(f"{info['item']:04X}") if info["item"] else None
    icon = compose_icon(icon, held)
    cell["icon"].config(image=icon or "", text="")
    cell["img"] = icon


def box_current_base():
    """当前选中箱子的起始地址（每箱 30 × 0x50）"""
    base = get_final_address(BOX_BASE)
    if base is None:
        return None
    return base + BOX_UI.get("index", 0) * BOX_SIZE


def box_read():
    if not _need_link():
        return
    t0 = time.perf_counter()
    base = box_current_base()
    if base is None:
        lbl_status.config(text="箱子 寻址失败", fg="red")
        return

    want = BOX_UI.get("index", 0)
    got = 0
    for i in range(BOX_SLOTS):
        if BOX_UI.get("index", 0) != want:
            return
        raw = read_raw(base + i * BOX_STRIDE, BOX_STRIDE)
        if raw is None or len(raw) < BOX_STRIDE:
            continue
        ek, _ok = gen3_decrypt(raw)
        got += 1
        box_show_cell(i, ek)

    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"箱子 {want + 1} 已读取 {got}/{BOX_SLOTS} 格（{cost:.1f}ms）",
                      fg=DECRYPT_GREEN if got else "red")


def team_show(i, ek):
    """队伍第 i 只：只显示精灵图（和箱子格子同一套样式）"""
    cell = TEAM_UI["cells"][i]
    info = gen3_summary(ek)
    TEAM_UI.setdefault("raw", {})[i] = bytes(ek) if not info["empty"] else None
    if info["empty"]:
        cell["icon"].config(image="", text="")
        cell["img"] = None
        return
    img = party_sprite(info["sid"], info.get("shiny", False))
    cell["img"] = img
    if img is None:
        cell["icon"].config(image="", text="")
    else:
        cell["icon"].config(image=img, text="")


def team_read():
    """读 6 只队伍精灵（地址按版本）"""
    if not _need_link():
        return
    base = get_final_address(team_base_expr())
    if base is None:
        lbl_status.config(text="队伍 寻址失败", fg="red")
        return

    t0 = time.perf_counter()
    got = 0
    for i in range(PARTY_COUNT):
        raw = read_raw(base + i * PARTY_STRIDE, PARTY_STRIDE)
        if raw is None or len(raw) < PARTY_STRIDE:
            continue
        ek, _ok = gen3_decrypt(raw)
        got += 1
        team_show(i, ek)

    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"队伍已读取 {got}/{PARTY_COUNT} 只（{cost:.1f}ms）",
                      fg=DECRYPT_GREEN if got else "red")


def team_slot_addr(i):
    base = get_final_address(team_base_expr())
    return None if base is None else base + i * PARTY_STRIDE


def team_load_to_editor(i):
    """队伍第 i 只载入左侧编辑器（复用箱子的载入逻辑）"""
    ek = TEAM_UI.get("raw", {}).get(i)
    if ek is None:
        lbl_status.config(text="请先点「读取队伍」", fg=FG_DIM)
        return
    BOX_UI["raw"][98] = bytes(ek[:0x50])
    box_load_to_editor(98)
    EDIT["slot"] = None
    w = EDIT["widgets"]
    if w:
        w["slot_lbl"].config(text=f"队伍第 {i + 1} 只（右键队伍格子选目标写入）")
    lbl_status.config(text=f"已载入队伍第 {i + 1} 只", fg=DECRYPT_GREEN)


def team_write_to_slot(i, ask=True):
    """把编辑器当前精灵写入队伍第 i 只（0x50 加密块 + 保留尾部 0x14）"""
    if not _need_link():
        return
    plain = box_build_from_editor()
    if plain is None:
        ui_warn("提示", "左边还没有载入宝可梦（右键格子 → 读取到编辑器）")
        return

    info = box_summary(plain)                 # plain 是 0x50，用箱子摘要（不是队伍 0x64 摘要）
    addr = team_slot_addr(i)
    if addr is None:
        lbl_status.config(text="队伍 寻址失败", fg="red")
        return

    if ask and TEAM_UI.get("raw", {}).get(i):
        tinfo = gen3_summary(TEAM_UI["raw"][i])
        if not tinfo.get("empty"):
            if not ui_ask("覆盖确认",
                          f"队伍第 {i + 1} 只已有：{tinfo['species']} Lv.{tinfo['level']}\n"
                          f"确定覆盖成 {info['name']} Lv.{info['level']} 吗？\n"
                          f"（只写 0x50 数据块，能力值/HP 保持原样，升级或去精灵中心后会重算）"):
                return

    old = read_raw(addr, PARTY_STRIDE) or bytes(PARTY_STRIDE)
    enc = gen3_encrypt(plain)                      # 0x50
    tail = bytearray(old[0x50:0x64]) if len(old) >= 0x64 else bytearray(0x14)

    w = EDIT.get("widgets")
    lvl = ed_int(w["level"], 1, 100) if w else 1
    tail[0x00:0x04] = b"\x00\x00\x00\x00"          # +0x50 异常状态 (u32)
    tail[0x04] = lvl & 0xFF                          # +0x54 等级
    if not any(tail[0x06:0x0A]):                     # 原本空的：给 1 点 HP，避免 0 血
        tail[0x06:0x08] = (1).to_bytes(2, "little")  # +0x56 当前 HP
        tail[0x08:0x0A] = (1).to_bytes(2, "little")  # +0x58 最大 HP

    payload = enc + bytes(tail)
    t0 = time.perf_counter()
    if not poke_raw(addr, payload.hex().upper()):
        lbl_status.config(text=f"队伍第 {i + 1} 只写入失败", fg="red")
        return

    back = read_raw(addr, PARTY_STRIDE)
    if back and len(back) >= PARTY_STRIDE:
        ek2, _ = gen3_decrypt(back)
        team_show(i, ek2)
    else:
        team_show(i, plain)

    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(
        text=f"已写入队伍第 {i + 1} 只：{info['name']} Lv.{info['level']}（{cost:.1f}ms）",
        fg=DECRYPT_GREEN)


def team_clear_slot(i):
    if not _need_link():
        return
    ek = TEAM_UI.get("raw", {}).get(i)
    info = gen3_summary(ek) if ek else {"empty": True}
    if info.get("empty"):
        lbl_status.config(text=f"队伍第 {i + 1} 只本来就是空的", fg=FG_DIM)
        return
    if not ui_ask("删除确认", f"确定删除队伍第 {i + 1} 只的 {info['species']} 吗？"):
        return

    addr = team_slot_addr(i)
    if addr is None:
        lbl_status.config(text="队伍 寻址失败", fg="red")
        return
    if not poke_raw(addr, "00" * PARTY_STRIDE):
        lbl_status.config(text=f"队伍第 {i + 1} 只删除失败", fg="red")
        return

    zeros, _ = gen3_decrypt(bytes(PARTY_STRIDE))
    team_show(i, zeros)
    lbl_status.config(text=f"队伍第 {i + 1} 只已清空", fg=DECRYPT_GREEN)


def team_export(i):
    ek = TEAM_UI.get("raw", {}).get(i)
    if not ek:
        lbl_status.config(text="这只还没有读取到数据", fg=FG_DIM)
        return
    info = gen3_summary(ek)
    path = filedialog.asksaveasfilename(
        parent=root, title="导出队伍 pk3", defaultextension=".pk3",
        initialfile=f"{info.get('species', 'team')}.pk3",
        filetypes=[("PK3 文件", "*.pk3"), ("所有文件", "*.*")])
    if not path:
        return
    try:
        with open(path, "wb") as f:
            f.write(bytes(ek[:0x50]))
        lbl_status.config(text=f"已导出 {os.path.basename(path)}", fg=DECRYPT_GREEN)
    except Exception as e:
        ui_error("导出失败", str(e))


def team_menu(event, i):
    menu = tk.Menu(root, tearoff=0, font=FONT_UI)
    ek = TEAM_UI.get("raw", {}).get(i)
    info = gen3_summary(ek) if ek else {"empty": True}
    if info.get("empty"):
        menu.add_command(label=f"队伍第 {i + 1} 只：（空）", state="disabled")
    else:
        menu.add_command(label=f"队伍第 {i + 1} 只：{tr_dynamic(info['species'])} Lv.{info['level']}",
                         state="disabled")
    menu.add_separator()
    menu.add_command(label="读取", command=lambda: team_load_to_editor(i))
    menu.add_command(label="写入", command=lambda: team_write_to_slot(i, ask=not info.get("empty")))
    if not info.get("empty"):
        menu.add_command(label="删除", command=lambda: team_clear_slot(i))
    menu.add_separator()
    menu.add_command(label="导出 pk3", command=lambda: team_export(i))
    TEAM_UI["menu"] = menu
    try:
        menu.tk_popup(event.x_root, event.y_root)
    finally:
        menu.grab_release()


def ball_icon(n):
    """精灵球图标直接用 image/items 里同编号的道具图"""
    if n <= 0:
        return None
    return item_icon(f"{n:04X}")


def encode_text(text, length):
    out = bytearray(length)
    idx = 0
    for ch in text:
        if idx >= length - 1:
            break
        code = CHAR_REV.get(ch)
        if code is None:
            continue
        out[idx] = code
        idx += 1
    out[idx] = 0xFF
    return bytes(out)


def ed_int(widget, default=0, limit=0xFFFF):
    txt = widget.get().strip()
    return min(int(txt), limit) if txt.isdigit() else default


def ed_pid_now():
    w = EDIT["widgets"]
    try:
        return int(w["pid"].get().strip() or "0", 16) & 0xFFFFFFFF
    except ValueError:
        return 0


def ed_otid_now():
    w = EDIT["widgets"]
    return ((ed_int(w["sid"], 0, 0xFFFF) << 16) | ed_int(w["tid"], 0, 0xFFFF))


def ed_refresh_sprite():
    w = EDIT["widgets"]
    idx = w["species"].current()
    if idx <= 0:
        w["sprite"].config(image="", text="")
        return
    sid = SPECIES_KEYS[idx - 1]
    if sid == 201:
        f = w["form"].current()
        if 0 <= f < len(UNOWN_IDS):
            sid = UNOWN_IDS[f]
    shiny = is_shiny(ed_pid_now(), ed_otid_now())
    suffix = "_1" if (sid == 410 and is_leafgreen()) else ""
    img = party_sprite(sid, shiny, 64, suffix)
    if img is None and suffix:
        img = party_sprite(sid, shiny, 64)
    held = None
    hi = _combo_index(w["item"]) if "item" in w else -1
    if 0 <= hi < len(ITEM_LIST):
        hx = ITEM_LIST[hi][0]
        if hx != "0000":
            held = item_icon(hx)
    img = compose_icon(img, held)
    w["sprite"].config(image=img or "", text="" if img else "?")
    EDIT["sprite_img"] = img


def ed_refresh_form():
    """只有未知图腾才允许选形态"""
    w = EDIT["widgets"]
    idx = w["species"].current()
    sid = SPECIES_KEYS[idx - 1] if idx > 0 else 0
    linked = is_linked()
    if sid == 201:
        w["form"].config(state="readonly" if linked else "disabled")
    else:
        w["form"].current(0)
        w["form"].config(state="disabled")


def _gen3_pidiv_method(pid, ivs, unown=False):
    """按 PKHeX 的 LCRNG 规则判断 PID/IV 关联：Method 1/2/4"""
    iv30 = 0
    for k in range(6):
        iv30 |= (ivs[k] & 0x1F) << (5 * k)
    iv1 = iv30 & 0x7FFF
    iv2 = (iv30 >> 15) & 0x7FFF
    mul, add = 0x41C64E6D, 0x6073
    highs = [pid >> 16]
    if unown:
        highs.append(pid & 0xFFFF)
    for hi in highs:
        base = (hi & 0xFFFF) << 16
        for low in range(0x10000):
            st = base | low
            st = (st * mul + add) & 0xFFFFFFFF
            c3 = (st >> 16) & 0x7FFF
            st = (st * mul + add) & 0xFFFFFFFF
            c4 = (st >> 16) & 0x7FFF
            if c3 == iv1:
                if c4 == iv2:
                    return "Method 1"
                st = (st * mul + add) & 0xFFFFFFFF
                if ((st >> 16) & 0x7FFF) == iv2:
                    return "Method 4"
            elif c4 == iv1:
                st = (st * mul + add) & 0xFFFFFFFF
                if ((st >> 16) & 0x7FFF) == iv2:
                    return "Method 2"
    return None


def _move_check(nat, move, level, game):
    """用 PKHeX 的学习表判断这个招式的合法来源"""
    srcs = []
    need = None
    for m, l in LVL_TABLE.get(game, {}).get(nat, ()):
        if m == move:
            if l <= level:
                srcs.append("升级")
            else:
                need = l
            break
    flags = TMHM_TABLE[nat] if 0 <= nat < len(TMHM_TABLE) else 0
    ti = TM_INDEX.get(move)
    if ti is not None and (flags >> ti) & 1:
        srcs.append("学习器")
    hi = HM_INDEX.get(move)
    if hi is not None and (flags >> (50 + hi)) & 1:
        srcs.append("秘传机")
    tt = TUTOR_INDEX.get(move)
    if tt is not None and tt < 15:
        tf = TUTOR_TABLE[nat] if 0 <= nat < len(TUTOR_TABLE) else 0
        if (tf >> tt) & 1:
            srcs.append("教学")
    if move in EGG_TABLE.get(nat, ()):
        srcs.append("遗传")
    if (move, nat) in ((307, 6), (308, 9), (338, 3)):
        srcs.append("教学")
    return srcs, need


def gen3_legality_report(info, slot=None):
    """基础合法性检查（参考 PKHeX 的常见项目，不是完整数据库校验）"""
    lines = []
    errs = {"n": 0}
    warns = {"n": 0}

    def ok(t):
        lines.append(("ok", "\u2714 " + tr_dynamic(t)))

    def warn(t):
        warns["n"] += 1
        lines.append(("warn", "\u26a0 " + tr_dynamic(t)))

    def err(t):
        errs["n"] += 1
        lines.append(("err", "\u2716 " + tr_dynamic(t)))

    def dim(t):
        lines.append(("dim", "\u00b7 " + tr_dynamic(t)))

    sid = info.get("sid", 0)
    pid = info.get("pid", 0)
    ivs = info.get("ivs", [0] * 6)
    evs = info.get("evs", [0] * 6)
    lv = info.get("level", 0)

    head = f"{tr_dynamic(str(info.get('name', '?')))} Lv.{lv}"
    if slot is not None:
        head = tr_dynamic(f"第 {slot + 1} 格") + " \u00b7 " + head
    lines.append(("head", head))

    # 种族
    if (1 <= sid <= 251) or (277 <= sid <= 411) or (413 <= sid <= 439):
        ok(f"种族编号 {sid} 有效")
    else:
        err(f"种族编号 {sid} 不在火红叶绿有效范围")

    # 等级 / 经验
    if 1 <= lv <= 100:
        calc = level_from_exp(sid, info.get("exp", 0))
        if calc == lv:
            ok(f"等级与经验一致（Lv.{lv}，EXP {info.get('exp', 0)}）")
        else:
            err(f"等级与经验不符：经验对应 Lv.{calc}，当前 Lv.{lv}")
    else:
        err(f"等级 {lv} 超出 1~100")
    if info.get("exp", 0) > exp_for_level(GROWTH_RATE.get(sid, 0), 100):
        err("经验值超过 100 级上限")

    # 努力值
    tot = sum(evs)
    if any(e > 255 for e in evs):
        err("努力值单项超过 255")
    elif tot > 510:
        err(f"努力值总和 {tot} 超过 510")
    else:
        ok(f"努力值总和 {tot} / 510")

    # 特性位
    a1, a2 = SPEC_ABIL.get(sid, (0, 0))
    abit = info.get("ability", 0)
    if a2 and a2 != a1:
        if abit == (pid & 1):
            ok("特性位与 PID 一致")
        else:
            err("特性位与 PID 不一致（应为 PID & 1）")
    elif abit:
        err("该种族只有一个特性，特性位应为 0")
    else:
        ok("特性位正确（单特性种族）")

    # 未知图腾形态
    if 413 <= sid <= 439:
        if (sid - 412) == unown_letter(pid):
            ok("未知图腾形态与 PID 匹配")
        else:
            err("未知图腾形态与 PID 不匹配")

    # 语言
    lang = info.get("lang", 0)
    if 1 <= lang <= 6:
        ok(f"语言：{tr_dynamic(LANG_NAMES[lang - 1])}")
    else:
        err(f"语言值 {lang} 非法")

    # 版本 / 精灵球
    game = info.get("game", 0)
    ball = info.get("ball", 0)
    gname = {4: "火红", 5: "叶绿"}.get(game)
    if gname is None:
        warn(f"版本值 {game} 不是火红/叶绿")
    if not (1 <= ball <= 12):
        warn(f"精灵球编号 {ball} 异常")
    if gname is not None and 1 <= ball <= 12:
        ok(f"版本 / 精灵球：{tr_dynamic(gname)} / {tr_dynamic(BALL_NAMES[ball])}")

    # 相遇等级
    if info.get("metlevel", 0) > lv:
        warn(f"相遇等级 {info['metlevel']} 高于当前等级 {lv}")
    else:
        ok(f"相遇等级 {info['metlevel']} \u2264 Lv.{lv}")

    # 蛋
    if info.get("egg"):
        if lv > 5:
            warn("标记为蛋，但等级高于 5")
        else:
            ok("蛋标记与等级相符")

    # 招式（PKHeX 学习表：升级 / 学习器 / 秘传机 / 教学 / 遗传）
    nat = _nat3(sid)
    game_v = info.get("game", 4)
    if game_v not in (4, 5):
        game_v = 4
    mv = [m for m in info.get("moves", []) if m]
    names = []
    problems = []
    egg_only = []
    for m in mv:
        nm = tr_dynamic(MOVE_BY_ID.get(m, f"0x{m:03X}"))
        names.append(nm)
        srcs, need = _move_check(nat, m, lv, game_v)
        if not srcs:
            problems.append((nm, need))
        elif srcs == ["遗传"]:
            egg_only.append(nm)
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        err("招式重复：" + "、".join(dup))
    for nm, need in problems:
        if need:
            err(f"「{nm}」升级需 Lv.{need}，学习器/教学/遗传都不支持")
        else:
            err(f"「{nm}」无法通过升级/学习器/秘传机/教学/遗传获得")
    if not mv:
        warn("没有任何招式")
    elif not problems and not dup:
        ok("招式全部可学：" + "、".join(names))
    for nm in egg_only:
        warn(f"「{nm}」只能靠遗传获得（需为蛋孵化）")

    # 名字长度
    if len(info.get("nick", "")) > 10:
        warn("昵称超过 10 个字符")
    if len(info.get("otname", "")) > 7:
        warn("训练家名超过 7 个字符")

    # PID / IV 关联（PKHeX 的 LCRNG 反推）
    _m = _gen3_pidiv_method(pid, ivs, unown=(sid == 201 or 413 <= sid <= 439))
    if _m:
        dim(f"PID/IV 关联：{_m}（符合 3 代 RNG）")
    else:
        dim("PID/IV 关联：未匹配 Method 1/2/4（定点/蛋/其他方式也正常）")

    if errs["n"] == 0 and warns["n"] == 0:
        ok("未发现明显问题（招式/个体已按 PKHeX 数据校验）")
    elif errs["n"]:
        err(f"发现 {errs['n']} 处确定性问题")
    else:
        warn(f"发现 {warns['n']} 处可疑项")
    return lines


# ---------- 编辑器 ----------
def box_load_to_editor(i):
    ek = BOX_UI["raw"].get(i)
    if ek is None:
        lbl_status.config(text="请先点「读取箱子」", fg=FG_DIM)
        return
    w = EDIT["widgets"]
    if not w:
        return
    reset_search_combos()

    EDIT["base"] = bytearray(ek)
    EDIT["slot"] = i
    info = box_summary(ek)

    if info["empty"]:
        w["species"].current(0)
        w["form"].current(0)
        ed_refresh_form()
        for key in ("nick", "otname"):
            w[key].delete(0, tk.END)
        w["level"].delete(0, tk.END); w["level"].insert(0, "1")
        w["exp"].delete(0, tk.END); w["exp"].insert(0, "0")
        w["pid"].delete(0, tk.END); w["pid"].insert(0, "00000000")
        w["tid"].delete(0, tk.END); w["tid"].insert(0, "0")
        w["sid"].delete(0, tk.END); w["sid"].insert(0, "0")
        w["metlevel"].delete(0, tk.END); w["metlevel"].insert(0, "0")
        w["metloc"].current(0)
        w["fateful"].set(False)
        w["friend"].delete(0, tk.END); w["friend"].insert(0, "70")
        w["item"].current(0)
        ed_refresh_held()
        ed_ability_refresh()
        w["ability"].current(0)
        w["gender"].current(0)
        w["nature"].current(0)
        w["ling"].current(0)
        w["ball"].current(-1)
        w["game"].current(0)
        w["otgender"].current(0)
        for k in range(6):
            w["iv"][k].delete(0, tk.END); w["iv"][k].insert(0, "0")
            w["ev"][k].delete(0, tk.END); w["ev"][k].insert(0, "0")
        for k in range(4):
            w["move"][k].current(0)
            w["pp"][k].delete(0, tk.END); w["pp"][k].insert(0, "0")
            w["ppup"][k].current(0)
        w["slot_lbl"].config(text=f"第 {i + 1} 格 · 空槽位")
        box_log_write([("dim", f"第 {i + 1} 格：空槽位")])
        ed_refresh_sprite()
        lbl_status.config(text=f"第 {i + 1} 格是空的，可以添加", fg=FG_DIM)
        return

    sid = info["sid"]
    base_sid = 201 if (sid == 201 or 413 <= sid <= 439) else sid
    form_idx = info.get("form", 0)
    w["species"].current(SPECIES_KEYS.index(base_sid) + 1
                         if base_sid in SPECIES_KEYS else 0)
    w["form"].current(form_idx)
    ed_refresh_form()

    w["nick"].delete(0, tk.END)
    w["nick"].insert(0, "" if info["nick"] == "-" else info["nick"])
    w["otname"].delete(0, tk.END)
    w["otname"].insert(0, "" if info["otname"] == "-" else info["otname"])
    w["level"].delete(0, tk.END); w["level"].insert(0, str(info["level"]))
    w["exp"].delete(0, tk.END); w["exp"].insert(0, str(info["exp"]))
    w["pid"].delete(0, tk.END); w["pid"].insert(0, f"{info['pid']:08X}")
    w["tid"].delete(0, tk.END); w["tid"].insert(0, str(info["tid"]))
    w["sid"].delete(0, tk.END); w["sid"].insert(0, str(info["sid_num"]))
    w["metlevel"].delete(0, tk.END); w["metlevel"].insert(0, str(info["metlevel"]))
    w["metloc"].current(min(info["metloc"], 255))
    w["fateful"].set(bool(info["fateful"]))
    w["friend"].delete(0, tk.END); w["friend"].insert(0, str(info["friend"]))

    idx = ITEM_INDEX.get(f"{info['item']:04X}")
    w["item"].current(idx if idx is not None else 0)
    ed_refresh_held()
    ed_ability_refresh()
    w["ability"].current(info["ability"])

    w["gender"].current({0: 0, 1: 1, 2: 2}.get(info["gender"], 0))
    rate = GENDER_RATE.get(base_sid, 127)
    w["gender"].config(state="readonly" if rate not in (0, 254, 255)
                       and is_linked() else "disabled")

    nidx = next((k for k, nm in enumerate(NATURE_NAMES) if nm == info["nature"]), 0)
    w["nature"].current(nidx)
    w["ling"].current(max(0, min(info["lang"] - 1, len(LANG_NAMES) - 1)))
    w["ball"].current(max(-1, min(info["ball"] - 1, len(BALL_NAMES) - 2)))
    g = next((k for k, (code, _n) in enumerate(GAME_CHOICES) if code == info["game"]), 0)
    w["game"].current(g)
    bimg = ball_icon(info["ball"])
    w["ball_icon"].config(image=bimg or "", text="")
    w["otgender"].current(info["otgender"])

    for k in range(6):
        w["iv"][k].delete(0, tk.END); w["iv"][k].insert(0, str(info["ivs"][k]))
        w["ev"][k].delete(0, tk.END); w["ev"][k].insert(0, str(info["evs"][k]))
    for k in range(4):
        mv = info["moves"][k]
        j = MOVE_INDEX.get(f"{mv:04X}")
        if mv == 0:
            w["move"][k].current(0)
        elif j is None:
            w["move"][k].set(f"未知{mv:04X}")
        else:
            w["move"][k].current(j + 1)
        w["pp"][k].delete(0, tk.END); w["pp"][k].insert(0, str(info["pp"][k]))
        w["ppup"][k].current((info["ppups"] >> (2 * k)) & 3)

    w["slot_lbl"].config(
        text=(f"第 {i + 1} 格 · {tr_dynamic(info['name'])} Lv.{info['level']}"
              + ("  蛋" if info.get("egg") else "")
              + ("  ★" if info["shiny"] else "")))
    ed_refresh_sprite()
    box_log_write(gen3_legality_report(info, i if i < BOX_SLOTS else None))
    lbl_status.config(text=f"已读取第 {i + 1} 格到编辑器", fg=DECRYPT_GREEN)


def ed_ability_refresh():
    w = EDIT["widgets"]
    idx = w["species"].current()
    if idx <= 0:
        w["ability"].config(values=["-", "-"])
        return
    sid = SPECIES_KEYS[idx - 1]
    a1, a2 = SPEC_ABIL.get(sid, (0, 0))
    nm1 = ABILITY_NAMES[a1] if a1 < len(ABILITY_NAMES) else "-"
    nm2 = ABILITY_NAMES[a2] if a2 and a2 < len(ABILITY_NAMES) else nm1
    cur = w["ability"].current()
    w["ability"].config(values=[nm1, nm2])
    w["ability"].current(1 if (cur == 1 and a2) else 0)


def _ed_default_nick(w):
    """按当前种族 + 语言把默认名字填进昵称框（没查到就不动）"""
    idx = w["species"].current()
    if idx <= 0:
        return
    sid = SPECIES_KEYS[idx - 1]
    name = default_nick(sid, w["ling"].current() + 1)
    if name:
        w["nick"].delete(0, tk.END)
        w["nick"].insert(0, name)


def ed_species_changed():
    w = EDIT["widgets"]
    ed_ability_refresh()
    ed_refresh_form()
    ed_refresh_sprite()
    _ed_default_nick(w)


def ed_lang_changed():
    _ed_default_nick(EDIT["widgets"])


def ed_pid_apply():
    w = EDIT["widgets"]
    idx = w["species"].current()
    if idx <= 0:
        return
    sid = SPECIES_KEYS[idx - 1]
    pid = ed_pid_now()
    nature = w["nature"].current()
    rate = GENDER_RATE.get(sid, 127)
    gender = (w["gender"].current() if rate not in (0, 254, 255)
              else gender_of(sid, pid))
    new_pid = pid_for(sid, pid, nature, gender)
    w["pid"].delete(0, tk.END)
    w["pid"].insert(0, f"{new_pid:08X}")
    ed_refresh_sprite()


def ed_pid_shiny():
    w = EDIT["widgets"]
    idx = w["species"].current()
    if idx <= 0:
        return
    sid = SPECIES_KEYS[idx - 1]
    pid = ed_pid_now()
    otid = ed_otid_now()
    rate = GENDER_RATE.get(sid, 127)
    gender = w["gender"].current() if rate not in (0, 254, 255) else None
    new_pid = shiny_pid(sid, pid, otid, pid % 25, gender)
    w["pid"].delete(0, tk.END)
    w["pid"].insert(0, f"{new_pid:08X}")
    ed_refresh_sprite()


def ed_pid_random():
    w = EDIT["widgets"]
    w["pid"].delete(0, tk.END)
    w["pid"].insert(0, f"{random.getrandbits(32):08X}")
    ed_refresh_sprite()


def box_build_from_editor():
    w = EDIT["widgets"]
    base = EDIT["base"]
    if base is None:
        return None
    plain = bytearray(base)

    idx = _combo_index(w["species"])
    if idx <= 0:
        return None
    sid = SPECIES_KEYS[idx - 1]
    pid = ed_pid_now()
    if sid == 201:
        f = w["form"].current()
        if 0 <= f < 28:
            pid = unown_pid(pid, pid % 25, f, sid, gender_of(sid, pid))
    plain[0x20:0x22] = sid.to_bytes(2, "little")
    plain[0:4] = pid.to_bytes(4, "little")
    plain[4:8] = ed_otid_now().to_bytes(4, "little")

    item_idx = _combo_index(w["item"])
    item_hx = ITEM_LIST[item_idx][0] if 0 <= item_idx < len(ITEM_LIST) else "0000"
    plain[0x22:0x24] = int(item_hx, 16).to_bytes(2, "little")

    lv = max(1, min(100, ed_int(w["level"], 1, 100)))
    exp = ed_int(w["exp"], -1, 0xFFFFFFFF)
    if exp < 0:
        exp = exp_for_level(GROWTH_RATE.get(sid, 0), lv)
    plain[0x24:0x28] = exp.to_bytes(4, "little")

    ppups = 0
    for k in range(4):
        ppups |= (w["ppup"][k].current() & 3) << (2 * k)
    plain[0x28] = ppups
    plain[0x29] = ed_int(w["friend"], 70, 255)

    for k in range(4):
        j = _combo_index(w["move"][k])
        mv = 0 if j <= 0 else int(MOVE_LIST[j - 1][0], 16)
        plain[0x2C + k * 2:0x2E + k * 2] = mv.to_bytes(2, "little")
        plain[0x34 + k] = ed_int(w["pp"][k], 0, 40)

    for k in range(6):
        plain[0x38 + k] = ed_int(w["ev"][k], 0, 255)

    iv32 = int.from_bytes(plain[0x48:0x4C], "little") & (1 << 30)
    for k in range(6):
        iv32 |= (ed_int(w["iv"][k], 0, 31) & 0x1F) << (5 * k)
    iv32 |= (w["ability"].current() & 1) << 31
    plain[0x48:0x4C] = iv32.to_bytes(4, "little")

    plain[0x12] = max(1, min(6, w["ling"].current() + 1))

    game = GAME_CHOICES[max(0, w["game"].current())][0]
    ball = max(0, min(15, w["ball"].current() + 1))
    metloc = max(0, min(255, _combo_index(w["metloc"])))
    origins = ((ed_int(w["metlevel"], 0, 100) & 0x7F)
               | ((game & 0xF) << 7)
               | ((ball & 0xF) << 11)
               | ((w["otgender"].current() & 1) << 15))
    plain[0x46:0x48] = origins.to_bytes(2, "little")
    plain[0x45] = metloc

    rib = int.from_bytes(plain[0x4C:0x50], "little")
    if w["fateful"].get():
        rib |= 1 << 31
    else:
        rib &= ~(1 << 31)
    plain[0x4C:0x50] = rib.to_bytes(4, "little")

    plain[8:0x12] = encode_text(w["nick"].get(), 10)
    plain[0x14:0x1B] = encode_text(w["otname"].get(), 7)
    return bytes(plain)


def box_write_to_slot(i, ask=True):
    if not _need_link():
        return

    plain = box_build_from_editor()
    if plain is None:
        ui_warn("提示", "左边还没有载入宝可梦（右键格子 → 读取到编辑器）")
        return

    info = box_summary(plain)
    target = BOX_UI["raw"].get(i)
    if target and ask:
        tinfo = box_summary(target)
        if not tinfo["empty"]:
            if not ui_ask(
                    "覆盖确认",
                    f"第 {i + 1} 格已有：{tinfo['name']} Lv.{tinfo['level']}\n"
                    f"确定覆盖成 {info['name']} 吗？"):
                return

    base = box_current_base()
    if base is None:
        lbl_status.config(text="箱子 寻址失败", fg="red")
        return
    addr = base + i * BOX_STRIDE

    t0 = time.perf_counter()
    enc = gen3_encrypt(plain)
    if not poke_raw(addr, enc.hex().upper()):
        lbl_status.config(text=f"第 {i + 1} 格写入失败", fg="red")
        return

    back = read_raw(addr, BOX_STRIDE)
    ok = False
    if back and len(back) >= BOX_STRIDE:
        ek2, _ = gen3_decrypt(back)
        ok = (int.from_bytes(ek2[0x20:0x22], "little")
              == int.from_bytes(plain[0x20:0x22], "little"))
        box_show_cell(i, ek2)

    cost = (time.perf_counter() - t0) * 1000
    if ok:
        lbl_status.config(
            text=f"已写入第 {i + 1} 格：{info['name']} Lv.{info['level']}（{cost:.1f}ms）",
            fg=DECRYPT_GREEN)
    else:
        lbl_status.config(text=f"第 {i + 1} 格回读不一致，请检查", fg=FG_HINT)


def box_clear_slot(i):
    if not _need_link():
        return
    ek = BOX_UI["raw"].get(i)
    info = box_summary(ek) if ek else {"empty": True}
    if info["empty"]:
        lbl_status.config(text=f"第 {i + 1} 格本来就是空的", fg=FG_DIM)
        return
    if not ui_ask("删除确认",
                  f"确定删除第 {i + 1} 格的 {info['name']} 吗？"):
        return

    base = box_current_base()
    if base is None:
        lbl_status.config(text="箱子 寻址失败", fg="red")
        return
    addr = base + i * BOX_STRIDE
    if not poke_raw(addr, "00" * BOX_STRIDE):
        lbl_status.config(text=f"第 {i + 1} 格删除失败", fg="red")
        return

    zeros, _ = gen3_decrypt(bytes(BOX_STRIDE))
    box_show_cell(i, zeros)
    lbl_status.config(text=f"第 {i + 1} 格已清空", fg=DECRYPT_GREEN)


def load_pk3_path(path):
    """读取 pk3 并载入编辑器（导入按钮用）"""
    try:
        data = open(path, "rb").read()
    except Exception as e:
        ui_error("导入失败", str(e))
        return False
    if len(data) < 0x50:
        ui_error("导入失败", f"文件只有 {len(data)} 字节")
        return False

    plain = bytes(data[:0x50])
    sp = int.from_bytes(plain[0x20:0x22], "little")
    if not (1 <= sp <= 411):                 # 可能是加密的
        ek, _ok = gen3_decrypt(plain)
        if 1 <= int.from_bytes(ek[0x20:0x22], "little") <= 411:
            plain = ek

    BOX_UI["raw"][99] = plain
    box_load_to_editor(99)
    EDIT["slot"] = None
    if EDIT["widgets"]:
        EDIT["widgets"]["slot_lbl"].config(text="导入的 pk3（右键格子选目标写入）")
    lbl_status.config(text=f"已导入 {os.path.basename(path)}", fg=DECRYPT_GREEN)
    return True


def box_import_pk3():
    path = filedialog.askopenfilename(
        parent=root, title="导入 pk3",
        filetypes=[("PK3 文件", "*.pk3"), ("所有文件", "*.*")])
    if path:
        load_pk3_path(path)


def box_export(i):
    raw = BOX_UI["raw"].get(i)
    if not raw:
        return
    info = box_summary(raw)
    name = info.get("name", "slot")
    path = filedialog.asksaveasfilename(
        parent=root, title="导出 pk3", defaultextension=".pk3",
        initialfile=f"{name}.pk3",
        filetypes=[("PK3 文件", "*.pk3"), ("所有文件", "*.*")])
    if not path:
        return
    try:
        with open(path, "wb") as f:
            f.write(raw)
        lbl_status.config(text=f"已导出 {path}", fg=DECRYPT_GREEN)
    except Exception as e:
        ui_error("导出失败", str(e))


def box_apply_state():
    linked = is_linked()
    st = "normal" if linked else "disabled"
    cs = "readonly" if linked else "disabled"
    es = "normal" if linked else "disabled"
    w = EDIT.get("widgets") or {}
    if not w:
        return
    for key in ("ability", "nature", "ling", "ball", "game", "otgender"):
        w[key].config(state=cs)
    for key in ("species", "item"):
        w[key].config(state=es)
    ed_refresh_form()
    for key in ("nick", "otname", "level", "exp", "pid", "tid", "sid",
                "metlevel", "friend"):
        w[key].config(state=st)
    w["metloc"].config(state=es)
    for box in ("iv", "ev", "pp"):
        for e in w[box]:
            e.config(state=st)
    for c in w["move"]:
        c.config(state=es)
    for c in w["ppup"]:
        c.config(state=cs)
    for b in EDIT.get("buttons", ()):
        b.config(state=st)


def box_menu(event, i):
    menu = tk.Menu(root, tearoff=0, font=FONT_UI)
    ek = BOX_UI["raw"].get(i)
    info = box_summary(ek) if ek else {"empty": True}
    if info.get("empty"):
        menu.add_command(label=f"第 {i + 1} 格：（空）", state="disabled")
    else:
        menu.add_command(label=f"第 {i + 1} 格：{tr_dynamic(info['name'])} Lv.{info['level']}",
                         state="disabled")
    menu.add_separator()
    menu.add_command(label="读取", command=lambda: box_load_to_editor(i))
    if info.get("empty"):
        menu.add_command(label="写入",
                         command=lambda: box_write_to_slot(i, ask=False))
    else:
        menu.add_command(label="写入",
                         command=lambda: box_write_to_slot(i, ask=True))
        menu.add_command(label="删除", command=lambda: box_clear_slot(i))
    menu.add_separator()
    menu.add_command(label="导出 pk3", command=lambda: box_export(i))
    BOX_UI["menu"] = menu
    try:
        menu.tk_popup(event.x_root, event.y_root)
    finally:
        menu.grab_release()



# ---------- 背包读写 ----------
# 整个口袋一次读（1 条 peek），一次写（按 116 字节分块 poke）
BAG_STATE = {"pocket": 0, "views": {}}
BAG_SEARCH = []          # 背包里的下拉，等 make_searchable 定义后再接
BAG_UI = {}

ITEM_ICON_DIR = os.path.join(ICON_DIR, "items")
_ITEM_ICONS = {}


def bag_qty_limit(idx):
    """数量框上限：重要道具单独一个值，其余口袋 999"""
    return BAG_KEY_QTY_MAX if BAG_POCKETS[idx]["key"] == "key" else BAG_QTY_MAX


def bag_offsets(slots):
    """每格的 (ID 偏移, 数量偏移)，相对口袋起始地址"""
    if BAG_LAYOUT == "split":
        return [(2 * i, 2 * slots + 2 * i) for i in range(slots)]
    return [(4 * i, 4 * i + 2) for i in range(slots)]


def bag_pairs(idx):
    """口袋的下拉选项：首项「（空）」，其余只列这个口袋允许的分类"""
    cat = BAG_POCKETS[idx].get("cat")
    src = [(name, hx) for hx, name, _c in ITEMS] if cat is None else items_of(cat)
    out = [("（空）", "0000")]
    seen = {"0000"}
    for name, hx in src:
        if hx in seen:
            continue
        seen.add(hx)
        out.append((name, hx))
    return out


def load_icon_raw(path):
    """读一张 png，按原始像素返回（不缩放）"""
    try:
        if not os.path.exists(path):
            return None
        img = tk.PhotoImage(file=path)
        _icon_refs.append(img)
        return img
    except Exception:
        return None


def fit_photo(img, target):
    """把图片精确缩到目标边长（zoom+subsample 组合，只缩小不放大）"""
    if img is None:
        return None
    w = max(img.width(), img.height())
    if w <= target:
        return img
    best = None
    for z in range(1, 9):
        if w * z > 2048:
            break
        for k in range(1, 33):
            if abs(w * z / k - target) < 0.01:
                best = (z, k)
                break
        if best:
            break
    if best is None:
        for z in range(1, 9):
            if w * z > 2048:
                break
            for k in range(1, 33):
                if (best is None
                        or abs(w * z / k - target) < abs(w * best[0] / best[1] - target)):
                    best = (z, k)
    if best is None:
        return img
    out = img.zoom(best[0]) if best[0] > 1 else img
    if best[1] > 1:
        out = out.subsample(best[1])
    return out


def load_icon_exact(path, target):
    """读图并精确缩到 target 边长"""
    try:
        if not os.path.exists(path):
            return None
        raw = tk.PhotoImage(file=path)
        img = fit_photo(raw, target)
        _icon_refs.append(img)
        return img
    except Exception:
        return None


def load_icon(path, limit=24):
    """读一张 png，超过 limit 像素就整数倍缩小；没有文件返回 None"""
    try:
        if not os.path.exists(path):
            return None
        raw = tk.PhotoImage(file=path)
        k = max(1, (max(raw.width(), raw.height()) + limit - 1) // limit)
        img = raw.subsample(k) if k > 1 else raw
        _icon_refs.append(img)              # 存引用，别被回收
        return img
    except Exception:
        return None


def item_icon(hx, size=0):
    """道具图标 image/items/十进制ID.png；文件不在就返回 None（退回显示格号）"""
    key = (hx, size)
    if key in _ITEM_ICONS:
        return _ITEM_ICONS[key]
    try:
        path = os.path.join(ITEM_ICON_DIR, "%d.png" % int(hx, 16))
    except (TypeError, ValueError):
        return None
    img = load_icon_raw(path) if not size else load_icon_exact(path, size)
    _ITEM_ICONS[key] = img
    return img


def bag_pocket_icon(pocket):
    """分类图标：image/items 下按口袋配置的 icon 文件名取"""
    name = pocket.get("icon")
    if not name:
        return None
    key = "pocket:" + name
    if key not in _ITEM_ICONS:
        _ITEM_ICONS[key] = load_icon(os.path.join(ITEM_ICON_DIR, name))
    return _ITEM_ICONS[key]


def bag_set_icon(rd, hx):
    img = item_icon(hx) if hx and hx != "0000" else None
    if img is None:
        rd["icon"].config(image="", text=rd["no"])
    else:
        rd["icon"].config(image=img, text="")


def bag_set_qty(rd, text):
    """程序写入数量（临时关掉校验，避免把读到的大数字挡掉）"""
    w = rd["qty"]
    w.config(validate="none")
    w.delete(0, tk.END)
    w.insert(0, str(text))
    w.config(validate="key")


def bag_on_wheel(event):
    canvas = BAG_UI.get("canvas")
    if canvas is not None:
        step = int(-event.delta / 120)
        if step == 0:
            step = -1 if event.delta > 0 else 1
        canvas.yview_scroll(step, "units")
    return "break"


def bag_on_select(rd, pairs):
    names = [n for n, _ in pairs]
    txt = combo_src(rd["combo"], rd["combo"].get())
    i = names.index(txt) if txt in names else rd["combo"].current()
    if not (0 <= i < len(pairs)):
        return
    hx = pairs[i][1]
    rd["id"] = int(hx, 16)
    bag_set_icon(rd, hx)

    # 选了真道具但数量还是 0 / 空 → 自动填 1，省一步
    if i > 0 and not rd["qty"].get().strip().strip("0"):
        bag_set_qty(rd, 1)

    # 超过本口袋上限就压回上限
    txt = rd["qty"].get().strip()
    if txt.isdigit() and int(txt) > rd["limit"]:
        bag_set_qty(rd, rd["limit"])


def bag_build_rows(idx):
    """建好一个口袋的全部格子控件（只建一次，之后只做显隐）"""
    v = BAG_STATE["views"].get(idx)
    if v is not None:
        return v

    p = BAG_POCKETS[idx]
    pairs = bag_pairs(idx)
    names = [n for n, _ in pairs]
    hmap = {hx: i for i, (_, hx) in enumerate(pairs)}
    box = BAG_UI["grid"]
    lim = bag_qty_limit(idx)

    v = {"rows": [], "pairs": pairs, "hmap": hmap, "limit": lim}

    # 数量框：输入时就拦，超过上限的那一下直接不生效（不会先吞再回弹）
    vcmd = (root.register(
        lambda s, m=lim: s == "" or (s.isdigit() and int(s) <= m)), "%P")

    for i in range(p["slots"]):
        icon = tk.Label(box, text=f"{i + 1:02d}", bg=BG_WIN, fg=FG_DIM,
                        font=FONT_UI, anchor="center")
        holder = tk.Frame(box, bg=BG_WIN, width=(348 if LANG == "zh" else 430), height=23)
        holder.pack_propagate(False)
        combo = ttk.Combobox(holder, values=names, state="disabled", width=10,
                             height=16, justify="center")
        combo.pack(fill="both", expand=True)
        # 这个口袋可能是切语言之后才第一次建的：补上原文记录/翻译
        _ORIG_COMBO[str(combo)] = list(names)
        if LANG != "zh":
            combo_apply_lang(combo)
        qty = ttk.Entry(box, width=4, justify="center", state="disabled",
                        validate="key", validatecommand=vcmd)
        btn = ttk.Button(box, text="写入", width=5, style="Compact.TButton",
                         state="disabled")
        # 这个口袋可能是切语言之后才第一次建的：按钮文字也要补上翻译
        _ORIG_TEXT[str(btn)] = "写入"
        _ORIG_WIDTH[str(btn)] = 5
        if LANG != "zh":
            try:
                _HOOK_ORIG(btn, text=tr("写入"))
                _fit_width(btn, tr("写入"))
            except Exception:
                pass

        icon.grid(row=i + 1, column=0, padx=(0, 4), pady=1)
        holder.grid(row=i + 1, column=1, sticky="ew", pady=1)
        qty.grid(row=i + 1, column=2, padx=(8, 0), pady=1)
        btn.grid(row=i + 1, column=3, padx=(8, 0), pady=1)

        rd = {"widgets": (icon, holder, qty, btn), "id": 0, "no": f"{i + 1:02d}",
              "icon": icon, "combo": combo, "qty": qty, "btn": btn, "limit": lim}
        combo.bind("<<ComboboxSelected>>",
                   lambda e, r=rd, ps=pairs: bag_on_select(r, ps))
        if "make_searchable" in globals():
            make_searchable(combo, names)
        else:
            BAG_SEARCH.append((combo, names))
        btn.config(command=lambda n=idx, r=rd: threading.Thread(
            target=bag_write_row, args=(n, r), daemon=True).start())

        for w in (icon, combo, qty, btn):
            w.bind("<MouseWheel>", bag_on_wheel, add="+")
        for w in rd["widgets"]:
            w.grid_remove()
        v["rows"].append(rd)

    BAG_STATE["views"][idx] = v
    return v


def bag_show_page(idx, auto_read=True):
    """切口袋：换显隐 + 自动读取这一袋"""
    BAG_STATE["pocket"] = idx
    p = BAG_POCKETS[idx]
    v = bag_build_rows(idx)

    for vv in BAG_STATE["views"].values():
        for rd in vv["rows"]:
            for w in rd["widgets"]:
                w.grid_remove()
    for rd in v["rows"]:
        for w in rd["widgets"]:
            w.grid()

    for i, lbl in BAG_TAB_LABELS.items():
        act = (i == idx)
        lbl.config(bg="#EAF2FE" if act else BG_WIN,
                   fg="#2A6FDB" if act else FG_DIM)

    BAG_UI["canvas"].yview_moveto(0)
    bag_refresh_count()
    bag_apply_state()

    if auto_read:
        if not is_linked():
            lbl_status.config(text="请先连接 Switch，再点分类读取", fg=FG_HINT)
        else:
            lbl_status.config(text=f"正在读取 {p['label']} …", fg=FG_DIM)
            threading.Thread(target=bag_read_pocket, args=(idx,),
                             daemon=True).start()


def bag_refresh_count():
    idx = BAG_STATE["pocket"]
    v = BAG_STATE["views"].get(idx)
    total = BAG_POCKETS[idx]["slots"]
    used = sum(1 for rd in v["rows"] if rd["id"]) if v else 0
    BAG_UI["count"].config(text=f"已用 {used} / {total} 格")


def bag_read_pocket(idx=None):
    if not _need_link():
        return

    idx = BAG_STATE["pocket"] if idx is None else idx
    p = BAG_POCKETS[idx]
    n = p["slots"]

    t0 = time.perf_counter()
    base = get_final_address(p["base"])
    if base is None:
        lbl_status.config(text=f"{p['label']} 寻址失败", fg="red")
        return
    data = read_raw(base, n * 4)
    if data is None or len(data) < n * 4:
        lbl_status.config(text=f"{p['label']} 读取失败（地址不可读）", fg="red")
        return

    v = bag_build_rows(idx)
    offs = bag_offsets(n)
    odd = 0
    unknown = 0
    for i, rd in enumerate(v["rows"]):
        o_id, o_qty = offs[i]
        item_id = int.from_bytes(data[o_id:o_id + 2], "little")
        qty = int.from_bytes(data[o_qty:o_qty + 2], "little")
        rd["id"] = item_id
        hx = f"{item_id:04X}"

        j = v["hmap"].get(hx)
        if j is None:
            rd["combo"].set(tr_dynamic(f"未知 {hx}"))
            bag_set_icon(rd, "")
            if item_id:
                unknown += 1
        else:
            rd["combo"].current(j)
            bag_set_icon(rd, hx)

        rd["qty"].config(state="normal")
        bag_set_qty(rd, qty)
        if item_id and qty > rd["limit"]:
            odd += 1

    bag_refresh_count()
    bag_apply_state()
    cost = (time.perf_counter() - t0) * 1000
    if odd or unknown * 4 >= n:
        lbl_status.config(
            text=(f"{p['label']} 已读 {n} 格：{unknown} 格 ID 未知、"
                  f"{odd} 格数量异常（字节布局可能不对）"),
            fg=FG_HINT)
    else:
        lbl_status.config(text=f"{p['label']} 已读 {n} 格（{cost:.1f}ms）",
                          fg=DECRYPT_GREEN)


def bag_write_row(idx, rd):
    """单格写入：只改这一格的 ID + 数量"""
    if not _need_link():
        return

    v = BAG_STATE["views"].get(idx)
    if v is None:
        return
    i = next((k for k, r in enumerate(v["rows"]) if r is rd), -1)
    if i < 0:
        return

    p = BAG_POCKETS[idx]
    txt = rd["qty"].get().strip()
    qty = min(int(txt), rd["limit"]) if txt.isdigit() else 0
    item_id = rd["id"] if qty > 0 else 0
    rd["id"] = item_id

    if item_id == 0 and qty == 0:
        lbl_status.config(text=f"第 {i + 1} 格是空的，没有可写入的内容", fg=FG_HINT)
        return

    o_id, o_qty = bag_offsets(p["slots"])[i]

    t0 = time.perf_counter()
    base = get_final_address(p["base"])
    if base is None:
        lbl_status.config(text="寻址失败", fg="red")
        return
    if not (poke_hex(base + o_id, f"{item_id:X}", 2)
            and poke_hex(base + o_qty, f"{qty:X}", 2)):
        lbl_status.config(text=f"第 {i + 1} 格写入失败", fg="red")
        return

    name = "（空）"
    j = rd["combo"].current()
    if 0 <= j < len(v["pairs"]):
        name = v["pairs"][j][0]

    bag_refresh_count()
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"第 {i + 1} 格 → {name} ×{qty}（{cost:.1f}ms）",
                      fg=DECRYPT_GREEN)


def bag_apply_state():
    linked = is_linked()
    st = "normal" if linked else "disabled"
    cst = "normal" if linked else "disabled"      # 可输入 = 能打字搜索
    for v in BAG_STATE["views"].values():
        for rd in v["rows"]:
            rd["combo"].config(state=cst)
            rd["qty"].config(state=st)
            rd["btn"].config(state=st)


# ---------- 培育屋：单点发送 ----------
def breed_shot(item):
    """点一次发一次，不锁定"""
    if not _need_link():
        return

    t0 = time.perf_counter()
    addr = get_final_address(item["expr"])
    size = item.get("size", 1)

    if addr is None or not poke_hex(addr, item["value"], size):
        lbl_status.config(text=f"{item['name']} 写入失败", fg="red")
        return

    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{item['name']} 已发送 {item['value']}（{cost:.1f}ms）", fg="green")

# ---------- 老虎机：赔付（单次发送） ----------
def slot_payout_send(row):
    if not _need_link():
        return

    txt = row["entry"].get().strip()
    if not txt.isdigit():
        lbl_status.config(text="赔付请先输入数字", fg="red")
        return

    val = min(int(txt), SLOT_PAYOUT_MAX)
    row["entry"].delete(0, tk.END)
    row["entry"].insert(0, str(val))

    t0 = time.perf_counter()
    addr = get_final_address(SLOT_PAYOUT_EXPR)
    if addr is None or not poke_hex(addr, f"{val:X}", SLOT_PAYOUT_SIZE):
        lbl_status.config(text="赔付写入失败", fg="red")
        return

    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"赔付 已发送 {val}（{cost:.1f}ms）", fg=DECRYPT_GREEN)

class CheckBox(tk.Frame):
    """自绘勾选框：白底方框 + ✓ + 文字（比 tk.Checkbutton 的小方框清楚）

    用法和 Checkbutton 基本一致：
        CheckBox(parent, text="见", variable=some_bool_var, command=fn)
    """

    BOX = 15

    def __init__(self, parent, text="", variable=None, command=None,
                 bg=None, fg=None, font=None):
        bg = bg if bg is not None else BG_WIN
        fg = fg if fg is not None else FG_TEXT
        font = font if font is not None else FONT_UI
        tk.Frame.__init__(self, parent, bg=bg, bd=0, highlightthickness=0)
        self.var = variable if variable is not None else tk.BooleanVar(value=False)
        self.command = command

        self.cv = tk.Canvas(self, width=self.BOX, height=self.BOX, bg=bg,
                            highlightthickness=0, bd=0, cursor="hand2")
        self.cv.pack(side=tk.LEFT, pady=1)
        self._rect = self.cv.create_rectangle(
            1, 1, self.BOX - 1, self.BOX - 1,
            outline="#6b6b6b", fill="#ffffff", width=1)
        self._tick = self.cv.create_text(
            self.BOX / 2, self.BOX / 2 + 0.5, text="\u2713", fill=fg,
            font=(font.actual("family"), 8, "bold"), state="hidden")

        self.lbl = tk.Label(self, text=text, bg=bg, fg=fg, font=font,
                            bd=0, padx=0, pady=0, cursor="hand2", anchor="w")
        self.lbl.pack(side=tk.LEFT, padx=(5, 0))

        for w in (self.cv, self.lbl):
            w.bind("<Button-1>", self._toggle)
        self.var.trace_add("write", lambda *a: self._paint())
        self._paint()

    def _paint(self):
        try:
            self.cv.itemconfigure(self._tick,
                                  state=("normal" if self.var.get() else "hidden"))
        except Exception:
            pass

    def _toggle(self, event=None):
        self.var.set(not bool(self.var.get()))
        if self.command:
            try:
                self.command()
            except Exception:
                pass

    # 兼容个别地方可能调 config(state=...)：整体变色表示禁用
    def config(self, **kw):
        st = kw.get("state")
        if st is not None:
            on = (st != "disabled")
            col = FG_TEXT if on else "#b9b9b9"
            try:
                self.lbl.config(fg=col)
            except Exception:
                pass
        return tk.Frame.config(self, **{k: v for k, v in kw.items() if k != "state"})

    configure = config


# ---------- 图鉴编辑弹窗 ----------
_DEX_ICONS = {}


def dex_icon(num):
    """全国图鉴号 -> 32×32 小图标（image/pmicon，按内部种族号命名）"""
    key = (num, is_leafgreen())
    if key in _DEX_ICONS:
        return _DEX_ICONS[key]
    internal = _NAT3_TO_INT.get(num, num)
    fname = f"{internal}.png"
    if internal == 410 and is_leafgreen():
        fname = "410_1.png"
    img = None
    for folder in ("image/pmicon", "image/img/pmicon"):
        path = os.path.join(BASE_DIR, *folder.split("/"), fname)
        if os.path.exists(path):
            img = load_icon_exact(path, 32)
            if img is not None:
                break
    _DEX_ICONS[key] = img
    return img


def open_dex_editor():
    """单列显示 386 只，逐只打勾；滚轮浏览"""
    if not _need_link():
        return

    read_game_info()          # 刷新 编号/版本/CRC（代欧奇希斯图标要用）
    caught = dex_read("caught")
    seen = dex_read("seen")
    if caught is None or seen is None:
        lbl_status.config(text="图鉴读取失败（请确认游戏已加载）", fg="red")
        return

    win = tk.Toplevel(root)
    win.title("图鉴编辑")
    win.configure(bg=BG_WIN)
    win.transient(root)
    # 不做 grab_set：模态会挡住主窗口，导致打开图鉴时切不了语言

    win._fixed_w = {"zh": 280, "_default": 0}   # 中文跟原来一样 280，其他语言自适应
    win._fit_exact = True
    center_over_root(win, 280, 420)
    win.resizable(False, False)

    seen_vars = [tk.BooleanVar(value=b) for b in dex_vars_from_bitmap(seen)]
    caught_vars = [tk.BooleanVar(value=b) for b in dex_vars_from_bitmap(caught)]

    counts = {"seen": dex_count(seen), "caught": dex_count(caught)}
    last = {"text": None, "fg": None}

    info = tk.Label(win, text="", bg=BG_WIN, fg=FG_DIM, font=FONT_UI, anchor="w")
    info.pack(fill="x", padx=10, pady=(0, 2))

    def update_info(extra=None, fg=FG_DIM):
        text = f"遇见 {counts['seen']} 只 · 捕获 {counts['caught']} 只"
        if extra:
            text = f"{text}   |   {extra}"
        if text != last["text"] or fg != last["fg"]:
            last["text"], last["fg"] = text, fg
            info.config(text=text, fg=fg)

    def make_toggle(kind, var):
        def cmd():
            counts[kind] += 1 if var.get() else -1
            update_info()
        return cmd

    def set_all(kind, vars_list, value, count):
        for v in vars_list:
            v.set(value)
        counts[kind] = count
        update_info()

    # ---- 顶部批量按钮 ----
    top = tk.Frame(win, bg=BG_WIN)
    top.pack(fill="x", padx=8, pady=(8, 2))
    for c in range(4):
        top.columnconfigure(c, weight=1, uniform="top")

    top_defs = [
        ("全遇见", lambda: set_all("seen", seen_vars, True, DEX_SPECIES_MAX)),
        ("全未遇", lambda: set_all("seen", seen_vars, False, 0)),
        ("全捕获", lambda: set_all("caught", caught_vars, True, DEX_SPECIES_MAX)),
        ("全未捕", lambda: set_all("caught", caught_vars, False, 0)),
    ]
    for c, (text, cmd) in enumerate(top_defs):
        ttk.Button(top, text=text, style="Compact.TButton", command=cmd).grid(
            row=0, column=c, sticky="ew", padx=2)

    # ---- 列表 ----
    body = tk.Frame(win, bg=BG_WIN)
    body.pack(fill="both", expand=True, padx=8, pady=(0, 4))

    canvas = tk.Canvas(body, bg=BG_WIN, highlightthickness=1,
                       highlightbackground=BORDER_GRAY)
    vsb = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=vsb.set)
    vsb.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)

    inner = tk.Frame(canvas, bg=BG_WIN)
    inner_item = canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.bind("<Configure>", lambda e: canvas.itemconfigure(inner_item, width=e.width))
    def _dex_cols():
        """图标列固定 90px、图标居中；余宽给名字列（各语言一致）"""
        try:
            inner.columnconfigure(0, weight=1)
            inner.columnconfigure(1, weight=1)
        except Exception:
            pass

    _dex_cols()
    # 行是分批加的：内容高度一变就同步滚动区域，否则最后一批滚不到
    inner.bind("<Configure>",
              lambda e: canvas.configure(scrollregion=canvas.bbox("all")))

    def on_wheel(event):
        canvas.yview_scroll(int(-event.delta / 120), "units")

    canvas.bind_all("<MouseWheel>", on_wheel)

    # 分批渲染：窗口先出来，行内容每次 60 行补上
    build_state = {"next": 1}
    _dex_rows = {}
    _dex_checks = []      # [(CheckBox, 中文原文)]

    def _dex_text(sp):
        return f"{sp:03d} {tr_dynamic(species_name(sp))}"

    def _retrans_dex():
        """切语言时重译已建出来的行，并按语言重排列宽"""
        _dex_cols()
        anchor = "w" if LANG == "zh" else "center"
        for sp, lbl in list(_dex_rows.items()):
            try:
                lbl.config(text=_dex_text(sp), anchor=anchor)
            except Exception:
                pass
        for cb, zh in list(_dex_checks):
            try:
                cb.lbl.config(text=(zh if LANG == "zh" else tr(zh)))
            except Exception:
                pass
        try:
            _fit_toplevel(win)
        except Exception:
            pass

    _DEX_RETRANS.append(_retrans_dex)

    def build_rows():
        start_sp = build_state["next"]
        end_sp = min(DEX_SPECIES_MAX, start_sp + 59)
        for sp in range(start_sp, end_sp + 1):
            i = sp - 1
            tk.Label(inner, image=dex_icon(sp), bg=BG_WIN, bd=0, padx=0, pady=0
                     ).grid(row=i, column=0, sticky="n", padx=(6, 2))
            _nm = tk.Label(inner, text=_dex_text(sp), bg=BG_WIN, fg=FG_TEXT,
                           font=FONT_UI, anchor=("w" if LANG == "zh" else "center"))
            _nm.grid(row=i, column=1, sticky="ew", padx=(2, 4))
            _dex_rows[sp] = _nm
            _cb = CheckBox(inner, text=("见" if LANG == "zh" else tr("见")),
                           variable=seen_vars[i],
                           command=make_toggle("seen", seen_vars[i]))
            _cb.grid(row=i, column=2, padx=(0, 2), pady=1)
            _dex_checks.append((_cb, "见"))
            _cb = CheckBox(inner, text=("捕" if LANG == "zh" else tr("捕")),
                           variable=caught_vars[i],
                           command=make_toggle("caught", caught_vars[i]))
            _cb.grid(row=i, column=3, padx=(0, 6), pady=1)
            _dex_checks.append((_cb, "捕"))

        build_state["next"] = end_sp + 1
        inner.update_idletasks()
        canvas.configure(scrollregion=canvas.bbox("all"))
        if build_state["next"] <= DEX_SPECIES_MAX:
            win.after(1, build_rows)

    # ---- 备份 / 导入 ----
    def do_backup():
        s = dex_bitmap_from_vars(seen_vars)
        c = dex_bitmap_from_vars(caught_vars)
        payload = s + c
        manifest = {"app": APP_NAME, "kind": "dex",
                    "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "title_id": lbl_tid.cget("text"),
                    "build_id": lbl_bid.cget("text"),
                    "seen": dex_count(s), "caught": dex_count(c),
                    "size": len(payload),
                    "sha1": _sha1_hex(payload)}
        mjson = json.dumps(manifest, ensure_ascii=False).encode("utf-8")
        name = "dex_" + time.strftime("%Y%m%d_%H%M%S") + ".bin"
        try:
            os.makedirs(BACKUP_DIR, exist_ok=True)
            with open(os.path.join(BACKUP_DIR, name), "wb") as f:
                f.write(b"FRLGDEX4")
                f.write(struct.pack("<I", len(mjson)))
                f.write(mjson)
                f.write(payload)
        except Exception as e:
            update_info(f"备份失败：{e}", fg="red")
            return
        update_info(f"已备份 → backup/{name}", fg=DECRYPT_GREEN)

    def do_import():
        os.makedirs(BACKUP_DIR, exist_ok=True)
        path = filedialog.askopenfilename(title="选择图鉴备份", initialdir=BACKUP_DIR,
                                          filetypes=[("图鉴备份", "*.bin"), ("所有文件", "*.*")])
        if not path:
            return
        try:
            with open(path, "rb") as f:
                blob = f.read()
        except Exception as e:
            update_info(f"导入失败：{e}", fg="red")
            return

        if len(blob) < 12 or blob[:8] != b"FRLGDEX4":
            update_info("导入失败：不是本工具的图鉴备份", fg="red")
            return

        mlen = struct.unpack_from("<I", blob, 8)[0]
        try:
            man = json.loads(blob[12:12 + mlen].decode("utf-8"))
        except Exception as e:
            update_info(f"导入失败：清单损坏（{e}）", fg="red")
            return

        payload = blob[12 + mlen:]
        if len(payload) != DEX_BYTES * 2:
            update_info(f"导入失败：数据长度不符（{len(payload)}）", fg="red")
            return
        if _sha1_hex(payload) != man.get("sha1"):
            update_info("导入失败：SHA1 校验不通过", fg="red")
            return

        s, c = payload[:DEX_BYTES], payload[DEX_BYTES:]
        for i, b in enumerate(dex_vars_from_bitmap(s)):
            seen_vars[i].set(b)
        for i, b in enumerate(dex_vars_from_bitmap(c)):
            caught_vars[i].set(b)
        counts["seen"], counts["caught"] = dex_count(s), dex_count(c)

        tag = os.path.basename(path)
        if man.get("title_id") and man.get("title_id") != lbl_tid.cget("text"):
            update_info(f"已载入 {tag}（TID 与当前不同）", fg=FG_HINT)
        else:
            update_info(f"已载入 {tag}，点「保存」写入", fg=DECRYPT_GREEN)

    def do_save():
        s = dex_bitmap_from_vars(seen_vars)
        c = dex_bitmap_from_vars(caught_vars)

        if not dex_write("seen", s):
            update_info("保存失败：遇见写入失败", fg="red")
            return
        if not dex_write("caught", c):
            update_info("保存失败：捕获写入失败", fg="red")
            return

        back_s = dex_read("seen")
        back_c = dex_read("caught")
        if back_s != s or back_c != c:
            update_info("已写入，但回读校验不一致", fg=FG_HINT)
        else:
            update_info(f"已保存并校验（遇见 {dex_count(s)} / 捕获 {dex_count(c)}）",
                        fg=DECRYPT_GREEN)

    def close_editor():
        try:
            canvas.unbind_all("<MouseWheel>")
        except Exception:
            pass
        try:
            _DEX_RETRANS.remove(_retrans_dex)
        except Exception:
            pass
        win.destroy()

    # ---- 底部按钮：等距 ----
    bottom = tk.Frame(win, bg=BG_WIN)
    bottom.pack(fill="x", padx=8, pady=(0, 8))
    for c in range(4):
        bottom.columnconfigure(c, weight=1, uniform="bot")

    bottom_defs = [("备份", do_backup), ("导入", do_import),
                   ("保存", do_save), ("取消", close_editor)]
    for c, (text, cmd) in enumerate(bottom_defs):
        ttk.Button(bottom, text=text, style="Compact.TButton", command=cmd).grid(
            row=0, column=c, sticky="ew", padx=2)

    win.protocol("WM_DELETE_WINDOW", close_editor)
    win.bind("<Escape>", lambda e: close_editor())

    update_info()
    win.after(1, build_rows)

# ---------- 解密 ----------
def detect_decrypt():
    """读内存判断是否已解密：两处都等于「开」值就算已解密"""
    if not is_linked():
        return False
    for p in DECRYPT_PATCHES:
        addr = get_final_address(p["expr"])
        data = read_raw(addr, 2) if addr is not None else None
        if data is None:
            return False
        if int.from_bytes(data, "little") != int(p["on"], 16):
            return False
    return True

def refresh_decrypt_state():
    """连接后按内存实际值刷新解密状态"""
    decrypt_done["done"] = detect_decrypt()
    apply_decrypt_state()

def apply_decrypt_state():
    """已解密后按钮换成绿色文字，不可再点；并重新计算需解密的行"""
    if decrypt_done["done"]:
        btn_decrypt.pack_forget()
        lbl_decrypted.pack()
        lbl_decrypted.config(fg=DECRYPT_GREEN if is_linked() else FG_DIM)
    else:
        lbl_decrypted.pack_forget()
        btn_decrypt.pack()
        btn_decrypt.config(text="解密", style="TButton",
                           state="normal" if is_linked() else "disabled")

    for entry in ENC_ROWS:
        if entry["item"].get("requires"):
            apply_enc_state(entry)

    if STARTER_TOGGLE_BTNS:
        starter_toggle_sync_state()
        set_toggles_enabled(is_linked())

    # 分页着色 + 解密页控件的可用性
    refresh_tab_bar()
    if "VALUE_WIDGETS" in globals():
        st = "normal" if is_linked() else "disabled"
        for _w in VALUE_WIDGETS.values():
            _w["entry"].config(state=st)
            _w["read"].config(state=st)
            _w["write"].config(state=st)
        for _b in DEX_BUTTONS:
            _b.config(state=st)
        for _b in PLAYER_BUTTONS:
            _b.config(state=st)
        if globals().get("ECARD_BUTTONS"):
            ecard_apply_state()
    if BAG_UI:
        bag_apply_state()
    if BATTLE_ROWS:
        battle_apply_state()
    if BATTLE_MON_UI:
        battle_mon_apply_state()
    if EDIT.get("widgets"):
        box_apply_state()

    # 断开/失去解密后，不能停在锁着的页上
    if current_tab["key"] != "base" and not decrypt_done["done"] and not is_linked():
        switch_tab("base")
    # 美版没有 E+ 卡：如果正停在那页就退回基础页
    if current_tab["key"] == "ecard" and is_us():
        switch_tab("base")

def on_decrypt():
    threading.Thread(target=decrypt_run, daemon=True).start()

def decrypt_run():
    if not _need_link(True):
        return

    t0 = time.perf_counter()
    plan = []
    for p in DECRYPT_PATCHES:
        addr = get_final_address(p["expr"])
        if addr is None:
            lbl_status.config(text="解密失败：寻址失败（请确认游戏已加载）", fg="red")
            return
        plan.append((addr, p["on"]))

    for addr, val in plan:
        if not poke_hex(addr, val, 2):
            lbl_status.config(text=f"解密失败：写入 0x{addr:X} 失败", fg="red")
            return

    decrypt_done["done"] = True
    apply_decrypt_state()
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"解密完成（{cost:.1f}ms），请保存记录后按 ABXY 重启游戏", fg="green")
    ui_info("解密", "解密完成，请保存好记录\n按下ABXY重启游戏生效")

# ---------- 连接控制 ----------
def connect_switch():
    """点「连接」只负责起线程：网络往返全在后台，界面不会假死"""
    if connecting["on"]:
        return                      # 避免连点开出两条连接
    connecting["on"] = True
    ip = ip_entry.get().strip()     # 在主线程取完再传进去
    lbl_status.config(text="正在连接…", fg=FG_DIM)
    btn_conn.config(state="disabled")
    btn_emu.config(state="disabled")   # 两种连法互斥：走 sys-botbase 时不能再去点模拟器
    threading.Thread(target=connect_worker, args=(ip,), daemon=True).start()

def connect_worker(ip):
    """线程入口：无论中间出什么异常，都要把「连接中」标记和按钮状态恢复"""
    try:
        _connect_body(ip)
    except Exception as e:
        lbl_status.config(text=f"连接出错：{e}", fg="red")
    finally:
        connecting["on"] = False
        if not is_linked():
            try:
                btn_conn.config(state="normal")
                btn_emu.config(state="normal")
                btn_disconn.config(state="disabled")
            except Exception:
                pass

def _connect_body(ip):
    global switch_socket, main_base
    save_ip(ip)

    stop_all_locks()   # 重连前先停掉所有锁定线程

    t_conn = time.perf_counter()

    close_links()      # 旧会话（Switch / 模拟器）一起清掉，两种连法只能有一个

    try:
        switch_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        switch_socket.settimeout(3)
        switch_socket.connect((ip, PORT))
        # 关掉 Nagle：小包（一条命令 + 一个回包）如果攒包，单次往返能多出 40ms
        switch_socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    except Exception as e:
        switch_socket = None
        connecting["on"] = False
        btn_conn.config(state="normal")
        btn_emu.config(state="normal")
        lbl_status.config(text=f"连接失败：{e}", fg="red")
        return

    # 关键顺序：先把 sys-botbase 的 50ms 主循环休眠降下来。
    # 必须放在第一条查询之前，否则后面每条命令都还要多等 50ms。
    send_config(f"configure mainLoopSleepTime {MAIN_LOOP_SLEEP_MS}", timeout=0.08)

    t_rtt = time.perf_counter()
    raw_main = send_tcp("getMainNsoBase")
    rtt_ms = (time.perf_counter() - t_rtt) * 1000
    if raw_main and not raw_main.startswith("ERROR"):
        main_base = int(raw_main[-12:], 16)
        lbl_main.config(text=f"0x{main_base:X}")
    else:
        lbl_main.config(text="Error")
        
    raw_heap = send_tcp("getHeapBase")
    lbl_heap.config(text=f"0x{int(raw_heap[-12:], 16):X}" if raw_heap and not raw_heap.startswith("ERROR") else "Error")

    lbl_tid.config(text=send_tcp("getTitleID") or "Error")
    lbl_bid.config(text=send_tcp("getBuildID") or "Error")

    # ---- 延迟调优 ----
    # 试一下能不能让 Switch 自己走指针链（成功则每条操作少两个往返）
    probe_pointer_support()

    # 往返延迟：直接拿刚才那条命令的实际耗时，不再多发一次探测
    connect_ms = (time.perf_counter() - t_conn) * 1000

    _after_connect_ok()

    connecting["on"] = False
    lbl_status.config(
        text=f"已连接【{version_label()}】（{connect_ms:.0f}ms，往返 {rtt_ms:.1f}ms，"
             f"指针命令 {'开' if pointer_ok else '关'}）", fg="green")

def _after_connect_ok(enable_rows=True, auto_read=True):
    """连上之后的公共收尾：清功能状态、开按钮、读初始数据（Switch / 模拟器共用）

    auto_read=False：只解锁按钮，不预先读数值（还没识别出发版时读了也是错值）
    """
    btn_conn.config(state="disabled")
    btn_disconn.config(state="normal")

    for i in range(len(FEATURES)):
        feature_states[i] = False
        apply_feature_state(i)
        set_row_enabled(i, enable_rows)

    if not auto_read:
        # 传送门/解密/商店的状态还是靠语言与连接状态刷新
        apply_tp_state()
        apply_shop_state()
        refresh_decrypt_state()
        for entry in ENC_ROWS:
            entry["active"] = False
            apply_enc_state(entry)
        return

    # 读编号 / 版本 / CRC
    read_game_info()
    # 玩家信息不自动读取，点「读取」按钮再读
    # 数值型功能把当前值读出来显示
    refresh_counters()
    # 传送门：读一次当前地点，显示在下方居中文字里，并启动轮询
    teleport_refresh()
    teleport_watch_start()
    apply_tp_state()
    apply_shop_state()
    refresh_decrypt_state()
    for entry in ENC_ROWS:
        entry["active"] = False
        apply_enc_state(entry)

# ---------- 连接模拟器（GDB Stub） ----------
def connect_emulator():
    """点「连接模拟器」：像 NxCheats 那样一直等，模拟器一响应就自动连上"""
    if connecting["on"]:
        return
    connecting["on"] = True
    cancel = threading.Event()
    EMU_WAIT["cancel"] = cancel
    port = GDB_PORT
    _emu_status("正在连接模拟器…")
    btn_conn.config(state="disabled")      # 禁用 sys-botbase 的「连接」
    btn_emu.config(state="disabled")
    btn_disconn.config(state="normal")     # 等待期间点「断开」= 取消等待
    threading.Thread(target=connect_emu_worker, args=(GDB_HOST, port, cancel),
                     daemon=True).start()

def _emu_status(text, fg=None):
    """等待期间反复刷状态栏：窗口已关也不能抛错"""
    try:
        lbl_status.config(text=text, fg=(fg or FG_DIM))
    except Exception:
        pass

def _emu_sleep(cancel, sec):
    """可被「断开」打断的等待"""
    if cancel is None:
        time.sleep(sec)
    else:
        cancel.wait(sec)

def connect_emu_worker(host, port, cancel=None):
    try:
        _connect_emu_body(host, port, cancel)
    except _EmuCancelled:
        pass                       # 状态栏由 disconnect_switch 统一写「已取消连接模拟器」
    except Exception as e:
        _emu_status(f"模拟器连接失败：{e}", "red")
    finally:
        if EMU_WAIT.get("cancel") is cancel:
            EMU_WAIT["cancel"] = None
            EMU_WAIT["gdb"] = None
        connecting["on"] = False
        if not EMU.get("on"):
            try:
                btn_conn.config(state="normal")
                btn_emu.config(state="normal")
                btn_disconn.config(state="disabled")
            except Exception:
                pass

def _connect_emu_body(host, port, cancel=None):
    global main_base, switch_socket, pointer_ok
    stop_all_locks()

    close_links()
    pointer_ok = False
    _stop_ver_watch()

    t0 = time.perf_counter()
    # 和 NxCheats 一样：模拟器没开、GDB Stub 没响应、游戏还没起，就一直每秒重试
    while True:
        if cancel is not None and cancel.is_set():
            raise _EmuCancelled()
        g = EmuGdb(host, port, timeout=8.0)
        EMU_WAIT["gdb"] = g          # 点「断开」时直接 shutdown 这个 socket，不干等超时
        try:
            g.connect()
        except _EmuCancelled:
            raise
        except Exception:
            try: g.close()
            except Exception: pass
            _emu_status("等待模拟器开启 GDB 端口 %d…（点「断开」可取消）" % port)
            _emu_sleep(cancel, 1.0)
            continue

        try:
            _emu_status("已连上 GDB，等待游戏加载…（点「断开」可取消）")
            # 按 NxCheats 的稳定流程：暂停状态只查询，找到 main 才放行一次 c；之后自动续跑
            main_new = g.prepare(
                timeout=GDB_READY_TIMEOUT,
                cancel=cancel,
                note=lambda m: _emu_status(m))
        except _EmuCancelled:
            try: g.close()
            except Exception: pass
            raise
        except Exception:
            # 中途断开（模拟器重启 / stub 退出 / 等模块超时）：丢掉重连，接着等
            try: g.close()
            except Exception: pass
            _emu_status("等待模拟器 / 游戏加载…（点「断开」可取消）")
            _emu_sleep(cancel, 1.0)
            continue
        break

    EMU_WAIT["gdb"] = None
    EMU["gdb"] = g
    EMU["on"] = True
    main_base = main_new
    lbl_main.config(text=f"0x{main_new:X}")
    lbl_tid.config(text=g.program_id())
    try:
        lbl_bid.config(text=g.build_id())
    except Exception:
        lbl_bid.config(text="-")
    try:
        heap = g.heap_base()
        lbl_heap.config(text=f"0x{heap:X}" if heap else "-")
    except Exception:
        lbl_heap.config(text="-")

    # 连接成功就解锁：不再等「进存档/版本识别」，否则用户要干等
    if EMU.get("gdb") is not g:          # 这几毫秒里被点了「断开」
        return
    _after_connect_ok(enable_rows=True, auto_read=g.ready)

    ms = (time.perf_counter() - t0) * 1000
    if g.ready:
        lbl_status.config(
            text=f"已连接模拟器【{version_label()}】"
                 f"（{ms:.0f}ms，GDB {host}:{port}，main 0x{main_new:X}）", fg="green")
    else:
        # 版本还没识别：功能照旧解锁，后台每秒看一眼指针链，识别到了再补填版本/BID
        stop_ev = threading.Event()
        EMU["ver_stop"] = stop_ev
        threading.Thread(target=emu_version_watch, args=(stop_ev, g),
                         daemon=True).start()
        lbl_status.config(
            text=f"已连接模拟器（{ms:.0f}ms，功能已解锁，版本后台识别中…）",
            fg="green")

def disconnect_switch():
    global switch_socket, main_base
    ev_wait = EMU_WAIT.get("cancel")
    was_wait = ev_wait is not None and not EMU.get("on")
    if ev_wait is not None:
        ev_wait.set()             # 正在等模拟器：点「断开」就是取消等待
        live = EMU_WAIT.get("gdb")
        if live is not None and getattr(live, "sock", None) is not None:
            try:
                live.sock.shutdown(socket.SHUT_RDWR)   # 打断卡在 recv 上的读
            except Exception:
                pass
    _stop_ver_watch()
    stop_all_locks()          # 断开前必须停掉回写线程
    close_links()
    main_base = 0

    btn_conn.config(state="normal")
    btn_emu.config(state="normal")
    btn_disconn.config(state="disabled")

    for i in range(len(FEATURES)):
        feature_states[i] = False
        apply_feature_state(i)
        set_row_enabled(i, False)
        
    lbl_tid.config(text="-")
    lbl_bid.config(text="-")
    lbl_main.config(text="-")
    lbl_heap.config(text="-")
    clear_game_info()
    apply_tp_state()             # 已断开 → 按钮自动禁用
    shop_free_state["on"] = False
    decrypt_done["done"] = False
    apply_shop_state()
    apply_decrypt_state()
    for entry in ENC_ROWS:
        entry["active"] = False
        apply_enc_state(entry)
    teleport_set_current(None)   # 清空“当前地区”
    starter_stop_all_locks()          # 停回写，备份文件保留，重连后可还原
    legend_stop_all()
    if LEGEND_UI.get("win") is not None:
        try:
            LEGEND_UI["win"].destroy()
        except Exception:
            pass
        LEGEND_UI["win"] = None
    starter_toggle_sync_state()
    lbl_status.config(text=("已取消连接模拟器" if was_wait else "已断开连接"), fg=FG_DIM)

# ---------- 关于弹窗 ----------
def show_about(event=None):
    global about_win
    if about_win is not None and about_win.winfo_exists():
        about_win.lift()
        about_win.focus_force()
        return

    win = tk.Toplevel(root)
    about_win = win
    win.withdraw()
    win.title("关于")
    win.configure(bg=BG_WIN)
    win.resizable(False, False)
    win.transient(root)
    apply_icon(win)          # 关于窗口的标题栏图标

    body = tk.Frame(win, bg=BG_WIN)
    body.pack(fill="both", expand=True, padx=28, pady=(18, 6))

    # 有 png 的话，把图标也画在关于窗口内容里（没有 png 就只显示标题栏图标）
    if os.path.exists(ICON_PNG):
        try:
            img = tk.PhotoImage(file=ICON_PNG)
            step = max(1, img.width() // 48)
            if step > 1:
                img = img.subsample(step, step)
            _icon_refs.append(img)
            tk.Label(body, image=img, bg=BG_WIN).pack(pady=(0, 8))
        except Exception:
            pass

    tk.Label(body, text=APP_NAME, bg=BG_WIN, fg=FG_TEXT, font=FONT_UI).pack()
    tk.Label(body, text=f"版本 {APP_VERSION}", bg=BG_WIN, fg=FG_DIM, font=FONT_UI).pack(pady=(2, 0))

    ttk.Separator(body, orient="horizontal").pack(fill="x", pady=10)

    rows = [
        ("网站", "http://ruisan.blog.jp/", "http://ruisan.blog.jp/"),
        ("作者", "露易娘", None),
        ("支持", "时鹏亮", "https://shipengliang.com/"),
    ]
    info = tk.Frame(body, bg=BG_WIN)
    info.pack(fill="x")

    def open_url(url):
        try:
            webbrowser.open(url)
        except Exception:
            pass

    for r, (k, v, url) in enumerate(rows):
        tk.Label(info, text=k + "：", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
                 anchor="e").grid(row=r, column=0, sticky="e", pady=1)

        if url:
            lnk = tk.Label(info, text=v, bg=BG_WIN, fg=FG_LINK, font=FONT_LINK,
                           anchor="w", cursor="hand2")
            lnk.grid(row=r, column=1, sticky="w", padx=(2, 0), pady=1)
            lnk.bind("<Button-1>", lambda e, u=url: open_url(u))
            lnk.bind("<Enter>", lambda e, w=lnk: w.config(fg="#0B4FA8"))
            lnk.bind("<Leave>", lambda e, w=lnk: w.config(fg=FG_LINK))
        else:
            tk.Label(info, text=v, bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                     anchor="w").grid(row=r, column=1, sticky="w", padx=(2, 0), pady=1)

    ttk.Button(win, text="确定", width=10, command=win.destroy).pack(side="bottom", pady=(4, 12))

    win.update_idletasks()
    w = win.winfo_reqwidth()
    h = win.winfo_reqheight()

    center_over_root(win, w, h)

    win.deiconify()
    win.grab_set()
    win.bind("<Escape>", lambda e: win.destroy())

# ---------- 顶部菜单条 ----------
def make_menu_item(parent, text, command):
    lbl = tk.Label(parent, text=text, bg=BG_BAR, fg=FG_TEXT,
                   font=FONT_UI, padx=10, pady=2, cursor="hand2")
    lbl.pack(side=tk.LEFT)

    lbl.bind("<Button-1>", command)
    lbl.bind("<Enter>", lambda e: lbl.config(bg=BG_BAR_HOVER, fg=FG_BAR_HOVER))
    lbl.bind("<Leave>", lambda e: lbl.config(bg=BG_BAR, fg=FG_TEXT))
    return lbl

def build_menubar():
    bar = tk.Frame(root, bg=BG_BAR)
    bar.pack(side=tk.TOP, fill="x")

    make_menu_item(bar, "关于", show_about)
    make_menu_item(bar, "简体中文", lambda e=None: set_language("zh"))
    make_menu_item(bar, "日本語", lambda e=None: set_language("ja"))
    make_menu_item(bar, "English", lambda e=None: set_language("en"))

    tk.Frame(root, bg="#d8d8d8", height=1).pack(side=tk.TOP, fill="x")

# ---------- 悬停气泡提示 ----------
_TOOLTIPS = []      # 存住引用，避免被回收

def make_info_mark(parent, text, padx=(4, 0)):
    """造一个 ⓘ 图标并挂上气泡提示（全程序统一用这个样式）"""
    normal, hot = MARK_IMG_INFO, MARK_IMG_HOVER
    mark = tk.Label(parent, image=normal, bg=BG_WIN, bd=0, cursor="hand2")
    mark.pack(side=tk.LEFT, padx=padx)
    mark.bind("<Enter>", lambda e, w=mark: w.config(image=hot))
    mark.bind("<Leave>", lambda e, w=mark: w.config(image=normal))
    _TOOLTIPS.append(Tooltip(mark, text))
    return mark

class Tooltip:
    """给任意控件挂一个悬停说明（Tk 没有内置 tooltip，用无边框 Toplevel 实现）"""

    def __init__(self, widget, text, delay=350, wrap=360):
        self.widget = widget
        self.text = text
        self.src = text        # 中文原文：切语言时以它为准重算，避免来回切换后卡在译名
        self.delay = delay
        self.wrap = wrap
        self._job = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, event=None):
        self._cancel()
        self._job = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self._job is not None:
            try:
                self.widget.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def _show(self):
        if self._tip is not None or not self.text:
            return

        x = self.widget.winfo_rootx() + 14
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4

        tip = tk.Toplevel(self.widget)
        tip._no_fit = True                     # 尺寸由这里自己算，别被 _fit_toplevel 撑成 320×200
        tip.wm_overrideredirect(True)          # 无标题栏、不占任务栏
        tip.configure(bg="#8c8c8c")

        tk.Label(tip, text=self.text, justify="left",
                 bg="#FFFFE0", fg=FG_TEXT, font=FONT_UI,
                 padx=8, pady=5, wraplength=self.wrap).pack(padx=1, pady=1)

        tip.update_idletasks()
        w, h = tip.winfo_reqwidth(), tip.winfo_reqheight()
        sw, sh = tip.winfo_screenwidth(), tip.winfo_screenheight()
        if x + w > sw - 8:                     # 右边超出屏幕就往左收
            x = sw - w - 8
        if y + h > sh - 8:                     # 下面放不下就翻到上方
            y = self.widget.winfo_rooty() - h - 4

        tip.geometry(f"+{int(x)}+{int(y)}")
        self._tip = tip

    def _hide(self, event=None):
        self._cancel()
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None

# ---------- 经典分组框（标题压线、线在文字处断开） ----------
def make_group(parent, title=""):
    """
    做法：1px 细线用 highlightthickness 画；标题是"线框的兄弟控件"，
    用 place 压在顶边上（后创建的控件叠在上层，白底把线盖断），
    再用标题高度的一半做顶部内缩，让线正好从文字中间穿过。
    """
    holder = tk.Frame(parent, bg=BG_WIN)

    box = tk.Frame(holder, bg=BG_WIN, bd=0,
                   highlightthickness=1,
                   highlightbackground=BORDER_GRAY,
                   highlightcolor=BORDER_GRAY)
    box.pack(fill="both", expand=True)
    holder.inner = box          # 内容一律加到 holder.inner 里

    if title:
        cap = tk.Label(holder, text=title, bg=BG_WIN, fg=FG_DIM,
                       font=FONT_TITLE, padx=4)
        cap.place(x=TITLE_INDENT, y=0)
        cap.update_idletasks()
        half = cap.winfo_reqheight() // 2

        box.pack_configure(pady=(half, 0))          # 顶边下移，让线穿过文字中线
        tk.Frame(box, bg=BG_WIN, height=half).pack(fill="x")   # 内容避开标题
        holder.caption = cap

    return holder

# ---------- GUI 布局 ----------
root = tk.Tk()
root.withdraw()          # 先藏起来，尺寸和位置都算好再显示，避免闪一下
root.title(TITLE_DEFAULT)
root.geometry("600x800")
root.configure(bg=BG_WIN)
root.resizable(False, False)

# 上次关闭时的窗口位置：等第一次排版完成后再贴回去
_saved = load_config().get("pos")
START_POS = None
if isinstance(_saved, (list, tuple)) and len(_saved) == 2:
    try:
        START_POS = (int(_saved[0]), int(_saved[1]))
    except (TypeError, ValueError):
        START_POS = None


def _remember_pos(event=None):
    if event is not None and event.widget is not root:
        return
    try:
        WIN_POS["x"] = root.winfo_x()
        WIN_POS["y"] = root.winfo_y()
        WIN_POS["w"] = root.winfo_width()
    except Exception:
        pass


root.bind("<Configure>", _remember_pos, add="+")

# ---------- 窗口图标 ----------
def apply_icon(win):
    """
    .ico 优先（Windows 标题栏/任务栏更清晰）；没有 ico 就退回 .png。
    主窗口用 iconbitmap(default=...)：这个默认图标会被之后创建的 Toplevel 继承。
    """
    try:
        if os.path.exists(ICON_ICO):
            if win is root:
                win.iconbitmap(default=ICON_ICO)
            else:
                win.iconbitmap(ICON_ICO)
            return True
        if os.path.exists(ICON_PNG):
            img = tk.PhotoImage(file=ICON_PNG)
            _icon_refs.append(img)
            win.iconphoto(True, img)
            return True
    except Exception as e:
        pass
    return False

apply_icon(root)

# ---------- 字体 ----------
def pick_font(candidates, size):
    """按优先级找一个系统里真实存在的字体家族，都没有就回退 Tk 默认"""
    try:
        installed = set(tkfont.families(root))
        for fam in candidates:
            if fam in installed:
                return tkfont.Font(root=root, family=fam, size=size)
    except Exception:
        pass
    return tkfont.nametofont("TkDefaultFont")

# 中文界面首选微软雅黑（Win10/11 的系统 UI 字体，中英文字形一致）
FONT_UI = pick_font(["Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI"], 9)

# 分组框标题比正文小一号：标题高度就是“内容最早能开始”的位置，
# 标题越矮，内容越能贴紧顶线
FONT_TITLE = FONT_UI   # 分组框标题与正文同号（保持原字号）
# 编辑器标题（格号 + 名字）：加粗，和正文区分
FONT_HEAD = tkfont.Font(root=root, family=FONT_UI.actual("family"),
                        size=9, weight="bold")
# 超链接字体（带下划线）
FONT_LINK = tkfont.Font(root=root, family=FONT_UI.actual("family"),
                        size=9, underline=1)
# 玩家信息里的数值：与正文同号（保持原规格）
FONT_VALUE = FONT_UI

# ⓘ 徽章图片（6 倍超采样后缩小，自带抗锯齿；纯 Python 生成，不依赖 Pillow）
MARK_PNG_INFO = "iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAAAzElEQVR42q1UsQ0DIQxEYgjKlJGywg/hMSgzCiNkBEpGSZEiQ1Cm+NjRRUE85kkC0jVn++CMwZiddTrfnMD8sriQGJGRGSuQwZEZ3D2h8M4IDA8EcCtyXE/kip2l0DZyLGIZua4llJCwVPxRUHELclOrJ3Jk3xB5ALWYRw2VZIR/+4WQRU0sSTlmUHq3sVbE5AJy2eSNrSL5IFBib3tuROg1R7tCA9Z6Qh9rvWb3hLRmk2aPuYugY4uGBlKx1B7IqU9k2qOd+o3887E9AbG8H3o9wqTBAAAAAElFTkSuQmCC"
MARK_PNG_HOVER = "iVBORw0KGgoAAAANSUhEUgAAABIAAAASCAYAAABWzo5XAAAAyElEQVR42q1UsQ0DIQxEYgjKLzPE16k9BuMwQkagZJSUGYIyxcd+XRTEG54kIF1ztg/OGIw5We4anMD8sriQGJGRGRuQwZEZ3D2h8MEIDA8EcBtyXE/kjp2l0Co5FrGMXKcJJSSsFX8RVNyK3KT1RI7sFZEnUIt51FBJRvi3XwhZ1MSSlGOGRu8O1oqYXEAum3ywVSQvgkbsbc+NCO1zdCo0YK0n9LHWa3ZPqNVsatlj7ibo2KKhgWxY0gdy6hOZ9minfiP/fGwvZH7TbQRzV6kAAAAASUVORK5CYII="
MARK_IMG_INFO = tk.PhotoImage(data=MARK_PNG_INFO)
MARK_IMG_HOVER = tk.PhotoImage(data=MARK_PNG_HOVER)

# 原生 Windows 主题
style = ttk.Style()
style.theme_use('vista') 

style.configure("TFrame", background=BG_WIN)
style.configure("TLabel", background=BG_WIN, font=FONT_UI)
style.configure("TButton", font=FONT_UI) 
style.configure("TEntry", font=FONT_UI)
style.configure("TCombobox", font=FONT_UI)
# 行内按钮：高 27 → 25，省下的 2px 还给行间距，视觉上更透气
style.configure("Compact.TButton", padding=(4, 0))
# “已解密”按钮的绿色文字
style.configure("Decrypt.TButton", foreground="#1B8A2F", font=FONT_UI)
style.configure("PageOn.TButton", foreground="#2A6FDB", font=FONT_UI, padding=(4, 0))
# 二选一里“当前生效”的那个按钮：蓝字
style.configure("Active.TButton", foreground="#2A6FDB", font=FONT_UI, padding=(4, 0))

PAD_X = 15
PAD_Y = 4

# [区域 0] 菜单条（最上面）
build_menubar()

# [区域 1] 连接区
frame_conn = ttk.Frame(root)
frame_conn.pack(fill="x", padx=PAD_X, pady=(PAD_Y, 0))

ttk.Label(frame_conn, text="IP").pack(side=tk.LEFT)

# justify="center" 让输入的文字在框内居中
ip_entry = ttk.Entry(frame_conn, width=15, justify="center") 
ip_entry.insert(0, load_ip())
ip_entry.pack(side=tk.LEFT, padx=4)

btn_conn = ttk.Button(frame_conn, text="连接", width=6, command=connect_switch)
btn_conn.pack(side=tk.LEFT, padx=1)

btn_disconn = ttk.Button(frame_conn, text="断开", width=6, command=disconnect_switch, state="disabled")
btn_disconn.pack(side=tk.LEFT, padx=1)

# 模拟器直连（GDB Stub）：放在「断开」和「解密」中间，只有一个按钮，端口固定 6543
btn_emu = ttk.Button(frame_conn, text="连接模拟器", command=connect_emulator)
btn_emu.pack(side=tk.LEFT, padx=1)
make_info_mark(frame_conn, "模拟器开启GDB端口设置6543", padx=(2, 0))

# 解密位：未解密显示按钮；解密后换成绿色文字（不可点）
dec_slot = tk.Frame(frame_conn, bg=BG_WIN)
dec_slot.pack(side=tk.LEFT, padx=1)

btn_decrypt = ttk.Button(dec_slot, text="解密", width=5, command=on_decrypt, state="disabled")
btn_decrypt.pack()

lbl_decrypted = tk.Label(dec_slot, text="已解密", bg=BG_WIN, fg=DECRYPT_GREEN,
                         font=FONT_UI, pady=4)

make_info_mark(frame_conn, "解密后可解锁更多功能使用", padx=(2, 0))

# 跳过标题：放在「解密」旁边（标题画面的代码补丁，双版本）
_b_title = ttk.Button(frame_conn, text="跳过标题", width=7, state="disabled",
                      style="Compact.TButton", command=lambda: on_title_skip())
_b_title.pack(side=tk.LEFT, padx=(4, 0))

# 禁用 R 键帮助：接在「跳过标题」后面
_b_rhelp = ttk.Button(frame_conn, text="移除帮助", width=7, state="disabled",
                      style="Compact.TButton", command=lambda: on_r_help())
_b_rhelp.pack(side=tk.LEFT, padx=(4, 0))

# [区域 2] 分页栏（IP 那一行始终在它上方，不随切页消失）
tab_bar = tk.Frame(root, bg=BG_WIN)
tab_bar.pack(fill="x", padx=PAD_X, pady=(8, 4))

# 分页内容容器：一次只显示一页
pages_host = tk.Frame(root, bg=BG_WIN)
pages_host.pack(fill="both", expand=True)

page_base = tk.Frame(pages_host, bg=BG_WIN)      # 基础功能（现有全部内容）
page_enc = tk.Frame(pages_host, bg=BG_WIN)       # 遭遇功能
page_battle = tk.Frame(pages_host, bg=BG_WIN)    # 对战功能
page_decrypt = tk.Frame(pages_host, bg=BG_WIN)   # 解密功能
page_bag = tk.Frame(pages_host, bg=BG_WIN)       # 背包修改
page_event = tk.Frame(pages_host, bg=BG_WIN)     # 精灵事件
page_pokemon = tk.Frame(pages_host, bg=BG_WIN)   # 精灵修改
page_ecard = tk.Frame(pages_host, bg=BG_WIN)     # E+ 卡复刻（日版专属）

TAB_PAGES.update({
    "base": page_base, "enc": page_enc, "battle": page_battle,
    "decrypt": page_decrypt,
    "bag": page_bag, "event": page_event, "pokemon": page_pokemon,
    "ecard": page_ecard,
})

for _name, _key, _locked in TAB_DEFS:
    _t = tk.Label(tab_bar, text=_name, bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
                  padx=4, pady=4, cursor="hand2")
    _t.pack(side=tk.LEFT, padx=(0, 2))
    _t.bind("<Button-1>", lambda e, k=_key: switch_tab(k))
    TAB_LABELS[_key] = _t

# [区域 3] 信息区
frame_info = make_group(page_base, "信息")
frame_info.pack(fill="x", padx=PAD_X, pady=(4, 4))

inner_info = tk.Frame(frame_info.inner, bg=BG_WIN)
inner_info.pack(fill="x", padx=10, pady=(2, 5))

# 信息栏的上下行距：只改这一个数字
INFO_ROW_PAD = 3
INFO_COL_GAP = 24      # 左半（TID/BID）与右半（MAIN/HEAP）之间的横向间距

# --- 左侧：TID / BID / MAIN / HEAP ---
left_info = tk.Frame(inner_info, bg=BG_WIN)
left_info.pack(side=tk.LEFT)

def info_caption(parent, text, row, col, padx=(0, 6)):
    """灰字标题：统一左对齐"""
    lbl = tk.Label(parent, text=text, bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
                   anchor="w", bd=0, padx=0, pady=0)
    lbl.grid(row=row, column=col, sticky="w", padx=padx, pady=INFO_ROW_PAD)
    return lbl

def info_value(parent, row, col, width):
    """黑字数值：统一左对齐 + 固定宽度，列不会跳动"""
    lbl = tk.Label(parent, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                   anchor="w", width=width, bd=0, padx=0, pady=0)
    lbl.grid(row=row, column=col, sticky="w", pady=INFO_ROW_PAD)
    return lbl

info_caption(left_info, "TID:", 0, 0)
lbl_tid = info_value(left_info, 0, 1, 17)
lbl_tid.grid_configure(padx=(0, INFO_COL_GAP))

info_caption(left_info, "BID:", 1, 0)
lbl_bid = info_value(left_info, 1, 1, 17)
lbl_bid.grid_configure(padx=(0, INFO_COL_GAP))

# TID/BID 是 16 位十六进制，实测 116px；原来的 width=16（即 112px）会裁掉最后一个字符，
# 所以给到 18 字符宽。MAIN/HEAP 整体靠 INFO_COL_GAP 往右推
info_caption(left_info, "MAIN:", 0, 2)
lbl_main = info_value(left_info, 0, 3, 16)

info_caption(left_info, "HEAP:", 1, 2)
lbl_heap = info_value(left_info, 1, 3, 16)

# --- 右侧：编号 / 版本 / CRC 横排 ---
right_info = tk.Frame(inner_info, bg=BG_WIN)
right_info.pack(side=tk.RIGHT, padx=(12, 2))

stat_cols = [("编号", "code"), ("版本", "rom"), ("CRC", "crc")]
for c, (cap, key) in enumerate(stat_cols):
    tk.Label(right_info, text=cap, bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
             bd=0, padx=0, pady=0).grid(row=0, column=c, padx=4, pady=INFO_ROW_PAD)
    val = tk.Label(right_info, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                   width=6, anchor="center", bd=0, padx=0, pady=0)
    val.grid(row=1, column=c, padx=4, pady=INFO_ROW_PAD)
    info_labels[key] = val

# [区域 3] 功能面板
frame_features = make_group(page_base, "功能")
frame_features.pack(fill="both", expand=True, padx=PAD_X, pady=(0, 4))

feature_buttons = {}      # index -> 开关按钮（普通型 / 锁定型）
feature_labels = {}       # index -> 名字 Label
counter_widgets = {}      # index -> {"minus", "plus", "value"}（数值型）

# 两栏布局：每栏一列，均匀分宽
grid_box = tk.Frame(frame_features.inner, bg=BG_WIN)
grid_box.pack(fill="both", expand=True, padx=6, pady=(0, 4))
grid_box.columnconfigure(0, weight=1, uniform="col")
grid_box.columnconfigure(1, weight=1, uniform="col")

for i, feat in enumerate(FEATURES):
    col = 0 if i < COL_SPLIT else 1
    r = i if col == 0 else i - COL_SPLIT

    cell = tk.Frame(grid_box, bg=BG_WIN)
    cell.grid(row=r, column=col, sticky="ew",
              padx=(0, 10) if col == 0 else (10, 0), pady=1)

    if feat.get("type") == "duo":
        # 二选一：右侧两个小按钮（先 pack 右边的「升级」，再 pack 「好感>220」）
        wrap = tk.Frame(cell, bg=BG_WIN)
        wrap.pack(side=tk.RIGHT)
        btns = {}
        for label, val in reversed(feat["options"]):
            # 「升级」和上下的「开启」一样宽；文字长的按实际字数放宽，不然会被裁掉
            w = 6 if label == "升级" else sum(2 if ord(ch) > 127 else 1 for ch in label)
            b = ttk.Button(wrap, text=label, width=w, state="disabled",
                           style="Compact.TButton",
                           command=lambda idx=i, l=label, v=val:
                           on_duo_click(idx, l, v))
            b.pack(side=tk.RIGHT, padx=(3, 0))
            btns[label] = b
        DUO_WIDGETS[i] = btns
    elif feat.get("type") == "counter":
        # 右侧三个控件： —  值  +   （pack 从右往左摆，所以先 pack +）
        plus = ttk.Button(cell, text="+", width=3, state="disabled",
                          command=lambda idx=i: on_adjust_click(idx, 1))
        plus.pack(side=tk.RIGHT, padx=(2, 0))
        val = tk.Label(cell, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI,
                       width=4, anchor="center")
        val.pack(side=tk.RIGHT)
        minus = ttk.Button(cell, text="−", width=3, state="disabled",
                           command=lambda idx=i: on_adjust_click(idx, -1))
        minus.pack(side=tk.RIGHT)
        counter_widgets[i] = {"minus": minus, "plus": plus, "value": val}
    else:
        btn = ttk.Button(cell, text="开启", width=6, state="disabled",
                         style="Compact.TButton",
                         command=lambda idx=i: on_btn_click(idx))
        btn.pack(side=tk.RIGHT)
        feature_buttons[i] = btn

    # 用 tk.Label 而不是 ttk.Label：颜色控制更直接
    name_lbl = tk.Label(cell, text=feat["name"], bg=BG_WIN, fg=FG_TEXT,
                        font=FONT_UI, anchor="w")
    name_lbl.pack(side=tk.LEFT)
    if feat.get("hint"):
        make_info_mark(cell, feat["hint"], padx=(4, 0))
    tk.Frame(cell, bg=BG_WIN).pack(side=tk.LEFT, fill="x", expand=True)
    feature_labels[i] = name_lbl

    feature_states[i] = False

# [区域 4] 传送门
frame_tp = make_group(page_base, "传送门")
frame_tp.pack(fill="x", padx=PAD_X, pady=(0, 4))

# 使用说明（在下拉框上方）：一行显示完，高亮色
hint_tp = tk.Label(frame_tp.inner,
                   text="选择区域点击启用，进入设施可到达指定位置",
                   bg=BG_WIN, fg=FG_HINT, font=FONT_UI,
                   anchor="center", justify="center")
hint_tp.pack(fill="x", padx=10, pady=(1, 1))

tp_row = tk.Frame(frame_tp.inner, bg=BG_WIN)
tp_row.pack(fill="x", padx=10, pady=(1, 1))

# 不用 textvariable：选中项按下标取，当前地点另外用下面一行居中文字显示
# 名字有重复的（例如「不归之穴」出现十几次），补上代码才分得清
tp_count = {}
for _n, _v in TELEPORT_LIST:
    tp_count[_n] = tp_count.get(_n, 0) + 1
TP_DISPLAY = [f"{n}（{v}）" if tp_count[n] > 1 else n for n, v in TELEPORT_LIST]

tp_combo = ttk.Combobox(tp_row, values=TP_DISPLAY, state="normal", height=20)
tp_combo.pack(side=tk.LEFT, fill="x", expand=True)
tp_combo.bind("<<ComboboxSelected>>", on_teleport_select)
tp_combo.bind("<Return>", on_tp_enter)

btn_tp = ttk.Button(tp_row, text="启用", width=6, state="disabled",
                    style="Compact.TButton", command=on_tp_click)
btn_tp.pack(side=tk.LEFT, padx=(6, 0))

# 当前地区：单独一行，居中
tp_cur = tk.Label(frame_tp.inner, text="当前地区：-", bg=BG_WIN, fg=FG_DIM,
                  font=FONT_UI, anchor="center")
tp_cur.pack(fill="x", padx=10, pady=(0, 3))

# [区域 5] 杂货店
frame_shop = make_group(page_base, "杂货店")
frame_shop.pack(fill="x", padx=PAD_X, pady=(0, 4))

# 说明文字（在下拉框上方）：一行显示完，高亮色
sh_hint = tk.Label(frame_shop.inner,
                   text="商店购物可通过此功能自定义，请进入商店购买界面后进行锁定",
                   bg=BG_WIN, fg=FG_HINT, font=FONT_UI,
                   anchor="center", justify="center")
sh_hint.pack(fill="x", padx=10, pady=(1, 1))

# 四项排成一行：道具 / 金额 / 数量 / 锁定
shop_row = tk.Frame(frame_shop.inner, bg=BG_WIN)
shop_row.pack(fill="x", padx=10, pady=(1, 3))

tk.Label(shop_row, text="道具", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI).pack(side=tk.LEFT)

shop_combo = ttk.Combobox(shop_row, values=[n for n, _ in SHOP_LIST],
                          state="readonly", width=14, height=20)
shop_combo.pack(side=tk.LEFT, padx=(3, 4))
shop_combo.bind("<<ComboboxSelected>>", on_shop_select)

tk.Label(shop_row, text="金额", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI).pack(side=tk.LEFT)

# 只允许输入数字，位数与上限一致（金额 6 位、数量 2 位）
v_money = (root.register(lambda p: p == "" or (p.isdigit() and len(p) <= len(str(SHOP_MONEY_MAX)))), "%P")
v_qty = (root.register(lambda p: p == "" or (p.isdigit() and len(p) <= len(str(SHOP_QTY_MAX)))), "%P")

shop_money_entry = ttk.Entry(shop_row, width=6, justify="center",
                             validate="key", validatecommand=v_money)
shop_money_entry.insert(0, "0")
shop_money_entry.pack(side=tk.LEFT, padx=(3, 4))
shop_money_entry.bind("<KeyRelease>", on_shop_entry_change)

tk.Label(shop_row, text="数量", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI).pack(side=tk.LEFT)

shop_qty_entry = ttk.Entry(shop_row, width=4, justify="center",
                           validate="key", validatecommand=v_qty)
shop_qty_entry.insert(0, "0")
shop_qty_entry.pack(side=tk.LEFT, padx=(3, 4))
shop_qty_entry.bind("<KeyRelease>", on_shop_entry_change)

# 锁定紧跟在数量后面
btn_shop = ttk.Button(shop_row, text="锁定", width=6, state="disabled",
                      style="Compact.TButton", command=on_shop_click)
btn_shop.pack(side=tk.LEFT)

# 0 元购放最右：先 pack 按钮（贴右边缘），再 pack 文字（落在按钮左边）
btn_free = ttk.Button(shop_row, text="开启", width=6, state="disabled",
                      style="Compact.TButton", command=on_free_click)
btn_free.pack(side=tk.RIGHT)

free_lbl = tk.Label(shop_row, text="免费购物", bg=BG_WIN, fg=FG_TEXT, font=FONT_UI)
free_lbl.pack(side=tk.RIGHT, padx=(0, 2))

# [区域 6] 遭遇功能页：遭遇定制 + 洞窟遭遇
frame_enc = make_group(page_enc, "遭遇定制")
frame_enc.pack(fill="x", padx=PAD_X, pady=(4, 4))
# 捕获/钓鱼 4 项：两列
enc_place_grid(frame_enc.inner, ENCOUNTER_FEATURES, 2)
# 全局遭遇：闪光独占一行；下面两列「遭遇种族 | 性别」「LV | 性格」
_gen = ENCOUNTER_TABS[0]["items"]
_by_name = {it["name"]: it for it in _gen}

_enc_box = tk.Frame(frame_enc.inner, bg=BG_WIN)
_enc_box.pack(fill="x", padx=8, pady=(2, 4))
for _c in range(2):
    _enc_box.columnconfigure(_c, weight=1, uniform="encg2")

_enc_slots = [("闪光", 0, 0), ("遭遇种族", 1, 0), ("性别", 1, 1),
              ("LV", 2, 0), ("性格", 2, 1)]
_used = set()
for _nm, _r, _c in _enc_slots:
    _it = _by_name.get(_nm)
    if _it is None:
        continue
    _used.add(_nm)
    _cell = tk.Frame(_enc_box, bg=BG_WIN)
    _cell.grid(row=_r, column=_c, sticky="ew", pady=1,
               padx=(0, 10) if _c == 0 else (10, 0))
    enc_make_row(_cell, _it)

# 以后新加的条目接在后面，不会丢
for _i, _it in enumerate(it for it in _gen if it["name"] not in _used):
    _cell = tk.Frame(_enc_box, bg=BG_WIN)
    _cell.grid(row=3 + _i // 2, column=_i % 2, sticky="ew", pady=1,
               padx=(0, 10) if _i % 2 == 0 else (10, 0))
    enc_make_row(_cell, _it)

frame_cave = make_group(page_enc, "洞窟遭遇")
frame_cave.pack(fill="x", padx=PAD_X, pady=(0, 4))

# 说明：石室那 7 项改的是未知图腾的样子（每个石室 12 个位置，对应 27 种形态）
tk.Label(frame_cave.inner, text="可对所在石室自定义未知图腾的形态",
         bg=BG_WIN, fg=FG_HINT, font=FONT_UI,
         anchor="center", justify="center").pack(fill="x", padx=10, pady=(0, 2))

# 7 个石室 + 变幻洞窟
_cave_items = []
for _tab in ENCOUNTER_TABS[1:]:
    _cave_items.extend(_tab["items"])
enc_place_grid(frame_cave.inner, _cave_items, 2)

# [区域 7] 玩家信息（其他功能上方）
frame_player = make_group(page_decrypt, "玩家信息")
frame_player.pack(fill="x", padx=PAD_X, pady=(4, 0))

# ---- 顶部：形象 + 身份信息（两列，值用大字号）----
p_top = tk.Frame(frame_player.inner, bg=BG_WIN)
p_top.pack(fill="x", padx=10, pady=(4, 2))

# 精灵捕获总数改到「游戏时间」那一行的右侧（在 ident 网格里，见下方）


# 整块（图片 + 身份信息）在框内居中
holder = tk.Frame(p_top, bg=BG_WIN)
holder.pack(anchor="center")

icon_box = tk.Frame(holder, bg=BG_WIN, width=40, height=55)
icon_box.pack(side=tk.LEFT, padx=(0, 18))
icon_box.pack_propagate(False)

lbl_player_icon = tk.Label(icon_box, bg=BG_WIN, fg=FG_DIM, font=FONT_UI, text="")
lbl_player_icon.pack(fill="both", expand=True)

ident = tk.Frame(holder, bg=BG_WIN)
ident.pack(side=tk.LEFT)

def ident_pair(f, row, col):
    """一格：灰色小标签 + 大字号数值"""
    cell = tk.Frame(ident, bg=BG_WIN)
    cell.grid(row=row, column=col, sticky="w", padx=(0, 26), pady=3)

    name_box = tk.Frame(cell, bg=BG_WIN, width=62, height=18)
    PLAYER_IDENT_BOXES.append(name_box)
    name_box.pack(side=tk.LEFT)
    name_box.pack_propagate(False)
    tk.Label(name_box, text=f["label"], bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
             anchor="w").pack(fill="both")

    val = tk.Label(cell, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_VALUE,
                   anchor="w")
    val.pack(side=tk.LEFT)
    PLAYER_LABELS[f["key"]] = val
    return val

_ident = {f["key"]: f for f in PLAYER_FIELDS if f["kind"] != "u32"}

_pairs = [
    ("name", "rival"),
    ("tid", "play_time"),
    ("sid", "hall_time"),
]
for _r, (_lk, _rk) in enumerate(_pairs):
    if _lk in _ident:
        ident_pair(_ident[_lk], _r, 0)
    if _rk in _ident:
        ident_pair(_ident[_rk], _r, 1)

# ---- 精灵捕获总数：和「游戏时间」同一行（下面第 2 行），放在它右侧 ----
p_caught = tk.Frame(ident, bg=BG_WIN)
p_caught.grid(row=1, column=2, sticky="w", padx=(30, 0), pady=3)

tk.Label(p_caught, text="精灵捕获总数", bg=BG_WIN, fg=FG_DIM,
         font=FONT_UI).pack(side=tk.LEFT)
make_info_mark(p_caught,
               "名人堂后捕获数不足 60 可在这里修改\n"
               "以便获得正式全国图鉴Flag",
               padx=(4, 6))

caught_entry = ttk.Entry(p_caught, width=11, justify="center", state="disabled",
                         validate="key",
                         validatecommand=(root.register(
                             lambda s: s == "" or (s.isdigit() and len(s) <= 10)),
                             "%P"))
caught_entry.pack(side=tk.LEFT)

btn_caught_write = ttk.Button(p_caught, text="写入", width=6, state="disabled",
                              style="Compact.TButton",
                              command=lambda: threading.Thread(
                                  target=player_write_caught, daemon=True).start())
btn_caught_write.pack(side=tk.LEFT, padx=(6, 0))
PLAYER_BUTTONS.append(caught_entry)
PLAYER_BUTTONS.append(btn_caught_write)


def _caught_fix(event=None):
    """超过 4294967295 直接压回上限"""
    txt = caught_entry.get().strip()
    if txt.isdigit() and int(txt) > CAUGHT_TOTAL_MAX:
        caught_entry.delete(0, tk.END)
        caught_entry.insert(0, str(CAUGHT_TOTAL_MAX))

caught_entry.bind("<KeyRelease>", _caught_fix)
caught_entry.bind("<FocusOut>", _caught_fix)

# ---- 统计项：三列，标签左/数值右 ----
p_stats = tk.Frame(frame_player.inner, bg=BG_WIN)
p_stats.pack(fill="x", padx=10, pady=(4, 5))

_stats = [f for f in PLAYER_FIELDS if f["kind"] == "u32"]
S_COLS = 3
S_PER_COL = (len(_stats) + S_COLS - 1) // S_COLS
for _sc in range(S_COLS):
    p_stats.columnconfigure(_sc, weight=1, uniform="pstat")

for _i, _f in enumerate(_stats):
    _col = min(_i // S_PER_COL, S_COLS - 1)
    _row = _i % S_PER_COL

    _cell = tk.Frame(p_stats, bg=BG_WIN)
    _cell.grid(row=_row, column=_col, sticky="ew",
               padx=(0, 10) if _col == 0 else (6, 4), pady=1)
    _cell.columnconfigure(0, weight=1)

    tk.Label(_cell, text=_f["label"], bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
             anchor="w").grid(row=0, column=0, sticky="w")
    _v = tk.Label(_cell, text="-", bg=BG_WIN, fg=FG_TEXT, font=FONT_VALUE, anchor="e")
    _v.grid(row=0, column=1, sticky="e")
    PLAYER_LABELS[_f["key"]] = _v

# 读取按钮放在统计区剩余空位
_next = len(_stats)
_acol = min(_next // S_PER_COL, S_COLS - 1)
_arow = _next % S_PER_COL
_btn_cell = tk.Frame(p_stats, bg=BG_WIN)
_btn_cell.grid(row=_arow, column=_acol, sticky="ew",
               padx=(0, 10) if _acol == 0 else (6, 4), pady=1)

btn_player_read = ttk.Button(_btn_cell, text="读取", width=6, state="disabled",
                             style="Compact.TButton",
                             command=lambda: threading.Thread(target=player_read_all, daemon=True).start())
btn_player_read.pack(side=tk.RIGHT)
PLAYER_BUTTONS.append(btn_player_read)

# [区域 8] 解密功能页：其他功能
frame_values = make_group(page_decrypt, "其他功能")
frame_values.pack(fill="x", padx=PAD_X, pady=(4, 4))

VALUE_WIDGETS = {}
DEX_BUTTONS = []

# ---- 两列排版：每列 5 行 ----
GRID_COLS = 2
PER_COL = 5
LABEL_W = 120        # 标签列最小宽（「对战搜寻器无限使用」实测 108px，留余量）
BTN_W = 6            # 与基础功能页的按钮同宽

OTHER_ORDER = [
    ("value", "money"),
    ("value", "coin"),
    ("lock", "开启喷雾"),
    ("lock", "山洞常亮"),
    ("block", "wild_reset"),
    ("lock", "狩猎地带球MAX"),
    ("lock", "狩猎地步数MAX"),
    ("lock", "对战搜寻器无限使用"),
    ("block", "trainer_beaten"),
    ("block", "trainer_rematch"),
]

grid2 = tk.Frame(frame_values.inner, bg=BG_WIN)
grid2.pack(fill="x", padx=10, pady=(3, 4))
for _c in range(GRID_COLS):
    grid2.columnconfigure(_c, weight=1, uniform="oth")

_place = {"i": 0}

def other_cell(label_text):
    """一行两格：左边固定宽标签，右边控件靠右"""
    i = _place["i"]
    _place["i"] += 1
    col = min(i // PER_COL, GRID_COLS - 1)
    r = i % PER_COL

    cell = tk.Frame(grid2, bg=BG_WIN)
    cell.grid(row=r, column=col, sticky="ew",
              padx=(0, 8) if col == 0 else (8, 0), pady=1)
    cell.columnconfigure(0, minsize=LABEL_W)   # 标签列最小宽
    cell.columnconfigure(1, weight=1)         # 多余空间给标签列，控件被推到右边

    # 标签不固定宽度：按文字自然宽度，再用列的 minsize 保证对齐，长名字不会被截
    lbl = tk.Label(cell, text=label_text, bg=BG_WIN, fg=FG_TEXT,
                   font=FONT_UI, anchor="w")
    lbl.grid(row=0, column=0, sticky="w")

    ctrl = tk.Frame(cell, bg=BG_WIN)
    ctrl.grid(row=0, column=2, sticky="e")
    return cell, lbl, ctrl

def build_value_row(f):
    _, lbl, ctrl = other_cell(f["label"])

    # 硬限制：不能超过该字段的上限（金钱 999999 / 代币 9999）
    maxv = f.get("max", 999999)
    vcmd = (root.register(lambda p, mx=maxv: p == "" or (p.isdigit() and int(p) <= mx)), "%P")
    entry = ttk.Entry(ctrl, width=7, justify="center",
                      validate="key", validatecommand=vcmd, state="disabled")
    entry.pack(side=tk.LEFT, padx=(0, 6))

    br = ttk.Button(ctrl, text="读取", width=BTN_W, state="disabled", style="Compact.TButton",
                    command=lambda: threading.Thread(target=value_read, args=(f["key"],), daemon=True).start())
    br.pack(side=tk.LEFT, padx=(0, 3))

    bw = ttk.Button(ctrl, text="写入", width=BTN_W, state="disabled", style="Compact.TButton",
                    command=lambda: threading.Thread(target=value_write, args=(f["key"],), daemon=True).start())
    bw.pack(side=tk.LEFT)

    VALUE_WIDGETS[f["key"]] = {"entry": entry, "read": br, "write": bw}

def build_lock_row(lf):
    _, lbl, ctrl = other_cell(lf["name"])
    btn = ttk.Button(ctrl, text="开启", width=BTN_W, state="disabled", style="Compact.TButton")
    btn.pack(side=tk.LEFT)

    entry = {"item": lf, "label": lbl, "btn": btn, "job": None}
    btn.config(command=lambda e=entry: threading.Thread(target=lock_do, args=(e,), daemon=True).start())
    LOCK_ROWS.append(entry)
    DEX_BUTTONS.append(btn)

def build_block_row(idx):
    bf = BLOCK_FEATURES[idx]
    _, lbl, ctrl = other_cell(bf["label"])

    bk = ttk.Button(ctrl, text="备份", width=BTN_W, state="disabled", style="Compact.TButton",
                    command=lambda: threading.Thread(target=block_export, args=(idx,), daemon=True).start())
    bk.pack(side=tk.LEFT, padx=(0, 3))

    rs = ttk.Button(ctrl, text="恢复", width=BTN_W, state="disabled", style="Compact.TButton",
                    command=lambda: block_import(idx))
    rs.pack(side=tk.LEFT, padx=(0, 3))

    on = ttk.Button(ctrl, text="启用", width=BTN_W, state="disabled", style="Compact.TButton",
                    command=lambda: threading.Thread(target=block_apply, args=(idx,), daemon=True).start())
    on.pack(side=tk.LEFT)

    DEX_BUTTONS.extend([bk, rs, on])

_block_index = {b["key"]: i for i, b in enumerate(BLOCK_FEATURES)}

for _kind, _key in OTHER_ORDER:
    if _kind == "value":
        build_value_row(next(f for f in VALUE_FIELDS if f["key"] == _key))
    elif _kind == "lock":
        build_lock_row(next(lf for lf in LOCK_FEATURES if lf["name"] == _key))
    else:
        build_block_row(_block_index[_key])

# 培育屋 / 老虎机 并排两列
pair_row = tk.Frame(page_decrypt, bg=BG_WIN)
pair_row.pack(fill="x", padx=PAD_X, pady=(4, 4))
pair_row.columnconfigure(0, weight=1, uniform="pair")
pair_row.columnconfigure(1, weight=1, uniform="pair")

frame_breed = make_group(pair_row, "培育屋")
frame_breed.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

breed_box = tk.Frame(frame_breed.inner, bg=BG_WIN)
breed_box.pack(fill="x", padx=10, pady=(3, 5))

for _bi, _bf in enumerate(BREED_FEATURES):
    _cell = tk.Frame(breed_box, bg=BG_WIN)
    _cell.pack(fill="x", pady=1)
    _cell.columnconfigure(0, weight=1)

    _lbl = tk.Label(_cell, text=_bf["name"], bg=BG_WIN, fg=FG_TEXT,
                    font=FONT_UI, anchor="w")
    _lbl.grid(row=0, column=0, sticky="w")

    if _bf["type"] == "shot":
        _btn = ttk.Button(_cell, text="启用", width=6, state="disabled",
                          style="Compact.TButton",
                          command=lambda b=_bf: threading.Thread(target=breed_shot, args=(b,), daemon=True).start())
    else:
        _btn = ttk.Button(_cell, text="开启", width=6, state="disabled",
                          style="Compact.TButton")
        _item = {"name": _bf["name"],
                 "patches": [(_bf["expr"], _bf["value"], _bf.get("size", 1))]}
        if _bf.get("ver_expr"):
            _item["ver_expr"] = _bf["ver_expr"]
        _entry = {"item": _item, "label": _lbl, "btn": _btn, "job": None}
        _btn.config(command=lambda e=_entry: threading.Thread(target=lock_do, args=(e,), daemon=True).start())
        LOCK_ROWS.append(_entry)

    _btn.grid(row=0, column=1, sticky="e")
    DEX_BUTTONS.append(_btn)

# 老虎机
frame_slot = make_group(pair_row, "老虎机")
frame_slot.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

slot_box = tk.Frame(frame_slot.inner, bg=BG_WIN)
slot_box.pack(fill="x", padx=10, pady=(3, 5))

for _si, _sf in enumerate(SLOT_FEATURES):
    _cell = tk.Frame(slot_box, bg=BG_WIN)
    _cell.pack(fill="x", pady=1)
    _cell.columnconfigure(0, weight=1)

    _lbl = tk.Label(_cell, text=_sf["name"], bg=BG_WIN, fg=FG_TEXT,
                    font=FONT_UI, anchor="w")
    _lbl.grid(row=0, column=0, sticky="w")

    _btn = ttk.Button(_cell, text="开启", width=6, state="disabled",
                      style="Compact.TButton")
    _btn.grid(row=0, column=2, sticky="e")

    if _sf["type"] == "input":
        _vcmd = (root.register(lambda p: p == "" or (p.isdigit() and int(p) <= SLOT_PAYOUT_MAX)), "%P")
        _entry = ttk.Entry(_cell, width=6, justify="center", validate="key",
                           validatecommand=_vcmd, state="disabled")
        _entry.grid(row=0, column=1, padx=(0, 4))

        _row = {"item": {"name": _sf["name"], "patches": []},
                "label": _lbl, "btn": _btn, "job": None, "entry": _entry}
        _btn.config(text="写入")
        _btn.config(command=lambda r=_row: threading.Thread(target=slot_payout_send, args=(r,), daemon=True).start())
        PLAYER_BUTTONS.append(_entry)
        DEX_BUTTONS.append(_btn)
        continue
    else:
        _row = {"item": {"name": _sf["name"], "patches": _sf["patches"]},
                "label": _lbl, "btn": _btn, "job": None}
        _btn.config(command=lambda r=_row: threading.Thread(target=lock_do, args=(r,), daemon=True).start())

    LOCK_ROWS.append(_row)
    DEX_BUTTONS.append(_btn)

tk.Label(frame_slot.inner, text="玉虹市的游戏城功能", bg=BG_WIN, fg=FG_HINT,
         font=FONT_UI, anchor="center").pack(fill="x", padx=12, pady=(0, 4))

# 背包修改页：分类（居中、带图标）+ 滚动格子列表
_bag_tabs = tk.Frame(page_bag, bg=BG_WIN)
_bag_tabs.pack(pady=(6, 4))

BAG_TAB_LABELS = {}
for _bi, _bp in enumerate(BAG_POCKETS):
    _ico = bag_pocket_icon(_bp)
    _t = tk.Label(_bag_tabs, text=_bp["label"], bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
                  image=_ico if _ico is not None else "", compound="left",
                  padx=5, pady=2, cursor="hand2")
    _t.pack(side=tk.LEFT, padx=(0, 1))
    _t.bind("<Button-1>", lambda e, n=_bi: bag_show_page(n))
    BAG_TAB_LABELS[_bi] = _t

_bag_body = tk.Frame(page_bag, bg=BG_WIN)
_bag_body.pack(fill="x", padx=PAD_X, pady=(2, 4))

_bag_view = tk.Frame(_bag_body, bg=BG_WIN)
_bag_view.pack(fill="both", expand=True)

_bag_canvas = tk.Canvas(_bag_view, bg=BG_WIN, highlightthickness=0,
                        height=BAG_LIST_H, yscrollincrement=28, width=420)
_bag_vsb = ttk.Scrollbar(_bag_view, orient="vertical", command=_bag_canvas.yview)
_bag_canvas.configure(yscrollcommand=_bag_vsb.set)
_bag_vsb.pack(side="right", fill="y")
_bag_canvas.pack(side="left", fill="both", expand=True)

_bag_inner = tk.Frame(_bag_canvas, bg=BG_WIN)
_bag_win = _bag_canvas.create_window((0, 0), window=_bag_inner, anchor="nw")
_bag_canvas.bind("<Configure>",
                 lambda e: _bag_canvas.itemconfigure(_bag_win, width=e.width))
_bag_inner.bind("<Configure>",
                lambda e: _bag_canvas.configure(scrollregion=_bag_canvas.bbox("all")))

_bag_inner.columnconfigure(0, minsize=26)
_bag_inner.columnconfigure(1, weight=1)
_bag_inner.columnconfigure(2, minsize=46)
_bag_inner.columnconfigure(3, minsize=52)
_bag_inner.columnconfigure(4, weight=0)

BAG_UI.update({"grid": _bag_inner, "canvas": _bag_canvas})

# 表头（跟着列表一起滚）
tk.Label(_bag_inner, text="", bg=BG_WIN, font=FONT_UI).grid(row=0, column=0, padx=(0, 4))
tk.Label(_bag_inner, text="道具", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
         anchor="center").grid(row=0, column=1)
tk.Label(_bag_inner, text="数量", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
         anchor="center").grid(row=0, column=2, padx=(8, 0))
tk.Label(_bag_inner, text="操作", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
         anchor="center").grid(row=0, column=3, padx=(8, 0))

for _w in (_bag_canvas, _bag_inner):
    _w.bind("<MouseWheel>", bag_on_wheel, add="+")

# 底部：已用格数（写入只靠每格单独的「写入」按钮）
_bag_act = tk.Frame(_bag_body, bg=BG_WIN)
_bag_act.pack(fill="x", pady=(5, 0))

_b_count = tk.Label(_bag_act, text="已用 0 / 0 格", bg=BG_WIN, fg=FG_DIM, font=FONT_UI)
_b_count.pack(side=tk.RIGHT)

BAG_UI.update({"count": _b_count})

bag_show_page(0, False)


# 对战功能页：队伍按钮 + 我方 / 敌方 两栏
_battle_top = tk.Frame(page_battle, bg=BG_WIN)
_battle_top.pack(fill="x", padx=PAD_X, pady=(4, 0))

def _battle_top_item(it):
    """顶部行的小开关：名字 + ⓘ 备注 + 按钮（和对战两栏的条目共用 BATTLE_ROWS 状态机）"""
    hint = it.get("hint")
    lbl = tk.Label(_battle_top, text=it["name"], bg=BG_WIN, fg=FG_TEXT,
                   font=FONT_UI, anchor="w")
    lbl.pack(side=tk.LEFT, padx=(0, 3 if hint else 4))
    if hint:
        make_info_mark(_battle_top, hint, padx=(0, 10))
    btn = ttk.Button(_battle_top,
                     text=("启用" if it["type"] == "shot" else "开启"),
                     width=6, state="disabled", style="Compact.TButton")
    btn.pack(side=tk.LEFT, padx=(0, 14))
    entry = {"item": it, "label": lbl, "btn": btn, "buttons": None,
             "job": None, "active": None}
    handler = battle_toggle if it["type"] == "toggle" else battle_click
    btn.config(command=lambda e=entry, h=handler:
               threading.Thread(target=h, args=(e,), daemon=True).start())
    BATTLE_ROWS.append(entry)
    DEX_BUTTONS.append(btn)
    return entry


for _bt in BATTLE_TOP:
    _battle_top_item(_bt)

_b_party = ttk.Button(_battle_top, text="训练家队伍", width=10, state="disabled",
                      style="Compact.TButton", command=open_party_window)
_b_party.pack(side=tk.RIGHT)
DEX_BUTTONS.append(_b_party)

_battle_pair = tk.Frame(page_battle, bg=BG_WIN)
_battle_pair.pack(fill="x", padx=PAD_X, pady=(4, 4))
_battle_pair.columnconfigure(0, weight=1, uniform="battle")
_battle_pair.columnconfigure(1, weight=1, uniform="battle")

build_battle_group(_battle_pair, "我方", BATTLE_MINE).grid(
    row=0, column=0, sticky="nsew", padx=(0, 5))
build_battle_group(_battle_pair, "敌方", BATTLE_FOE).grid(
    row=0, column=1, sticky="nsew", padx=(5, 0))

for _i, _side in enumerate(BATTLE_MON_SIDES):
    build_mon_group(_battle_pair, _side).grid(
        row=1, column=_i, sticky="nsew",
        padx=(0, 5) if _i == 0 else (5, 0), pady=(8, 0))

# 精灵修改页：左侧编辑器 + 右侧箱子
_pk = tk.Frame(page_pokemon, bg=BG_WIN)
_pk.pack(fill="both", expand=True, padx=PAD_X, pady=(4, 6))
_pk.columnconfigure(0, minsize=300)
_pk.rowconfigure(0, weight=1)          # 两栏一起向下排满窗口高度

frame_edit = make_group(_pk, "精灵编辑")
frame_edit.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

_ed = tk.Frame(frame_edit.inner, bg=BG_WIN)
_ed.pack(fill="x", padx=8, pady=(2, 6))
# 四列：左标签 / 左输入 / 右标签 / 右输入（右输入吃掉多余宽度）；第 5 列放精灵图
_ed.columnconfigure(0, minsize=60)
_ed.columnconfigure(1, minsize=140)
_ed.columnconfigure(2, minsize=50)
_ed.columnconfigure(3, minsize=120)

_slot_lbl = tk.Label(_ed, text="",
                     bg=BG_WIN, fg=FG_TEXT, font=FONT_HEAD, anchor="w")
_slot_lbl.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 4))

# 64×64 精灵图：贴在右上角，跨 PID / 种族 / 昵称 三行
_sprite_box = tk.Frame(_ed, bg="#F7F7F7", width=68, height=68,
                       highlightthickness=1, highlightbackground=BORDER_GRAY)
_sprite_box.grid(row=1, column=3, rowspan=3, sticky="ne")
_sprite_box.pack_propagate(False)
_sprite = tk.Label(_sprite_box, bg="#F7F7F7", text="")
_sprite.pack(expand=True)


def _lbl(text, r, c):
    tk.Label(_ed, text=text, bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
             anchor="w").grid(row=r, column=c, sticky="w",
                              padx=(0, 6), pady=3)


def _digits():
    return (root.register(lambda s: s == "" or s.isdigit()), "%P")


def _clamp(entry, limit):
    def fix(event=None):
        t = entry.get().strip()
        if t.isdigit() and int(t) > limit:
            entry.delete(0, tk.END)
            entry.insert(0, str(limit))
    entry.bind("<KeyRelease>", fix)
    entry.bind("<FocusOut>", fix)


# ---------- 可搜索下拉框（种族 / 招式 / 持有物 / 相遇地点） ----------
COMBO_FULL = {}


def _combo_popdown_open(combo):
    """下拉列表正在展开时，失焦不要回退文字"""
    try:
        pd = combo.tk.call("ttk::combobox::PopdownWindow", str(combo))
        return bool(int(combo.tk.call("winfo", "ismapped", pd)))
    except tk.TclError:
        return False


def _combo_index(combo):
    """当前索引；手输文字（或筛选后 current 失效）时按完整列表匹配文字"""
    full = COMBO_FULL.get(combo)
    i = combo.current()
    if full is None:
        return i
    txt = combo_src(combo, (combo.get() or "").strip())
    if 0 <= i < len(full) and full[i] == txt:
        return i
    if txt in full:
        return full.index(txt)
    return i


def ed_refresh_held():
    """持有物变了：重画精灵图（道具已经合成在图里）"""
    ed_refresh_sprite()


def reset_search_combos():
    for _c, _full in COMBO_FULL.items():
        _ORIG_COMBO[str(_c)] = list(_full)
        combo_apply_lang(_c)


def make_searchable(combo, values):
    """输入关键字即时筛选；选中或离开输入框后恢复完整列表"""
    full = list(values)
    COMBO_FULL[combo] = full
    prev = {"text": combo.get(), "idx": 0}
    nav = ("Up", "Down", "Left", "Right", "Home", "End", "Prior", "Next",
           "Return", "KP_Enter", "Escape", "Tab", "ISO_Left_Tab",
           "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R")

    def on_focus_in(event=None):
        prev["text"] = combo.get()
        prev["idx"] = combo.current()

    def on_key(event):
        if event.keysym in nav:
            return
        q = combo.get().strip().lower()
        if not q:
            combo["values"] = [_disp(v) for v in full]
            return
        keep = []
        for v in full:
            d = _disp(v)
            if q in v.lower() or q in d.lower():
                keep.append(d)
        combo["values"] = keep

    def resolve():
        txt = combo.get().strip()
        src = combo_src(combo, txt)
        if src not in full:
            return False
        disp_full = [_disp(v) for v in full]
        if tuple(combo["values"]) != tuple(disp_full):
            combo["values"] = disp_full
        i = full.index(src)
        if combo.current() != i:
            combo.current(i)
        return True

    def on_selected(event=None):
        resolve()
        combo["values"] = [_disp(v) for v in full]

    def on_focus_out(event=None):
        if _combo_popdown_open(combo):
            return
        before = combo.current()
        ok = resolve()
        combo["values"] = [_disp(v) for v in full]
        if not ok:
            combo.set(prev["text"])
            if prev["idx"] >= 0:
                combo.current(prev["idx"])
        elif combo.current() != before:
            combo.event_generate("<<ComboboxSelected>>")

    combo.bind("<FocusIn>", on_focus_in, add="+")
    combo.bind("<KeyRelease>", on_key, add="+")
    combo.bind("<<ComboboxSelected>>", on_selected, add="+")
    combo.bind("<FocusOut>", on_focus_out, add="+")




# 第 1 行：PID（随机贴左列右缘，闪光落在右侧标签列）
_lbl("PID", 1, 0)
_pid = ttk.Entry(_ed, width=12, justify="center", state="disabled", validate="key",
                 validatecommand=(root.register(
                     lambda s: s == "" or (len(s) <= 8 and all(c in "0123456789abcdefABCDEF" for c in s))), "%P"))
_pid.grid(row=1, column=1, sticky="w", pady=3)
# 随机/闪光 两个按钮放到标题行右侧，不再和 PID 输入框抢位置
_pid_btns = tk.Frame(_ed, bg=BG_WIN)
_pid_btns.grid(row=0, column=3, sticky="e")
_b_shiny = ttk.Button(_pid_btns, text="闪光", width=5, state="disabled",
                      style="Compact.TButton", command=ed_pid_shiny)
_b_shiny.pack(side=tk.RIGHT)
_b_rand = ttk.Button(_pid_btns, text="随机", width=5, state="disabled",
                     style="Compact.TButton", command=ed_pid_random)
_b_rand.pack(side=tk.RIGHT, padx=(0, 4))

# 第 2 行：种族 + 形态
_lbl("种族", 2, 0)
_species = ttk.Combobox(_ed, values=SPECIES_LABELS, state="disabled", width=14)
_species.grid(row=2, column=1, sticky="ew", pady=3)
_form = ttk.Combobox(_ed, values=UNOWN_LABELS, state="disabled", width=2)
_form.grid(row=2, column=2, sticky="e", pady=3)

# 第 3 行：昵称
_lbl("昵称", 3, 0)
_nick = ttk.Entry(_ed, width=10, state="disabled")
_nick.grid(row=3, column=1, sticky="ew", pady=3)

# 第 4 行：等级 / 经验
_lbl("等级", 4, 0)
_level = ttk.Entry(_ed, width=7, justify="center", state="disabled",
                   validate="key", validatecommand=_digits())
_level.grid(row=4, column=1, sticky="w", pady=3)
_clamp(_level, 100)
_lbl("经验", 4, 2)
_exp = ttk.Entry(_ed, width=16, justify="center", state="disabled", validate="key",
                 validatecommand=_digits())
_exp.grid(row=4, column=3, sticky="w", pady=3)

# 第 5 行：性别 / 性格
_lbl("性别", 5, 0)
_gender = ttk.Combobox(_ed, values=["♂", "♀", "-"], state="disabled", width=8)
_gender.grid(row=5, column=1, sticky="w", pady=3)
_lbl("性格", 5, 2)
_nature = ttk.Combobox(_ed, values=NATURE_NAMES, state="disabled", width=5)
_nature.grid(row=5, column=3, sticky="w", pady=3)

# 第 6 行：亲密度 / 持有物
_lbl("亲密度", 6, 0)
_friend = ttk.Entry(_ed, width=7, justify="center", state="disabled",
                    validate="key", validatecommand=_digits())
_friend.grid(row=6, column=1, sticky="w", pady=3)
_clamp(_friend, 255)
_lbl("持有物", 6, 2)
_item = ttk.Combobox(_ed, values=[n for _hx, n in ITEM_LIST], state="disabled", width=14)
_item.grid(row=6, column=3, sticky="w", pady=3)

# 第 7 行：特性 / 语言
_lbl("特性", 7, 0)
_ability = ttk.Combobox(_ed, values=["-", "-"], state="disabled", width=14)
_ability.grid(row=7, column=1, sticky="w", pady=3)
_lbl("语言", 7, 2)
_ling = ttk.Combobox(_ed, values=LANG_NAMES, state="disabled", width=6)
_ling.grid(row=7, column=3, sticky="w", pady=3)

# 第 8~9 行：个体值 / 努力值
# 两排共用同一组六列（列宽固定、uniform），所以上下严格对齐、输入框一样宽
_stat = tk.Frame(_ed, bg=BG_WIN)
_stat.grid(row=8, column=0, columnspan=4, rowspan=2, sticky="w", pady=(7, 3))
_stat.columnconfigure(0, minsize=60)
for _k in range(6):
    _stat.columnconfigure(_k + 1, minsize=34, uniform="stat")

_STAT_PAD = (0, 7)

for _k, _nm in enumerate(STAT_NAMES):
    tk.Label(_stat, text=_nm, bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
             anchor="w").grid(row=0, column=_k + 1, sticky="w",
                              padx=_STAT_PAD, pady=(0, 1))

tk.Label(_stat, text="个体值", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
         anchor="w").grid(row=1, column=0, sticky="w", padx=(0, 6), pady=3)

_ivs = []
for _k in range(6):
    _e = ttk.Entry(_stat, width=3, justify="center", state="disabled",
                   validate="key", validatecommand=_digits())
    _e.grid(row=1, column=_k + 1, sticky="w", padx=_STAT_PAD, pady=3)
    _clamp(_e, 31)
    _ivs.append(_e)

tk.Label(_stat, text="努力值", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
         anchor="w").grid(row=2, column=0, sticky="w", padx=(0, 6), pady=3)

_evs = []
for _k in range(6):
    _e = ttk.Entry(_stat, width=3, justify="center", state="disabled",
                   validate="key", validatecommand=_digits())
    _e.grid(row=2, column=_k + 1, sticky="w", padx=_STAT_PAD, pady=3)
    _clamp(_e, 255)
    _evs.append(_e)

# 第 10 行：招式
_mv = tk.Frame(_ed, bg=BG_WIN)
_mv.grid(row=10, column=0, columnspan=4, sticky="w", pady=(7, 3))
_mv.columnconfigure(0, minsize=60)

tk.Label(_mv, text="招式", bg=BG_WIN, fg=FG_DIM, font=FONT_UI).grid(
    row=0, column=0, rowspan=4, sticky="w", padx=(0, 6))

_moves = []
_pps = []
_ppups = []
for _k in range(4):
    _c = ttk.Combobox(_mv, values=MOVE_VALUES, state="disabled", width=11)
    _c.grid(row=_k, column=1, sticky="w", pady=2)

    tk.Label(_mv, text="PP", bg=BG_WIN, fg=FG_DIM, font=FONT_UI).grid(
        row=_k, column=2, sticky="e", padx=(8, 3), pady=2)
    _p = ttk.Entry(_mv, width=3, justify="center", state="disabled",
                   validate="key", validatecommand=_digits())
    _p.grid(row=_k, column=3, sticky="w", pady=2)
    _clamp(_p, 40)

    tk.Label(_mv, text="提升", bg=BG_WIN, fg=FG_DIM, font=FONT_UI).grid(
        row=_k, column=4, sticky="e", padx=(8, 3), pady=2)
    _u = ttk.Combobox(_mv, values=["0", "1", "2", "3"], state="disabled", width=2)
    _u.grid(row=_k, column=5, sticky="w", pady=2)

    _moves.append(_c)
    _pps.append(_p)
    _ppups.append(_u)

# 第 11 行：精灵球 / 版本（图标单独占位，不会盖住下拉框）
_lbl("精灵球", 11, 0)
_ball_wrap = tk.Frame(_ed, bg=BG_WIN)
_ball_wrap.grid(row=11, column=1, sticky="w", pady=3)
_ball_icon = tk.Label(_ball_wrap, bg=BG_WIN, text="")
_ball_icon.pack(side=tk.LEFT, padx=(0, 4))
_ball = ttk.Combobox(_ball_wrap, values=BALL_NAMES[1:], state="disabled", width=7)
_ball.pack(side=tk.LEFT)
_lbl("版本", 11, 2)
_game = ttk.Combobox(_ed, values=[n for _c, n in GAME_CHOICES], state="disabled", width=5)
_game.grid(row=11, column=3, sticky="w", pady=3)

# 第 12 行：相遇等级 / 相遇地点
_lbl("相遇等级", 12, 0)
_metlevel = ttk.Entry(_ed, width=7, justify="center", state="disabled",
                      validate="key", validatecommand=_digits())
_metlevel.grid(row=12, column=1, sticky="w", pady=3)
_clamp(_metlevel, 100)
_lbl("相遇地点", 12, 2)
_metloc = ttk.Combobox(_ed, values=[LOC_NAMES.get(i, "") for i in range(256)],
                       state="disabled", width=14)
_metloc.grid(row=12, column=3, sticky="w", pady=3)

# 第 13 行：命中注定
_fateful = tk.BooleanVar(value=False)
_cb_fateful = CheckBox(_ed, text="命中注定相遇", variable=_fateful)
_cb_fateful.grid(row=13, column=0, columnspan=4, sticky="w", pady=(7, 0))

# 第 14 行：训练家名 / 性别（与上面字段同一组列，左对齐）
tk.Label(_ed, text="训练家名", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
         anchor="w").grid(row=14, column=0, sticky="w",
                          padx=(0, 6), pady=(12, 3))
_otname = ttk.Entry(_ed, width=10, state="disabled")
_otname.grid(row=14, column=1, sticky="ew", pady=(12, 3))
tk.Label(_ed, text="性别", bg=BG_WIN, fg=FG_DIM, font=FONT_UI,
         anchor="w").grid(row=14, column=2, sticky="w",
                          padx=(0, 6), pady=(12, 3))
_otgender = ttk.Combobox(_ed, values=["男", "女"], state="disabled", width=4)
_otgender.grid(row=14, column=3, sticky="w", pady=(12, 3))

# 第 15 行：TID / SID
_lbl("TID", 15, 0)
_tid = ttk.Entry(_ed, width=8, justify="center", state="disabled",
                 validate="key", validatecommand=_digits())
_tid.grid(row=15, column=1, sticky="w", pady=3)
_clamp(_tid, 65535)
_lbl("SID", 15, 2)
_sid = ttk.Entry(_ed, width=8, justify="center", state="disabled",
                 validate="key", validatecommand=_digits())
_sid.grid(row=15, column=3, sticky="w", pady=3)
_clamp(_sid, 65535)

# 第 15 行：导出 / 导入（放在最底部，和截图一致）
_btns = tk.Frame(_ed, bg=BG_WIN)
_btns.grid(row=16, column=0, columnspan=4, sticky="w", pady=(12, 6))
_b_export = ttk.Button(_btns, text="导出 pk3", width=8, state="disabled",
                       style="Compact.TButton",
                       command=lambda: box_export(EDIT["slot"] or 0))
_b_export.pack(side=tk.LEFT)
_b_import = ttk.Button(_btns, text="导入 pk3", width=8, state="disabled",
                       style="Compact.TButton", command=box_import_pk3)
_b_import.pack(side=tk.LEFT, padx=(6, 0))

EDIT["widgets"] = {
    "species": _species, "form": _form, "sprite": _sprite,
    "nick": _nick, "otname": _otname,
    "level": _level, "exp": _exp, "pid": _pid, "tid": _tid, "sid": _sid,
    "gender": _gender, "nature": _nature, "ability": _ability,
    "ling": _ling, "ball": _ball, "ball_icon": _ball_icon, "game": _game,
    "metlevel": _metlevel, "metloc": _metloc, "friend": _friend,
    "fateful": _fateful, "cb_fateful": _cb_fateful,
    "item": _item, "iv": _ivs, "ev": _evs, "move": _moves, "pp": _pps,
    "ppup": _ppups, "otgender": _otgender, "slot_lbl": _slot_lbl,
}
EDIT["buttons"] = (_b_export, _b_import, _b_shiny, _b_rand)

# 几个长下拉的语言宽度上限（避免按最长项无限加宽）
_COMBO_CAP.update({_metloc: 22, _item: 20, _ball: 16, _nature: 10, _game: 16})

# 窗口变高时，让编辑器的各行均匀拉开，把整列填满（底部按钮钉在最后）
_ed.pack_configure(fill="both", expand=True)
_rows = sorted({int(_w.grid_info()["row"]) for _w in _ed.grid_slaves()
                if _w.grid_info()})
for _r in _rows[:-1]:                 # 最后一行是导出/导入按钮，不参与拉伸
    _ed.rowconfigure(_r, weight=1)

# 可搜索下拉要在应用自己的 <<ComboboxSelected>> 之前注册：
# 选中时先把索引纠正成完整列表里的下标，ed_species_changed 才能读到正确值
for _c, _cv in ((_species, SPECIES_LABELS),
                (_item, [n for _hx, n in ITEM_LIST]),
                (_metloc, [LOC_NAMES.get(i, "") for i in range(256)])):
    make_searchable(_c, _cv)
for _c in _moves:
    make_searchable(_c, MOVE_VALUES)

# 传送门的下拉也支持输入搜索（条目多，找地点靠打字快）
make_searchable(tp_combo, TP_DISPLAY)

# 遭遇定制里的可搜索下拉（如「遭遇种族」386 项）在这里统一接上：
# 因为它们的行是前面建的，那时 make_searchable 还没定义
for _ec, _ev in ENC_SEARCH:
    make_searchable(_ec, _ev)
ENC_SEARCH.clear()

# 背包页的道具下拉（行是建页时就创建的）
for _bc, _bv in BAG_SEARCH:
    make_searchable(_bc, _bv)
BAG_SEARCH.clear()

_species.bind("<<ComboboxSelected>>", lambda e: ed_species_changed(), add="+")
_ling.bind("<<ComboboxSelected>>", lambda e: ed_lang_changed())
_form.bind("<<ComboboxSelected>>", lambda e: ed_refresh_sprite())
_gender.bind("<<ComboboxSelected>>", lambda e: ed_pid_apply())
_nature.bind("<<ComboboxSelected>>", lambda e: ed_pid_apply())
_ball.bind("<<ComboboxSelected>>", lambda e: _ball_icon.config(
    image=ball_icon(max(0, _ball.current() + 1)) or "", text=""))
_item.bind("<<ComboboxSelected>>", lambda e: ed_refresh_held(), add="+")
_pid.bind("<FocusOut>", lambda e: ed_refresh_sprite())
_game.bind("<<ComboboxSelected>>", lambda e: ed_refresh_sprite())

# ---- 右：箱子 ----
frame_box = make_group(_pk, "箱子")
frame_box.grid(row=0, column=1, sticky="nsew")

# 箱子选择：顶部居中，左右各一个切换按钮
_box_nav = tk.Frame(frame_box.inner, bg=BG_WIN)
_box_nav.pack(fill="x", padx=6, pady=(4, 2))
_box_nav.columnconfigure(0, weight=1, uniform="nav")
_box_nav.columnconfigure(1, weight=0)
_box_nav.columnconfigure(2, weight=1, uniform="nav")

_nav_mid = tk.Frame(_box_nav, bg=BG_WIN)
_nav_mid.grid(row=0, column=1)

_b_prev = ttk.Button(_nav_mid, text="◀", width=3, style="Compact.TButton")
_b_prev.pack(side=tk.LEFT)
_box_sel = ttk.Combobox(_nav_mid, state="readonly", width=9, justify="center",
                        values=[f"箱子 {i + 1}" for i in range(BOX_TOTAL)])
_box_sel.pack(side=tk.LEFT, padx=6)
_box_sel.current(0)
_b_next = ttk.Button(_nav_mid, text="▶", width=3, style="Compact.TButton")
_b_next.pack(side=tk.LEFT)

_b_read = ttk.Button(_box_nav, text="读取箱子", width=9, state="disabled",
                     style="Compact.TButton",
                     command=lambda: threading.Thread(target=box_read,
                                                      daemon=True).start())
_b_read.grid(row=0, column=2, sticky="e")
DEX_BUTTONS.append(_b_read)


def box_step(delta):
    box_switch(BOX_UI.get("index", 0) + delta)


def box_switch(i):
    """切到第 i 个箱子（0 起，循环）：清空格子，连着就自动读"""
    i = int(i) % BOX_TOTAL
    BOX_UI["index"] = i
    if _box_sel.current() != i:
        _box_sel.current(i)
    for cell in BOX_UI["cells"]:
        cell["icon"].config(image="", text="")
        cell["img"] = None
    BOX_UI["raw"].clear()
    box_log_write([("dim", f"已切换到箱子 {i + 1}，读取一只后显示检查结果")])
    if is_linked():
        threading.Thread(target=box_read, daemon=True).start()
    else:
        lbl_status.config(text=f"已切换到箱子 {i + 1}（连接后点「读取箱子」载入）",
                          fg=FG_DIM)


_b_prev.config(command=lambda: box_step(-1))
_b_next.config(command=lambda: box_step(1))
_box_sel.bind("<<ComboboxSelected>>", lambda e: box_switch(_box_sel.current()))

_bx = tk.Frame(frame_box.inner, bg=BG_WIN)
_bx.pack(padx=6, pady=(2, 6))

for _i in range(BOX_SLOTS):
    _r2, _c2 = divmod(_i, BOX_COLS)
    _cell = tk.Frame(_bx, bg=BG_WIN, width=66, height=66,
                     highlightthickness=1, highlightbackground=BORDER_GRAY)
    _cell.grid(row=_r2, column=_c2, padx=8, pady=8)
    _cell.pack_propagate(False)
    _icon = tk.Label(_cell, bg=BG_WIN, bd=0, padx=0, pady=0)
    _icon.place(x=0, y=0, width=64, height=64)

    BOX_UI["cells"].append({"frame": _cell, "icon": _icon, "img": None})
    for _w in (_cell, _icon):
        _w.bind("<Button-3>", lambda e, n=_i: box_menu(e, n))
        _w.bind("<Double-Button-1>", lambda e, n=_i: box_load_to_editor(n))

# 队伍（6 只）：夹在箱子和合法性检查之间（列宽和上方箱子一致）
_team_head = tk.Frame(frame_box.inner, bg=BG_WIN)
_team_head.pack(fill="x", padx=10, pady=(6, 0))

tk.Label(_team_head, text="队伍", bg=BG_WIN, fg=FG_DIM,
         font=FONT_UI, anchor="w").pack(side=tk.LEFT)

_btn_team_read = ttk.Button(_team_head, text="读取队伍", width=9, state="disabled",
                            style="Compact.TButton",
                            command=lambda: threading.Thread(
                                target=team_read, daemon=True).start())
_btn_team_read.pack(side=tk.RIGHT)
DEX_BUTTONS.append(_btn_team_read)

_team_row = tk.Frame(frame_box.inner, bg=BG_WIN)
_team_row.pack(padx=6, pady=(2, 6))          # 不 fill，和上方 _bx 一样居中

for _ti in range(PARTY_COUNT):
    _tc = tk.Frame(_team_row, bg=BG_WIN, width=66, height=66,
                   highlightthickness=1, highlightbackground=BORDER_GRAY)
    _tc.grid(row=0, column=_ti, padx=8)
    _tc.pack_propagate(False)
    _tic = tk.Label(_tc, bg=BG_WIN, bd=0, padx=0, pady=0)
    _tic.place(x=0, y=0, width=64, height=64)
    TEAM_UI["cells"].append({"frame": _tc, "icon": _tic, "img": None})
    for _w in (_tc, _tic):
        _w.bind("<Button-3>", lambda e, n=_ti: team_menu(e, n))
        _w.bind("<Double-Button-1>", lambda e, n=_ti: team_load_to_editor(n))

# 合法性检查（填满网格下方空白）
tk.Label(frame_box.inner, text="合法性检查", bg=BG_WIN, fg=FG_DIM,
         font=FONT_UI, anchor="w").pack(fill="x", padx=10, pady=(6, 2))

_box_log_frame = tk.Frame(frame_box.inner, bg="white",
                          highlightthickness=1, highlightbackground=BORDER_GRAY)
_box_log_frame.pack(fill="both", expand=True, padx=8, pady=(0, 8))

_box_log = tk.Text(_box_log_frame, bd=0, bg="white", fg=FG_TEXT, font=FONT_UI,
                   wrap="word", width=1, height=6, state="disabled",
                   cursor="arrow")
_box_log.pack(fill="both", expand=True, padx=6, pady=4)
_box_log.tag_configure("ok", foreground="#1B8A2F")
_box_log.tag_configure("warn", foreground="#C07000")
_box_log.tag_configure("err", foreground="#C00000")
_box_log.tag_configure("dim", foreground="#777777")
_box_log.tag_configure("head", foreground=FG_TEXT, font=FONT_HEAD)


BOX_LOG_HINT = "右键箱子格子 →「读取」，这里显示合法性检查结果"
_BOX_LOG = {"hint_only": True}


def box_log_write(lines):
    try:
        _BOX_LOG["hint_only"] = (len(lines) == 1 and str(lines[0][1]) == BOX_LOG_HINT)
    except Exception:
        _BOX_LOG["hint_only"] = False
    _box_log.config(state="normal")
    _box_log.delete("1.0", tk.END)
    for _tag, _text in lines:
        try:
            _text = tr_dynamic(_text)
        except Exception:
            pass
        _box_log.insert(tk.END, str(_text) + "\n", _tag)
    _box_log.config(state="disabled")


box_log_write([("dim", BOX_LOG_HINT)])



# ================= E+卡复刻（日版 e-Reader 卡数据） =================
# 下面四段 hex = 本机 单人模式.bin / 双人模式.bin / 淘汰模式.bin / 混合模式.bin 的原始字节
# （各 8192 字节 = 0x2000，写入 [[main+041F8688]+4BD8]+1E000 起的数据区）
ECARD_HEX = {
    "单人模式": (
        "9db3000008020000c4360b001308000e5b646c70ffffffff5b05000025082508010c161c211c421027082708010c2d06"
        "02103e1000160016060c1306ffffffff270c270c060c280a2e062e06a000c40039005900f2005101000000ff0000649b"
        "00000010efbdf71e3200000055ae915279ffffffffffffff3e00bb003900590019003d01000064ff0000009b00000010"
        "efbdf79e9600000066867b9a7effffffffffffff7300b700320159003d014c01000000ff8200007d00000010efbdf71e"
        "030000008779ae77fffffffffffffffff100c8005900f7003d01d00000009bff0000006400000010efbdf71e03000000"
        "7079607e58ffffffffffffff3700c600ee0039003a00320000000064640064d200000010efbdf79e960000008b7991a0"
        "58ffffffffffffffd200a800f2005900f700bc00000000ff8200007d00000010efbdf71eca00000089777e9879ffffff"
        "ffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffff8a008aae6c78ffffffff"
        "00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff00a66701000b08000e705755ffffffffff59010000"
        "3c041d0effff3d0a29121710320cffffffff291214102110041e060cffff17162f14030c3c041d0effff0e1414102110"
        "0c00b3003e014f005e0030000000ff0000ff000000000010efbdf71e8a00000096606c78aeffffffffffffff0f00b300"
        "bc00290068004c010000ff0000ff000000000010efbdf71e8a0000005d9c51aeffffffffffffffff2f00b300ca007100"
        "4e00a3000000ff0000ff000000000010efbdf71e8a0000009b775e5864ffffffffffffffc100b3005f00310062004c01"
        "0000ff0000ff000000000010efbdf79e8a000000747e747e6fffffffffffffffd5008e005c003d01b6009c000000ff00"
        "00ff000000000010efbdf71e8a000000629a629affffffffffffffffcd008e005c00ca00b600c9000000ff0000ff0000"
        "00000010efbdf71e8a0000006c837a645dffffffffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff000000000000000000000000000000000000000000"
        "000000000000000000000000ffffffffffffffffffffff00000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffff8a008aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffff000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "356d01001908000c6f525979ffffffff6c0200002808010c0b14992621180d103f120908010c21180a1c1f1032127824"
        "010c191416101e0a221e030c360e21181d1235106500c400990071006700550000000a9664960064000000104a29a594"
        "0d0000006f796f527effffffffffffff6400b3009900940068005700000000009bff0064000000104a29a5940d000000"
        "977878916fffffffffffffff6e00aa009900bc00c2005500000000c89b00009b000000104a29a514070000006f609587"
        "5dffffffffffffff4c00db009900260059003d01000000ff64000096000000104a29a5147f0000008b7bae6684ffffff"
        "ffffffff6600b70099004e005f00ca0000000000ff0000ff000000104a29a51407000000606f606fffffffffffffffff"
        "cd00c8009900ca005b00b600000000649b0000ff000000104a29a514840000006c837a645dffffffffff8aff8aae6c78"
        "ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffff8a008aae6c78ffffffff00010000ffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff00000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff000000000000000000000000000000000000000000"
        "000000000000000000000000ffffffffffffffffffffff00000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff00805a010001080007515777ffffffffff580100000b0c370a4f271110"
        "010cffff15082008010cffffffffffff2a0c010cffff3e12010cffff240c240cffff21060c10ffff14008e005f019e00"
        "b8001b0100006e00c80000c80000001094524aa91600000077a060ffffffffffffffffff7e008e000700f1007b004600"
        "0000640000d264640000001094524a295600000098ae96aeffffffffffffffffdb008e003500850022006a0000006ec8"
        "0000c8000000001094524aa9020000006f8956798bffffffffffffff39008e003b014500cf0002000000640000d2c800"
        "0000001094524a2987000000555a788c79ffffffffffffff2a008e00ca006d00bc00d400000000c8006ec80000000010"
        "94524a29810000008b7996a064ffffffffffffff50008e00f100190135005d00000064006400d2640000001094524aa9"
        "110000007495777effffffffffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffffffffffff0000000000000000000000000000000000000000"
        "000000000000000000000000ffffffffffffffffffffff00000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffff8a008aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00c169010000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000009db3000009080000605955ffffffffff5c0100003a0a0e02ffff3d0a20063e10"
        "3a0a0e02ffff2106141005101d0a0e02ffff3d0a210616100e021806ffff000625121710c600ce00b9004c01f7006d00"
        "00005454545454540000001094524a2989000000747056775dffffffffffffff8000d900590022003d01e40000005454"
        "545454540000001094524a290c000000597e607b5dffffffffffffff5000d10085005e0039003a000000545454545454"
        "0000001094524aa9890000007495777effffffffffffffff1800d300e700bc009d005c00000054545454545400000010"
        "94524aa98900000051ae9aa058ffffffffffffff2200cb005900e000bc009d0000005454545454540000001094524a29"
        "0c0000006695577e89ffffffffffffff4e00d700350054016200180000005454545454540000001094524aa989000000"
        "88847ba09dffffffffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffff000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffff8a00"
        "8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff002d630100110800035c7e8dff"
        "ffffffff650100001a140d1e1f0e59240314010c100c2e0effff0906271c10103a0a5924ffff01201610060c3212ffff"
        "ffff1e0a21140e108600850039003a00f7001101000064006e00c8640000001094524a29110000005c847cae8effffff"
        "ffffffff5000b70039005d0085003200000000000000ffff0000001094524aa9910000007495777effffffffffffffff"
        "ba008600390059005f00cf00000064646e0064640000001094524aa99600000066867b6469ffffffffffffff4900d300"
        "3900bc003a00f300000064006e00c8640000001094524aa900000000955858778affffffffffffff14008e00a2009e00"
        "5600620000006ec8640000640000001094524aa98000000077a060ffffffffffffffffffce008c00600159009d001901"
        "0000ffff000000000000001094524a297f000000695aa061ffffffffffff8aff8aae6c78ffffffff00010000ffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff00000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff000000000000000000000000000000000000000000"
        "000000000000000000000000ffffffffffffffffffffff00000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffff8a008aae6c78ffffffff00010000ffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff00000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff000000000000000000000000000000000000000000"
        "000000000000000000000000ffffffffffffffffffffff00000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff00466401000208000d8d85539053ffffff62010000140aa826ffff231e0710ffff36123c10ffff4616"
        "2f141a08290c010cffff13062310000c271ca82622162c0e26180a103400a800cf00a400fc00a3000000c86e00c80000"
        "8a0000004a29a5148a0000006684ae5dffffffffffffffff8800ab0035002c001c00530000006e00c800c80000000010"
        "4a29a5140700000098ae5d60aeffffffffffffff8900ab00a10016013c00b00000006400d200c800000000104a29a514"
        "070000009f788b7effffffffffffffff7100de003500710022006b000000ff000000ff00000000104a29a59410000000"
        "77a057aeffffffffffffffff5300e1001a010e0013001c00000064646464006e850000004a29a5948500000056736888"
        "ffffffffffffffff7a00c600a4005f01710018010000ff00ff000000820000004a29a51482000000967874ae95ffffff"
        "ffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffff8a008aae6c78ffffffff"
        "00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff006c6301000a08000c5c8e56ffffffffff8c010000"
        "0e0e3d0affffd82421163310490a400a0c0e2716071c111e271c3d0affffd82421163f10400a0c0effff271610123d0c"
        "23008e00cc007600d8009c000000ffff00000000000000104a29a5140c0000009ca09cffffffffffffffffffaf008e00"
        "cc007600d8009c000000ffff00000000000000104a29a5940c000000648a9caeffffffffffffffff3400d900cc001201"
        "d8009c000000ffff00000000000000104a29a514890000006684ae5dffffffffffffffff2700d900cc00cd00d8009c00"
        "0000ffff00000000000000104a29a5140c0000009d787effffffffffffffffff8f00c800cc00cd00d8009c000000ffff"
        "00000000000000104a29a5142500000056978b7effffffffffffffffd100c800cc007a00d8009c000000ffff00000000"
        "000000104a29a5140c0000009879aeffffffffffffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff000000000000000000000000000000000000000000"
        "000000000000000000000000ffffffffffffffffffffff00000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffff8a008aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffff000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "cd6b01000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
    ),
    "双人模式": (
        "9db3000008020000613c0b000d08010d565a14645affffff7e0500001012070cffffffffffffffff1a0c070cffffffff"
        "ffffffff160cffffffffffffffffffff360e1012070cffffffffffff8700b7006200550018002a00000000ff0000ff00"
        "000000104a29a514290000005b7e91ae5dffffffffffffffc400b70062005e00f7002c00000000ff0000ff0000000010"
        "4a29a5142900000054ae6c80ffffffffffffffff8800b70062003500f700e700000000ff0000ff00000000104a29a514"
        "3300000098ae5d60aeffffffffffffff8600b70062007f003a002c00000000ff0000ff00000000104a29a51410000000"
        "5c847cae8effffffffffffff8500b700620026002c00e700000000ff0000ff00000000104a29a5141000000052ae9852"
        "ffffffffffffffffc500b7006200b900f700e700000000ff0000ff00000000104a29a514100000009877a057aeffffff"
        "ffff56ff565a14645affffff7e0300000f12070cffffffffffffffff130c070cffffffffffffffff160cffffffffffff"
        "ffffffff360e0f12070cffffffffffff8700b3002d0027000e0155000000ff0000ff00000a0000004a29a5140a000000"
        "5b7e91ae5dffffffffffffffc400b300710073000e015e000000ff0000ff00000a0000004a29a5140a00000054ae6c80"
        "ffffffffffffffff8800b3002d0027000e0135000000ff0000ff00000d0000004a29a5140d00000098ae5d60aeffffff"
        "ffffffff8600b3002d0027000e0139000000ff0000ff0000230000004a29a514230000005c847cae8effffffffffffff"
        "8500b3002d0027000e0126000000ff0000ff0000230000004a29a5142300000052ae9852ffffffffffffffffc500b300"
        "2d0027000e01b9000000ff0000ff0000230000004a29a514230000009877a057aeffffffffff8aff8aae6c78ffffffff"
        "00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff00a47e010006080100568d146f57ffffff81050000"
        "021e16063e100408010cffff3c12070607060d08010cffff0a0c000cffff2f0e271c010c30063610040cffffffffffff"
        "d700aa00f700f1000d014c010000c80032d200320000001094524aa90d0000006685ae77ffffffffffffffff4100aa00"
        "070069005e00f1000000ff00ff0000000000001094524a29050000006cae94807effffffffffffffed00aa0019001b01"
        "5b00f100000064d200c800000000001094524a2908000000569f5477aeffffffffffffffcb00aa007100f100f7003c00"
        "0000ff0000ff00000000001094524aa90a00000057787e7857ffffffffffffffb200aa00f10041006d005e0000006e00"
        "646464640000001094524a29140000006852638055ffffffffffffff7a00aa007300f1005e005f0100006e00c8c80000"
        "0000001094524a2905000000967874ae95ffffffffff56ff568d146f57ffffff810500000210021002100306000c1910"
        "030e020cffff07063510ffff1820040c1910ffffffffffff0b0c040cffff0c20271419106100c40007005f005e00ab00"
        "00000000ffff00000000001094524a29870000005d78ae9baeffffffffffffff6b00c400070009000800c50000000000"
        "00ffff000000001094524a290f00000054977c77aeffffffffffffff4400c40035001801b8005b000000ff000000ff00"
        "0000001094524a294300000056527857aeffffffffffffffe500c4002e0035002c00b60000000000ffff000000000010"
        "94524a29870000006d7987aeffffffffffffffff3900c4003b01cf00450068000000640064646e640000001094524a29"
        "8c000000555a788c79ffffffffffffffd600c400e000590044002b0000006e00c80000c80000001094524a2985000000"
        "6d77587b5dffffffffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffff000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "935f01000c0801027858146a65ffffff81050000480a0e0affff211426103e10480a0e0affff2c0e22142610480a0e0a"
        "ffff120e2f1435100e0a2906000cffffffffffff6a00c6003d0188005301b6000000ffff000000000000001094524a29"
        "020000005b7c7177aeffffffffffffff7000db00e0005e011801b6000000ffff000000000000001094524a297f000000"
        "5b52957effffffffffffffff4c00c60018015e015b00b6000000ffff000000000000001094524aa9020000008b7bae66"
        "84ffffffffffffff7e00db00070018016d00b600000000ffff0000000000001094524a294f00000098ae96aeffffffff"
        "ffffffffd600c400e00018013d01b6000000ffff000000000000001094524a297f0000006d77587b5dffffffffffffff"
        "3e00c600080139005301b600000000ffff0000000000001094524a299700000066867b9a7effffffffff78ff7858146a"
        "65ffffff81050000140a2114000cffffffffffff140a2214000cffffffffffff041e040cffff120e2f14030c0b06300e"
        "ffff120e10120f104400c600ee0045003d01b6000000ffff000000000000001094524a294e00000056527857aeffffff"
        "ffffffff7f00c4003d0145004200b6000000ffff000000000000001094524a298000000056527b5dffffffffffffffff"
        "6900db0018019b004c01b6000000ffff000000000000001094524aa90300000087778777ffffffffffffffff6b00c600"
        "b70009006800b6000000ffff000000000000001094524a290300000054977c77aeffffffffffffff7d00db0009001801"
        "5600b600000000ffff0000000000001094524a294f000000547a98aeffffffffffffffff3e00c600080139005301b600"
        "000000ffff0000000000001094524a299700000066867b9a7effffffffff8aff8aae6c78ffffffff00010000ffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff00000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff000000000000000000000000000000000000000000"
        "000000000000000000000000ffffffffffffffffffffff00000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff00b86501000e0801087653147578ffffff7f01000059242c16ffff3d0a"
        "1a2011101a20111e030cffffffffffff060c1a20020cffffffffffff1a2022160a0e180a1c0ed5262200cb005900e000"
        "f7007e00000000ff00ff00000000001094524a29030000006695577e89ffffffffffffffcf00cb00590062004c01e700"
        "000000ff00ff00000000001094524a298000000089775287aeffffffffffffffc300cb005900bc003b001801000000ff"
        "00ff00000000001094524a29800000006755aeffffffffffffffff00dd00cb0059003b00f6002200000000ff00ff0000"
        "0000001094524a2980000000526971aeffffffffffffffff4c00cb0059005e0118019900000000ff00ff000000000010"
        "94524aa9800000008b7bae6684ffffffffffffffd000cb005900e700e1002600000000ff00ff00000000001094524a29"
        "800000006a8768ae79ffffffffff76ff7653147578ffffff7f010000480a0e02ffff1a2022163410320c3210030cffff"
        "ffffffff060c1a20020cffffffffffff1a2022160a0e190a280ed526e300bb00c900d3003a01bf000000000000ffff00"
        "0000001094524a290b0000005451ae7195ffffffffffffffe2008d003a0039006d004c010000000000ffff0000000010"
        "94524aa90b0000006f7e60527effffffffffffffbd008d002700f1004c004c010000000000ffff000000001094524a29"
        "0b0000007c60a05affffffffffffffff5e00bb00f700bc0055005e000000000000ffff000000001094524a290b000000"
        "8a7e87aeffffffffffffffffa900bb00ca0031011300d3000000000000ffff000000001094524a290b000000587b96a0"
        "64ffffffffffffffb2008d005e006d004c0171000000000000ffff000000001094524a290b0000006852638055ffffff"
        "ffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00b26a010000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000009db30000040801096473145665ffffff7f07000031064310280e06142f14010c"
        "040e010cffff05141d0614102112040cffffffffffffffff17120a0effff2e061110040c4e00b40054013b015f00d800"
        "00006464006e646400000010ffffffbf1000000088847ba09dffffffffffffff2600d7006d00050101015b0000006e00"
        "00c8c80000000010ffffff3f150000005785535a7effffffffffffffc800c80020015e00f70055000000c80000d26400"
        "00000010ffffff3f0a00000071536fffffffffffffffffff4100c800710069005e0009000000000000ffff0000000010"
        "ffffff3f0a0000006cae94807efffffffffffffff200c8007100d500d8005e000000ff00000000ff00000010ffffffbf"
        "160000006a9c655dffffffffffffffffa900c8005c0013006d00f7000000640064d2006400000010ffffff3f17000000"
        "587b96a064ffffffffff64ff6473145665ffffff7f0700000408010cffff03062a10010c380c0a1e341005063e10ffff"
        "2e06020cffff030e020cffff0b1e460affff3106240e040ce500d7000d0135000501f2000000ff00ff00000000000010"
        "ffffffbf820000006d7987aeffffffffffffffff8e00c8002e007e003f004c010000ffff0000000000000010ffffffbf"
        "330000009d6377ffffffffffffffffff3b00d7000101f5002e005b000000d20000c8006400000010ffffff3f56000000"
        "53527e9480ffffffffffffff6e00c80099006c00bc005500000064646400646e00000010ffffff3f8e0000006f609587"
        "5dffffffffffffff0600b4003b01c80052006c000000646e0064646400000010ffffff3f33000000788cae957effffff"
        "ffffffff5e00c8005f008a00f70055000000370064ff006400000010ffffff3f870000008a7e87aeffffffffffff8aff"
        "8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00f8770100050801045d8e1460"
        "58ffffff80010000010a071c2120120e1c122b10271c271c010c190a1c0e1504200c010cffff1b0e2e0e020c1e0effff"
        "ffff020a2b0a030c80008d0035009c005f0168000000ff0000ff00000000001094524a290a000000597e607b5dffffff"
        "ffffffff73008d00350092009c00fc00000000ff0000ff000000001094524a29020000008779ae77ffffffffffffffff"
        "16008d004100a10026009c00000064d2640000640000001094524a29940000005566957879ffffffffffffffb0008d00"
        "350071009c00f6000000000000ff00ff0000001094524aa924000000648a61a058ffffffffffffff12008d00d3001300"
        "77009c000000646e646400640000001094524a290d0000009c8d86a064ffffffffffffffd9008d009c00ad005b00a300"
        "0000ff0000ff00000000001094524a298a000000787e896fffffffffffff5dff5d8e146058ffffff80010000370a071c"
        "d526120e1c12241e260c18041a083a0a180a1d0e210c010cffff2e0e2410ffff1e0effffffff1a0a2b0a030c6c00db00"
        "350059009c00d60000000064ff0037640000001094524aa916000000997b787e87ffffffffffffffa400db005f008a00"
        "73004c010000ff0000ff00000000001094524a290b0000007679698e58ffffffffffffffa200db00350085005f01a300"
        "0000ff0000ff00000000001094524aa90e00000055556061ffffffffffffffff1400db00a2006200cf001b010000ff00"
        "00ff00000000001094524aa98a00000077a060ffffffffffffffffff2800db00f1003500d50022000000ff0000ff0000"
        "0000001094524a290b0000009d58787effffffffffffffffe900db005500b000a10069000000ff0000ff000000000010"
        "94524a290a0000009f788b7ea3ffffffffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff00000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff000000000000000000000000000000000000000000"
        "000000000000000000000000ffffffffffffffffffffff00000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff00245c01001d0801036b94146b7bffffff820200001e144410ffff0b1e0822010c0a1c0a1c010c001e"
        "271c1e14001e271c040c1a0e492502201e141d0e34101e141e141a20ab00b300f000390057003a000000000000ffff00"
        "0000001094524a290a000000777e60ae7effffffffffffffe200ab00f00039006d003a0000000000009b64ff00000010"
        "94524a29140000006f7e60527effffffffffffff5700c800f000390049013b00000000646400ff370000001094524a29"
        "110000008d858b7effffffffffffffff5b00bb00f00039003a003f000000ff000000ff000000001094524a2911000000"
        "9b795c827effffffffffffff4900b700f0003900ca00bc00000000006464ff370000001094524a290a00000095585877"
        "8affffffffffffff8200a800f00039005d01d800000000ff00ff00000000001094524a2903000000888477955dffffff"
        "ffff6bff6b94146b7bffffff820200005a27111e080e070e1e143e1002201a20ffff02201a20ffff250e0514040c0014"
        "3c102c120f0a1e143f1000143c10040c7d00c60057005e00ee0071000000009b9b6464000000001094524a2940000000"
        "547a98aeffffffffffffffff5200ab00570031003f017300000000009bff00640000001094524aa90a0000007a515a52"
        "79ffffffffffffff8900c80057005e003b00b6000000ff000000ff000000001094524a29110000009f788b7effffffff"
        "ffffffff9400db00570039003b00c80000000000329bff320000001094524a290a0000006a587885aeffffffffffffff"
        "3500db005700fc006001d8000000009b00c89b000000001094524a290b0000009e795c517effffffffffffff7900a900"
        "5700390069007300000000005fff643c0000001094524aa9050000005d60ae70aeffffffffff8aff8aae6c78ffffffff"
        "00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff0069510100150801086f5b146f70ffffff7f070000"
        "1b0a000a030c2d0c3b061510280cffffffff441432101a0a1b0cffffffff2e0e2c10030c271cffffffff011e0b160710"
        "ba00bb0039005f00c300cf00000000006400ff9b0000001094524aa98c00000066867b6469ffffffffffffff8200aa00"
        "3f005d0156005500000000ff9b0000640000001094524a2996000000888477955dffffffffffffff8300db0039005e00"
        "55003a00000000006400ff640000001094524aa90f000000779d775dffffffffffffffff1f00c4003900590014019d00"
        "00006e64640064640000001094524a2900000000669558527effffffffffffff7c00b3006001730071005e000000ff00"
        "9b0000640000001094524a290000000079ae8d8577ffffffffffffffcb008d007100f2005e0073000000d20064006464"
        "0000001094524aa98c00000057787e7857ffffffffff6fff6f5b146f70ffffff7f070000030a000a030c330c040c130c"
        "040c130cffff0c083210ffff330c050cffff101e34102112360e360effff0f180210040c6900aa0059009d004c01b600"
        "000000ff000000ff0000001094524aa99400000087778777ffffffffffffffffd900c600260059009d004c01000000ff"
        "9b0000640000001094524a2980000000787e896fffffffffffffffffc700c80039005e003a00f7000000006e0000c8c8"
        "0000001094524aa9110000007495577e89ffffffffffffff4100b3005e00b6007100730000006e00c80000c800000010"
        "94524a29410000006cae94807effffffffffffff2200c4003900e00055003a0000006e64640064640000001094524a29"
        "000000006695577e89ffffffffffffff7000b7005900b600e0009d000000ff00000000ff0000001094524a2993000000"
        "5b52957effffffffffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffff000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "ef5f01000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
    ),
    "淘汰模式": (
        "9db30000080200000b400b000708020c788553ffffffffff61030000221e1806030c2e0c3b063b063b063b06010cffff"
        "ffffffff69043310ffffffffffffffff2e12010cffff251e31060510f000dd006c006d00350067000000d21e1e00d21e"
        "000000104a29a51443000000989780ffffffffffffffff00ad00dd00d500cc00220194000000d2d21e001e1e00000010"
        "4a29a514ca0000009c80ffffffffffffffffffffae00dd002f00ed00cc0068000000d2002dd2002d000000104a29a514"
        "d20000009d9d787effffffffffffffffee00dd0039015e00d4002f000000d2002d00d22d000000104a29a51411000000"
        "716185ae79ffffffffffffffaf00dd00ba001901f60068000000d2d22d00002d000000104a29a59434000000648a9cae"
        "ffffffffffffff00ac00dd0056005f01ba0094000000d2002d00d22d000000104a29a5148e0000009c6185aeffffffff"
        "ffff8d008d7b53ffffffffff610100001b0c220a010c9c26131c131021041c081a08ffffffffffff0d12060cffffffff"
        "ffffffff271c040cffff281a1d12040cad00b700ba00da002f00d5000000d2d22d00002d000000104a29a514ca000000"
        "9c80ffffffffffffffffff00f000b700da006d0035005c0000005ad20000d200000000104a29a5144d000000989780ff"
        "ffffffffffffff00af00b700da0068005c00ba000000d2d22d00002d000000104a29a59434000000648a9caeffffffff"
        "ffffff00ee00b700d400c3005c00940000005a00d20000d2000000104a29a51416000000716185ae79ffffffffffff00"
        "ae00b7006800ba00450094000000d2002dd2002d000000104a29a5140a0000009d9d787effffffffffffff00ac00b700"
        "2700da00d500560000005ad200d20000000000104a29a514800000009c6185aeffffffffffff6900699874ffffffffff"
        "66010000120c010cffff140a1208010c36061310010cffffffffffff1b080c1e020cffffffffffff1c1c0b0e140e0606"
        "080e1a08ac00b3005600da005500d50000005ad20000d200000000104a29a514810000009c6185aeffffffffffffff00"
        "af00b300d500da005c00a4000000d2d20000005a000000104a29a59433000000648a9caeffffffffffffff00ad00b300"
        "e3005c00680094000000d20096000096000000104a29a514cf0000009c80ffffffffffffffffff00ae00b300d500a400"
        "2f00c3000000d200d200005a000000104a29a514cf0000009d9d787effffffffffffff00ee00b300ba00c3005c00d500"
        "00006e00c80000c8000000104a29a51416000000716185ae79ffffffffffff00f000b3002b00da00a400350000005ad2"
        "0000d200000000104a29a5144d000000989780ffffffffffffffff00427901000808020e699a79ffffffffff60050000"
        "3e0c430a34100e021b141b14241e000cffff1b142f140f10031e040cffff0725141035101d0c1d0c010c24143d101110"
        "7f00c6000c0018015b001701000064d20064006400000010efbdf71e8000000056527b5dffffffffffffffff0600c600"
        "5101e8004c01c8000000c8c8006e000000000010efbdf71e35000000788cae957effffffffffffff7000c600e0002000"
        "32011801000064d2c800000000000010efbdf71e090000005b52957effffffffffffffff3b00c600f500e7004c015b00"
        "00006ec800c8000000000010efbdf71e3f00000053527e9480ffffffffffffff4c00c6002600cd0018015b00000064d2"
        "c800000000000010efbdf71e020000008b7bae6684ffffffffffffffe500c600f200b300260044000000c86ec8000000"
        "00000010efbdf79e080000006d7987aeffffffffffff6fff6f6556ffffffffff8a0500000606010cffffffffffffffff"
        "20144410ffff010a2006080e340cffffffffffffffffffff020a21144410040c17120a0e1c00d90032015b0026004c01"
        "0000ff0000ff000000000010efbdf71e0d0000005b7e959b7effffffffffffff9400d900c800e70026001500000000ff"
        "00ff000000000010efbdf71e030000006a587885aeffffffffffffff4e00d9005401e7002500260000006e6464640064"
        "00000010efbdf79e9400000088847ba09dffffffffffffff8800d900e700af002c0026000000ff00ff00000000000010"
        "efbdf71e2100000098ae5d60aeffffffffffffff1f00d90014014c011801440000006e646464006400000010efbdf71e"
        "17000000669558527effffffffffffff3500d900d8004c01e7005b0000006ec800c8000000000010efbdf71e80000000"
        "9e795c517effffffffff60ff605979ffffffffff6f0500000b1e081e280e140e0614240a33141a08000c17080a060e10"
        "02100a06040c251e1110010c360e360effff0f181110050c6a00bb001900b3000801180100000000ffff000000000010"
        "efbdf71e080000005b7c7177aeffffffffffffff7b00bb00a300b300d3004c0100000000ff0000ff00000010efbdf71e"
        "170000005d64775258ffffffffffffff7e00bb00070009001801e70000006e646464006400000010efbdf71e53000000"
        "98ae96aeffffffffffffffff4400bb00df005b00ee0017010000ff0000ff000000000010efbdf71e3f00000056527857"
        "aeffffffffffffff3900bb002500ee00e7004c0100000000c86e00c800000010efbdf71e08000000555a788c79ffffff"
        "ffffffff3e00bb0022005b001900440000006e646464006400000010efbdf71e0d00000066867b9a7effffffffffffff"
        "d66d0100100802047354ffffffffffff5d0100000e021806040c2e062f144410320c070cffff450a070621100c0c040c"
        "ffff480a2e06030c1a0a21061810ffffffffffffc600ce004c01f700b9006d0000005454545454540000001094524a29"
        "89000000747056775dffffffffffffff4e00d700540135006200180000005454545454540000001094524aa90c000000"
        "88847ba09dfffffffffffffff100d900d00018012200f70000005454545454540000001094524a290c0000007079607e"
        "58ffffffffffffff3700d10038003a005b01710000005454545454540000001094524a29890000008b7991a058ffffff"
        "ffffffff1c00cb00c9004c0159003d0100005454545454540000001094524a29890000005b7e959b7effffffffffffff"
        "1f00cc0059001401bc009d0000005454545454540000001094524a290c000000669558527effffffffff56ff565578ff"
        "ffffffff8f0100000b1ee624ffff1b1e0410030c40122110ffffffffffffffff27142b10030cffffffffffff38252116"
        "ffff1f271f27ffffb6008c00e600d5005000af0000005454545454540000001094524a290c000000577a526a65ffffff"
        "ffffffff4700cd00e600d500ca00bc0000005454545454540000001094524a298900000053629aa064ffffffffffffff"
        "2f00cd00e600d500ca004c0100005454545454540000001094524a29890000009b775e5864ffffffffffffff2d008c00"
        "e600d5005000bc0000005454545454540000001094524a290c000000776c7a5c51ffffffffffffff03008c00e600d500"
        "5000bc0000005454545454540000001094524a290c0000006c5c889665ffffffffffffff9a00cd00e600d500ca002200"
        "00005454545454540000001094524a29250000007287665371ffffffffff52ff525876ffffffffff750700001b123210"
        "ffff060a0a1c23100c083210060cffffffffffff2112060cffffffffffffffff050a1e06ffff2e1a3c10201069008d00"
        "590018019b004c0100005454545454540000001094524a298900000087778777ffffffffffffffff83008d0039003b00"
        "5e00570000005454545454540000001094524aa90c000000779d775dffffffffffffffff3b008d00f5003500f2004c01"
        "00005454545454540000001094524aa95700000053527e9480ffffffffffffff1a008d00550062006800e70000005454"
        "545454540000001094524a29890000007752618553ffffffffffffffb0008d00f600ba005e0059010000545454545454"
        "0000001094524aa90c000000648a61a058ffffffffffffff8f008d0022009c00ad00f700000054545454545400000010"
        "94524aa90c00000056978b7effffffffffffffff367201001808020d75576f5bffffffff5b0100005d045d04ffff161e"
        "25121610320c0116190e31060f10ffff1e0cffffffff1e0a38061510b4242f140a0e130e17121a088300860038005e00"
        "d5009c00000000009b0064ff0f0000004a29a5940f000000779d775dffffffffffffffffe600860038003b00e1009c00"
        "000000000000ffff000000104a29a5148c000000577e899577ffffffffffffff4400c600ee0059009d003f00000000ff"
        "8200007d000000104a29a5144e00000056527857aeffffffffffffff7100c800600187006b0056000000ff00ff000000"
        "000000104a29a5940500000077a057aeffffffffffffffff80008d00260059003d01cf0000006e646464006400000010"
        "4a29a51403000000597e607b5dffffffffffffff8f00c8002600590068009c00000000ffff000000000000104a29a514"
        "2100000056978b7effffffffffff73ff73646b5affffffff640100000a0a34103c1415040310030c220c1504ffff3c14"
        "1210010c0c0c040cffff2e062510ffff15043c14160e0b100a063210aa00d000550056006d00b6000000640064646464"
        "000000104a29a5140000000061867e61aeffffffffffffff93008e0060015600e100b60000006e006464646400000000"
        "4a29a514000000007066788553ffffffffffffff4f008700600119013200b600000000000000ffff000000104a29a514"
        "9600000074957effffffffffffffffff8100b3009600af00210000000000000000ff00ff170000004a29a51417000000"
        "5a52577e89ffffffffffffff770085002000e000300061000000ff00000000ff170000004a29a59417000000518e6f55"
        "53ffffffffffffff4900c400f3003000b6005c000000000000ff00ff000000104a29a59496000000955858778affffff"
        "ffff6dff6d7e78aeffffffff7a010000360cffffffff1e0a20060510060cffffffff121e1f0e30141c0c1a0a0b0e1c14"
        "34100b020a0a0b0236100b083210040c8600db0039003a00d5002c00000000000000ffff000000104a29a51414000000"
        "5c847cae8effffffffffffffc40086005e002c0073009c0000006e00c80000c8000000104a29a5140f00000054ae6c80"
        "fffffffffffffffff200c80060016b005600b6000000ff00ff000000000000104a29a594050000006a9c655dffffffff"
        "ffffffff79008d0039003a0069005e000000ff006400009b140000004a29a594140000005d60ae70aeffffffffffffff"
        "3500bb00a300cf00f400fc00000000ff8200007d000000104a29a5140d0000009e795c517effffffffffffffb800b700"
        "3900e300d5005b00000000006400ff9b000000104a29a514000000006f787978ffffffffffffffff2d54010000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000009db300002008020e6b5678ffffffffff68020000460a091834103c063e10ffff"
        "100e030cffff271e3c0621103c06240effff030e030e0b0c1b0e010cffff260412203e10ac00c40054005600ba00b600"
        "00000000ff0000ff00000010efbdf71e050000009c6185aeffffffffffffffffb300b30054000c01b600d80000000000"
        "ff0000ff00000010efbdf71e070000007278ae9dffffffffffffffffae00b7002f00ba00d900b60000000000ff0000ff"
        "00000010efbdf71e070000009d9d787effffffffffffffffad00dd002f00ba00e300760000000000ff0000ff00000010"
        "efbdf71e160000009c80ffffffffffffffffffff1d008e00f2005b000401d50000000000ff0000ff00000010efbdf71e"
        "160000006695777eb6ffffffffffffff20008e002000bc000401d50000000000ff0000ff00000010efbdf71e07000000"
        "6695777eb5ffffffffff51ff515678ffffffffff5a0100002c0e34100206450a2b101f10271e02061d0e0b162f14040c"
        "1c1c0b0effff2c0e21144410ff26240e040cff26240e010c2100ba005f0120003a00e700000000009b00ff6400000010"
        "efbdf71e07000000669578ae69ffffffffffffff1e00ba005f01f20022004400000000ff9b00006400000010efbdf71e"
        "16000000669578ae65ffffffffffffff1900ca005f0156004400220000000000c800ff3700000010efbdf71e11000000"
        "9c56618553ffffffffffffffb400b3005f01680045002200000000ff6400009600000010efbdf71e07000000735a5aff"
        "ffffffffffffffff2700ba005f01f70008012200000000ff9600006900000010efbdf71e160000009d787effffffffff"
        "ffffffff2300ba005f013501ec002200000000ff6400009b00000010efbdf71e070000009ca09cffffffffffffff63ff"
        "637955ffffffffff63040000121e010c460ad0262c183c06d0261806ffff480a050615100820040c040c050c0e0c010c"
        "1f12010c1b0e12261010010c2800ba0055005e0060013500000000009b00ff6400000010efbdf71ecf0000009d58787e"
        "ffffffffffffffff2400aa005500870035012600000000ff6400009600000010efbdf71ecf0000009c585caeffffffff"
        "ffffffff1f00ba005500f20014013900000000c86e00646400000010efbdf71e07000000669558527effffffffffffff"
        "2200ba0055003f00e000f700000000ff9600006400000010efbdf71e020000006695577e89ffffffffffffff1a00aa00"
        "5500b300e70026000000009b9664006900000010efbdf71e800000007752618553ffffffffffffffb5008d0055009c00"
        "2200e700000000ff9600006900000010efbdf71e80000000947e788553ffffffffffffff366a01001f0802076b7b64ff"
        "ffffffff6b010000390c070cffff3904181e070c121e3104170e39042f10070c3904181e070c18181b18070c3904181e"
        "070c0b25070cffff6500a8005500f300990056000000000037ff64640000001094524aa9140000006f796f527effffff"
        "ffffffff7d00ba00550007005e00080000000000ff009b640000001094524a290f000000547a98aeffffffffffffffff"
        "ab00ba00550026003a003800000000007d00ff820000001094524a298e000000777e60ae7effffffffffffff5200a800"
        "c0003f00c700300000000000c8ff00370000001094524aa9140000007a515a5279ffffffffffffff1a00aa0026001900"
        "b3002200000000ff5064004b0000001094524a298a0000007752618553ffffffffffffffb500db005500190044002200"
        "000000c896000a960000001094524a2907000000947e788553ffffffffff76ff76535d59ffffffff63010000390c070c"
        "ffff3904181e010c121e5724170e3904241e0f103904181e010c2a180902010c3904181e070c3b04070cffffd200ba00"
        "5500f20059003d01000000ff370064640000001094524a290200000089777e9879ffffffffffffff3500c60055006001"
        "5f00a3000000006437ff00640000001094524a29800000009e795c517effffffffffffff6c00c800b60039005900f700"
        "0000c8ff000037000000001094524a2902000000997b787e87ffffffffffffff1400aa0055009e00a200b300000000ff"
        "643200690000001094524aa99400000077a060ffffffffffffffffff3900c6005500ee0059003d01000000ff8200007d"
        "0000001094524a2902000000555a788c79ffffffffffffff73008d005500390032019c00000000649b00649b00000010"
        "94524a29110000008779ae77ffffffffffff70ff706255ffffffffff71010000390c070cffff3904181e070c121e8624"
        "170e3904241e3e103904181e070c94269426010cd124d124010c0e0e0b14010c6e00ba005500bc003500f700000000ff"
        "00009b640000001094524a29020000006f6095875dffffffffffffff5900c8005500bc00ca00ae00000000009600ff69"
        "0000001094524aa984000000996499647effffffffffffff5e00ab0055005f008a0005010000000000fa9b6900000010"
        "94524a290a0000008a7e87aeffffffffffffffffc800aa005e0020016d00c20000000000009669ff0000001094524a29"
        "0a00000071536fffffffffffffffffffa900b300bc006d00ca005c0000000000c86e00c80000001094524a2987000000"
        "587b96a064ffffffffffffff5d00aa00c2005f006d005c00000000009b6400ff0000001094524a29910000008bae5d64"
        "ffffffffffffffff314e0100170802016b6569ffffffffff8b010000450a0e02160a0f1206063e103d0cffffffff450a"
        "070635100f0c040cffff0a061a08ffff0b02240affff0008ffffffff76008e006001e00030003a0000006e6464006464"
        "000000104a29a59496000000645b577e64ffffffffffff007700c6003900e0002000b600000064646400646400000010"
        "4a29a59400000000518e6f5553ffffffffffff00ab00db003900550056003a0000000000646464d2000000104a29a514"
        "8c000000777e60ae7effffffffffff00ab00c800380057003a00f00000000000646464d2000000104a29a5140f000000"
        "777e60ae7effffffffffff007600ac00600126005c003c0000006e6464006464000000104a29a59400000000645b577e"
        "64ffffffffffff007700ab0039003f003a003c0000006e6464006464000000104a29a59496000000518e6f5553ffffff"
        "ffff56005655795affffffff910100002108ffffffff440a0e020f0a0c0c0c0c060c0c083210ffff0e020f0a3a0e2006"
        "240e050c310cffffffff2a1218060008e0008e00be003a005e00350000003700640064ff000000104a29a5140f000000"
        "5558607effffffffffffffffd3008c0039005c00170168000000c800000064d2000000104a29a514140000006a78ae5e"
        "7effffffffffffffdf00870039005e003a0056000000000000ff00ff000000104a29a5149600000063a09f5355ffffff"
        "ffffffffdf00b40060013b007e00b6000000000000ff00ff000000104a29a5140000000063a09f5355ffffffffffffff"
        "e000c400be00bc0056003f0000009b64000000ff000000104a29a514930000005558607effffffffffffffffd300b700"
        "3800bc00f700c20000006464000064d2000000104a29a514960000006a78ae5e7effffffffff70ff706570ffffffffff"
        "69010000010a260cffff0e02291a1a100b0c2e0e030c020a39063310180c251e030c030e2210ffff32122906ffff1108"
        "ffffffffe200b300260059004c019d00000000ff000000ff000000104a29a514800000006f7e60527effffffffffffff"
        "8100ba0096002100000000000000000000ff00ff000000104a29a5140d0000005a52577e89ffffffffffffffe200b900"
        "39003a006d00d500000000000000ffff000000104a29a5140f0000006f7e60527effffffffffffff8200db003f005600"
        "5900b6000000000000ff00ff000000104a29a51403000000888477955dffffffffffffff8100ba00af00210000000000"
        "00000000ff0000ff000000104a29a514940000005a52577e89ffffffffffffff8200bb002600560059005d01000000ff"
        "000000ff000000104a29a51480000000888477955dffffffffffffffe55001000f0802066c6096ffffffffff8e070000"
        "17021d0effff120e25124110050a2e063210ffffffffffff1702060cffff2612211632101702060cffff261221163210"
        "2d00ab001301ca00bc004e000000ff000000ff0000000010ffffff3f11000000776c7a5c51ffffffffffffff7900ab00"
        "5e003a007f0069000000ff000000ff0000000010ffffffbf100000005d60ae70aeffffffffffffffd900a800b9002200"
        "18013d010000ffff0000000000000010ffffff3f01000000787e896fffffffffffffffffa400a8005f008a00b9004c01"
        "0000ffff0000000000000010ffffff3f010000007679698e58ffffffffffffff2600ab0020013b01b900050100000000"
        "00ffff0000000010ffffff3f100000005785535a7effffffffffffffa600a8003e0181004c015c00000000ff00ff0000"
        "00000010ffffff3f010000007a9480517effffffffff75ff75576b5affffffff8d07000017020414131832063810ffff"
        "1d0a2e06ffffffffffffffff1702060cffff2612211607101702060cffff26122116071082008e0059007f003b003f00"
        "000000ff0000ff0000000010ffffff3f88000000888477955dffffffffffffff47008e00ca00bc007300d50000000000"
        "ff00ff0000000010ffffff3f8e00000053629aa064ffffffffffffffe8008e005900f600e70026000000ffff00000000"
        "00000010ffffff3f97000000957e6c7f7effffffffffffff16008e00b9004100d30068000000ffff0000000000000010"
        "ffffff3f970000005566957879ffffffffffffff3b008e00f5007e00f2004c01000000ff0000ff0000000010ffffff3f"
        "4f00000053527e9480ffffffffffffffa8008e005e00bc0044015c00000000ffff00000000000010ffffff3f97000000"
        "517851955dffffffffff5cff5c8653ffffffffff7407000007120d100e10ffffffffffff1e0a39061a0807122d160e10"
        "1e0a20061a080712111e0e102a1410100e10ffffffffffffe600aa00ef00be003e00d8000000ff000000ff0000000010"
        "ffffff3f15000000577e899577ffffffffffffff4c00aa0059009d0018012600000000ff0000ff0000000010ffffffbf"
        "7f0000008b7bae6684ffffffffffffff9500aa0057007e003b005101000000ff0000ff0000000010ffffff3f01000000"
        "56527885aefffffffffffffff800aa005900f20057007e000000ffff0000000000000010ffffff3f97000000967e8877"
        "5dffffffffffffffb500aa00730057001801d80000000000ff00ff0000000010ffffff3f13000000947e788553ffffff"
        "ffffffff0300aa00ca0049005c0022000000ff000000ff0000000010ffffff3f2a0000006c5c889665ffffffffffffff"
        "1f8301000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
    ),
    "混合模式": (
        "9db300000802000014460b001208000a616a79ffffffffff750700000d1c3410450a31061112010c08124410ffff0d1c"
        "3410450a15120210ffff060c271cffff0d1c3410030a22142e10ffff79008d0039005e0056006900000000000000ffff"
        "00000010ffffffbf0f0000005d60ae70aeffffffffffffff0900aa0038003a005900f300000000000000ffff00000010"
        "ffffff3f320000005672a0585dffffffffffffffe600860039003a00e1009c00000000006400ff9b00000010ffffff3f"
        "8c000000577e899577ffffffffffffffc3008600390059003a009c000000006464009b9b00000010ffffff3f16000000"
        "6755aeffffffffffffffffff8300c80039003a005e00d500000000006400ff9b00000010ffffffbf0f000000779d775d"
        "ffffffffffffffff9500db0039003a00590071000000006400009bff00000010ffffff3f9600000056527885aeffffff"
        "ffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffff8a008aae6c78ffffffff"
        "00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff00486d01001b0800015c857effffffffff6a010000"
        "0b1e1e06040c071c1118111e0b1e1e06c1260c0e240e2d1602088624010c050c0f1e020c0e1e010c8624042209221110"
        "7a00b700550056007100730000000000ff00649b00000010efbdf71e07000000967874ae95ffffffffffffff6100aa00"
        "0900070008005e00000000009b00c89b00000010efbdf71e8c0000005d78ae9baeffffffffffffff4100ba0009000700"
        "08005e00000000009b969b3200000010efbdf71e0f0000006cae94807effffffffffffff5e00c8005500f7005f005c00"
        "000000c80064379b00000010efbdf71e880000008a7e87aeffffffffffffffffcb008d005500f20022009c0000000064"
        "649b009b00000010efbdf79e0300000057787e7857ffffffffffffff7900ac005500390069003a000000000037fa9637"
        "00000010efbdf71e0a0000005d60ae70aeffffffffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff000000000000000000000000000000000000000000"
        "000000000000000000000000ffffffffffffffffffffff00000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffff8a008aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffff000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000"
        "00000000ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "616101001a08000d565979ffffffffff5f02000056263e10270a23261a08010c040a0b1e56262c0c2c0cd92623268424"
        "070c3904ef26072007200720ffff07200e1affff5200c800b600c0005c003000000000007dff00820a0000004a29a594"
        "0a0000007a515a5279ffffffffffffff1900ca0056005500b6006800000000009600ff690f0000004a29a5140f000000"
        "9c56618553ffffffffffffff8700b3005600550068005c0000000000ff64009b000000104a29a514370000005b7e91ae"
        "5dfffffffffffffff2008d0056003b0060019c0000000000ff00ff00000000104a29a594050000006a9c655dffffffff"
        "ffffffffe900aa005600c0005e006900000000007d00ff82000000104a29a514050000009f788b7ea3ffffffffffffff"
        "8900dd005600c0006800b60000000000ff0000ff050000004a29a514050000009f788b7effffffffffff8aff8aae6c78"
        "ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffff8a008aae6c78ffffffff00010000ffffffff"
        "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff00000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff000000000000000000000000000000000000000000"
        "000000000000000000000000ffffffffffffffffffffff00000000000000000000000000000000000000000000000000"
        "0000000000000000ffffffffffffffffffffff0002600100150801086f5b146f70ffffff7f0700001b0a000a030c2d0c"
        "3b061510280cffffffff441432101a0a1b0cffffffff2e0e2c10030c271cffffffff011e0b160710ba00bb0039005f00"
        "c300cf00000000006400ff9b0000001094524aa98c00000066867b6469ffffffffffffff8200aa003f005d0156005500"
        "000000ff9b0000640000001094524a2996000000888477955dffffffffffffff8300db0039005e0055003a0000000000"
        "6400ff640000001094524aa90f000000779d775dffffffffffffffff1f00c4003900590014019d0000006e6464006464"
        "0000001094524a2900000000669558527effffffffffffff7c00b3006001730071005e000000ff009b00006400000010"
        "94524a290000000079ae8d8577ffffffffffffffcb008d007100f2005e0073000000d200640064640000001094524aa9"
        "8c00000057787e7857ffffffffff6fff6f5b146f70ffffff7f070000030a000a030c330c040c130c040c130cffff0c08"
        "3210ffff330c050cffff101e34102112360e360effff0f180210040c6900aa0059009d004c01b600000000ff000000ff"
        "0000001094524aa99400000087778777ffffffffffffffffd900c600260059009d004c01000000ff9b00006400000010"
        "94524a2980000000787e896fffffffffffffffffc700c80039005e003a00f7000000006e0000c8c80000001094524aa9"
        "110000007495577e89ffffffffffffff4100b3005e00b6007100730000006e00c80000c80000001094524a2941000000"
        "6cae94807effffffffffffff2200c4003900e00055003a0000006e64640064640000001094524a29000000006695577e"
        "89ffffffffffffff7000b7005900b600e0009d000000ff00000000ff0000001094524a29930000005b52957effffffff"
        "ffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00ef5f010000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000009db300001408010c6562145652ffffff820400001f1c1f10ffff10121c10ffff"
        "0310210affff21142114ffff090c040cffff101e3d1041100310210affff29062906ffffd70088005b00030173000d01"
        "000000009bff0064000000104a29a5940d0000006685ae77ffffffffffffffff8b00b70023012b00410130000000ff00"
        "000000ff000000104a29a5142d00000055715d60aeffffffffffffff57008c002301e3002d00db000000c800640000d2"
        "000000104a29a514140000008d858b7effffffffffffffffc300b700230119018500db000000c8006e0000c800000010"
        "4a29a514910000006755aeffffffffffffffffffde00b7005b00f30069006d0000009b00640000ff000000104a29a514"
        "170000005b66ae8bffffffffffffffff1c008e005b0044006f001c000000ff00000000ff000000104a29a51494000000"
        "5b7e959b7effffffffff65ff6562145652ffffff820400002b0c040c200a0506411637102b0c040c200a36062b101f10"
        "180c020cffff151e2f143e10190c190cffff0f0a010cffffa200bb005b0085006f000a010000ff006400009b00000010"
        "4a29a5948000000055556061ffffffffffffffffb800b4002301710027006f0000009b00640000ff000000104a29a514"
        "140000006f787978ffffffffffffffff6300b70023016a002b0085000000ff00000000ff000000104a29a59491000000"
        "577e8977aeffffffffffffff5b00b70023016e00b60030000000ff00000000ff000000104a29a514140000009b795c82"
        "7effffffffffffffc300b7005b0019018500db000000c8006e0000c8000000104a29a514940000006755aeffffffffff"
        "ffffffff8d0087005b001c00cb006d000000ff00000000ff000000104a29a594300000005698649d5dffffffffff8aff"
        "8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff006d5c01000f0802066c6096ff"
        "ffffffff8e07000017021d0effff120e25124110050a2e063210ffffffffffff1702060cffff2612211632101702060c"
        "ffff2612211632102d00ab001301ca00bc004e000000ff000000ff0000000010ffffff3f11000000776c7a5c51ffffff"
        "ffffffff7900ab005e003a007f0069000000ff000000ff0000000010ffffffbf100000005d60ae70aeffffffffffffff"
        "d900a800b900220018013d010000ffff0000000000000010ffffff3f01000000787e896fffffffffffffffffa400a800"
        "5f008a00b9004c010000ffff0000000000000010ffffff3f010000007679698e58ffffffffffffff2600ab0020013b01"
        "b90005010000000000ffff0000000010ffffff3f100000005785535a7effffffffffffffa600a8003e0181004c015c00"
        "000000ff00ff000000000010ffffff3f010000007a9480517effffffffff75ff75576b5affffffff8d07000017020414"
        "131832063810ffff1d0a2e06ffffffffffffffff1702060cffff2612211607101702060cffff26122116071082008e00"
        "59007f003b003f00000000ff0000ff0000000010ffffff3f88000000888477955dffffffffffffff47008e00ca00bc00"
        "7300d50000000000ff00ff0000000010ffffff3f8e00000053629aa064ffffffffffffffe8008e005900f600e7002600"
        "0000ffff0000000000000010ffffff3f97000000957e6c7f7effffffffffffff16008e00b9004100d30068000000ffff"
        "0000000000000010ffffff3f970000005566957879ffffffffffffff3b008e00f5007e00f2004c01000000ff0000ff00"
        "00000010ffffff3f4f00000053527e9480ffffffffffffffa8008e005e00bc0044015c00000000ffff00000000000010"
        "ffffff3f97000000517851955dffffffffff5cff5c8653ffffffffff7407000007120d100e10ffffffffffff1e0a3906"
        "1a0807122d160e101e0a20061a080712111e0e102a1410100e10ffffffffffffe600aa00ef00be003e00d8000000ff00"
        "0000ff0000000010ffffff3f15000000577e899577ffffffffffffff4c00aa0059009d0018012600000000ff0000ff00"
        "00000010ffffffbf7f0000008b7bae6684ffffffffffffff9500aa0057007e003b005101000000ff0000ff0000000010"
        "ffffff3f0100000056527885aefffffffffffffff800aa005900f20057007e000000ffff0000000000000010ffffff3f"
        "97000000967e88775dffffffffffffffb500aa00730057001801d80000000000ff00ff0000000010ffffff3f13000000"
        "947e788553ffffffffffffff0300aa00ca0049005c0022000000ff000000ff0000000010ffffff3f2a0000006c5c8896"
        "65ffffffffffffff1f8301000208000d8d85539053ffffff62010000140aa826ffff231e0710ffff36123c10ffff4616"
        "2f141a08290c010cffff13062310000c271ca82622162c0e26180a103400a800cf00a400fc00a3000000c86e00c80000"
        "8a0000004a29a5148a0000006684ae5dffffffffffffffff8800ab0035002c001c00530000006e00c800c80000000010"
        "4a29a5140700000098ae5d60aeffffffffffffff8900ab00a10016013c00b00000006400d200c800000000104a29a514"
        "070000009f788b7effffffffffffffff7100de003500710022006b000000ff000000ff00000000104a29a59410000000"
        "77a057aeffffffffffffffff5300e1001a010e0013001c00000064646464006e850000004a29a5948500000056736888"
        "ffffffffffffffff7a00c600a4005f01710018010000ff00ff000000820000004a29a51482000000967874ae95ffffff"
        "ffff8aff8aae6c78ffffffff00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffffffffffffffffffffffffffff0000000000000000000000000000000000000000000000000000000000000000"
        "ffffffffffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffff"
        "ffffffffffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffff"
        "ffffff000000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffff8a008aae6c78ffffffff"
        "00010000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "ffffffff0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff00"
        "0000000000000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff0000000000"
        "00000000000000000000000000000000000000000000000000000000ffffffffffffffffffffff000000000000000000"
        "000000000000000000000000000000000000000000000000ffffffffffffffffffffff00000000000000000000000000"
        "0000000000000000000000000000000000000000ffffffffffffffffffffff0000000000000000000000000000000000"
        "00000000000000000000000000000000ffffffffffffffffffffff006c6301000808020e699a79ffffffffff60050000"
        "3e0c430a34100e021b141b14241e000cffff1b142f140f10031e040cffff0725141035101d0c1d0c010c24143d101110"
        "7f00c6000c0018015b001701000064d20064006400000010efbdf71e8000000056527b5dffffffffffffffff0600c600"
        "5101e8004c01c8000000c8c8006e000000000010efbdf71e35000000788cae957effffffffffffff7000c600e0002000"
        "32011801000064d2c800000000000010efbdf71e090000005b52957effffffffffffffff3b00c600f500e7004c015b00"
        "00006ec800c8000000000010efbdf71e3f00000053527e9480ffffffffffffff4c00c6002600cd0018015b00000064d2"
        "c800000000000010efbdf71e020000008b7bae6684ffffffffffffffe500c600f200b300260044000000c86ec8000000"
        "00000010efbdf79e080000006d7987aeffffffffffff6fff6f6556ffffffffff8a0500000606010cffffffffffffffff"
        "20144410ffff010a2006080e340cffffffffffffffffffff020a21144410040c17120a0e1c00d90032015b0026004c01"
        "0000ff0000ff000000000010efbdf71e0d0000005b7e959b7effffffffffffff9400d900c800e70026001500000000ff"
        "00ff000000000010efbdf71e030000006a587885aeffffffffffffff4e00d9005401e7002500260000006e6464640064"
        "00000010efbdf79e9400000088847ba09dffffffffffffff8800d900e700af002c0026000000ff00ff00000000000010"
        "efbdf71e2100000098ae5d60aeffffffffffffff1f00d90014014c011801440000006e646464006400000010efbdf71e"
        "17000000669558527effffffffffffff3500d900d8004c01e7005b0000006ec800c8000000000010efbdf71e80000000"
        "9e795c517effffffffff60ff605979ffffffffff6f0500000b1e081e280e140e0614240a33141a08000c17080a060e10"
        "02100a06040c251e1110010c360e360effff0f181110050c6a00bb001900b3000801180100000000ffff000000000010"
        "efbdf71e080000005b7c7177aeffffffffffffff7b00bb00a300b300d3004c0100000000ff0000ff00000010efbdf71e"
        "170000005d64775258ffffffffffffff7e00bb00070009001801e70000006e646464006400000010efbdf71e53000000"
        "98ae96aeffffffffffffffff4400bb00df005b00ee0017010000ff0000ff000000000010efbdf71e3f00000056527857"
        "aeffffffffffffff3900bb002500ee00e7004c0100000000c86e00c800000010efbdf71e08000000555a788c79ffffff"
        "ffffffff3e00bb0022005b001900440000006e646464006400000010efbdf71e0d00000066867b9a7effffffffffffff"
        "d66d01000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
    ),
}

ECARD_BASE = "[[main+041F8688]+4BD8]+1E000"
ECARD_SIZE = 0x2000        # 8KB
ECARD_CHUNK = 0x400        # 单次 1KB


ECARD_ACTIVE = {"name": None}     # 当前写入的模式；None = 未写 / 已还原
ECARD_BUTTONS = {}                # 模式名 -> 按钮


def ecard_data(name):
    return bytes.fromhex(ECARD_HEX[name])


def ecard_apply_state():
    """写过一个模式后，其它三个灰掉，只剩「还原」可点"""
    connected = is_linked()
    if not connected:
        ECARD_ACTIVE["name"] = None
    cur = ECARD_ACTIVE["name"]
    for name, b in ECARD_BUTTONS.items():
        try:
            b.config(state="normal" if connected and (cur is None or name == cur)
                     else "disabled",
                     style="Active.TButton" if name == cur else "Compact.TButton")
        except tk.TclError:
            pass
    try:
        _b_ec_restore.config(state="normal" if connected else "disabled")
    except (NameError, tk.TclError):
        pass


def ecard_worker(name):
    """name=None 表示还原（整段填 FF）；只写不读"""
    if not _need_link():
        return

    data = ecard_data(name) if name else b"\xff" * ECARD_SIZE
    label = name or "还原（全部 FF）"

    addr = get_final_address(ECARD_BASE)
    if addr is None:
        lbl_status.config(text=f"{label} 寻址失败", fg="red")
        return

    t0 = time.perf_counter()
    for off in range(0, ECARD_SIZE, ECARD_CHUNK):
        chunk = data[off:off + ECARD_CHUNK]
        # poke_hex 把 hex 当“数值”按小端写，先倒序，内存里才是 bin 的原顺序
        if not poke_hex(addr + off, chunk[::-1].hex(), len(chunk)):
            lbl_status.config(text=f"{label} 写入失败 @ +{off:#X}", fg="red")
            return

    ECARD_ACTIVE["name"] = name
    ecard_apply_state()
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(text=f"{label} 已写入（{ECARD_SIZE} 字节，{cost:.0f}ms）",
                      fg=DECRYPT_GREEN)


def on_ecard(name):
    threading.Thread(target=ecard_worker, args=(name,), daemon=True).start()


# --- E+卡复刻页 UI ---
row_ec = tk.Frame(page_ecard, bg=BG_WIN)
row_ec.pack(fill="x", padx=PAD_X, pady=(10, 0))

for _ename in ("单人模式", "双人模式", "淘汰模式", "混合模式"):
    _b = ttk.Button(row_ec, text=_ename, width=9, state="disabled",
                    style="Compact.TButton",
                    command=lambda n=_ename: on_ecard(n))
    _b.pack(side=tk.LEFT, padx=(0, 6))
    ECARD_BUTTONS[_ename] = _b

_b_ec_restore = ttk.Button(row_ec, text="还原", width=6, state="disabled",
                           style="Compact.TButton",
                           command=lambda: on_ecard(None))
_b_ec_restore.pack(side=tk.RIGHT)

# 精灵事件页：顶部右侧按钮（与对战页「训练家队伍」同一摆法）
_event_top = tk.Frame(page_event, bg=BG_WIN)
_event_top.pack(fill="x", padx=PAD_X, pady=(4, 0))

# ---------- 跳过标题（火红/叶绿两套地址，各两处） ----------
TITLE_SKIP = {
    "patches": [
        {"expr": "[[main+041F8688]+4AD0]+F0DA4", "off": "0F100D",
         "on": "07C1D9", "ver": "fr"},
        {"expr": "[[main+041F8688]+4AD0]+F0D9A", "off": "FBCFF70F",
         "on": "4700B431", "ver": "fr"},
        {"expr": "[[main+041F8688]+4AD0]+F0D7C", "off": "0F0FE5",
         "on": "07C1D9", "ver": "lg"},
        {"expr": "[[main+041F8688]+4AD0]+F0D72", "off": "FBE3F70F",
         "on": "4700B431", "ver": "lg"},
    ],
}
TITLE_SKIP_STATE = {"on": False}


# ---------- 禁用 R 键帮助（4 种卡带，各一条 4 字节指令） ----------
R_HELP_TABLE = {
    ("jp", "fr"): ("[[main+041F8688]+4AD0]+512", "FB91F13F"),
    ("jp", "lg"): ("[[main+041F8688]+4AD0]+512", "FB7DF13F"),
    ("us", "fr"): ("[[main+041F8688]+4AD0]+52A", "FF1FF13E"),
    ("us", "lg"): ("[[main+041F8688]+4AD0]+52A", "FF0BF13E"),
}
R_HELP_STATE = {"on": False}


def r_help_apply():
    """名字不变，用蓝字表示已禁用"""
    try:
        _b_rhelp.config(style="Active.TButton" if R_HELP_STATE["on"] else "Compact.TButton")
    except tk.TclError:
        pass


def on_r_help():
    threading.Thread(target=r_help_worker, daemon=True).start()


def r_help_worker():
    """开启 = 写 00000000（掉指令），关闭 = 写回原指令"""
    if not _need_link():
        return

    expr, off_val = R_HELP_TABLE[("us" if is_us() else "jp",
                                  "lg" if is_leafgreen() else "fr")]
    addr = get_final_address(expr)
    if addr is None:
        lbl_status.config(text="禁用R键帮助 寻址失败", fg="red")
        return

    turning_on = not R_HELP_STATE["on"]
    val = "00000000" if turning_on else off_val

    t0 = time.perf_counter()
    if not poke_hex(addr, val, 4):
        lbl_status.config(text=f"禁用R键帮助 写入失败（{val}）", fg="red")
        return

    R_HELP_STATE["on"] = turning_on
    r_help_apply()
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(
        text=f"禁用R键帮助 {'已禁用' if turning_on else '已还原'}（{val}，{cost:.1f}ms）",
        fg=DECRYPT_GREEN if turning_on else FG_DIM)


def title_skip_apply():
    """名字不变，用蓝字表示当前已开启"""
    on = TITLE_SKIP_STATE["on"]
    try:
        _b_title.config(style="Active.TButton" if on else "Compact.TButton")
    except tk.TclError:
        pass


def on_title_skip():
    threading.Thread(target=title_skip_worker, daemon=True).start()


def title_skip_worker():
    """两处地址一起换（长度按字符串自己算：3 字节 / 4 字节）"""
    if not _need_link():
        return

    turning_on = not TITLE_SKIP_STATE["on"]
    key = "on" if turning_on else "off"

    plan, bad = resolve_plan(active_patches(TITLE_SKIP), key)
    if plan is None:
        lbl_status.config(text=f"跳过标题 寻址失败：{bad['expr']}", fg="red")
        return

    t0 = time.perf_counter()
    fail = write_plan(plan)
    if fail:
        lbl_status.config(text=f"跳过标题 写入失败 @ 0x{fail[0]:X}（{fail[1]}）", fg="red")
        return

    TITLE_SKIP_STATE["on"] = turning_on
    title_skip_apply()
    cost = (time.perf_counter() - t0) * 1000
    lbl_status.config(
        text=f"跳过标题 {'已开启' if turning_on else '已关闭'}"
             f"（{len(plan)} 处，{cost:.1f}ms）",
        fg="green" if turning_on else FG_DIM)


DEX_BUTTONS.append(_b_title)      # 顶部「跳过标题」（跟着连接状态启用）
DEX_BUTTONS.append(_b_rhelp)      # 顶部「禁用R键帮助」

_b_legend = ttk.Button(_event_top, text="传说圣兽", width=10, state="disabled",
                       style="Compact.TButton", command=open_legend)
DEX_BUTTONS.append(_b_legend)

_b_edit = ttk.Button(_event_top, text="图鉴编辑", width=10, state="disabled",
                     style="Compact.TButton", command=open_dex_editor)
DEX_BUTTONS.append(_b_edit)

# 右起：图鉴编辑 → 传说圣兽 → 传送门启用
_b_edit.pack(side=tk.RIGHT)
_b_legend.pack(side=tk.RIGHT, padx=(0, 6))

# 同一行的传送门： 传送门 [下拉框] [启用] [图鉴编辑]
btn_tp2 = ttk.Button(_event_top, text="启用", width=6, state="disabled",
                     style="Compact.TButton", command=on_tp_click)
btn_tp2.pack(side=tk.RIGHT, padx=(6, 6))
DEX_BUTTONS.append(btn_tp2)

tp_combo2 = ttk.Combobox(_event_top, values=TP_DISPLAY, state="normal",
                         width=16, height=20)
tp_combo2.pack(side=tk.RIGHT, fill="x", expand=True)
_COMBO_CAP[tp_combo2] = 18     # 长地点名只在下拉列表里完整显示，别把整页撑宽
tp_combo2.bind("<<ComboboxSelected>>", on_tp_select2)
tp_combo2.bind("<Return>", on_tp_enter2)
make_searchable(tp_combo2, TP_DISPLAY)

tk.Label(_event_top, text="传送门", bg=BG_WIN, fg=FG_TEXT,
         font=FONT_UI).pack(side=tk.RIGHT, padx=(0, 6))

# 精灵事件页：御三家（选哪个就拿哪个，写 2 字节）
frame_starter = make_group(page_event, "初始御三家功能")
frame_starter.pack(fill="x", padx=PAD_X, pady=(4, 4))

_starter_box = tk.Frame(frame_starter.inner, bg=BG_WIN)
_starter_box.pack(fill="x", padx=10, pady=(3, 4))
for _c in range(3):
    _starter_box.columnconfigure(_c, weight=1, uniform="starter")

# 第 1 列：御三家选择（可搜索下拉）
_c1 = tk.Frame(_starter_box, bg=BG_WIN)
_c1.grid(row=0, column=0, sticky="ew", padx=(0, 8))

lbl_starter_bag = tk.Label(_c1, text="御三家选择", bg=BG_WIN, fg=FG_TEXT,
                           font=FONT_UI, anchor="w")
lbl_starter_bag.pack(side=tk.LEFT)
make_info_mark(_c1, STARTER_ITEM["hint"], padx=(4, 0))

_scombo = ttk.Combobox(_c1, values=[n for n, _ in STARTER_OPTIONS],
                       state="disabled", width=9, height=24)
_scombo.pack(side=tk.RIGHT)
_COMBO_CAP[_scombo] = 13      # アンノーン（Ａ）等超长项只在下拉列表里完整显示

_starter_row = {"item": STARTER_ITEM, "label": lbl_starter_bag, "btn": None,
                "combo": _scombo, "num": None, "active": False, "job": None}
_scombo.bind("<<ComboboxSelected>>", lambda e: on_enc_select(_starter_row))
ENC_ROWS.append(_starter_row)
make_searchable(_scombo, [n for n, _ in STARTER_OPTIONS])

# 第 2、3 列：恢复桌面精灵球 / 无限拿御三家
add_toggle_cells(_starter_box, STARTER_TOGGLES, 3, start=1)

# ---------------- 化石相关 ----------------
frame_fossil = make_group(page_event, "化石相关")
frame_fossil.pack(fill="x", padx=PAD_X, pady=(0, 4))

_fossil_box = tk.Frame(frame_fossil.inner, bg=BG_WIN)
_fossil_box.pack(fill="x", padx=10, pady=(3, 4))
for _c in range(2):
    _fossil_box.columnconfigure(_c, weight=1, uniform="fossil")

add_toggle_cells(_fossil_box, FOSSIL_TOGGLES, 2, by_column=True)   # 月见山一列、琥珀一列

# ---------------- 精灵再战 ----------------
frame_sprite = make_group(page_event, "精灵再战（开启后移动人物出现）")
frame_sprite.pack(fill="x", padx=PAD_X, pady=(0, 4))

_sprite_box = tk.Frame(frame_sprite.inner, bg=BG_WIN)
_sprite_box.pack(fill="x", padx=10, pady=(3, 4))
for _c in range(3):
    _sprite_box.columnconfigure(_c, weight=1, uniform="sprite")

add_toggle_cells(_sprite_box, SPRITE_TOGGLES, 3)

# ---------------- 精灵获取 ----------------
frame_acquire = make_group(page_event, "精灵获取")
frame_acquire.pack(fill="x", padx=PAD_X, pady=(0, 4))

_acquire_box = tk.Frame(frame_acquire.inner, bg=BG_WIN)
_acquire_box.pack(fill="x", padx=10, pady=(3, 4))
for _c in range(2):
    _acquire_box.columnconfigure(_c, weight=1, uniform="acquire")

add_toggle_cells(_acquire_box, ACQUIRE_TOGGLES, 2)

# [区域 8] 状态栏
lbl_status = tk.Label(root, text="Ready", bg=BG_WIN, fg=FG_DIM, font=FONT_UI, anchor="w")
lbl_status.pack(side="bottom", fill="x", padx=PAD_X, pady=3)

# 关窗口前先停掉锁定线程、断开 socket
def on_close():
    global switch_socket
    _remember_pos()
    _data = load_config()
    if WIN_POS["x"] is not None:
        _data["pos"] = [WIN_POS["x"], WIN_POS["y"]]
    save_config(_data)
    stop_all_locks()
    close_links()
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_close)

# 默认显示基础功能页（首次也会把窗口调到合适尺寸）
apply_language()
switch_tab("base")
refresh_tab_bar()

if START_POS is not None:
    _sw, _sh = root.winfo_screenwidth(), root.winfo_screenheight()
    _x = max(-200, min(START_POS[0], _sw - 200))
    _y = max(0, min(START_POS[1], _sh - 120))
    root.geometry(f"+{_x}+{_y}")
    root.update_idletasks()
    WIN_POS.update({"x": _x, "y": _y, "w": root.winfo_width()})

# 尺寸/位置都算好了再显示窗口
root.deiconify()

root.mainloop()
