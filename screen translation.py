import tkinter as tk
from tkinter import messagebox
import threading
import time
import ctypes
import os
import numpy as np
from PIL import ImageGrab, Image, ImageOps, ImageEnhance
import easyocr
from deep_translator import GoogleTranslator

# ================= DPI 缩放修复 =================
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except:
        pass


# ===============================================

class SubtitleWindow(tk.Toplevel):
    """悬浮字幕窗口"""

    def __init__(self, master):
        super().__init__(master)
        self.title("实时翻译字幕")
        self.geometry("1000x150+300+700")  # 增加宽度和高度，并稍微上调位置
        self.attributes("-topmost", True)  # 永远置顶
        self.attributes("-alpha", 0.8)  # 半透明背景
        self.configure(bg="black")
        self.overrideredirect(False)  # 设为True可以去掉标题栏，但就不能拖动了。建议先False拖好位置再True

        # 字幕文本
        self.label_trans = tk.Label(self, text="等待翻译...", font=("Microsoft YaHei", 14, "bold"),
                                    bg="black", fg="#00FF00", wraplength=980)  # 相应增加 wraplength
        self.label_trans.pack(expand=True, fill="both", padx=10, pady=5)

        # 原始文本 (小字)
        self.label_orig = tk.Label(self, text="", font=("Arial", 10),  # 稍微调大原始文本字体
                                   bg="black", fg="gray", wraplength=980)  # 相应增加 wraplength
        self.label_orig.pack(side="bottom", pady=2)

    def update_text(self, trans_text, orig_text):
        self.label_trans.config(text=trans_text)
        self.label_orig.config(text=orig_text)


class AutoTranslator:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("游戏实时翻译器 (GPU)")
        self.root.geometry("400x250")  # 增加宽高

        # 状态控制
        self.is_running = False
        self.monitor_rect = None  # (x1, y1, x2, y2)
        self.last_text = ""

        # UI 组件
        tk.Label(self.root, text="状态: 停止中", font=("Arial", 10)).pack(pady=5)
        self.status_lbl = tk.Label(self.root, text="正在加载 AI 模型...", fg="blue")
        self.status_lbl.pack(pady=5)

        self.btn_start = tk.Button(self.root, text="第一步：框选区域", command=self.start_selection,
                                   state="disabled", height=2, bg="#ddd")
        self.btn_start.pack(fill="x", padx=20, pady=5)

        self.btn_stop = tk.Button(self.root, text="停止翻译", command=self.stop_translation,
                                  state="disabled", bg="#ffcccc")
        self.btn_stop.pack(fill="x", padx=20, pady=5)

        # 字幕窗口引用
        self.sub_window = None

        # 异步加载模型
        threading.Thread(target=self.init_model, daemon=True).start()

    def init_model(self):
        try:
            # 检测 GPU
            import torch
            use_gpu = torch.cuda.is_available()
            print(f"CUDA Available: {use_gpu}")

            self.reader = easyocr.Reader(['en'], gpu=use_gpu)

            self.root.after(0, lambda: self.status_lbl.config(text="AI 模型就绪 | GPU: " + str(use_gpu), fg="green"))
            self.root.after(0, lambda: self.btn_start.config(state="normal", bg="#4CAF50", fg="white"))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("错误", str(e)))

    # ================= 框选逻辑 (复用之前的) =================
    def start_selection(self):
        self.root.iconify()
        self.sel_win = tk.Toplevel(self.root)
        self.sel_win.attributes("-fullscreen", True, "-alpha", 0.3, "-topmost", True)
        self.sel_win.config(bg="black")

        self.canvas = tk.Canvas(self.sel_win, bg="black", cursor="cross")
        self.canvas.pack(fill="both", expand=True)

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.sel_win.bind("<Escape>", lambda e: self.quit_sel())

    def on_press(self, event):
        self.start_x, self.start_y = event.x, event.y
        self.rect = self.canvas.create_rectangle(self.start_x, self.start_y, 1, 1, outline="#00FF00", width=2)

    def on_drag(self, event):
        self.canvas.coords(self.rect, self.start_x, self.start_y, event.x, event.y)

    def on_release(self, event):
        x1, y1, x2, y2 = min(self.start_x, event.x), min(self.start_y, event.y), max(self.start_x, event.x), max(
            self.start_y, event.y)
        self.sel_win.destroy()
        self.root.deiconify()

        if abs(x2 - x1) < 10 or abs(y2 - y1) < 10:
            return

        self.monitor_rect = (x1, y1, x2, y2)
        self.start_monitoring()

    def quit_sel(self):
        self.sel_win.destroy()
        self.root.deiconify()

    # ================= 持续翻译核心逻辑 =================
    def start_monitoring(self):
        if self.is_running: return

        self.is_running = True
        self.btn_start.config(text="正在实时翻译中...", state="disabled", bg="#ddd")
        self.btn_stop.config(state="normal", bg="#FF5722", fg="white")

        # 打开字幕窗口
        if self.sub_window is None or not self.sub_window.winfo_exists():
            self.sub_window = SubtitleWindow(self.root)

        # 开启线程
        threading.Thread(target=self.monitor_loop, daemon=True).start()

    def stop_translation(self):
        self.is_running = False
        self.btn_start.config(text="重新框选区域", state="normal", bg="#4CAF50")
        self.btn_stop.config(state="disabled", bg="#ffcccc")
        self.status_lbl.config(text="已停止")
        # 即使停止，字幕窗口也可以保留，方便用户看最后一句

    def monitor_loop(self):
        """后台死循环：截图 -> 识别 -> 翻译"""
        while self.is_running:
            try:
                # 1. 截图
                img = ImageGrab.grab(bbox=self.monitor_rect)

                # 2. 预处理 (反色+增强)
                img = img.convert('L')
                img = ImageOps.invert(img)  # 针对游戏黑底白字，如果是白底请注释这行
                img = ImageEnhance.Contrast(img).enhance(2.0)
                img = img.resize((img.width * 2, img.height * 2), Image.Resampling.LANCZOS)

                # 3. OCR 识别
                img_np = np.array(img)
                result = self.reader.readtext(img_np, detail=0, paragraph=True)
                current_text = " ".join(result).strip()

                # 4. 变化检测 (去噪)
                # 只有当文字长度>1 且 和上次不一样时才翻译
                if len(current_text) > 1 and current_text != self.last_text:
                    print(f"检测到新文本: {current_text}")

                    try:
                        translated = GoogleTranslator(source='auto', target='zh-CN').translate(current_text)
                        # 更新字幕窗口
                        if self.sub_window:
                            self.sub_window.update_text(translated, current_text)
                    except Exception as e:
                        print(f"翻译失败: {e}")

                    self.last_text = current_text

                # 休眠时间 (秒)
                # 设为 1.5 秒比较合适，太快会被 Google 封 IP，也会占用太多 GPU
                time.sleep(1)

            except Exception as e:
                print(f"Monitor Loop Error: {e}")
                time.sleep(1)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = AutoTranslator()
    app.run()