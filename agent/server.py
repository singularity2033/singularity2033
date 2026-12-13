#!/usr/bin/env python3
"""Local-only telemetry bridge for the SINGULARITY 2033 dashboard.

Binds exclusively to 127.0.0.1. Read-only endpoint; no remote command execution.
Windows CPU/RAM metrics use the standard library. NVIDIA GPU metrics use nvidia-smi
when installed. Start with: python agent/server.py
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
import ctypes
import json
import platform
import shutil
import subprocess
import time

HOST = "127.0.0.1"
PORT = 8765
ALLOWED_ORIGINS = {
    "https://singularity2033.github.io",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "null",
}
_previous_cpu = None

def windows_cpu_percent():
    global _previous_cpu
    if platform.system() != "Windows":
        return None
    class FILETIME(ctypes.Structure):
        _fields_ = [("low", ctypes.c_ulong), ("high", ctypes.c_ulong)]
    idle, kernel, user = FILETIME(), FILETIME(), FILETIME()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)):
        return None
    def value(ft):
        return (ft.high << 32) | ft.low
    now = (value(idle), value(kernel), value(user))
    old = _previous_cpu
    _previous_cpu = now
    if old is None:
        time.sleep(0.25)
        return windows_cpu_percent()
    idle_delta = now[0] - old[0]
    total_delta = (now[1] - old[1]) + (now[2] - old[2])
    return round(max(0, min(100, 100 * (1 - idle_delta / total_delta))), 1) if total_delta else 0.0

def memory_stats():
    if platform.system() == "Windows":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MEMORYSTATUSEX()
        m.dwLength = ctypes.sizeof(m)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            total = m.ullTotalPhys / (1024 ** 3)
            used = (m.ullTotalPhys - m.ullAvailPhys) / (1024 ** 3)
            return {"percent": round(m.dwMemoryLoad, 1), "used_gb": round(used, 2), "total_gb": round(total, 2)}
    return {"percent": None, "used_gb": None, "total_gb": None}

def gpu_stats():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = subprocess.check_output(
            [exe, "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total",
             "--format=csv,noheader,nounits"], text=True, timeout=2
        ).strip().splitlines()[0]
        parts = [x.strip() for x in out.split(",")]
        return {"name": parts[0], "utilization": int(parts[1]), "temperature": int(parts[2]),
                "memory_used_mb": int(parts[3]), "memory_total_mb": int(parts[4])}
    except Exception:
        return None

def snapshot():
    mem = memory_stats()
    return {
        "ok": True,
        "platform": platform.platform(),
        "cpu_name": platform.processor() or platform.machine(),
        "cpu_percent": windows_cpu_percent(),
        "memory_percent": mem["percent"],
        "memory_used_gb": mem["used_gb"],
        "memory_total_gb": mem["total_gb"],
        "gpu": gpu_stats(),
        "timestamp": int(time.time()),
    }

class Handler(BaseHTTPRequestHandler):
    def write_headers(self):
        origin = self.headers.get("Origin", "")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
    def do_OPTIONS(self):
        origin = self.headers.get("Origin", "")
        if origin not in ALLOWED_ORIGINS:
            self.send_error(403)
            return
        self.send_response(204)
        self.write_headers()
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
    def do_GET(self):
        if self.path != "/telemetry":
            self.send_error(404)
            return
        origin = self.headers.get("Origin", "")
        if origin and origin not in ALLOWED_ORIGINS:
            self.send_error(403)
            return
        body = json.dumps(snapshot()).encode()
        self.send_response(200)
        self.headers()
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, fmt, *args):
        print("[telemetry]", fmt % args)

if __name__ == "__main__":
    print("SINGULARITY local telemetry agent")
    print("Listening only on http://127.0.0.1:%s" % PORT)
    print("Press Ctrl+C to stop.")
    HTTPServer((HOST, PORT), Handler).serve_forever()
