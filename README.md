# Jarwin | Finger Mouse

**Control the Windows 11 mouse with one hand and a webcam.** Point to move, pinch to click or drag, and close your fist to scroll. Finger Mouse is the main project in v0.2.0. The original [window controls](#window-controls) are still available as a separate mode.

Jarwin runs locally with Python 3.12, MediaPipe Hand Landmarker, OpenCV, NumPy and native Windows APIs. Camera frames stay in memory. Setup downloads packages and a pretrained model. The running app does not save or upload video.

## Quick start

Use Windows 11, a webcam and 64-bit Python 3.12 with the Windows Python launcher. Open PowerShell in the project folder. Run setup once, then try the preview without sending mouse input.

```powershell
.\setup.bat
.\run.bat --mouse --dry-run
```

1. Press **Ctrl+Alt+G**. Check for **MOUSE TEST ON** and a hand skeleton in the preview.
2. Aim at the middle of the frame and tap thumb to index. Check the **Last** field for the simulated action.
3. Quit with **Ctrl+Alt+Q**, then launch live mouse control.

```powershell
.\run.bat --mouse
```

**Controls start off every time.** Focus the app you want to use, then press **Ctrl+Alt+G**. Press **Ctrl+Alt+X** to disable input immediately. Tracking continues while disabled. Quit to release the camera. The launcher uses the project virtual environment automatically.

## Finger Mouse gestures

Keep one hand in view. Start with your index finger extended and thumb apart. The view is mirrored, and the middle 68% of the frame maps to your primary display.

| To do this | Move your hand like this |
| --- | --- |
| Move the pointer | Aim with your index fingertip. |
| Left-click | Bring thumb and index together and reopen. A quick partial pinch can also click when you reopen. |
| Drag and drop | Pinch fully, wait for **Left held**, move your hand, then spread your fingers. |
| Right-click | Touch thumb to middle finger for about 0.15 seconds. |
| Scroll | Point over the page, then close a fist for about 0.12 seconds. Move it vertically while keeping it closed. |
| Exit scrolling | Open your hand. Close again at a different height to recenter. |

Jarwin uses up to 300 ms of recent cursor positions and the speed at which your fingers close to recover your aim before your fingertip bends. Separate your fingers between clicks. Losing tracking releases a held mouse button.

### Scrolling by fist height

The two green lines mark a pause zone around the height where you closed your fist. The orange dot tracks your hand. The cursor stays parked so the page remains under it.

| Fist position | Default behavior |
| --- | --- |
| Above the lines | Scroll down the page |
| Between the lines | Pause |
| Below the lines | Scroll up the page |

Hold your fist at the desired height for continuous scrolling. Outside the pause zone, doubling the distance from the starting height doubles the requested rate up to a cap of 1.22 palm lengths. Actual movement depends on camera frame rate, Windows wheel settings and the app. Switching focus or losing tracking cancels scrolling.

### Shortcuts

| Keys | Effect |
| --- | --- |
| **Ctrl+Alt+G** | Toggle gesture input |
| **Ctrl+Alt+X** | Emergency disable |
| **Ctrl+Alt+Q** | Quit and release the webcam |
| **Ctrl+Alt+I** | Reverse the scroll direction |
| **Ctrl+Alt+=** | Increase scroll speed by 0.25x |
| **Ctrl+Alt+-** | Decrease scroll speed by 0.25x |

Scroll shortcuts are active in mouse mode with scrolling enabled. The preview shows direction and speed. Use the equals key without Shift. Speed ranges from 0.25x to 4x. Shortcut changes last until you quit.

## Settings and troubleshooting

Edit [config.toml](config.toml) and restart to change the defaults.

| Setting | Default | What to change |
| --- | --- | --- |
| `scroll_speed` | `1.5` | Set to `1.0` for the original rate. |
| `scroll_notches` | `-1` | Negative inverts direction. Use `1` for fist up to scroll up, or `0` to disable. Magnitude controls wheel notches per tick. |
| `mouse_light_taps` | `true` | Use `false` to require a close pinch for 120 ms. |
| `camera` | `0` | Try `1` for another camera. |
| `width`, `height`, `fps` | 640 x 480 at 30 FPS | Requested camera mode. The driver may choose another mode. |
| `mirror` | `true` | Turn off if your camera driver already mirrors the image. |
| `preview` | `true` | Turn off or launch with `.\run.bat --mouse --no-preview`. |

- **No input** — Check for **MOUSE ON**, release keyboard modifiers and aim outside the preview. Dry run only simulates commands. Elevated apps can block input.
- **Camera disconnected** — Close competing camera apps, check Windows camera permissions and restart Jarwin. A lost camera stream can end the session.
- **Shortcut unavailable** — Close other Jarwin instances or the app using that shortcut.
- **Missed gestures** — Keep fingertips and wrist visible in even light. A pinch completed entirely between camera frames can be missed. Try dry run before changing detection, presence or tracking thresholds.

## Window controls

Running `.\run.bat` without `--mouse` starts the original window-control mode. Try `.\run.bat --dry-run` first. Select a resizable app, enable gestures and check **Target**. Show an open palm between actions.

| Gesture | Result |
| --- | --- |
| Point left or right for about half a second | Windows snap shortcut |
| Point up or down | Maximize or minimize |
| Point diagonally | Place the window in the corresponding quarter of the work area |
| Pinch and move | Restore if maximized and move the window on its current monitor |
| Bring both hands briskly together | Toggle desktop visibility with Win+D |
| Hold a V sign for 0.7 seconds | Open the Windows app switcher |

In the switcher, move the V left or right to change selection. Pinch to select or make a fist to cancel. Use Esc if Windows leaves the switcher open. Window gestures are suspended in mouse mode.

## Development and verification

Open the folder with `code .`. Close Jarwin before running tests because the suite registers global hotkeys.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\run.bat --mouse --dry-run --frames 120
```

Tests use synthetic hand landmarks, mocked mouse events and a hidden test window. The camera command reports measured throughput and mean time from frame read through processing, excluding camera buffering and display rendering. Neither check establishes physical gesture accuracy.

[Pointer recognition](pointer.py) and [fist scrolling](scroll.py) are separate from [tracking](tracking.py), [Windows input](windows.py) and the [preview](preview.py). See the [roadmap](ROADMAP.md) for planned work.
