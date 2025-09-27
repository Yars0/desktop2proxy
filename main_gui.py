import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, simpledialog
import threading
from network_scanner import NetworkScanner
from remote_access import RemoteAccessManager
import json
import os

class NetworkScannerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Network Scanner - Поиск потерянных IP адресов")
        self.root.geometry("1200x800")
        self.root.configure(bg='#f0f0f0')
        
        self.scanner = NetworkScanner()
        self.remote_manager = RemoteAccessManager()
        self.scanning = False
        self.custom_passwords = []
        
        self.setup_ui()
        
    def setup_ui(self):
        # Главный фрейм
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Настройка растягивания
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Заголовок
        title_label = ttk.Label(main_frame, text="🔍 Network Scanner - Расширенная версия", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=4, pady=(0, 20))
        
        # Ввод IP адреса
        ttk.Label(main_frame, text="IP адрес:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.ip_entry = ttk.Entry(main_frame, width=20)
        self.ip_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 0), pady=5)
        self.ip_entry.insert(0, "192.168.1.1")
        
        # Кнопки управления
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=1, column=2, padx=(10, 0), pady=5)
        
        self.scan_button = ttk.Button(button_frame, text="Сканировать", 
                                     command=self.start_scan)
        self.scan_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.remote_scan_button = ttk.Button(button_frame, text="Удаленный доступ", 
                                           command=self.start_remote_scan)
        self.remote_scan_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.connect_button = ttk.Button(button_frame, text="Подключиться", 
                                        command=self.connect_to_selected,
                                        state=tk.DISABLED)
        self.connect_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # Кнопка управления паролями
        self.password_button = ttk.Button(button_frame, text="Пароли", 
                                         command=self.manage_passwords)
        self.password_button.pack(side=tk.LEFT)
        
        # Прогресс бар
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
        # Информация об IP
        info_frame = ttk.LabelFrame(main_frame, text="Информация об IP", padding="10")
        info_frame.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        info_frame.columnconfigure(1, weight=1)
        
        self.ip_info_text = tk.Text(info_frame, height=4, width=50)
        self.ip_info_text.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        # Результаты сканирования
        results_frame = ttk.LabelFrame(main_frame, text="Результаты сканирования", padding="10")
        results_frame.grid(row=4, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        # Таблица результатов
        columns = ('Port', 'Service', 'Protocol', 'Status', 'Username', 'Password')
        self.results_tree = ttk.Treeview(results_frame, columns=columns, show='headings', height=10)
        
        for col in columns:
            self.results_tree.heading(col, text=col)
            if col in ['Port', 'Protocol']:
                self.results_tree.column(col, width=80)
            elif col in ['Username', 'Password']:
                self.results_tree.column(col, width=100)
            else:
                self.results_tree.column(col, width=120)
        
        # Скроллбар для таблицы
        scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=scrollbar.set)
        
        self.results_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Привязка события выбора
        self.results_tree.bind('<<TreeviewSelect>>', self.on_service_select)
        
        # Панель управления подключением
        connection_frame = ttk.LabelFrame(main_frame, text="Управление подключением", padding="10")
        connection_frame.grid(row=5, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        connection_frame.columnconfigure(1, weight=1)
        
        # Поля для ручного ввода учетных данных
        ttk.Label(connection_frame, text="Пользователь:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.username_entry = ttk.Entry(connection_frame, width=15)
        self.username_entry.grid(row=0, column=1, sticky=tk.W, padx=(0, 10))
        
        ttk.Label(connection_frame, text="Пароль:").grid(row=0, column=2, sticky=tk.W, padx=(0, 5))
        self.password_entry = ttk.Entry(connection_frame, width=15, show="*")
        self.password_entry.grid(row=0, column=3, sticky=tk.W, padx=(0, 10))
        
        self.manual_connect_button = ttk.Button(connection_frame, text="Подключиться вручную", 
                                               command=self.manual_connect)
        self.manual_connect_button.grid(row=0, column=4, padx=(10, 0))
        
        # Лог операций
        log_frame = ttk.LabelFrame(main_frame, text="Лог операций", padding="10")
        log_frame.grid(row=6, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        log_frame.columnconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8, width=80)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E))
        
        # Статус бар
        self.status_var = tk.StringVar()
        self.status_var.set("Готов к работе")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, 
                              relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=7, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(10, 0))
        
    def log_message(self, message):
        """Добавить сообщение в лог"""
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def manage_passwords(self):
        """Управление пользовательскими паролями"""
        dialog = PasswordManagerDialog(self.root, self.custom_passwords)
        self.root.wait_window(dialog.dialog)
        if dialog.result:
            self.custom_passwords = dialog.result
            self.log_message(f"Добавлено {len(self.custom_passwords)} пользовательских паролей")
        
    def start_scan(self):
        """Начать обычное сканирование"""
        ip = self.ip_entry.get().strip()
        if not ip:
            messagebox.showerror("Ошибка", "Введите IP адрес")
            return
            
        if self.scanning:
            messagebox.showwarning("Предупреждение", "Сканирование уже выполняется")
            return
            
        # Очистка предыдущих результатов
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        self.ip_info_text.delete(1.0, tk.END)
        
        # Запуск сканирования в отдельном потоке
        self.scanning = True
        self.scan_button.config(state=tk.DISABLED)
        self.remote_scan_button.config(state=tk.DISABLED)
        self.progress.start()
        self.status_var.set("Сканирование...")
        
        thread = threading.Thread(target=self.scan_worker, args=(ip,))
        thread.daemon = True
        thread.start()
        
    def start_remote_scan(self):
        """Начать сканирование удаленного доступа"""
        ip = self.ip_entry.get().strip()
        if not ip:
            messagebox.showerror("Ошибка", "Введите IP адрес")
            return
            
        if self.scanning:
            messagebox.showwarning("Предупреждение", "Сканирование уже выполняется")
            return
            
        # Очистка предыдущих результатов
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        self.ip_info_text.delete(1.0, tk.END)
        
        # Запуск сканирования в отдельном потоке
        self.scanning = True
        self.scan_button.config(state=tk.DISABLED)
        self.remote_scan_button.config(state=tk.DISABLED)
        self.progress.start()
        self.status_var.set("Сканирование удаленного доступа...")
        
        thread = threading.Thread(target=self.remote_scan_worker, args=(ip,))
        thread.daemon = True
        thread.start()
        
    def scan_worker(self, ip):
        """Рабочий поток для обычного сканирования"""
        try:
            self.log_message(f"Начинаем обычное сканирование {ip}")
            
            # Получение информации об IP
            self.root.after(0, self.update_ip_info, ip)
            
            # Проверка доступности
            self.log_message("Проверяем доступность хоста...")
            if not self.scanner.ping_host(ip):
                self.log_message("Хост недоступен через ping, но продолжаем сканирование портов")
            
            # Сканирование портов
            self.log_message("Сканируем порты...")
            open_ports = self.scanner.scan_ports(ip)
            
            # Обновление результатов
            self.root.after(0, self.update_results, open_ports)
            
            self.log_message(f"Сканирование завершено. Найдено {len(open_ports)} открытых портов")
            
        except Exception as e:
            self.log_message(f"Ошибка при сканировании: {str(e)}")
        finally:
            self.root.after(0, self.scan_complete)
            
    def remote_scan_worker(self, ip):
        """Рабочий поток для сканирования удаленного доступа"""
        try:
            self.log_message(f"Начинаем сканирование удаленного доступа {ip}")
            
            # Получение информации об IP
            self.root.after(0, self.update_ip_info, ip)
            
            # Сканирование удаленных сервисов
            self.log_message("Сканируем сервисы удаленного доступа...")
            results = self.remote_manager.scan_remote_services(ip, self.custom_passwords)
            
            # Обновление результатов
            self.root.after(0, self.update_remote_results, results)
            
            self.log_message(f"Сканирование удаленного доступа завершено. Найдено {len(results)} сервисов")
            
        except Exception as e:
            self.log_message(f"Ошибка при сканировании удаленного доступа: {str(e)}")
        finally:
            self.root.after(0, self.scan_complete)
            
    def update_ip_info(self, ip):
        """Обновить информацию об IP"""
        info = self.scanner.get_ip_info(ip)
        
        info_text = f"IP: {info['ip']}\n"
        info_text += f"Hostname: {info['hostname']}\n"
        info_text += f"Тип: {info['type']}\n"
        info_text += f"Валидный: {'Да' if info['valid'] else 'Нет'}"
        
        self.ip_info_text.insert(1.0, info_text)
        
    def update_results(self, open_ports):
        """Обновить результаты обычного сканирования"""
        for port_info in open_ports:
            self.results_tree.insert('', tk.END, values=(
                port_info['port'],
                port_info['service'],
                port_info['protocol'],
                port_info['status'],
                '',  # Username
                ''   # Password
            ))
            
    def update_remote_results(self, results):
        """Обновить результаты сканирования удаленного доступа"""
        for result in results:
            username = result.get('username', '')
            password = result.get('password', '')
            port = result.get('port', '')
            
            self.results_tree.insert('', tk.END, values=(
                port,
                result.get('protocol', ''),
                'TCP',
                result.get('status', ''),
                username,
                password
            ))
            
    def scan_complete(self):
        """Завершение сканирования"""
        self.scanning = False
        self.scan_button.config(state=tk.NORMAL)
        self.remote_scan_button.config(state=tk.NORMAL)
        self.progress.stop()
        self.status_var.set("Сканирование завершено")
        
    def on_service_select(self, event):
        """Обработка выбора сервиса"""
        selection = self.results_tree.selection()
        if selection:
            self.connect_button.config(state=tk.NORMAL)
            # Заполняем поля пользователя и пароля из выбранной строки
            item = self.results_tree.item(selection[0])
            values = item['values']
            if len(values) >= 6:
                self.username_entry.delete(0, tk.END)
                self.password_entry.delete(0, tk.END)
                self.username_entry.insert(0, values[4] or '')
                self.password_entry.insert(0, values[5] or '')
        else:
            self.connect_button.config(state=tk.DISABLED)
            
    def connect_to_selected(self):
        """Подключиться к выбранному сервису"""
        selection = self.results_tree.selection()
        if not selection:
            return
            
        item = self.results_tree.item(selection[0])
        values = item['values']
        port = values[0]
        service = values[1]
        ip = self.ip_entry.get().strip()
        username = values[4] if len(values) > 4 else ''
        password = values[5] if len(values) > 5 else ''
        
        self.log_message(f"Попытка подключения к {service} на {ip}:{port}")
        
        # Запуск подключения в отдельном потоке
        thread = threading.Thread(target=self.connect_worker, args=(ip, port, service, username, password))
        thread.daemon = True
        thread.start()
        
    def manual_connect(self):
        """Ручное подключение с пользовательскими данными"""
        ip = self.ip_entry.get().strip()
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not ip:
            messagebox.showerror("Ошибка", "Введите IP адрес")
            return
            
        if not username or not password:
            messagebox.showerror("Ошибка", "Введите пользователя и пароль")
            return
        
        # Определяем протокол по порту (если есть выбранный сервис)
        selection = self.results_tree.selection()
        if selection:
            item = self.results_tree.item(selection[0])
            values = item['values']
            port = values[0]
            service = values[1]
        else:
            # Пробуем стандартные порты
            port = 22  # SSH по умолчанию
            service = 'SSH'
        
        self.log_message(f"Ручное подключение к {service} на {ip}:{port} с пользователем {username}")
        
        # Запуск подключения в отдельном потоке
        thread = threading.Thread(target=self.manual_connect_worker, args=(ip, port, service, username, password))
        thread.daemon = True
        thread.start()
        
    def connect_worker(self, ip, port, service, username=None, password=None):
        """Рабочий поток для подключения"""
        try:
            if service in ['SSH', 'FTP', 'Telnet', 'HTTP', 'HTTPS']:
                results = self.scanner.connect_to_service(ip, port, service)
            else:
                # Используем remote_manager для других протоколов
                if service == 'RDP':
                    results = self.remote_manager.connect_rdp(ip, port, username, password, self.custom_passwords)
                elif service == 'VNC':
                    results = self.remote_manager.connect_vnc(ip, port, password, self.custom_passwords)
                else:
                    results = [{'service': service, 'status': 'unsupported'}]
            
            for result in results:
                if result.get('status') == 'success':
                    self.log_message(f"✅ Успешное подключение к {service}!")
                    if 'username' in result:
                        self.log_message(f"   Логин: {result['username']}")
                        self.log_message(f"   Пароль: {result['password']}")
                    if 'url' in result:
                        self.log_message(f"   URL: {result['url']}")
                    if 'rdp_file' in result:
                        self.log_message(f"   RDP файл: {result['rdp_file']}")
                    if 'vnc_file' in result:
                        self.log_message(f"   VNC файл: {result['vnc_file']}")
                else:
                    self.log_message(f"❌ Не удалось подключиться к {service}: {result.get('status', 'unknown error')}")
                    
        except Exception as e:
            self.log_message(f"Ошибка при подключении: {str(e)}")
            
    def manual_connect_worker(self, ip, port, service, username, password):
        """Рабочий поток для ручного подключения"""
        try:
            if service == 'SSH':
                results = self.remote_manager.connect_ssh_advanced(ip, port, username, password, [])
            elif service == 'FTP':
                results = self.remote_manager.connect_ftp_advanced(ip, port, username, password, [])
            elif service == 'RDP':
                results = self.remote_manager.connect_rdp(ip, port, username, password, [])
            elif service == 'VNC':
                results = self.remote_manager.connect_vnc(ip, port, password, [])
            else:
                results = [{'protocol': service, 'status': 'unsupported'}]
            
            for result in results:
                if result.get('status') == 'success':
                    self.log_message(f"✅ Успешное ручное подключение к {service}!")
                    if 'username' in result:
                        self.log_message(f"   Логин: {result['username']}")
                    if 'system_info' in result:
                        self.log_message(f"   Система: {result['system_info']}")
                else:
                    self.log_message(f"❌ Не удалось подключиться к {service}: {result.get('status', 'unknown error')}")
                    
        except Exception as e:
            self.log_message(f"Ошибка при ручном подключении: {str(e)}")

