from dataclasses import dataclass
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / "hand_landmarker.task"


@dataclass(frozen=True)
class Settings:
    camera: int
    width: int
    height: int
    fps: int
    mirror: bool
    preview: bool
    detection: float
    presence: float
    tracking: float
    point_hold: float
    pinch_hold: float
    release: float
    cooldown: float
    lost: float
    clap_window: float
    drag_gain: float
    mouse_light_taps: bool = True

    def __post_init__(self):
        for key, kind in self.__annotations__.items():
            value = getattr(self, key)
            if kind is float:
                upper = 1 if key in ("detection", "presence", "tracking") else 30
                if type(value) not in (int, float) or not 0 < value <= upper:
                    raise ValueError(f"{key} must be positive and <= {upper}")
            elif type(value) is not kind or (kind is int and value < int(key != "camera")):
                raise ValueError(f"Invalid {key}")


def load():
    with (ROOT / "config.toml").open("rb") as stream:
        return Settings(**tomllib.load(stream))
