"""Create synthetic test signals only. Not documentary footage or narration."""
from pathlib import Path
import sys, subprocess, csv
p = Path(sys.argv[1]).resolve()
(p/"visuals").mkdir(parents=True, exist_ok=True)
(p/"audio").mkdir(exist_ok=True)
def ff(*args):
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y",*map(str,args)],check=True)
for i, pattern in enumerate(["testsrc2","smptebars","testsrc"],1):
    ff("-f","lavfi","-i",f"{pattern}=size=1280x720:rate=24",
       "-frames:v",1,"-threads",1,p/"visuals"/f"{i:03}.png")
    ff("-f","lavfi","-i",f"sine=frequency={300+i*100}:duration=10",
       "-af","volume=0.06","-c:a","pcm_s16le",p/"audio"/f"{i:03}.wav")
with (p/"scenes.csv").open("w",newline="",encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["visual","audio"])
    writer.writerows([[f"visuals/{i:03}.png",f"audio/{i:03}.wav"] for i in range(1,4)])
print("Demo generated: 3 x 10-second test patterns and quiet tones.")