class PasswordManagerDialog:
    def __init__(self, parent, current_passwords):
        self.result = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Управление паролями")
        self.dialog.geometry("500x400")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Центрирование окна
        self.dialog.geometry("+%d+%d" % (parent.winfo_rootx() + 50, parent.winfo_rooty() + 50))
        
        self.setup_ui(current_passwords)
        
    def setup_ui(self, current_passwords):
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="Пользовательские пароли:", font=('Arial', 12, 'bold')).pack(anchor=tk.W, pady=(0, 10))
        
        # Список паролей
        list_frame = ttk.Frame(main_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.password_listbox = tk.Listbox(list_frame, height=10)
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.password_listbox.yview)
        self.password_listbox.configure(yscrollcommand=scrollbar.set)
        
        self.password_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Заполняем список
        for password in current_passwords:
            self.password_listbox.insert(tk.END, password)
        
        # Поле ввода нового пароля
        input_frame = ttk.Frame(main_frame)
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.new_password_entry = ttk.Entry(input_frame)
        self.new_password_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        ttk.Button(input_frame, text="Добавить", command=self.add_password).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(input_frame, text="Удалить", command=self.remove_password).pack(side=tk.RIGHT)
        
        # Кнопки управления
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Очистить все", command=self.clear_all).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="Сохранить", command=self.save_passwords).pack(side=tk.RIGHT)
        ttk.Button(button_frame, text="Отмена", command=self.cancel).pack(side=tk.RIGHT, padx=(0, 5))
        
    def add_password(self):
        password = self.new_password_entry.get().strip()
        if password and password not in [self.password_listbox.get(i) for i in range(self.password_listbox.size())]:
            self.password_listbox.insert(tk.END, password)
            self.new_password_entry.delete(0, tk.END)
        
    def remove_password(self):
        selection = self.password_listbox.curselection()
        if selection:
            self.password_listbox.delete(selection[0])
            
    def clear_all(self):
        self.password_listbox.delete(0, tk.END)
        
    def save_passwords(self):
        self.result = [self.password_listbox.get(i) for i in range(self.password_listbox.size())]
        self.dialog.destroy()
        
    def cancel(self):
        self.dialog.destroy()

def main():
    root = tk.Tk()
    app = NetworkScannerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
