"""Flappy Kiro browser layer: canvas drawing, input, audio, localStorage, game loop."""

import math

import js
from pyodide.ffi import create_proxy

from game_logic import (
    Bird,
    BIRD_RADIUS,
    GROUND_Y,
    SCREEN_HEIGHT,
    JACKPOT_BONUS,
    JACKPOT_SYMBOLS,
    SCREEN_WIDTH,
    WALL_WIDTH,
    award_jackpot,
    flap,
    jackpot_due,
    jackpot_milestone,
    spin_result,
    new_game,
    random_pun,
    step,
    update_high_score,
)

HIGH_SCORE_KEY = "flappyKiroHighScore"
FRAME_MS = 1000.0 / 60.0  # game logic is tuned for 60 steps per second
MAX_STEPS_PER_FRAME = 5

SKY_COLOR = "#87ceeb"
WALL_COLOR = "#2e8b2e"
WALL_CAP_COLOR = "#1b6b1b"
WALL_CAP_HEIGHT = 20
WALL_CAP_OVERHANG = 5
GROUND_COLOR = "#2f3d52"
FONT = "bold 20px sans-serif"

canvas = js.document.getElementById("game")
ctx = canvas.getContext("2d")


# --------------------------------------------------------------------------
# Assets
# --------------------------------------------------------------------------

def _log_asset_error(name):
    def handler(*_args):
        js.console.error(f"Flappy Kiro: failed to load asset {name}")
    return handler


def _load_image(src):
    img = js.Image.new()
    status = {"loaded": False}

    def on_load(*_args):
        status["loaded"] = True

    on_error = _log_asset_error(src)
    img.onload = create_proxy(on_load)
    img.onerror = create_proxy(on_error)
    img.src = src
    return img, status


def _load_audio(src):
    try:
        audio = js.Audio.new(src)
        audio.onerror = create_proxy(_log_asset_error(src))
        return audio
    except Exception as exc:  # noqa: BLE001
        js.console.error(f"Flappy Kiro: could not create audio {src}: {exc}")
        return None


_swallow_play_error = create_proxy(
    lambda err=None: js.console.error("Flappy Kiro: audio playback failed", err)
)


def play_sound(audio):
    if audio is None:
        return
    try:
        audio.currentTime = 0
        promise = audio.play()
        if promise is not None:
            promise.catch(_swallow_play_error)
    except Exception as exc:  # noqa: BLE001
        js.console.error(f"Flappy Kiro: audio playback failed: {exc}")


ghosty_img, ghosty_status = _load_image("./assets/ghosty.png")
jump_sound = _load_audio("./assets/jump.wav")
game_over_sound = _load_audio("./assets/game_over.wav")


# --------------------------------------------------------------------------
# High score persistence
# --------------------------------------------------------------------------

def load_high_score():
    try:
        return max(0, int(js.localStorage.getItem(HIGH_SCORE_KEY)))
    except Exception:  # noqa: BLE001  (missing, unparseable, or storage blocked)
        return 0


def save_high_score(value):
    try:
        js.localStorage.setItem(HIGH_SCORE_KEY, str(int(value)))
    except Exception as exc:  # noqa: BLE001
        js.console.error(f"Flappy Kiro: could not save high score: {exc}")


# --------------------------------------------------------------------------
# Game / UI state
# --------------------------------------------------------------------------

game = {
    "state": new_game(),
    "screen": "ready",  # "ready" | "playing" | "game_over"
    "pun": "",
    "high_score": load_high_score(),
    "last_time": None,
    "accumulator": 0.0,
    "last_milestone": 0,
    "jackpot": None,  # {"start": ms, "result": [3 symbols]} while the slot machine runs
}
SPIN_BASE_MS = 1000      # first reel stops after this long
SPIN_STAGGER_MS = 450    # each later reel stops this much later
SPIN_HOLD_MS = 900       # show the final result before resuming
SYMBOL_SWAP_MS = 70      # how fast a spinning reel changes symbol


