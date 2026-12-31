# Jarwin | Finger Mouse for Windows 11

Use a webcam to move the cursor with your index finger, pinch to click and drag, and scroll by raising or lowering a closed fist. **Mouse control starts by default.**

Clap to show or restore the desktop at any time while gestures are enabled. For occasional [window snapping](#optional-window-controls), press **Ctrl+Alt+M**. The [roadmap](ROADMAP.md) describes the goal of bringing these actions together in one mode.

Jarwin uses Python 3.12, MediaPipe Hand Landmarker, OpenCV, NumPy and native Windows APIs. Setup downloads packages and a pretrained model. Camera frames stay in memory and the app does not save or upload video.

## Quick start

Use Windows 11, a webcam and 64-bit Python 3.12 with the Windows Python launcher. Run setup once from PowerShell in the project folder.

```powershell
.\setup.bat
.\run.bat --dry-run
```

1. Press **Ctrl+Alt+G** to enable simulated gestures. Look for **MOUSE TEST ON**.
2. Point, tap your thumb and index finger together, then try scrolling with a fist. Check the preview for the detected action.
3. Quit the simulation with **Ctrl+Alt+Q**. Launch the live mouse with the command below or double-click `run.bat`.

```powershell
.\run.bat
```

**Controls start off.** Focus the app you want to control and press **Ctrl+Alt+G**. **Ctrl+Alt+X** disables input immediately. Quit to release the camera.

## Mouse mode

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

## Clap in either mode

With another application focused, hold both hands apart at the same height, then bring both briskly together within half a second. Jarwin sends **Win+D** to show the desktop. Separate your hands, pause for a second and clap again to restore your previous window layout. Windows restores each window to its earlier size and position. To maximize a single window, point up in Windows mode.

Keep both palms visible as they approach. Holding them close together or moving only one hand does not trigger the shortcut. Bringing a second hand into Mouse mode stops pointer input and releases any held mouse button. The desktop shortcut may hide the preview too. Leave the desktop focused for the second clap.

## Optional window controls

Press **Ctrl+Alt+M** to switch to Windows mode and again to return to the mouse. Switching ends a drag and preserves the on/off setting. To start directly in Windows mode, run `.\run.bat --windows`.

Focus a resizable app and check **Target**. Show an open palm between actions. The preview stays on top in this mode.

| Gesture | Result |
| --- | --- |
| Point left or right for about half a second | Windows snap shortcut |
| Point up or down | Maximize or minimize |
| Point diagonally | Place the window in the corresponding quarter of the work area |
| Pinch and move | Restore if maximized and move the window on its current monitor |
| Bring both hands briskly together | Toggle desktop visibility with Win+D |
| Hold a V sign for 0.7 seconds | Open the Windows app switcher |

In the switcher, move the V left or right to change selection. Pinch to select or make a fist to cancel. Use Esc if Windows leaves the switcher open. Snapping is disabled in Mouse mode. Clapping works in both modes.

## Shared shortcuts

| Keys | Effect |
| --- | --- |
| **Ctrl+Alt+G** | Toggle gesture input |
| **Ctrl+Alt+M** | Switch between Mouse and Windows |
| **Ctrl+Alt+X** | Emergency disable |
| **Ctrl+Alt+Q** | Quit and release the webcam |
| **Ctrl+Alt+I** | Reverse the scroll direction |
| **Ctrl+Alt+=** | Increase scroll speed by 0.25x |
| **Ctrl+Alt+-** | Decrease scroll speed by 0.25x |

Scroll shortcuts adjust Mouse mode when scrolling is enabled. The preview shows direction and speed. Use the equals key without Shift. Speed ranges from 0.25x to 4x. Shortcut changes last until you quit.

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

## Development and verification

Open the folder with `code .`. Close Jarwin before running tests because the suite registers global hotkeys.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\run.bat --mouse --dry-run --frames 120
```

Tests use synthetic hand landmarks, mocked mouse events and a hidden test window. The camera command reports measured throughput and mean time from frame read through processing, excluding camera buffering and display rendering. Neither check establishes physical gesture accuracy.

[Pointer recognition](pointer.py) and [fist scrolling](scroll.py) are separate from [tracking](tracking.py), [Windows input](windows.py) and the [preview](preview.py). See the [roadmap](ROADMAP.md) for planned work.
