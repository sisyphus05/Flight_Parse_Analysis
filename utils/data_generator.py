"""
模拟飞行数据生成器
用于在没有真实日志时测试分析系统
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class AnomalyConfig:
    """异常配置"""
    name: str
    start_time: float      # 开始时间(秒)
    duration: float        # 持续时间(秒)
    parameters: Dict       # 异常参数


class FlightDataGenerator:
    """
    飞行数据生成器
    可以生成正常飞行数据和各种异常场景
    """
    
    def __init__(self, 
                 duration: float = 300.0,      # 飞行时长(秒)
                 sample_rate: float = 50.0,    # 采样率(Hz)
                 seed: int = 42):
        """
        初始化生成器
        
        Args:
            duration: 飞行时长(秒)
            sample_rate: 采样率(Hz)
            seed: 随机种子
        """
        self.duration = duration
        self.sample_rate = sample_rate
        self.dt = 1.0 / sample_rate
        self.seed = seed
        np.random.seed(seed)
        
        # 时间序列
        self.n_samples = int(duration * sample_rate)
        self.time = np.linspace(0, duration, self.n_samples)
        
        # 异常列表
        self.anomalies: List[AnomalyConfig] = []
        
    def add_anomaly(self, anomaly: AnomalyConfig):
        """添加异常配置"""
        self.anomalies.append(anomaly)
        
    def generate(self, include_anomalies: bool = True) -> pd.DataFrame:
        """
        生成飞行数据
        
        Args:
            include_anomalies: 是否包含异常
            
        Returns:
            包含所有飞行参数的DataFrame
        """
        data = {
            'timestamp': self.time,
        }
        
        # 生成各类传感器数据
        data.update(self._generate_imu_data())
        data.update(self._generate_gps_data())
        data.update(self._generate_attitude_data())
        data.update(self._generate_control_data())
        data.update(self._generate_battery_data())
        data.update(self._generate_motor_data())
        
        df = pd.DataFrame(data)
        
        # 注入异常
        if include_anomalies:
            df = self._inject_anomalies(df)
            
        return df
    
    def _generate_imu_data(self) -> Dict[str, np.ndarray]:
        """生成IMU数据"""
        # 基础噪声
        noise_accel = 0.3  # m/s²
        noise_gyro = 0.02  # rad/s
        
        # 加速度计 (正常悬停约为 [0, 0, 9.81])
        accel_x = np.random.normal(0, noise_accel, self.n_samples)
        accel_y = np.random.normal(0, noise_accel, self.n_samples)
        accel_z = np.random.normal(9.81, noise_accel, self.n_samples)
        
        # 陀螺仪 (正常悬停约为 0)
        gyro_x = np.random.normal(0, noise_gyro, self.n_samples)
        gyro_y = np.random.normal(0, noise_gyro, self.n_samples)
        gyro_z = np.random.normal(0, noise_gyro, self.n_samples)
        
        # IMU温度
        temp_base = 45.0
        temp_drift = 10.0 * (self.time / self.duration)  # 温度随时间上升
        temp_noise = np.random.normal(0, 0.5, self.n_samples)
        imu_temp = temp_base + temp_drift + temp_noise
        
        return {
            'accel_x': accel_x,
            'accel_y': accel_y,
            'accel_z': accel_z,
            'gyro_x': gyro_x,
            'gyro_y': gyro_y,
            'gyro_z': gyro_z,
            'imu_temp': imu_temp,
        }
    
    def _generate_gps_data(self) -> Dict[str, np.ndarray]:
        """生成GPS数据"""
        # 基础位置 (模拟悬停)
        lat_base = 31.2304  # 上海
        lon_base = 121.4737
        alt_base = 50.0     # 50米高度
        
        # 位置漂移噪声
        lat = lat_base + np.random.normal(0, 1e-6, self.n_samples)
        lon = lon_base + np.random.normal(0, 1e-6, self.n_samples)
        alt_gps = alt_base + np.random.normal(0, 0.5, self.n_samples)
        
        # GPS质量指标
        satellites = np.clip(
            np.random.normal(12, 2, self.n_samples).astype(int),
            4, 20
        )
        hdop = np.clip(np.random.normal(1.0, 0.2, self.n_samples), 0.5, 5.0)
        
        # 地速
        groundspeed = np.clip(
            np.random.normal(0.5, 0.2, self.n_samples),
            0, 5
        )
        
        return {
            'lat': lat,
            'lon': lon,
            'alt_gps': alt_gps,
            'satellites': satellites,
            'hdop': hdop,
            'groundspeed': groundspeed,
        }
    
    def _generate_attitude_data(self) -> Dict[str, np.ndarray]:
        """生成姿态数据"""
        # 期望姿态 (悬停时约为0)
        roll_sp = np.zeros(self.n_samples)
        pitch_sp = np.zeros(self.n_samples)
        yaw_sp = np.zeros(self.n_samples)
        
        # 实际姿态 (有小幅波动)
        roll = roll_sp + np.random.normal(0, 1.0, self.n_samples)
        pitch = pitch_sp + np.random.normal(0, 1.0, self.n_samples)
        yaw = yaw_sp + np.cumsum(np.random.normal(0, 0.01, self.n_samples))
        
        # 角速度
        roll_rate = np.random.normal(0, 2.0, self.n_samples)
        pitch_rate = np.random.normal(0, 2.0, self.n_samples)
        yaw_rate = np.random.normal(0, 1.0, self.n_samples)
        
        return {
            'roll': roll,
            'pitch': pitch,
            'yaw': yaw,
            'roll_sp': roll_sp,
            'pitch_sp': pitch_sp,
            'yaw_sp': yaw_sp,
            'roll_rate': roll_rate,
            'pitch_rate': pitch_rate,
            'yaw_rate': yaw_rate,
        }
    
    def _generate_control_data(self) -> Dict[str, np.ndarray]:
        """生成控制数据"""
        # 油门 (悬停约50%)
        throttle = np.clip(
            np.random.normal(0.5, 0.05, self.n_samples),
            0, 1
        )
        
        # 控制输出
        roll_out = np.random.normal(0, 0.1, self.n_samples)
        pitch_out = np.random.normal(0, 0.1, self.n_samples)
        yaw_out = np.random.normal(0, 0.05, self.n_samples)
        
        return {
            'throttle': throttle,
            'roll_out': roll_out,
            'pitch_out': pitch_out,
            'yaw_out': yaw_out,
        }
    
    def _generate_battery_data(self) -> Dict[str, np.ndarray]:
        """生成电池数据"""
        # 电池电压 (4S电池,逐渐下降)
        n_cells = 4
        cell_voltage_start = 4.0
        cell_voltage_end = 3.6
        voltage_drop = (cell_voltage_start - cell_voltage_end) * (self.time / self.duration)
        cell_voltage = cell_voltage_start - voltage_drop + np.random.normal(0, 0.02, self.n_samples)
        
        battery_voltage = cell_voltage * n_cells
        
        # 电流 (悬停约15A)
        battery_current = np.clip(
            np.random.normal(15, 2, self.n_samples),
            0, 50
        )
        
        # 电量
        consumed_mah = np.cumsum(battery_current * self.dt / 3.6)  # mAh
        battery_remaining = np.clip(100 - consumed_mah / 50, 0, 100)  # 假设5000mAh电池
        
        return {
            'battery_voltage': battery_voltage,
            'battery_current': battery_current,
            'battery_remaining': battery_remaining,
            'cell_voltage': cell_voltage,
        }
    
    def _generate_motor_data(self) -> Dict[str, np.ndarray]:
        """生成电机数据 (四旋翼)"""
        base_pwm = 1500  # 悬停PWM
        
        motor_data = {}
        for i in range(4):
            pwm = np.clip(
                np.random.normal(base_pwm, 30, self.n_samples),
                1000, 2000
            )
            motor_data[f'motor_{i+1}_pwm'] = pwm
            
        return motor_data
    
    def _inject_anomalies(self, df: pd.DataFrame) -> pd.DataFrame:
        """注入异常到数据中"""
        df = df.copy()
        
        for anomaly in self.anomalies:
            mask = (df['timestamp'] >= anomaly.start_time) & \
                   (df['timestamp'] < anomaly.start_time + anomaly.duration)
            
            if anomaly.name == "high_vibration":
                # 高振动异常
                amplitude = anomaly.parameters.get('amplitude', 5.0)
                df.loc[mask, 'accel_x'] += np.random.normal(0, amplitude, mask.sum())
                df.loc[mask, 'accel_y'] += np.random.normal(0, amplitude, mask.sum())
                df.loc[mask, 'accel_z'] += np.random.normal(0, amplitude, mask.sum())
                
            elif anomaly.name == "gps_glitch":
                # GPS信号异常
                df.loc[mask, 'satellites'] = anomaly.parameters.get('satellites', 4)
                df.loc[mask, 'hdop'] = anomaly.parameters.get('hdop', 4.0)
                # 位置跳变
                jump = anomaly.parameters.get('position_jump', 10.0)
                df.loc[mask, 'lat'] += jump * 1e-5
                
            elif anomaly.name == "battery_drop":
                # 电压骤降
                drop = anomaly.parameters.get('voltage_drop', 1.0)
                df.loc[mask, 'battery_voltage'] -= drop
                df.loc[mask, 'cell_voltage'] -= drop / 4
                
            elif anomaly.name == "attitude_oscillation":
                # 姿态振荡
                freq = anomaly.parameters.get('frequency', 2.0)
                amplitude = anomaly.parameters.get('amplitude', 15.0)
                t_local = df.loc[mask, 'timestamp'].values - anomaly.start_time
                df.loc[mask, 'roll'] += amplitude * np.sin(2 * np.pi * freq * t_local)
                df.loc[mask, 'pitch'] += amplitude * np.sin(2 * np.pi * freq * t_local + np.pi/4)
                
            elif anomaly.name == "motor_failure":
                # 电机故障
                motor_id = anomaly.parameters.get('motor_id', 1)
                df.loc[mask, f'motor_{motor_id}_pwm'] = 1000  # 电机停转
                # 其他电机补偿
                for i in range(1, 5):
                    if i != motor_id:
                        df.loc[mask, f'motor_{i}_pwm'] += 100
                        
            elif anomaly.name == "high_temperature":
                # 温度过高
                temp_increase = anomaly.parameters.get('temp_increase', 30.0)
                df.loc[mask, 'imu_temp'] += temp_increase
                
            elif anomaly.name == "control_saturation":
                # 控制饱和
                df.loc[mask, 'throttle'] = 0.98
                df.loc[mask, 'roll_out'] = 0.95
                
        return df
    
    @staticmethod
    def create_demo_data() -> pd.DataFrame:
        """
        创建包含多种异常的演示数据
        
        Returns:
            带有典型异常的飞行数据
        """
        generator = FlightDataGenerator(duration=300.0, sample_rate=50.0)
        
        # 添加各种异常场景
        
        # 1. 高振动 (60-80秒)
        generator.add_anomaly(AnomalyConfig(
            name="high_vibration",
            start_time=60.0,
            duration=20.0,
            parameters={'amplitude': 4.0}
        ))
        
        # 2. GPS信号不良 (120-140秒)
        generator.add_anomaly(AnomalyConfig(
            name="gps_glitch",
            start_time=120.0,
            duration=20.0,
            parameters={'satellites': 5, 'hdop': 3.5, 'position_jump': 5.0}
        ))
        
        # 3. 电压骤降 (180-185秒)
        generator.add_anomaly(AnomalyConfig(
            name="battery_drop",
            start_time=180.0,
            duration=5.0,
            parameters={'voltage_drop': 0.8}
        ))
        
        # 4. 姿态振荡 (220-240秒)
        generator.add_anomaly(AnomalyConfig(
            name="attitude_oscillation",
            start_time=220.0,
            duration=20.0,
            parameters={'frequency': 1.5, 'amplitude': 12.0}
        ))
        
        # 5. 温度过高 (260-280秒)
        generator.add_anomaly(AnomalyConfig(
            name="high_temperature",
            start_time=260.0,
            duration=20.0,
            parameters={'temp_increase': 25.0}
        ))
        
        return generator.generate(include_anomalies=True)


# 测试代码
if __name__ == "__main__":
    # 生成演示数据
    df = FlightDataGenerator.create_demo_data()
    print(f"生成数据: {len(df)} 个样本")
    print(f"列名: {list(df.columns)}")
    print(f"\n数据统计:")
    print(df.describe())
    
    # 保存为CSV
    df.to_csv("sample_flight_data.csv", index=False)
    print("\n数据已保存到 sample_flight_data.csv")
