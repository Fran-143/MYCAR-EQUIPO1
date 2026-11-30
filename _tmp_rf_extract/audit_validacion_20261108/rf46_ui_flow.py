import re
import subprocess
import time
import os

ADB = os.path.join(os.environ["LOCALAPPDATA"], r"Android\Sdk\platform-tools\adb.exe")
DEV = ["-s", "emulator-5554"]
CAP = r"C:\Proyectos\MyCarEquipo1\_tmp_rf_extract\audit_validacion_20261108"
log = []


def adb(*args):
    return subprocess.run([ADB, *DEV, *args], capture_output=True)


def tap(x, y):
    adb("shell", "input", "tap", str(x), str(y))
    time.sleep(1.2)


def dump(name):
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    adb("pull", "/sdcard/ui.xml", f"{CAP}\\{name}.xml")
    with open(f"{CAP}\\{name}.xml", encoding="utf-8") as f:
        xml = f.read()
    with open(f"{CAP}\\{name}.png", "wb") as out:
        out.write(subprocess.run([ADB, *DEV, "exec-out", "screencap", "-p"], capture_output=True).stdout)
    texts = [t for t in re.findall(r'text="([^"]*)"', xml) if t]
    log.append(f"{name}: " + " || ".join(texts[:50]))
    print(log[-1])
    return xml, texts


def bounds_for_text(xml, needle):
    for m in re.finditer(r"<node[^>]+>", xml):
        n = m.group(0)
        t = re.search(r'text="([^"]*)"', n)
        b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
        if t and needle in t.group(1) and b:
            x1, y1, x2, y2 = map(int, b.groups())
            return (x1 + x2) // 2, (y1 + y2) // 2
    return None


def main():
    xml, texts = dump("10_bandeja_inicial")
    assert any("Pendientes:" in t for t in texts), "contador ausente"
    cont = next(t for t in texts if t.startswith("Pendientes:"))
    log.append(f"CONTADOR_INICIAL={cont}")

    # Filter SOAT
    p = bounds_for_text(xml, "SOAT")
    assert p, "chip SOAT no encontrado"
    # Prefer filter chip near top - first SOAT might be title of item; find chip with small height
    chips = []
    for m in re.finditer(r"<node[^>]+>", xml):
        n = m.group(0)
        t = re.search(r'text="([^"]*)"', n)
        b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
        if t and t.group(1) == "SOAT" and b:
            x1, y1, x2, y2 = map(int, b.groups())
            chips.append(((x1 + x2) // 2, (y1 + y2) // 2, y2 - y1, y1))
    chips.sort(key=lambda c: c[3])  # topmost
    tap(chips[0][0], chips[0][1])
    xml, texts = dump("11_filtro_soat")
    cont2 = next(t for t in texts if t.startswith("Pendientes:"))
    log.append(f"CONTADOR_TRAS_SOAT={cont2} (debe igual {cont})")
    only_soat = [t for t in texts if "Mantenimiento próximo" in t]
    log.append(f"ITEMS_MANT_EN_SOAT={len(only_soat)} (esperado 0)")

    # Historial with SOAT filter preserved
    p = bounds_for_text(xml, "HISTORIAL")
    tap(*p)
    xml, texts = dump("12_historial_soat")
    cont3 = next(t for t in texts if t.startswith("Pendientes:"))
    log.append(f"CONTADOR_HISTORIAL={cont3}")
    log.append("VACIO_HIST=" + str(any("Sin notificaciones" in t or "Sin avisos" in t or "Aún no hay" in t or "No tienes" in t for t in texts)))

    # Back to Pendientes + Todas
    p = bounds_for_text(xml, "PENDIENTES")
    tap(*p)
    xml, _ = dump("13_pendientes_again")
    chips = []
    for m in re.finditer(r"<node[^>]+>", xml):
        n = m.group(0)
        t = re.search(r'text="([^"]*)"', n)
        b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
        if t and t.group(1) == "Todas" and b:
            x1, y1, x2, y2 = map(int, b.groups())
            chips.append(((x1 + x2) // 2, (y1 + y2) // 2, y1))
    chips.sort(key=lambda c: c[2])
    tap(chips[0][0], chips[0][1])
    xml, texts = dump("14_todas")

    # Kilometraje empty filter
    chips = []
    for m in re.finditer(r"<node[^>]+>", xml):
        n = m.group(0)
        t = re.search(r'text="([^"]*)"', n)
        b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
        if t and t.group(1) == "Kilometraje" and b:
            x1, y1, x2, y2 = map(int, b.groups())
            chips.append(((x1 + x2) // 2, (y1 + y2) // 2, y1))
    chips.sort(key=lambda c: c[2])
    tap(chips[0][0], chips[0][1])
    xml, texts = dump("15_filtro_km_vacio")
    log.append("VACIO_KM=" + str(any("Sin" in t for t in texts)))

    # Back Todas and open mantenimiento notification (has idAlerta)
    chips = []
    for m in re.finditer(r"<node[^>]+>", xml):
        n = m.group(0)
        t = re.search(r'text="([^"]*)"', n)
        b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
        if t and t.group(1) == "Todas" and b:
            x1, y1, x2, y2 = map(int, b.groups())
            chips.append(((x1 + x2) // 2, (y1 + y2) // 2, y1))
    chips.sort(key=lambda c: c[2])
    tap(chips[0][0], chips[0][1])
    xml, texts = dump("16_todas_antes_abrir")
    p = bounds_for_text(xml, "Mantenimiento próximo")
    assert p, "item mantenimiento no encontrado"
    tap(*p)
    time.sleep(3)
    xml, texts = dump("17_tras_abrir_mant")
    log.append("ABRIO_DETALLE=" + str(any("Detalle" in t or "Cambio de aceite" in t or "PROXIMA" in t or "Próxima" in t for t in texts)))

    with open(f"{CAP}\\rf46_flow_log.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(log))


if __name__ == "__main__":
    main()
