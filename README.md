# ticktick-weekly-report

把滴答清单 / TickTick 导出的备份 CSV，一键变成 Markdown 周报。

每周写周报时最烦的是回忆「这周到底干了啥」。如果你平时用滴答清单管日程，这个小工具可以按周把已完成任务按清单分组、按优先级排序，再附上下周临近截止的待办和已逾期事项，生成一份可以直接改改就交的周报草稿。

## 快速开始

1. 在滴答清单网页版导出备份：设置 → 备份与导入 → 生成备份，下载 CSV。
2. 运行：

```bash
# 上周的周报（写周报最常用）
python -m ticktick_weekly_report.cli backup.csv --last-week

# 指定某一周
python -m ticktick_weekly_report.cli backup.csv --week 2026-12-25

# 自定义时间段，并写入文件
python -m ticktick_weekly_report.cli backup.csv --from 2026-12-21 --to 2026-12-27 -o weekly.md
```

也可以安装后使用命令：

```bash
pip install .
ticktick-weekly-report backup.csv --last-week
```

先拿示例数据试一下：

```bash
python -m ticktick_weekly_report.cli examples/sample-backup.csv --week 2026-12-25
```

输出示例：

```markdown
# 周报（2026-12-21 ~ 2026-12-27）

本周完成 **4** 项。

## 本周完成

### 工作

- [高] 完成某客户方案初稿（12-23）
  - [中] 核对方案报价明细（12-23） #报价
- [中] 跟进报价确认（12-24）

### 店里

- [高] 量房并出平面图（12-25）

## 下周计划 / 待跟进

- [高] [工作] 准备下周汇报材料（截止 12-29）
- [高] [店里] 整理软装灯光模板（无截止日期） #三维家
- [低] [生活] 给 NAS 做一次备份检查（截止 12-21） ⚠️已逾期
```

## 特性

- 自动跳过备份 CSV 前面的元数据行，兼容 UTF-8 BOM
- 按清单分组、按优先级（高/中/低）排序
- 附带下周临近截止的待办，并标记已逾期；无截止日期的中/高优先级待办也会列出，免得漏掉
- 子任务缩进挂在父任务下（适合一个项目拆多个节点追踪），标签以 #标签 显示
- 纯标准库实现，零依赖，Python 3.9+
- 数据只在本地处理，不联网

## 开发

```bash
python -m pytest tests/
```

## License

MIT
