"""
HTML报告生成器
生成可视化的HTML格式分析报告
"""

from datetime import datetime
from typing import List, Dict, Any

from config import CheckResult, Severity, GRADE_CONFIG


class HTMLReporter:
    """
    HTML报告生成器
    生成带样式的可视化报告
    """
    
    def __init__(self):
        """初始化报告生成器"""
        self.severity_colors = {
            Severity.PASS: "#28a745",      # 绿色
            Severity.INFO: "#17a2b8",      # 蓝色
            Severity.WARNING: "#ffc107",   # 黄色
            Severity.ERROR: "#dc3545",     # 红色
            Severity.CRITICAL: "#6f42c1",  # 紫色
        }
        
        self.grade_colors = {
            "A": "#28a745",
            "B": "#20c997",
            "C": "#ffc107",
            "D": "#fd7e14",
            "F": "#dc3545",
        }
    
    def generate(self, 
                 results: List[CheckResult],
                 metadata: Dict[str, Any] = None) -> str:
        """
        生成HTML报告
        
        Args:
            results: 检测结果列表
            metadata: 元数据
            
        Returns:
            HTML格式的报告字符串
        """
        summary = self._generate_summary(results)
        grade_info = self._calculate_grade(results)
        
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>UAV飞行日志分析报告</title>
    <style>
        {self._get_styles()}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🛸 UAV飞行日志分析报告</h1>
            <p class="generated-time">生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
        </header>
        
        <!-- 飞行评分 -->
        <section class="grade-section">
            <div class="grade-card" style="border-color: {self.grade_colors.get(grade_info['grade'], '#666')}">
                <div class="grade-letter" style="color: {self.grade_colors.get(grade_info['grade'], '#666')}">{grade_info['grade']}</div>
                <div class="grade-label">飞行评分</div>
            </div>
        </section>
        
        <!-- 统计摘要 -->
        <section class="summary-section">
            <h2>📊 检测摘要</h2>
            <div class="summary-cards">
                <div class="summary-card">
                    <div class="number">{summary['total_checks']}</div>
                    <div class="label">总检测项</div>
                </div>
                <div class="summary-card passed">
                    <div class="number">{summary['passed']}</div>
                    <div class="label">通过</div>
                </div>
                <div class="summary-card warning">
                    <div class="number">{summary['warnings']}</div>
                    <div class="label">警告</div>
                </div>
                <div class="summary-card error">
                    <div class="number">{summary['errors']}</div>
                    <div class="label">错误</div>
                </div>
                <div class="summary-card critical">
                    <div class="number">{summary['critical']}</div>
                    <div class="label">严重</div>
                </div>
            </div>
        </section>
        
        <!-- 飞行信息 -->
        {self._generate_metadata_section(metadata)}
        
        <!-- 详细结果 -->
        <section class="details-section">
            <h2>📋 详细检测结果</h2>
            {self._generate_results_table(results)}
        </section>
        
        <!-- 按分析器分组 -->
        <section class="analyzer-section">
            <h2>🔍 分析器报告</h2>
            {self._generate_analyzer_groups(results)}
        </section>
        
        <footer>
            <p>UAV Flight Log Analyzer v1.0 | Powered by Python</p>
        </footer>
    </div>
