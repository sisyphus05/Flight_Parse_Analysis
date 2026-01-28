"""
统计异常检测器
使用统计方法检测时序数据中的异常点
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

from config import CheckResult, Severity, THRESHOLDS


@dataclass
class AnomalyPoint:
    """异常点"""
    timestamp: float
    column: str
    value: float
    score: float
    method: str


class StatisticalDetector:
    """
    统计异常检测器
    支持多种统计方法检测时序异常
    """
    
    name = "StatisticalDetector"
    
    def __init__(self, thresholds: Optional[Dict] = None):
        """
        初始化检测器
        
        Args:
            thresholds: 阈值配置
        """
        self.thresholds = thresholds or THRESHOLDS
        self.anomalies: List[AnomalyPoint] = []
        
    def detect(self, 
               data: pd.DataFrame,
               columns: Optional[List[str]] = None,
               methods: List[str] = ['zscore', 'iqr', 'rolling_std']
               ) -> List[CheckResult]:
        """
        检测异常
        
        Args:
            data: 飞行数据DataFrame
            columns: 要检测的列,None表示所有数值列
            methods: 使用的检测方法
            
        Returns:
            检测结果列表
        """
        self.anomalies = []
        results = []
        
        # 选择要分析的列
        if columns is None:
            columns = data.select_dtypes(include=[np.number]).columns.tolist()
            # 排除时间戳
            columns = [c for c in columns if c != 'timestamp']
        
        # 应用各种检测方法
        for method in methods:
            if method == 'zscore':
                anomalies = self._detect_zscore(data, columns)
            elif method == 'iqr':
                anomalies = self._detect_iqr(data, columns)
            elif method == 'rolling_std':
                anomalies = self._detect_rolling_std(data, columns)
            elif method == 'mahalanobis':
                anomalies = self._detect_mahalanobis(data, columns)
            else:
                continue
                
            self.anomalies.extend(anomalies)
        
        # 汇总结果
        results.extend(self._summarize_anomalies(data))
        
        return results
    
    def _detect_zscore(self, 
                       data: pd.DataFrame, 
                       columns: List[str]) -> List[AnomalyPoint]:
        """
        Z-Score异常检测
        |z| > threshold 判定为异常
        """
        threshold = self.thresholds.get('statistical', {}).get('zscore_threshold', 3.0)
        anomalies = []
        
        for col in columns:
            if col not in data.columns:
                continue
                
            values = data[col].values
            
            # 计算Z-Score
            mean = np.nanmean(values)
            std = np.nanstd(values)
            
            if std == 0:
                continue
                
            z_scores = (values - mean) / std
            
            # 找出异常点
            anomaly_mask = np.abs(z_scores) > threshold
            anomaly_indices = np.where(anomaly_mask)[0]
            
            for idx in anomaly_indices:
                if 'timestamp' in data.columns:
                    ts = data['timestamp'].iloc[idx]
                else:
                    ts = idx
                    
                anomalies.append(AnomalyPoint(
                    timestamp=ts,
                    column=col,
                    value=values[idx],
                    score=z_scores[idx],
                    method='zscore'
                ))
        
        return anomalies
    
    def _detect_iqr(self, 
                    data: pd.DataFrame, 
                    columns: List[str]) -> List[AnomalyPoint]:
        """
        IQR异常检测
        超出 Q1 - k*IQR 或 Q3 + k*IQR 判定为异常
        """
        k = self.thresholds.get('statistical', {}).get('iqr_factor', 1.5)
        anomalies = []
        
        for col in columns:
            if col not in data.columns:
                continue
                
            values = data[col].values
            
            # 计算四分位数
            q1 = np.nanpercentile(values, 25)
            q3 = np.nanpercentile(values, 75)
            iqr = q3 - q1
            
            if iqr == 0:
                continue
            
            lower_bound = q1 - k * iqr
            upper_bound = q3 + k * iqr
            
            # 找出异常点
            anomaly_mask = (values < lower_bound) | (values > upper_bound)
            anomaly_indices = np.where(anomaly_mask)[0]
            
            for idx in anomaly_indices:
                if 'timestamp' in data.columns:
                    ts = data['timestamp'].iloc[idx]
                else:
                    ts = idx
                
                # 计算异常得分
                if values[idx] < lower_bound:
                    score = (lower_bound - values[idx]) / iqr
                else:
                    score = (values[idx] - upper_bound) / iqr
                    
                anomalies.append(AnomalyPoint(
                    timestamp=ts,
                    column=col,
                    value=values[idx],
                    score=score,
                    method='iqr'
                ))
        
        return anomalies
    
    def _detect_rolling_std(self, 
                            data: pd.DataFrame, 
                            columns: List[str]) -> List[AnomalyPoint]:
        """
        滑动窗口标准差异常检测
        检测局部波动突然增大的情况
        """
        window_size = self.thresholds.get('statistical', {}).get('window_size', 50)
        anomalies = []
        
        for col in columns:
            if col not in data.columns:
                continue
                
            values = data[col].values
            
            if len(values) < window_size * 2:
                continue
            
            # 计算滑动标准差
            rolling_std = pd.Series(values).rolling(window=window_size).std().values
            
            # 计算标准差的变化
            std_mean = np.nanmean(rolling_std)
            std_std = np.nanstd(rolling_std)
            
            if std_std == 0:
                continue
            
            # 检测标准差突变
            z_scores = (rolling_std - std_mean) / std_std
            
            anomaly_mask = z_scores > 3.0  # 标准差突然增大
            anomaly_indices = np.where(anomaly_mask)[0]
            
            # 合并相邻的异常点
            if len(anomaly_indices) > 0:
                merged_indices = self._merge_adjacent_indices(anomaly_indices, gap=window_size)
                
                for idx in merged_indices:
                    if 'timestamp' in data.columns:
                        ts = data['timestamp'].iloc[idx]
                    else:
                        ts = idx
                        
                    anomalies.append(AnomalyPoint(
                        timestamp=ts,
                        column=col,
                        value=rolling_std[idx],
                        score=z_scores[idx],
                        method='rolling_std'
                    ))
        
        return anomalies
    
    def _detect_mahalanobis(self, 
                            data: pd.DataFrame, 
                            columns: List[str]) -> List[AnomalyPoint]:
        """
        马氏距离异常检测
        考虑多变量之间的相关性
        """
        anomalies = []
        
        # 选择数值列
        numeric_cols = [c for c in columns if c in data.columns]
        if len(numeric_cols) < 2:
            return anomalies
        
        # 准备数据矩阵
        X = data[numeric_cols].values
        
        # 移除包含NaN的行
        valid_mask = ~np.any(np.isnan(X), axis=1)
        X_valid = X[valid_mask]
        
        if len(X_valid) < len(numeric_cols) + 1:
            return anomalies
        
        # 计算均值和协方差矩阵
        mean = np.mean(X_valid, axis=0)
        cov = np.cov(X_valid.T)
        
        # 尝试计算协方差矩阵的逆
        try:
            cov_inv = np.linalg.inv(cov)
        except np.linalg.LinAlgError:
            # 如果矩阵奇异,添加小量正则化
            cov_inv = np.linalg.inv(cov + 0.01 * np.eye(cov.shape[0]))
        
        # 计算马氏距离
        diff = X_valid - mean
        mahal_dist = np.sqrt(np.sum(diff @ cov_inv * diff, axis=1))
        
        # 使用卡方分布确定阈值 (95%置信度)
        from scipy import stats
        threshold = np.sqrt(stats.chi2.ppf(0.95, df=len(numeric_cols)))
        
        # 找出异常点
        anomaly_mask = mahal_dist > threshold
        valid_indices = np.where(valid_mask)[0]
        anomaly_indices = valid_indices[anomaly_mask]
        
        for i, idx in enumerate(anomaly_indices):
            if 'timestamp' in data.columns:
                ts = data['timestamp'].iloc[idx]
            else:
                ts = idx
                
            anomalies.append(AnomalyPoint(
                timestamp=ts,
                column='multivariate',
                value=mahal_dist[np.where(anomaly_mask)[0][i]],
                score=mahal_dist[np.where(anomaly_mask)[0][i]],
                method='mahalanobis'
            ))
        
        return anomalies
    
    def _merge_adjacent_indices(self, 
                                 indices: np.ndarray, 
                                 gap: int = 10) -> List[int]:
        """
        合并相邻的索引,只保留每组的第一个
        """
        if len(indices) == 0:
            return []
            
        merged = [indices[0]]
        
        for idx in indices[1:]:
            if idx - merged[-1] > gap:
                merged.append(idx)
                
        return merged
    
    def _summarize_anomalies(self, data: pd.DataFrame) -> List[CheckResult]:
        """
        汇总异常检测结果
        """
        results = []
        
        if len(self.anomalies) == 0:
            results.append(CheckResult(
                analyzer=self.name,
                check_name="statistical_anomaly",
                severity=Severity.PASS,
                message="未检测到统计异常"
            ))
            return results
        
        # 按列和方法统计
        anomaly_summary = {}
        for a in self.anomalies:
            key = f"{a.column}_{a.method}"
            if key not in anomaly_summary:
                anomaly_summary[key] = []
            anomaly_summary[key].append(a)
        
        # 生成报告
        for key, anomaly_list in anomaly_summary.items():
            col, method = key.rsplit('_', 1)
            
            if len(anomaly_list) > 5:
                severity = Severity.WARNING
            else:
                severity = Severity.INFO
            
            first_anomaly = anomaly_list[0]
            
            results.append(CheckResult(
                analyzer=self.name,
                check_name=f"anomaly_{key}",
                severity=severity,
                message=f"[{method}] {col}检测到{len(anomaly_list)}个异常点",
                value=len(anomaly_list),
                timestamp=first_anomaly.timestamp
            ))
        
        # 总体汇总
        total_anomalies = len(self.anomalies)
        if total_anomalies > 20:
            severity = Severity.ERROR
        elif total_anomalies > 10:
            severity = Severity.WARNING
        else:
            severity = Severity.INFO
            
        results.append(CheckResult(
            analyzer=self.name,
            check_name="anomaly_summary",
            severity=severity,
            message=f"共检测到{total_anomalies}个统计异常点",
            value=total_anomalies
        ))
        
        return results
    
    def get_anomaly_timestamps(self) -> List[float]:
        """获取所有异常点的时间戳"""
        return [a.timestamp for a in self.anomalies]
    
    def get_anomaly_details(self) -> List[Dict]:
        """获取异常点详细信息"""
        return [
            {
                'timestamp': a.timestamp,
                'column': a.column,
                'value': a.value,
                'score': a.score,
                'method': a.method
            }
            for a in self.anomalies
        ]
