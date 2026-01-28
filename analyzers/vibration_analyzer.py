"""
振动分析器
检测IMU加速度和角速度的振动水平
"""

import numpy as np
import pandas as pd
from typing import List

from .base_analyzer import BaseAnalyzer
from config import CheckResult, Severity


class VibrationAnalyzer(BaseAnalyzer):
    """
    振动分析器
    分析加速度计和陀螺仪数据,检测异常振动
    """
    
    name = "VibrationAnalyzer"
    description = "分析IMU振动水平,检测机架共振、螺旋桨不平衡等问题"
    required_fields = ['accel_x', 'accel_y', 'accel_z']
    
    def analyze(self, data: pd.DataFrame) -> List[CheckResult]:
        """
        分析振动数据
        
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
                message="缺少加速度计数据,无法进行振动分析"
            ))
            return self.results
        
        # 1. 整体振动水平检测
        self._check_overall_vibration(data)
        
        # 2. 各轴振动检测
        self._check_axis_vibration(data)
        
        # 3. 振动突变检测
        self._check_vibration_spikes(data)
        
        # 4. 陀螺仪振动检测 (如果有数据)
        if all(f in data.columns for f in ['gyro_x', 'gyro_y', 'gyro_z']):
            self._check_gyro_vibration(data)
        
        return self.results
    
    def _check_overall_vibration(self, data: pd.DataFrame):
        """检测整体振动水平"""
        # 计算合加速度
        accel_mag = np.sqrt(
            data['accel_x']**2 + 
            data['accel_y']**2 + 
            data['accel_z']**2
        )
        
        # 移除重力加速度的影响,计算振动分量
        accel_vibration = accel_mag - 9.81
        
        # 计算振动RMS
        vibration_rms = self.rms(accel_vibration)
        
        warning_thresh = self.get_threshold('vibration', 'accel_peak_to_peak_warning', 3.0)
        error_thresh = self.get_threshold('vibration', 'accel_peak_to_peak_error', 5.0)
        
        if vibration_rms > error_thresh:
            severity = Severity.ERROR
            message = f"振动水平严重偏高: RMS = {vibration_rms:.2f} m/s²"
        elif vibration_rms > warning_thresh:
            severity = Severity.WARNING
            message = f"振动水平偏高: RMS = {vibration_rms:.2f} m/s²"
        else:
            severity = Severity.PASS
            message = f"振动水平正常: RMS = {vibration_rms:.2f} m/s²"
            
        self.results.append(self.create_result(
            check_name="overall_vibration",
            severity=severity,
            message=message,
            value=vibration_rms,
            threshold=warning_thresh
        ))
    
    def _check_axis_vibration(self, data: pd.DataFrame):
        """检测各轴振动"""
        axes = ['x', 'y', 'z']
        warning_thresh = self.get_threshold('vibration', 'accel_peak_to_peak_warning', 3.0)
        
        for axis in axes:
            col = f'accel_{axis}'
            
            # 计算峰峰值
            p2p = self.peak_to_peak(data[col].values)
            
            if axis == 'z':
                # Z轴需要减去重力
                centered = data[col].values - 9.81
                p2p = self.peak_to_peak(centered)
            
            if p2p > warning_thresh:
                self.results.append(self.create_result(
                    check_name=f"vibration_axis_{axis}",
                    severity=Severity.WARNING,
                    message=f"{axis.upper()}轴振动偏高: 峰峰值 = {p2p:.2f} m/s²",
                    value=p2p,
                    threshold=warning_thresh
                ))
    
    def _check_vibration_spikes(self, data: pd.DataFrame):
        """检测振动突变"""
        # 使用滑动窗口检测突变
        window_size = 50  # 1秒窗口(假设50Hz采样率)
        
        for axis in ['x', 'y', 'z']:
            col = f'accel_{axis}'
            values = data[col].values
            
            if axis == 'z':
                values = values - 9.81  # 去除重力
            
            # 计算滑动标准差
            if len(values) > window_size:
                rolling_std = self.moving_std(values, window_size)
                
                # 检测标准差突变
                spikes = self.detect_spikes(rolling_std, threshold_factor=3.0)
                
                if len(spikes) > 5:  # 超过5次突变
                    # 找到最严重的突变时间
                    max_spike_idx = spikes[np.argmax(rolling_std[spikes])]
                    spike_time = data['timestamp'].iloc[max_spike_idx + window_size//2]
                    
                    self.results.append(self.create_result(
                        check_name=f"vibration_spike_{axis}",
                        severity=Severity.WARNING,
                        message=f"{axis.upper()}轴检测到{len(spikes)}次振动突变",
                        value=len(spikes),
                        timestamp=spike_time
                    ))
    
    def _check_gyro_vibration(self, data: pd.DataFrame):
        """检测陀螺仪振动"""
        warning_thresh = self.get_threshold('vibration', 'gyro_peak_to_peak_warning', 0.5)
        
        # 计算角速度合量
        gyro_mag = np.sqrt(
            data['gyro_x']**2 + 
            data['gyro_y']**2 + 
            data['gyro_z']**2
        )
        
        gyro_rms = self.rms(gyro_mag)
        
        if gyro_rms > warning_thresh:
            self.results.append(self.create_result(
                check_name="gyro_vibration",
                severity=Severity.WARNING,
                message=f"陀螺仪振动偏高: RMS = {gyro_rms:.3f} rad/s",
                value=gyro_rms,
                threshold=warning_thresh
            ))
        else:
            self.results.append(self.create_result(
                check_name="gyro_vibration",
                severity=Severity.PASS,
                message=f"陀螺仪振动正常: RMS = {gyro_rms:.3f} rad/s",
                value=gyro_rms
            ))
