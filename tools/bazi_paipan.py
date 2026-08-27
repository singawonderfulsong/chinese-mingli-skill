"""八字排盘工具（BaziPaipan）。

框架原生 @tool：本地 Python 纯计算（sxtwl + lunar_python），无网络往返。
输入生辰，返回四柱/藏干/十神/纳音/空亡/五行加权/身强弱候选/用神候选/神煞/大运/流年。

用法（两种，工具文件本身无需改动）：
- **有 shell 时**：`python3 tools/cli.py bazi --calendar solar --datetime "1992-03-18 09:20" --gender male --birthplace 北京`
  （本文件模块顶层就有 `@tool` 装饰器，不能直接 `python3 bazi_paipan.py` 运行；`cli.py` 会 shim 掉框架符号）
- **框架原生**：本文件放入框架中已有 tool 的目录（`@tool` / `ToolResult` 已 import 好的地方）；
  若框架未在同目录注入，请在文件顶部补上框架对应的 import：
      from <框架路径> import tool, ToolResult

依赖：sxtwl（纯 Python 库，本地计算，无需联网）。
    pip install sxtwl

设计要点（见 tools/README.md）：
- strength / yongshen 均为「候选」，边界命例（is_borderline=True）交还 LLM 依全局定性微调。
- 缺时辰 → 不排时柱（hour=None）；缺性别 → 不排大运（dayun=[]）；缺出生地 → 无真太阳时校正。
- 数据来源：shenwang-panding.md（身强弱打分）、qiongtong-tiaohou.md（调候用神）、
  classical-texts.md（神煞口诀）。这些 reference 是本工具的实现依据，也是工具不可用时的 LLM 降级兜底。
"""

import json

# ---- 基础常量 ----------------------------------------------------------------

TIANGAN = "甲乙丙丁戊己庚辛壬癸"
DIZHI = "子丑寅卯辰巳午未申酉戌亥"

# 天干五行
GAN_WUXING = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
    "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水",
}
# 天干阴阳（True=阳）
GAN_YINYANG = {
    "甲": True, "乙": False, "丙": True, "丁": False, "戊": True,
    "己": False, "庚": True, "辛": False, "壬": True, "癸": False,
}
# 地支五行
ZHI_WUXING = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
    "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水",
}

# 地支藏干与力量占比（本气—中气—余气），出处 shenwang-panding.md 第二节
ZHI_CANGGAN = {
    "子": [("癸", 100)],
    "丑": [("己", 60), ("癸", 30), ("辛", 10)],
    "寅": [("甲", 60), ("丙", 30), ("戊", 10)],
    "卯": [("乙", 100)],
    "辰": [("戊", 60), ("乙", 30), ("癸", 10)],
    "巳": [("丙", 60), ("庚", 30), ("戊", 10)],
    "午": [("丁", 70), ("己", 30)],
    "未": [("己", 60), ("丁", 30), ("乙", 10)],
    "申": [("庚", 60), ("壬", 30), ("戊", 10)],
    "酉": [("辛", 100)],
    "戌": [("戊", 60), ("辛", 30), ("丁", 10)],
    "亥": [("壬", 70), ("甲", 30)],
}

# 五行生克
WUXING_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
WUXING_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}

# 六十甲子纳音
NAYIN = {
    "甲子": "海中金", "乙丑": "海中金", "丙寅": "炉中火", "丁卯": "炉中火",
    "戊辰": "大林木", "己巳": "大林木", "庚午": "路旁土", "辛未": "路旁土",
    "壬申": "剑锋金", "癸酉": "剑锋金", "甲戌": "山头火", "乙亥": "山头火",
    "丙子": "涧下水", "丁丑": "涧下水", "戊寅": "城头土", "己卯": "城头土",
    "庚辰": "白蜡金", "辛巳": "白蜡金", "壬午": "杨柳木", "癸未": "杨柳木",
    "甲申": "泉中水", "乙酉": "泉中水", "丙戌": "屋上土", "丁亥": "屋上土",
    "戊子": "霹雳火", "己丑": "霹雳火", "庚寅": "松柏木", "辛卯": "松柏木",
    "壬辰": "长流水", "癸巳": "长流水", "甲午": "沙中金", "乙未": "沙中金",
    "丙申": "山下火", "丁酉": "山下火", "戊戌": "平地木", "己亥": "平地木",
    "庚子": "壁上土", "辛丑": "壁上土", "壬寅": "金箔金", "癸卯": "金箔金",
    "甲辰": "覆灯火", "乙巳": "覆灯火", "丙午": "天河水", "丁未": "天河水",
    "戊申": "大驿土", "己酉": "大驿土", "庚戌": "钗钏金", "辛亥": "钗钏金",
    "壬子": "桑柘木", "癸丑": "桑柘木", "甲寅": "大溪水", "乙卯": "大溪水",
    "丙辰": "沙中土", "丁巳": "沙中土", "戊午": "天上火", "己未": "天上火",
    "庚申": "石榴木", "辛酉": "石榴木", "壬戌": "大海水", "癸亥": "大海水",
}

