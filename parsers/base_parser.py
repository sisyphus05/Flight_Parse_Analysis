"""
日志解析器基类
定义所有解析器的通用接口
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
import pandas as pd


class BaseParser(ABC):
    """
    日志解析器抽象基类
    所有具体的日志解析器都应继承此类
    """
    
    def __init__(self, filepath: str):
        """
        初始化解析器
        
        Args:
            filepath: 日志文件路径
        """
        self.filepath = filepath
        self.data: Optional[pd.DataFrame] = None
        self.metadata: Dict[str, Any] = {}
        self._is_parsed = False
        
    @abstractmethod
    def parse(self) -> pd.DataFrame:
        """
        解析日志文件
        
        Returns:
            包含飞行数据的DataFrame
        """
        pass
    
    @abstractmethod
    def get_supported_formats(self) -> List[str]:
        """
        获取支持的文件格式
        
        Returns:
            支持的文件扩展名列表
        """
        pass
    
    def get_data(self) -> pd.DataFrame:
        """
        获取解析后的数据
        
        Returns:
            飞行数据DataFrame
        """
        if not self._is_parsed:
            self.data = self.parse()
            self._is_parsed = True
        return self.data
    
    def get_metadata(self) -> Dict[str, Any]:
        """
        获取日志元数据
        
        Returns:
            元数据字典,包含飞行时长、采样率等信息
        """
        if not self._is_parsed:
            self.parse()
            
        return self.metadata
    
    def get_time_range(self) -> tuple:
        """
        获取时间范围
        
        Returns:
            (start_time, end_time) 元组
        """
        if self.data is None:
            self.get_data()
            
        if 'timestamp' in self.data.columns:
            return (self.data['timestamp'].min(), self.data['timestamp'].max())
        return (0, 0)
    
    def get_duration(self) -> float:
        """
        获取飞行时长(秒)
        
        Returns:
            飞行时长
        """
        start, end = self.get_time_range()
        return end - start
    
    def get_sample_rate(self) -> float:
        """
        估算采样率(Hz)
        
        Returns:
            估算的采样率
        """
        if self.data is None or len(self.data) < 2:
            return 0.0
            
        if 'timestamp' in self.data.columns:
            dt = self.data['timestamp'].diff().median()
            if dt > 0:
                return 1.0 / dt
        return 0.0
    
    def get_available_fields(self) -> List[str]:
        """
        获取可用的数据字段
        
        Returns:
            字段名列表
        """
        if self.data is None:
            self.get_data()
        return list(self.data.columns)
    
    def resample(self, target_rate: float) -> pd.DataFrame:
        """
        重采样数据到目标频率
        
        Args:
            target_rate: 目标采样率(Hz)
            
        Returns:
            重采样后的DataFrame
        """
        if self.data is None:
            self.get_data()
            
        current_rate = self.get_sample_rate()
        if current_rate == 0 or target_rate == 0:
            return self.data
            
        # 计算重采样因子
        factor = int(current_rate / target_rate)
        if factor <= 1:
            return self.data
            
        return self.data.iloc[::factor].reset_index(drop=True)
    
    def slice_by_time(self, start_time: float, end_time: float) -> pd.DataFrame:
        """
        按时间切片数据
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            切片后的DataFrame
        """
        if self.data is None:
            self.get_data()
            
        if 'timestamp' not in self.data.columns:
            return self.data
            
        mask = (self.data['timestamp'] >= start_time) & \
               (self.data['timestamp'] <= end_time)
        return self.data[mask].reset_index(drop=True)
