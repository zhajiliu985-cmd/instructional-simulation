"""
UI组件模块
管理所有界面元素、图表绘制和数据可视化
"""

import streamlit as st
import matplotlib.pyplot as plt
import pandas as pd
import altair as alt
import matplotlib.font_manager as fm
from collections import deque
from physiology import calculate_energy_contributions


# 统一的颜色定义
COLORS = {
    'ATP-CP': '#E67814',      # 橙色
    'Anaerobic': '#C832C8',   # 紫色
    'Aerobic': '#3232C8',     # 蓝色
    'Fat': '#32A852',         # 绿色
    'Power': '#FF1493',       # 深粉色
    'Lactate': '#14A03C'      # 深绿色
}


def setup_matplotlib_font():
    """设置matplotlib中文字体"""
    try:
        font_path = r"/Users/zhaojinliang/Desktop/供能系统/instructional simulation/CN_FONT.ttf"
        fm.fontManager.addfont(font_path)
        plt.rcParams['font.family'] = 'Noto Sans SC'
        plt.rcParams['axes.unicode_minus'] = False
    except:
        try:
            plt.rcParams['font.sans-serif'] = ['HeiTi', 'Heiti TC', 'PingFang SC', 'STHeiti', 'SimHei']
            plt.rcParams['axes.unicode_minus'] = False
        except:
            pass


def create_plot_fig(buffers, athlete):
    """
    动态生理变化曲线 - 科学展示四大系统
    
    参数:
        buffers: 数据缓冲区
        athlete: Athlete对象
    
    返回:
        matplotlib figure对象
    """
    CP_dynamic = athlete.cp
    
    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor('#FFFFFF')
    ax.set_facecolor('#FFFFFF')
    
    if not buffers["time"] or len(buffers["time"]) == 0:
        ax.set_xlim(0, 60)
        ax.set_ylim(0, 1.1)
        ax.set_title("动态生理变化曲线")
        ax.set_xlabel("时间 (s)")
        ax.set_ylabel("相对值")
        ax.grid(True, linestyle=':', alpha=0.6)
        fig.tight_layout()
        return fig
    
    t = list(buffers["time"])
    tmin, tmax = t[0], t[-1]
    
    # 1. PCr曲线代表ATP-CP系统
    ax.plot(buffers["time"], buffers["pcr"], 
            label="PCr储备(ATP-CP系统)", 
            color=COLORS['ATP-CP'], linewidth=2.5, zorder=4, alpha=0.95)
    
    # 2. 乳酸曲线代表无氧糖酵解（归一化显示）
    lac_values = list(buffers["lac"])
    if max(lac_values) > 0.01:
        max_lac = max(lac_values)
        lac_normalized = [v / max_lac for v in lac_values]
        ax.plot(buffers["time"], lac_normalized, 
                label=f"乳酸积累(无氧糖酵解, 峰值:{max_lac:.2f}mmol/L)", 
                color=COLORS['Anaerobic'], linewidth=2.5, zorder=3, alpha=0.95)
    else:
        ax.plot(buffers["time"], lac_values, 
                label="乳酸积累(无氧糖酵解)", 
                color=COLORS['Anaerobic'], linewidth=2.5, zorder=3, alpha=0.95)
    
    # 3. VO2曲线代表有氧代谢
    ax.plot(buffers["time"], buffers["vo2"], 
            label="VO2(有氧代谢)", 
            color=COLORS['Aerobic'], linewidth=2.5, zorder=2, alpha=0.95)
    
    # CP参考线
    ax.axhline(y=CP_dynamic, color='red', linestyle='--', linewidth=1.5, zorder=1, alpha=0.5)
    ax.fill_between(t, CP_dynamic, 1.1, color='red', alpha=0.03, zorder=0)
    ax.text(tmin + (tmax - tmin) * 0.02, CP_dynamic + 0.03, 
            f"临界功率 CP = {CP_dynamic:.2f}", color='red', fontsize=10, fontweight='bold')
    
    ax.set_xlabel("时间 (s)", fontsize=11)
    ax.set_ylabel("相对值", fontsize=11)
    ax.set_ylim(0, 1.15)
    ax.set_xlim(tmin, max(tmax, tmin + 10))
    ax.legend(loc='best', fontsize=10, framealpha=0.95)
    ax.grid(True, linestyle=':', alpha=0.3)
    ax.set_title("动态生理变化曲线", fontsize=12, fontweight='bold')
    
    fig.tight_layout()
    
    return fig


