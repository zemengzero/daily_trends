# China Trend Watch

中国市场社交媒体风向监测系统。

每天早上自动采集中国社交媒体公开数据，识别正在升温的社会风潮、消费需求和商业机会，生成趋势分析日报。

## 项目结构

```
trend-watch-cn/
  trend_watch/
    collectors/     # 数据采集层
    processors/     # 数据处理层
    analyzers/      # 分析层
    reporters/      # 报告输出层
    storage/        # 数据存储层
    utils/          # 工具类
    main.py         # 主入口
  data/             # 数据目录
  reports/          # 报告输出
  logs/             # 日志
  config.yaml       # 配置文件
  keywords.txt      # 关键词池
```

## 安装

```bash
pip install -r requirements.txt
cp .env.example .env
```

## 运行

```bash
python -m trend_watch.main
```

## 定时运行（Windows 任务计划程序）

- 触发器：每天 7:30
- 程序：python.exe
- 参数：-m trend_watch.main
- 起始目录：项目根目录
