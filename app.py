"""
运动员生理模拟器 - 主程序
集成所有模块，运行Streamlit应用
"""

import streamlit as st
import time
from athlete import Athlete
from physiology import sim_step
from ui_components import (
    setup_matplotlib_font,
    create_plot_fig,
    create_power_plot_fig,
    create_bar_chart,
    render_sidebar,
    render_metrics,
    render_download_button,
    create_data_buffers,
    update_buffers
)


# 页面配置
st.set_page_config(layout="wide", page_title="Athlete Physiology Simulator")

# 设置中文字体
setup_matplotlib_font()

# 添加中文字体支持的CSS
st.markdown("""
    <meta charset='utf-8'/>
    <style>
        .main .block-container {
            font-family: 'Microsoft YaHei', 'SimHei', sans-serif;
        }
    </style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """初始化session state"""
    if 'initialized' not in st.session_state:
        # 创建运动员对象
        st.session_state.athlete = Athlete()
        
        # 创建数据缓冲区
        max_points = int(600 / 0.05)
        st.session_state.buffers = create_data_buffers(max_points)
        
        # 控制参数
        st.session_state.running = False
        st.session_state.speed_multiplier = 1.0
        st.session_state.loop_control = {
            "real_time_start": 0.0,
            "sim_time_start": 0.0
        }
        
        st.session_state.initialized = True


def reset_simulation():
    """重置模拟"""
    st.session_state.athlete.reset_state()
    st.session_state.buffers = create_data_buffers(int(600 / 0.05))
    st.session_state.running = False
    st.session_state.loop_control = {
        "real_time_start": 0.0,
        "sim_time_start": 0.0
    }


def main():
    """主函数"""
    # 初始化
    initialize_session_state()
    
    athlete = st.session_state.athlete
    buffers = st.session_state.buffers
    
    # 渲染侧边栏并获取控制信号
    controls = render_sidebar(athlete)
    
    # 处理控制按钮
    if controls['start_clicked']:
        st.session_state.running = True
        st.session_state.loop_control['real_time_start'] = time.time()
        st.session_state.loop_control['sim_time_start'] = athlete.state['t']
        st.rerun()
    
    if controls['pause_clicked']:
        st.session_state.running = False
        st.rerun()
    
    if controls['reset_clicked']:
        reset_simulation()
        st.rerun()
    
    # 更新倍速
    st.session_state.speed_multiplier = controls['speed_multiplier']
    
    # 渲染下载按钮
    render_download_button(buffers)
    
    # 主面板
    st.title("🏃 运动员生理模拟器")
    
    # 第一行：能量系统贡献图和实时状态
    col1, col2 = st.columns([1, 1])
    
    with col1:
        bar_chart = create_bar_chart(athlete.state, athlete)
        st.altair_chart(bar_chart, use_container_width=True)
    
    with col2:
        render_metrics(athlete.state)
    
    # 第二行：生理变化曲线和功率曲线
    col3, col4 = st.columns([1, 1])
    
    with col3:
        plot_fig = create_plot_fig(buffers, athlete)
        st.pyplot(plot_fig)
    
    with col4:
        power_plot_fig = create_power_plot_fig(buffers, athlete)
        st.pyplot(power_plot_fig)
    
    # 模拟循环
    if st.session_state.running:
        speed = st.session_state.speed_multiplier
        dt = 0.05
        loop_control = st.session_state.loop_control
        
        real_time_elapsed = time.time() - loop_control['real_time_start']
        target_sim_time = loop_control['sim_time_start'] + (real_time_elapsed * speed)
        current_sim_time = athlete.state['t']
        
        steps_to_run = int((target_sim_time - current_sim_time) / dt)
        
        if steps_to_run > 0:
            for _ in range(steps_to_run):
                # 检查是否到达运动时间
                if athlete.state['t'] > athlete.duration * 60:
                    st.session_state.running = False
                    break
                
                # 执行模拟步骤
                athlete.state = sim_step(
                    athlete.state,
                    athlete,
                    athlete.interval_state,
                    dt=dt
                )
                
                # 更新缓冲区
                update_buffers(buffers, athlete.state)
        
        # 继续运行或重绘
        if st.session_state.running:
            time.sleep(0.1)
            st.rerun()
        else:
            st.rerun()


if __name__ == "__main__":
    main()