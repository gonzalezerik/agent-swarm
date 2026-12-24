#!/usr/bin/env python3
"""Draws figures/*.svg. Python standard library only: python3 tools/figures.py"""
import html, pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "figures"
LIGHT = dict(bg="#ffffff", ink="#191919", sub="#5c5c5c", box="#eef3fa", line="#6b7785", blue="#257de0", hot="#c2185b", soft="#fdeaf1")
DARK = dict(bg="#191919", ink="#efefef", sub="#b4b4b4", box="#25303d", line="#93a0ae", blue="#338ced", hot="#ff7aa8", soft="#3a2029")

def css():
    v = lambda d: ";".join(f"--{k}:{c}" for k, c in d.items())
    return (f"svg{{{v(LIGHT)}}}@media(prefers-color-scheme:dark){{svg{{{v(DARK)}}}}}")

RULES = """text{font-family:Inter,system-ui,sans-serif;fill:var(--ink);font-size:15px}
.t{font-weight:600}.s{fill:var(--sub);font-size:14px}.m{text-anchor:middle}.e{text-anchor:end}
.bg{fill:var(--bg)}.box{fill:var(--box);stroke:var(--line);stroke-width:1.2}.hot{fill:var(--soft);stroke:var(--hot);stroke-width:1.6}
.bar{fill:var(--blue)}.l{fill:none;stroke:var(--line);stroke-width:1.8}.lh{fill:none;stroke:var(--hot);stroke-width:2.2}
.a{fill:var(--line)}.ah{fill:var(--hot)}"""

class Fig:
    def __init__(self, name, w, h, title, desc):
        self.name, self.w, self.h, self.title, self.desc, self.p, self.top = name, w, h, title, desc, [], 0
    def text(self, x, y, s, c=""):
        self.p.append(f'<text x="{x}" y="{y}" class="{c}">{html.escape(s)}</text>')
    def box(self, x, y, w, h, title, lines=(), hot=False):
        self.p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" class="{"hot" if hot else "box"}"/>')
        n = 1 + len(lines); top = y + h / 2 - (n - 1) * 10 + 5
        self.text(x + w / 2, top, title, "t m")
        for i, s in enumerate(lines, 1): self.text(x + w / 2, top + i * 20, s, "s m")
    def arrow(self, pts, hot=False):
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        end = (x1 - 8 * dx, y1 - 8 * dy)
        d = "M" + " L".join(f"{x} {y}" for x, y in pts[:-1] + [end])
        self.p.append(f'<path d="{d}" class="{"lh" if hot else "l"}"/>')
        a = [(x1, y1), (x1 - 10 * dx + 5 * dy, y1 - 10 * dy + 5 * dx), (x1 - 10 * dx - 5 * dy, y1 - 10 * dy - 5 * dx)]
        self.p.append(f'<polygon points="{" ".join(f"{x},{y}" for x, y in a)}" class="{"ah" if hot else "a"}"/>')
    def bar(self, x, y, w, h, tip):
        self.p.append(f'<path d="M{x} {y}h{w-4}a4 4 0 0 1 4 4v{h-8}a4 4 0 0 1 -4 4h{-(w-4)}z" class="bar"><title>{html.escape(tip)}</title></path>')
    def save(self):
        s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {self.top} {self.w} {self.h - self.top}" role="img" aria-labelledby="{self.name}-t {self.name}-d">'
             f'<title id="{self.name}-t">{html.escape(self.title)}</title><desc id="{self.name}-d">{html.escape(self.desc)}</desc>'
             f'<style>{css()}{RULES}</style><rect width="{self.w}" height="{self.h}" class="bg"/>' + "".join(self.p) + "</svg>\n")
        (OUT / f"{self.name}.svg").write_text(s)

def loop():
    f = Fig("loop", 960, 400, "One job, from request to merge", "Request, run file, brief, work, report, check. If it holds, merge. If not, feedback and another round.")
    f.top = 40
    f.box(20, 60, 150, 84, "Request", ["person,", "a few sentences"])
    f.box(215, 60, 150, 84, "Run file", ["goal, limits,", "what done means"])
    f.box(410, 60, 150, 84, "Brief", ["coordinator,", "one exact job"])
    f.box(605, 60, 150, 84, "Work", ["worker, in its", "own worktree"])
    f.box(800, 60, 140, 84, "Report", ["claims and", "evidence"])
    for x in (170, 365, 560, 755): f.arrow([(x, 102), (x + 45, 102)])
    f.box(780, 230, 160, 84, "Check", ["read the code,", "hidden tests"], hot=True)
    f.arrow([(870, 144), (870, 230)])
    f.box(600, 230, 140, 84, "Feedback", ["what is wrong,", "what to test"], hot=True)
    f.arrow([(780, 272), (740, 272)], True)
    f.arrow([(680, 230), (680, 144)], True)
    f.text(664, 192, "another round", "s e")
    f.arrow([(860, 314), (860, 356), (365, 356)])
    f.text(480, 346, "it holds", "s")
    f.box(215, 314, 150, 72, "Merge", ["then a real run"])
    f.box(20, 200, 345, 72, "Shared rules", ["lessons from every check, read by all workers"])
    f.arrow([(600, 250), (365, 250)], True)
    f.arrow([(290, 200), (290, 172), (485, 172), (485, 144)])
    f.save()

