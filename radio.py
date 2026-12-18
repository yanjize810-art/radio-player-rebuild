# reconstructed approx: original module docstring was stripped by optimized bytecode
# (line 2 in the original source)
import random

import requests

UA = {"User-Agent": "WorldRadioApp/1.0"}
MIRRORS = ["de1.api.radio-browser.info", "de2.api.radio-browser.info", "fi1.api.radio-browser.info"]

CN_NAMES = {
    "CN": "中国", "TW": "台湾", "HK": "香港", "MO": "澳门", "US": "美国", "GB": "英国", "DE": "德国",
    "FR": "法国", "JP": "日本", "KR": "韩国", "TH": "泰国", "VN": "越南", "SG": "新加坡", "MY": "马来西亚",
    "ID": "印度尼西亚", "PH": "菲律宾", "IN": "印度", "RU": "俄罗斯", "IT": "意大利", "ES": "西班牙",
    "PT": "葡萄牙", "NL": "荷兰", "BE": "比利时", "CH": "瑞士", "AT": "奥地利", "PL": "波兰", "GR": "希腊",
    "TR": "土耳其", "UA": "乌克兰", "SE": "瑞典", "NO": "挪威", "FI": "芬兰", "DK": "丹麦", "IE": "爱尔兰",
    "CA": "加拿大", "MX": "墨西哥", "BR": "巴西", "AR": "阿根廷", "CL": "智利", "CO": "哥伦比亚",
    "PE": "秘鲁", "CU": "古巴", "AU": "澳大利亚", "NZ": "新西兰", "ZA": "南非", "EG": "埃及", "NG": "尼日利亚",
    "KE": "肯尼亚", "IL": "以色列", "SA": "沙特", "AE": "阿联酋", "IR": "伊朗", "PK": "巴基斯坦",
    "KH": "柬埔寨", "LA": "老挝", "MM": "缅甸", "MN": "蒙古", "KP": "朝鲜", "NP": "尼泊尔", "LK": "斯里兰卡",
    "SK": "斯洛伐克",
    "BO": "玻利维亚",
    "PY": "巴拉圭",
    "HN": "洪都拉斯",
    "SI": "斯洛文尼亚",
    "EE": "爱沙尼亚",
    "LB": "黎巴嫩",
    "LT": "立陶宛",
    "AL": "阿尔巴尼亚",
    "MD": "摩尔多瓦",
    "LV": "拉脱维亚",
    "BA": "波黑",
    "MK": "北马其顿",
    "ME": "黑山",
    "BY": "白俄罗斯",
    "GE": "格鲁吉亚",
    "AM": "亚美尼亚",
    "AZ": "阿塞拜疆",
    "KZ": "哈萨克斯坦",
    "UZ": "乌兹别克斯坦",
    "KG": "吉尔吉斯斯坦",
    "TJ": "塔吉克斯坦",
    "TM": "土库曼斯坦",
    "AF": "阿富汗",
    "IQ": "伊拉克",
    "SY": "叙利亚",
    "JO": "约旦",
    "KW": "科威特",
    "QA": "卡塔尔",
    "BH": "巴林",
    "OM": "阿曼",
    "YE": "也门",
    "CY": "塞浦路斯",
    "MT": "马耳他",
    "IS": "冰岛",
    "LU": "卢森堡",
    "LI": "列支敦士登",
    "MC": "摩纳哥",
    "AD": "安道尔",
    "SM": "圣马力诺",
    "VE": "委内瑞拉",
    "EC": "厄瓜多尔",
    "UY": "乌拉圭",
    "CR": "哥斯达黎加",
    "PA": "巴拿马",
    "GT": "危地马拉",
    "SV": "萨尔瓦多",
    "NI": "尼加拉瓜",
    "DO": "多米尼加",
    "PR": "波多黎各",
    "JM": "牙买加",
    "HT": "海地",
    "TT": "特立尼达和多巴哥",
    "BS": "巴哈马",
    "BB": "巴巴多斯",
    "MA": "摩洛哥",
    "DZ": "阿尔及利亚",
    "TN": "突尼斯",
    "LY": "利比亚",
    "SD": "苏丹",
    "ET": "埃塞俄比亚",
    "GH": "加纳",
    "CI": "科特迪瓦",
    "SN": "塞内加尔",
    "CM": "喀麦隆",
    "UG": "乌干达",
    "TZ": "坦桑尼亚",
    "RW": "卢旺达",
    "ZM": "赞比亚",
    "ZW": "津巴布韦",
    "MZ": "莫桑比克",
    "AO": "安哥拉",
    "NA": "纳米比亚",
    "BW": "博茨瓦纳",
    "MG": "马达加斯加",
    "MU": "毛里求斯",
    "CD": "刚果（金）",
    "CG": "刚果（布）",
    "ML": "马里",
    "BF": "布基纳法索",
    "NE": "尼日尔",
    "TD": "乍得",
    "BJ": "贝宁",
    "TG": "多哥",
    "GN": "几内亚",
    "SL": "塞拉利昂",
    "LR": "利比里亚",
    "BD": "孟加拉国",
    "BT": "不丹",
    "MV": "马尔代夫",
    "BN": "文莱",
    "TL": "东帝汶",
    "PG": "巴布亚新几内亚",
    "FJ": "斐济",
    "GU": "关岛",
    "RE": "留尼汪",
    "GP": "瓜德罗普",
    "MQ": "马提尼克",
    "GF": "法属圭亚那",
    "PF": "法属波利尼西亚",
    "NC": "新喀里多尼亚",
    "SR": "苏里南",
    "GY": "圭亚那",
    "BZ": "伯利兹",
    "XK": "科索沃",
    "FO": "法罗群岛",
    "GL": "格陵兰",
    "GI": "直布罗陀",
    "IM": "马恩岛",
    "JE": "泽西",
    "GG": "根西",
    "AW": "阿鲁巴",
    "CW": "库拉索",
    "KY": "开曼群岛",
    "BM": "百慕大",
    "VG": "英属维尔京群岛",
    "VI": "美属维尔京群岛",
    "PS": "巴勒斯坦",
    "SO": "索马里",
    "ER": "厄立特里亚",
    "DJ": "吉布提",
    "SC": "塞舌尔",
    "CV": "佛得角",
    "GM": "冈比亚",
    "GW": "几内亚比绍",
    "MR": "毛里塔尼亚",
    "MW": "马拉维",
    "LS": "莱索托",
    "SZ": "斯威士兰",
    "GA": "加蓬",
    "GQ": "赤道几内亚",
    "CF": "中非",
    "SS": "南苏丹",
    "BI": "布隆迪",
    "KM": "科摩罗",
    "WS": "萨摩亚",
    "TO": "汤加",
    "VU": "瓦努阿图",
    "SB": "所罗门群岛",
    "KI": "基里巴斯",
    "LC": "圣卢西亚",
    "GD": "格林纳达",
    "VC": "圣文森特",
    "AG": "安提瓜和巴布达",
    "KN": "圣基茨和尼维斯",
    "DM": "多米尼克",
    "AS": "美属萨摩亚",
    "MP": "北马里亚纳",
    "VA": "梵蒂冈",
    "UM": "美国本土外小岛屿", "BQ": "博奈尔", "AQ": "南极洲", "AI": "安圭拉",
    "RO": "罗马尼亚", "HU": "匈牙利", "CZ": "捷克", "RS": "塞尔维亚", "HR": "克罗地亚", "BG": "保加利亚",
}


