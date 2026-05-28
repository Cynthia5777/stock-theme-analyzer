import os

for _k in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"]:
    os.environ.pop(_k, None)
os.environ["no_proxy"] = "*"
os.environ["NO_PROXY"] = "*"

import streamlit as st

# set_page_config 必须是第一个 st.* 调用
st.set_page_config(
    page_title="主观主题分析仪",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

import plotly.graph_objects as go
import pandas as pd

try:
    for _k, _v in st.secrets.items():
        if _k not in os.environ:
            os.environ[_k] = str(_v)
except Exception:
    pass

from src.config import MARKET_OPTIONS, DEEPSEEK_API_KEY
from src.analyzer import run_analysis

st.markdown("""
<style>
    .main-title { font-size: 2rem; font-weight: 700; margin-bottom: 0; }
    .sub-title  { color: #6b7280; font-size: 0.95rem; margin-bottom: 1.5rem; }
    .tag-green  { background:#dcfce7; color:#16a34a; padding:2px 8px; border-radius:4px; font-size:0.8rem; }
    .tag-red    { background:#fee2e2; color:#dc2626; padding:2px 8px; border-radius:4px; font-size:0.8rem; }
    .tag-gray   { background:#f3f4f6; color:#6b7280; padding:2px 8px; border-radius:4px; font-size:0.8rem; }
    .card       { background:#f9fafb; border:1px solid #e5e7eb; border-radius:8px; padding:1rem; margin-bottom:0.75rem; }
    .news-title { font-weight:600; font-size:0.95rem; }
    .news-meta  { color:#9ca3af; font-size:0.8rem; margin-top:2px; }
    .section-label { font-size:0.75rem; font-weight:600; color:#6b7280; text-transform:uppercase;
                     letter-spacing:0.05em; margin-bottom:0.5rem; }
    .metric-box { background:#fff; border:1px solid #e5e7eb; border-radius:8px;
                  padding:0.75rem 1rem; text-align:center; }
    .metric-val { font-size:1.4rem; font-weight:700; }
    .metric-lbl { font-size:0.75rem; color:#6b7280; }
    .comp-table th { background:#f3f4f6; font-size:0.78rem; font-weight:600; color:#374151; }
    .comp-table td { font-size:0.82rem; }
    div[data-testid="stHorizontalBlock"] { gap: 0.75rem; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">📈 主观主题分析仪</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">输入投资主题，AI 自动识别相关标的、分析逻辑、汇总新闻、对比仓位敞口</div>', unsafe_allow_html=True)

if not DEEPSEEK_API_KEY:
    st.error("未检测到 DEEPSEEK_API_KEY，请在 .env 文件中配置后重启。")
    st.stop()

col_input, col_market, col_btn = st.columns([4, 1.5, 1])
with col_input:
    theme = st.text_input(
        "投资主题",
        placeholder="例如：AI算力、固态电池、创新药出海、美联储降息...",
        label_visibility="collapsed",
    )
with col_market:
    market_label = st.selectbox("市场", list(MARKET_OPTIONS.keys()), label_visibility="collapsed")
with col_btn:
    run_btn = st.button("开始分析", type="primary", use_container_width=True)

st.divider()

CHART_COLORS = ["#2563eb", "#16a34a", "#dc2626", "#d97706", "#7c3aed", "#0891b2", "#be185d", "#65a30d"]

if run_btn:
    if not theme.strip():
        st.warning("请输入投资主题")
        st.stop()

    market_code = MARKET_OPTIONS[market_label]

    with st.spinner("正在分析，预计需要 15-30 秒..."):
        try:
            result = run_analysis(theme.strip(), market_code)
        except Exception as e:
            st.error(f"分析失败：{e}")
            st.stop()

    analysis = result["analysis"]
    stocks   = result["stocks"]
    news     = result["news"]

    stock_views = {v["code"]: v for v in analysis.get("stock_views", [])}

    # ── 顶部摘要 ────────────────────────────────────────────
    outlook = analysis.get("outlook", "中性")
    outlook_color = {"乐观": "tag-green", "中性": "tag-gray", "谨慎": "tag-red"}.get(outlook, "tag-gray")
    stance_colors = {
        "强烈推荐": "#16a34a", "推荐": "#2563eb", "中性": "#9ca3af", "回避": "#dc2626"
    }

    st.markdown(f"### {analysis.get('summary', theme)}")
    col_tag1, col_tag2, _ = st.columns([1, 2, 5])
    col_tag1.markdown(f'<span class="{outlook_color}">展望：{outlook}</span>', unsafe_allow_html=True)
    col_tag2.markdown(f'<span class="tag-gray" style="font-size:0.8rem">{analysis.get("outlook_reason","")}</span>', unsafe_allow_html=True)
    st.markdown("")

    # ── 投资逻辑 / 共识差异 / 产业链 ────────────────────────
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown('<div class="section-label">核心投资逻辑</div>', unsafe_allow_html=True)
        st.info(analysis.get("investment_logic", ""))
    with c2:
        st.markdown('<div class="section-label">与市场共识的差异</div>', unsafe_allow_html=True)
        st.success(analysis.get("consensus_diff", ""))
    with c3:
        st.markdown('<div class="section-label">产业链利润分配</div>', unsafe_allow_html=True)
        st.warning(analysis.get("chain_analysis", ""))

    # ── 催化剂 / 风险 / 证伪 ────────────────────────────────
    catalysts     = analysis.get("catalysts", [])
    risks         = analysis.get("risks", [])
    falsification = analysis.get("falsification", "")

    ca, rb, fc = st.columns(3)
    with ca:
        st.markdown('<div class="section-label">催化剂</div>', unsafe_allow_html=True)
        for item in (catalysts if isinstance(catalysts, list) else [catalysts]):
            st.markdown(f"<div class='card' style='padding:0.5rem 0.75rem;margin-bottom:0.4rem'>▲ {item}</div>", unsafe_allow_html=True)
    with rb:
        st.markdown('<div class="section-label">主要风险</div>', unsafe_allow_html=True)
        for item in (risks if isinstance(risks, list) else [risks]):
            st.markdown(f"<div class='card' style='padding:0.5rem 0.75rem;margin-bottom:0.4rem;border-left:3px solid #dc2626'>▼ {item}</div>", unsafe_allow_html=True)
    with fc:
        st.markdown('<div class="section-label">证伪条件</div>', unsafe_allow_html=True)
        if falsification:
            st.markdown(f"<div class='card' style='padding:0.5rem 0.75rem;border-left:3px solid #f59e0b;font-size:0.85rem'>{falsification}</div>", unsafe_allow_html=True)

    st.divider()

    # ════════════════════════════════════════════════════════
    # 新增：个股横向对比 + 仓位敞口分析
    # ════════════════════════════════════════════════════════
    comp_left, comp_right = st.columns([3, 2], gap="large")

    with comp_left:
        st.markdown("#### 相对表现对比（归一化）")
        stocks_with_data = [s for s in stocks if s.get("df") is not None and not s["df"].empty]
        if len(stocks_with_data) >= 2:
            fig_cmp = go.Figure()
            for i, s in enumerate(stocks_with_data):
                df_s = s["df"].copy()
                base = df_s["close"].iloc[0]
                df_s["norm"] = (df_s["close"] / base) * 100
                pct = s.get("pct_change", 0) or 0
                clr = CHART_COLORS[i % len(CHART_COLORS)]
                fig_cmp.add_trace(go.Scatter(
                    x=df_s["date"], y=df_s["norm"],
                    mode="lines",
                    name=f"{s['name']} ({'+' if pct > 0 else ''}{pct}%)",
                    line=dict(color=clr, width=1.8),
                    hovertemplate="%{x|%Y-%m-%d}  %{y:.1f}<extra>" + s["name"] + "</extra>",
                ))
            fig_cmp.add_hline(y=100, line_dash="dot", line_color="#d1d5db", line_width=1)
            fig_cmp.update_layout(
                height=270,
                margin=dict(l=0, r=0, t=4, b=0),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(showgrid=False, tickfont=dict(size=10)),
                yaxis=dict(showgrid=True, gridcolor="#f3f4f6", tickfont=dict(size=10), title="归一（100基准）"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10)),
            )
            st.plotly_chart(fig_cmp, use_container_width=True, config={"displayModeBar": False})
        else:
            st.caption("不足2只标的有行情数据，无法生成对比图")

        # 个股对比指标表
        comparison = analysis.get("stock_comparison", [])
        if comparison:
            st.markdown('<div class="section-label" style="margin-top:0.5rem">个股核心指标对比</div>', unsafe_allow_html=True)
            valuation_color = {"高估": "#dc2626", "合理": "#16a34a", "低估": "#2563eb"}
            rr_color = {"高": "#16a34a", "中": "#d97706", "低": "#dc2626"}
            rows_html = ""
            for row in comparison:
                vc = valuation_color.get(row.get("valuation_view", ""), "#6b7280")
                rc = rr_color.get(row.get("risk_reward", ""), "#6b7280")
                upside = row.get("upside_pct", "—")
                upside_str = f"{'+' if isinstance(upside, (int,float)) and upside > 0 else ''}{upside}%" if isinstance(upside, (int, float)) else str(upside)
                upside_color = "#16a34a" if isinstance(upside, (int,float)) and upside > 0 else "#dc2626"
                rows_html += f"""
<tr>
  <td style="font-weight:600">{row.get('name','')}<br><span style="color:#9ca3af;font-size:0.72rem">{row.get('code','')}</span></td>
  <td style="color:{vc};font-weight:600">{row.get('valuation_view','—')}</td>
  <td style="color:{upside_color};font-weight:600">{upside_str}</td>
  <td style="color:{rc}">{row.get('risk_reward','—')}</td>
  <td style="font-weight:700">{row.get('suggested_weight','—')}%</td>
  <td style="color:#6b7280;font-size:0.78rem">{row.get('vs_peers','')}</td>
</tr>"""
            table_html = f"""
<table class="comp-table" style="width:100%;border-collapse:collapse">
  <thead>
    <tr style="background:#f3f4f6">
      <th style="padding:6px 8px;text-align:left">标的</th>
      <th style="padding:6px 8px;text-align:left">估值</th>
      <th style="padding:6px 8px;text-align:left">预期涨幅</th>
      <th style="padding:6px 8px;text-align:left">风险收益</th>
      <th style="padding:6px 8px;text-align:left">建议仓位</th>
      <th style="padding:6px 8px;text-align:left">相对优势</th>
    </tr>
  </thead>
  <tbody>{rows_html}</tbody>
</table>"""
            st.markdown(table_html, unsafe_allow_html=True)

    with comp_right:
        st.markdown("#### 仓位敞口建议")
        pos = analysis.get("position_analysis", {})
        comparison = analysis.get("stock_comparison", [])

        # 仓位饼图
        if comparison:
            labels = [f"{r.get('name','')}\n{r.get('code','')}" for r in comparison]
            values = [r.get("suggested_weight", 0) for r in comparison]
            colors_pie = [CHART_COLORS[i % len(CHART_COLORS)] for i in range(len(comparison))]
            fig_pie = go.Figure(go.Pie(
                labels=labels,
                values=values,
                hole=0.52,
                marker=dict(colors=colors_pie, line=dict(color="#fff", width=2)),
                textinfo="label+percent",
                textfont=dict(size=10),
                hovertemplate="%{label}<br>建议仓位：%{value}%<extra></extra>",
            ))
            stance_label = pos.get("stance", "")
            fig_pie.update_layout(
                height=240,
                margin=dict(l=0, r=0, t=4, b=0),
                paper_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
                annotations=[dict(
                    text=f"<b>{stance_label}</b>",
                    x=0.5, y=0.5, font_size=13, showarrow=False,
                )],
            )
            st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})

        if pos:
            stance = pos.get("stance", "")
            stance_c = {"积极做多": "#16a34a", "温和做多": "#2563eb", "中性": "#9ca3af", "谨慎": "#dc2626"}.get(stance, "#6b7280")
            top_pick = pos.get("top_pick", "")
            divers = pos.get("diversification", "")

            col_p1, col_p2 = st.columns(2)
            col_p1.markdown(f"<div style='background:{stance_c}18;border:1px solid {stance_c}40;border-radius:6px;padding:6px 10px;text-align:center'>"
                            f"<div style='color:{stance_c};font-weight:700;font-size:0.9rem'>{stance}</div>"
                            f"<div style='color:#6b7280;font-size:0.72rem'>整体仓位方向</div></div>", unsafe_allow_html=True)
            col_p2.markdown(f"<div style='background:#eff6ff;border:1px solid #bfdbfe;border-radius:6px;padding:6px 10px;text-align:center'>"
                            f"<div style='color:#2563eb;font-weight:700;font-size:0.9rem'>{divers}</div>"
                            f"<div style='color:#6b7280;font-size:0.72rem'>分散度</div></div>", unsafe_allow_html=True)

            st.markdown("")
            if top_pick:
                top_name = next((r.get("name","") for r in comparison if r.get("code") == top_pick), top_pick)
                st.markdown(f"**首选标的：** `{top_pick}` {top_name}")

            entry = pos.get("entry_timing", "")
            port_risk = pos.get("portfolio_risk", "")
            if entry:
                st.markdown(f"<div class='card' style='padding:0.5rem 0.75rem;font-size:0.83rem'>🕐 <b>建仓时机：</b>{entry}</div>", unsafe_allow_html=True)
            if port_risk:
                st.markdown(f"<div class='card' style='padding:0.5rem 0.75rem;font-size:0.83rem;border-left:3px solid #f59e0b'>⚠ <b>组合风险：</b>{port_risk}</div>", unsafe_allow_html=True)

    st.divider()

    # ── 个股走势 + 新闻 ──────────────────────────────────────
    left, right = st.columns([3, 2], gap="large")

    with left:
        st.markdown("#### 相关标的走势")
        for s in stocks:
            df: pd.DataFrame | None = s.get("df")
            pct   = s.get("pct_change")
            price = s.get("current_price")
            err   = s.get("error")
            view  = stock_views.get(s["code"], {})

            pct_str   = f"{'+' if pct and pct > 0 else ''}{pct}%" if pct is not None else "N/A"
            pct_color = "#16a34a" if (pct or 0) > 0 else "#dc2626"
            stance    = view.get("stance", "")
            sc        = stance_colors.get(stance, "#9ca3af")

            h1, h2, h3 = st.columns([4, 1, 1])
            chain_pos  = s.get("chain_position", "")
            chain_tag  = f'<span style="background:#eff6ff;color:#2563eb;padding:1px 6px;border-radius:3px;font-size:0.72rem">{chain_pos}</span>' if chain_pos else ""
            stance_tag = f'<span style="background:{sc}18;color:{sc};padding:1px 6px;border-radius:3px;font-size:0.72rem;font-weight:600">{stance}</span>' if stance else ""
            h1.markdown(f"**{s['name']}** `{s['code']}` {chain_tag} {stance_tag}", unsafe_allow_html=True)
            if price:
                h2.markdown(f"<div style='text-align:right;font-weight:600'>{price}</div>", unsafe_allow_html=True)
            if pct is not None:
                h3.markdown(f"<div style='text-align:right;color:{pct_color};font-weight:600'>{pct_str}</div>", unsafe_allow_html=True)

            moat    = view.get("moat", s.get("reason", ""))
            concern = view.get("concern", "")
            if moat or concern:
                mc1, mc2 = st.columns(2)
                if moat:
                    mc1.caption(f"护城河：{moat}")
                if concern:
                    mc2.caption(f"⚠ {concern}")

            if err:
                st.caption(f"行情获取失败：{err}")
            elif df is not None and not df.empty:
                fig = go.Figure()
                fig.add_trace(go.Scatter(
                    x=df["date"], y=df["close"],
                    mode="lines",
                    line=dict(color=pct_color, width=1.8),
                    fill="tozeroy",
                    fillcolor=f"rgba({'22,163,74' if (pct or 0) > 0 else '220,38,38'},0.07)",
                    hovertemplate="%{x|%Y-%m-%d}<br>%{y:.2f}<extra></extra>",
                ))
                fig.update_layout(
                    height=150,
                    margin=dict(l=0, r=0, t=4, b=0),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(showgrid=False, showticklabels=True, tickfont=dict(size=10)),
                    yaxis=dict(showgrid=True, gridcolor="#f3f4f6", tickfont=dict(size=10)),
                    showlegend=False,
                )
                st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            else:
                st.caption("暂无走势数据")

            st.markdown("---")

    with right:
        st.markdown("#### 相关新闻")
        if not news:
            st.caption("暂未获取到相关新闻")

        news_meta = {item["index"]: item for item in analysis.get("news_summaries", [])}

        for i, n in enumerate(news):
            lang_tag    = "🇨🇳" if n.get("lang") == "zh" else "🇺🇸"
            title       = n.get("title", "")
            url         = n.get("url", "")
            source      = n.get("source", "")
            date        = n.get("date", "")
            meta        = news_meta.get(i + 1, {})
            key_point   = meta.get("key_point", n.get("key_point", ""))
            reliability = meta.get("reliability", "")

            rel_color = {"高": "#16a34a", "中": "#d97706", "低": "#dc2626"}.get(reliability, "#9ca3af")
            rel_tag   = f'<span style="color:{rel_color};font-size:0.72rem">● {reliability}可信度</span>' if reliability else ""

            title_html = f'<a href="{url}" target="_blank" style="text-decoration:none;color:#111">{title}</a>' if url else title

            st.markdown(f"""
<div class="card">
  <div class="news-title">{lang_tag} {title_html}</div>
  <div class="news-meta">{source} · {date} &nbsp; {rel_tag}</div>
  {"<div style='font-size:0.83rem;color:#374151;margin-top:6px;line-height:1.5'>💡 " + key_point + "</div>" if key_point else ""}
</div>
""", unsafe_allow_html=True)

else:
    st.markdown("""
<div style="text-align:center;padding:4rem 0;color:#9ca3af">
  <div style="font-size:3rem">📊</div>
  <div style="font-size:1.1rem;margin-top:1rem">输入主题，一键生成主观分析报告</div>
  <div style="font-size:0.85rem;margin-top:0.5rem">支持 A股 · 港股 · 美股</div>
</div>
""", unsafe_allow_html=True)
