"""
UAV Flight Log Analyzer - 主程序入口
无人机飞行日志自动分析判读系统

Usage:
    python main.py --demo                    # 使用模拟数据运行演示
    python main.py --file flight.csv         # 分析CSV日志文件
    python main.py --demo --output html      # 生成HTML报告
    python main.py --demo --output json      # 生成JSON报告
"""

import argparse
import os
import sys
from datetime import datetime
from typing import List

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import CheckResult, Severity, ENABLED_ANALYZERS, ENABLED_ML_DETECTORS
from utils.data_generator import FlightDataGenerator
from parsers.csv_parser import CSVParser, DataFrameParser
from analyzers import (
    VibrationAnalyzer,
    GPSAnalyzer,
    BatteryAnalyzer,
    ControlAnalyzer,
    SensorAnalyzer,
)
from ml_detectors import StatisticalDetector
from reporters import JSONReporter, HTMLReporter


class FlightLogAnalyzer:
    """
    飞行日志分析器主类
    整合所有分析模块,提供统一的分析接口
    """
    
    def __init__(self, verbose: bool = True):
        """
        初始化分析器
        
        Args:
            verbose: 是否输出详细信息
        """
        self.verbose = verbose
        self.results: List[CheckResult] = []
        self.metadata = {}
        
        # 初始化分析器
        self.analyzers = {
            "VibrationAnalyzer": VibrationAnalyzer(),
            "GPSAnalyzer": GPSAnalyzer(),
            "BatteryAnalyzer": BatteryAnalyzer(),
            "ControlAnalyzer": ControlAnalyzer(),
            "SensorAnalyzer": SensorAnalyzer(),
        }
        
        # 初始化ML检测器
        self.ml_detectors = {
            "StatisticalDetector": StatisticalDetector(),
        }
        
        # 初始化报告生成器
        self.json_reporter = JSONReporter()
        self.html_reporter = HTMLReporter()
    
    def analyze_file(self, filepath: str) -> List[CheckResult]:
        """
        分析日志文件
        
        Args:
            filepath: 日志文件路径
            
        Returns:
            检测结果列表
        """
        self._log(f"\n{'='*60}")
        self._log(f"📂 分析文件: {filepath}")
        self._log(f"{'='*60}")
        
        # 解析文件
        parser = CSVParser(filepath)
        data = parser.get_data()
        self.metadata = parser.get_metadata()
        
        self._log(f"✅ 解析完成: {len(data)}个样本, {parser.get_duration():.1f}秒")
        
        return self._run_analysis(data)
    
    def analyze_dataframe(self, df) -> List[CheckResult]:
        """
        分析DataFrame数据
        
        Args:
            df: pandas DataFrame
            
        Returns:
            检测结果列表
        """
        self._log(f"\n{'='*60}")
        self._log(f"📊 分析DataFrame数据")
        self._log(f"{'='*60}")
        
        parser = DataFrameParser(df)
        data = parser.get_data()
        self.metadata = parser.get_metadata()
        
        self._log(f"✅ 数据准备完成: {len(data)}个样本")
        
        return self._run_analysis(data)
    
    def analyze_demo(self) -> List[CheckResult]:
        """
        使用模拟数据运行演示分析
        
        Returns:
            检测结果列表
        """
        self._log(f"\n{'='*60}")
        self._log(f"🎮 运行演示模式 (使用模拟数据)")
        self._log(f"{'='*60}")
        
        # 生成模拟数据
        self._log("📝 生成模拟飞行数据...")
        df = FlightDataGenerator.create_demo_data()
        
        self.metadata = {
            "mode": "Demo",
            "description": "模拟数据(含异常注入)",
            "duration": "300秒",
            "sample_rate": "50Hz",
            "anomalies": "高振动, GPS Glitch, 电压骤降, 姿态振荡, 温度过高"
        }
        
        return self._run_analysis(df)
    
    def _run_analysis(self, data) -> List[CheckResult]:
        """
        运行所有分析
        
        Args:
            data: 飞行数据DataFrame
            
        Returns:
            检测结果列表
        """
        self.results = []
        
        # 运行规则分析器
        self._log("\n🔍 运行规则分析器...")
        for name, analyzer in self.analyzers.items():
            if name in ENABLED_ANALYZERS:
                self._log(f"  • {name}")
                try:
                    results = analyzer.analyze(data)
                    self.results.extend(results)
                except Exception as e:
                    self._log(f"    ⚠️ 错误: {e}")
        
        # 运行ML检测器
        self._log("\n🤖 运行ML检测器...")
        for name, detector in self.ml_detectors.items():
            if name in ENABLED_ML_DETECTORS:
                self._log(f"  • {name}")
                try:
                    results = detector.detect(data)
                    self.results.extend(results)
                except Exception as e:
                    self._log(f"    ⚠️ 错误: {e}")
        
        # 输出摘要
        self._print_summary()
        
        return self.results
    
    def _print_summary(self):
        """打印分析摘要"""
        self._log(f"\n{'='*60}")
        self._log("📊 分析摘要")
        self._log(f"{'='*60}")
        
        # 统计各等级数量
        counts = {s: 0 for s in Severity}
        for r in self.results:
            counts[r.severity] += 1
        
        self._log(f"  总检测项: {len(self.results)}")
        self._log(f"  ✅ 通过: {counts[Severity.PASS]}")
        self._log(f"  ℹ️  信息: {counts[Severity.INFO]}")
        self._log(f"  ⚠️  警告: {counts[Severity.WARNING]}")
        self._log(f"  ❌ 错误: {counts[Severity.ERROR]}")
        self._log(f"  🚨 严重: {counts[Severity.CRITICAL]}")
        
        # 输出问题详情
        problems = [r for r in self.results 
                   if r.severity in [Severity.WARNING, Severity.ERROR, Severity.CRITICAL]]
        
        if problems:
            self._log(f"\n⚠️ 发现 {len(problems)} 个问题:")
            for p in problems:
                icon = {"WARNING": "⚠️", "ERROR": "❌", "CRITICAL": "🚨"}
                self._log(f"  {icon.get(p.severity.value, '•')} [{p.analyzer}] {p.message}")
    
    def generate_report(self, 
                        output_type: str = "json",
                        output_dir: str = "output") -> str:
        """
        生成分析报告
        
        Args:
            output_type: 报告类型 ("json" 或 "html")
            output_dir: 输出目录
            
        Returns:
            输出文件路径
        """
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if output_type == "html":
            filepath = os.path.join(output_dir, f"flight_report_{timestamp}.html")
            self.html_reporter.save(self.results, filepath, self.metadata)
        else:
            filepath = os.path.join(output_dir, f"flight_report_{timestamp}.json")
            self.json_reporter.save(self.results, filepath, self.metadata)
        
        return filepath
    
    def _log(self, message: str):
        """打印日志"""
        if self.verbose:
            print(message)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="UAV Flight Log Analyzer - 无人机飞行日志自动分析系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py --demo                    使用模拟数据运行演示
  python main.py --file flight.csv         分析CSV日志文件
  python main.py --demo --output html      生成HTML报告
  python main.py --demo --output json      生成JSON报告
  python main.py --demo --quiet            静默模式运行
        """
    )
    
    parser.add_argument(
        "--demo", 
        action="store_true",
        help="使用模拟数据运行演示"
    )
    
    parser.add_argument(
        "--file", "-f",
        type=str,
        help="要分析的日志文件路径 (支持CSV格式)"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        choices=["json", "html", "both"],
        default="both",
        help="输出报告格式 (默认: both)"
    )
    
    parser.add_argument(
        "--output-dir",
        type=str,
        default="output",
        help="报告输出目录 (默认: output)"
    )
    
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="静默模式,减少输出"
    )
    
    args = parser.parse_args()
    
    # 检查参数
    if not args.demo and not args.file:
        parser.print_help()
        print("\n❌ 错误: 请指定 --demo 或 --file 参数")
        sys.exit(1)
    
    # 创建分析器
    analyzer = FlightLogAnalyzer(verbose=not args.quiet)
    
    # 运行分析
    if args.demo:
        analyzer.analyze_demo()
    else:
        if not os.path.exists(args.file):
            print(f"❌ 错误: 文件不存在 - {args.file}")
            sys.exit(1)
        analyzer.analyze_file(args.file)
    
    # 生成报告
    print(f"\n📄 生成报告...")
    
    if args.output in ["json", "both"]:
        json_path = analyzer.generate_report("json", args.output_dir)
        print(f"  ✅ JSON报告: {json_path}")
    
    if args.output in ["html", "both"]:
        html_path = analyzer.generate_report("html", args.output_dir)
        print(f"  ✅ HTML报告: {html_path}")
    
    print(f"\n🎉 分析完成!")


if __name__ == "__main__":
    main()
