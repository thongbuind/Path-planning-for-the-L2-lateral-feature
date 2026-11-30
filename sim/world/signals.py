"""Chương trình đèn tín hiệu theo OpenSCENARIO TrafficSignalController. Chỉ để log, hiển thị và kiểm
cảnh; planner và ACC không nhận tín hiệu.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SignalPhase:
    name: str
    duration_s: float
    states: tuple[tuple[str, str], ...]  # (id tín hiệu, trạng thái), ví dụ ("sg1", "green").


@dataclass(frozen=True, slots=True)
class SignalProgram:
    """Các pha lặp vòng từ delay_s; trước delay_s dùng trạng thái của pha đầu."""

    name: str
    phases: tuple[SignalPhase, ...]
    delay_s: float = 0.0

    def __post_init__(self) -> None:
        if not self.phases or any(not p.duration_s > 0 for p in self.phases) or self.delay_s < 0:
            raise ValueError("a signal program needs phases with positive duration")

    @property
    def cycle_s(self) -> float:
        return sum(p.duration_s for p in self.phases)

    def phase_at(self, t_s: float) -> SignalPhase:
        u = (t_s - self.delay_s) % self.cycle_s if t_s >= self.delay_s else 0.0
        for phase in self.phases:
            if u < phase.duration_s:
                return phase
            u -= phase.duration_s
        return self.phases[-1]

    def state_at(self, t_s: float) -> dict[str, str]:
        return dict(self.phase_at(t_s).states)

    def changes(self, end_s: float) -> list[tuple[float, str]]:
        """(thời điểm, tên pha) mỗi lần đổi pha tới end_s, để ghi log."""
        out, t = [(0.0, self.phases[0].name)], self.delay_s
        k = 0
        while t <= end_s:
            out.append((t, self.phases[k % len(self.phases)].name))
            t += self.phases[k % len(self.phases)].duration_s
            k += 1
        return out
