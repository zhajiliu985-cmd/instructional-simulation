"""
生理学计算模型
包含所有生理学相关的计算公式和动力学模型
"""

import math


def get_target_power(t, chosen_mode, athlete, interval_state, dt=0.05):
    """
    基于运动生理学原理的目标功率计算
    
    参数:
        t: 当前时间(秒)
        chosen_mode: 运动类型
        athlete: Athlete对象
        interval_state: 间歇训练状态
        dt: 时间步长
    
    返回:
        目标功率(相对值, 0-1)
    """
    
    if athlete.event and athlete.event != "自定义":
        event = athlete.event
        if event == "100米":
            # 100米：快速加速 → 维持最大强度 → 后程轻微下降
            if t < 1.5:
                return 0.3 + 0.7 * (t / 1.5)  # 加速期
            elif t < 8.0:
                return 1.0  # 全力维持
            elif t < 12.0:
                return 0.95 - 0.05 * ((t - 8.0) / 4.0)  # 轻微下降
            else:
                return 0.0
        elif event == "200米":
            if t < 2.5:
                return 0.3 + 0.65 * (t / 2.5)
            elif t < 20.0:
                return 0.95
            elif t < 24.0:
                return 0.9 - 0.05 * ((t - 20.0) / 4.0)
            else:
                return 0.0
        elif event == "400米":
            if t < 3.0:
                return 0.4 + 0.5 * (t / 3.0)
            elif t < 45.0:
                return 0.9
            elif t < 55.0:
                return 0.85 - 0.1 * ((t - 45.0) / 10.0)
            else:
                return 0.0
        else:
            event_modes = {
                "800米": {"intensity": 0.85, "duration": 120},
                "1500米": {"intensity": 0.8, "duration": 240},
                "5000米": {"intensity": 0.7, "duration": 900},
                "马拉松": {"intensity": 0.6, "duration": 7200},
                "110米栏": {"intensity": 0.95, "duration": 15},
                "400米栏": {"intensity": 0.88, "duration": 50}
            }
            duration = event_modes.get(event, {"duration": 600})["duration"]
            if t > duration:
                return 0.0
            return event_modes.get(event, {"intensity": 0.65})["intensity"]
    
    # 自定义模式
    modes = {
        "恢复跑": {"intensity": 0.5},
        "轻松跑": {"intensity": 0.65},
        "节奏跑": {"intensity": 0.8},
        "阈值跑": {"intensity": 0.88},
        "冲刺": {"intensity": 1.0},
    }
    
    base_intensity = modes.get(chosen_mode, {"intensity": 0.65})["intensity"]
    
    # 只在长时间运动中添加微小的自然波动
    if t > 60:  # 1分钟后才有波动
        fluctuation = 0.02 * math.sin(t * 0.1)  # 很小的波动
        return max(0.1, min(1.0, base_intensity + fluctuation))
    else:
        return base_intensity


def vo2_kinetics(P, athlete, current_vo2_fast, current_vo2_slow, dt=0.05):
    """
    VO2动力学模型
    
    参数:
        P: 当前功率
        athlete: Athlete对象
        current_vo2_fast: 当前快速VO2分量
        current_vo2_slow: 当前慢速VO2分量
        dt: 时间步长
    
    返回:
        (dVO2_fast, dVO2_slow): VO2变化量
    """
    VO2max = athlete.vo2max
    
    # 快速分量
    if P > 0.2:
        vo2_fast_ss = min(VO2max, 0.35 + 0.65 * (P / 1.0))
    else:
        vo2_fast_ss = 0.05
    
    tau_fast = 15.0
    dVO2_fast = (vo2_fast_ss - current_vo2_fast) / tau_fast
    
    # 慢速分量
    CP = athlete.cp
    if P > CP:
        vo2_slow_ss = min(VO2max - current_vo2_fast, 0.3 * (P - CP) / (1 - CP))
    else:
        vo2_slow_ss = 0.0
    
    tau_slow = 60.0
    dVO2_slow = (vo2_slow_ss - current_vo2_slow) / tau_slow
    
    return dVO2_fast * dt, dVO2_slow * dt


def pcr_kinetics(P, current_pcr, vo2_total, dt=0.05):
    """
    PCr动力学 - PCr从满值开始消耗
    
    参数:
        P: 当前功率
        current_pcr: 当前PCr水平
        vo2_total: 总VO2
        dt: 时间步长
    
    返回:
        dPCr: PCr变化量
    """
    # PCr消耗与功率成正比
    depletion_rate = 0.15 * P * current_pcr
    
    # PCr恢复与有氧能力相关
    recovery_rate = 0.08 * vo2_total * (1.0 - current_pcr)
    
    return (-depletion_rate + recovery_rate) * dt


