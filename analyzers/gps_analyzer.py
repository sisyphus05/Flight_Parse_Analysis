"""
GPS分析器
检测GPS信号质量、定位精度、位置漂移等问题
"""

import numpy as np
import pandas as pd
from typing import List

from .base_analyzer import BaseAnalyzer
from config import CheckResult, Severity


class GPSAnalyzer(BaseAnalyzer):
    """
    GPS分析器
    分析GPS数据质量,检测信号丢失、定位漂移等问题
    """
    
    name = "GPSAnalyzer"
    description = "分析GPS信号质量,检测卫星数不足、HDOP异常、位置漂移等"
    required_fields = ['satellites', 'hdop']
    
    def analyze(self, data: pd.DataFrame) -> List[CheckResult]:
        """
        分析GPS数据
        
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
                message="缺少GPS数据,无法进行GPS分析"
            ))
            return self.results
        
        # 1. 卫星数检测
        self._check_satellite_count(data)
        
        # 2. HDOP检测
        self._check_hdop(data)
        
        # 3. 位置漂移检测 (如果有位置数据)
        if all(f in data.columns for f in ['lat', 'lon']):
            self._check_position_drift(data)
        
        # 4. GPS Glitch检测
        self._check_gps_glitch(data)
        
        return self.results
    
    def _check_satellite_count(self, data: pd.DataFrame):
        """检测卫星数"""
        satellites = data['satellites'].values
        
        min_sats = np.min(satellites)
        mean_sats = np.mean(satellites)
        
        warning_thresh = self.get_threshold('gps', 'min_satellites_warning', 8)
        error_thresh = self.get_threshold('gps', 'min_satellites_error', 6)
        
        # 检查最小卫星数
        if min_sats < error_thresh:
            # 找到卫星数不足的时间段
            low_sat_mask = satellites < error_thresh
            segments = self.find_sustained_condition(low_sat_mask, min_duration=10)
            
            if segments:
                start_time = data['timestamp'].iloc[segments[0][0]]
                self.results.append(self.create_result(
                    check_name="satellite_count",
                    severity=Severity.ERROR,
                    message=f"卫星数严重不足: 最少{min_sats}颗,共{len(segments)}个异常时段",
                    value=min_sats,
                    threshold=error_thresh,
                    timestamp=start_time
                ))
            else:
                self.results.append(self.create_result(
                    check_name="satellite_count",
                    severity=Severity.WARNING,
                    message=f"卫星数曾下降到{min_sats}颗",
                    value=min_sats,
                    threshold=error_thresh
                ))
        elif min_sats < warning_thresh:
            self.results.append(self.create_result(
                check_name="satellite_count",
                severity=Severity.WARNING,
                message=f"卫星数偏低: 最少{min_sats}颗,平均{mean_sats:.1f}颗",
                value=min_sats,
                threshold=warning_thresh
            ))
        else:
            self.results.append(self.create_result(
                check_name="satellite_count",
                severity=Severity.PASS,
                message=f"卫星数正常: 平均{mean_sats:.1f}颗",
                value=mean_sats
            ))
    
    def _check_hdop(self, data: pd.DataFrame):
        """检测HDOP"""
        hdop = data['hdop'].values
        
        max_hdop = np.max(hdop)
        mean_hdop = np.mean(hdop)
        
        warning_thresh = self.get_threshold('gps', 'hdop_warning', 1.5)
        error_thresh = self.get_threshold('gps', 'hdop_error', 2.5)
        
        if max_hdop > error_thresh:
            # 找到HDOP异常的时间
            high_hdop_mask = hdop > error_thresh
            high_hdop_indices = np.where(high_hdop_mask)[0]
            
            if len(high_hdop_indices) > 0:
                worst_idx = high_hdop_indices[np.argmax(hdop[high_hdop_indices])]
                worst_time = data['timestamp'].iloc[worst_idx]
                
                self.results.append(self.create_result(
                    check_name="hdop",
                    severity=Severity.ERROR,
                    message=f"HDOP严重偏高: 最大值{max_hdop:.2f}",
                    value=max_hdop,
                    threshold=error_thresh,
                    timestamp=worst_time
                ))
        elif max_hdop > warning_thresh:
            self.results.append(self.create_result(
                check_name="hdop",
                severity=Severity.WARNING,
                message=f"HDOP偏高: 最大值{max_hdop:.2f},平均{mean_hdop:.2f}",
                value=max_hdop,
                threshold=warning_thresh
            ))
        else:
            self.results.append(self.create_result(
                check_name="hdop",
                severity=Severity.PASS,
                message=f"HDOP正常: 平均{mean_hdop:.2f}",
                value=mean_hdop
            ))
    
    def _check_position_drift(self, data: pd.DataFrame):
        """检测位置漂移"""
        lat = data['lat'].values
        lon = data['lon'].values
        
        # 计算相对于起始位置的漂移距离 (简化计算,假设小范围)
        lat_ref = lat[0]
        lon_ref = lon[0]
        
        # 转换为米 (近似)
        lat_m = (lat - lat_ref) * 111320  # 1度纬度约111km
        lon_m = (lon - lon_ref) * 111320 * np.cos(np.radians(lat_ref))
        
        drift = np.sqrt(lat_m**2 + lon_m**2)
        max_drift = np.max(drift)
        
        warning_thresh = self.get_threshold('gps', 'position_drift_warning', 2.0)
        error_thresh = self.get_threshold('gps', 'position_drift_error', 5.0)
        
        if max_drift > error_thresh:
            max_idx = np.argmax(drift)
            max_time = data['timestamp'].iloc[max_idx]
            
            self.results.append(self.create_result(
                check_name="position_drift",
                severity=Severity.ERROR,
                message=f"位置漂移严重: 最大{max_drift:.1f}m",
                value=max_drift,
                threshold=error_thresh,
                timestamp=max_time
            ))
        elif max_drift > warning_thresh:
            self.results.append(self.create_result(
                check_name="position_drift",
                severity=Severity.WARNING,
                message=f"位置漂移偏大: 最大{max_drift:.1f}m",
                value=max_drift,
                threshold=warning_thresh
            ))
        else:
            self.results.append(self.create_result(
                check_name="position_drift",
                severity=Severity.PASS,
                message=f"位置稳定: 最大漂移{max_drift:.1f}m",
                value=max_drift
            ))
    
    def _check_gps_glitch(self, data: pd.DataFrame):
        """检测GPS Glitch (信号突变)"""
        # GPS Glitch通常表现为卫星数骤降同时HDOP骤升
        satellites = data['satellites'].values
        hdop = data['hdop'].values
        
        # 计算变化率
        sat_diff = np.diff(satellites)
        hdop_diff = np.diff(hdop)
        
        # 检测卫星数骤降 (>=3颗) 且 HDOP骤升 (>=0.5)
        glitch_mask = (sat_diff <= -3) & (hdop_diff >= 0.5)
        glitch_indices = np.where(glitch_mask)[0]
        
        if len(glitch_indices) > 0:
            # 报告第一次Glitch
            first_glitch_time = data['timestamp'].iloc[glitch_indices[0]]
            
            self.results.append(self.create_result(
                check_name="gps_glitch",
                severity=Severity.WARNING,
                message=f"检测到{len(glitch_indices)}次GPS Glitch",
                value=len(glitch_indices),
                timestamp=first_glitch_time
            ))
        else:
            self.results.append(self.create_result(
                check_name="gps_glitch",
                severity=Severity.PASS,
                message="未检测到GPS Glitch"
            ))
