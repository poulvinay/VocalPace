
#!/usr/bin/env python3

"""
Local TTS Narration Tool
Engine: Piper TTS
Default voice: en_US-ryan-high
"""

import argparse
import io
import re
import sys
import wave

from pathlib import Path
from piper_tts import PiperVoice, SynthesisConfig


BASE_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)
VOICE_DIR = BASE_DIR / "voices"
if getattr(sys, "frozen", False) and not VOICE_DIR.is_dir():
    VOICE_DIR = BASE_DIR.parent / "voices"
DEFAULT_VOICE = "en_US-ryan-high"

# All speeds are relative:
# 1.00 = normal, above 1.00 = faster, below 1.00 = slower.

PROFILES = {
    "opening": {
        "speed": 1.02,
        "sentence_pause": 0.22,
        "paragraph_pause": 0.50,
    },
    "heading": {
        "speed": 0.92,
        "sentence_pause": 0.25,
        "paragraph_pause": 0.75,
    },
    "paragraph": {
        "speed": 1.00,
        "sentence_pause": 0.24,
        "paragraph_pause": 0.42,
    },
    "feature_name": {
        "speed": 0.97,
        "sentence_pause": 0.20,
        "paragraph_pause": 0.28,
    },
    "feature_desc": {
        "speed": 1.00,
        "sentence_pause": 0.25,
        "paragraph_pause": 0.42,
    },
    "closing": {
        "speed": 1.04,
        "sentence_pause": 0.28,
        "paragraph_pause": 0.48,
    },
}

SECTION_NAMES = {
    "introduction",
    "key features",
    "why rails 8",
    "why rails 8?",
    "closing with call to action",
    "conclusion",
}


def clean_text(text):
    """Clean unnecessary spaces without damaging punctuation."""

    text = text.replace("\u00a0", " ")
    text = text.replace("–", "—")
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    text = re.sub(r"([,.!?;:])([^\s])", r"\1 \2", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def split_sentences(text):
    """Split text at sentence-ending punctuation."""

    text = clean_text(text)

    if not text:
        return []

    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", text)
        if sentence.strip()
    ]


def parse_script(script):
    """
    Supported labels:

    [Introduction]              -> Section heading
    [Feature: Solid Queue]      -> Feature heading
    [Solid Queue]               -> Feature heading (shortcut)
    [Pause: 1.0]                -> Custom silence in seconds
    """

    events = []
    paragraph_lines = []

    current_type = "opening"
    closing_section = False

    def flush_paragraph():
        nonlocal paragraph_lines

        if paragraph_lines:
            text = clean_text(" ".join(paragraph_lines))

            if text:
                events.append((current_type, text))

            paragraph_lines = []

    for raw_line in script.splitlines():
        line = raw_line.strip()

        # Empty lines separate paragraphs.
        if not line:
            flush_paragraph()
            continue

        # Custom pause directive.
        pause_match = re.fullmatch(
            r"\[Pause:\s*(\d+(?:\.\d+)?)\]",
            line,
            re.IGNORECASE,
        )

        if pause_match:
            flush_paragraph()
            events.append(("pause", float(pause_match.group(1))))
            continue

        # Heading / feature label.
        if line.startswith("[") and line.endswith("]"):
            flush_paragraph()

            label = clean_text(line[1:-1])
            normalized = label.lower()

            if normalized.startswith("heading:"):
                heading = clean_text(label.split(":", 1)[1])
                events.append(("heading", heading))

                closing_section = (
                    heading.lower().startswith("closing")
                    or heading.lower() == "conclusion"
                )
                current_type = (
                    "closing" if closing_section else "paragraph"
                )

            elif normalized.startswith("feature:"):
                feature = clean_text(label.split(":", 1)[1])
                events.append(("feature_name", feature))
                current_type = "feature_desc"

            elif normalized in SECTION_NAMES:
                events.append(("heading", label))

                closing_section = (
                    normalized.startswith("closing")
                    or normalized == "conclusion"
                )
                current_type = (
                    "closing" if closing_section else "paragraph"
                )

            else:
                # Any other bracketed label is treated as a feature.
                events.append(("feature_name", label))
                current_type = "feature_desc"

            continue

        paragraph_lines.append(line)

    flush_paragraph()

    return events


def synthesize_chunk(voice, text, profile):
    """Generate one speech segment as WAV audio."""

    buffer = io.BytesIO()

    config = SynthesisConfig(
        length_scale=1.0 / profile["speed"],
        volume=1.0,
    )

    with wave.open(buffer, "wb") as wav_file:
        voice.synthesize_wav(
            text,
            wav_file,
            syn_config=config,
        )

    buffer.seek(0)

    with wave.open(buffer, "rb") as wav_file:
        params = wav_file.getparams()
        frames = wav_file.readframes(wav_file.getnframes())

    return params, frames


