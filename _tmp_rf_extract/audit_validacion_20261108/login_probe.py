import re
import subprocess
import time
import sys

ADB = r"%s\Android\Sdk\platform-tools\adb.exe" % __import__("os").environ["LOCALAPPDATA"]
DEV = ["-s", "emulator-5554"]
CAP = r"C:\Proyectos\MyCarEquipo1\_tmp_rf_extract\audit_validacion_20261108"


def adb(*args):
    return subprocess.run([ADB, *DEV, *args], capture_output=True, text=True)


def dump(name):
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    adb("pull", "/sdcard/ui.xml", f"{CAP}\\{name}.xml")
    with open(f"{CAP}\\{name}.xml", encoding="utf-8") as f:
        return f.read()


def texts(xml):
    return re.findall(r'text="([^"]*)"', xml)


def tap(x, y):
    adb("shell", "input", "tap", str(x), str(y))


def clear_field():
    adb("shell", "input", "keyevent", "123")  # move end
    for _ in range(40):
        adb("shell", "input", "keyevent", "67")  # DEL


def type_chars(s):
    # Escape for `adb shell input text`: space=%s, special via keyevents where needed
    # Use `input text` with escaped @ as \@ and ! as \\!
    esc = (
        s.replace("\\", "\\\\")
        .replace(" ", "%s")
        .replace("'", "\\'")
        .replace('"', '\\"')
        .replace("(", "\\(")
        .replace(")", "\\)")
        .replace("<", "\\<")
        .replace(">", "\\>")
        .replace("|", "\\|")
        .replace(";", "\\;")
        .replace("&", "\\&")
        .replace("*", "\\*")
        .replace("~", "\\~")
        .replace("`", "\\`")
    )
    # @ and ! often break; send char-by-char with keyevent where possible
    buf = []
    for ch in s:
        if ch.isalnum() or ch in ".-_":
            buf.append(ch)
        else:
            if buf:
                adb("shell", "input", "text", "".join(buf))
                buf = []
            if ch == "@":
                adb("shell", "input", "text", "\\@")
            elif ch == "!":
                # KEYCODE for ! is shift+1
                adb("shell", "input", "keyevent", "59", "8")  # SHIFT then 1? unreliable
                adb("shell", "input", "text", "\\!")
            else:
                adb("shell", "input", "text", "\\" + ch if ch in "%&" else ch)
    if buf:
        adb("shell", "input", "text", "".join(buf))


def screencap(name):
    with open(f"{CAP}\\{name}.png", "wb") as out:
        p = subprocess.run([ADB, *DEV, "exec-out", "screencap", "-p"], capture_output=True)
        out.write(p.stdout)


def main():
    email = "probe.integracion.local@example.invalid"
    password = "Aa1!abcdxy"
    # Email field
    tap(540, 620)
    time.sleep(0.4)
    clear_field()
    type_chars(email)
    time.sleep(0.5)
    # Password
    tap(540, 830)
    time.sleep(0.4)
    clear_field()
    type_chars(password)
    time.sleep(0.5)
    screencap("04_filled")
    xml = dump("04_filled")
    print("TEXTS", [t for t in texts(xml) if t][:30])
    # Ingresar
    tap(540, 1170)
    time.sleep(4)
    screencap("05_after_login")
    xml = dump("05_after_login")
    print("AFTER", [t for t in texts(xml) if t][:40])


if __name__ == "__main__":
    main()