def parts():
    f = Fig("parts", 960, 400, "Where things run", "A laptop or phone attaches to an always-on machine. It reaches local models, cloud models and a build machine.")
    f.box(20, 150, 170, 90, "Laptop or phone", ["attach and look,", "can disconnect"])
    f.p.append('<rect x="260" y="30" width="360" height="340" rx="10" class="box" style="fill:none"/>')
    f.text(440, 60, "Always-on machine (tmux)", "t m")
    f.box(285, 80, 310, 64, "Coordinator", ["one tab"], hot=True)
    f.box(285, 160, 310, 64, "Workers and reviewer", ["one tab each"])
    f.box(285, 240, 145, 110, "Files", ["briefs, reports,", "status, rules"])
    f.box(450, 240, 145, 110, "Scripts", ["watch, queue,", "watchdog, notify"])
    f.arrow([(190, 195), (260, 195)]); f.text(225, 182, "mosh", "s m")
    f.box(710, 40, 230, 84, "Local models", ["GPU server, own GPU,", "laptop when plugged in"])
    f.box(710, 158, 230, 84, "Cloud models", ["coordinator, one Codex,", "one Gemini"])
    f.box(710, 276, 230, 84, "Build machine", ["builds and tests", "in containers"])
    for y in (82, 200, 318): f.arrow([(620, y), (710, y)])
    f.save()

def prompts():
    f = Fig("prompts", 960, 440, "Five loops of self-prompting", "From fast to slow: own tests, feedback rounds, note to the next session, coordinator wake-up, shared rules.")
    f.text(40, 34, "Loop", "t"); f.text(330, 34, "What writes the next prompt", "t"); f.text(740, 34, "How often", "t")
    rows = [("1  Worker checks itself", "Test output and the questions in the rules", "every few minutes"),
            ("2  Check and feedback", "The coordinator, after reading the code", "every round"),
            ("3  Note to the next session", "The worker, into its state file", "when context gets long"),
            ("4  Coordinator wakes up", "RUN.md and STATUS.md, read again", "on events, or when idle"),
            ("5  Mistakes become rules", "The coordinator, into the shared rules", "when a mistake could repeat")]
    for i, (a, b, c) in enumerate(rows):
        y = 54 + i * 76; hot = i in (1, 4)
        f.p.append(f'<rect x="20" y="{y}" width="920" height="62" rx="8" class="{"hot" if hot else "box"}"/>')
        f.text(40, y + 37, a, "t"); f.text(330, y + 37, b); f.text(740, y + 37, c, "s")
    f.save()

def gates():
    f = Fig("gates", 960, 420, "Seven gates, cheapest first", "Own tests, reading the code, hidden tests, second worker, other model family, real run, person.")
    rows = [("1  Own tests", "worker", "ordinary bugs"), ("2  Reading the code", "coordinator", "claims the code does not support"),
            ("3  Hidden tests", "coordinator", "cases the author never thought of"), ("4  Second worker", "another model", "wrong sources, wrong numbers"),
            ("5  Other model family", "reviewer", "faults the first family shares"), ("6  Real run", "the program itself", "what simulated tests cannot show"),
            ("7  Person", "you", "the wrong thing, built well")]
    f.text(40, 28, "Gate", "t"); f.text(300, 28, "Who", "t"); f.text(520, 28, "What it is there to catch", "t")
    for i, (a, b, c) in enumerate(rows):
        y = 42 + i * 53
        f.p.append(f'<rect x="20" y="{y}" width="920" height="43" rx="8" class="{"hot" if i == 2 else "box"}"/>')
        f.text(40, y + 27, a, "t"); f.text(300, y + 27, b, "s"); f.text(520, y + 27, c)
    f.save()

def bars(name, title, desc, rows, unit, top, note=""):
    h = 70 + len(rows) * 36 + (28 if note else 0)
    f = Fig(name, 960, h, title, desc); f.text(20, 32, title, "t")
    for i, (label, v, shown) in enumerate(rows):
        y = 54 + i * 36
        f.text(230, y + 16, label, "e"); w = round(v / top * 560); f.bar(244, y, w, 22, f"{label}: {v} {unit}")
        f.text(244 + w + 10, y + 16, shown)
    if note: f.text(20, h - 14, note, "s")
    f.save()

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); loop(); parts(); prompts(); gates()
    bars("rounds", "Feedback files per job, build run", "Drawing 18, control names 10, waits 6, connecting 6, four jobs with 4.",
         [("Drawing", 18, "18"), ("Control names", 10, "10"), ("Waits", 6, "6"), ("Connecting the parts", 6, "6"), ("Standing rules", 4, "4"),
          ("“This” and “here”", 4, "4"), ("Captions", 4, "4"), ("First build", 4, "4")], "files", 18, "The eight jobs with the most. Many needed one.")
    bars("throughput", "Tokens per second from one GPU, all sessions together", "145, 193, 196 and 212 for 1, 4, 8 and 16 sessions.",
         [("1 session", 145, "145 in total, 145 each"), ("4 sessions", 193, "193 in total, about 48 each"), ("8 sessions", 196, "196 in total, about 25 each"),
          ("16 sessions", 212, "212 in total, about 13 each")], "tokens/s", 230, "Measured on a laptop with 2,000-token answers.")
