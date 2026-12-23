import akshare as ak
import pandas as pd
from datetime import datetime, timedelta


def _safe_call(func, *args, **kwargs):
    """统一异常兜底：任何接口失败都返回空 DataFrame，不阻塞整体生成。"""
    try:
        return func(*args, **kwargs)
    except Exception as e:
        print(f"[collector] {func.__name__} failed: {e}")
        return pd.DataFrame()


def fetch_limit_up(date: str) -> dict:
    """涨停板池 → 连板梯队。date 格式 YYYYMMDD。"""
    df = _safe_call(ak.stock_zt_pool_em, date=date)
    ladder = {}
    if df is not None and not df.empty and "连板数" in df.columns:
        for n, group in df.groupby("连板数"):
            label = f"{int(n)}连板" if int(n) > 1 else "首板"
            ladder[label] = group["名称"].tolist()[:15]  # 每档最多取 15 只，避免过长
    return {
        "ladder": ladder or {"首板": ["暂无数据"]},
        "events": [],  # 事件归因需要新闻匹配，MVP 阶段留空，人工补充
    }


def fetch_announcements(date: str) -> dict:
    """公告精选：分别拉取风险提示、停复牌，再用关键词粗分类。"""
    risk_kw = ["逮捕", "公诉", "立案", "终止审核", "退市", "违规", "处罚"]
    suspend_kw = ["停牌", "复牌"]

    def _pull(symbol: str):
        return _safe_call(ak.stock_notice_report, symbol=symbol, date=date)

    risk_df = _pull("风险提示")
    suspend_df = _pull("全部")  # 停复牌可能在“全部”里，靠关键词筛

    risk, suspend_resume = [], []
    if risk_df is not None and not risk_df.empty:
        for _, row in risk_df.head(20).iterrows():
            name = row.get("名称", "")
            title = row.get("公告标题", row.get("标题", ""))
            if any(k in str(title) for k in risk_kw):
                risk.append({"stock": name, "content": title})

    if suspend_df is not None and not suspend_df.empty:
        for _, row in suspend_df.head(80).iterrows():
            name = row.get("名称", "")
            title = row.get("公告标题", row.get("标题", ""))
            if any(k in str(title) for k in suspend_kw):
                typ = "停牌" if "停牌" in str(title) else "复牌"
                suspend_resume.append({"stock": name, "type": typ, "reason": title})

    return {
        "daily": [],  # 日常公告可后续接“重大事项”或“融资公告”扩展
        "suspend_resume": suspend_resume[:10],
        "risk": risk[:10],
        "abnormal": [],
    }


def fetch_global_market() -> dict:
    """全球指数实时行情 → summary。"""
    df = _safe_call(ak.index_global_spot_em)
    summary = "全球指数数据暂不可用。"
    if df is not None and not df.empty and "名称" in df.columns and "涨跌幅" in df.columns:
        targets = ["纳斯达克", "标普500", "道琼斯", "恒生指数"]
        parts = []
        for t in targets:
            hit = df[df["名称"].astype(str).str.contains(t, na=False)]
            if not hit.empty:
                row = hit.iloc[0]
                parts.append(f"{t} {row.get('涨跌幅', 'N/A')}%")
        if parts:
            summary = "；".join(parts) + "。"
    return {"summary": summary, "commodities": []}  # 商品期货接口较碎，MVP 先留空


def fetch_dragon_tiger(date: str) -> dict:
    """龙虎榜详情 → 汇总描述。date 格式 YYYYMMDD。"""
    df = _safe_call(ak.stock_lhb_detail_em, start_date=date, end_date=date)
    if df is None or df.empty:
        return {"summary": "龙虎榜数据暂不可用，或当日无上榜。"}
    top = df.sort_values("龙虎榜净买额", ascending=False).head(5)
    lines = []
    for _, row in top.iterrows():
        lines.append(f"{row.get('名称', '')} 净买 {row.get('龙虎榜净买额', 0)/1e4:.0f} 万")
    return {"summary": "净买入靠前：" + "；".join(lines) + "。"}


def fetch_real_data(date_str: str) -> dict:
    """
    入口函数：date_str 格式 YYYY-MM-DD。
    返回结构与 sample_data() 一致，可直接喂给现有 Jinja2 模板。
    """
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    date_compact = dt.strftime("%Y%m%d")

    limit_up = fetch_limit_up(date_compact)
    announcements = fetch_announcements(date_compact)
    global_market = fetch_global_market()
    dragon_tiger = fetch_dragon_tiger(date_compact)

    return {
        "date": date_str,
        "yesterday_hot": [],  # 昨日热点需结合前一日涨停 + 题材聚合，MVP 留空，人工补充
        "hot_events": [],  # 新闻事件需接入新闻源后填充，MVP 留空
        "announcements": announcements,
        "global_market": global_market,
        "limit_up": limit_up,
        "dragon_tiger": dragon_tiger,
        "new_high": {"count": 0, "note": "新高统计待接入行情接口。"},
        "ipo": {"note": "新股日历待接入。"},
        "hot_rank": {"ths": [], "eastmoney": []},  # 热榜无公开稳定接口，手动维护
        "calendar": {"note": "周事件日历待接入。"},
    }