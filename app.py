import json
from pathlib import Path
import streamlit as st
from jinja2 import Template
from collector import fetch_real_data
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

TEMPLATE = """# {{ date }}盘前纪要

## No.1 盘前热点事件

### 一、昨日热点
{% for item in yesterday_hot %}
- {{ item.name }}：{{ item.stocks|join('、') }}
{% endfor %}

{% for event in hot_events %}
### {{ loop.index + 1 }}、{{ event.title }}
{{ event.summary }}
{% if event.related %}相关标的：{{ event.related|join('、') }}{% endif %}
{% if event.source %}来源：{{ event.source }}{% endif %}
{% endfor %}

## No.2 公告精选

### 一、日常公告
{% for a in announcements.daily %}
- {{ a.stock }}：{{ a.content }}
{% endfor %}

### 二、停复牌
{% for a in announcements.suspend_resume %}
- {{ a.stock }}：{{ a.type }}，{{ a.reason }}
{% endfor %}

### 三、地雷阵
{% for a in announcements.risk %}
- {{ a.stock }}：{{ a.content }}
{% endfor %}

### 四、异动公告
{% for a in announcements.abnormal %}
- {{ a.stock }}：{{ a.content }}
{% endfor %}

## No.3 全球市场
{{ global_market.summary }}
{% for c in global_market.commodities %}
- {{ c.name }}：{{ c.stocks|join('、') }}
{% endfor %}

## No.4 连板梯队和涨停事件

### 一、连板梯队
{% for board, stocks in limit_up.ladder.items() %}
- {{ board }}：{{ stocks|join('、') }}
{% endfor %}

### 二、涨停事件
{% for e in limit_up.events %}
- {{ e.title }}：{{ e.reason }}；相关标的：{{ e.stocks|join('、') }}
{% endfor %}

## No.5 机构席位和游资动向
{{ dragon_tiger.summary }}

## No.6 股价新高
今日股价创新高 {{ new_high.count }} 家。{{ new_high.note }}

## No.7 新股
{{ ipo.note }}

## No.8 人气热榜
同花顺热榜：{{ hot_rank.ths|join('、') }}
东方财富热榜：{{ hot_rank.eastmoney|join('、') }}

## No.9 周事件日历
{{ calendar.note }}

---
> 资料来源：公开信息，仅供参考，不构成投资建议。
"""


