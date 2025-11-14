"""
运动员类定义
管理运动员的所有属性和参数
"""

class Athlete:
    """运动员类 - 管理运动员的生理参数和运动状态"""
    
    def __init__(self):
        """初始化运动员属性"""
        # 基础生理参数
        self.weight = 70.0  # 体重(kg)
        self.vo2max = 1.0  # 最大摄氧量
        self.pmax = 1.0  # 最大功率
        self.cp = 0.6  # 临界功率
        self.w_prime = 0.2  # 无氧储备
        
        # 运动设置
        self.duration = 10.0  # 运动时间(分钟)
        self.mode = "节奏跑"  # 运动类型
        self.event = "自定义"  # 运动项目
        
        # 实时生理状态
        self.state = {
            "t": 0.0,  # 时间
            "ATP": 1.0,  # ATP水平
            "PCr": 1.0,  # 磷酸肌酸储备(从满值开始)
            "VO2_fast": 0.0,  # 快速VO2分量
            "VO2_slow": 0.0,  # 慢速VO2分量
            "VO2_total": 0.0,  # 总VO2
            "Lac": 0.0,  # 乳酸浓度
            "Wrem": 0.2,  # W'剩余
            "power": 0.0,  # 当前功率
            "P_target": 0.0,  # 目标功率
        }
        
        # 间歇训练状态
        self.interval_state = {
            "index": 0,
            "elapsed": 0.0
        }
    
    def get_params_dict(self):
        """返回运动员参数字典(用于兼容原代码)"""
        return {
            "体重(kg)": self.weight,
            "最大摄氧量(VO2max)": self.vo2max,
            "最大功率(Pmax)": self.pmax,
            "临界功率(CP)": self.cp,
            "无氧储备(W')": self.w_prime,
            "运动时间(min)": self.duration,
            "运动类型": self.mode,
            "运动项目": self.event,
        }
    
    def set_from_dict(self, params_dict):
        """从字典设置运动员参数"""
        self.weight = params_dict.get("体重(kg)", self.weight)
        self.vo2max = params_dict.get("最大摄氧量(VO2max)", self.vo2max)
        self.pmax = params_dict.get("最大功率(Pmax)", self.pmax)
        self.cp = params_dict.get("临界功率(CP)", self.cp)
        self.w_prime = params_dict.get("无氧储备(W')", self.w_prime)
        self.duration = params_dict.get("运动时间(min)", self.duration)
        self.mode = params_dict.get("运动类型", self.mode)
        self.event = params_dict.get("运动项目", self.event)
        
        # 更新状态中的W'剩余
        self.state["Wrem"] = self.w_prime
    
    def reset_state(self):
        """重置运动员状态"""
        self.state = {
            "t": 0.0,
            "ATP": 1.0,
            "PCr": 1.0,
            "VO2_fast": 0.0,
            "VO2_slow": 0.0,
            "VO2_total": 0.0,
            "Lac": 0.0,
            "Wrem": self.w_prime,
            "power": 0.0,
            "P_target": 0.0,
        }
        self.interval_state = {"index": 0, "elapsed": 0.0}
    
    def set_event_params(self, event_name):
        """根据运动项目设置参数"""
        self.event = event_name
        
        event_params = {
            "100米": {
                "临界功率(CP)": 0.85,
                "无氧储备(W')": 0.15,
                "最大功率(Pmax)": 1.0,
                "最大摄氧量(VO2max)": 0.9,
                "运动时间(min)": 0.2
            },
            "200米": {
                "临界功率(CP)": 0.80,
                "无氧储备(W')": 0.18,
                "最大功率(Pmax)": 0.98,
                "最大摄氧量(VO2max)": 0.85,
                "运动时间(min)": 0.4
            },
            "400米": {
                "临界功率(CP)": 0.75,
                "无氧储备(W')": 0.22,
                "最大功率(Pmax)": 0.95,
                "最大摄氧量(VO2max)": 0.8,
                "运动时间(min)": 0.92
            },
            "800米": {
                "临界功率(CP)": 0.70,
                "无氧储备(W')": 0.25,
                "最大功率(Pmax)": 0.9,
                "最大摄氧量(VO2max)": 0.85,
                "运动时间(min)": 2.0
            },
            "1500米": {
                "临界功率(CP)": 0.65,
                "无氧储备(W')": 0.28,
                "最大功率(Pmax)": 0.85,
                "最大摄氧量(VO2max)": 0.9,
                "运动时间(min)": 4.0
            },
            "5000米": {
                "临界功率(CP)": 0.60,
                "无氧储备(W')": 0.32,
                "最大功率(Pmax)": 0.8,
                "最大摄氧量(VO2max)": 0.95,
                "运动时间(min)": 15.0
            },
            "马拉松": {
                "临界功率(CP)": 0.55,
                "无氧储备(W')": 0.35,
                "最大功率(Pmax)": 0.75,
                "最大摄氧量(VO2max)": 1.0,
                "运动时间(min)": 180.0
            },
            "110米栏": {
                "临界功率(CP)": 0.82,
                "无氧储备(W')": 0.17,
                "最大功率(Pmax)": 0.98,
                "最大摄氧量(VO2max)": 0.88,
                "运动时间(min)": 0.25
            },
            "400米栏": {
                "临界功率(CP)": 0.72,
                "无氧储备(W')": 0.24,
                "最大功率(Pmax)": 0.92,
                "最大摄氧量(VO2max)": 0.82,
                "运动时间(min)": 0.83
            }
        }
        
        if event_name in event_params:
            params = event_params[event_name]
            self.cp = params["临界功率(CP)"]
            self.w_prime = params["无氧储备(W')"]
            self.pmax = params["最大功率(Pmax)"]
            self.vo2max = params["最大摄氧量(VO2max)"]
            self.duration = params["运动时间(min)"]
            
            # 更新状态中的W'剩余
            self.state["Wrem"] = self.w_prime
    
    def get_event_options(self):
        """返回可选运动项目列表"""
        return ["自定义", "100米", "200米", "400米", "800米", "1500米", 
                "5000米", "马拉松", "110米栏", "400米栏"]
    
    def get_mode_options(self):
        """返回可选运动类型列表"""
        return ["恢复跑", "轻松跑", "节奏跑", "阈值跑", "冲刺"]