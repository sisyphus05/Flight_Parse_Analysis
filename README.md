# UAV Flight Log Analyzer Demo

无人机飞行日志自动分析判读系统 - Python Demo

## 项目结构

```
uav_flight_analyzer/
├── README.md                 # 项目说明
├── requirements.txt          # 依赖包
├── config.py                 # 配置文件
├── main.py                   # 主程序入口
├── parsers/                  # 日志解析模块
│   ├── __init__.py
│   ├── base_parser.py        # 解析器基类
│   └── csv_parser.py         # CSV日志解析器
├── analyzers/                # 分析器模块
│   ├── __init__.py
│   ├── base_analyzer.py      # 分析器基类
│   ├── sensor_analyzer.py    # 传感器健康分析
│   ├── control_analyzer.py   # 控制系统分析
│   ├── gps_analyzer.py       # GPS质量分析
│   ├── battery_analyzer.py   # 电池状态分析
│   └── vibration_analyzer.py # 振动分析
├── ml_detectors/             # 机器学习检测模块
│   ├── __init__.py
│   └── statistical_detector.py  # 统计异常检测
├── reporters/                # 报告生成模块
│   ├── __init__.py
│   ├── json_reporter.py      # JSON报告
│   └── html_reporter.py      # HTML报告
├── utils/                    # 工具模块
│   ├── __init__.py
│   └── data_generator.py     # 模拟数据生成器
└── output/                   # 输出目录
```

## 环境配置 (Windows + VSCode)

### 1. 创建虚拟环境
```bash
# 在项目目录下打开终端
python -m venv venv

# 激活虚拟环境 (Windows CMD)
venv\Scripts\activate

# 激活虚拟环境 (PowerShell)
.\venv\Scripts\Activate.ps1
```

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. VSCode配置
项目已包含 `.vscode/settings.json` 配置文件

## 快速开始

### 运行Demo (使用模拟数据)
```bash
python main.py --demo
```

### 分析CSV日志文件
```bash
python main.py --file your_flight.csv
```

### 生成HTML报告
```bash
python main.py --demo --output html
```

## 检测项说明

| 分析器 | 检测项 | 阈值/条件 | 严重等级 |
|--------|--------|----------|---------|
| VibrationAnalyzer | IMU振动 | 峰峰值 > 3 m/s² | WARNING |
| GPSAnalyzer | HDOP | > 2.0 | WARNING |
| GPSAnalyzer | 卫星数 | < 6 | ERROR |
| BatteryAnalyzer | 电压 | < 3.5V/cell | CRITICAL |
| ControlAnalyzer | 姿态误差 | > 10° | ERROR |
| SensorAnalyzer | 温度 | > 70°C | WARNING |

## 参考资源
- [PX4 Flight Review](https://review.px4.io)
- [DroneKit-LA](https://github.com/dronekit/dronekit-la)
- [pyulog](https://github.com/PX4/pyulog)
