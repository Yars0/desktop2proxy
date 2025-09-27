import socket
import threading
import subprocess
import platform
import ipaddress
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

class NetworkScanner:
    def __init__(self):
        self.common_ports = {
            21: 'FTP',
            22: 'SSH',
            23: 'Telnet',
            25: 'SMTP',
            53: 'DNS',
            80: 'HTTP',
            110: 'POP3',
            143: 'IMAP',
            443: 'HTTPS',
            993: 'IMAPS',
            995: 'POP3S',
            3389: 'RDP',
            5432: 'PostgreSQL',
            3306: 'MySQL',
            1433: 'MSSQL',
            5900: 'VNC',
            8080: 'HTTP-Alt',
            8443: 'HTTPS-Alt'
        }
        
        # Известные пароли для подключения
        self.common_passwords = [
            'admin', 'password', '123456', 'root', 'user',
            'guest', 'test', 'default', '1234', 'admin123'
        ]

    def get_ip_info(self, ip):
        """Получить информацию об IP адресе"""
        try:
            # Проверяем, является ли IP валидным
            ipaddress.ip_address(ip)
            
            # Получаем hostname
            try:
                hostname = socket.gethostbyaddr(ip)[0]
            except:
                hostname = "Unknown"
            
            # Определяем тип IP (приватный/публичный)
            ip_obj = ipaddress.ip_address(ip)
            if ip_obj.is_private:
                ip_type = "Private"
            else:
                ip_type = "Public"
            
            return {
                'ip': ip,
                'hostname': hostname,
                'type': ip_type,
                'valid': True
            }
        except ValueError:
            return {
                'ip': ip,
                'hostname': "Invalid IP",
                'type': "Invalid",
                'valid': False
            }

    def scan_port(self, ip, port, timeout=1):
        """Сканировать конкретный порт"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((ip, port))
            sock.close()
            
            if result == 0:
                service = self.common_ports.get(port, 'Unknown')
                return {
                    'port': port,
                    'service': service,
                    'status': 'open',
                    'protocol': self._get_protocol(port)
                }
        except:
            pass
        return None

    def _get_protocol(self, port):
        """Определить протокол по порту"""
        if port in [21, 22, 23, 25, 53, 80, 110, 143, 443, 993, 995]:
            return 'TCP'
        elif port in [53, 67, 68, 69, 123, 161, 162]:
            return 'UDP'
        else:
            return 'TCP'

    def scan_ports(self, ip, ports=None, max_threads=100):
        """Сканировать порты на IP адресе"""
        if ports is None:
            ports = list(self.common_ports.keys())
        
        open_ports = []
        
        with ThreadPoolExecutor(max_workers=max_threads) as executor:
            future_to_port = {
                executor.submit(self.scan_port, ip, port): port 
                for port in ports
            }
            
            for future in as_completed(future_to_port):
                result = future.result()
                if result:
                    open_ports.append(result)
        
        return sorted(open_ports, key=lambda x: x['port'])

    def ping_host(self, ip):
        """Проверить доступность хоста через ping"""
        try:
            # Определяем команду ping в зависимости от ОС
            if platform.system().lower() == "windows":
                cmd = ["ping", "-n", "1", "-w", "1000", ip]
            else:
                cmd = ["ping", "-c", "1", "-W", "1", ip]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            return result.returncode == 0
        except:
            return False

    def connect_to_service(self, ip, port, service):
        """Подключиться к сервису с известными паролями"""
        if service == 'SSH':
            return self._connect_ssh(ip, port)
        elif service == 'FTP':
            return self._connect_ftp(ip, port)
        elif service == 'Telnet':
            return self._connect_telnet(ip, port)
        elif service in ['HTTP', 'HTTPS']:
            return self._connect_http(ip, port, service)
        else:
            return self._connect_generic(ip, port)

    def _connect_ssh(self, ip, port):
        """Подключение к SSH"""
        try:
            import paramiko
            results = []
            
            for username in ['root', 'admin', 'user', 'ubuntu', 'pi']:
                for password in self.common_passwords:
                    try:
                        ssh = paramiko.SSHClient()
                        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                        ssh.connect(ip, port=port, username=username, 
                                  password=password, timeout=5)
                        ssh.close()
                        results.append({
                            'service': 'SSH',
                            'username': username,
                            'password': password,
                            'status': 'success'
                        })
                        return results
                    except:
                        continue
        except ImportError:
            return [{'service': 'SSH', 'status': 'paramiko_not_installed'}]
        
        return [{'service': 'SSH', 'status': 'failed'}]

    def _connect_ftp(self, ip, port):
        """Подключение к FTP"""
        try:
            from ftplib import FTP
            results = []
            
            for username in ['anonymous', 'ftp', 'admin', 'user']:
                for password in self.common_passwords + ['']:
                    try:
                        ftp = FTP()
                        ftp.connect(ip, port, timeout=5)
                        ftp.login(username, password)
                        ftp.quit()
                        results.append({
                            'service': 'FTP',
                            'username': username,
                            'password': password,
                            'status': 'success'
                        })
                        return results
                    except:
                        continue
        except ImportError:
            return [{'service': 'FTP', 'status': 'ftplib_not_available'}]
        
        return [{'service': 'FTP', 'status': 'failed'}]

    def _connect_telnet(self, ip, port):
        """Подключение к Telnet"""
        try:
            import telnetlib
            results = []
            
            for username in ['admin', 'root', 'user']:
                for password in self.common_passwords:
                    try:
                        tn = telnetlib.Telnet(ip, port, timeout=5)
                        tn.read_until(b"login: ", timeout=5)
                        tn.write(username.encode('ascii') + b"\n")
                        tn.read_until(b"Password: ", timeout=5)
                        tn.write(password.encode('ascii') + b"\n")
                        tn.read_until(b"$", timeout=5)
                        tn.close()
                        results.append({
                            'service': 'Telnet',
                            'username': username,
                            'password': password,
                            'status': 'success'
                        })
                        return results
                    except:
                        continue
        except ImportError:
            return [{'service': 'Telnet', 'status': 'telnetlib_not_available'}]
        
        return [{'service': 'Telnet', 'status': 'failed'}]

    def _connect_http(self, ip, port, service):
        """Подключение к HTTP/HTTPS"""
        try:
            import requests
            protocol = 'https' if service == 'HTTPS' else 'http'
            url = f"{protocol}://{ip}:{port}"
            
            try:
                response = requests.get(url, timeout=5, verify=False)
                return [{
                    'service': service,
                    'url': url,
                    'status_code': response.status_code,
                    'status': 'success'
                }]
            except:
                return [{'service': service, 'status': 'failed'}]
        except ImportError:
            return [{'service': service, 'status': 'requests_not_installed'}]

    def _connect_generic(self, ip, port):
        """Общее подключение к порту"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex((ip, port))
            sock.close()
            
            if result == 0:
                return [{'service': f'Port {port}', 'status': 'connected'}]
            else:
                return [{'service': f'Port {port}', 'status': 'failed'}]
        except:
            return [{'service': f'Port {port}', 'status': 'error'}]
