# 地方台：按省/市收听中国地方电台。
# 数据来自 radio-browser.info 公开 API（运行时按地区拉取），
# 内置一份各省代表台作为离线/拉取失败时的兜底列表。
import radio

# (中文名, radio-browser 的 state 字段)
PROVINCES = [
    ('北京', 'Beijing Shi'), ('上海', 'Shanghai Shi'),
    ('天津', 'Tianjin Shi'), ('重庆', 'Chongqing Shi'),
    ('河北', 'Hebei Sheng'), ('山西', 'Shanxi Sheng'),
    ('辽宁', 'Liaoning Sheng'), ('吉林', 'Jilin Sheng'),
    ('黑龙江', 'Heilongjiang Sheng'), ('江苏', 'Jiangsu Sheng'),
    ('浙江', 'Zhejiang Sheng'), ('安徽', 'Anhui Sheng'),
    ('福建', 'Fujian Sheng'), ('江西', 'Jiangxi Sheng'),
    ('山东', 'Shandong Sheng'), ('河南', 'Henan Sheng'),
    ('湖北', 'Hubei Sheng'), ('湖南', 'Hunan Sheng'),
    ('广东', 'Guangdong Sheng'), ('海南', 'Hainan Sheng'),
    ('四川', 'Sichuan Sheng'), ('贵州', 'Guizhou Sheng'),
    ('云南', 'Yunnan Sheng'), ('陕西', 'Shaanxi Sheng'),
    ('甘肃', 'Gansu Sheng'), ('青海', 'Qinghai Sheng'),
    ('内蒙古', 'Nei Mongol Zizhiqu'), ('广西', 'Guangxi Zhuangzu Zizhiqu'),
    ('西藏', 'Xizang Zizhiqu'), ('宁夏', 'Ningxia Huizu Zizhiqu'),
    ('新疆', 'Xinjiang Uygur Zizhiqu'), ('香港', 'Hong Kong SAR'),
    ('澳门', 'Macao SAR'), ('台湾', 'Taiwan'),
]

STATE_TO_CN = {state: cn for cn, state in PROVINCES}
CN_TO_STATE = {cn: state for cn, state in PROVINCES}


def _station(uuid, name, url, region):
    return {
        'uuid': uuid, 'name': name, 'url': url, 'country': '中国',
        'tags': region, 'codec': 'MP3', 'bitrate': 64, 'votes': 0,
        'clicks': 0, 'lang': 'chinese', 'favicon': '', 'region': region,
        'alt_urls': [],
    }


