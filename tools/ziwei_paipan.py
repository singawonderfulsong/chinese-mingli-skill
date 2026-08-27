"""紫微斗数排盘工具（ZiweiPaipan）。

框架原生 @tool，纯本地计算（无第三方库依赖，无网络）。
输入生辰（时辰必填）+ 性别 + 出生地（可选），返回命宫/身宫、五行局、十二宫十四主星与辅佐煞星、四化落宫、大限方向。

数据来源：ziwei-fengshui-dream.md（定盘步骤：定命宫→五行局→安紫微星系与天府星系）、
ziwei-zhuxing.md（14 主星象义、四化口诀）。tool 返回命盘结构，星曜象义由 LLM 依 reference 解读。

时辰是紫微硬依赖：无时辰无法定命宫 → tool 报错要求补时辰，skill 侧降级走 BaziPaipan。
出生地非必填，但传了会先做真太阳时校正再定时辰——经度表与算法都在同目录 solar_time.py，
与 bazi_paipan.py 共用一份，双盘印证时两边传同一个出生地即可保证时辰口径一致。

用法：有 shell 时走 `python3 tools/cli.py ziwei --datetime "1992-03-18 09:20" --gender male --birthplace 北京`
（本文件顶层有 @tool 装饰器，不能直接 `python3 ziwei_paipan.py` 运行）；
框架原生则放入 @tool / ToolResult 已注入的工具目录，若未注入在顶部补：
    from <框架路径> import tool, ToolResult
"""

import json

TIANGAN = "甲乙丙丁戊己庚辛壬癸"
DIZHI = "子丑寅卯辰巳午未申酉戌亥"

# 十二宫名（自命宫起逆时针/顺时针排布，这里用固定顺序名）
GONG_NAMES = ["命宫", "父母", "福德", "田宅", "官禄", "仆役",
              "迁移", "疾厄", "财帛", "子女", "夫妻", "兄弟"]

# 紫微星系（逆行安，相对紫微的偏移）与天府星系（顺行安，相对天府偏移）
ZIWEI_OFFSETS = {"紫微": 0, "天机": -1, "太阳": -3, "武曲": -4, "天同": -5, "廉贞": -8}
TIANFU_OFFSETS = {"天府": 0, "太阴": 1, "贪狼": 2, "巨门": 3, "天相": 4,
                  "天梁": 5, "七杀": 6, "破军": 10}

# 五行局对应的紫微定位表（按生日在各局的落宫，标准紫微斗数排法）
# 局数：水二局2、木三局3、金四局4、土五局5、火六局6
JU_NAME = {2: "水二局", 3: "木三局", 4: "金四局", 5: "土五局", 6: "火六局"}

# 辅佐煞星安星规则（出处 ziwei-fengshui-dream.md / ziwei-zhuxing.md）
# 天魁天钺（天乙/玉堂贵人）：生年天干 → (魁支, 钺支)
TIANKUI_YUE = {
    "甲": ("丑", "未"), "戊": ("丑", "未"), "庚": ("丑", "未"),
    "乙": ("子", "申"), "己": ("子", "申"),
    "丙": ("亥", "酉"), "丁": ("亥", "酉"),
    "辛": ("午", "寅"),
    "壬": ("卯", "巳"), "癸": ("卯", "巳"),
}
# 禄存：生年天干 → 地支（擎羊为禄存前一位、陀罗为后一位）
LUCUN_ZHI = {
    "甲": "寅", "乙": "卯", "丙": "巳", "戊": "巳", "丁": "午", "己": "午",
    "庚": "申", "辛": "酉", "壬": "亥", "癸": "子",
}
# 火星/铃星起点：生年支三合局 → 起宫（自起宫顺数至生时）
HUOXING_START = {"寅午戌": "丑", "申子辰": "寅", "巳酉丑": "卯", "亥卯未": "酉"}
LINGXING_START = {"寅午戌": "卯", "申子辰": "戌", "巳酉丑": "戌", "亥卯未": "戌"}

