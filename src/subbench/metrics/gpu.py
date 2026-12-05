"""Samples GPU memory and power with nvidia-smi while a generation runs."""

from __future__ import annotations

import shutil
import subprocess
import threading
import time


def _query() -> tuple[float, float] | None:
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used,power.draw", "--format=csv,noheader,nounits", "-i", "0"],
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.strip()
        mem, power = (float(x) for x in out.split(","))
        return mem, power
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


class GpuSampler:
    """Context manager. After exit: vram_peak_mb, vram_baseline_mb, energy_wh (trapezoidal integration)."""

    def __init__(self, interval_s: float = 0.25) -> None:
        self.interval_s = interval_s
        self.available = shutil.which("nvidia-smi") is not None
        self.samples: list[tuple[float, float, float]] = []  # (t, mem_mb, power_w)
        self.vram_baseline_mb: float | None = None
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def _run(self) -> None:
        while not self._stop.is_set():
            q = _query()
            if q:
                self.samples.append((time.perf_counter(), *q))
            self._stop.wait(self.interval_s)

    def __enter__(self) -> GpuSampler:
        if self.available:
            q = _query()
            self.vram_baseline_mb = q[0] if q else None
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()
        return self

    def __exit__(self, *exc: object) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)

    @property
    def vram_peak_mb(self) -> float | None:
        return max((s[1] for s in self.samples), default=None)

    @property
    def energy_wh(self) -> float | None:
        if len(self.samples) < 2:
            return None
        joules = 0.0
        for (t0, _, p0), (t1, _, p1) in zip(self.samples, self.samples[1:], strict=False):
            joules += (p0 + p1) / 2 * (t1 - t0)
        return joules / 3600