def lactate_kinetics(P, CP, current_lac, current_pcr, vo2_total, dt=0.05):
    """
    乳酸动力学 - 科学的乳酸积累模型
    
    参数:
        P: 当前功率
        CP: 临界功率
        current_lac: 当前乳酸浓度
        current_pcr: 当前PCr水平
        vo2_total: 总VO2
        dt: 时间步长
    
    返回:
        dLac: 乳酸变化量
    """
    # 乳酸生成：高强度+PCr耗尽时大量产生
    if P > CP:
        # PCr消耗越多，乳酸生成越快
        lac_production = 0.6 * (P - CP) * (1.2 - current_pcr)
    elif P > 0.6:
        # 中高强度也会产生少量乳酸
        lac_production = 0.08 * (P - 0.6)
    else:
        lac_production = 0.0
    
    # 乳酸清除
    lac_clearance = 0.003 * current_lac * (0.5 + 0.5 * vo2_total)
    
    return (lac_production - lac_clearance) * dt


def atp_kinetics(P, current_atp, current_pcr, vo2_total, dt=0.05):
    """
    ATP动力学
    
    参数:
        P: 当前功率
        current_atp: 当前ATP水平
        current_pcr: 当前PCr水平
        vo2_total: 总VO2
        dt: 时间步长
    
    返回:
        dATP: ATP变化量
    """
    atp_consumption = 0.1 * P * current_atp
    atp_synthesis = 0.15 * (current_pcr + vo2_total) * (1.0 - current_atp)
    return (-atp_consumption + atp_synthesis) * dt


def w_prime_kinetics(P, CP, current_wrem, W_prime, vo2_total, dt=0.05):
    """
    W'平衡动力学
    
    参数:
        P: 当前功率
        CP: 临界功率
        current_wrem: 当前W'剩余
        W_prime: 总W'
        vo2_total: 总VO2
        dt: 时间步长
    
    返回:
        dWrem: W'变化量
    """
    if P > CP:
        w_consumption = (P - CP) * 0.03
        return -w_consumption * dt
    else:
        w_recovery = (W_prime - current_wrem) / 400.0 * (0.3 + 0.7 * vo2_total)
        return w_recovery * dt


def sim_step(state, athlete, interval_state, dt=0.05):
    """
    模拟步骤 - 科学的串联更新
    
    参数:
        state: 当前状态字典
        athlete: Athlete对象
        interval_state: 间歇训练状态
        dt: 时间步长
    
    返回:
        更新后的state
    """
    
    CP = athlete.cp
    W_prime = athlete.w_prime
    VO2max = athlete.vo2max
    
    # 1. 目标功率
    P_target = get_target_power(state["t"], athlete.mode, athlete, interval_state, dt)
    state["P_target"] = P_target
    
    # 2. 实际功率
    P_current = state["power"]
    dP = (P_target - P_current) / 1.5  # 神经肌肉响应
    P = P_current + dP * dt
    state["power"] = max(0.0, min(1.0, P))
    
    # 3. VO2动力学
    dVO2_fast, dVO2_slow = vo2_kinetics(P, athlete, state["VO2_fast"], state["VO2_slow"], dt)
    state["VO2_fast"] += dVO2_fast
    state["VO2_slow"] += dVO2_slow
    state["VO2_total"] = state["VO2_fast"] + state["VO2_slow"]
    
    # 4. PCr动力学
    dPCr = pcr_kinetics(P, state["PCr"], state["VO2_total"], dt)
    state["PCr"] += dPCr
    
    # 5. 乳酸动力学
    dLac = lactate_kinetics(P, CP, state["Lac"], state["PCr"], state["VO2_total"], dt)
    state["Lac"] += dLac
    
    # 6. ATP动力学
    dATP = atp_kinetics(P, state["ATP"], state["PCr"], state["VO2_total"], dt)
    state["ATP"] += dATP
    
    # 7. W'动力学
    dWrem = w_prime_kinetics(P, CP, state["Wrem"], W_prime, state["VO2_total"], dt)
    state["Wrem"] += dWrem
    
    state["t"] += dt
    
    # 8. 生理限制
    state["ATP"] = max(0.1, min(1.0, state["ATP"]))
    state["PCr"] = max(0.0, min(1.0, state["PCr"]))
    state["VO2_total"] = max(0.0, min(VO2max, state["VO2_total"]))
    state["VO2_fast"] = max(0.0, min(0.8, state["VO2_fast"]))
    state["VO2_slow"] = max(0.0, min(0.6, state["VO2_slow"]))
    state["Lac"] = max(0.0, min(15.0, state["Lac"]))
    state["Wrem"] = max(0.0, min(W_prime, state["Wrem"]))
    
    return state


