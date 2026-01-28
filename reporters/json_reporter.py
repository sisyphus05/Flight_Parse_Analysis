"""
JSON报告生成器
生成结构化的JSON格式分析报告
"""

import json
import numpy as np
from datetime import datetime
from typing import List, Dict, Any

from config import CheckResult, Severity, GRADE_CONFIG


class NumpyEncoder(json.JSONEncoder):
    """处理Numpy类型的JSON编码器"""
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)


class JSONReporter:
    """
    JSON报告生成器
    将分析结果输出为JSON格式
    """
    
    def __init__(self, indent: int = 2):
        """
        初始化报告生成器
        
        Args:
            indent: JSON缩进空格数
        """
        self.indent = indent
        
    def generate(self, 
                 results: List[CheckResult],
                 metadata: Dict[str, Any] = None) -> str:
        """
        生成JSON报告
        
        Args:
            results: 检测结果列表
            metadata: 元数据
            
        Returns:
            JSON格式的报告字符串
        """
        report = {
            "report_info": {
                "generated_at": datetime.now().isoformat(),
                "version": "1.0.0",
                "generator": "UAV Flight Analyzer"
            },
            "flight_info": metadata or {},
            "summary": self._generate_summary(results),
            "details": [r.to_dict() for r in results],
            "grade": self._calculate_grade(results)
        }
        
        return json.dumps(report, indent=self.indent, ensure_ascii=False, cls=NumpyEncoder)
    
    def save(self, 
             results: List[CheckResult],
             filepath: str,
             metadata: Dict[str, Any] = None):
        """
        保存JSON报告到文件
        
        Args:
            results: 检测结果列表
            filepath: 输出文件路径
            metadata: 元数据
        """
        report_json = self.generate(results, metadata)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report_json)
            
        print(f"JSON报告已保存: {filepath}")
    
    def _generate_summary(self, results: List[CheckResult]) -> Dict[str, Any]:
        """
        生成摘要统计
        """
        severity_counts = {s.value: 0 for s in Severity}
        
        for result in results:
            severity_counts[result.severity.value] += 1
        
        return {
            "total_checks": len(results),
            "passed": severity_counts[Severity.PASS.value],
            "info": severity_counts[Severity.INFO.value],
            "warnings": severity_counts[Severity.WARNING.value],
            "errors": severity_counts[Severity.ERROR.value],
            "critical": severity_counts[Severity.CRITICAL.value]
        }
    
    def _calculate_grade(self, results: List[CheckResult]) -> Dict[str, Any]:
        """
        计算飞行评分
        """
        weights = GRADE_CONFIG["weights"]
        grade_thresholds = GRADE_CONFIG["grade_thresholds"]
        
        # 计算总扣分
        total_penalty = 0
        for result in results:
            total_penalty += weights.get(result.severity, 0)
        
        # 确定等级
        grade = "F"
        for g, threshold in sorted(grade_thresholds.items(), key=lambda x: x[1]):
            if total_penalty <= threshold:
                grade = g
                break
        
        return {
            "grade": grade,
            "penalty_score": total_penalty,
            "max_score": 100
        }


# 命令行使用
if __name__ == "__main__":
    # 测试
    test_results = [
        CheckResult(
            analyzer="VibrationAnalyzer",
            check_name="overall_vibration",
            severity=Severity.PASS,
            message="振动水平正常",
            value=1.5,
            threshold=3.0
        ),
        CheckResult(
            analyzer="GPSAnalyzer",
            check_name="satellite_count",
            severity=Severity.WARNING,
            message="卫星数偏低",
            value=7,
            threshold=8
        ),
    ]
    
    reporter = JSONReporter()
    print(reporter.generate(test_results))
