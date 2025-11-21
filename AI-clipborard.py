# deps: pynput, pyperclip, openai
import os, time, platform, threading
from pynput import keyboard
import pyperclip
from openai import OpenAI
from dotenv import load_dotenv
from notifier import notify


load_dotenv()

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
    # Build a single system-level prompt that includes your static text + the copied content
    system_instructions = f"""{STATIC_SYSTEM_TEXT}

---
Selected text:
{selection}
"""

    # Responses API (recommended)
    resp = client.responses.create(
        model="gpt-4-turbo",
        instructions=system_instructions,
        input="Respond now."
    )
    print("\n=== OpenAI Response ===\n" + resp.output_text + "\n=======================\n")
    pyperclip.copy(resp.output_text)
    print("(Response copied to clipboard — paste anywhere.)")
    notify("Content is ready", "OpenAI response copied to clipboard.")

    # If you prefer Chat Completions instead, comment the block above and use:
    # comp = client.chat.completions.create(
    #     model="gpt-4o-mini",
    #     messages=[
    #         {"role": "developer", "content": system_instructions},
    #         {"role": "user", "content": "Respond now."}
    #     ],
    # )
    # print("\n=== OpenAI Response ===\n" + comp.choices[0].message.content + "\n=======================\n")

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
    print("Running. Hotkey: Cmd+0 (macOS) / Ctrl+0 (Windows). Press ESC to quit.")
    combos = {
    # Mac: Cmd+Option+Shift+U (rare, not used by browsers/editors)
    "<cmd>+<alt>+<shift>+u": on_hotkey,

    # Windows: Ctrl+Alt+Shift+U
    "<ctrl>+<alt>+<shift>+u": on_hotkey,
}
    with keyboard.GlobalHotKeys(combos) as h, keyboard.Listener(
        on_press=lambda key: False if key == keyboard.Key.esc else None
    ) as listener:
        listener.join()
        h.join()

if __name__ == "__main__":
    main()