def sample_data(date):
    return {
        "date": date,
        "yesterday_hot": [
            {"name": "机器人", "stocks": ["粤宏远A"]},
            {"name": "消费", "stocks": ["凯撒旅业"]},
            {"name": "地产", "stocks": ["中交发展"]},
            {"name": "自主可控", "stocks": ["远东传动", "荣联科技"]},
        ],
        "hot_events": [
            {
                "title": "秘鲁延长渔业和水产养殖业紧急状态150天",
                "summary": "秘鲁生产部12月22日宣布，自当天起将渔业和水产养殖业紧急状态延长150天，以应对厄尔尼诺现象带来的影响。",
                "related": ["东方海洋", "好当家", "百洋股份", "中水渔业"],
                "source": "秘鲁生产部",
            },
            {
                "title": "历史上首次轨道级火箭被完整收回",
                "summary": "SpaceX星舰飞船与超重型助推器在同一次试飞任务中完成回收，马斯克称飞船和助推器状态良好，还将再次飞行。",
                "related": ["西部材料", "顺灏股份", "上海港湾", "信维通信"],
                "source": "SpaceX",
            },
            {
                "title": "大摩2027机器人年鉴",
                "summary": "大摩认为2027年将是“AI获得身体”的一年，执行器、减速器、电机、轴承及稀土磁材需求或增长数百至上千倍。",
                "related": ["铭利达", "英洛华", "金力永磁", "兆威机电", "绿的谐波"],
                "source": "摩根士丹利",
            },
        ],
        "announcements": {
            "daily": [
                {"stock": "源杰科技", "content": "收到约24.6亿元大功率激光器芯片订单"},
                {"stock": "中超控股", "content": "子公司合计中标10.31亿元项目"},
            ],
            "suspend_resume": [
                {"stock": "百傲化学", "type": "复牌", "reason": "ST百傲"},
                {"stock": "蓝帆医疗", "type": "停牌", "reason": "控股股东筹划控制权变更"},
            ],
            "risk": [
                {"stock": "南卫股份", "content": "实控人李平被检察机关批准逮捕"},
                {"stock": "永悦科技", "content": "实控人陈翔因涉嫌违规披露、不披露重要信息罪被提起公诉"},
            ],
            "abnormal": [
                {"stock": "荣联科技", "content": "未开展国产芯片设计生产相关业务"},
                {"stock": "新疆火炬", "content": "公司股价短期波动幅度较大，存在较高炒作风险"},
            ],
        },
        "global_market": {
            "summary": "美股三大指数集体收跌，热门科技股多数下跌，存储、半导体板块跌幅居前；石油与天然气、稀土板块涨幅居前。",
            "commodities": [
                {"name": "石油", "stocks": ["山东墨龙", "中曼石油", "通源石油", "科力股份"]},
            ],
        },
        "limit_up": {
            "ladder": {
                "4连板": ["粤宏远A"],
                "3连板": ["凯撒旅业"],
                "2连板": ["广田集团", "中交发展", "红太阳", "七一二", "新疆火炬", "来伊份", "元创股份", "埃泰克"],
            },
            "events": [
                {
                    "title": "机器人",
                    "reason": "特斯拉Optimus预计2027年Q4前后规模化生产，目标年产能100万台；宇树科技表示具身智能GPT时刻接近临界点。",
                    "stocks": ["粤宏远A", "新疆火炬", "埃泰克", "力鼎光电", "圣龙股份", "铭利达"],
                },
                {
                    "title": "消费",
                    "reason": "中央经济工作会议提出培育和激发内需潜力，加快培育银发经济、体验消费、文旅康养等消费增长点。",
                    "stocks": ["凯撒旅业", "来伊份", "良品铺子", "安记食品"],
                },
            ],
        },
        "dragon_tiger": {"summary": "机构席位和游资动向待接入龙虎榜数据；当前可在右侧编辑补充。"},
        "new_high": {"count": 6, "note": "昨日1家，前日3家；找对标，看行业趋势。"},
        "ipo": {"note": "新股日历待接入。"},
        "hot_rank": {
            "ths": ["东方海洋", "荣联科技", "常山北明", "嘉美包装", "红太阳"],
            "eastmoney": ["荣联科技", "英洛华", "常山北明", "红太阳", "东方海洋"],
        },
        "calendar": {"note": "周事件日历待接入。"},
    }


@st.cache_data(ttl=1800, show_spinner="正在采集数据...")
def load_data(date):
    try:
        real = fetch_real_data(date)
        if real["limit_up"]["ladder"] and (
            real["announcements"]["risk"] or real["announcements"]["suspend_resume"]
        ):
            return real
    except Exception as e:
        st.warning(f"真实数据采集失败，已回退示例数据：{e}")
    return sample_data(date)


def save_data(date, data):
    p = DATA_DIR / f"{date}.json"
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


st.set_page_config(page_title="盘前纪要生成器", layout="wide")
st.title("盘前纪要生成器")

date = st.sidebar.date_input("日期").strftime("%Y-%m-%d")
data = load_data(date)

if st.sidebar.button("恢复示例数据"):
    data = sample_data(date)
    save_data(date, data)

if st.sidebar.button("生成纪要"):
    md = Template(TEMPLATE).render(**data)
    st.session_state["md"] = md
    save_data(date, data)

if "md" not in st.session_state:
    st.session_state["md"] = Template(TEMPLATE).render(**data)

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("Markdown 编辑")
    md = st.text_area("可直接修改", st.session_state["md"], height=700)
    st.session_state["md"] = md

with col2:
    st.subheader("实时预览")
    st.markdown(md)

st.download_button(
    "下载 Markdown",
    data=md,
    file_name=f"盘前纪要_{date}.md",
    mime="text/markdown",
)

st.download_button(
    "下载 HTML",
    data=f"<meta charset='utf-8'><pre>{md}</pre>",
    file_name=f"盘前纪要_{date}.html",
    mime="text/html",
)