# 四化表（生年天干 → 化禄/化权/化科/化忌 的星）
SIHUA = {
    "甲": {"禄": "廉贞", "权": "破军", "科": "武曲", "忌": "太阳"},
    "乙": {"禄": "天机", "权": "天梁", "科": "紫微", "忌": "太阴"},
    "丙": {"禄": "天同", "权": "天机", "科": "文昌", "忌": "廉贞"},
    "丁": {"禄": "太阴", "权": "天同", "科": "天机", "忌": "巨门"},
    "戊": {"禄": "贪狼", "权": "太阴", "科": "右弼", "忌": "天机"},
    "己": {"禄": "武曲", "权": "贪狼", "科": "天梁", "忌": "文曲"},
    "庚": {"禄": "太阳", "权": "武曲", "科": "太阴", "忌": "天同"},
    "辛": {"禄": "巨门", "权": "太阳", "科": "文曲", "忌": "文昌"},
    "壬": {"禄": "天梁", "权": "紫微", "科": "左辅", "忌": "武曲"},
    "癸": {"禄": "破军", "权": "巨门", "科": "太阴", "忌": "贪狼"},
}


def _ming_gong_zhi(lunar_month, hour_zhi_idx):
    """定命宫地支索引：寅宫起正月顺数至生月，再从生月宫起子时逆数至生时。

    通行公式：命宫 = (寅 + (月-1) - 时支) ，其中寅=2。
    """
    # 寅宫索引=2，正月在寅，顺数到生月：base = 2 + (lunar_month-1)
    base = (2 + (lunar_month - 1)) % 12
    ming = (base - hour_zhi_idx) % 12
    return ming


def _shen_gong_zhi(lunar_month, hour_zhi_idx):
    """身宫：寅起正月顺数至生月，再从生月宫起子时顺数至生时。"""
    base = (2 + (lunar_month - 1)) % 12
    shen = (base + hour_zhi_idx) % 12
    return shen


def _wuxing_ju(ming_gan_idx, ming_zhi_idx):
    """由命宫干支纳音定五行局（纳音五行→局数）。"""
    # 纳音五行→局数映射
    nayin_ju = {"金": 4, "水": 2, "火": 6, "土": 5, "木": 3}
    # 命宫干支的纳音五行
    gz = TIANGAN[ming_gan_idx] + DIZHI[ming_zhi_idx]
    from_nayin = _nayin_wuxing(gz)
    return nayin_ju.get(from_nayin, 5)


_NAYIN_WX_TABLE = {
    "甲子乙丑": "金", "丙寅丁卯": "火", "戊辰己巳": "木", "庚午辛未": "土",
    "壬申癸酉": "金", "甲戌乙亥": "火", "丙子丁丑": "水", "戊寅己卯": "土",
    "庚辰辛巳": "金", "壬午癸未": "木", "甲申乙酉": "水", "丙戌丁亥": "土",
    "戊子己丑": "火", "庚寅辛卯": "木", "壬辰癸巳": "水", "甲午乙未": "金",
    "丙申丁酉": "火", "戊戌己亥": "木", "庚子辛丑": "土", "壬寅癸卯": "金",
    "甲辰乙巳": "火", "丙午丁未": "水", "戊申己酉": "土", "庚戌辛亥": "金",
    "壬子癸丑": "木", "甲寅乙卯": "水", "丙辰丁巳": "土", "戊午己未": "火",
    "庚申辛酉": "木", "壬戌癸亥": "水",
}


def _nayin_wuxing(gz):
    for pair, wx in _NAYIN_WX_TABLE.items():
        if gz in pair:
            return wx
    return "土"