def create_power_plot_fig(buffers, athlete):
    """
    功率曲线图
    
    参数:
        buffers: 数据缓冲区
        athlete: Athlete对象
    
    返回:
        matplotlib figure对象
    """
    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor('#FFFFFF')
    ax.set_facecolor('#FFFFFF')
    
    if not buffers["time"] or len(buffers["time"]) == 0:
        ax.set_xlim(0, 60)
        ax.set_ylim(0, 1.1)
        ax.set_title("功率/强度曲线")
        ax.set_xlabel("时间 (s)")
        ax.set_ylabel("相对值")
        ax.grid(True, linestyle=':', alpha=0.6)
        fig.tight_layout()
        return fig
    
    t = list(buffers["time"])
    tmin, tmax = t[0], t[-1]
    
    ax.plot(buffers["time"], buffers["power"], 
            label="运动强度", 
            color=COLORS['Power'], linewidth=2.5, zorder=5, alpha=0.95)
    
    ax.set_xlabel("时间 (s)", fontsize=11)
    ax.set_ylabel("相对值", fontsize=11)
    ax.set_ylim(0, 1.15)
    ax.set_xlim(tmin, max(tmax, tmin + 10))
    ax.legend(loc='best', fontsize=10, framealpha=0.95)
    ax.grid(True, linestyle=':', alpha=0.3)
    ax.set_title("功率/强度曲线", fontsize=12, fontweight='bold')
    
    fig.tight_layout()
    
    return fig


def create_bar_chart(state, athlete):
    """
    能量系统贡献柱状图
    
    参数:
        state: 当前状态字典
        athlete: Athlete对象
    
    返回:
        altair chart对象
    """
    # 计算能量系统贡献
    c_atp_cp, glyco_anaer, c_aero_sugar, c_aero_fat = calculate_energy_contributions(state, athlete)
    
    vals = [c_atp_cp, glyco_anaer, c_aero_sugar, c_aero_fat]
    labels = ["ATP-CP", "无氧糖酵解", "糖的有氧氧化", "脂肪的有氧氧化"]
    colors = [COLORS['ATP-CP'], COLORS['Anaerobic'], COLORS['Aerobic'], COLORS['Fat']]
    
    df = pd.DataFrame({
        'labels': labels,
        'values': vals,
        'colors': colors,
        'text_labels': [f"{v*100:.0f}%" for v in vals]
    })
    
    chart = alt.Chart(df).mark_bar().encode(
        y=alt.Y('labels', sort=None, title=None),
        x=alt.X('values', title='能量贡献占比', scale=alt.Scale(domain=[0, 1])),
        color=alt.Color('colors', scale=None)
    ).properties(width=300, height=300, title='实时能量系统贡献')
    
    text = chart.mark_text(align='left', baseline='middle', dx=3, fontWeight='bold').encode(text='text_labels')
    
    return (chart + text)