</body>
</html>"""
        
        return html
    
    def save(self, 
             results: List[CheckResult],
             filepath: str,
             metadata: Dict[str, Any] = None):
        """
        保存HTML报告到文件
        
        Args:
            results: 检测结果列表
            filepath: 输出文件路径
            metadata: 元数据
        """
        html = self.generate(results, metadata)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
            
        print(f"HTML报告已保存: {filepath}")
    
    def _get_styles(self) -> str:
        """获取CSS样式"""
        return """
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }
        
        header {
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        
        header h1 {
            font-size: 2em;
            margin-bottom: 10px;
        }
        
        .generated-time {
            opacity: 0.7;
            font-size: 0.9em;
        }
        
        section {
            padding: 30px;
            border-bottom: 1px solid #eee;
        }
        
        h2 {
            color: #333;
            margin-bottom: 20px;
            font-size: 1.5em;
        }
        
        /* 评分卡片 */
        .grade-section {
            display: flex;
            justify-content: center;
            background: #f8f9fa;
        }
        
        .grade-card {
            text-align: center;
            padding: 30px 60px;
            border: 4px solid;
            border-radius: 16px;
            background: white;
        }
        
        .grade-letter {
            font-size: 5em;
            font-weight: bold;
        }
        
        .grade-label {
            font-size: 1.2em;
            color: #666;
            margin-top: 10px;
        }
        
        /* 摘要卡片 */
        .summary-cards {
            display: flex;
            gap: 15px;
            flex-wrap: wrap;
        }
        
        .summary-card {
            flex: 1;
            min-width: 100px;
            padding: 20px;
            border-radius: 12px;
            text-align: center;
            background: #f8f9fa;
        }
        
        .summary-card .number {
            font-size: 2.5em;
            font-weight: bold;
            color: #333;
        }
        
        .summary-card .label {
            color: #666;
            margin-top: 5px;
        }
        
        .summary-card.passed { background: #d4edda; }
        .summary-card.passed .number { color: #28a745; }
        
        .summary-card.warning { background: #fff3cd; }
        .summary-card.warning .number { color: #856404; }
        
        .summary-card.error { background: #f8d7da; }
        .summary-card.error .number { color: #dc3545; }
        
        .summary-card.critical { background: #e2d5f1; }
        .summary-card.critical .number { color: #6f42c1; }
        
        /* 结果表格 */
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }
        
        th, td {
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid #eee;
        }
        
        th {
            background: #f8f9fa;
            font-weight: 600;
            color: #333;
        }
        
        tr:hover {
            background: #f8f9fa;
        }
        
        .status-badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: 500;
            color: white;
        }
        
        .status-PASS { background: #28a745; }
        .status-INFO { background: #17a2b8; }
        .status-WARNING { background: #ffc107; color: #333; }
        .status-ERROR { background: #dc3545; }
        .status-CRITICAL { background: #6f42c1; }
        
        /* 分析器分组 */
        .analyzer-group {
            margin-bottom: 25px;
            border: 1px solid #eee;
            border-radius: 12px;
            overflow: hidden;
        }
        
        .analyzer-header {
            background: #f8f9fa;
            padding: 15px 20px;
            font-weight: 600;
            color: #333;
            border-bottom: 1px solid #eee;
        }
        
        .analyzer-content {
            padding: 15px 20px;
        }
        
        .result-item {
            padding: 10px 0;
            border-bottom: 1px solid #f0f0f0;
            display: flex;
            align-items: center;
            gap: 15px;
        }
        
        .result-item:last-child {
            border-bottom: none;
        }
        
        .result-message {
            flex: 1;
        }
        
        .result-value {
            color: #666;
            font-family: monospace;
        }
        
        /* 元数据 */
        .metadata-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
            gap: 15px;
        }
        
        .metadata-item {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
        }
        
        .metadata-item .label {
            font-size: 0.85em;
            color: #666;
            margin-bottom: 5px;
        }
        
        .metadata-item .value {
            font-weight: 600;
            color: #333;
        }
        
        footer {
            text-align: center;
            padding: 20px;
            color: #666;
            font-size: 0.9em;
            background: #f8f9fa;
        }
        """
    
    def _generate_summary(self, results: List[CheckResult]) -> Dict[str, int]:
        """生成摘要统计"""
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
        """计算飞行评分"""
        weights = GRADE_CONFIG["weights"]
        grade_thresholds = GRADE_CONFIG["grade_thresholds"]
        
        total_penalty = sum(weights.get(r.severity, 0) for r in results)
        
        grade = "F"
        for g, threshold in sorted(grade_thresholds.items(), key=lambda x: x[1]):
            if total_penalty <= threshold:
                grade = g
                break
        
        return {"grade": grade, "penalty": total_penalty}
    
    def _generate_metadata_section(self, metadata: Dict) -> str:
        """生成元数据部分"""
        if not metadata:
            return ""
            
        items = ""
        for key, value in metadata.items():
            items += f"""
            <div class="metadata-item">
                <div class="label">{key}</div>
                <div class="value">{value}</div>
            </div>"""
        
        return f"""
        <section class="metadata-section">
            <h2>📁 飞行信息</h2>
            <div class="metadata-grid">
                {items}
            </div>
        </section>"""
    
    def _generate_results_table(self, results: List[CheckResult]) -> str:
        """生成结果表格"""
        rows = ""
        for r in results:
            value_str = f"{r.value:.2f}" if r.value is not None else "-"
            threshold_str = f"{r.threshold:.2f}" if r.threshold is not None else "-"
            
            rows += f"""
            <tr>
                <td>{r.analyzer}</td>
                <td>{r.check_name}</td>
                <td><span class="status-badge status-{r.severity.value}">{r.severity.value}</span></td>
                <td>{r.message}</td>
                <td>{value_str}</td>
                <td>{threshold_str}</td>
            </tr>"""
        
        return f"""
        <table>
            <thead>
                <tr>
                    <th>分析器</th>
                    <th>检测项</th>
                    <th>状态</th>
                    <th>描述</th>
                    <th>值</th>
                    <th>阈值</th>
                </tr>
            </thead>
            <tbody>
                {rows}
            </tbody>
        </table>"""
    
    def _generate_analyzer_groups(self, results: List[CheckResult]) -> str:
        """按分析器分组生成报告"""
        # 按分析器分组
        groups = {}
        for r in results:
            if r.analyzer not in groups:
                groups[r.analyzer] = []
            groups[r.analyzer].append(r)
        
        html = ""
        for analyzer, group_results in groups.items():
            items = ""
            for r in group_results:
                value_str = f"值: {r.value:.2f}" if r.value is not None else ""
                items += f"""
                <div class="result-item">
                    <span class="status-badge status-{r.severity.value}">{r.severity.value}</span>
                    <span class="result-message">{r.message}</span>
                    <span class="result-value">{value_str}</span>
                </div>"""
            
            html += f"""
            <div class="analyzer-group">
                <div class="analyzer-header">🔧 {analyzer}</div>
                <div class="analyzer-content">
                    {items}
                </div>
            </div>"""
        
        return html
