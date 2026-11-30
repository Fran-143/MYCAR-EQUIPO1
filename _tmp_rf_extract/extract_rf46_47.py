from pathlib import Path
import openpyxl

out = Path(r"C:\Proyectos\MyCarEquipo1\_tmp_rf_extract")
out.mkdir(exist_ok=True)
master = Path(r"C:\Users\3795f\Downloads\MyCar_63_RF_VERSION_MAESTRA_AUDITADA_CAMBIOS_MINIMOS_2026-11-07.xlsx")
ea = Path(r"C:\Users\3795f\Downloads\MyCar_63_RF_Escenarios_Alternativos_Corregidos_y_Cobertura.xlsx")

wb = openpyxl.load_workbook(master, data_only=True, read_only=True)
print("MASTER_SHEETS", [s for s in wb.sheetnames if "46" in s or "47" in s or "RF46" in s or "RF47" in s])
for name in wb.sheetnames:
    if name.upper() in ("RF46", "RF47") or name.startswith("RF46") or name.startswith("RF47"):
        ws = wb[name]
        lines = []
        for i, row in enumerate(ws.iter_rows(values_only=True), 1):
            vals = [("" if v is None else str(v).replace("\n", " | ")) for v in row]
            if any(x.strip() for x in vals):
                lines.append(f"R{i}: " + " | ".join(vals[:12]))
        (out / f"audit20261108_master_{name}.txt").write_text("\n".join(lines), encoding="utf-8")
        print("wrote", name, len(lines))
wb.close()

wb2 = openpyxl.load_workbook(ea, data_only=True, read_only=True)
for name in wb2.sheetnames:
    upper = name.upper()
    if "INDICE" in upper or upper.startswith("RF46") or upper.startswith("RF47") or "DETALLE" in upper:
        ws = wb2[name]
        lines = []
        for i, row in enumerate(ws.iter_rows(values_only=True), 1):
            vals = [("" if v is None else str(v).replace("\n", " | ")) for v in row]
            joined = " | ".join(vals)
            if "RF46" in joined or "RF47" in joined or upper.startswith("RF46") or upper.startswith("RF47"):
                lines.append(f"R{i}: " + joined[:2500])
        if lines:
            safe = name.replace("/", "_").replace(" ", "_")
            (out / f"audit20261108_ea_{safe}.txt").write_text("\n".join(lines), encoding="utf-8")
            print("wrote ea", name, len(lines))
wb2.close()
print("DONE")
