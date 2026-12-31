import cv2

TITLE = "Jarwin"
BONES = [(0, 5), (5, 9), (9, 13), (13, 17), (17, 0), (0, 1)] + [
    (i, i+1) for start in (1, 5, 9, 13, 17) for i in range(start, start+3)]


def display(frame, hands, status, r, last, fps, ms, title, enabled, hwnd, now, switch_hint):
    mouse_mode = "MOUSE" in status
    if mouse_mode and r.fist is not None:
        fist = r.fist
        width = frame.shape[1]
        for y in (fist.home-fist.dead_zone, fist.home+fist.dead_zone):
            cv2.line(frame, (0, round(y)), (width-1, round(y)), (104,245,185), 2)
        cv2.circle(frame, (width-22, round(fist.y)), 8, (75,198,255), -1)
    for hand in hands:
        points = hand.astype(int).tolist()
        for a, b in BONES:
            cv2.line(frame, points[a], points[b], (235, 212, 65), 2, cv2.LINE_AA)
        for point in points:
            cv2.circle(frame, point, 3, (60, 200, 255), -1, cv2.LINE_AA)
    if frame.shape[1] != 640:
        frame = cv2.resize(frame, (640, round(640*frame.shape[0]/frame.shape[1])))
    h = frame.shape[0]
    panel = cv2.copyMakeBorder(frame, 0, 176, 0, 0, cv2.BORDER_CONSTANT, value=(32, 25, 19))
    green, amber = (157, 235, 85), (75, 198, 255)

    def line(y, text, color=(235, 233, 225), size=.52):
        text = text.encode("ascii", "replace").decode()
        if cv2.getTextSize(text, 0, size, 1)[0][0] > 610:
            while cv2.getTextSize(text + "...", 0, size, 1)[0][0] > 610:
                text = text[:-1]
            text += "..."
        cv2.putText(panel, text, (14, h+y), 0, size, color, 1, cv2.LINE_AA)

    fraction = 0
    if not enabled:
        hint = "Press Ctrl+Alt+G to enable gestures"
    elif len(hands) == 2 and not switch_hint:
        hint = "Clap: show or restore desktop" if hwnd else "Focus another app to clap"
    elif mouse_mode:
        hint = "Extend index and spread thumb to aim"
        if r.held:
            hint = "Left held - move to drag, spread to release"
        elif r.fist is not None:
            hint = "Between lines: pause    Open hand: exit scroll"
        elif r.label == "aim first":
            hint = "Point at the page before closing your fist"
        elif r.tap_time is not None:
            hint = "Open thumb and index to finish the click"
        elif r.ready:
            hint = ("Tap to click or pinch and hold to drag" if r.light_taps
                    else "Pinch for 0.12 s to click, hold to drag")
    elif switch_hint:
        hint = switch_hint
    elif not hwnd:
        hint = "Select another window with Alt+Tab"
    elif r.dragging:
        hint = "Dragging - open your hand to drop" if hands else "Tracking paused"
    elif r.locked:
        hint = "Open your palm or separate both hands to reset"
    elif now < r.until:
        hint = "Wait a moment before the next gesture"
    elif r.pending:
        duration = r.c.pinch_hold if r.pending == "pinch" else r.c.point_hold
        fraction = min(1, (now-r.since)/duration)
        hint = f"Hold {r.pending} steady    {fraction:.0%}"
    elif not hands:
        hint = "Ready - bring your hand into view"
    else:
        hint = "Point with one finger or pinch to drag"
    line(23, f"{status}     Pose: {r.label}     {fps:.1f} FPS    {ms:.1f} ms",
         green if enabled else amber)
    if mouse_mode:
        text = "No hand" if r.pos is None else f"Aim: {r.pos[0]:.0%} across, {r.pos[1]:.0%} down"
        direction = "inverted" if r.inverted else "normal"
        line(51, text + (f"    {direction} {r.scroll_speed:g}x" if r.scrolling else ""), size=.56)
        line(77, "Index: left   Middle: right" +
             ("   Ctrl+Alt: I invert   = faster   - slower" if r.scrolling else ""), size=.46)
    else:
        line(51, "Target: " + title, size=.62)
        line(77, "Switch: hold two fingers up (V) or use Alt+Tab", (245, 204, 136))
    line(106, hint, green if enabled and hwnd else amber, .59)
    cv2.rectangle(panel, (14,h+114), (624,h+117), (69,58,50), -1)
    if fraction:
        cv2.rectangle(panel, (14,h+114), (14+int(610*fraction),h+117), green, -1)
    line(139, "Last: " + last)
    line(163, "Ctrl+Alt: G toggle   M switch mode   X disable   Q quit", (205,191,180), .49)
    cv2.imshow(TITLE, panel)
    return cv2.waitKey(1) != 27 and cv2.getWindowProperty(TITLE, cv2.WND_PROP_VISIBLE) >= 1
