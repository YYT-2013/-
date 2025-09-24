import os
import sys
import json
import time
import psutil
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox, simpledialog, ttk
import winreg
import subprocess
import threading
import ctypes
import hashlib
import sys
import socket

def is_admin():
    """检查是否具有管理员权限"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def run_as_admin():
    """以管理员权限重新运行程序"""
    if is_admin():
        return True
        
    script = os.path.abspath(sys.argv[0])
    
    try:
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, f'"{script}"', None, 1)
        sys.exit()
    except Exception as e:
        print(f"提权失败: {e}")
    
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "权限错误", 
        "程序需要管理员权限才能运行。\n\n请右键点击程序，选择'以管理员身份运行'。"
    )
    root.destroy()
    return False

class ClassManager:
    def __init__(self):
        self.config_file = "class_manager_config.json"
        self.config = self.load_config()
        self.in_break_time = False
        self.root = None
        self.class_start_time = None
        self.class_end_time = None
        self.current_class_active = True
        self.admin_unlocked = False
        self.explorer_killed = False
        self.popup_thread = None
        self.popup_active = False
        
    def load_config(self):
        """加载配置文件"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                if "admin_password_hash" not in config:
                    config["admin_password_hash"] = self.hash_password("admin123")
                # 补充任务管理器
                if "taskmgr.exe" not in config.get("processes_to_kill", []):
                    config["processes_to_kill"].append("taskmgr.exe")
                return config
        else:
            return {
                "class_duration": 45,
                "break_duration": 10,
                "first_run": True,
                "auto_start_next": True,
                "admin_password_hash": self.hash_password("admin123"),
                "processes_to_kill": [
                    "wechat.exe", "qq.exe", "msedge.exe", "wps.exe", 
                    "winword.exe", "excel.exe", "powerpnt.exe", "outlook.exe",
                    "easiNote.exe", "explorer.exe", "chrome.exe", "firefox.exe",
                    "dingtalk.exe", "tim.exe", "taskmgr.exe"  # 新增
                ]
            }
    
    def hash_password(self, password):
        """使用SHA512哈希密码"""
        return hashlib.sha512(password.encode()).hexdigest()
    
    def verify_password(self, password):
        """验证密码"""
        return self.hash_password(password) == self.config["admin_password_hash"]
    
    def setup_class_time(self):
        """设置本节课的开始时间"""
        root = tk.Tk()
        root.title("课堂时间管理器 - 首次设置")
        root.geometry("500x550")
        root.resizable(False, False)
        root.eval('tk::PlaceWindow . center')
        
        main_frame = tk.Frame(root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        title_label = tk.Label(main_frame, text="课堂时间管理器设置", 
                              font=("Microsoft YaHei", 18, "bold"))
        title_label.pack(pady=15)
        
        time_frame = tk.Frame(main_frame)
        time_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(time_frame, text="当前时间:", font=("Microsoft YaHei", 12)).pack(side=tk.LEFT)
        current_time_label = tk.Label(time_frame, text="", font=("Microsoft YaHei", 12, "bold"))
        current_time_label.pack(side=tk.LEFT, padx=10)
        
        def update_time():
            current_time_label.config(text=datetime.now().strftime("%H:%M:%S"))
            root.after(1000, update_time)
        
        update_time()
        
        ttk.Separator(main_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        settings_frame = tk.LabelFrame(main_frame, text="课程时间设置", font=("Microsoft YaHei", 12, "bold"))
        settings_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(settings_frame, text="本节课开始时间:", font=("Microsoft YaHei", 11)).grid(row=0, column=0, sticky="e", padx=10, pady=8)
        start_time_var = tk.StringVar(value=datetime.now().strftime("%H:%M"))
        start_time_entry = tk.Entry(settings_frame, textvariable=start_time_var, font=("Microsoft YaHei", 11), width=10)
        start_time_entry.grid(row=0, column=1, padx=10, pady=8)
        tk.Label(settings_frame, text="(格式: HH:MM)", font=("Microsoft YaHei", 9), fg="gray").grid(row=0, column=2, sticky="w", padx=5)
        
        tk.Label(settings_frame, text="课程时长(分钟):", font=("Microsoft YaHei", 11)).grid(row=1, column=0, sticky="e", padx=10, pady=8)
        duration_var = tk.StringVar(value=str(self.config["class_duration"]))
        duration_entry = tk.Entry(settings_frame, textvariable=duration_var, font=("Microsoft YaHei", 11), width=10)
        duration_entry.grid(row=1, column=1, padx=10, pady=8)
        
        tk.Label(settings_frame, text="课间休息(分钟):", font=("Microsoft YaHei", 11)).grid(row=2, column=0, sticky="e", padx=10, pady=8)
        break_var = tk.StringVar(value=str(self.config["break_duration"]))
        break_entry = tk.Entry(settings_frame, textvariable=break_var, font=("Microsoft YaHei", 11), width=10)
        break_entry.grid(row=2, column=1, padx=10, pady=8)
        
        ttk.Separator(main_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        password_frame = tk.LabelFrame(main_frame, text="管理员密码设置", font=("Microsoft YaHei", 12, "bold"))
        password_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(password_frame, text="设置管理员密码:", font=("Microsoft YaHei", 11)).grid(row=0, column=0, sticky="e", padx=10, pady=5)
        password_var = tk.StringVar(value="admin123")
        password_entry = tk.Entry(password_frame, textvariable=password_var, show="*", font=("Microsoft YaHei", 11), width=15)
        password_entry.grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(password_frame, text="确认密码:", font=("Microsoft YaHei", 11)).grid(row=1, column=0, sticky="e", padx=10, pady=5)
        confirm_var = tk.StringVar(value="admin123")
        confirm_entry = tk.Entry(password_frame, textvariable=confirm_var, show="*", font=("Microsoft YaHei", 11), width=15)
        confirm_entry.grid(row=1, column=1, padx=10, pady=5)
        
        ttk.Separator(main_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)
        
        options_frame = tk.Frame(main_frame)
        options_frame.pack(fill=tk.X, pady=10)
        
        auto_var = tk.BooleanVar(value=self.config.get("auto_start_next", True))
        auto_cb = tk.Checkbutton(options_frame, text="自动开始下一节课", variable=auto_var, 
                                font=("Microsoft YaHei", 11))
        auto_cb.pack(anchor=tk.W)
        
        button_frame = tk.Frame(main_frame)
        button_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=15)
        
        result = {"success": False}
        
        def save_and_start():
            try:
                start_time = start_time_var.get()
                datetime.strptime(start_time, "%H:%M")
                
                duration = int(duration_var.get())
                break_duration = int(break_var.get())
                
                if duration <= 0 or break_duration <= 0:
                    raise ValueError("时长必须为正数")
                
                if password_var.get() != confirm_var.get():
                    messagebox.showerror("错误", "两次输入的密码不一致！")
                    return
                
                if len(password_var.get()) < 4:
                    messagebox.showerror("错误", "密码长度至少4位！")
                    return
                
            except ValueError as e:
                messagebox.showerror("错误", f"输入无效: {e}")
                return
            
            self.config.update({
                "class_duration": duration,
                "break_duration": break_duration,
                "auto_start_next": auto_var.get(),
                "admin_password_hash": self.hash_password(password_var.get()),
                "first_run": False,
                "last_class_start": start_time
            })
            self.save_config()
            
            try:
                start_hour, start_minute = map(int, start_time.split(':'))
                now = datetime.now()
                self.class_start_time = now.replace(hour=start_hour, minute=start_minute, second=0, microsecond=0)
                self.class_end_time = self.class_start_time + timedelta(minutes=duration)
            except:
                messagebox.showerror("错误", "时间设置错误！")
                return
            
            result["success"] = True
            root.quit()
            root.destroy()
        
        def cancel_exit():
            root.quit()
            root.destroy()
        
        tk.Button(button_frame, text="保存并开始", command=save_and_start, 
                 font=("Microsoft YaHei", 12), bg="#4CAF50", fg="white", 
                 width=12, height=1).pack(side=tk.LEFT, padx=20, expand=True)
        
        tk.Button(button_frame, text="取消退出", command=cancel_exit, 
                 font=("Microsoft YaHei", 12), bg="#f44336", fg="white", 
                 width=12, height=1).pack(side=tk.RIGHT, padx=20, expand=True)
        
        root.bind('<Return>', lambda e: save_and_start())
        root.bind('<Escape>', lambda e: cancel_exit())
        
        start_time_entry.focus_set()
        
        root.mainloop()
        
        return result["success"]
    
    def save_config(self):
        """保存配置"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=4)
    
    def add_to_startup(self):
        """添加到开机启动"""
        try:
            key = winreg.HKEY_CURRENT_USER
            subkey = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(key, subkey, 0, winreg.KEY_SET_VALUE) as reg_key:
                if getattr(sys, 'frozen', False):
                    exe_path = sys.executable
                else:
                    exe_path = sys.executable
                    script_path = os.path.abspath(__file__)
                    exe_path = f'"{exe_path}" "{script_path}"'
                winreg.SetValueEx(reg_key, "ClassManager", 0, winreg.REG_SZ, exe_path)
            return True
        except Exception as e:
            print(f"添加到开机启动失败: {e}")
            return False

    def kill_processes(self):
        """反复结束指定进程，确保 explorer.exe 和 taskmgr.exe 被彻底关闭"""
        if not is_admin():
            print("警告: 无管理员权限，无法结束进程")
            return []
        killed = []
        target_processes = [p.lower() for p in self.config["processes_to_kill"]]
        # 先杀普通进程
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                proc_name = proc.info['name'].lower()
                if proc_name in target_processes and proc_name not in ["explorer.exe", "taskmgr.exe"]:
                    proc.kill()
                    killed.append(proc.info['name'])
                    time.sleep(0.05)
            except Exception:
                pass
        # 反复杀 explorer.exe 和 taskmgr.exe
        for pname in ["explorer.exe", "taskmgr.exe"]:
            while True:
                found = False
                for proc in psutil.process_iter(['pid', 'name']):
                    try:
                        if proc.info['name'] and proc.info['name'].lower() == pname:
                            proc.kill()
                            found = True
                            if pname == "explorer.exe":
                                self.explorer_killed = True
                            print(f"已彻底关闭 {pname}")
                            time.sleep(0.1)
                    except Exception:
                        pass
                if not found:
                    break
            if pname not in killed:
                killed.append(pname)
        return killed

    def create_break_popup(self):
        """创建全屏锁屏弹窗，强制置顶，无法关闭/切换/最小化"""
        try:
            if self.root:
                try:
                    self.root.quit()
                    self.root.destroy()
                except:
                    pass
                self.root = None

            self.root = tk.Tk()
            self.root.title("下课时间提醒")
            self.root.overrideredirect(True)
            self.root.attributes('-topmost', True)
            # 不再设置 fullscreen，改为手动最大化
            screen_width = self.root.winfo_screenwidth()
            screen_height = self.root.winfo_screenheight()
            self.root.geometry(f"{screen_width}x{screen_height}+0+0")
            self.root.configure(bg='#FF6B6B')

            # 禁用Alt+F4等关闭
            self.root.protocol("WM_DELETE_WINDOW", lambda: None)
            self.root.bind('<Alt-F4>', lambda e: "break")
            self.root.bind('<Escape>', lambda e: "break")
            self.root.bind('<Control-Alt-Delete>', lambda e: "break")
            self.root.bind('<Key>', lambda e: "break")
            self.root.bind('<Button>', lambda e: "break")
            self.root.bind('<Motion>', lambda e: "break")

            # 主内容
            frame = tk.Frame(self.root, bg='#FF6B6B')
            frame.pack(expand=True, fill=tk.BOTH)
            tk.Label(frame, text="📚 现在是下课时间", font=("Microsoft YaHei", 72, "bold"), fg="white", bg="#FF6B6B").pack(pady=40)
            tk.Label(frame, text="请老师准时下课休息\n\n系统已彻底锁定桌面", font=("Microsoft YaHei", 36), fg="white", bg="#FF6B6B").pack(pady=20)
            time_label = tk.Label(frame, font=("Microsoft YaHei", 32, "bold"), fg="yellow", bg="#FF6B6B")
            time_label.pack(pady=30)
            next_label = tk.Label(frame, font=("Microsoft YaHei", 28), fg="white", bg="#FF6B6B")
            next_label.pack(pady=10)
            admin_label = tk.Label(frame, text="提示：Ctrl+Alt+Shift+F3 可管理员解锁", font=("Microsoft YaHei", 18), fg="yellow", bg="#FF6B6B")
            admin_label.pack(side=tk.BOTTOM, pady=30)

            # 管理员解锁
            def check_admin_unlock(event):
                ctrl = (event.state & 0x4) != 0
                alt = (event.state & 0x20000) != 0 or (event.state & 0x200) != 0
                shift = (event.state & 0x1) != 0
                if event.keysym == 'F3' and ctrl and alt and shift:
                    temp_root = tk.Tk()
                    temp_root.withdraw()
                    password = simpledialog.askstring("管理员验证", "请输入管理员密码:", parent=temp_root, show='*')
                    if password and self.verify_password(password):
                        self.admin_unlocked = True
                        if messagebox.askyesno("管理员解锁", "确定要结束限制模式吗？", parent=temp_root):
                            self.cleanup()
                            sys.exit()
                    else:
                        if password is not None:
                            messagebox.showerror("错误", "密码错误！", parent=temp_root)
                    temp_root.destroy()
            self.root.bind('<KeyPress>', check_admin_unlock)

            self.popup_active = True

            def update_display():
                if not self.popup_active:
                    return
                now = datetime.now()
                if self.class_end_time:
                    if now < self.class_end_time:
                        remain = self.class_end_time - now
                        total_seconds = int(remain.total_seconds())
                        mins = total_seconds // 60
                        secs = total_seconds % 60
                        time_label.config(text=f"距离下课还有: {mins}分{secs}秒")
                    else:
                        time_label.config(text="已下课")
                    next_class_start = self.class_end_time + timedelta(minutes=self.config["break_duration"])
                    next_label.config(text=f"下一节课: {next_class_start.strftime('%H:%M')} 开始")
                # 强制最大化和置顶
                try:
                    self.root.lift()
                    self.root.attributes('-topmost', True)
                    self.root.geometry(f"{screen_width}x{screen_height}+0+0")
                    self.root.focus_force()
                    if is_admin():
                        hwnd = self.root.winfo_id()
                        ctypes.windll.user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002)
                except:
                    pass
                self.root.after(1000, update_display)
            update_display()
            self.root.mainloop()
        except Exception as e:
            print(f"弹窗错误: {e}")
            self.popup_active = False

    def start_explorer(self):
        """启动资源管理器"""
        # 修复 explorer.exe 重复启动问题
        if self.explorer_killed:
            try:
                # 检查 explorer.exe 是否已在运行
                for proc in psutil.process_iter(['name']):
                    if proc.info['name'] and proc.info['name'].lower() == "explorer.exe":
                        self.explorer_killed = False
                        return True
                subprocess.Popen("explorer.exe", shell=True)
                self.explorer_killed = False
                print("已重新启动资源管理器")
                return True
            except Exception as e:
                print(f"启动资源管理器失败: {e}")
                return False
        return True

    def auto_set_class_time(self):
        """自动设置课程时间（用于重启后恢复）"""
        if "last_class_start" in self.config:
            try:
                start_time = self.config["last_class_start"]
                start_hour, start_minute = map(int, start_time.split(':'))
                now = datetime.now()
                self.class_start_time = now.replace(hour=start_hour, minute=start_minute, second=0, microsecond=0)
                self.class_end_time = self.class_start_time + timedelta(minutes=self.config["class_duration"])

                # 修复自动跳转下一节课的逻辑
                while self.config.get("auto_start_next", True) and now > self.class_end_time:
                    self.class_start_time = self.class_end_time + timedelta(minutes=self.config["break_duration"])
                    self.class_end_time = self.class_start_time + timedelta(minutes=self.config["class_duration"])
                    self.config["last_class_start"] = self.class_start_time.strftime("%H:%M")
                    self.save_config()

                return True
            except Exception as e:
                print(f"自动设置课程时间错误: {e}")
        return False

    def get_time_remaining(self):
        """计算距离下课还有多少时间"""
        if not self.class_end_time:
            return "未知"
        now = datetime.now()
        if now > self.class_end_time:
            return "已下课"
        remaining = self.class_end_time - now
        total_seconds = int(remaining.total_seconds())
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes}分{seconds}秒"

    def is_class_time(self):
        """检查是否在上课时间内"""
        if not self.class_start_time or not self.class_end_time:
            return False
        now = datetime.now()
        return self.class_start_time <= now <= self.class_end_time

    def should_restrict(self):
        """检查是否应该限制系统（是否在下课时间）"""
        if not self.class_start_time or not self.class_end_time:
            return False
        now = datetime.now()
        # 下课时间从本节课结束开始，到下一节课开始前结束
        next_class_start = self.class_end_time + timedelta(minutes=self.config["break_duration"])
        return self.class_end_time <= now <= next_class_start and self.current_class_active

    def monitor_class_time(self):
        """监控上课时间"""
        print("开始监控上课时间...")
        if self.class_start_time and self.class_end_time:
            print(f"本节课时间: {self.class_start_time.strftime('%H:%M')} - {self.class_end_time.strftime('%H:%M')}")
            print(f"课间休息: {self.config['break_duration']}分钟")
        print("管理员解锁快捷键: Ctrl+Alt+Shift+F3")

        now = datetime.now()
        if self.class_end_time and now > self.class_end_time:
            print("当前处于下课时间，将执行限制")

        while True:
            should_restrict_now = self.should_restrict()

            if should_restrict_now and not self.in_break_time:
                print("进入下课限制模式...")
                self.in_break_time = True
                killed = self.kill_processes()
                if killed:
                    print(f"已结束进程: {killed}")
                else:
                    print("无进程可结束或无权限结束进程")

                # 启动弹窗（主线程直接调用）
                self.popup_active = True
                self.create_break_popup()

                # 等待弹窗关闭
                time.sleep(2)

            elif not should_restrict_now and self.in_break_time:
                print("退出限制模式，恢复系统...")
                self.in_break_time = False
                self.popup_active = False

                if self.root:
                    try:
                        self.root.quit()
                        self.root.destroy()
                        self.root = None
                    except:
                        self.root = None

                self.start_explorer()

                # 修复自动进入下一节课的逻辑
                if (self.config.get("auto_start_next", True) and
                    self.class_end_time and
                    not self.current_class_active):

                    next_start = self.class_end_time + timedelta(minutes=self.config["break_duration"])
                    self.class_start_time = next_start
                    self.class_end_time = next_start + timedelta(minutes=self.config["class_duration"])
                    self.current_class_active = True
                    self.config["last_class_start"] = next_start.strftime("%H:%M")
                    self.save_config()
                    print(f"已自动设置下一节课时间: {self.class_start_time.strftime('%H:%M')}")

            # 每5秒检查一次
            time.sleep(5)

    def cleanup(self):
        """清理资源"""
        self.popup_active = False

        if self.root:
            try:
                self.root.quit()
                self.root.destroy()
            except:
                pass
            self.root = None
        self.start_explorer()

    def run(self):
        """主运行函数"""
        if not is_admin():
            if not run_as_admin():
                print("无法获取管理员权限，程序退出")
                return

        self.add_to_startup()

        if self.config.get("first_run", True):
            if not self.setup_class_time():
                print("课程时间设置取消，程序退出")
                return
        else:
            if not self.auto_set_class_time():
                if not self.setup_class_time():
                    return

        try:
            self.monitor_class_time()
        except KeyboardInterrupt:
            print("程序被用户中断")
        finally:
            self.cleanup()

def main():
    try:
        lock_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        lock_socket.bind(("localhost", 54323))
        print("程序启动成功")
    except socket.error:
        # 增加弹窗提示
        root = tk.Tk()
        root.withdraw()
        messagebox.showwarning("警告", "程序已经在运行中！")
        root.destroy()
        return

    manager = ClassManager()
    manager.run()

if __name__ == "__main__":
    main()