def make_silence(params, seconds):
    """Create actual silent audio between segments."""

    frame_count = int(params.framerate * seconds)

    silence_size = (
        frame_count
        * params.nchannels
        * params.sampwidth
    )

    return b"\x00" * silence_size


def process_script(voice, script):
    events = parse_script(script)

    audio_parts = []
    audio_params = None

    print("\nProcessing narration...\n")

    for event_type, content in events:

        if event_type == "pause":
            if audio_params:
                print(f"[Pause: {content}s]")
                audio_parts.append(
                    make_silence(audio_params, content)
                )
            continue

        profile = PROFILES[event_type]

        if event_type in ("heading", "feature_name"):
            sentences = [content]
        else:
            sentences = split_sentences(content)

        print(f"\n[{event_type.upper()}] {content}")

        for index, sentence in enumerate(sentences):
            params, frames = synthesize_chunk(
                voice,
                sentence,
                profile,
            )

            if audio_params is None:
                audio_params = params

            elif (
                params.framerate != audio_params.framerate
                or params.nchannels != audio_params.nchannels
                or params.sampwidth != audio_params.sampwidth
            ):
                raise ValueError(
                    "Audio format changed between segments."
                )

            audio_parts.append(frames)

            # Pause between sentences, not after the final sentence.
            if index < len(sentences) - 1:
                audio_parts.append(
                    make_silence(
                        params,
                        profile["sentence_pause"],
                    )
                )

        # Pause after the complete paragraph or label.
        audio_parts.append(
            make_silence(
                audio_params,
                profile["paragraph_pause"],
            )
        )

    if not audio_parts or audio_params is None:
        raise ValueError("No speech was generated.")

    return audio_params, b"".join(audio_parts)


def generate_audio(script, output_file, voice_name=DEFAULT_VOICE):
    """Generate a WAV file from narration text and return its path."""

    output_file = Path(output_file)
    model_path = VOICE_DIR / f"{voice_name}.onnx"

    if not model_path.exists():
        raise FileNotFoundError(
            f"Voice model not found: {model_path}\n"
            "Download it with: "
            f"python -m piper_tts.download_voices --download-dir voices {voice_name}"
        )

    output_file.parent.mkdir(parents=True, exist_ok=True)
    voice = PiperVoice.load(str(model_path))
    params, audio = process_script(voice, script)

    with wave.open(str(output_file), "wb") as output:
        output.setnchannels(params.nchannels)
        output.setsampwidth(params.sampwidth)
        output.setframerate(params.framerate)
        output.writeframes(audio)

    return output_file


def main():
    parser = argparse.ArgumentParser(
        description="Local Piper TTS narration generator"
    )

    parser.add_argument(
        "-i",
        "--input",
        required=True,
        help="Input narration text file",
    )

    parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="Output WAV filename",
    )

    parser.add_argument(
        "--voice",
        default=DEFAULT_VOICE,
        help=f"Piper voice model (default: {DEFAULT_VOICE})",
    )

    args = parser.parse_args()

    input_file = Path(args.input)
    output_file = Path(args.output)
    model_path = VOICE_DIR / f"{args.voice}.onnx"

    if not input_file.exists():
        raise FileNotFoundError(
            f"Input file not found: {input_file}"
        )

    if not model_path.exists():
        raise FileNotFoundError(
            f"Voice model not found: {model_path}\n"
            "Download with: "
            f"python -m piper_tts.download_voices --download-dir voices {args.voice}"
        )

    output_file.parent.mkdir(parents=True, exist_ok=True)

    print("=" * 55)
    print("LOCAL PIPER TTS NARRATION")
    print("=" * 55)
    print(f"Voice:  {args.voice}")
    print(f"Input:  {input_file}")
    print(f"Output: {output_file}")

    print("\nLoading voice model...")
    voice = PiperVoice.load(str(model_path))

    script = input_file.read_text(encoding="utf-8")

    params, audio = process_script(voice, script)

    with wave.open(str(output_file), "wb") as output:
        output.setnchannels(params.nchannels)
        output.setsampwidth(params.sampwidth)
        output.setframerate(params.framerate)
        output.writeframes(audio)

    duration = (
        len(audio)
        / (
            params.framerate
            * params.nchannels
            * params.sampwidth
        )
    )

    print("\n" + "=" * 55)
    print("NARRATION COMPLETE")
    print("=" * 55)
    print(f"File:     {output_file}")
    print(f"Duration: {duration:.1f} seconds")
    print(f"Size:     {output_file.stat().st_size / 1024 / 1024:.2f} MB")


if __name__ == "__main__":
    main()
