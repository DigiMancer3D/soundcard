#!/usr/bin/env python3
"""
 cd ~/sound\ card
source venv/bin/activate
venv/bin/python soundcard.py
"""
import tkinter as tk
from tkinter import ttk, colorchooser, messagebox
import os
import time
import threading
import random
import math
import numpy as np
import sounddevice as sd
import json


class SoundCardApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.load_settings()
        self.title("Sound Card")
        self.configure(bg=self.bg_color)
        self.geometry(f"{self.window_width}x{self.window_height}")
        self.minsize(420, 520)
        self.attributes("-topmost", True)
        self.resizable(True, True)

        # Audio & physics
        self.audio_data = {"volume": 0.0, "fft": np.zeros(32)}
        self.audio_thread_running = True
        self.blob_x = 340
        self.blob_y = 240
        self.blob_vx = 0.0
        self.blob_vy = 0.0
        self.blob_mass = 1.0
        self.next_wander_time = time.time() + random.uniform(3, 9)
        self.wander_target_x = 340
        self.wander_target_y = 240
        self.key_force = {"w": 0, "a": 0, "s": 0, "d": 0}
        self.vocal_target_heights = [0] * 24
        self.vocal_current_heights = [0] * 24
        self.update_counter = 0
        self.silent_frames = 0

        # NEW: Super Saiyan system (Dragon Ball GT Vegeta power-up)
        self.click_times = []
        self.ss_active = False
        self.ss_start_time = 0.0
        self.ss_phase = 0          # 0 = idle, 1=hit, 2=charge, 3=fly_up, 4=powered, 5=mosh, 6=cooldown
        self.last_trigger_time = 0.0
        self.original_blob_color = self.blob_color
        self.original_outline_color = self.blob_outline_color
        self.aura_ids = []

        self.shadow_id = None
        self.blob_polygon_id = None
        self.overlay_text_id = None
        self.vocal_fill_ids = []
        self.vocal_prefill_ids = []
        self.speech_spike_ids = []
        self.settings_win = None

        self.setup_ui()
        self.bind("<KeyPress>", self.on_key_press)
        self.bind("<KeyRelease>", self.on_key_release)
        self.start_audio_thread()
        self.animate_loop()
        self.protocol("WM_DELETE_WINDOW", self.quit_app)

    def load_settings(self):
        self.bg_color = "#111133"
        self.blob_color = "#00ffcc"
        self.blob_outline_color = "#00ffcc"
        self.note_color = "#00ffcc"
        self.zoom_level = 1.0
        self.overlay_text = ""
        self.overlay_font_size = 28
        self.show_blob = True
        self.show_vocal = True
        self.vocal_gain = 0.0
        self.vocal_compression = 1.0
        self.vocal_transition_rate = 0.2
        self.window_width = 680
        self.window_height = 720
        if os.path.exists("soundcard.crumbs"):
            try:
                with open("soundcard.crumbs", "r") as f:
                    data = json.load(f)
                self.bg_color = data.get("bg_color", self.bg_color)
                self.blob_color = data.get("blob_color", self.blob_color)
                self.blob_outline_color = data.get("blob_outline_color", self.blob_outline_color)
                self.note_color = data.get("note_color", self.note_color)
                self.zoom_level = data.get("zoom_level", self.zoom_level)
                self.overlay_text = data.get("overlay_text", self.overlay_text)
                self.overlay_font_size = data.get("overlay_font_size", self.overlay_font_size)
                self.show_blob = data.get("show_blob", self.show_blob)
                self.show_vocal = data.get("show_vocal", self.show_vocal)
                self.vocal_gain = data.get("vocal_gain", self.vocal_gain)
                self.vocal_compression = data.get("vocal_compression", self.vocal_compression)
                self.vocal_transition_rate = data.get("vocal_transition_rate", self.vocal_transition_rate)
                self.window_width = data.get("window_width", self.window_width)
                self.window_height = data.get("window_height", self.window_height)
                print("✅ Successfully loaded settings from soundcard.crumbs")
            except Exception as e:
                print("⚠️ Could not load settings:", e)

    def save_settings(self):
        data = {
            "bg_color": self.bg_color,
            "blob_color": self.blob_color,
            "blob_outline_color": self.blob_outline_color,
            "note_color": self.note_color,
            "zoom_level": self.zoom_level,
            "overlay_text": self.overlay_text,
            "overlay_font_size": self.overlay_font_size,
            "show_blob": self.show_blob,
            "show_vocal": self.show_vocal,
            "vocal_gain": self.vocal_gain,
            "vocal_compression": self.vocal_compression,
            "vocal_transition_rate": self.vocal_transition_rate,
            "window_width": self.winfo_width(),
            "window_height": self.winfo_height()
        }
        try:
            with open("soundcard.crumbs", "w") as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print("⚠️ Could not save settings:", e)
            return False

    def setup_ui(self):
        top = tk.Frame(self, bg=self.bg_color, height=60)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Button(top, text="⚙", font=("Helvetica", 24), bg=self.bg_color, fg=self.blob_outline_color, bd=0,
                  command=self.toggle_settings).pack(side="left", padx=12, pady=8)
        self.title_label = tk.Label(top, text="Sound Card", font=("Helvetica", 24, "bold"),
                                    bg=self.bg_color, fg=self.blob_outline_color)
        self.title_label.pack(side="left", pady=8, expand=True, fill="x")
        tk.Button(top, text="✕", font=("Helvetica", 24), bg=self.bg_color, fg="#ff4444", bd=0,
                  command=self.quit_app).pack(side="right", padx=12, pady=8)

        self.canvas = tk.Canvas(self, bg=self.bg_color, highlightthickness=0, width=620, height=620)
        self.canvas.pack(pady=10, padx=20, fill="both", expand=True)

        self.canvas.bind("<Button-1>", self.on_canvas_left_click)
        self.canvas.bind("<Double-Button-1>", self.on_canvas_double_left_click)
        self.canvas.bind("<Button-3>", self.on_canvas_right_click)

        self.footer_label = tk.Label(self, text="SoundCard.py • RAM <1% • @Z0M8I3D",
                                     font=("Helvetica", 9), bg=self.bg_color, fg=self.blob_outline_color)
        self.footer_label.pack(side="bottom", pady=4, fill="x")

        # Canvas items - aura created FIRST so it stays behind the blob
        self.shadow_id = self.canvas.create_oval(0, 0, 0, 0, fill="#222222", tags="blob")

        # NEW: Super Saiyan aura layers (5 glowing rings - very lightweight)
        self.aura_ids = []
        for i in range(5):
            aura = self.canvas.create_oval(0, 0, 0, 0, fill="", outline="#ffff00", width=10 + i*3, state="hidden")
            self.aura_ids.append(aura)

        self.blob_polygon_id = self.canvas.create_polygon([0]*64, fill=self.blob_color,
                                                          outline=self.blob_outline_color, width=8, tags="blob")
        self.overlay_text_id = self.canvas.create_text(340, 35, text="",
                                                       font=("Helvetica", 28, "bold"), fill=self.note_color, tags="blob")

        self.vocal_fill_ids = []
        self.vocal_prefill_ids = []
        for _ in range(24):
            fill_rect = self.canvas.create_rectangle(0, 0, 0, 0, fill="#00ff88", outline="", width=0)
            prefill_rect = self.canvas.create_rectangle(0, 0, 0, 0, fill="#00ff88", outline="", width=0)
            self.vocal_fill_ids.append(fill_rect)
            self.vocal_prefill_ids.append(prefill_rect)

        self.speech_spike_ids = []
        for _ in range(8):
            sid = self.canvas.create_line(0, 0, 0, 0, fill=self.note_color, width=3, tags="speech")
            self.speech_spike_ids.append(sid)

    def trigger_super_saiyan(self):
        """Start the Super Saiyan sequence (cooldown protected)"""
        now = time.time()
        if self.ss_active or now - self.last_trigger_time < 15.0:
            return
        self.ss_active = True
        self.ss_start_time = now
        self.ss_phase = 1  # hit phase
        self.last_trigger_time = now

        # Save originals for clean restore
        self.original_blob_color = self.blob_color
        self.original_outline_color = self.blob_outline_color

        # Initial hit reaction
        self.blob_vx *= 0.3
        self.blob_vy = -45  # knock upward

        print("🔥 SUPER SAIYAN ACTIVATED!")

    def update_super_saiyan_physics(self):
        """Phase-driven physics for the entire Super Saiyan sequence"""
        if not self.ss_active:
            return

        elapsed = time.time() - self.ss_start_time

        if self.ss_phase == 1:  # HIT / rebound (0-0.9s)
            if elapsed > 0.9:
                self.ss_phase = 2

        elif self.ss_phase == 2:  # CHARGING aura (0.9-4.2s)
            # Gentle upward drift + vibration
            self.blob_vy -= 2.5
            self.blob_vx += (random.random() - 0.5) * 6
            if elapsed > 4.2:
                self.ss_phase = 3

        elif self.ss_phase == 3:  # FLY UP + zoom + green burst (4.2-6.5s)
            self.blob_vy -= 18
            self.zoom_level = min(2.2, self.zoom_level + 0.08)
            if elapsed > 6.5:
                self.blob_vy = 55   # slam back down
                self.ss_phase = 4

        elif self.ss_phase == 4:  # POWERED (gold form) + land (6.5-8.5s)
            self.blob_vy *= 0.75
            if elapsed > 8.5:
                self.ss_phase = 5

        elif self.ss_phase == 5:  # MOSH PIT DANCE (8.5-12.5s)
            self.blob_vx += random.uniform(-32, 32)
            self.blob_vy += random.uniform(-22, 22)
            if elapsed > 12.5:
                self.ss_phase = 6

        elif self.ss_phase == 6:  # COOLDOWN / return to normal (12.5-15s)
            self.zoom_level = max(1.0, self.zoom_level - 0.07)
            # Gentle fade back
            if elapsed > 15.0:
                self.ss_active = False
                self.ss_phase = 0
                self.blob_color = self.original_blob_color
                self.blob_outline_color = self.original_outline_color
                # Final random direction change like the sketch says
                self.blob_vx = random.uniform(-18, 18)
                self.blob_vy = random.uniform(-12, 12)
                print("🌀 Super Saiyan sequence finished - back to normal")

    def draw_super_saiyan_effects(self):
        """Draw pulsing aura + special blob styling"""
        if not self.ss_active:
            for aid in self.aura_ids:
                self.canvas.itemconfig(aid, state="hidden")
            return

        elapsed = time.time() - self.ss_start_time
        pulse = math.sin(elapsed * 12) * 12 + 135 * self.zoom_level
        base_r = int(115 * self.blob_mass * self.zoom_level)

        # Aura color progression (SS1 → SS4 inspired)
        if self.ss_phase <= 2:      # charging yellow
            aura_color = "#ffff00"
        elif self.ss_phase == 3:      # green burst
            aura_color = "#00ff88"
        else:                         # gold powered
            aura_color = "#ffdd00"

        for i, aid in enumerate(self.aura_ids):
            r = base_r + 35 + i * 22 + pulse * (0.4 + i * 0.15)
            # Slight random wobble for energy feel
            offset_x = random.randint(-4, 4) if self.ss_phase >= 4 else 0
            offset_y = random.randint(-4, 4) if self.ss_phase >= 4 else 0
            self.canvas.coords(aid,
                self.blob_x - r + offset_x,
                self.blob_y - r + offset_y,
                self.blob_x + r + offset_x,
                self.blob_y + r + offset_y)
            width = 9 + i * 3
            self.canvas.itemconfig(aid, outline=aura_color, width=width, state="normal")

        # Make blob itself extra spiky and golden during powered phase
        if self.ss_phase >= 4:
            self.blob_color = "#ffcc00"
            self.blob_outline_color = "#ffeeaa"

    def on_canvas_left_click(self, event):
        if self.show_blob and abs(event.x - self.blob_x) < 140 and abs(event.y - self.blob_y) < 140:
            dx = self.blob_x - event.x
            dy = self.blob_y - event.y
            dist = math.hypot(dx, dy) + 1
            self.blob_vx += dx / dist * 22
            self.blob_vy += dy / dist * 22

            # Triple-click detection (within 9 seconds) - one of the two triggers
            now = time.time()
            self.click_times = [t for t in self.click_times if now - t < 9.0]
            self.click_times.append(now)
            if len(self.click_times) >= 3:
                self.trigger_super_saiyan()
                self.click_times.clear()

    def on_canvas_double_left_click(self, event):
        if event.y > self.canvas.winfo_height() - 150:
            self.show_vocal = not self.show_vocal
        else:
            self.show_blob = not self.show_blob
        self.save_settings()

    def on_canvas_right_click(self, event):
        pass

    def update_blob_physics(self):
        if self.ss_active and self.ss_phase >= 3:  # let SS physics take over during big moments
            return

        vol = self.audio_data["volume"]
        fft = self.audio_data["fft"]
        self.blob_mass = max(0.7, min(4.0, 0.7 + vol * 5.0))

        if self.key_force["w"]: self.blob_vy -= 12
        if self.key_force["s"]: self.blob_vy += 12
        if self.key_force["a"]: self.blob_vx -= 12
        if self.key_force["d"]: self.blob_vx += 12

        self.blob_vx += (random.random() - 0.5) * 2.5
        self.blob_vy += (random.random() - 0.5) * 1.8

        if time.time() > self.next_wander_time:
            self.wander_target_x = random.randint(150, 520)
            self.wander_target_y = random.randint(120, 400)
            self.next_wander_time = time.time() + random.uniform(3, 9)

        dx = self.wander_target_x - self.blob_x
        dy = self.wander_target_y - self.blob_y
        dist = math.hypot(dx, dy) + 1
        self.blob_vx += dx / dist * 3.5
        self.blob_vy += dy / dist * 3.5

        self.blob_x += self.blob_vx
        self.blob_y += self.blob_vy

        left, right, top, bottom = 130, 520, 110, 390
        if self.blob_x < left: self.blob_x = left; self.blob_vx = abs(self.blob_vx) * 1.8
        if self.blob_x > right: self.blob_x = right; self.blob_vx = -abs(self.blob_vx) * 1.8
        if self.blob_y < top: self.blob_y = top; self.blob_vy = abs(self.blob_vy) * 1.7
        if self.blob_y > bottom: self.blob_y = bottom; self.blob_vy = -abs(self.blob_vy) * 1.1

        self.blob_vx *= 0.89
        self.blob_vy *= 0.85

    def draw_blob(self):
        if not self.show_blob:
            self.canvas.itemconfig(self.blob_polygon_id, state="hidden")
            self.canvas.itemconfig(self.shadow_id, state="hidden")
            return

        # Super Saiyan special effects first
        self.draw_super_saiyan_effects()

        shadow_x = self.blob_x + 20
        shadow_y = self.blob_y + 40
        shadow_r = int(120 * self.blob_mass * self.zoom_level)
        self.canvas.coords(self.shadow_id, shadow_x - shadow_r//2, shadow_y - 35,
                           shadow_x + shadow_r//2, shadow_y + 30)
        self.canvas.itemconfig(self.shadow_id, state="normal")

        vol = self.audio_data["volume"]
        base_r = int(92 * self.blob_mass * self.zoom_level)

        points = []
        if not self.ss_active or self.ss_phase < 4:
            # Normal blob (or early SS phases)
            if vol < 0.03:
                for i in range(32):
                    a = i * (2 * math.pi / 32)
                    x = self.blob_x + base_r * math.cos(a)
                    y = self.blob_y + base_r * math.sin(a)
                    points.extend([x, y])
            else:
                fft = self.audio_data["fft"]
                angle_offset = math.atan2(self.blob_vy, self.blob_vx) + math.pi
                for i in range(32):
                    a = i * (2 * math.pi / 32) + angle_offset
                    spike = fft[i % len(fft)] * 75
                    if i < 8:
                        spike *= 2.0
                    if self.ss_active and self.ss_phase == 2:  # extra spike during charge
                        spike *= 1.8
                    r = base_r + spike
                    x = self.blob_x + r * math.cos(a)
                    y = self.blob_y + r * math.sin(a)
                    points.extend([x, y])
        else:
            # Full powered Super Saiyan - ultra spiky gold form
            fft = self.audio_data["fft"]
            angle_offset = math.atan2(self.blob_vy, self.blob_vx) + math.pi
            for i in range(32):
                a = i * (2 * math.pi / 32) + angle_offset
                spike = fft[i % len(fft)] * 135   # massive spikes
                if i < 8:
                    spike *= 2.8
                r = base_r + spike
                x = self.blob_x + r * math.cos(a)
                y = self.blob_y + r * math.sin(a)
                points.extend([x, y])

        self.canvas.coords(self.blob_polygon_id, *points)
        self.canvas.itemconfig(self.blob_polygon_id, fill=self.blob_color,
                               outline=self.blob_outline_color, width=8 if not self.ss_active else 14,
                               state="normal")

        if self.overlay_text.strip():
            x = self.canvas.winfo_width() // 2
            y = 35
            self.canvas.coords(self.overlay_text_id, x, y)
            self.canvas.itemconfig(self.overlay_text_id, text=self.overlay_text,
                                   font=("Helvetica", self.overlay_font_size, "bold"), fill=self.note_color)

        # Occasional music notes (only when not in full SS to save CPU)
        if not self.ss_active or self.ss_phase < 5:
            for _ in range(8):
                self.canvas.create_text(self.blob_x + random.randint(-80, 80),
                                        self.blob_y + random.randint(-80, 80),
                                        text="♪♫",
                                        font=("Helvetica", random.randint(16, 26)),
                                        fill=self.note_color, tags="note")

    def draw_vocal_eq(self):
        if not self.show_vocal:
            for oid in self.vocal_fill_ids + self.vocal_prefill_ids:
                self.canvas.itemconfig(oid, state="hidden")
            return

        vol = self.audio_data["volume"]
        fft = self.audio_data["fft"]
        effective_vol = vol * self.vocal_gain
        left_padding = 50
        right_padding = 50
        available_width = self.canvas.winfo_width() - left_padding - right_padding
        if available_width < 200:
            available_width = 200
        total_bars = 24
        bar_width = 14
        spacing = (available_width - total_bars * bar_width) / (total_bars - 1)
        bottom_y = self.canvas.winfo_height() - 40
        max_height = 180 * self.vocal_compression
        prefill_percent = min(0.99, self.vocal_gain / 9.9)
        prefill_height = int(max_height * prefill_percent)
        base_fill_percent = effective_vol
        spike_boost = max(fft) * 1.8
        fill_percent = min(1.0, base_fill_percent + spike_boost)
        bars_to_fill = int(total_bars * fill_percent)

        self.update_counter += 1
        if self.update_counter >= 1:
            self.update_counter = 0
            for i in range(total_bars):
                val = fft[i % len(fft)]
                target = int(val * max_height) if i < bars_to_fill else 0
                self.vocal_target_heights[i] = target

        if vol < 0.02:
            self.silent_frames += 1
        else:
            self.silent_frames = 0

        # NEW: Vocal collision detection (real-time "hit" with blob) - second trigger
        collision_detected = False
        max_current_height = 0
        for i in range(total_bars):
            target = self.vocal_target_heights[i]
            current = self.vocal_current_heights[i]
            self.vocal_current_heights[i] = current + (target - current) * self.vocal_transition_rate
            height = int(self.vocal_current_heights[i])
            max_current_height = max(max_current_height, height)

            x = left_padding + i * (bar_width + spacing)
            if i < 3:
                pcolor = "#ffff00"
            elif i >= total_bars - 3:
                pcolor = "#ff4444"
            else:
                pcolor = "#00ff88"

            # Prefill
            self.canvas.coords(self.vocal_prefill_ids[i], x, bottom_y, x + bar_width, bottom_y - prefill_height)
            self.canvas.itemconfig(self.vocal_prefill_ids[i], fill=pcolor, state="normal")
            # Main fill
            fill_y = bottom_y - prefill_height - height
            self.canvas.coords(self.vocal_fill_ids[i], x, bottom_y - prefill_height, x + bar_width, fill_y)
            self.canvas.itemconfig(self.vocal_fill_ids[i], fill=pcolor, state="normal")

            # First-bar silent fix
            if i == 0 and self.silent_frames >= 3:
                self.vocal_current_heights[0] = self.vocal_current_heights[1]

            # Collision check: tall bars reaching the blob area
            if fill_y < self.blob_y + (80 * self.blob_mass * self.zoom_level) and vol > 0.22:
                collision_detected = True

        # Trigger Super Saiyan if vocal bars physically hit the blob
        if collision_detected and not self.ss_active and time.time() - self.last_trigger_time > 15.0:
            self.trigger_super_saiyan()

        # Speech spikes (always active)
        if vol > 0.15:
            for i, sid in enumerate(self.speech_spike_ids):
                x = self.blob_x + random.randint(-60, 60)
                y = self.blob_y + random.randint(-40, 40)
                length = 20 + random.randint(0, 40) * vol
                self.canvas.coords(sid, x, y, x, y - length)
                self.canvas.itemconfig(sid, state="normal", fill=self.note_color if i % 2 == 0 else self.blob_color)
        else:
            for sid in self.speech_spike_ids:
                self.canvas.itemconfig(sid, state="hidden")

    def animate_loop(self):
        self.canvas.delete("note")
        self.update_blob_physics()
        self.update_super_saiyan_physics()   # NEW
        self.draw_vocal_eq() # vocal bars first
        self.draw_blob() # blob last → always on top
        self.after(25, self.animate_loop)

    def start_audio_thread(self):
        def audio_loop():
            try:
                with sd.InputStream(samplerate=44100, channels=1, callback=self.audio_callback, blocksize=1024):
                    while self.audio_thread_running:
                        time.sleep(0.05)
            except Exception as e:
                print("Audio error:", e)
        threading.Thread(target=audio_loop, daemon=True).start()

    def audio_callback(self, indata, frames, time_info, status):
        if status: return
        volume = float(np.abs(indata).mean())
        fft = np.abs(np.fft.rfft(indata[:, 0]))[:32]
        fft = fft / (fft.max() + 1e-8)
        self.audio_data = {"volume": volume, "fft": fft}

    def toggle_settings(self):
        if self.settings_win and self.settings_win.winfo_exists():
            self.settings_win.destroy()
            self.settings_win = None
        else:
            self.open_settings()

    def open_settings(self):
        if self.settings_win and self.settings_win.winfo_exists():
            return
        self.settings_win = tk.Toplevel(self)
        win = self.settings_win
        win.title("Sound Card Settings")
        win.attributes("-topmost", True)
        win.geometry("700x860")
        canvas = tk.Canvas(win, bg="#111133", highlightthickness=0)
        scrollbar = ttk.Scrollbar(win, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg="#111133")
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        scrollbar.pack(side="right", fill="y")
        row = 0
        tk.Label(scroll_frame, text="Background Color", font=("Helvetica", 14, "bold"), bg="#111133", fg="white").grid(row=row, column=0, columnspan=5, pady=12)
        row += 1
        tk.Button(scroll_frame, text="Pick Custom Color", command=self.pick_background).grid(row=row, column=0, columnspan=5, pady=4)
        row += 1
        colors = ["magenta", "red", "blue", "green", "white", "black", "grey", "#111133", "#00ffcc", "#ff00ff"]
        for i, c in enumerate(colors):
            btn = tk.Button(scroll_frame, text=c.title() if len(c) > 1 else c, bg=c,
                            fg="#000" if c in ["white","grey"] else "#fff",
                            command=lambda col=c: self.set_background(col))
            btn.grid(row=row + i//5, column=i%5, padx=6, pady=6, sticky="ew")
        row += 2
        tk.Label(scroll_frame, text="Blob & Notes Color", font=("Helvetica", 14, "bold"), bg="#111133", fg="white").grid(row=row, column=0, columnspan=5, pady=(20,5))
        row += 1
        tk.Button(scroll_frame, text="Pick Blob Color", command=self.pick_blob_color).grid(row=row, column=0, columnspan=2, pady=4)
        tk.Button(scroll_frame, text="Pick Blob Outline", command=self.pick_blob_outline).grid(row=row, column=2, columnspan=2, pady=4)
        tk.Button(scroll_frame, text="Pick Music Note Color", command=self.pick_note_color).grid(row=row, column=4, pady=4)
        row += 1
        tk.Label(scroll_frame, text="Visibility Controls", font=("Helvetica", 14, "bold"), bg="#111133", fg="white").grid(row=row, column=0, columnspan=5, pady=(20,5))
        row += 1
        vis_frame = tk.Frame(scroll_frame, bg="#111133")
        vis_frame.grid(row=row, column=0, columnspan=5, pady=8)
        tk.Button(vis_frame, text="Blob Only", command=self.blob_only, width=12).pack(side="left", padx=6)
        tk.Button(vis_frame, text="Vocal Only", command=self.vocal_only, width=12).pack(side="left", padx=6)
        tk.Button(vis_frame, text="Hide All", command=self.hide_all, width=12).pack(side="left", padx=6)
        tk.Button(vis_frame, text="Show All", command=self.show_all, width=12).pack(side="left", padx=6)
        row += 1
        tk.Label(scroll_frame, text="Vocal Controls", font=("Helvetica", 14, "bold"), bg="#111133", fg="white").grid(row=row, column=0, columnspan=5, pady=(25,5))
        row += 1
        self.create_vocal_control(scroll_frame, "Gain", self.vocal_gain, "gain", row)
        row += 1
        self.create_vocal_control(scroll_frame, "Compression", self.vocal_compression, "compression", row)
        row += 1
        self.create_vocal_control(scroll_frame, "Transition Rate", self.vocal_transition_rate, "transition_rate", row)
        row += 1
        tk.Label(scroll_frame, text="Overlay Text (blank = hide)", font=("Helvetica", 14, "bold"), bg="#111133", fg="white").grid(row=row, column=0, columnspan=5, pady=(25,5))
        row += 1
        self.title_entry = tk.Entry(scroll_frame, font=("Helvetica", 12), width=40)
        self.title_entry.insert(0, self.overlay_text)
        self.title_entry.grid(row=row, column=0, columnspan=5, pady=4)
        self.title_entry.bind("<Return>", lambda e: self.update_overlay_text())
        self.title_entry.bind("<FocusOut>", lambda e: self.update_overlay_text())
        row += 1
        overlay_scale = tk.Scale(scroll_frame, from_=12, to=60, resolution=1, orient="horizontal",
                                 label="Overlay Text Size", command=self.set_overlay_font_size)
        overlay_scale.set(self.overlay_font_size)
        overlay_scale.grid(row=row, column=0, columnspan=5, sticky="ew", padx=40, pady=8)
        row += 1
        tk.Label(scroll_frame, text="Card Size & Zoom", font=("Helvetica", 14, "bold"), bg="#111133", fg="white").grid(row=row, column=0, columnspan=5, pady=(25,5))
        row += 1
        size_frame = tk.Frame(scroll_frame, bg="#111133")
        size_frame.grid(row=row, column=0, columnspan=5, pady=5)
        tk.Button(size_frame, text="Width +", command=lambda: self.resize_card(60, 0)).pack(side="left", padx=4)
        tk.Button(size_frame, text="Width -", command=lambda: self.resize_card(-60, 0)).pack(side="left", padx=4)
        tk.Button(size_frame, text="Height +", command=lambda: self.resize_card(0, 40)).pack(side="left", padx=4)
        tk.Button(size_frame, text="Height -", command=lambda: self.resize_card(0, -40)).pack(side="left", padx=4)
        tk.Button(size_frame, text="↗ Ratio +", command=lambda: self.resize_card(50, 38)).pack(side="left", padx=4)
        tk.Button(size_frame, text="↘ Ratio -", command=lambda: self.resize_card(-50, -38)).pack(side="left", padx=4)
        row += 1
        zoom_scale = tk.Scale(scroll_frame, from_=0.5, to=2.5, resolution=0.1, orient="horizontal",
                              label="Element Zoom", command=self.set_zoom_level)
        zoom_scale.set(self.zoom_level)
        zoom_scale.grid(row=row, column=0, columnspan=5, sticky="ew", padx=40, pady=15)
        row += 1
        tk.Button(scroll_frame, text="Close Settings", command=win.destroy).grid(row=row, column=0, columnspan=5, pady=20)

    def create_vocal_control(self, parent, label_text, current_value, control_type, row):
        frame = tk.Frame(parent, bg="#111133")
        frame.grid(row=row, column=0, columnspan=5, pady=4, sticky="ew")
        tk.Label(frame, text=label_text, bg="#111133", fg="white", width=18, anchor="w").pack(side="left")
        minus = tk.Button(frame, text="-", width=3, command=lambda: self.adjust_vocal(control_type, -0.1))
        minus.pack(side="left", padx=4)
        value_label = tk.Label(frame, text=f"{current_value:.2f}", bg="#111133", fg="#00ffcc", width=8)
        value_label.pack(side="left")
        plus = tk.Button(frame, text="+", width=3, command=lambda: self.adjust_vocal(control_type, 0.1))
        plus.pack(side="left", padx=4)
        setattr(self, f"vocal_label_{control_type}", value_label)

    def adjust_vocal(self, control_type, delta):
        if control_type == "gain":
            self.vocal_gain = max(0.0, min(9.90, self.vocal_gain + delta))
            self.vocal_label_gain.config(text=f"{self.vocal_gain:.2f}")
        elif control_type == "compression":
            self.vocal_compression = max(0.0, min(1.0, self.vocal_compression + delta))
            self.vocal_label_compression.config(text=f"{self.vocal_compression:.2f}")
        elif control_type == "transition_rate":
            self.vocal_transition_rate = max(0.001, min(1.0, self.vocal_transition_rate + delta))
            self.vocal_label_transition_rate.config(text=f"{self.vocal_transition_rate:.3f}")
        self.save_settings()

    def set_overlay_font_size(self, val):
        self.overlay_font_size = int(float(val))
        self.save_settings()

    def update_overlay_text(self):
        new_text = self.title_entry.get().strip()
        self.overlay_text = new_text
        self.save_settings()

    def blob_only(self):
        self.show_blob = True
        self.show_vocal = False
        self.save_settings()

    def vocal_only(self):
        self.show_blob = False
        self.show_vocal = True
        self.save_settings()

    def hide_all(self):
        self.show_blob = False
        self.show_vocal = False
        self.save_settings()

    def show_all(self):
        self.show_blob = True
        self.show_vocal = True
        self.save_settings()

    def pick_background(self):
        color = colorchooser.askcolor()[1]
        if color:
            self.set_background(color)
            self.save_settings()

    def set_background(self, color):
        self.bg_color = color
        self.configure(bg=color)
        self.canvas.configure(bg=color)
        self.title_label.configure(bg=color)
        self.footer_label.configure(bg=color)

    def pick_blob_color(self):
        color = colorchooser.askcolor()[1]
        if color:
            self.blob_color = color
            self.save_settings()

    def pick_blob_outline(self):
        color = colorchooser.askcolor()[1]
        if color:
            self.blob_outline_color = color
            self.title_label.configure(fg=color)
            self.footer_label.configure(fg=color)
            self.save_settings()

    def pick_note_color(self):
        color = colorchooser.askcolor()[1]
        if color:
            self.note_color = color
            self.save_settings()

    def resize_card(self, dw, dh):
        w = self.winfo_width() + dw
        h = self.winfo_height() + dh
        self.geometry(f"{w}x{h}")
        self.save_settings()

    def set_zoom_level(self, val):
        self.zoom_level = float(val)
        self.save_settings()

    def on_key_press(self, event):
        key = event.keysym.lower()
        if key in self.key_force:
            self.key_force[key] = 1

    def on_key_release(self, event):
        key = event.keysym.lower()
        if key in self.key_force:
            self.key_force[key] = 0

    def quit_app(self):
        if messagebox.askyesno("Save Settings", "Save current settings (including window size) for next launch?"):
            if self.save_settings():
                print("✅ Settings saved successfully for next launch")
            else:
                print("⚠️ Settings save failed")
        else:
            print("Settings not saved for next launch")
        self.audio_thread_running = False
        time.sleep(0.3)
        self.destroy()


if __name__ == "__main__":
    app = SoundCardApp()
    app.mainloop()
