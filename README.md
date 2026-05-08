# 🎵 Sound Card

**A real-time microphone visualizer with a faux-living physics blob + vocal EQ bars with fun interactions like Dragon Ball GT inspired Super Saiyan power-up!**

A fun, floating window that turns your voice (or any audio) into a bouncy, reactive blob with glowing vocal bars. Perfect for streaming, music production, or just vibing while you sing/talk. Set the background to your OBS chroma key color and capture to throw in the scene or let run always-on-top directly on your streaming screen.
<br></br><br></br>

## ✨ Features

- **Living Blob Physics** — bouncy, wanders around, reacts to volume & FFT with spikes
- **Vocal EQ Bars** — real-time frequency bars at the bottom 
- **Super Saiyan Mode 🔥** — New DBGT Vegeta-inspired transformation!
- **Fully customizable** — colors, zoom, overlay text, window size
- **Keyboard controls** (WASD) + mouse poke
- **Always-on-top** window (great for overlays)
- **Ultra lightweight** — runs at ~25 FPS with almost no CPU/RAM usage
- **Persistent settings** saved to `soundcard.crumbs`
<br></br><br></br>
### 🌀 Super Saiyan Power-Up (NEW!)

Trigger the epic transformation in **two ways**:

1. **Click 3 times without double-clicking** the blob within 9 seconds
2. **Vocal bars collide** with the blob (sing loud or crank the vocal gain)

**Animation sequence** (smooth, ease-in/ease-out):
- Hit reaction + small aura
- Charging (yellow → gold aura, spiky blob)
- Fly up with zoom + green burst
- Full powered gold Super Saiyan form
- Mosh-pit punk dance
- Cooldown + random direction change back to normal
  
<br></br><br></br>
## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Audio Source

### Installation

```bash
# 1. Clone the repo
git clone https://github.com/YOURUSERNAME/soundcard.git
cd soundcard

# 2. Create & activate virtual environment
python -m venv venv
# On Linux/macOS:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# 3. Install dependencies
pip install sounddevice numpy

# 4. Run it
python soundcard.py
```

Or just run the shebang line shown at the top of the file.
<br></br><br></br>
## 🎮 Controls

| Action                    | How to do it                          |
|--------------------------|---------------------------------------|
| Poke / launch blob       | Left-click on the blob                |
| Toggle blob / vocal bars | Double-click (bottom = vocal, else blob) |
| Move blob (keyboard)     | WASD keys                             |
| Open settings            | Click the ⚙ button                    |
| Close app                | Click the ✕ button                    |
| **Super Saiyan**         | Triple-click blob or vocal collision  |

<br></br><br></br>
## ⚙️ Settings

- Background, blob, outline, and note colors
- Element zoom level
- Overlay text (with size control)
- Vocal gain, compression, transition rate
- Window size controls

All settings are automatically saved and restored on next launch.
<br></br><br></br>
## 📁 Project Structure

```
soundcard/
├── soundcard.py          ← Main app (this is the only file you need)
├── soundcard.crumbs      ← Auto-generated settings file
└── README.md
```
<br></br><br></br>
## 🛠️ Tech Stack

- **Tkinter** + Canvas for rendering
- **sounddevice** for low-latency input/output
- **NumPy** for real-time FFT
- Pure Python — no heavy frameworks
<br></br><br></br>
## 🎨 Inspiration & Credits

- Blob physics & visual style inspired by classic audio visualizers
- Super Saiyan animation inspired by Dragon Ball GT (Vegeta) references
- Designed by by **@Z0M8I3D**
- Coded by Grok 3 (expert)

---

<br></br><br></br>
