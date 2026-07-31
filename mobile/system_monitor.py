import psutil
import time

class SystemMonitor:
    @staticmethod
    def get_stats():
        cpu_percent = psutil.cpu_percent(interval=None)
        
        mem = psutil.virtual_memory()
        ram_percent = mem.percent
        ram_used_gb = round(mem.used / (1024**3), 1)
        ram_total_gb = round(mem.total / (1024**3), 1)
        
        # Approximate network speed
        net_io = psutil.net_io_counters()
        
        # Uptime
        uptime_seconds = time.time() - psutil.boot_time()
        hours, remainder = divmod(int(uptime_seconds), 3600)
        minutes, _ = divmod(remainder, 60)
        uptime_str = f"{hours}h {minutes}m"
        
        # Battery if available
        battery = psutil.sensors_battery()
        battery_percent = battery.percent if battery else 100
        is_plugged = battery.power_plugged if battery else True
        
        return {
            "cpu": cpu_percent,
            "ram_percent": ram_percent,
            "ram_text": f"{ram_used_gb} / {ram_total_gb} GB",
            "uptime": uptime_str,
            "battery": battery_percent,
            "is_plugged": is_plugged,
            "net_bytes_sent": net_io.bytes_sent,
            "net_bytes_recv": net_io.bytes_recv
        }