def calculate_energy_contributions(state, athlete):
    """
    计算能量系统贡献 - 基于实际生理指标
    
    参数:
        state: 当前状态字典
        athlete: Athlete对象
    
    返回:
        (c_atp_cp, glyco_anaer, c_aero_sugar, c_aero_fat): 四个能量系统的贡献比例
    """
    t = state["t"]
    power = state["power"]
    CP = athlete.cp
    Lac = state["Lac"]
    PCr = state["PCr"]
    VO2_total = state["VO2_total"]
    
    # 1. ATP-CP系统：基于PCr消耗速率和时间窗口
    if t < 0.1:
        c_atp_cp = 0.0
    elif t < 3:
        # 0-3秒：ATP-CP系统主导
        pcr_used = 1.0 - PCr
        c_atp_cp = 0.9 * pcr_used if power > 0.7 else 0.5 * pcr_used
    elif t < 10:
        # 3-10秒：快速衰减
        pcr_used = 1.0 - PCr
        c_atp_cp = 0.6 * pcr_used * math.exp(-(t - 3) / 5)
    else:
        # 10秒后：基础水平
        c_atp_cp = 0.05 * (1.0 - PCr)
    
    # 2. 无氧糖酵解：基于乳酸积累
    if t < 0.1:
        glyco_anaer = 0.0
    elif t < 5:
        # 0-5秒：逐渐启动
        glyco_anaer = 0.1 * (t / 5.0)
    else:
        # 5秒后：主要基于乳酸浓度
        if Lac < 0.5:
            glyco_anaer = 0.1 + 0.05 * Lac
        else:
            glyco_anaer = min(0.8, 0.15 + 0.1 * Lac)
        
        # 如果功率持续高于CP，进一步增加
        if power > CP:
            glyco_anaer = min(0.85, glyco_anaer + 0.2 * (power - CP) * (1.0 - PCr))
    
    # 3. 有氧代谢(糖)：基于VO2
    if t < 0.1:
        c_aero_sugar = 0.0
    elif t < 30:
        c_aero_sugar = 0.5 * (t / 30.0) * VO2_total
    elif t < 120:
        c_aero_sugar = 0.5 * VO2_total
    else:
        c_aero_sugar = 0.45 * VO2_total
    
    # 4. 有氧代谢(脂肪)：需要较长时间
    if t < 60:
        c_aero_fat = 0.0
    elif t < 600:
        c_aero_fat = 0.15 * ((t - 60) / 540.0) * VO2_total
    elif t < 1800:
        c_aero_fat = 0.15 + 0.15 * ((t - 600) / 1200.0) * VO2_total
    else:
        c_aero_fat = 0.3 * VO2_total
    
    # 根据运动项目特征调整
    event = athlete.event
    if event == "100米":
        if t < 10:
            total = c_atp_cp + glyco_anaer + 0.03
            if total > 0:
                c_atp_cp = (c_atp_cp / total) * 0.55
                glyco_anaer = (glyco_anaer / total) * 0.42
            c_aero_sugar = 0.03
            c_aero_fat = 0.0
    elif event in ["200米", "400米"]:
        if t < 60:
            c_aero_fat = 0.0
            total = c_atp_cp + glyco_anaer + c_aero_sugar
            if total > 0:
                ratio_atp = c_atp_cp / total
                ratio_gly = glyco_anaer / total
                ratio_aer = c_aero_sugar / total
                c_atp_cp = ratio_atp * 0.9
                glyco_anaer = ratio_gly * 0.9
                c_aero_sugar = ratio_aer * 0.9 + 0.1
    elif event == "马拉松":
        if t > 300:
            c_atp_cp = min(c_atp_cp, 0.02)
            glyco_anaer = min(glyco_anaer, 0.08)
            c_aero_sugar = 0.5
            c_aero_fat = 0.4
    
    # 最终归一化
    vals = [
        max(0.0, min(1.0, c_atp_cp)),
        max(0.0, min(1.0, glyco_anaer)),
        max(0.0, min(1.0, c_aero_sugar)),
        max(0.0, min(1.0, c_aero_fat))
    ]
    
    total = sum(vals)
    if total > 0.001:
        vals = [v/total for v in vals]
    else:
        vals = [0.0, 0.0, 0.0, 0.0]
    
    return tuple(vals)