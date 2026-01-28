"""
CSV日志解析器
用于解析CSV格式的飞行日志
"""

import pandas as pd
from typing import List
from .base_parser import BaseParser


class CSVParser(BaseParser):
    """
    CSV格式日志解析器
    支持标准CSV格式的飞行日志文件
    """
    
    def __init__(self, filepath: str):
        """
        初始化CSV解析器
        
        Args:
            filepath: CSV文件路径
        """
        super().__init__(filepath)
        
    def parse(self) -> pd.DataFrame:
        """
        解析CSV文件
        
        Returns:
            飞行数据DataFrame
        """
        # 读取CSV文件
        self.data = pd.read_csv(self.filepath)
        
        # 提取元数据
        self._extract_metadata()
        
        self._is_parsed = True
        return self.data
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        return ['.csv', '.CSV']
    
    def _extract_metadata(self):
        """提取元数据"""
        if self.data is None:
            return
            
        self.metadata = {
            'format': 'CSV',
            'filepath': self.filepath,
            'n_samples': len(self.data),
            'n_fields': len(self.data.columns),
            'fields': list(self.data.columns),
            'duration': self.get_duration(),
            'sample_rate': self.get_sample_rate(),
        }
        
        # 检测是否有时间戳列
        if 'timestamp' in self.data.columns:
            self.metadata['start_time'] = self.data['timestamp'].min()
            self.metadata['end_time'] = self.data['timestamp'].max()


class DataFrameParser(BaseParser):
    """
    DataFrame直接解析器
    用于处理内存中已有的DataFrame数据
    """
    
    def __init__(self, df: pd.DataFrame, name: str = "memory_data"):
        """
        初始化DataFrame解析器
        
        Args:
            df: 输入的DataFrame
            name: 数据集名称
        """
        super().__init__(name)
        self.data = df.copy()
        self._is_parsed = True
        self._extract_metadata()
        
    def parse(self) -> pd.DataFrame:
        """返回已有数据"""
        return self.data
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式"""
        return ['DataFrame']
    
    def _extract_metadata(self):
        """提取元数据"""
        self.metadata = {
            'format': 'DataFrame',
            'name': self.filepath,
            'n_samples': len(self.data),
            'n_fields': len(self.data.columns),
            'fields': list(self.data.columns),
            'duration': self.get_duration(),
            'sample_rate': self.get_sample_rate(),
        }


# 测试代码
if __name__ == "__main__":
    import sys
    sys.path.append('..')
    from utils.data_generator import FlightDataGenerator
    
    # 生成测试数据
    df = FlightDataGenerator.create_demo_data()
    df.to_csv("test_flight.csv", index=False)
    
    # 测试CSV解析器
    parser = CSVParser("test_flight.csv")
    data = parser.get_data()
    
    print("=== CSV解析器测试 ===")
    print(f"样本数: {len(data)}")
    print(f"字段数: {len(data.columns)}")
    print(f"时长: {parser.get_duration():.1f} 秒")
    print(f"采样率: {parser.get_sample_rate():.1f} Hz")
    print(f"\n元数据: {parser.get_metadata()}")