# 内置兜底：各省代表台（公开直播流，取自 radio-browser 收录）
BUILTIN = [
    _station('6d83cb72-52aa-4b26-83ee-010d44e8ad2d', '北京交通广播',
             'https://lhttp.qingting.fm/live/336/64k.mp3', '北京'),
    _station('44cea5a0-7466-11e9-af37-52543be04c81', '上海第一财经',
             'http://lhttp.qingting.fm/live/276/64k.mp3', '上海'),
    _station('a98b7b71-738f-4ca9-bb88-2b16d07aff43', '重庆都市广播',
             'https://lhttp.qtfm.cn/live/1502/64k.mp3', '重庆'),
    _station('6a33a3ec-9ec1-49d7-a0b4-0c539ca83b5d', '衡水交通评书广播',
             'https://lhttp.qtfm.cn/live/5021940/64k.mp3', '河北'),
    _station('9bb3c006-3495-4f59-b3bd-eed3a549b1cf', '哈尔滨古典音乐广播',
             'http://lhttp.qingting.fm/live/5022338/64k.mp3', '黑龙江'),
    _station('d3eda505-e9d9-4c43-bb42-dae83d9566f6', '江苏经典流行音乐广播',
             'https://lhttp.qtfm.cn/live/4938/64k.mp3', '江苏'),
    _station('d30bc02b-e386-4911-9694-6d276b9c8101', '杭州西湖之声',
             'https://lhttp.qtfm.cn/live/1163/64k.mp3', '浙江'),
    _station('288d0219-4d05-4f5d-8b1d-671bb6c51733', '安徽小说评书广播',
             'https://lhttp.qtfm.cn/live/1951/64k.mp3', '安徽'),
    _station('085cddfc-c9ad-4cdf-a391-caf42948dca3', '厦门综合广播',
             'http://lhttp.qingting.fm/live/1737/64k.mp3', '福建'),
    _station('44fbcc1f-c631-4607-ba0e-0cd178d36de0', '江西故事广播',
             'https://lhttp.qtfm.cn/live/20500092/64k.mp3', '江西'),
    _station('53ec59f3-9b3f-41b3-b5d3-89fecf58ec78', '济南故事广播',
             'https://lhttp.qtfm.cn/live/1672/64k.mp3', '山东'),
    _station('5e982fb7-97d0-11e9-a605-52543be04c81', '郑州新闻广播',
             'http://lhttp.qingting.fm/live/1220/64k.mp3', '河南'),
    _station('24648e9f-6cde-4f91-9a9b-e605d275d975', '湖北之声',
             'https://lhttp.qingting.fm/live/1303/64k.mp3', '湖北'),
    _station('24711f7f-8ff5-4141-8e0f-ab17f3da1b89', '怀集音乐之声',
             'https://lhttp.qingting.fm/live/4804/64k.mp3', '广东'),
    _station('687338c5-1d9f-4965-a4a0-8ced888bf532', '三亚天涯之声',
             'http://lhttp.qingting.fm/live/20450/64k.mp3', '海南'),
    _station('2dd8574f-d5bf-4015-94a6-5ac32c61bff3', '四川音乐广播',
             'https://lhttp.qtfm.cn/live/1110/64k.mp3', '四川'),
    _station('db59b146-457d-4436-a77e-46c15d33daf8', '贵州音乐广播',
             'https://lhttp.qtfm.cn/live/20067/64k.mp3', '贵州'),
    _station('136b1049-e6bf-413f-8c89-786a3c057b80', '云南新闻广播',
             'https://lhttp.qtfm.cn/live/1926/64k.mp3', '云南'),
    _station('60c8cc81-b926-4c06-8f29-56a86aa0ff91', '陕西新闻广播',
             'https://lhttp.qtfm.cn/live/1600/64k.mp3', '陕西'),
    _station('b89a7148-cd48-40f8-a5ad-3681b82df783', '甘肃农村广播',
             'https://lhttp-hw.qtfm.cn/live/3941/64k.mp3', '甘肃'),
    _station('936f9bcf-de6d-456d-92ce-01f936e29009', '青海经济生活广播',
             'http://lhttp.qtfm.cn/live/5008/64k.mp3', '青海'),
    _station('94de57d1-542a-46b8-8e18-d97517d93f99', '广西清晨音乐台',
             'https://lhttp.qingting.fm/live/4915/64k.mp3', '广西'),
    _station('55eadfe3-1c31-4f8d-992a-58085f97acef', '宁夏音乐广播',
             'https://lhttp.qtfm.cn/live/15318294/64k.mp3', '宁夏'),
    _station('2a4cd0b1-ab65-4dae-925f-a1141f1b8036', '新疆交通广播',
             'https://lhttp.qtfm.cn/live/1910/64k.mp3', '新疆'),
    _station('9f746b61-16e5-4d0b-b9b9-5ff985ff85b1', 'AsiaFM亚洲经典台',
             'https://lhttp.qingting.fm/live/5021912/64k.mp3', '香港'),
    _station('story-ajmide', '故事广播-阿基米德故事会',
             'https://lhttp.qtfm.cn/live/20500182/64k.mp3', '故事'),
    _station('story-hefei', '合肥故事广播',
             'https://lhttp.qtfm.cn/live/1961/64k.mp3', '故事'),
    _station('story-horror', '恐怖在線（周一至周五23:11）',
             'https://acast01.kolorboxlab.com/radio/8010/radio.mp3', '故事'),
]


def check_stream(url, timeout=6):
    """播放前流地址可用性检测：能连上并读到音频数据才算可用。"""
    try:
        import requests
        with requests.get(url, stream=True, timeout=(4, timeout),
                          headers={'User-Agent': 'Mozilla/5.0 WorldRadio'}) as r:
            if r.status_code >= 400:
                return False
            ctype = (r.headers.get('Content-Type') or '').lower()
            if 'text/html' in ctype:
                return False
            for chunk in r.iter_content(4096):
                if chunk:
                    return True
            return False
    except Exception:
        return False


