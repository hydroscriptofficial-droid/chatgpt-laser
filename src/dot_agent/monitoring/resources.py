from pathlib import Path

class ResourceMonitor:
    def _memory(self):
        values = {}
        try:
            for line in Path("/proc/meminfo").read_text().splitlines():
                key, raw = line.split(":", 1)
                values[key] = int(raw.strip().split()[0])
            total = values.get("MemTotal", 0)
            available = values.get("MemAvailable", 0)
            used = total - available
            percent = round(used * 100 / total, 1) if total else None
            return {"ram_used_percent": percent}
        except (OSError, ValueError):
            return {"ram_used_percent": "unavailable"}

    def _temperatures(self):
        readings = []
        base = Path("/sys/class/thermal")
        try:
            for item in base.glob("thermal_zone*/temp"):
                try:
                    raw = int(item.read_text().strip())
                    celsius = raw / 1000 if raw > 1000 else raw
                    if -20 <= celsius <= 150:
                        readings.append(round(celsius, 1))
                except (OSError, ValueError):
                    continue
        except OSError:
            pass
        return readings or ["unavailable"]

    def snapshot(self):
        try:
            load = Path("/proc/loadavg").read_text().split()[0]
        except OSError:
            load = "unavailable"

        return {
            "cpu_load_average_1m": load,
            **self._memory(),
            "thermal_readings_c": self._temperatures(),
        }