def on_action(event=None):
    """Space or click: start from the ready screen, flap while playing, restart on game over."""
    if game["screen"] == "ready":
        game["screen"] = "playing"
        game["state"] = flap(game["state"])
        play_sound(jump_sound)
    elif game["screen"] == "playing":
        game["state"] = flap(game["state"])
        play_sound(jump_sound)
    else:
        game["state"] = new_game()
        game["pun"] = ""
        game["last_milestone"] = 0
        game["jackpot"] = None
        game["screen"] = "playing"


def on_keydown(event):
    if event.code == "Space" or event.key == " ":
        event.preventDefault()
        if not event.repeat:
            on_action(event)


def end_run():
    state = game["state"]
    play_sound(game_over_sound)
    game["pun"] = random_pun()
    new_high = update_high_score(game["high_score"], state.score)
    if new_high != game["high_score"]:
        game["high_score"] = new_high
        save_high_score(new_high)
    game["screen"] = "game_over"


def update(timestamp):
    last = game["last_time"]
    game["last_time"] = timestamp
    if game["screen"] != "playing":
        game["accumulator"] = 0.0
        return
    if last is None:
        return
    jp = game["jackpot"]
    if jp is not None:
        # Game is paused while the slot machine runs.
        game["accumulator"] = 0.0
        if timestamp - jp["start"] >= SPIN_BASE_MS + 2 * SPIN_STAGGER_MS + SPIN_HOLD_MS:
            game["jackpot"] = None
        return
    game["accumulator"] += min(timestamp - last, FRAME_MS * MAX_STEPS_PER_FRAME)
    while game["accumulator"] >= FRAME_MS:
        game["accumulator"] -= FRAME_MS
        game["state"] = step(game["state"])
        if not game["state"].running:
            end_run()
            break
        if jackpot_due(game["state"].score, game["last_milestone"]):
            game["state"] = award_jackpot(game["state"])
            game["last_milestone"] = jackpot_milestone(game["state"].score)
            game["jackpot"] = {"start": timestamp, "result": spin_result()}
            game["accumulator"] = 0.0
            break


# --------------------------------------------------------------------------
# Drawing
# --------------------------------------------------------------------------

NIGHT_TOP = "#0b0b2e"
NIGHT_BOTTOM = "#3a1c5e"
NEON_COLORS = ["#ff4fd8", "#27e0ff", "#ffd23f", "#6bff6b", "#ff7a3d"]

# (x, width, top_y, neon_color_index)
TOWERS = [
    (0, 56, 430, 0), (50, 44, 380, 1), (92, 62, 460, 2), (150, 40, 410, 3),
    (320, 46, 400, 4), (362, 60, 450, 0), (420, 60, 370, 1),
]
# Fountain centres (x) at the base of the skyline.
FOUNTAINS = [118, 240, 345]

# Fixed star positions so the sky does not flicker.
STARS = [(30, 40), (90, 90), (150, 30), (210, 70), (300, 35), (360, 80),
         (420, 25), (455, 95), (60, 150), (400, 150), (20, 230), (460, 240)]


def _star_path(c, cx, cy, outer, inner, points=5):
    c.beginPath()
    for i in range(points * 2):
        r = outer if i % 2 == 0 else inner
        a = -math.pi / 2 + i * math.pi / points
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        if i == 0:
            c.moveTo(x, y)
        else:
            c.lineTo(x, y)
    c.closePath()


def _diamond_path(c, cx, cy, half_w, half_h):
    c.beginPath()
    c.moveTo(cx, cy - half_h)
    c.lineTo(cx + half_w, cy)
    c.lineTo(cx, cy + half_h)
    c.lineTo(cx - half_w, cy)
    c.closePath()


def _draw_sky(c):
    grad = c.createLinearGradient(0, 0, 0, GROUND_Y)
    grad.addColorStop(0, NIGHT_TOP)
    grad.addColorStop(1, NIGHT_BOTTOM)
    c.fillStyle = grad
    c.fillRect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
    c.fillStyle = "#ffffff"
    for x, y in STARS:
        c.fillRect(x, y, 2, 2)
    # crescent moon
    c.fillStyle = "#fff6c8"
    c.beginPath()
    c.arc(430, 60, 16, 0, math.tau)
    c.fill()
    c.fillStyle = NIGHT_TOP
    c.beginPath()
    c.arc(437, 55, 14, 0, math.tau)
    c.fill()


