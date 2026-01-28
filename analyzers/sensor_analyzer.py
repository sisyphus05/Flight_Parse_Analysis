"""
传感器健康分析器
检测传感器温度、数据有效性、一致性等问题
"""

import numpy as np
import pandas as pd
from typing import List

from .base_analyzer import BaseAnalyzer
from config import CheckResult, Severity


class SensorAnalyzer(BaseAnalyzer):
    """
    传感器健康分析器
    分析传感器数据质量,检测温度异常、数据丢失、一致性问题等
    """
    
    name = "SensorAnalyzer"
    description = "分析传感器健康状态,检测温度异常、数据有效性等"
    required_fields = []  # 可选字段,根据可用数据进行分析
    
    def analyze(self, data: pd.DataFrame) -> List[CheckResult]:
        """
        分析传感器数据
        
        Args:
            data: 飞行数据DataFrame
            
        Returns:
            检测结果列表
        """
        self.results = []
        
        # 1. IMU温度检测 (如果有)
        if 'imu_temp' in data.columns:
            self._check_imu_temperature(data)
        
        # 2. 数据完整性检测
        self._check_data_integrity(data)
        
        # 3. 数据有效性检测 (NaN, Inf)
        self._check_data_validity(data)
        
        # 4. 采样率一致性检测
        if 'timestamp' in data.columns:
            self._check_sample_rate(data)
        
        # 5. 传感器一致性检测 (多IMU)
        self._check_sensor_consistency(data)
        
        return self.results
    
    def _check_imu_temperature(self, data: pd.DataFrame):
        """检测IMU温度"""
        temp = data['imu_temp'].values
        
        max_temp = np.max(temp)
        min_temp = np.min(temp)
        mean_temp = np.mean(temp)
        
        warning_thresh = self.get_threshold('sensor', 'imu_temp_warning', 60.0)
        error_thresh = self.get_threshold('sensor', 'imu_temp_error', 70.0)
        
        if max_temp > error_thresh:
            # 找到最高温度时间
            max_idx = np.argmax(temp)
            max_time = data['timestamp'].iloc[max_idx]
            
            self.results.append(self.create_result(
                check_name="imu_temperature",
                severity=Severity.ERROR,
                message=f"IMU温度过高! 最高{max_temp:.1f}°C",
                value=max_temp,
                threshold=error_thresh,
                timestamp=max_time
            ))
        elif max_temp > warning_thresh:
            self.results.append(self.create_result(
                check_name="imu_temperature",
                severity=Severity.WARNING,
                message=f"IMU温度偏高: 最高{max_temp:.1f}°C",
                value=max_temp,
                threshold=warning_thresh
            ))
        else:
            self.results.append(self.create_result(
                check_name="imu_temperature",
                severity=Severity.PASS,
                message=f"IMU温度正常: {min_temp:.1f}~{max_temp:.1f}°C",
                value=mean_temp
            ))
        
        # 检测温度变化速率
        if len(temp) > 1:
            temp_rate = np.diff(temp) / np.diff(data['timestamp'].values)
            max_rate = np.max(np.abs(temp_rate))
            
            if max_rate > 1.0:  # 1°C/s
                self.results.append(self.create_result(
                    check_name="imu_temp_rate",
                    severity=Severity.INFO,
                    message=f"IMU温度变化较快: 最大{max_rate:.2f}°C/s",
                    value=max_rate
                ))
    
    def _check_data_integrity(self, data: pd.DataFrame):
        """检测数据完整性"""
        total_samples = len(data)
        
        # 检查各列的数据完整率
        missing_report = []
        
        for col in data.columns:
            missing = data[col].isna().sum()
            if missing > 0:
                missing_ratio = missing / total_samples
                missing_report.append(f"{col}: {missing_ratio*100:.1f}%")
        
        if missing_report:
            self.results.append(self.create_result(
                check_name="data_integrity",
                severity=Severity.WARNING,
                message=f"存在缺失数据: {', '.join(missing_report[:5])}",
                value=len(missing_report)
            ))
        else:
            self.results.append(self.create_result(
                check_name="data_integrity",
                severity=Severity.PASS,
                message=f"数据完整: {total_samples}个样本"
            ))
    
    def _check_data_validity(self, data: pd.DataFrame):
        """检测数据有效性"""
        invalid_cols = []
        
        for col in data.select_dtypes(include=[np.number]).columns:
            # 检查无穷大
            inf_count = np.sum(np.isinf(data[col].values))
            if inf_count > 0:
                invalid_cols.append(f"{col}(Inf:{inf_count})")
                
            # 检查异常值 (超出合理范围)
            values = data[col].dropna().values
            if len(values) > 0:
                q1, q3 = np.percentile(values, [25, 75])
                iqr = q3 - q1
                outliers = np.sum((values < q1 - 3*iqr) | (values > q3 + 3*iqr))
                
                if outliers > 0.01 * len(values):  # 超过1%是异常值
                    invalid_cols.append(f"{col}(outliers:{outliers})")
        
        if invalid_cols:
            self.results.append(self.create_result(
                check_name="data_validity",
                severity=Severity.WARNING,
                message=f"存在异常数据: {', '.join(invalid_cols[:3])}",
                value=len(invalid_cols)
            ))
        else:
            self.results.append(self.create_result(
                check_name="data_validity",
                severity=Severity.PASS,
                message="数据有效性检查通过"
            ))
    
    def _check_sample_rate(self, data: pd.DataFrame):
        """检测采样率一致性"""
        timestamps = data['timestamp'].values
        
        if len(timestamps) < 2:
            return
            
        dt = np.diff(timestamps)
        
        mean_dt = np.mean(dt)
        std_dt = np.std(dt)
        
        if mean_dt > 0:
            sample_rate = 1.0 / mean_dt
            
            # 检测采样间隔异常
            timeout_thresh = self.get_threshold('sensor', 'sensor_timeout_ms', 500) / 1000
            gaps = np.where(dt > timeout_thresh)[0]
            
            if len(gaps) > 0:
                max_gap = np.max(dt)
                max_gap_time = timestamps[gaps[0]]
                
                self.results.append(self.create_result(
                    check_name="sample_gaps",
                    severity=Severity.WARNING,
                    message=f"检测到{len(gaps)}个采样间隙,最大{max_gap*1000:.0f}ms",
                    value=len(gaps),
                    threshold=0,
                    timestamp=max_gap_time
                ))
            
            # 检测采样率抖动
            cv = std_dt / mean_dt  # 变异系数
            if cv > 0.1:
                self.results.append(self.create_result(
                    check_name="sample_jitter",
                    severity=Severity.INFO,
                    message=f"采样率有抖动: CV={cv*100:.1f}%",
                    value=cv
                ))
            else:
                self.results.append(self.create_result(
                    check_name="sample_rate",
                    severity=Severity.PASS,
                    message=f"采样率稳定: {sample_rate:.1f}Hz",
                    value=sample_rate
                ))
    
    def _check_sensor_consistency(self, data: pd.DataFrame):
        """检测多传感器一致性"""
        # 检查是否有多个IMU数据
        imu_pairs = [
            ('accel_x', 'accel_y', 'accel_z'),
            # 如果有多IMU,可以添加: ('accel_x_2', 'accel_y_2', 'accel_z_2')
        ]
        
        # 检查加速度计Z轴是否接近重力
        if 'accel_z' in data.columns:
            accel_z = data['accel_z'].values
            mean_z = np.mean(accel_z)
            
            # 应该接近9.81
            if abs(mean_z - 9.81) > 1.0:
                self.results.append(self.create_result(
                    check_name="accel_z_calibration",
                    severity=Severity.WARNING,
                    message=f"Z轴加速度偏离重力: 均值{mean_z:.2f} m/s² (期望9.81)",
                    value=mean_z,
                    threshold=9.81
                ))
            else:
                self.results.append(self.create_result(
                    check_name="accel_z_calibration",
                    severity=Severity.PASS,
                    message=f"Z轴加速度正常: 均值{mean_z:.2f} m/s²",
                    value=mean_z
                ))
