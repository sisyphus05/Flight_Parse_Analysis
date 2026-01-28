"""
分析器基类
定义所有分析器的通用接口和工具方法
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from config import CheckResult, Severity, THRESHOLDS


class BaseAnalyzer(ABC):
    """
    飞行数据分析器抽象基类
    所有具体的分析器都应继承此类
    """
    
    # 分析器名称,子类应覆盖
    name: str = "BaseAnalyzer"
    
    # 分析器描述
    description: str = "基础分析器"
    
    # 所需数据字段
    required_fields: List[str] = []
    
    def __init__(self, thresholds: Optional[Dict] = None):
        """
        初始化分析器
        
        Args:
            thresholds: 自定义阈值配置,为None时使用默认配置
        """
        self.thresholds = thresholds or THRESHOLDS
        self.results: List[CheckResult] = []
        
    @abstractmethod
    def analyze(self, data: pd.DataFrame) -> List[CheckResult]:
        """
        分析飞行数据
        
        Args:
            data: 飞行数据DataFrame
            
        Returns:
            检测结果列表
        """
        pass
    
    def check_required_fields(self, data: pd.DataFrame) -> bool:
        """
        检查数据是否包含所需字段
        
        Args:
            data: 飞行数据DataFrame
            
        Returns:
            True如果所有必需字段都存在
        """
        missing = [f for f in self.required_fields if f not in data.columns]
        if missing:
            print(f"[{self.name}] 缺少必需字段: {missing}")
            return False
        return True
    
    def create_result(self,
                      check_name: str,
                      severity: Severity,
                      message: str,
                      value: float = None,
                      threshold: float = None,
                      timestamp: float = None) -> CheckResult:
        """
        创建检测结果
        
        Args:
            check_name: 检测项名称
            severity: 严重等级
            message: 描述信息
            value: 实际值
            threshold: 阈值
            timestamp: 发生时间
            
        Returns:
            CheckResult对象
        """
        return CheckResult(
            analyzer=self.name,
            check_name=check_name,
            severity=severity,
            message=message,
            value=value,
            threshold=threshold,
            timestamp=timestamp
        )
    
    # =========================================================================
    # 工具方法
    # =========================================================================
    
    @staticmethod
    def peak_to_peak(data: np.ndarray) -> float:
        """计算峰峰值"""
        return float(np.max(data) - np.min(data))
    
    @staticmethod
    def rms(data: np.ndarray) -> float:
        """计算RMS值"""
        return float(np.sqrt(np.mean(data ** 2)))
    
    @staticmethod
    def moving_average(data: np.ndarray, window: int) -> np.ndarray:
        """计算移动平均"""
        return np.convolve(data, np.ones(window)/window, mode='valid')
    
    @staticmethod
    def moving_std(data: np.ndarray, window: int) -> np.ndarray:
        """计算移动标准差"""
        result = np.zeros(len(data) - window + 1)
        for i in range(len(result)):
            result[i] = np.std(data[i:i+window])
        return result
    
    @staticmethod
    def detect_spikes(data: np.ndarray, 
                      threshold_factor: float = 3.0) -> np.ndarray:
        """
        检测数据中的尖峰
        
        Args:
            data: 输入数据
            threshold_factor: 阈值因子(相对于标准差)
            
        Returns:
            尖峰位置的索引数组
        """
        mean = np.mean(data)
        std = np.std(data)
        threshold = threshold_factor * std
        spikes = np.where(np.abs(data - mean) > threshold)[0]
        return spikes
    
    @staticmethod
    def find_sustained_condition(mask: np.ndarray, 
                                  min_duration: int) -> List[tuple]:
        """
        找到持续满足条件的时间段
        
        Args:
            mask: 布尔数组,True表示条件满足
            min_duration: 最小持续样本数
            
        Returns:
            (start_idx, end_idx) 元组列表
        """
        segments = []
        start = None
        
        for i, val in enumerate(mask):
            if val and start is None:
                start = i
            elif not val and start is not None:
                if i - start >= min_duration:
                    segments.append((start, i))
                start = None
                
        # 处理最后一个段
        if start is not None and len(mask) - start >= min_duration:
            segments.append((start, len(mask)))
            
        return segments
    
    @staticmethod
    def calculate_derivative(data: np.ndarray, dt: float) -> np.ndarray:
        """
        计算一阶导数
        
        Args:
            data: 输入数据
            dt: 时间步长
            
        Returns:
            导数数组
        """
        return np.gradient(data, dt)
    
    def get_threshold(self, category: str, name: str, default: float = None):
        """
        获取阈值
        
        Args:
            category: 阈值类别
            name: 阈值名称
            default: 默认值
            
        Returns:
            阈值
        """
        if category in self.thresholds and name in self.thresholds[category]:
            return self.thresholds[category][name]
        return default
