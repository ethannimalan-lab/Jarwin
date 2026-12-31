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
    scroll_notches: int = -1
    scroll_speed: float = 1.5

    def __post_init__(self):
        for key, kind in self.__annotations__.items():
            value = getattr(self, key)
            if key == "scroll_speed":
                if type(value) not in (int, float) or not .25 <= value <= 4:
                    raise ValueError("scroll_speed must be between 0.25 and 4")
            elif key == "scroll_notches":
                if type(value) is not int or not -10 <= value <= 10:
                    raise ValueError("scroll_notches must be an integer from -10 to 10")
            elif kind is float:
                upper = 1 if key in ("detection", "presence", "tracking") else 30
                if type(value) not in (int, float) or not 0 < value <= upper:
                    raise ValueError(f"{key} must be positive and <= {upper}")
            elif type(value) is not kind or (kind is int and value < int(key != "camera")):
                raise ValueError(f"Invalid {key}")


def load():
    with (ROOT / "config.toml").open("rb") as stream:
        return Settings(**tomllib.load(stream))