class Api:
    def __init__(self, proxy=None):
        self.sess = requests.Session()
        self.sess.headers.update(UA)
        if proxy:
            self.sess.proxies = {"http": proxy, "https": proxy}
        self.hosts = MIRRORS[:]
        random.shuffle(self.hosts)

    def get(self, path, params=None, timeout=15):
        err = None
        for h in self.hosts:
            try:
                r = self.sess.get(f"https://{h}/json/{path}", params=params, timeout=timeout)
                r.raise_for_status()
                return r.json()
            except Exception as e:
                err = e
        raise err

    def search(self, name="", countrycode="", tag="", language="", limit=100, order="clickcount"):
        p = {"limit": limit, "order": order, "reverse": "true", "hidebroken": "true"}
        if name:
            p["name"] = name
        if countrycode:
            p["countrycode"] = countrycode
        if tag:
            p["tag"] = tag
        if language:
            p["language"] = language

        return [norm(s) for s in self.get("stations/search", p)
                if not s.get("hls") and ".m3u8" not in (s.get("url_resolved") or "").lower()]

    def countries(self):
        out = []
        for c in self.get("countries", {"order": "stationcount", "reverse": "true"}):
            code = c.get("iso_3166_1") or ""
            if not code or c.get("stationcount", 0) < 5:
                continue
            out.append((code, CN_NAMES.get(code, c.get("name", code)), c.get("stationcount", 0)))
        return out

    def click(self, uuid):
        try:
            self.get(f"url/{uuid}", timeout=5)
        except Exception:
            pass


def norm(s):
    return {
        "uuid": s.get("stationuuid", ""),
        "name": (s.get("name") or "").strip() or "(无名电台)",
        "url": s.get("url_resolved") or s.get("url") or "",
        "country": CN_NAMES.get(s.get("countrycode", ""), s.get("country", "")),
        "tags": ", ".join([t for t in (s.get("tags") or "").split(",") if t][:3]),
        "codec": "" if (s.get("codec") or "").upper() == "UNKNOWN" else (s.get("codec") or ""),
        "bitrate": int(s.get("bitrate") or 0),
        "votes": int(s.get("votes") or 0),
        "clicks": int(s.get("clickcount") or 0),
        "lang": (s.get("language") or "").split(",")[0],
        "favicon": s.get("favicon") or "",
    }
