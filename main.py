"""Jarwin desktop application. No network or frame storage."""
import argparse
from contextlib import closing
from time import perf_counter

import cv2

from camera import Camera
from pointer import Pointer
from windows import Mouse
from selector import Selector
from config import load
from gestures import Recognizer
from preview import display
from tracking import Tracker
from windows import Shortcuts, Windows, dpi_aware, target, window_title


def run(args):
    cfg = load()
    preview = cfg.preview and not args.no_preview
    dpi_aware(-4)
    cv2.setNumThreads(1)
    device = Mouse(args.dry_run, cfg.scroll_notches)
    windows = Windows(cfg.drag_gain, args.dry_run)
    print("Ctrl+Alt+G toggle | Ctrl+Alt+M switch mode | Ctrl+Alt+X disable | Ctrl+Alt+Q quit", flush=True)
    if args.dry_run:
        print("Dry run: no window actions.")
    last = "No commands yet"
    if preview:
        cv2.namedWindow("Jarwin", cv2.WINDOW_AUTOSIZE)
    if cfg.scroll_notches:
        print("Ctrl+Alt+I invert | Ctrl+Alt+= faster | Ctrl+Alt+- slower", flush=True)
    with Shortcuts(cfg.scroll_notches, cfg.scroll_speed, args.mouse) as keys, closing(Tracker(cfg)) as tracker, Camera(cfg) as camera, closing(Selector(args.dry_run)) as selector, closing(device):
        state = None
        count = samples = 0
        total = elapsed_ms = fps = avg = 0
        last_frame = perf_counter()
        while not keys.quit.is_set():
            if state != keys.state:
                device.close()
                selector.close()
                state = keys.state
                mouse = device if keys.mouse_mode else None
                if preview:
                    cv2.setWindowProperty("Jarwin", cv2.WND_PROP_TOPMOST, int(not mouse))
                enabled = state[0]
                recognizer = Recognizer(cfg)
                pointer = Pointer(cfg.mouse_light_taps, cfg.scroll_notches != 0)
                scroll_target = None
                mode_prefix = 'MOUSE ' if mouse else 'WINDOWS '
                windows.drag = None
                mode = mode_prefix + ("TEST " if args.dry_run else "") + ("ON" if enabled else "OFF")
                print(mode, flush=True)
            sample = camera.read()
            if mouse and mouse.held and perf_counter()-last_frame > .18:
                mouse.close()
                pointer.reset()
            if sample is None:
                if perf_counter()-last_frame > (3 if count else 20):
                    raise RuntimeError("Camera timed out. Try another camera index.")
                if preview and count and cv2.waitKey(1) == 27:
                    break
                continue
            captured, frame = sample
            last_frame = perf_counter()
            if last_frame-captured > cfg.lost:
                continue
            if cfg.mirror:
                cv2.flip(frame, 1, frame)
            hands = tracker.detect(frame, captured)
            hwnd = 1 if args.dry_run else target(desktop=len(hands) == 2)
            if preview:
                title = "Simulation only" if args.dry_run else window_title(hwnd)
            two_hands = len(hands) == 2
            if mouse and two_hands:
                mouse.close()
                pointer.reset()
            if mouse and not two_hands:
                recognizer.history.clear()
                recognizer.neutral_since = None
                if mouse.scroll_notches != keys.scroll_notches:
                    mouse.scroll_notches = keys.scroll_notches
                    print("Scroll:", "inverted" if mouse.scroll_notches < 0 else "normal", flush=True)
                pointer.inverted = mouse.scroll_notches < 0
                if pointer.scroll_speed != keys.scroll_speed:
                    pointer.scroll_speed = keys.scroll_speed
                    print(f"Scroll speed: {pointer.scroll_speed:g}x", flush=True)
                if perf_counter()-captured >= cfg.lost:
                    mouse.close()
                    pointer.reset()
                    continue
                if pointer.fist is None:
                    scroll_target = hwnd
                elif hwnd != scroll_target:
                    pointer.reset()
                    last = "Scroll stopped: focus changed"
                action = pointer.update(hands if captured >= recognizer.until else [],
                                        captured, frame.shape[1::-1])
                if action == "release":
                    mouse.close()
                    if enabled:
                        last = ("Test " if args.dry_run else "") + pointer.label.capitalize()
                    action = None
                if (enabled and action and state == keys.state and not keys.quit.is_set()
                        and perf_counter()-captured < cfg.lost):
                    try:
                        result = mouse.execute(action, pointer.pos)
                        if action == "press" and not mouse.held:
                            pointer.reset()
                        if result and (result != last or pointer.fist is None):
                            last = result
                            print(last, flush=True)
                    except (OSError, RuntimeError) as error:
                        mouse.close()
                        pointer.reset()
                        last = str(error)
            else:
                try:
                    selecting = (not mouse and enabled and state == keys.state and not keys.quit.is_set()
                                 and perf_counter()-captured < cfg.lost
                                 and selector.update(hands, captured, recognizer))
                except RuntimeError as error:
                    last = str(error)
                    selecting = True
                    recognizer.release(captured)
                action = None if selecting or selector.active else recognizer.update(
                    hands, captured, hwnd, frame.shape[1::-1])
                if mouse:
                    pointer.label = recognizer.label
                if (enabled and action and state == keys.state and not keys.quit.is_set()
                        and perf_counter()-captured < cfg.lost):
                    try:
                        executed = windows.execute(action, hwnd, recognizer.point)
                        if executed and action not in ("move", "release"):
                            if preview:
                                last = "Desktop toggle (Win+D)" if action == "clap" else f"{windows.last}  /  {title}"
                            print("Last:", windows.last, flush=True)
                    except (OSError, RuntimeError) as error:
                        windows.drag = None
                        recognizer.release(captured)
                        last = f"Skipped: {error}"
                        print("Action skipped:", error, flush=True)
            now = perf_counter()
            ms = (now-captured)*1000
            if not count:
                first = start = captured
                print(f"Camera {cfg.camera}: {frame.shape[1]}x{frame.shape[0]}", flush=True)
            samples += 1
            total += ms
            elapsed_ms += ms
            count += 1
            if now-start >= 1:
                fps, avg = samples/(now-start), total/samples
                start = now
                samples = total = 0
            if preview and not display(frame, hands, mode, pointer if mouse else recognizer, last, fps,
                                       avg or ms, title, enabled, hwnd, captured, selector.hint):
                break
            if args.frames and count >= args.frames:
                break
        if count:
            print(f"{count} frames, {count/(perf_counter()-first):.1f} FPS, "
                  f"mean processing {elapsed_ms/count:.1f} ms/frame")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--mouse", action="store_true", help="start in Mouse mode (default)")
    modes.add_argument("--windows", dest="mouse", action="store_false", help="start with window controls")
    parser.set_defaults(mouse=True)
    parser.add_argument("--no-preview", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="simulate all window actions")
    parser.add_argument("--frames", type=int, default=0, help="stop after N processed frames")
    return parser.parse_args(argv)


if __name__ == "__main__":
    try:
        run(parse_args())
    except KeyboardInterrupt:
        pass
    except (OSError, RuntimeError, ValueError, TypeError, cv2.error) as error:
        raise SystemExit(f"Jarwin: {error}")
    finally:
        cv2.destroyAllWindows()