def pick_working_url(station, timeout=6):
    """依次检测主地址与备用地址，返回第一个可用的；全失效返回主地址
    （交给播放器自身的断线重连再试）。"""
    urls = [station.get('url', '')] + list(station.get('alt_urls') or [])
    # 蜻蜓FM 两个域名互为备用（不同网络下可达性不同）
    extra = []
    for u in urls:
        if 'lhttp.qingting.fm' in u:
            extra.append(u.replace('lhttp.qingting.fm', 'lhttp.qtfm.cn'))
        elif 'lhttp.qtfm.cn' in u:
            extra.append(u.replace('lhttp.qtfm.cn', 'lhttp.qingting.fm'))
    urls += [u for u in extra if u not in urls]
    for u in urls[:6]:
        if u and check_stream(u, timeout=timeout):
            return u
    return station.get('url', '')


# 国外主要国家（中文名, ISO 国家代码），地方台按国家浏览
COUNTRIES = [
    ('中国', 'CN'), ('美国', 'US'), ('英国', 'GB'), ('日本', 'JP'),
    ('韩国', 'KR'), ('德国', 'DE'), ('法国', 'FR'), ('俄罗斯', 'RU'),
    ('澳大利亚', 'AU'), ('加拿大', 'CA'), ('意大利', 'IT'), ('西班牙', 'ES'),
    ('荷兰', 'NL'), ('瑞士', 'CH'), ('奥地利', 'AT'), ('波兰', 'PL'),
    ('乌克兰', 'UA'), ('土耳其', 'TR'), ('印度', 'IN'), ('泰国', 'TH'),
    ('越南', 'VN'), ('马来西亚', 'MY'), ('新加坡', 'SG'), ('印度尼西亚', 'ID'),
    ('菲律宾', 'PH'), ('巴西', 'BR'), ('墨西哥', 'MX'), ('阿根廷', 'AR'),
    ('南非', 'ZA'), ('埃及', 'EG'), ('新西兰', 'NZ'), ('爱尔兰', 'IE'),
    ('瑞典', 'SE'), ('挪威', 'NO'), ('丹麦', 'DK'), ('芬兰', 'FI'),
    ('葡萄牙', 'PT'), ('希腊', 'GR'), ('捷克', 'CZ'), ('匈牙利', 'HU'),
]
COUNTRY_CN = {code: cn for cn, code in COUNTRIES}
CN_TO_CODE = {cn: code for cn, code in COUNTRIES}


def _fetch_params(api, params, region_default):
    try:
        raw = api.get('stations/search', params)
    except Exception:
        raw = []
    out = []
    seen = set()
    by_name = {}
    for s in raw:
        url = (s.get('url_resolved') or '').lower()
        if s.get('hls') or '.m3u8' in url:
            continue
        st = radio.norm(s)
        if not st['url'] or st['uuid'] in seen:
            continue
        seen.add(st['uuid'])
        # 同名台的其它收录地址作为备用流，播放前检测失效时自动切换
        prev = by_name.get(st['name'])
        if prev is not None:
            if st['url'] != prev['url'] and st['url'] not in prev['alt_urls']:
                prev['alt_urls'].append(st['url'])
            continue
        st['alt_urls'] = []
        by_name[st['name']] = st
        st['region'] = (STATE_TO_CN.get(s.get('state') or '')
                        or s.get('state') or region_default)
        if st['region'] not in st['tags']:
            st['tags'] = (st['region'] + ' ' + st['tags']).strip()
        out.append(st)
    return out


def fetch(api, province_cn=None, limit=1000):
    """中国地方台。province_cn 为空时拉中国全部电台
    （中央台+各省市地方台，按热度，最多 limit 个）。
    拉取失败或无结果时回退到内置列表（按省过滤）。"""
    params = {
        'countrycode': 'CN', 'limit': limit, 'order': 'clickcount',
        'reverse': 'true', 'hidebroken': 'true',
    }
    if province_cn and province_cn in CN_TO_STATE:
        params['state'] = CN_TO_STATE[province_cn]
    out = _fetch_params(api, params, province_cn or '地方')
    if out:
        return out
    if province_cn:
        return [s for s in BUILTIN if s['region'] == province_cn] or list(BUILTIN)
    return list(BUILTIN)


def fetch_country(api, countrycode, limit=1000):
    """国外地方台：按国家拉取该国全部电台（按热度）。"""
    params = {
        'countrycode': countrycode, 'limit': limit, 'order': 'clickcount',
        'reverse': 'true', 'hidebroken': 'true',
    }
    return _fetch_params(api, params, COUNTRY_CN.get(countrycode, countrycode))
