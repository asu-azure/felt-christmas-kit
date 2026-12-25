"""Command line for the film.

  uv run make.py check              test the computer and estimate the render time
  uv run make.py still 5.0 9.8      one finished picture at each time (seconds)
  uv run make.py preview            whole film, half size and grainy, for checking timing
  uv run make.py film               whole film, full quality
  uv run make.py film 3.6 7.4       only re-render these seconds, keep the other frames
  uv run make.py film --resume      carry on after an interruption, only if nothing was edited since
  uv run make.py video              rebuild the video from existing frames (after changing sound.py or grade.py)

Add --cpu to ignore the graphics card. Everything is written to out/.
"""
import io
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
FPS, HOLD = 24, 2  # 24 frames a second, each pose held for two: the stop-motion feel
FONT = HERE / "assets" / "Itim-Regular.ttf"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def build(quality, threads=0):
    from kit import craft
    craft.reset()
    import film
    return film.Film(quality, HERE / "faces", OUT / f"work_{os.getpid()}", FONT, threads)


def frames(start=None, end=None):
    import film
    last = round(film.DURATION * FPS)
    a = 0 if start is None else int(start * FPS) // HOLD * HOLD
    return list(range(a, last if end is None else min(last, round(end * FPS)), HOLD))


def worker(quality, index, count, threads, todo):
    f = build(quality, threads)
    print(f"DEVICE {f.stage.device or 'processor'}", flush=True)
    d = OUT / f"frames_{quality}"
    for n in todo[index::count]:
        f.frame(n / FPS)
        tmp = d / f"part_{index}.jpg"
        f.stage.save(tmp)
        os.replace(tmp, d / f"{n:05d}.jpg")
        print("DONE", n, flush=True)


def has_gpu(cpu):
    if cpu:
        return False
    code = "import sys; sys.path.insert(0, sys.argv[1]); from kit.stage import pick_device; print('GPU=' + (pick_device(True) or ''))"
    r = subprocess.run([sys.executable, "-c", code, str(HERE)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    name = next((x[4:] for x in r.stdout.splitlines() if x.startswith("GPU=")), "")
    return name or False


def render(quality, todo, cpu):
    d = OUT / f"frames_{quality}"
    d.mkdir(parents=True, exist_ok=True)
    gpu = has_gpu(cpu)
    cores = os.cpu_count() or 4
    count = 1 if gpu else max(1, min(6, cores // 2, len(todo)))
    threads = 0 if gpu else max(1, cores // count)
    print(f"Rendering {len(todo)} pictures on {gpu or f'the processor ({cores} threads, {count} at a time)'}", flush=True)
    env = dict(os.environ, KIT_GPU="1" if gpu else "0", PYTHONUTF8="1")
    listing = OUT / "todo.txt"
    listing.write_text(" ".join(map(str, todo)))
    logs = [open(OUT / f"log_{i}.txt", "w", encoding="utf-8") for i in range(count)]
    for n in todo:
        (d / f"{n:05d}.jpg").unlink(missing_ok=True)
    procs = [subprocess.Popen([sys.executable, str(HERE / "make.py"), "_worker", quality, str(i), str(count), str(threads)],
                              stdout=logs[i], stderr=subprocess.STDOUT, env=env) for i in range(count)]
    began, shown = time.time(), 0
    try:
        while any(p.poll() is None for p in procs):
            time.sleep(2)
            done = sum((d / f"{n:05d}.jpg").exists() for n in todo)
            if done and time.time() - shown > 20:
                left = (time.time() - began) / done * (len(todo) - done)
                print(f"  {done}/{len(todo)} done, about {left / 60:.0f} min left", flush=True)
                shown = time.time()
    except KeyboardInterrupt:
        for p in procs:
            p.terminate()
        sys.exit("Stopped. Use --resume to carry on.")
    for f in logs:
        f.close()
    missing = [n for n in todo if not (d / f"{n:05d}.jpg").exists()]
    if missing:
        for i in range(count):
            print("".join((OUT / f"log_{i}.txt").read_text(encoding="utf-8", errors="replace").splitlines(True)[-15:]))
        sys.exit(f"{len(missing)} pictures failed. The end of the render log is above.")
    print(f"  finished in {(time.time() - began) / 60:.1f} min ({(time.time() - began) / len(todo):.1f} s a picture)", flush=True)


def video(quality):
    import film
    import imageio_ffmpeg
    from PIL import Image
    from kit import sound
    from kit.grade import grade
    d, todo = OUT / f"frames_{quality}", frames()
    missing = [n for n in todo if not (d / f"{n:05d}.jpg").exists()]
    if missing:
        sys.exit(f"{len(missing)} pictures are missing, first at {missing[0] / FPS:.2f} s. Render them before making the video.")
    wav = sound.write(OUT / "sound.wav", film)
    out = OUT / (("preview-" if quality == "preview" else "") + film.OUT_NAME)
    width = film.FINAL_WIDTH if quality == "film" else 960
    p = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS // HOLD), "-i", "-",
                          "-i", str(wav), "-map", "0:v", "-map", "1:a", "-vf", f"scale={width}:-2:flags=lanczos:in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p,fps={FPS}",
                          "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264", "-crf", "21",
                          "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out)], stdin=subprocess.PIPE)
    for n in todo:
        im = grade(Image.open(d / f"{n:05d}.jpg"), n)
        t = n / FPS
        fade = min(1, t / .5, (film.DURATION - t) / .6)
        if fade < 1:
            im = Image.blend(Image.new("RGB", im.size), im, max(0, fade))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=97, subsampling=0)
        p.stdin.write(b.getvalue())
    p.stdin.close()
    if p.wait():
        sys.exit("ffmpeg failed, see the message above.")
    print(f"Video: {out}")


def still(times, cpu, quality="film"):
    from PIL import Image
    from kit.grade import grade
    os.environ["KIT_GPU"] = "1" if has_gpu(cpu) else "0"
    f = build(quality)
    OUT.mkdir(exist_ok=True)
    made = []
    for t in times:
        t = int(t * FPS) // HOLD * HOLD / FPS
        path = OUT / f"still_{t:05.2f}.jpg"
        f.frame(t)
        began = time.time()
        f.stage.save(path)
        made.append(time.time() - began)
        grade(Image.open(path), int(t * FPS)).save(path, quality=93)
        print(f"Picture: {path} ({made[-1]:.1f} s)", flush=True)
    return f.stage.device, made


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    cpu, resume = "--cpu" in sys.argv, "--resume" in sys.argv
    what = args[0] if args else "help"
    if what == "_worker":
        todo = list(map(int, (OUT / "todo.txt").read_text().split()))
        worker(args[1], int(args[2]), int(args[3]), int(args[4]), todo)
    elif what == "check":
        device, took = still([5.0, 9.8], cpu)
        n = len(frames())
        print(f"Rendering on: {device or 'the processor (no supported graphics card found)'}")
        print(f"Whole film: {n} pictures, very roughly {n * took[-1] / 60:.0f} minutes at full quality")
    elif what == "still":
        still([float(x) for x in args[1:]] or [5.0], cpu)
    elif what in ("preview", "film"):
        span = [float(x) for x in args[1:3]]
        todo = frames(*span)
        if resume:
            todo = [n for n in todo if not (OUT / f"frames_{what}" / f"{n:05d}.jpg").exists()]
        if todo:
            render(what, todo, cpu)
        video(what)
    elif what == "video":
        video("preview" if "--preview" in sys.argv else "film")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
