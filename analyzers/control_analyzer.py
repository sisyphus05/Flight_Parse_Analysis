"""
控制系统分析器
检测姿态控制误差、控制饱和、响应异常等问题
"""

import numpy as np
import pandas as pd
from typing import List

from .base_analyzer import BaseAnalyzer
from config import CheckResult, Severity


class ControlAnalyzer(BaseAnalyzer):
    """
    控制系统分析器
    分析姿态控制性能,检测误差过大、振荡、饱和等问题
    """
    
    name = "ControlAnalyzer"
    description = "分析控制系统性能,检测姿态误差、控制饱和、振荡等"
    required_fields = ['roll', 'pitch']
    
    def analyze(self, data: pd.DataFrame) -> List[CheckResult]:
        """
        分析控制数据
        
        Args:
            data: 飞行数据DataFrame
            
        Returns:
            检测结果列表
        """
        self.results = []
        
        if not self.check_required_fields(data):
            self.results.append(self.create_result(
                check_name="data_availability",
                severity=Severity.ERROR,
                message="缺少姿态数据,无法进行控制分析"
            ))
            return self.results
        
        # 1. 姿态误差分析 (如果有期望值)
        if all(f in data.columns for f in ['roll_sp', 'pitch_sp']):
            self._check_attitude_error(data)
        
        # 2. 姿态范围检测
        self._check_attitude_range(data)
        
        # 3. 控制饱和检测 (如果有控制输出)
        if 'throttle' in data.columns:
            self._check_control_saturation(data)
        
        # 4. 姿态振荡检测
        self._check_attitude_oscillation(data)
        
        # 5. 角速度分析 (如果有)
        if all(f in data.columns for f in ['roll_rate', 'pitch_rate']):
            self._check_rate_response(data)
        
        return self.results
    
    def _check_attitude_error(self, data: pd.DataFrame):
        """检测姿态跟踪误差"""
        warning_thresh = self.get_threshold('control', 'attitude_error_warning', 5.0)
        error_thresh = self.get_threshold('control', 'attitude_error_error', 10.0)
        
        for axis in ['roll', 'pitch']:
            actual = data[axis].values
            setpoint = data[f'{axis}_sp'].values
            
            error = actual - setpoint
            
            max_error = np.max(np.abs(error))
            rms_error = self.rms(error)
            
            if max_error > error_thresh:
                # 找到最大误差时间
                max_idx = np.argmax(np.abs(error))
                max_time = data['timestamp'].iloc[max_idx]
                
                self.results.append(self.create_result(
                    check_name=f"{axis}_error",
                    severity=Severity.ERROR,
                    message=f"{axis.capitalize()}姿态误差过大: 最大{max_error:.1f}°, RMS={rms_error:.1f}°",
                    value=max_error,
                    threshold=error_thresh,
                    timestamp=max_time
                ))
            elif max_error > warning_thresh:
                self.results.append(self.create_result(
                    check_name=f"{axis}_error",
                    severity=Severity.WARNING,
                    message=f"{axis.capitalize()}姿态误差偏大: 最大{max_error:.1f}°",
                    value=max_error,
                    threshold=warning_thresh
                ))
            else:
                self.results.append(self.create_result(
                    check_name=f"{axis}_error",
                    severity=Severity.PASS,
                    message=f"{axis.capitalize()}姿态跟踪良好: RMS误差{rms_error:.1f}°",
                    value=rms_error
                ))
    
    def _check_attitude_range(self, data: pd.DataFrame):
        """检测姿态范围"""
        for axis in ['roll', 'pitch']:
            values = data[axis].values
            
            max_val = np.max(np.abs(values))
            
            # 倾斜角超过30度通常是异常
            if max_val > 45:
                self.results.append(self.create_result(
                    check_name=f"{axis}_range",
                    severity=Severity.ERROR,
                    message=f"{axis.capitalize()}角度异常: 达到{max_val:.1f}°",
                    value=max_val,
                    threshold=45
                ))
            elif max_val > 30:
                self.results.append(self.create_result(
                    check_name=f"{axis}_range",
                    severity=Severity.WARNING,
                    message=f"{axis.capitalize()}角度偏大: 达到{max_val:.1f}°",
                    value=max_val,
                    threshold=30
                ))
    
    def _check_control_saturation(self, data: pd.DataFrame):
        """检测控制饱和"""
        saturation_thresh = self.get_threshold('control', 'control_saturation_threshold', 0.95)
        
        throttle = data['throttle'].values
        
        # 检测油门饱和
        high_throttle_mask = throttle > saturation_thresh
        saturation_ratio = np.sum(high_throttle_mask) / len(throttle)
        
        if saturation_ratio > 0.1:  # 超过10%时间饱和
            # 找到饱和时段
            segments = self.find_sustained_condition(high_throttle_mask, min_duration=25)
            
            if segments:
                start_time = data['timestamp'].iloc[segments[0][0]]
                
                self.results.append(self.create_result(
                    check_name="throttle_saturation",
                    severity=Severity.WARNING,
                    message=f"油门饱和: {saturation_ratio*100:.1f}%时间接近满油门",
                    value=saturation_ratio,
                    threshold=0.1,
                    timestamp=start_time
                ))
        else:
            self.results.append(self.create_result(
                check_name="throttle_saturation",
                severity=Severity.PASS,
                message=f"油门余量充足: 平均{np.mean(throttle)*100:.0f}%"
            ))
        
        # 检测低油门
        low_throttle_mask = throttle < 0.2
        if np.sum(low_throttle_mask) > 0.1 * len(throttle):
            self.results.append(self.create_result(
                check_name="low_throttle",
                severity=Severity.INFO,
                message="存在较长时间低油门状态"
            ))
    
    def _check_attitude_oscillation(self, data: pd.DataFrame):
        """检测姿态振荡"""
        for axis in ['roll', 'pitch']:
            values = data[axis].values
            
            # 使用差分检测振荡
            diff = np.diff(values)
            
            # 计算过零点次数 (符号变化)
            sign_changes = np.sum(np.abs(np.diff(np.sign(diff))) > 0)
            
            # 计算振荡频率估计
            duration = data['timestamp'].iloc[-1] - data['timestamp'].iloc[0]
            if duration > 0:
                oscillation_freq = sign_changes / (2 * duration)  # Hz
                
                # 高频振荡 (>2Hz) 可能表示PID调参问题
                if oscillation_freq > 2.0:
                    self.results.append(self.create_result(
                        check_name=f"{axis}_oscillation",
                        severity=Severity.WARNING,
                        message=f"{axis.capitalize()}存在高频振荡: ~{oscillation_freq:.1f}Hz",
                        value=oscillation_freq,
                        threshold=2.0
                    ))
    
    def _check_rate_response(self, data: pd.DataFrame):
        """检测角速度响应"""
        warning_thresh = self.get_threshold('control', 'rate_error_warning', 10.0)
        
        for axis in ['roll', 'pitch']:
            rate = data[f'{axis}_rate'].values
            
            max_rate = np.max(np.abs(rate))
            rms_rate = self.rms(rate)
            
            # 角速度过大可能表示失控
            if max_rate > 100:  # deg/s
                self.results.append(self.create_result(
                    check_name=f"{axis}_rate_max",
                    severity=Severity.WARNING,
                    message=f"{axis.capitalize()}角速度峰值较高: {max_rate:.1f}°/s",
                    value=max_rate,
                    threshold=100
                ))
        
        # 综合评估
        self.results.append(self.create_result(
            check_name="rate_stability",
            severity=Severity.PASS,
            message=f"角速度RMS - Roll: {self.rms(data['roll_rate']):.1f}°/s, Pitch: {self.rms(data['pitch_rate']):.1f}°/s"
        ))
