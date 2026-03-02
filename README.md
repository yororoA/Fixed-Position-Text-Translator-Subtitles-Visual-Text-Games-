## 游戏实时屏幕翻译器

一个基于 `tkinter + easyocr + deep-translator` 的**屏幕区域实时 OCR + 翻译小工具**，适合在玩外语游戏时，把指定区域的字幕/文本翻译成中文，并以悬浮字幕形式显示在屏幕上。

主要功能：
- **框选屏幕区域**：用鼠标选择游戏中需要识别的字幕区域；
- **实时 OCR 识别**：通过 `easyocr` 对选中区域持续做文字识别；
- **自动翻译成中文**：使用 `deep-translator` 调用 Google 翻译；
- **悬浮字幕窗口**：在屏幕底部显示译文和原文，类似实时字幕。

推荐用于：
- 文本在固定区域显示的场景，如：视觉文本游戏（GalGame），视频字幕翻译

---

## 环境要求

- 操作系统：Windows
- Python：建议 3.8+  
- 如需 GPU 加速，需要：
  - NVIDIA 显卡
  - 安装正确版本的 NVIDIA 驱动
  - 安装带 CUDA 的 PyTorch（见下文说明）

---

## 安装步骤

1. **（可选但推荐）创建虚拟环境**

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. **安装依赖**

项目依赖已列在 `requirements.txt` 中，包含：
- `numpy`
- `Pillow`
- `easyocr`
- `torch`（PyTorch-cu118）
- `deep-translator`

安装命令：

```bash
pip install -r requirements.txt
```

> 该版本脚本只加载了英语模型所以只支持 `en` -> `ch_sim`, 若要支持其他语种翻译为 `ch_sim`, 可在脚本 `line 88` 修改
> - **line 88**: `self.reader = easyocr.Reader(['en'], gpu=use_gpu)`, 在列表中添加语种即可, 如: `self.reader = easyocr.Reader(['en', 'ja'], gpu=use_gpu)`

> 若需要支持翻译成 `ch_sim` 外的结果, 请修改 **line 179**: `GoogleTranslator(source='auto', target='zh-CN')` 中 `target` 值

---

## 使用方法

1. 在虚拟环境中运行脚本：

```bash
python "screen translation.py"
```

2. 程序启动后：
   - 等待状态栏提示 **“AI 模型就绪”**；
   - 点击按钮 **“第一步：框选区域”**；
   - 全屏会变暗，用鼠标**拖拽框出游戏字幕区域**，松开左键确认；
   - 回到主界面后，会自动开始实时识别和翻译。

3. 屏幕上会弹出一个**悬浮字幕窗口**：
   - 上方为翻译后的中文；
   - 下方为原始英文/外语文本；
   - 窗口默认置顶，可手动拖动到合适的位置。

4. 点击 **“停止翻译”** 按钮即可暂停后台识别和翻译。

---

## 常见问题

- **提示 `CUDA Available: False`**
  - 说明当前环境没有可用的 CUDA GPU 或者未正确安装到 CUDA 版本的 torch，程序会自动使用 CPU；
  - 这是正常情况，功能不受影响，只是速度比 GPU 慢一些。

- **首次运行比较慢**
  - `easyocr` 首次会下载 OCR 模型文件，视网络情况可能需要几分钟；
  - 下载完成后再次运行会快很多。

- **Google 翻译失败**
  - 可能是网络问题或被限制访问；
  - 可以适当调大循环中的 `time.sleep` 时间，降低请求频率。

---

## 许可证

本项目使用 **MIT License**，详见 `LICENSE` 文件。