def _draw_sign(c, t):
    cx, cy, hw, hh = 240, 190, 150, 78
    # sign body and border
    _diamond_path(c, cx, cy, hw, hh)
    c.fillStyle = "#1a1040"
    c.fill()
    c.lineWidth = 6
    c.strokeStyle = "#ff4fd8"
    c.stroke()
    _diamond_path(c, cx, cy, hw - 14, hh - 9)
    c.lineWidth = 2
    c.strokeStyle = "#ffd23f"
    c.stroke()

    # bulbs along the four edges, chasing on/off
    corners = [(cx, cy - hh), (cx + hw, cy), (cx, cy + hh), (cx - hw, cy)]
    n = 9
    idx = 0
    for k in range(4):
        x0, y0 = corners[k]
        x1, y1 = corners[(k + 1) % 4]
        for i in range(n):
            f = i / n
            bx, by = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            lit = (idx + int(t * 4)) % 2 == 0
            c.fillStyle = "#fff3a0" if lit else "#8a7a3a"
            c.beginPath()
            c.arc(bx, by, 3.2, 0, math.tau)
            c.fill()
            idx += 1

    # text
    c.textAlign = "center"
    c.textBaseline = "middle"
    c.fillStyle = "#ffffff"
    c.font = "bold 15px sans-serif"
    c.fillText("Welcome to", cx, cy - 26)
    c.fillStyle = "#ffd23f"
    c.font = "bold 22px sans-serif"
    c.fillText("Fabulous", cx, cy - 4)
    c.fillStyle = "#27e0ff"
    c.font = "bold 17px sans-serif"
    c.fillText("LAS VEGAS", cx, cy + 20)

    # round white silver dollar discs on the side points
    for dx in (-hw + 42, hw - 42):
        c.fillStyle = "#ffffff"
        c.beginPath()
        c.arc(cx + dx, cy, 11, 0, math.tau)
        c.fill()
        c.lineWidth = 1.5
        c.strokeStyle = "#b8bcc8"
        c.stroke()
        c.beginPath()
        c.arc(cx + dx, cy, 7, 0, math.tau)
        c.stroke()
    # two more discs near the bottom point
    for dx in (-22, 22):
        c.fillStyle = "#ffffff"
        c.beginPath()
        c.arc(cx + dx, cy + hh - 20, 8, 0, math.tau)
        c.fill()
        c.lineWidth = 1.5
        c.strokeStyle = "#b8bcc8"
        c.stroke()

    # star on top
    _star_path(c, cx, cy - hh - 16, 14, 6)
    c.fillStyle = "#ffd23f"
    c.fill()
    c.lineWidth = 1.5
    c.strokeStyle = "#fff3a0"
    c.stroke()


