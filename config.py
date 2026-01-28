"""
UAV Flight Log Analyzer - 配置文件
定义检测阈值、参数边界、分析器配置等
"""

from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any, List


class Severity(Enum):
    """告警严重等级"""
    PASS = "PASS"           # 通过
    INFO = "INFO"           # 信息
    WARNING = "WARNING"     # 警告
    ERROR = "ERROR"         # 错误
    CRITICAL = "CRITICAL"   # 严重


@dataclass
class CheckResult:
    """单项检测结果"""
    analyzer: str           # 分析器名称
    check_name: str         # 检测项名称
    severity: Severity      # 严重等级
    message: str            # 描述信息
    value: float = None     # 实际值
    threshold: float = None # 阈值
    timestamp: float = None # 发生时间
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "analyzer": self.analyzer,
            "check": self.check_name,
            "status": self.severity.value,
            "message": self.message,
            "value": self.value,
            "threshold": self.threshold,
            "timestamp": self.timestamp
        }


# =============================================================================
# 检测阈值配置
# =============================================================================

THRESHOLDS = {
    # 振动分析阈值
    "vibration": {
        "accel_peak_to_peak_warning": 3.0,    # m/s², 加速度峰峰值警告阈值
        "accel_peak_to_peak_error": 5.0,      # m/s², 加速度峰峰值错误阈值
        "gyro_peak_to_peak_warning": 0.5,     # rad/s, 角速度峰峰值警告阈值
        "gyro_peak_to_peak_error": 1.0,       # rad/s, 角速度峰峰值错误阈值
    },
    
    # GPS分析阈值
    "gps": {
        "min_satellites_warning": 8,          # 卫星数警告阈值
        "min_satellites_error": 6,            # 卫星数错误阈值
        "hdop_warning": 1.5,                  # HDOP警告阈值
        "hdop_error": 2.5,                    # HDOP错误阈值
        "position_drift_warning": 2.0,        # m, 位置漂移警告阈值
        "position_drift_error": 5.0,          # m, 位置漂移错误阈值
    },
    
    # 电池分析阈值
    "battery": {
        "cell_voltage_warning": 3.5,          # V, 单节电压警告阈值
        "cell_voltage_error": 3.3,            # V, 单节电压错误阈值
        "cell_voltage_critical": 3.0,         # V, 单节电压严重阈值
        "voltage_drop_rate_warning": 0.1,     # V/s, 电压下降速率警告
        "current_spike_factor": 2.0,          # 电流突变倍数
    },
    
    # 控制系统分析阈值
    "control": {
        "attitude_error_warning": 5.0,        # deg, 姿态误差警告阈值
        "attitude_error_error": 10.0,         # deg, 姿态误差错误阈值
        "rate_error_warning": 10.0,           # deg/s, 角速度误差警告阈值
        "rate_error_error": 20.0,             # deg/s, 角速度误差错误阈值
        "control_saturation_threshold": 0.95, # 控制饱和阈值 (0-1)
    },
    
    # 传感器健康分析阈值
    "sensor": {
        "imu_temp_warning": 60.0,             # °C, IMU温度警告
        "imu_temp_error": 70.0,               # °C, IMU温度错误
        "baro_variance_warning": 10.0,        # m², 气压计方差警告
        "mag_interference_warning": 0.3,      # 磁力计干扰指数警告
        "sensor_timeout_ms": 500,             # ms, 传感器超时阈值
    },
    
    # 统计异常检测阈值
    "statistical": {
        "zscore_threshold": 3.0,              # Z-score异常阈值
        "window_size": 50,                    # 滑动窗口大小
        "iqr_factor": 1.5,                    # IQR异常因子
    },
}


# =============================================================================
# 参数边界配置 (用于参数有效性检查)
# =============================================================================

PARAMETER_BOUNDS = {
    "roll": (-180.0, 180.0),          # deg
    "pitch": (-90.0, 90.0),           # deg
    "yaw": (-180.0, 180.0),           # deg
    "roll_rate": (-500.0, 500.0),     # deg/s
    "pitch_rate": (-500.0, 500.0),    # deg/s
    "yaw_rate": (-200.0, 200.0),      # deg/s
    "altitude": (-100.0, 10000.0),    # m
    "airspeed": (0.0, 100.0),         # m/s
    "groundspeed": (0.0, 100.0),      # m/s
    "climb_rate": (-30.0, 30.0),      # m/s
    "throttle": (0.0, 1.0),           # 0-1
    "battery_voltage": (0.0, 60.0),   # V
    "battery_current": (0.0, 200.0),  # A
    "temperature": (-40.0, 85.0),     # °C
}


# =============================================================================
# 飞行评分配置
# =============================================================================

GRADE_CONFIG = {
    "weights": {
        Severity.CRITICAL: 100,
        Severity.ERROR: 30,
        Severity.WARNING: 10,
        Severity.INFO: 0,
        Severity.PASS: 0,
    },
    "grade_thresholds": {
        "A": 0,      # 总扣分 <= 0
        "B": 20,     # 总扣分 <= 20
        "C": 50,     # 总扣分 <= 50
        "D": 100,    # 总扣分 <= 100
        "F": float('inf'),  # 总扣分 > 100
    }
}


# =============================================================================
# 分析器启用配置
# =============================================================================

ENABLED_ANALYZERS = [
    "VibrationAnalyzer",
    "GPSAnalyzer",
    "BatteryAnalyzer",
    "ControlAnalyzer",
    "SensorAnalyzer",
]

ENABLED_ML_DETECTORS = [
    "StatisticalDetector",
    # "LSTMDetector",  # 需要训练模型,默认禁用
]


# =============================================================================
# 输出配置
# =============================================================================

OUTPUT_CONFIG = {
    "json_indent": 2,
    "html_template": "default",
    "include_plots": True,
    "timestamp_format": "%Y-%m-%d %H:%M:%S",
}