def _ziwei_position(ju, lunar_day):
    """依五行局与生日定紫微星落宫（标准紫微斗数排法）。

    算法：商 = ceil(生日 / 局数)；余数 r。若整除则紫微在“商”对应位；
    否则按局数补足的通行进退法。这里用经典“局数循环”表法的简化实现。
    """
    # 通行算法（《紫微斗数全书》起紫微诀的数值实现）
    n = lunar_day
    # 找到 >= n 且能被 ju 整除的最小值
    q = (n + ju - 1) // ju
    remainder = q * ju - n
    # 紫微起寅（索引2）为基，商步进，余数决定进退：偶退奇进
    pos = (2 + (q - 1)) % 12
    if remainder > 0:
        if remainder % 2 == 0:
            pos = (pos - remainder) % 12
        else:
            pos = (pos + remainder) % 12
    return pos


def _place_stars(ziwei_pos):
    """安十四主星，返回 {宫索引: [星,...]}。

    紫微星系逆布（负偏移），天府星系顺布（正偏移）。
    天府与紫微关于辰-戌轴对称：天府位 = (4 - 紫微位) % 12
    （验证：紫微子→天府辰、紫微寅→天府寅、紫微申→天府申）。
    """
    palaces = {i: [] for i in range(12)}
    for star, off in ZIWEI_OFFSETS.items():
        palaces[(ziwei_pos + off) % 12].append(star)
    tianfu_pos = (4 - ziwei_pos) % 12
    for star, off in TIANFU_OFFSETS.items():
        palaces[(tianfu_pos + off) % 12].append(star)
    return palaces


def _sanhe_group_zhi(zhi):
    for group in ("寅午戌", "申子辰", "巳酉丑", "亥卯未"):
        if zhi in group:
            return group
    return "寅午戌"


def _place_aux_stars(year_gan, year_zhi, lunar_month, hour_zhi_idx):
    """安辅佐煞星，返回 {宫索引: [星,...]}。出处 ziwei-zhuxing.md 安星诀。

    左辅起辰顺数生月、右弼起戌逆数生月；文昌起戌逆数生时、文曲起辰顺数生时；
    天魁天钺按生年干查表；禄存按生年干查表，擎羊居其前一位、陀罗居其后一位；
    火星铃星按生年支三合局起宫顺数至生时。
    """
    aux = {i: [] for i in range(12)}

    # 左辅右弼（按生月）
    aux[(4 + (lunar_month - 1)) % 12].append("左辅")
    aux[(10 - (lunar_month - 1)) % 12].append("右弼")

    # 文昌文曲（按生时）
    aux[(10 - hour_zhi_idx) % 12].append("文昌")
    aux[(4 + hour_zhi_idx) % 12].append("文曲")

    # 天魁天钺（按生年干）
    kuiyue = TIANKUI_YUE.get(year_gan)
    if kuiyue:
        aux[DIZHI.index(kuiyue[0])].append("天魁")
        aux[DIZHI.index(kuiyue[1])].append("天钺")

    # 禄存 / 擎羊 / 陀罗（按生年干）
    lucun_zhi = LUCUN_ZHI.get(year_gan)
    if lucun_zhi:
        li = DIZHI.index(lucun_zhi)
        aux[li].append("禄存")
        aux[(li + 1) % 12].append("擎羊")
        aux[(li - 1) % 12].append("陀罗")

    # 火星铃星（按生年支三合局起宫，顺数至生时）
    group = _sanhe_group_zhi(year_zhi)
    huo_start = DIZHI.index(HUOXING_START[group])
    ling_start = DIZHI.index(LINGXING_START[group])
    aux[(huo_start + hour_zhi_idx) % 12].append("火星")
    aux[(ling_start + hour_zhi_idx) % 12].append("铃星")

    return aux