def _draw_towers(c, t):
    for x, w, top, ci in TOWERS:
        color = NEON_COLORS[ci]
        c.fillStyle = "#14102e"
        c.fillRect(x, top, w, GROUND_Y - top)
        # neon outline and roof strip
        c.lineWidth = 2
        c.strokeStyle = color
        c.strokeRect(x + 1, top + 1, w - 2, GROUND_Y - top - 2)
        c.fillStyle = color
        c.fillRect(x, top, w, 5)
        # lit windows
        for wy in range(top + 14, GROUND_Y - 14, 16):
            for wx in range(x + 8, x + w - 8, 12):
                on = ((wx * 7 + wy * 13) // 5) % 3 != 0
                c.fillStyle = "#ffe98a" if on else "#2a2450"
                c.fillRect(wx, wy, 5, 7)
        # blinking beacon
        if int(t * 2 + ci) % 2 == 0:
            c.fillStyle = "#ff4040"
            c.beginPath()
            c.arc(x + w / 2, top - 4, 2.5, 0, math.tau)
            c.fill()


def _draw_fountains(c, t):
    base = GROUND_Y - 4
    # shared pool
    c.fillStyle = "#1c4a8a"
    c.fillRect(100, base - 4, 262, 8)
    for i, fx in enumerate(FOUNTAINS):
        for j in range(-2, 3):
            phase = t * 3 + i * 1.3 + j * 0.9
            height = 38 + 14 * math.sin(phase) - abs(j) * 8
            spread = j * 9
            c.strokeStyle = "rgba(190, 235, 255, 0.85)"
            c.lineWidth = 2
            c.beginPath()
            c.moveTo(fx, base)
            c.quadraticCurveTo(fx + spread * 0.5, base - height * 1.4,
                               fx + spread, base - height * 0.2)
            c.stroke()
            c.fillStyle = "rgba(220, 245, 255, 0.9)"
            c.beginPath()
            c.arc(fx + spread, base - height * 0.2, 1.8, 0, math.tau)
            c.fill()


def draw_backdrop(c):
    """Las Vegas night: sky, welcome sign, neon casino towers, dancing fountains."""
    t = js.performance.now() / 1000.0
    _draw_sky(c)
    _draw_sign(c, t)
    _draw_towers(c, t)
    _draw_fountains(c, t)


def draw_wall_pairs(c, walls):
    for wall in walls:
        gap_bottom = wall.gap_top + wall.gap_size
        c.fillStyle = WALL_COLOR
        c.fillRect(wall.x, 0, WALL_WIDTH, wall.gap_top)
        c.fillRect(wall.x, gap_bottom, WALL_WIDTH, GROUND_Y - gap_bottom)
        c.fillStyle = WALL_CAP_COLOR
        cap_x = wall.x - WALL_CAP_OVERHANG
        cap_w = WALL_WIDTH + 2 * WALL_CAP_OVERHANG
        c.fillRect(cap_x, wall.gap_top - WALL_CAP_HEIGHT, cap_w, WALL_CAP_HEIGHT)
        c.fillRect(cap_x, gap_bottom, cap_w, WALL_CAP_HEIGHT)


def draw_ghosty(c, bird):
    size = BIRD_RADIUS * 2.5
    tilt = max(-0.5, min(0.7, bird.velocity_y * 0.07))
    c.save()
    c.translate(bird.x, bird.y)
    c.rotate(tilt)
    if ghosty_status["loaded"]:
        c.drawImage(ghosty_img, -size / 2, -size / 2, size, size)
    else:
        c.fillStyle = "#ffffff"
        c.fillRect(-BIRD_RADIUS, -BIRD_RADIUS, BIRD_RADIUS * 2, BIRD_RADIUS * 2)
    c.restore()


def draw_hud(c, score, high_score):
    c.fillStyle = GROUND_COLOR
    c.fillRect(0, GROUND_Y, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y)
    c.fillStyle = "#ffffff"
    c.font = FONT
    c.textAlign = "center"
    c.textBaseline = "middle"
    c.fillText(f"Score: {score} | High: {high_score}", SCREEN_WIDTH / 2,
               (GROUND_Y + SCREEN_HEIGHT) / 2)


def wrap_text(c, text, max_width):
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and c.measureText(candidate).width > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def draw_game_over(c, score, pun):
    c.fillStyle = "rgba(0, 0, 0, 0.6)"
    c.fillRect(0, 0, SCREEN_WIDTH, GROUND_Y)
    c.textAlign = "center"
    c.textBaseline = "middle"
    cx = SCREEN_WIDTH / 2
    c.fillStyle = "#ffffff"
    c.font = "bold 44px sans-serif"
    c.fillText("Game Over", cx, 200)
    c.font = "bold 28px sans-serif"
    c.fillText(f"Final score: {score}", cx, 260)
    c.font = "italic 20px sans-serif"
    c.fillStyle = "#ffd966"
    for i, line in enumerate(wrap_text(c, pun, SCREEN_WIDTH - 80)):
        c.fillText(line, cx, 320 + i * 28)
    c.font = "18px sans-serif"
    c.fillStyle = "#ffffff"
    c.fillText("Press space or click to play again", cx, 460)


def _draw_symbol(c, name, cx, cy):
    colors = {"7": "#ff3b3b", "BAR": "#ffffff", "CHERRY": "#ff4fd8",
              "BELL": "#ffd23f", "STAR": "#27e0ff"}
    c.fillStyle = colors.get(name, "#ffffff")
    c.textAlign = "center"
    c.textBaseline = "middle"
    c.font = "bold 30px sans-serif"
    c.fillText(name, cx, cy)


def draw_jackpot(c, jp, now):
    elapsed = now - jp["start"]
    c.fillStyle = "rgba(0, 0, 0, 0.65)"
    c.fillRect(0, 0, SCREEN_WIDTH, GROUND_Y)
    cx = SCREEN_WIDTH / 2
    # machine body
    c.fillStyle = "#1a1040"
    c.fillRect(cx - 190, 170, 380, 230)
    c.lineWidth = 6
    c.strokeStyle = "#ff4fd8"
    c.strokeRect(cx - 190, 170, 380, 230)
    c.textAlign = "center"
    c.textBaseline = "middle"
    c.fillStyle = "#ffd23f" if int(now / 200) % 2 == 0 else "#fff3a0"
    c.font = "bold 36px sans-serif"
    c.fillText("JACKPOT!", cx, 210)
    stopped = 0
    for i in range(3):
        rx = cx - 105 + i * 105
        c.fillStyle = "#ffffff"
        c.fillRect(rx - 45, 255, 90, 70)
        stop_at = SPIN_BASE_MS + i * SPIN_STAGGER_MS
        if elapsed >= stop_at:
            stopped += 1
            sym = jp["result"][i]
        else:
            sym = JACKPOT_SYMBOLS[int(now / SYMBOL_SWAP_MS + i) % len(JACKPOT_SYMBOLS)]
        c.save()
        c.beginPath()
        c.rect(rx - 45, 255, 90, 70)
        c.clip()
        _draw_symbol(c, sym, rx, 290)
        c.restore()
    c.font = "bold 24px sans-serif"
    if stopped == 3:
        c.fillStyle = "#6bff6b"
        c.fillText(f"+{JACKPOT_BONUS} bonus points!", cx, 365)
    else:
        c.fillStyle = "#ffffff"
        c.fillText("Spinning...", cx, 365)


def draw_ready(c, now):
    c.fillStyle = "rgba(0, 0, 0, 0.45)"
    c.fillRect(0, 0, SCREEN_WIDTH, GROUND_Y)
    cx = SCREEN_WIDTH / 2
    c.textAlign = "center"
    c.textBaseline = "middle"
    c.fillStyle = "#ffd23f"
    c.font = "bold 52px sans-serif"
    c.fillText("Flappy Kiro", cx, 330)
    c.fillStyle = "#ffffff"
    c.font = "bold 24px sans-serif"
    c.fillText("Get Ready!", cx, 380)
    if int(now / 500) % 2 == 0:
        c.fillStyle = "#27e0ff"
        c.font = "bold 20px sans-serif"
        c.fillText("Press space or click to start", cx, 430)


def draw(c):
    state = game["state"]
    draw_backdrop(c)  # first, so everything else draws on top
    if game["screen"] == "ready":
        now = js.performance.now()
        bob = state.bird.y - 100 + 8 * math.sin(now / 250.0)
        draw_ghosty(c, Bird(x=SCREEN_WIDTH / 2, y=bob, velocity_y=0.0))
        draw_hud(c, state.score, game["high_score"])
        draw_ready(c, now)
        return
    draw_wall_pairs(c, state.walls)
    draw_ghosty(c, state.bird)
    draw_hud(c, state.score, game["high_score"])
    if game["jackpot"] is not None:
        draw_jackpot(c, game["jackpot"], js.performance.now())
    if game["screen"] == "game_over":
        draw_game_over(c, state.score, game["pun"])


def frame(timestamp):
    try:
        update(timestamp)
        draw(ctx)
    except Exception as exc:  # noqa: BLE001  keep the loop alive
        js.console.error(f"Flappy Kiro: frame error: {exc}")
    js.requestAnimationFrame(frame_proxy)


frame_proxy = create_proxy(frame)
js.document.addEventListener("keydown", create_proxy(on_keydown))
canvas.addEventListener("click", create_proxy(on_action))
js.requestAnimationFrame(frame_proxy)
