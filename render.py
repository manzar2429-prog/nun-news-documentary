"""NUN NEWS Urdu – photo/video + narration documentary renderer (FFmpeg)."""
import argparse, csv, hashlib, math, shutil, subprocess, sys, tempfile, time
from pathlib import Path

FPS = 24
STILL = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO = {".mp4", ".mov", ".mkv", ".webm"}

def run(args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-filter_complex_threads", "1", "-filter_threads", "1",
                    *map(str, args)], check=True)

def duration(path):
    value = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)], text=True)
    d = float(value.strip())
    if not math.isfinite(d) or d <= 0:
        raise ValueError(f"Invalid duration: {path}")
    return d

def safe_path(project, value):
    if not value.strip():
        raise ValueError("Empty path in scenes.csv")
    p = (project / value.strip()).resolve()
    if not p.is_relative_to(project) or not p.is_file():
        raise ValueError(f"File missing or outside project: {value}")
    return p

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def concat_list(path, files):
    # Generated filenames contain only letters, numbers, dashes and dots.
    path.write_text("".join(f"file '{f.name}'\n" for f in files), encoding="utf-8")

def render(project, height, limit):
    project = project.resolve()
    w, h = (1280, 720) if height == 720 else (1920, 1080)
    cache = project / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    out = project / "output"
    out.mkdir(exist_ok=True)
    logo = project / "logo.png"
    music = project / "music.mp3"
    with (project / "scenes.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or not {"visual", "audio"}.issubset(rows[0]):
        raise ValueError("scenes.csv needs visual,audio columns and at least one row")
    if limit:
        rows = rows[:limit]
    film = []
    for i, row in enumerate(rows, 1):
        visual = safe_path(project, row["visual"])
        audio = safe_path(project, row["audio"])
        if visual.suffix.lower() not in STILL | VIDEO:
            raise ValueError(f"Unsupported visual: {visual}")
        frames = math.ceil(duration(audio) * FPS)
        film.append((visual, audio, frames))
    seconds = sum(n for _, _, n in film) / FPS
    print(f"{len(film)} scenes, planned duration {seconds:.2f}s, {w}x{h}", flush=True)
    start = time.monotonic()
    videos, audios = [], []
    version = digest(Path(__file__))
    logo_key = digest(logo) if logo.exists() else ""
    for i, (visual, audio, frames) in enumerate(film, 1):
        d = frames / FPS
        key = hashlib.sha256(
            f"{version}-{w}-{h}-{frames}-{i%2}-{digest(visual)}-{digest(audio)}-{logo_key}".encode()
        ).hexdigest()[:24]
        v = cache / f"{key}.mp4"
        a = cache / f"{key}.wav"
        if v.exists() and a.exists():
            print(f"Scene {i}/{len(film)}: reused", flush=True)
        else:
            print(f"Scene {i}/{len(film)}: {visual.name}, {d:.2f}s", flush=True)
            with tempfile.TemporaryDirectory() as tmp:
                tv, ta = Path(tmp)/"video.mp4", Path(tmp)/"audio.wav"
                if visual.suffix.lower() in STILL:
                    iw, ih = w*2, h*2
                    z = f"1+0.10*on/{max(1,frames-1)}" if i%2 else f"1.10-0.10*on/{max(1,frames-1)}"
                    filters = (
                        f"[0:v]scale={iw}:{ih}:force_original_aspect_ratio=increase,"
                        f"crop={iw}:{ih},setsar=1,zoompan=z='{z}':"
                        f"x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':"
                        f"d={frames}:s={w}x{h}:fps={FPS},setsar=1[base]"
                    )
                    inputs = ["-i", visual]
                else:
                    filters = (
                        f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,"
                        f"crop={w}:{h},setsar=1,fps={FPS},setpts=PTS-STARTPTS[base]"
                    )
                    inputs = ["-stream_loop", "-1", "-i", visual]
                if logo.exists():
                    inputs += ["-i", logo]
                    filters += f";[1:v]scale={w//8}:-2,format=rgba[mark];[base][mark]overlay=W-w-{w//40}:{h//35}:eof_action=repeat[branded]"
                    label = "branded"
                else:
                    label = "base"
                fade = min(0.20, d/4)
                filters += f";[{label}]fade=t=in:st=0:d={fade},fade=t=out:st={d-fade}:d={fade},format=yuv420p[v]"
                run([*inputs, "-filter_complex", filters, "-map", "[v]",
                     "-frames:v", frames, "-an", "-c:v", "libx264",
                     "-preset", "veryfast", "-crf", "21", "-threads", "2", tv])
                run(["-i", audio, "-map", "0:a:0",
                     "-af", f"aresample=48000,apad,atrim=duration={d:.9f}",
                     "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", ta])
                # A disconnected run leaves only .part files; successful clips are reusable.
                for src, dest in [(tv,v), (ta,a)]:
                    part = dest.with_suffix(dest.suffix + ".part")
                    shutil.copyfile(src, part)
                    part.replace(dest)
        videos.append(v)
        audios.append(a)
    vl, al = cache/"video-list.txt", cache/"audio-list.txt"
    concat_list(vl, videos)
    concat_list(al, audios)
    name = f"preview-{height}p.mp4" if limit else f"documentary-{height}p.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)/name
        args = ["-f","concat","-safe","0","-i",vl,
                "-f","concat","-safe","0","-i",al]
        if music.exists():
            fade = min(2, seconds/4)
            args += ["-stream_loop","-1","-i",music,"-filter_complex",
                     "[1:a]volume=0.85[voice];"
                     f"[2:a]aresample=48000,volume=0.10,afade=t=in:st=0:d={fade},"
                     f"afade=t=out:st={seconds-fade}:d={fade}[bg];"
                     "[voice][bg]amix=inputs=2:duration=first:normalize=0,"
                     "alimiter=limit=0.95[a]",
                     "-map","0:v:0","-map","[a]"]
        else:
            args += ["-map","0:v:0","-map","1:a:0"]
        run([*args,"-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000",
             "-t",f"{seconds:.9f}","-movflags","+faststart",target])
        dest = out/name
        part = dest.with_suffix(".mp4.part")
        shutil.copyfile(target, part)
        part.replace(dest)
    print(f"FINISHED: {dest} | {duration(dest):.2f}s | "
          f"{dest.stat().st_size/1e6:.1f} MB | {time.monotonic()-start:.1f}s elapsed", flush=True)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("project", type=Path)
    p.add_argument("--height", type=int, choices=[720,1080], default=720)
    p.add_argument("--limit", type=int, default=0, help="Render first N scenes as preview")
    args = p.parse_args()
    if args.limit < 0:
        p.error("--limit must not be negative")
    render(args.project, args.height, args.limit)