def render_sidebar(athlete):
    """
    渲染侧边栏UI
    
    参数:
        athlete: Athlete对象
    
    返回:
        更新后的控制参数字典
    """
    st.sidebar.title("虚拟运动员属性")
    
    # 模拟倍速
    speed_multiplier = st.sidebar.select_slider(
        "模拟倍速 (1x = 实时)",
        options=[1.0, 2.0, 5.0, 10.0, 20.0],
        value=st.session_state.get('speed_multiplier', 1.0)
    )
    
    # 运动项目选择
    event_options = athlete.get_event_options()
    current_event = athlete.event
    
    selected_event = st.sidebar.selectbox(
        "运动项目", 
        event_options, 
        index=event_options.index(current_event)
    )
    
    # 运动类型选择
    mode_options = athlete.get_mode_options()
    current_mode = athlete.mode
    
    if selected_event != "自定义":
        selected_mode = st.sidebar.selectbox(
            "运动类型", 
            mode_options, 
            index=mode_options.index(current_mode), 
            disabled=True
        )
    else:
        selected_mode = st.sidebar.selectbox(
            "运动类型", 
            mode_options, 
            index=mode_options.index(current_mode)
        )
    
    # 如果运动项目改变，更新参数
    if selected_event != current_event:
        athlete.set_event_params(selected_event)
    else:
        athlete.mode = selected_mode
    
    # 运动员参数输入
    if selected_event == "自定义":
        athlete.weight = st.sidebar.number_input("体重(kg)", value=athlete.weight, format="%.2f")
        athlete.vo2max = st.sidebar.number_input("最大摄氧量(VO2max)", value=athlete.vo2max, format="%.2f")
        athlete.pmax = st.sidebar.number_input("最大功率(Pmax)", value=athlete.pmax, format="%.2f")
        athlete.cp = st.sidebar.number_input("临界功率(CP)", value=athlete.cp, format="%.2f")
        athlete.w_prime = st.sidebar.number_input("无氧储备(W')", value=athlete.w_prime, format="%.2f")
        athlete.duration = st.sidebar.number_input("运动时间(min)", value=athlete.duration, format="%.2f")
    
    # 控制按钮
    st.sidebar.subheader("--- 控制台 ---")
    col1, col2 = st.sidebar.columns(2)
    
    start_clicked = col1.button("▶ 运行", use_container_width=True, type="primary")
    pause_clicked = col2.button("⏸ 暂停", use_container_width=True)
    reset_clicked = st.sidebar.button("🔄 重置", use_container_width=True)
    
    return {
        'speed_multiplier': speed_multiplier,
        'start_clicked': start_clicked,
        'pause_clicked': pause_clicked,
        'reset_clicked': reset_clicked
    }


def render_metrics(state):
    """
    渲染实时状态指标
    
    参数:
        state: 当前状态字典
    """
    st.subheader("📊 实时状态")
    
    col_a, col_b = st.columns(2)
    with col_a:
        st.metric("⏱ 时间", f"{state['t']:.1f}s")
        st.metric("⚡ 运动强度", f"{state['power']:.3f}")
        st.metric("🫁 VO2", f"{state['VO2_total']:.3f}")
    with col_b:
        st.metric("💪 PCr储备", f"{state['PCr']:.3f}")
        st.metric("🔥 乳酸", f"{state['Lac']:.2f} mmol/L")
        st.metric("🔋 W'剩余", f"{state['Wrem']:.3f}")


def create_csv_content(buffers):
    """
    创建CSV导出内容
    
    参数:
        buffers: 数据缓冲区
    
    返回:
        CSV格式的字节数据
    """
    if not buffers["time"]:
        return "没有可导出的数据"
    
    df = pd.DataFrame({
        "Time(s)": buffers["time"], 
        "Power": buffers["power"],
        "VO2_Total": buffers["vo2"], 
        "PCr": buffers["pcr"],
        "Lactate": buffers["lac"], 
        "ATP": buffers["atp"],
    })
    
    return df.to_csv(index=False).encode('utf-8-sig')


def render_download_button(buffers):
    """
    渲染数据导出按钮
    
    参数:
        buffers: 数据缓冲区
    """
    import time
    
    st.sidebar.download_button(
        label="💾 导出数据 (CSV)",
        data=create_csv_content(buffers),
        file_name=f"athlete_sim_{int(time.time())}.csv",
        mime='text/csv',
        use_container_width=True
    )


def create_data_buffers(max_points=12000):
    """
    创建数据缓冲区
    
    参数:
        max_points: 最大数据点数
    
    返回:
        buffers字典
    """
    return {
        "time": deque(maxlen=max_points), 
        "power": deque(maxlen=max_points),
        "vo2": deque(maxlen=max_points), 
        "pcr": deque(maxlen=max_points),
        "lac": deque(maxlen=max_points), 
        "atp": deque(maxlen=max_points),
        "P_target": deque(maxlen=max_points),
    }


def update_buffers(buffers, state):
    """
    更新数据缓冲区
    
    参数:
        buffers: 数据缓冲区
        state: 当前状态字典
    """
    buffers["time"].append(state["t"])
    buffers["power"].append(state["power"])
    buffers["vo2"].append(state["VO2_total"])
    buffers["pcr"].append(state["PCr"])
    buffers["lac"].append(state["Lac"])
    buffers["atp"].append(state["ATP"])
    buffers["P_target"].append(state["P_target"])