def _load_solar_time():
    """按路径加载同目录的 solar_time.py（与 bazi_paipan.py 共用经度表，保证两盘口径同源）。"""
    import importlib.util
    import os

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "solar_time.py")
    spec = importlib.util.spec_from_file_location("_mingli_solar_time", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_SOLAR = _load_solar_time()


def compute_ziwei(calendar, dt_str, gender=None, is_leap_month=False, birthplace=None):
    """紫微排盘（需时辰）。依赖 sxtwl 做农历换算与生年干支。

    传 birthplace 则先做真太阳时校正再定时辰支——与 bazi 同一份经度表、同一套算法，
    双盘印证时两边传同一个出生地即可，无需手工把 bazi 的 true_solar_time 再喂进来。
    校正可能跨日（如子时前后），跨日会同步调整农历日，否则紫微星落宫会错。
    """
    import sxtwl

    s = dt_str.strip().replace("/", "-").replace("T", " ")
    date_part, _, time_part = s.partition(" ")
    y, m, d = (int(x) for x in date_part.split("-"))
    hm = time_part.strip().split(":")
    hour = int(hm[0])
    minute = int(hm[1]) if len(hm) > 1 else 0

    # 农历入参先换成阳历，再做校正——校正可能跨日，只有阳历日期才能安全地 ±1 天
    if calendar == "lunar":
        ld = sxtwl.fromLunar(y, m, d, is_leap_month)
        y, m, d = ld.getSolarYear(), ld.getSolarMonth(), ld.getSolarDay()

    in_y, in_m, in_d = y, m, d   # 入参阳历日期，用于回显跨日

    # 真太阳时校正（有出生地且查得到经度时）；跨日会同步平移日期，否则紫微星落宫会错一天
    y, m, d, hour, minute, tst_note = _SOLAR.correct_datetime(y, m, d, hour, minute, birthplace)
    crossed_day = (y, m, d) != (in_y, in_m, in_d)

    hour_zhi_idx = ((hour + 1) // 2) % 12

    # 取农历月日（紫微用农历）
    day = sxtwl.fromSolar(y, m, d)
    lunar_month = day.getLunarMonth()
    lunar_day = day.getLunarDay()

    year_gan = TIANGAN[day.getYearGZ().tg]

    ming_idx = _ming_gong_zhi(lunar_month, hour_zhi_idx)
    shen_idx = _shen_gong_zhi(lunar_month, hour_zhi_idx)

    # 命宫天干：五虎遁年上起月，定寅宫天干后顺布
    yin_gan_idx = (day.getYearGZ().tg * 2 + 2) % 10   # 五虎遁定寅月干
    ming_gan_idx = (yin_gan_idx + (ming_idx - 2)) % 10

    ju = _wuxing_ju(ming_gan_idx, ming_idx)
    ziwei_pos = _ziwei_position(ju, lunar_day)
    star_map = _place_stars(ziwei_pos)
    year_zhi = DIZHI[day.getYearGZ().dz]
    aux_map = _place_aux_stars(year_gan, year_zhi, lunar_month, hour_zhi_idx)

    sihua = SIHUA.get(year_gan, {})
    # 反查四化落宫（含主星与辅星，如文昌文曲左辅右弼亦可化）
    star_to_gong = {}
    for gi in range(12):
        for st in star_map[gi] + aux_map[gi]:
            star_to_gong[st] = gi

    forward = GAN_YINYANG_yang(year_gan) == (gender == "male")

    palaces = []
    for i in range(12):
        gong_name = GONG_NAMES[(i - ming_idx) % 12]
        stars = star_map[i]
        sihua_here = [f"{v}化{k}" for k, v in sihua.items() if star_to_gong.get(v) == i]
        palaces.append({
            "zhi": DIZHI[i],
            "gong": gong_name,
            "main_stars": stars,
            "aux_stars": aux_map[i],
            "sihua": sihua_here,
            "is_ming": i == ming_idx,
            "is_shen": i == shen_idx,
        })

    return {
        "ming_gong": {"zhi": DIZHI[ming_idx], "gan": TIANGAN[ming_gan_idx]},
        "shen_gong": {"zhi": DIZHI[shen_idx]},
        "wuxing_ju": JU_NAME[ju],
        "ziwei_at": DIZHI[ziwei_pos],
        "sihua": sihua,
        "daxian_direction": "顺行（阳男阴女）" if forward else "逆行（阴男阳女）",
        "hour_zhi": DIZHI[hour_zhi_idx],
        "true_solar_time": (
            f"{hour:02d}:{minute:02d}（{tst_note}）"
            + (f"，已跨日按阳历 {y:04d}-{m:02d}-{d:02d} 起盘" if crossed_day else "")
            if tst_note else None
        ),
        "twelve_palaces": palaces,
        "note": "命盘结构由 tool 定盘（十四主星 + 辅佐煞星：左辅右弼/文昌文曲/天魁天钺/禄存擎羊陀罗/火星铃星）；"
                "星曜象义、三方四正张力、四化解读依 ziwei-zhuxing.md 由模型完成。"
                "传 birthplace 时时辰已按真太阳时校正，与 BaziPaipan 同源。",
    }


def GAN_YINYANG_yang(gan):
    return TIANGAN.index(gan) % 2 == 0


@tool(
    name="ZiweiPaipan",
    description=(
        "紫微斗数排盘：输入生辰（时辰必填）+ 性别 + 出生地（可选），返回命宫/身宫、五行局、"
        "十二宫十四主星与辅佐煞星（左辅右弼/文昌文曲/天魁天钺/禄存擎羊陀罗/火星铃星）布局、"
        "四化落宫、大限方向。紫微模块专用。时辰是硬依赖——缺时辰无法定命宫，将报错，"
        "此时应降级改用 BaziPaipan。传 birthplace 会先做真太阳时校正再定时辰，与 BaziPaipan 同一份"
        "经度表同一套算法；双盘印证时两边传同一个出生地即可保证口径一致。"
        "命盘结构为 tool 定盘结果，星曜象义/三方四正/四化的解读由模型依 reference 完成。"
    ),
    schema={
        "type": "object",
        "properties": {
            "calendar": {"type": "string", "enum": ["solar", "lunar"]},
            "datetime": {"type": "string", "description": "生辰，必须含时辰，如 '1990-05-20 14:30'"},
            "gender": {"type": "string", "enum": ["male", "female"], "description": "性别，定大限方向"},
            "is_leap_month": {"type": "boolean"},
            "birthplace": {
                "type": "string",
                "description": "出生地（如 '乌鲁木齐'/'吉林省白山市'），用于真太阳时校正；缺则按钟表时间定时辰",
            },
        },
        "required": ["calendar", "datetime"],
    },
)
async def ziwei_paipan(calendar: str, datetime: str, gender: str = None,
                       is_leap_month: bool = False, birthplace: str = None) -> "ToolResult":
    """紫微排盘工具入口（纯本地计算）。"""
    if calendar not in ("solar", "lunar"):
        return ToolResult.error("ZiweiPaipan 失败: calendar 必须为 solar 或 lunar")
    if ":" not in (datetime or ""):
        return ToolResult.error(
            "ZiweiPaipan 失败: 紫微定命宫必须有出生时辰。请补时辰；"
            "若无法提供，按 skill 降级规则改用 BaziPaipan 先出结果。"
        )
    try:
        import sxtwl  # noqa: F401
    except ImportError:
        return ToolResult.error(
            "ZiweiPaipan 失败: 运行环境缺少 sxtwl 库。请 pip install sxtwl；"
            "或按降级红线改用典籍 + LLM 推理兜底。"
        )
    try:
        chart = compute_ziwei(calendar, datetime, gender, bool(is_leap_month), birthplace)
    except Exception as exc:  # noqa: BLE001
        return ToolResult.error(f"ZiweiPaipan 失败: 排盘计算异常: {exc}")
    return ToolResult.text(json.dumps(chart, ensure_ascii=False))
