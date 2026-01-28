"""
电池分析器
检测电池电压、电流、放电异常等问题
"""

import numpy as np
import pandas as pd
from typing import List

from .base_analyzer import BaseAnalyzer
from config import CheckResult, Severity


class BatteryAnalyzer(BaseAnalyzer):
    """
    电池分析器
    分析电池状态,检测低电压、电压骤降、电流异常等
    """
    
    name = "BatteryAnalyzer"
    description = "分析电池健康状态,检测低电压、电压骤降、过流等"
    required_fields = ['battery_voltage']
    
    def analyze(self, data: pd.DataFrame) -> List[CheckResult]:
        """
        分析电池数据
        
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
                message="缺少电池数据,无法进行电池分析"
            ))
            return self.results
        
        # 1. 电压水平检测
        self._check_voltage_level(data)
        
        # 2. 电压骤降检测
        self._check_voltage_drop(data)
        
        # 3. 单节电压检测 (如果有)
        if 'cell_voltage' in data.columns:
            self._check_cell_voltage(data)
        
        # 4. 电流异常检测 (如果有)
        if 'battery_current' in data.columns:
            self._check_current_anomaly(data)
        
        # 5. 放电曲线分析
        self._check_discharge_curve(data)
        
        return self.results
    
    def _check_voltage_level(self, data: pd.DataFrame):
        """检测电压水平"""
        voltage = data['battery_voltage'].values
        
        min_voltage = np.min(voltage)
        mean_voltage = np.mean(voltage)
        
        # 估算电池节数 (假设3.7V标称电压)
        estimated_cells = round(mean_voltage / 3.7)
        if estimated_cells < 1:
            estimated_cells = 1
            
        # 计算单节电压
        cell_voltage = min_voltage / estimated_cells
        
        warning_thresh = self.get_threshold('battery', 'cell_voltage_warning', 3.5)
        error_thresh = self.get_threshold('battery', 'cell_voltage_error', 3.3)
        critical_thresh = self.get_threshold('battery', 'cell_voltage_critical', 3.0)
        
        if cell_voltage < critical_thresh:
            severity = Severity.CRITICAL
            message = f"电池电压严重不足! 最低{cell_voltage:.2f}V/cell ({estimated_cells}S电池)"
        elif cell_voltage < error_thresh:
            severity = Severity.ERROR
            message = f"电池电压过低: 最低{cell_voltage:.2f}V/cell"
        elif cell_voltage < warning_thresh:
            severity = Severity.WARNING
            message = f"电池电压偏低: 最低{cell_voltage:.2f}V/cell"
        else:
            severity = Severity.PASS
            message = f"电池电压正常: {cell_voltage:.2f}V/cell ({estimated_cells}S)"
            
        self.results.append(self.create_result(
            check_name="voltage_level",
            severity=severity,
            message=message,
            value=cell_voltage,
            threshold=warning_thresh
        ))
    
    def _check_voltage_drop(self, data: pd.DataFrame):
        """检测电压骤降"""
        voltage = data['battery_voltage'].values
        timestamps = data['timestamp'].values
        
        if len(voltage) < 2:
            return
            
        # 计算电压变化率
        dt = np.diff(timestamps)
        dv = np.diff(voltage)
        
        # 避免除以零
        dt[dt == 0] = 0.02
        
        voltage_rate = dv / dt  # V/s
        
        warning_thresh = self.get_threshold('battery', 'voltage_drop_rate_warning', 0.1)
        
        # 检测快速下降 (负值)
        drop_indices = np.where(voltage_rate < -warning_thresh)[0]
        
        if len(drop_indices) > 0:
            # 找到最严重的骤降
            worst_idx = drop_indices[np.argmin(voltage_rate[drop_indices])]
            worst_rate = voltage_rate[worst_idx]
            worst_time = timestamps[worst_idx]
            
            self.results.append(self.create_result(
                check_name="voltage_drop",
                severity=Severity.WARNING,
                message=f"检测到{len(drop_indices)}次电压骤降,最大速率{-worst_rate:.2f}V/s",
                value=float(-worst_rate),
                threshold=warning_thresh,
                timestamp=float(worst_time)
            ))
        else:
            self.results.append(self.create_result(
                check_name="voltage_drop",
                severity=Severity.PASS,
                message="电压变化平稳,未检测到骤降"
            ))
    
    def _check_cell_voltage(self, data: pd.DataFrame):
        """检测单节电压"""
        cell_voltage = data['cell_voltage'].values
        
        min_cell = np.min(cell_voltage)
        max_cell = np.max(cell_voltage)
        voltage_diff = max_cell - min_cell
        
        # 检测电池不平衡
        if voltage_diff > 0.3:
            self.results.append(self.create_result(
                check_name="cell_balance",
                severity=Severity.WARNING,
                message=f"电池组可能不平衡: 电压差{voltage_diff:.2f}V",
                value=voltage_diff,
                threshold=0.3
            ))
    
    def _check_current_anomaly(self, data: pd.DataFrame):
        """检测电流异常"""
        current = data['battery_current'].values
        
        mean_current = np.mean(current)
        max_current = np.max(current)
        
        spike_factor = self.get_threshold('battery', 'current_spike_factor', 2.0)
        
        # 检测电流尖峰
        spike_threshold = mean_current * spike_factor
        spikes = np.where(current > spike_threshold)[0]
        
        if len(spikes) > 0:
            spike_time = data['timestamp'].iloc[spikes[0]]
            
            self.results.append(self.create_result(
                check_name="current_spike",
                severity=Severity.INFO,
                message=f"检测到{len(spikes)}次电流尖峰,最大{max_current:.1f}A",
                value=max_current,
                threshold=spike_threshold,
                timestamp=spike_time
            ))
        
        # 报告平均电流
        self.results.append(self.create_result(
            check_name="current_level",
            severity=Severity.PASS,
            message=f"平均电流: {mean_current:.1f}A, 最大: {max_current:.1f}A",
            value=mean_current
        ))
    
    def _check_discharge_curve(self, data: pd.DataFrame):
        """分析放电曲线"""
        voltage = data['battery_voltage'].values
        timestamps = data['timestamp'].values
        
        start_voltage = voltage[0]
        end_voltage = voltage[-1]
        duration = timestamps[-1] - timestamps[0]
        
        # 计算平均放电速率
        if duration > 0:
            discharge_rate = (start_voltage - end_voltage) / (duration / 60)  # V/min
            
            self.results.append(self.create_result(
                check_name="discharge_rate",
                severity=Severity.INFO,
                message=f"放电速率: {discharge_rate:.3f}V/min, 起始{start_voltage:.1f}V→结束{end_voltage:.1f}V",
                value=discharge_rate
            ))
