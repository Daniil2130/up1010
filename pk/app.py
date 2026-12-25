import json
import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox
from datetime import datetime

PRICES = {"плита пк": 8400, "блок фбс": 3200}

class PlitaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Завод ЖБИ «Плита» — Сменное задание (v0.2.5_release)")
        self.root.geometry("620x620")
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.hist_path = os.path.join(self.base_dir, "istoriya.txt")
        self.log_path = os.path.join(self.base_dir, "zhurnal.txt")
        self.export_path = os.path.join(self.base_dir, "transfer_payload.json")
        self.qr_dir = os.path.join(self.base_dir, "qr_packets")

        tk.Label(root, text="Завод ЖБИ «Плита»", font=("Segoe UI", 14, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
        tk.Label(
            root,
            text="Мастеру завода ЖБИ нужно сменное задание: какое изделие выпускает смена и сколько штук.",
            wraplength=580,
            justify="left",
        ).pack(anchor="w", padx=14)

        form = tk.Frame(root)
        form.pack(fill="x", padx=14, pady=10)
        tk.Label(form, text="Изделие:").grid(row=0, column=0, sticky="w")
        self.item_e = tk.Entry(form, width=42); self.item_e.grid(row=0, column=1, padx=6, pady=3)
        tk.Label(form, text="Штуки:").grid(row=1, column=0, sticky="w")
        self.qty_e = tk.Entry(form, width=42); self.qty_e.grid(row=1, column=1, padx=6, pady=3)
        tk.Label(form, text="Сотрудник:").grid(row=2, column=0, sticky="w")
        self.emp_e = tk.Entry(form, width=42); self.emp_e.grid(row=2, column=1, padx=6, pady=3)

        btns = tk.Frame(root)
        btns.pack(fill="x", padx=14, pady=4)
        tk.Button(btns, text="Рассчитать", command=self.calc).pack(side="left", padx=(0, 6))
        tk.Button(btns, text="Очистить", command=self.clear_hist).pack(side="left", padx=(0, 6))
        tk.Button(btns, text="Выгрузить пакет для iPhone", command=self.export_transfer).pack(side="left", padx=(0, 6))
        tk.Button(btns, text="QR-пакеты (start/chunk/end)", command=self.generate_qr_packets).pack(side="left")

        self.status_lbl = tk.Label(root, text="", font=("Segoe UI", 10, "bold"), fg="#1d4ed8")
        self.status_lbl.pack(anchor="w", padx=14, pady=6)

        tk.Label(root, text="История запросов:").pack(anchor="w", padx=14)
        self.hist_box = tk.Text(root, height=8); self.hist_box.pack(fill="both", expand=True, padx=14, pady=(0, 8))

        tk.Label(root, text="Журнал (zhurnal.txt):").pack(anchor="w", padx=14)
        self.log_box = tk.Text(root, height=6); self.log_box.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        self.reload_boxes()

    def now(self):
        return datetime.now().strftime("%H:%M")

    def append_file(self, path, line):
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def reload_boxes(self):
        for path, box in [(self.hist_path, self.hist_box), (self.log_path, self.log_box)]:
            box.delete("1.0", "end")
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    box.insert("1.0", f.read())

    def calc(self):
        item = self.item_e.get().strip()
        qty_raw = self.qty_e.get().strip()
        emp = self.emp_e.get().strip()
        if not item or not qty_raw.isdigit() or int(qty_raw) <= 0:
            self.status_lbl.config(text="Ввод не принят", fg="#b91c1c")
            self.append_file(self.log_path, f"[ERROR] {self.now()} Ввод не принят")
            self.reload_boxes()
            return
        qty = int(qty_raw)
        phrase = f"Сменное задание: {PRICES.get(item.lower(), 5000) * qty}"
        line = f"{self.now()} {emp} {item}, {qty} — {phrase}".strip()
        self.append_file(self.hist_path, line)
        self.append_file(self.log_path, f"[INFO] {line}")
        self.status_lbl.config(text=phrase, fg="#1d4ed8")
        self.reload_boxes()

    def clear_hist(self):
        with open(self.hist_path, "w", encoding="utf-8") as f:
            f.write("")
        self.status_lbl.config(text="История пуста", fg="#1d4ed8")
        self.reload_boxes()

    def read_lines(self, path):
        if not os.path.exists(path):
            return []
        with open(path, "r", encoding="utf-8") as f:
            return [x.strip() for x in f if x.strip()]

    def export_transfer(self):
        hist_lines = self.read_lines(self.hist_path)
        log_lines = self.read_lines(self.log_path)
        payload = {
            "type": "transfer",
            "version": "v0.2.5_release",
            "history": hist_lines,
            "journal": log_lines,
        }
        with open(self.export_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        self.status_lbl.config(text="Пакет сохранён в transfer_payload.json", fg="#0f766e")
        messagebox.showinfo(
            "Передача на телефон",
            f"Файл сохранён:\n{self.export_path}\nЗаписей истории: {len(hist_lines)}, строк журнала: {len(log_lines)}",
        )
        return hist_lines, log_lines

    def build_packets(self, hist_lines, log_lines, chunk_size=3):
        total_items = max(len(hist_lines), len(log_lines))
        chunks = []
        idx = 1
        for start in range(0, max(total_items, 1), chunk_size):
            h_slice = hist_lines[start:start + chunk_size]
            j_slice = log_lines[start:start + chunk_size]
            chunks.append({
                "type": "chunk",
                "index": idx,
                "history": h_slice,
                "journal": j_slice,
            })
            idx += 1
        packets = [{"type": "start", "count": len(chunks), "version": "v0.2.5_release"}]
        packets.extend(chunks)
        packets.append({"type": "end"})
        return packets

    def render_qr_png(self, text, out_path):
        try:
            import qrcode
            img = qrcode.make(text)
            img.save(out_path)
            return True, "qrcode"
        except Exception:
            pass
        # Fallback: pure-Python SVG QR is not needed for PNG, write JSON alongside and report
        return False, "no-qrcode"

    def generate_qr_packets(self):
        hist_lines = self.read_lines(self.hist_path)
        log_lines = self.read_lines(self.log_path)
        packets = self.build_packets(hist_lines, log_lines, chunk_size=3)

        os.makedirs(self.qr_dir, exist_ok=True)
        for old_name in os.listdir(self.qr_dir):
            if old_name.endswith((".png", ".json", ".html")):
                try:
                    os.remove(os.path.join(self.qr_dir, old_name))
                except OSError:
                    pass

        saved_files = []
        png_ok = True
        for i, pkt in enumerate(packets):
            raw = json.dumps(pkt, ensure_ascii=False, separators=(",", ":"))
            if pkt["type"] == "start":
                stem = "00_start"
            elif pkt["type"] == "end":
                stem = f"{len(packets)-1:02d}_end"
            else:
                stem = f"{i:02d}_chunk_{pkt['index']}"

            json_path = os.path.join(self.qr_dir, f"{stem}.json")
            with open(json_path, "w", encoding="utf-8") as f:
                f.write(raw)

            png_path = os.path.join(self.qr_dir, f"{stem}.png")
            ok, _ = self.render_qr_png(raw, png_path)
            if ok:
                saved_files.append(png_path)
            else:
                png_ok = False

        viewer_path = os.path.join(self.qr_dir, "viewer.html")
        cards_html = []
        for i, pkt in enumerate(packets):
            raw = json.dumps(pkt, ensure_ascii=False, separators=(",", ":"))
            if pkt["type"] == "start":
                stem = "00_start"
            elif pkt["type"] == "end":
                stem = f"{len(packets)-1:02d}_end"
            else:
                stem = f"{i:02d}_chunk_{pkt['index']}"
            img_tag = f"<img src='{stem}.png' width='260' height='260' alt='{stem}'/>" if png_ok else "<em>Установите qrcode: pip install qrcode[pil]</em>"
            cards_html.append(
                f"<div style='border:1px solid #cbd5e1;border-radius:12px;padding:12px;margin:12px 0;max-width:340px;'>"
                f"<div style='font-weight:700;margin-bottom:6px;'>{stem}</div>"
                f"{img_tag}"
                f"<pre style='white-space:pre-wrap;font-size:11px;background:#f8fafc;padding:8px;border-radius:8px;margin-top:8px;'>{raw}</pre>"
                f"</div>"
            )
        with open(viewer_path, "w", encoding="utf-8") as f:
            f.write(
                "<!doctype html><meta charset='utf-8'><title>QR-пакеты Плита</title>"
                "<body style='font-family:sans-serif;padding:16px;'>"
                "<h2>QR-пакеты для сканера iPhone (start → chunk → end)</h2>"
                + "".join(cards_html)
                + "</body>"
            )

        if not png_ok:
            self.status_lbl.config(text="JSON-пакеты готовы; для PNG установите qrcode[pil]", fg="#b45309")
            messagebox.showwarning(
                "Нужен пакет qrcode",
                f"JSON-пакеты сохранены в:
{self.qr_dir}

Чтобы сгенерировать PNG-картинки QR, установите:
pip install qrcode[pil]",
            )
            return

        self.status_lbl.config(text=f"Сгенерировано QR-картинок: {len(saved_files)}", fg="#0f766e")
        try:
            if os.name == "nt":
                os.startfile(viewer_path)
            elif sys.platform == "darwin":
                subprocess.run(["open", viewer_path], check=False)
        except Exception:
            pass
        messagebox.showinfo(
            "QR-пакеты готовы",
            f"Сохранено картинок: {len(saved_files)}
Папка: {self.qr_dir}
Открыт просмотрщик: viewer.html",
        )

if __name__ == "__main__":
    root = tk.Tk()
    PlitaApp(root)
    root.mainloop()
