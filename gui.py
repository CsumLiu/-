import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

from app import ScannerManager


class ScannerGUI:
    def __init__(self) -> None:
        self.manager = ScannerManager()
        self.root = tk.Tk()
        self.root.title("安全扫描器")
        self.root.geometry("820x640")
        self.message_queue: queue.Queue[str] = queue.Queue()
        self.file_path: str | None = None
        self.last_result: dict | None = None
        self._build_interface()
        self.root.after(100, self._process_queue)

    def _build_interface(self) -> None:
        frame = tk.Frame(self.root, padx=12, pady=12)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(frame, text="目标 URL:").grid(row=0, column=0, sticky="w")
        self.url_entry = tk.Entry(frame, width=80)
        self.url_entry.grid(row=0, column=1, columnspan=3, sticky="we", pady=2)

        tk.Button(frame, text="导入 URL 列表 (TXT)", command=self._select_file).grid(row=1, column=0, pady=6)
        self.file_label = tk.Label(frame, text="未选择文件", anchor="w")
        self.file_label.grid(row=1, column=1, columnspan=3, sticky="we")

        tk.Label(frame, text="请求超时 (秒):").grid(row=2, column=0, sticky="w", pady=6)
        self.timeout_spin = tk.Spinbox(frame, from_=3, to=30, width=6)
        self.timeout_spin.grid(row=2, column=1, sticky="w")

        tk.Label(frame, text="重试次数:").grid(row=2, column=2, sticky="w")
        self.retry_spin = tk.Spinbox(frame, from_=1, to=5, width=6)
        self.retry_spin.grid(row=2, column=3, sticky="w")

        tk.Label(frame, text="最大爬取层级:").grid(row=3, column=0, sticky="w")
        self.depth_spin = tk.Spinbox(frame, from_=1, to=4, width=6)
        self.depth_spin.grid(row=3, column=1, sticky="w")

        tk.Label(frame, text="最大页面数:").grid(row=3, column=2, sticky="w")
        self.max_pages_spin = tk.Spinbox(frame, from_=10, to=200, width=6)
        self.max_pages_spin.grid(row=3, column=3, sticky="w")

        tk.Button(frame, text="开始检测", command=self._start_scan, bg="#4CAF50", fg="white", width=12).grid(row=4, column=0, pady=12)
        tk.Button(frame, text="导出报告", command=self._export_report, bg="#2196F3", fg="white", width=12).grid(row=4, column=1, pady=12)

        self.status_text = scrolledtext.ScrolledText(frame, height=20, wrap=tk.WORD)
        self.status_text.grid(row=5, column=0, columnspan=4, sticky="nsew", pady=10)
        frame.grid_rowconfigure(5, weight=1)
        frame.grid_columnconfigure(1, weight=1)

    def _select_file(self) -> None:
        path = filedialog.askopenfilename(title="选择 TXT 文件", filetypes=[("Text Files", "*.txt")])
        if path:
            self.file_path = path
            self.file_label.config(text=path)
            self._append_text(f"已选择文件：{path}")

    def _start_scan(self) -> None:
        single_url = self.url_entry.get().strip() or None
        if not single_url and not self.file_path:
            messagebox.showwarning("输入提示", "请填写目标 URL 或选择 URL 列表文件。")
            return

        timeout = int(self.timeout_spin.get())
        retries = int(self.retry_spin.get())
        max_depth = int(self.depth_spin.get())
        max_pages = int(self.max_pages_spin.get())

        self.status_text.delete("1.0", tk.END)
        self._append_text("开始扫描...\n")
        thread = threading.Thread(
            target=self._run_scan,
            args=(single_url, self.file_path, timeout, retries, max_depth, max_pages),
            daemon=True,
        )
        thread.start()

    def _run_scan(self, single_url: str | None, file_path: str | None, timeout: int, retries: int, max_depth: int, max_pages: int) -> None:
        try:
            result = self.manager.scan_targets(
                single_url=single_url,
                file_path=file_path,
                timeout=timeout,
                retries=retries,
                max_depth=max_depth,
                max_pages=max_pages,
                update_callback=self._queue_message,
            )
            self.last_result = result
            self._queue_message("扫描完成。\n")
            self._queue_message(f"检测到漏洞数量：{result['summary']['vulnerability_count']}\n")
            self._queue_message(f"报告已生成：{result['report_paths']['json_path']}\n")
        except Exception as exc:
            self._queue_message(f"扫描过程中出现错误：{exc}\n")

    def _export_report(self) -> None:
        if not self.last_result:
            messagebox.showinfo("提示", "请先执行扫描，再导出报告。")
            return

        folder = filedialog.askdirectory(title="选择报告保存目录")
        if not folder:
            return

        vulnerabilities = self.last_result.get("vulnerabilities", [])
        summary = self.last_result.get("summary", {})
        paths = self.manager.report_generator.save_report(vulnerabilities=vulnerabilities, summary=summary, output_dir=folder)

        self._queue_message(f"报告已导出到：{paths['json_path']} 和 {paths['csv_path']}\n")

    def _append_text(self, text: str) -> None:
        self.status_text.insert(tk.END, text)
        self.status_text.see(tk.END)

    def _queue_message(self, message: str) -> None:
        self.message_queue.put(message)

    def _process_queue(self) -> None:
        while not self.message_queue.empty():
            message = self.message_queue.get_nowait()
            self._append_text(message)
        self.root.after(100, self._process_queue)

    def run(self) -> None:
        self.root.mainloop()
