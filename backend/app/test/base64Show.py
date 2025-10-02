import base64
from io import BytesIO
from PIL import Image
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

class ImageDisplayApp:
    def __init__(self, root):
        self.root = root
        self.root.title("多图片Base64展示工具")
        self.root.geometry("800x600")
        
        self.create_widgets()
        
    def create_widgets(self):
        # 输入区域
        input_frame = ttk.LabelFrame(self.root, text="输入Base64编码", padding=10)
        input_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.text_input = tk.Text(input_frame, height=10, wrap=tk.WORD)
        self.text_input.pack(fill=tk.BOTH, expand=True)
        
        # 按钮区域
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(button_frame, text="解析Base64", command=self.parse_base64).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="从文件导入", command=self.load_from_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="清空", command=self.clear_all).pack(side=tk.RIGHT, padx=5)
        
        # 结果显示区域
        self.result_frame = ttk.LabelFrame(self.root, text="图片展示", padding=10)
        self.result_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 滚动条和画布
        self.canvas = tk.Canvas(self.result_frame)
        self.scrollbar = ttk.Scrollbar(self.result_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
    def parse_base64(self):
        base64_str = self.text_input.get("1.0", tk.END).strip()
        if not base64_str:
            messagebox.showwarning("警告", "请输入Base64编码")
            return
            
        # 检测分隔符
        separator = "|||" if "|||" in base64_str else "\n" if "\n" in base64_str else None
        
        if separator:
            base64_list = [s.strip() for s in base64_str.split(separator) if s.strip()]
        else:
            base64_list = [base64_str]
            
        self.display_images(base64_list)
        
    def load_from_file(self):
        file_path = filedialog.askopenfilename(
            title="选择Base64文本文件",
            filetypes=[("文本文件", "*.txt"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                    self.text_input.delete("1.0", tk.END)
                    self.text_input.insert("1.0", content)
            except Exception as e:
                messagebox.showerror("错误", f"读取文件失败: {str(e)}")
                
    def clear_all(self):
        self.text_input.delete("1.0", tk.END)
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
            
    def display_images(self, base64_list):
        # 清空现有图片
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
            
        if not base64_list:
            messagebox.showinfo("提示", "没有有效的Base64图片数据")
            return
            
        for i, base64_str in enumerate(base64_list):
            try:
                # 处理Base64字符串
                if not base64_str.startswith("data:image/"):
                    base64_str = f"data:image/jpeg;base64,{base64_str}"
                    
                # 提取实际的Base64数据
                if "base64," in base64_str:
                    base64_data = base64_str.split("base64,")[1]
                else:
                    base64_data = base64_str
                    
                # 解码Base64
                image_data = base64.b64decode(base64_data)
                image = Image.open(BytesIO(image_data))
                
                # 创建显示区域
                frame = ttk.LabelFrame(
                    self.scrollable_frame, 
                    text=f"图片 {i+1}/{len(base64_list)} (尺寸: {image.width}x{image.height})"
                )
                frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
                
                # 显示图片
                photo = self.convert_to_tkimage(image)
                label = ttk.Label(frame, image=photo)
                label.image = photo  # 保持引用
                label.pack()
                
            except Exception as e:
                error_frame = ttk.LabelFrame(
                    self.scrollable_frame,
                    text=f"图片 {i+1} 解析失败"
                )
                error_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
                
                ttk.Label(
                    error_frame, 
                    text=f"错误: {str(e)}",
                    foreground="red"
                ).pack()
                
    def convert_to_tkimage(self, pil_image):
        from PIL import ImageTk
        return ImageTk.PhotoImage(pil_image)
        
if __name__ == "__main__":
    root = tk.Tk()
    app = ImageDisplayApp(root)
    root.mainloop()
