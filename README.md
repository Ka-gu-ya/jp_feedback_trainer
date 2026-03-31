# jp-feedback-trainer

日语词汇反馈训练（命令行第一版）。

## 功能

- 读取 `data/选中的笔记.txt`（Anki 导出 tab 分隔 txt）
- 解析词条字段：日语单词、读音、词性、中文释义、例句、关联词/反义词
- 命令行测试模式：
  - `jp2zh`：日语 -> 中文
  - `zh2jp`：中文 -> 日语
- 宽松判分：`correct` / `partially_correct` / `wrong`
- 保存答题历史到 `records/history.json`
- 优先重复错误或不稳定词条

## 环境

- Python 3.10+

## 运行测试

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

## 启动程序

日语 -> 中文：

```bash
python -m src.quiz --mode jp2zh --count 10
```

中文 -> 日语：

```bash
python -m src.quiz --mode zh2jp --count 10
```

可选参数：

- `--notes`：词库文件路径（默认 `data/选中的笔记.txt`）
- `--history`：历史记录路径（默认 `records/history.json`）
- `--count`：题目数量
