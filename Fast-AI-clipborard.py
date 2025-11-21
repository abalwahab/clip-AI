# deps: pynput, pyperclip, openai
import os, time, platform, threading
from pynput import keyboard
import pyperclip
from openai import OpenAI
from dotenv import load_dotenv
from notifier import notify
import math
import httpx  # comes with openai; safe to import

load_dotenv()

# build one global client with HTTP/2 + tight timeouts (reused for all calls)
client = OpenAI(
    http_client=httpx.Client(http2=True, timeout=httpx.Timeout(connect=3.0, read=12.0, write=6.0, pool=3.0))
)

FAST_MODEL = "gpt-5-nano"   # fallback to "gpt-5-mini" or "gpt-4o-mini" if needed

def warmup_once():
    try:
        client.responses.create(model=FAST_MODEL, instructions="ok", input="ping", max_output_tokens=1)
    except Exception:
        pass

# call this once in main() before you start listening
# warmup_once()



IS_MAC = platform.system() == "Darwin"
MOD = keyboard.Key.cmd if IS_MAC else keyboard.Key.ctrl
kb = keyboard.Controller()
client = OpenAI()  # uses OPENAI_API_KEY from env

# <<< customize your static system text here >>>
STATIC_SYSTEM_TEXT = (
    "You are a helpful content writer. Read the selected text and re-write it using the provided tone.\n"
    "The tone is: 'Professional and concise, suitable for a technical audience'.\n"
    "Focus on clarity and precision, avoiding unnecessary jargon.\n"
    "Ensure the rewritten content is informative and well-structured.\n"
    "Do not include any personal opinions or subjective statements.\n"
    "Your response length should be similar to the original text, but aim for a more polished and professional style.\n"
    "Do not change the structure of the text, dont assume the text to be an email, if the passed content is a paragraph then return a paragraph\n"
    "and if it is a list then return a list, do not change the format of the text.\n"
)

def send_copy():
    try:
        kb.release(MOD)
    except Exception:
        pass
    time.sleep(0.03)
    kb.press(MOD); kb.press('c'); kb.release('c'); kb.release(MOD)

def call_openai_with(selection: str):
    # keep instructions completely static to maximize caching
    resp = client.responses.create(
        model=FAST_MODEL,
        instructions=STATIC_SYSTEM_TEXT,
        input=f"Selected text:\n{selection}",
        reasoning={"effort": "minimal"},   # 5-series models
        #temperature=0.2,
        max_output_tokens=min(512, max(64, len(selection) // 4))  # small, predictable cap
    )
    out = resp.output_text
    print("\n=== OpenAI Response ===\n" + out + "\n=======================\n")
    pyperclip.copy(out)
    print("(Response copied to clipboard — paste anywhere.)")
    notify("Content is ready", "OpenAI response copied to clipboard.")

def grab_selected_text():
    try:
        old_clip = pyperclip.paste()
    except Exception:
        old_clip = ""

    send_copy()

    text = ""
    for _ in range(20):  # ~0.5s
        try:
            cur = pyperclip.paste()
            if cur and cur != old_clip:
                text = cur
                break
        except Exception:
            pass
        time.sleep(0.025)

    # restore clipboard
    try:
        pyperclip.copy(old_clip if old_clip is not None else "")
    except Exception:
        pass

    if not text:
        print("\n(No text captured. Nothing selected or app blocked copy.)\n")
        return

    print("\n=== Selected Text ===\n" + (text[:1000] + ("..." if len(text) > 1000 else "")) + "\n=====================\n")
    call_openai_with(text)

def on_hotkey():
    threading.Thread(target=grab_selected_text, daemon=True).start()

def main():
    warmup_once()
    print("Running. Hotkey: Cmd+0 (macOS) / Ctrl+0 (Windows). Press ESC to quit.")
    combos = {
        # Mac: Cmd+Option+Shift+U (rare, not used by browsers/editors)
        "<cmd>+<alt>+<shift>+w": on_hotkey,

        # Windows: Ctrl+Alt+Shift+U
        "<ctrl>+<alt>+<shift>+w": on_hotkey,
        }
    with keyboard.GlobalHotKeys(combos) as h, keyboard.Listener(
        on_press=lambda k: (h.stop(), False)[1] if k == keyboard.Key.esc else None
    ) as _:
        h.join()

if __name__ == "__main__":
    main()
