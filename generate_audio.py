#!/usr/bin/env python3
"""
Tạo file audio MP3 cho bộ đề luyện thi Tiếng Anh lớp 3 (HK1) bằng edge-tts.
- Tự động đổi giọng nam/nữ theo vai `voice` trong `transcript`.
- Tốc độ đọc chậm rõ (mặc định: -15%).
- Ghép các lượt thoại thành `./audio/de-XX-pY.mp3` (cần pydub + ffmpeg).
- Tùy chọn tạo thêm file audio câu hỏi Speaking `./audio/de-XX-spY.mp3`.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_VOICES = {
    "narrator": "en-US-AriaNeural",
    "female": "en-US-JennyNeural",
    "girl": "en-US-AnaNeural",
    "male": "en-US-GuyNeural",
    "boy": "en-GB-RyanNeural",
}


def resolve_ffmpeg() -> str | None:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).exists():
            return exe
    except ImportError:
        pass
    return None


def check_dependencies() -> str:
    missing = []
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        missing.append("edge-tts")

    if missing:
        print(
            "Thiếu thư viện Python: "
            + ", ".join(missing)
            + "\nCài đặt bằng lệnh:\n  pip install edge-tts pydub imageio-ffmpeg",
            file=sys.stderr,
        )
        sys.exit(1)

    ffmpeg_exe = resolve_ffmpeg()
    if ffmpeg_exe is None:
        print(
            "Chưa tìm thấy `ffmpeg` (cần thiết để ghép nhiều giọng MP3).\n"
            "Cách dễ nhất:\n"
            "  pip install imageio-ffmpeg\n"
            "Hoặc cài ffmpeg hệ thống:\n"
            "  - Windows: winget install Gyan.FFmpeg\n"
            "  - macOS:   brew install ffmpeg\n"
            "  - Ubuntu:  sudo apt install ffmpeg",
            file=sys.stderr,
        )
        sys.exit(1)

    # Cấu hình pydub dùng ffmpeg tìm được nếu có pydub
    try:
        from pydub import AudioSegment

        AudioSegment.converter = ffmpeg_exe
        ff_dir = str(Path(ffmpeg_exe).parent)
        if ff_dir not in os.environ.get("PATH", ""):
            os.environ["PATH"] = ff_dir + os.pathsep + os.environ.get("PATH", "")
    except ImportError:
        pass

    return ffmpeg_exe


async def synth_to_file(text: str, voice: str, rate: str, out_path: Path) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await communicate.save(str(out_path))


def concat_with_ffmpeg(ffmpeg_exe: str, segments: list[tuple[Path, int]], out_path: Path, tmp_dir: Path) -> None:
    """Ghép nhiều file MP3 với khoảng nghỉ bằng filter_complex của ffmpeg (không cần ffprobe)."""
    cmd = [ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error"]
    filter_parts = []
    concat_inputs = []
    for i, (seg_path, pause_after_ms) in enumerate(segments):
        cmd.extend(["-i", str(seg_path)])
        if pause_after_ms > 0:
            dur_s = pause_after_ms / 1000.0
            filter_parts.append(f"[{i}:a]aresample=24000,aformat=channel_layouts=mono,apad=pad_dur={dur_s:.3f}[a{i}]")
        else:
            filter_parts.append(f"[{i}:a]aresample=24000,aformat=channel_layouts=mono[a{i}]")
        concat_inputs.append(f"[a{i}]")

    filter_parts.append(f"{''.join(concat_inputs)}concat=n={len(segments)}:v=0:a=1[out]")
    filter_complex = ";".join(filter_parts)
    cmd.extend(["-filter_complex", filter_complex, "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "128k", str(out_path)])
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg lỗi ({res.returncode}): {res.stderr.strip()}")


async def build_listening_part(
    part: dict,
    out_path: Path,
    rate: str,
    pause_ms: int,
    tmp_dir: Path,
    ffmpeg_exe: str,
) -> None:
    transcript = part.get("transcript") or []
    if not transcript:
        print(f"  [Bỏ qua] {part.get('partId')}: không có transcript.")
        return

    turns = []
    for idx, turn in enumerate(transcript):
        text = (turn.get("text") or "").strip()
        if not text:
            continue
        role = (turn.get("voice") or "narrator").lower()
        voice = DEFAULT_VOICES.get(role, DEFAULT_VOICES["narrator"])
        seg_file = tmp_dir / f"{out_path.stem}_{idx:02d}.mp3"
        await synth_to_file(text=text, voice=voice, rate=rate, out_path=seg_file)
        turns.append((seg_file, role))

    if not turns:
        return

    segments: list[tuple[Path, int]] = []
    for i, (seg_file, _role) in enumerate(turns):
        if i < len(turns) - 1:
            next_role = turns[i + 1][1]
            # Nghỉ dài hơn một chút trước mỗi lượt đọc của Narrator ("One.", "Two."...)
            gap = pause_ms + (350 if next_role == "narrator" else 0)
        else:
            gap = 0
        segments.append((seg_file, gap))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    concat_with_ffmpeg(ffmpeg_exe, segments, out_path, tmp_dir)
    print(f"  [OK] {out_path}")


async def process_exam(
    exam_path: Path,
    audio_dir: Path,
    rate: str,
    pause_ms: int,
    skip_speaking: bool,
    ffmpeg_exe: str,
) -> None:
    with exam_path.open("r", encoding="utf-8") as f:
        exam = json.load(f)

    print(f"\n=== Đang tạo audio cho {exam.get('id')} ({exam.get('title')}) ===")
    with tempfile.TemporaryDirectory(prefix="g3_audio_") as tmp:
        tmp_dir = Path(tmp)

        # Listening parts
        for part in exam.get("sections", {}).get("listening", {}).get("parts", []):
            rel = part.get("audio") or f"./audio/{exam['id']}-{part['partId']}.mp3"
            out_path = audio_dir / Path(rel).name
            await build_listening_part(part, out_path, rate=rate, pause_ms=pause_ms, tmp_dir=tmp_dir, ffmpeg_exe=ffmpeg_exe)

        # Speaking prompt audio (tùy chọn)
        if not skip_speaking:
            sp_voice = DEFAULT_VOICES["female"]
            for part in exam.get("sections", {}).get("speaking", {}).get("parts", []):
                for q in part.get("questions", []):
                    rel = q.get("audio")
                    prompt = (q.get("prompt") or "").strip()
                    if not rel or not prompt:
                        continue
                    out_path = audio_dir / Path(rel).name
                    out_path.parent.mkdir(parents=True, exist_ok=True)
                    await synth_to_file(text=prompt, voice=sp_voice, rate=rate, out_path=out_path)
                    print(f"  [OK] {out_path}")


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Sinh file audio .mp3 từ JSON đề thi Tiếng Anh lớp 3 (edge-tts + pydub/ffmpeg)."
    )
    parser.add_argument("--exam", help="Chỉ tạo audio cho 1 mã đề (VD: de-01).")
    parser.add_argument("--rate", default="-15%", help="Tốc độ đọc edge-tts (mặc định: -15%%).")
    parser.add_argument("--pause-ms", type=int, default=650, help="Khoảng nghỉ giữa các lượt thoại (ms).")
    parser.add_argument("--skip-speaking", action="store_true", help="Bỏ qua file audio câu hỏi Speaking.")
    parser.add_argument("--manifest", default="./data/manifest.json", help="Đường dẫn tới manifest.json.")
    parser.add_argument("--audio-dir", default="./audio", help="Thư mục xuất file .mp3.")
    args = parser.parse_args()

    ffmpeg_exe = check_dependencies()

    base_dir = Path(__file__).resolve().parent
    manifest_path = (base_dir / args.manifest).resolve() if not Path(args.manifest).is_absolute() else Path(args.manifest)
    audio_dir = (base_dir / args.audio_dir).resolve() if not Path(args.audio_dir).is_absolute() else Path(args.audio_dir)

    with manifest_path.open("r", encoding="utf-8") as f:
        manifest = json.load(f)

    targets = [m for m in manifest if not args.exam or m["id"] == args.exam]
    if not targets:
        print(f"Không tìm thấy đề `{args.exam}` trong {manifest_path}", file=sys.stderr)
        sys.exit(1)

    for item in targets:
        exam_path = (base_dir / item["file"]).resolve()
        await process_exam(
            exam_path=exam_path,
            audio_dir=audio_dir,
            rate=args.rate,
            pause_ms=args.pause_ms,
            skip_speaking=args.skip_speaking,
            ffmpeg_exe=ffmpeg_exe,
        )

    print("\nHoàn tất tạo audio!")


if __name__ == "__main__":
    asyncio.run(main())
