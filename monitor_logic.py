import psutil
import platform
import time
import subprocess
import os
import threading

class SystemMonitor:
    def __init__(self):
        self.os_type = platform.system()
        self.has_nvidia = False
        self.nvidia_driver_version = "N/A"
        
        if self.os_type == "Windows":
            try:
                from py3nvml import py3nvml
                py3nvml.nvmlInit()
                self.has_nvidia = True
                self.nvidia_driver_version = py3nvml.nvmlSystemGetDriverVersion()
            except: pass
            
        self.last_net_io = psutil.net_io_counters()
        self.last_net_time = time.time()
        self.hw_identity = self._get_hardware_identity()
        
        # FPS Tracking
        self.fps = 0
        self.frame_count = 0
        self.last_fps_time = time.time()

        # Alert Thresholds
        self.thresholds = {
            'cpu_temp': 90,
            'gpu_temp': 85,
            'ram_usage': 95
        }

        # History Tracking (60 points for 60 seconds at 1Hz or similar)
        self.history = {
            'cpu': [],
            'ram': [],
            'gpu': []
        }
        self.max_history = 60
        
    def _get_hardware_identity(self):
        identity = {
            "cpu_name": platform.processor(),
            "gpu_names": [],
            "os_version": f"{platform.system()} {platform.release()}",
            "driver_info": []
        }
        
        if self.os_type == "Windows":
            try:
                cpu_cmd = "wmic cpu get name"
                output = subprocess.check_output(cpu_cmd, shell=True).decode()
                lines = [l.strip() for l in output.split('\n') if l.strip()]
                if len(lines) > 1: identity["cpu_name"] = lines[1]
            except: pass
            
            if self.has_nvidia:
                try:
                    from py3nvml import py3nvml
                    device_count = py3nvml.nvmlDeviceGetCount()
                    for i in range(device_count):
                        handle = py3nvml.nvmlDeviceGetHandleByIndex(i)
                        identity["gpu_names"].append(py3nvml.nvmlDeviceGetName(handle))
                        identity["driver_info"].append(f"NVIDIA Driver: {self.nvidia_driver_version}")
                except: pass
            
            if not identity["gpu_names"]:
                try:
                    gpu_cmd = "wmic path win32_VideoController get name"
                    output = subprocess.check_output(gpu_cmd, shell=True).decode()
                    lines = [l.strip() for l in output.split('\n') if l.strip()]
                    if len(lines) > 1: identity["gpu_names"] = lines[1:]
                except: pass
        
        return identity

    def get_cpu_temp(self):
        try:
            temps = psutil.sensors_temperatures()
            if 'coretemp' in temps:
                return temps['coretemp'][0].current
            elif 'cpu_thermal' in temps:
                return temps['cpu_thermal'][0].current
            return 0
        except:
            return 0

    def get_cpu_info(self):
        try:
            return {
                "brand": self.hw_identity["cpu_name"],
                "usage": psutil.cpu_percent(interval=None),
                "cores_physical": psutil.cpu_count(logical=False),
                "cores_logical": psutil.cpu_count(logical=True),
                "freq_current": psutil.cpu_freq().current if psutil.cpu_freq() else 0,
                "temp": self.get_cpu_temp()
            }
        except: return {"brand": "Unknown", "usage": 0, "cores_physical": 0, "cores_logical": 0, "freq_current": 0, "temp": 0}

    def get_ram_info(self):
        try:
            ram = psutil.virtual_memory()
            return {
                "total": ram.total / (1024**3),
                "used": ram.used / (1024**3),
                "percent": ram.percent
            }
        except: return {"total": 0, "used": 0, "percent": 0}

    def get_gpu_info(self):
        gpus_info = []
        if self.os_type == "Windows" and self.has_nvidia:
            try:
                from py3nvml import py3nvml
                device_count = py3nvml.nvmlDeviceGetCount()
                for i in range(device_count):
                    handle = py3nvml.nvmlDeviceGetHandleByIndex(i)
                    mem = py3nvml.nvmlDeviceGetMemoryInfo(handle)
                    util = py3nvml.nvmlDeviceGetUtilizationRates(handle)
                    temp = py3nvml.nvmlDeviceGetTemperature(handle, 0)
                    gpus_info.append({
                        "name": py3nvml.nvmlDeviceGetName(handle),
                        "load": util.gpu,
                        "memory_total": mem.total / (1024**2),
                        "memory_used": mem.used / (1024**2),
                        "temperature": temp
                    })
            except: pass
        
        if not gpus_info:
            for name in self.hw_identity["gpu_names"]:
                gpus_info.append({"name": name, "load": 0, "memory_total": 0, "memory_used": 0, "temperature": 0})
        
        return gpus_info

    def get_network_info(self):
        try:
            current_net_io = psutil.net_io_counters()
            current_time = time.time()
            elapsed = current_time - self.last_net_time
            if elapsed <= 0: elapsed = 1
            dl = (current_net_io.bytes_recv - self.last_net_io.bytes_recv) / elapsed
            ul = (current_net_io.bytes_sent - self.last_net_io.bytes_sent) / elapsed
            self.last_net_io = current_net_io
            self.last_net_time = current_time
            return {"download_speed": dl, "upload_speed": ul}
        except: return {"download_speed": 0, "upload_speed": 0}

    def get_process_info(self, top_n=15):
        processes = []
        try:
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
                try:
                    processes.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'] or "Unknown",
                        'cpu': proc.info['cpu_percent'] or 0,
                        'mem': (proc.info['memory_info'].rss / (1024**2)) if proc.info['memory_info'] else 0
                    })
                except: continue
        except: pass
        processes.sort(key=lambda x: x['cpu'], reverse=True)
        return processes[:top_n]

    def update_fps(self):
        self.frame_count += 1
        now = time.time()
        elapsed = now - self.last_fps_time
        if elapsed >= 1.0:
            self.fps = self.frame_count / elapsed
            self.frame_count = 0
            self.last_fps_time = now
        return self.fps

    def get_all_stats(self):
        cpu = self.get_cpu_info()
        ram = self.get_ram_info()
        gpus = self.get_gpu_info()

        # Update History
        self.history['cpu'].append(cpu['usage'])
        self.history['ram'].append(ram['percent'])
        gpu_load = gpus[0]['load'] if gpus else 0
        self.history['gpu'].append(gpu_load)

        for key in self.history:
            if len(self.history[key]) > self.max_history:
                self.history[key].pop(0)
        
        # Check for alerts
        alerts = []
        if cpu['temp'] > self.thresholds['cpu_temp']:
            alerts.append(f"CPU OVERHEAT: {cpu['temp']}C")
        for gpu in gpus:
            if gpu['temperature'] > self.thresholds['gpu_temp']:
                alerts.append(f"GPU OVERHEAT: {gpu['temperature']}C")
        if ram['percent'] > self.thresholds['ram_usage']:
            alerts.append(f"RAM CRITICAL: {ram['percent']}%")

        return {
            "identity": self.hw_identity,
            "cpu": cpu,
            "ram": ram,
            "gpus": gpus,
            "network": self.get_network_info(),
            "processes": self.get_process_info(),
            "fps": self.update_fps(),
            "alerts": alerts,
            "history": self.history
        }