# 真太阳时校正：城市经度表与校正函数都在同目录的 solar_time.py，与 ziwei_paipan.py 共用，
# 保证两盘经度口径同源（口径不一致会让双盘印证整盘错位，见 references/cross-validation.md 第七部分）。


def _load_solar_time():
    """按路径加载同目录的 solar_time.py。

    不用 `import solar_time`：本文件在框架里可能以任意 __name__ 载入、cli.py 又是 exec 加载，
    tools/ 不一定在 sys.path 上，按文件路径加载最稳。
    """
    import importlib.util
    import os

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "solar_time.py")
    spec = importlib.util.spec_from_file_location("_mingli_solar_time", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_SOLAR = _load_solar_time()
CITY_LONGITUDE = _SOLAR.CITY_LONGITUDE   # 保留原名，供外部引用

# ---- 十神 --------------------------------------------------------------------


def _shishen(day_gan, other_gan):
    """以日主为中心，求 other_gan 的十神。"""
    if other_gan not in GAN_WUXING:
        return ""
    dw, ow = GAN_WUXING[day_gan], GAN_WUXING[other_gan]
    same_yy = GAN_YINYANG[day_gan] == GAN_YINYANG[other_gan]
    if dw == ow:
        return "比肩" if same_yy else "劫财"
    if WUXING_SHENG[dw] == ow:            # 日主生它 → 食伤
        return "食神" if same_yy else "伤官"
    if WUXING_KE[dw] == ow:               # 日主克它 → 财
        return "偏财" if same_yy else "正财"
    if WUXING_KE[ow] == dw:               # 它克日主 → 官杀
        return "七杀" if same_yy else "正官"
    if WUXING_SHENG[ow] == dw:            # 它生日主 → 印
        return "偏印" if same_yy else "正印"
    return ""


def _nayin(ganzhi):
    return NAYIN.get(ganzhi, "")


def _kongwang(day_gz, target_zhi):
    """由日柱定旬空，判断 target_zhi 是否空亡。"""
    gan_idx = TIANGAN.index(day_gz[0])
    zhi_idx = DIZHI.index(day_gz[1])
    # 旬首：天干回退到甲的步数，同步回退地支，空亡为其后两支
    xun_start_zhi = (zhi_idx - gan_idx) % 12
    kong1 = DIZHI[(xun_start_zhi + 10) % 12]
    kong2 = DIZHI[(xun_start_zhi + 11) % 12]
    return target_zhi in (kong1, kong2)


# ---- 神煞（出处 classical-texts.md 口诀）--------------------------------------

TIANYI = {  # 天乙贵人：日干/年干 → 贵人地支
    "甲": "丑未", "戊": "丑未", "庚": "丑未", "乙": "子申", "己": "子申",
    "丙": "亥酉", "丁": "亥酉", "壬": "卯巳", "癸": "卯巳", "辛": "午寅",
}
YIMA = {"申子辰": "寅", "寅午戌": "申", "巳酉丑": "亥", "亥卯未": "巳"}      # 驿马（年支/日支三合局）
TAOHUA = {"申子辰": "酉", "寅午戌": "卯", "巳酉丑": "午", "亥卯未": "子"}    # 桃花（咸池）
HUAGAI = {"申子辰": "辰", "寅午戌": "戌", "巳酉丑": "丑", "亥卯未": "未"}    # 华盖


def _sanhe_group(zhi):
    for group in ("申子辰", "寅午戌", "巳酉丑", "亥卯未"):
        if zhi in group:
            return group
    return None


def _compute_shensha(day_gan, year_zhi, day_zhi, all_zhi):
    """命中神煞列表（性格色彩用，不作凶断）。驿马/桃花/华盖从年支与日支两组三合局分别查。"""
    found = set()
    tianyi_zhi = TIANYI.get(day_gan, "")
    if any(z in tianyi_zhi for z in all_zhi):
        found.add("天乙贵人")
    for base in {_sanhe_group(year_zhi), _sanhe_group(day_zhi)}:
        if not base:
            continue
        if YIMA[base] in all_zhi:
            found.add("驿马")
        if TAOHUA[base] in all_zhi:
            found.add("桃花")
        if HUAGAI[base] in all_zhi:
            found.add("华盖")
    return sorted(found)


# <!-- PLACEHOLDER_STRENGTH -->

# ---- 五行加权统计 & 身强弱打分（出处 shenwang-panding.md）--------------------


def _wuxing_count(pillars):
    """含藏干加权的五行分布。天干各计 100，地支按藏干占比折算。"""
    count = {"金": 0.0, "木": 0.0, "水": 0.0, "火": 0.0, "土": 0.0}
    for p in pillars:
        if p is None:
            continue
        count[GAN_WUXING[p["gan"]]] += 100
        for gan, ratio in ZHI_CANGGAN[p["zhi"]]:
            count[GAN_WUXING[gan]] += ratio
    return {k: round(v) for k, v in count.items()}


def _score_strength(day_gan, pillars, month_zhi):
    """身强弱量化打分：同类（印+比劫）力量占比。月令加权 ×3。

    返回候选，非定论；边界（接近中和/疑似从格）标 is_borderline 交 LLM 微调。
    """
    dw = GAN_WUXING[day_gan]
    sheng_me = None  # 生我者五行（印）
    for w, target in WUXING_SHENG.items():
        if target == dw:
            sheng_me = w
            break
    same_kinds = {dw, sheng_me}  # 同类：比劫（同我）+ 印（生我）

    self_power = 0.0
    total_power = 0.0
    for p in pillars:
        if p is None:
            continue
        # 天干
        gw = GAN_WUXING[p["gan"]]
        w_tiangan = 100
        total_power += w_tiangan
        if gw in same_kinds:
            self_power += w_tiangan
        # 地支藏干（月令 ×3 加权）
        weight = 3 if p["zhi"] == month_zhi else 1
        for gan, ratio in ZHI_CANGGAN[p["zhi"]]:
            gw2 = GAN_WUXING[gan]
            val = ratio * weight
            total_power += val
            if gw2 in same_kinds:
                self_power += val

    score_self = round(self_power / total_power, 3) if total_power else 0.0

    # 得令：月令为比劫或印
    deling = ZHI_WUXING[month_zhi] in same_kinds

    if score_self >= 0.55:
        verdict = "身强"
    elif score_self <= 0.45:
        verdict = "身弱"
    else:
        verdict = "中和"

    # 边界：接近中和边界，或极弱/极旺疑似从格/专旺，交 LLM 复核
    is_borderline = (0.42 <= score_self <= 0.58) or score_self <= 0.15 or score_self >= 0.85

    special = None
    if score_self <= 0.12:
        special = "疑似从弱格（从财/从杀/从儿，待 LLM 依无根与否定夺）"
    elif score_self >= 0.88:
        special = "疑似从强/专旺格（待 LLM 依有无克泄定夺）"

    return {
        "deling": deling,
        "score_self": score_self,
        "verdict_candidate": verdict,
        "is_borderline": is_borderline,
        "special_pattern_candidate": special,
    }


def _yongshen_candidates(day_gan, month_zhi, strength):
    """用神候选：扶抑（据身强弱）+ 调候（据日主与月令季节）。

    仅给候选与提示，最终喜用忌由 LLM 依全局定夺（见 qiongtong-tiaohou.md）。
    """
    dw = GAN_WUXING[day_gan]
    sheng_me = next(w for w, t in WUXING_SHENG.items() if t == dw)   # 印
    ke_me = next(w for w, t in WUXING_KE.items() if t == dw)         # 官杀
    me_sheng = WUXING_SHENG[dw]                                      # 食伤
    me_ke = WUXING_KE[dw]                                            # 财

    verdict = strength["verdict_candidate"]
    if verdict == "身强":
        fuyi = [ke_me, me_ke, me_sheng]   # 身强喜克泄耗
    elif verdict == "身弱":
        fuyi = [sheng_me, dw]             # 身弱喜生扶（印、比劫）
    else:
        fuyi = [me_sheng, me_ke]          # 中和喜流通

    # 调候：极简季节寒暖（详表在 qiongtong-tiaohou.md，tool 只给粗候选，精调交 LLM）
    month_wx = ZHI_WUXING[month_zhi]
    tiaohou = []
    if month_zhi in ("巳", "午", "未"):       # 夏，火旺，喜水调候
        tiaohou = ["水"]
    elif month_zhi in ("亥", "子", "丑"):     # 冬，水旺，喜火调候
        tiaohou = ["火"]
    elif month_zhi in ("寅", "卯", "辰"):     # 春，木旺
        tiaohou = ["火", "金"]
    elif month_zhi in ("申", "酉", "戌"):     # 秋，金旺
        tiaohou = ["火", "水"]

    return {
        "fuyi": fuyi,
        "tiaohou": tiaohou,
        "note": (
            "扶抑用神据身强弱候选给出，调候用神据月令季节粗定；"
            "二者或有张力，请 LLM 参 qiongtong-tiaohou.md 依全局定夺喜用忌神。"
            f"（月令五行：{month_wx}）"
        ),
    }


# <!-- PLACEHOLDER_MAIN -->

# ---- 核心排盘（sxtwl 换算 + 上述规则）----------------------------------------


def _parse_datetime(s):
    """解析 '1990-05-20 14:30' / '1990-05-20'，返回 (y,m,d,hour,minute,has_hour)。"""
    s = (s or "").strip().replace("/", "-").replace("T", " ")
    date_part, _, time_part = s.partition(" ")
    y, m, d = (int(x) for x in date_part.split("-"))
    if time_part.strip():
        hm = time_part.strip().split(":")
        hour = int(hm[0])
        minute = int(hm[1]) if len(hm) > 1 else 0
        return y, m, d, hour, minute, True
    return y, m, d, 0, 0, False


def _true_solar_correction(hour, minute, birthplace):
    """真太阳时校正，实现在 solar_time.py（与紫微盘共用同一份经度表与算法）。

    返回 (校正后小时, 校正后分钟, 说明) 或 None（无出生地/查不到经度）。
    """
    return _SOLAR.true_solar_correction(hour, minute, birthplace)


def _zhi_of_hour(hour):
    """时辰地支：23-1 子，1-3 丑 …（两小时一支，23 点起子）。"""
    return DIZHI[((hour + 1) // 2) % 12]


def compute_bazi(calendar, dt_str, gender=None, birthplace=None, is_leap_month=False):
    """纯本地计算八字全盘。依赖 sxtwl。"""
    import sxtwl

    y, mth, d, hour, minute, has_hour = _parse_datetime(dt_str)

    # 农历 → 阳历（sxtwl 以阳历为基准）
    if calendar == "lunar":
        lunar_day = sxtwl.fromLunar(y, mth, d, is_leap_month)
        y, mth, d = lunar_day.getSolarYear(), lunar_day.getSolarMonth(), lunar_day.getSolarDay()

    in_y, in_mth, in_d = y, mth, d   # 入参阳历日期，用于回显（校正可能跨日，排盘与回显要分开）

    # 真太阳时校正（影响时柱；偏西城市在午夜前后会跨日，日柱也要跟着退/进一天）
    tst_note = None
    corr_hour, corr_min = hour, minute
    if has_hour:
        y, mth, d, corr_hour, corr_min, tst_note = _SOLAR.correct_datetime(
            y, mth, d, hour, minute, birthplace
        )
    crossed_day = (y, mth, d) != (in_y, in_mth, in_d)

    day = sxtwl.fromSolar(y, mth, d)

    # 年月日柱：sxtwl 以节气立年/立月，自动处理立春与节气换月
    yTG, yDZ = day.getYearGZ().tg, day.getYearGZ().dz
    mTG, mDZ = day.getMonthGZ().tg, day.getMonthGZ().dz
    dTG, dDZ = day.getDayGZ().tg, day.getDayGZ().dz

    year_gz = TIANGAN[yTG] + DIZHI[yDZ]
    month_gz = TIANGAN[mTG] + DIZHI[mDZ]
    day_gz = TIANGAN[dTG] + DIZHI[dDZ]
    day_gan = TIANGAN[dTG]

    # 时柱（需时辰）：五鼠遁定时干
    hour_gz = None
    if has_hour:
        hz = _zhi_of_hour(corr_hour)
        hz_idx = DIZHI.index(hz)
        # 五鼠遁：日干起子时天干 = (日干*2) % 10 起
        hour_gan_idx = (dTG * 2 + hz_idx) % 10
        hour_gz = TIANGAN[hour_gan_idx] + hz

    def _pillar(gz):
        gan, zhi = gz[0], gz[1]
        return {
            "gan": gan,
            "zhi": zhi,
            "canggan": [g for g, _ in ZHI_CANGGAN[zhi]],
            "shishen_gan": _shishen(day_gan, gan),
            "shishen_canggan": {g: _shishen(day_gan, g) for g, _ in ZHI_CANGGAN[zhi]},
            "nayin": _nayin(gz),
            "kongwang": _kongwang(day_gz, zhi),
        }

    pillars_map = {
        "year": _pillar(year_gz),
        "month": _pillar(month_gz),
        "day": _pillar(day_gz),
        "hour": _pillar(hour_gz) if hour_gz else None,
    }
    pillars_map["day"]["shishen_gan"] = "日主"

    pillars_list = [pillars_map["year"], pillars_map["month"], pillars_map["day"]]
    if pillars_map["hour"]:
        pillars_list.append(pillars_map["hour"])

    all_zhi = [p["zhi"] for p in pillars_list]
    strength = _score_strength(day_gan, pillars_list, month_gz[1])
    yongshen = _yongshen_candidates(day_gan, month_gz[1], strength)

    result = {
        "solar": f"{in_y:04d}-{in_mth:02d}-{in_d:02d}"
                 + (f" {hour:02d}:{minute:02d}" if has_hour else ""),
        "true_solar_time": (
            f"{corr_hour:02d}:{corr_min:02d}（{tst_note}）"
            + (f"，已跨日按阳历 {y:04d}-{mth:02d}-{d:02d} 起盘" if crossed_day else "")
            if tst_note else None
        ),
        "pillars": pillars_map,
        "day_master": day_gan,
        "day_master_wuxing": GAN_WUXING[day_gan],
        "wuxing_count": _wuxing_count(pillars_list),
        "strength": strength,
        "yongshen_candidates": yongshen,
        "shensha": _compute_shensha(day_gan, year_gz[1], day_gz[1], all_zhi),
        "dayun": _compute_dayun(day, gender, yTG, mTG, mDZ, y),
        "liunian": _compute_liunian(y),
        "has_hour": has_hour,
        "gender": gender,
    }
    return result


def _dayun_start_age(day, forward):
    """精确起运岁数：数生日到起运节气的天数，3 天折 1 岁（余数换算为月/日）。

    顺行数到下一个「节」（立春/惊蛰…，节气索引为奇数），逆行数到上一个「节」。
    返回 (age_years, age_months, age_days_float)。
    """
    step_days = 0
    cur = day
    for _ in range(90):                     # 两节最多约 31 天，90 步足够
        cur = cur.after(1) if forward else cur.before(1)
        step_days += 1
        if cur.hasJieQi() and cur.getJieQi() % 2 == 1:
            break
    # 3 天 = 1 岁；1 天 = 4 个月；1 时辰(=1/12 天差)从略，日级精度已足
    total_years = step_days / 3.0
    years = int(total_years)
    months = int(round((total_years - years) * 12))
    if months >= 12:
        years += 1
        months -= 12
    return years, months, round(step_days / 3.0, 2)


def _compute_dayun(day, gender, year_tg, month_tg, month_dz, birth_year, count=8):
    """大运：阳男阴女顺排、阴男阳女逆排，从月柱起。缺性别返回 []。

    起运岁数按节气精确计算（生日到起运节气天数 /3）。
    """
    if gender not in ("male", "female"):
        return []
    year_gan_yang = GAN_YINYANG[TIANGAN[year_tg]]
    forward = (year_gan_yang and gender == "male") or (not year_gan_yang and gender == "female")

    start_years, start_months, start_decimal = _dayun_start_age(day, forward)

    dayun = []
    gi, zi = month_tg, month_dz
    for step in range(1, count + 1):
        if forward:
            gi, zi = (gi + 1) % 10, (zi + 1) % 12
        else:
            gi, zi = (gi - 1) % 10, (zi - 1) % 12
        age_start = start_years + (step - 1) * 10
        dayun.append({
            "age_start": age_start,
            "year_start": birth_year + age_start,
            "ganzhi": TIANGAN[gi] + DIZHI[zi],
        })
    return {
        "qiyun": {
            "years": start_years,
            "months": start_months,
            "decimal_age": start_decimal,
            "direction": "顺行" if forward else "逆行",
            "desc": f"约 {start_years} 岁 {start_months} 个月起运（{'顺' if forward else '逆'}行）",
        },
        "steps": dayun,
    }


def _compute_liunian(birth_year, years=6):
    """当前及未来数年流年干支。以 1984 甲子为基准。"""
    import datetime
    this_year = datetime.date.today().year
    out = []
    for yr in range(this_year, this_year + years):
        offset = (yr - 1984) % 60
        out.append({"year": yr, "ganzhi": TIANGAN[offset % 10] + DIZHI[offset % 12]})
    return out


# <!-- PLACEHOLDER_TOOL -->

# ---- 框架工具注册 ------------------------------------------------------------


@tool(
    name="BaziPaipan",
    description=(
        "八字排盘：输入生辰（阳历或农历+年月日[时分]、性别、出生地），本地精确排出四柱"
        "（年月日时柱的天干地支/藏干/十神/纳音/空亡）、日主、含藏干加权的五行分布、"
        "身强弱候选（含 is_borderline 边界标记）、用神候选（扶抑+调候）、神煞、大运、流年，"
        "返回 JSON。八字/五行/合婚/关系/起名/风水/相术/择日/生肖等模块凡有生辰即可调用；"
        "缺时辰则不排时柱(hour=null)，缺性别则不排大运(dayun=[])，缺出生地则无真太阳时校正，"
        "均不阻塞。strength 与 yongshen_candidates 为候选，边界命例(is_borderline=true)"
        "须由模型依全局做最终定性微调，不要直接当定论；非边界可直接采用。"
    ),
    schema={
        "type": "object",
        "properties": {
            "calendar": {"type": "string", "enum": ["solar", "lunar"], "description": "历法：阳历 solar 或农历 lunar"},
            "datetime": {"type": "string", "description": "生辰，如 '1990-05-20 14:30'；无时辰可只给 '1990-05-20'"},
            "gender": {"type": "string", "enum": ["male", "female"], "description": "性别，缺则不排大运"},
            "birthplace": {"type": "string", "description": "出生地（城市），用于真太阳时校正，可选"},
            "is_leap_month": {"type": "boolean", "description": "农历闰月标记，仅 calendar=lunar 时有意义"},
        },
        "required": ["calendar", "datetime"],
    },
)
async def bazi_paipan(calendar: str, datetime: str, gender: str = None,
                      birthplace: str = None, is_leap_month: bool = False) -> "ToolResult":
    """八字排盘工具入口（纯本地计算，无网络）。"""
    if calendar not in ("solar", "lunar"):
        return ToolResult.error("BaziPaipan 失败: calendar 必须为 solar 或 lunar")
    if not (datetime or "").strip():
        return ToolResult.error("BaziPaipan 失败: datetime 不能为空")
    try:
        _parse_datetime(datetime)
    except (ValueError, IndexError):
        return ToolResult.error("BaziPaipan 失败: datetime 格式应为 'YYYY-MM-DD' 或 'YYYY-MM-DD HH:MM'")

    try:
        import sxtwl  # noqa: F401
    except ImportError:
        return ToolResult.error(
            "BaziPaipan 失败: 运行环境缺少 sxtwl 库。请 pip install sxtwl；"
            "或按 skill 降级红线，改用 references 典籍表格 + LLM 推理兜底排盘。"
        )

    try:
        chart = compute_bazi(calendar, datetime, gender, birthplace, bool(is_leap_month))
    except Exception as exc:  # noqa: BLE001
        return ToolResult.error(f"BaziPaipan 失败: 排盘计算异常: {exc}")

    return ToolResult.text(json.dumps(chart, ensure_ascii=False))




