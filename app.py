#!/usr/bin/env python3
"""Tkinter editor and audio generator for Local Piper TTS."""

import shutil
import threading
import subprocess
import sys
import tempfile
import time
import wave
import tkinter as tk
import os
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from tts import DEFAULT_VOICE, generate_audio, parse_script, split_sentences

if sys.platform == "win32":
    import winsound


BASE_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)
OUTPUT_DIR = BASE_DIR / "outputs"
VOICES = (
    "en_US-ryan-high",
    "en_US-lessac-medium",
    "en_US-amy-medium",
    "en_GB-alan-medium",
)


class NarrationApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Local TTS Narration Studio")
        self.geometry("980x760")
        self.minsize(720, 560)

        self.voice_var = tk.StringVar(value=DEFAULT_VOICE)
        self.block_type_var = tk.StringVar(value="Heading")
        self.block_text_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready")
        self.playback_process = None
        self.playback_position = 0.0
        self.playback_started_at = None
        self.playback_duration = 0.0
        self.playback_temp_path = None
        self.progress_var = tk.DoubleVar(value=0.0)
        self._updating_progress = False
        self.generated_script = ""

        self._build_ui()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        header = ttk.Frame(self, padding=(18, 16, 18, 8))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Narration Studio", font=("TkDefaultFont", 20, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            header,
            text="Format a script with headings and feature blocks, then generate a WAV locally.",
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))

        settings = ttk.LabelFrame(self, text="Audio settings", padding=10)
        settings.grid(row=1, column=0, sticky="ew", padx=18, pady=(6, 10))
        settings.columnconfigure(1, weight=1)
        ttk.Label(settings, text="Voice").grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Combobox(settings, textvariable=self.voice_var, values=VOICES, state="readonly", width=25).grid(
            row=0, column=1, sticky="w"
        )
        editor_frame = ttk.LabelFrame(self, text="Narration script", padding=10)
        editor_frame.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 10))
        editor_frame.columnconfigure(0, weight=1)
        editor_frame.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(editor_frame)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(toolbar, text="Add block:").pack(side="left")
        ttk.Combobox(
            toolbar,
            textvariable=self.block_type_var,
            values=("Heading", "Feature", "Paragraph", "Pause"),
            state="readonly",
            width=12,
        ).pack(side="left", padx=(6, 8))
        self.block_entry = ttk.Entry(toolbar, textvariable=self.block_text_var)
        self.block_entry.pack(side="left", fill="x", expand=True)
        self.block_entry.bind("<Return>", lambda _event: self._insert_block())
        ttk.Button(toolbar, text="Insert", command=self._insert_block).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text="Format text", command=self._format_text).pack(side="left", padx=(8, 0))

        text_area = ttk.Frame(editor_frame)
        text_area.grid(row=1, column=0, sticky="nsew")
        text_area.columnconfigure(0, weight=1)
        text_area.rowconfigure(0, weight=1)
        self.editor = tk.Text(text_area, wrap="word", undo=True, font=("TkFixedFont", 11), padx=10, pady=10)
        scroll = ttk.Scrollbar(text_area, orient="vertical", command=self.editor.yview)
        self.editor.configure(yscrollcommand=scroll.set)
        self.editor.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.editor.insert(
            "1.0",
            "Welcome to your narration.\n\n"
            "Choose a block type above to add a heading, feature, paragraph, or pause.\n\n"
            "[Heading: Introduction]\n\n"
            "Write your introduction here.\n\n"
            "[Feature: Feature name]\n\n"
            "Describe the feature here.\n",
        )

        footer = ttk.Frame(self, padding=(18, 0, 18, 14))
        footer.grid(row=3, column=0, sticky="ew")
        footer.columnconfigure(0, weight=1)
        ttk.Label(footer, textvariable=self.status_var).grid(row=0, column=0, sticky="w")
        ttk.Button(footer, text="Save script…", command=self._save_script).grid(row=0, column=1, padx=(8, 8))
        self.generate_button = ttk.Button(footer, text="Generate audio", command=self._generate)
        self.generate_button.grid(row=0, column=2)

    def _insert_block(self):
        kind = self.block_type_var.get()
        value = self.block_text_var.get().strip()
        if kind != "Paragraph" and not value:
            messagebox.showinfo("Add a block", f"Enter text for the {kind.lower()} first.")
            self.block_entry.focus_set()
            return

        if kind == "Heading":
            block = f"[Heading: {value}]\n\n"
        elif kind == "Feature":
            block = f"[Feature: {value}]\n\nFeature description goes here.\n\n"
        elif kind == "Pause":
            try:
                seconds = float(value)
                if seconds < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Invalid pause", "Enter a pause duration in seconds, such as 0.8.")
                return
            block = f"[Pause: {seconds:g}]\n\n"
        else:
            block = f"{value or 'Write your paragraph here.'}\n\n"

        self.editor.insert("insert", block)
        self.editor.focus_set()
        self.block_text_var.set("")
        if kind == "Feature":
            self.editor.mark_set("insert", "insert - 2 lines linestart")

    def _format_text(self):
        raw = self.editor.get("1.0", "end-1c")
        lines = [line.rstrip() for line in raw.replace("\r\n", "\n").split("\n")]
        formatted = []
        blank = False
        for line in lines:
            line = line.strip()
            if line:
                formatted.append(line)
                blank = False
            elif formatted and not blank:
                formatted.append("")
                blank = True
        result = "\n".join(formatted).strip()
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", result)
        self.status_var.set("Text formatted: trimmed whitespace and normalized paragraph spacing.")

    def _script_text(self):
        return self.editor.get("1.0", "end-1c").strip()

    def _save_script(self):
        path = filedialog.asksaveasfilename(
            title="Save narration script",
            initialdir=str(BASE_DIR / "samples" / "scripts"),
            initialfile="narration.txt",
            defaultextension=".txt",
            filetypes=(("Text files", "*.txt"),),
        )
        if path:
            try:
                Path(path).write_text(self._script_text() + "\n", encoding="utf-8")
                self.status_var.set(f"Script saved to {path}")
            except OSError as exc:
                messagebox.showerror("Could not save script", str(exc))

    def _generate(self):
        script = self._script_text()
        if not script:
            messagebox.showinfo("Script is empty", "Add narration text before generating audio.")
            return

        self.generate_button.configure(state="disabled")
        self.status_var.set("Loading voice and generating audio…")
        self.generated_script = script
        threading.Thread(
            target=self._generate_worker,
            args=(script, self.voice_var.get()),
            daemon=True,
        ).start()

    def _generate_worker(self, script, voice):
        try:
            with tempfile.NamedTemporaryFile(
                prefix="local-tts-pending-", suffix=".wav", delete=False
            ) as temp_audio:
                temp_path = Path(temp_audio.name)
            temp_path.unlink()
            result = generate_audio(script, temp_path, voice)
        except Exception as exc:  # Surface model and synthesis errors in the window.
            if "temp_path" in locals():
                temp_path.unlink(missing_ok=True)
            self.after(0, self._generation_failed, str(exc))
        else:
            self.after(0, self._generation_succeeded, str(result))

    def _generation_failed(self, error):
        self.generate_button.configure(state="normal")
        self.status_var.set("Audio generation failed.")
        messagebox.showerror("Audio generation failed", error)

    def _generation_succeeded(self, path):
        self.generate_button.configure(state="normal")
        self.status_var.set("Audio generated. Choose a file name to save it.")
        self._show_audio_popup(path)

    def _show_audio_popup(self, path):
        self.generated_path = Path(path)
        self.generated_output_dir = OUTPUT_DIR
        popup = tk.Toplevel(self)
        popup.title("Audio ready")
        popup.transient(self)
        popup.resizable(False, False)
        popup.grab_set()
        self.audio_popup = popup
        popup.protocol("WM_DELETE_WINDOW", lambda: self._close_audio_popup(popup))
        frame = ttk.Frame(popup, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Your audio is ready", font=("TkDefaultFont", 12, "bold")).pack(anchor="w")
        playback_section = ttk.LabelFrame(frame, text="1. Listen to your audio", padding=10)
        playback_section.pack(fill="x", pady=(10, 8))

        try:
            with wave.open(path, "rb") as wav:
                self.playback_duration = wav.getnframes() / wav.getframerate()
        except (OSError, wave.Error, ZeroDivisionError):
            self.playback_duration = 0.0
        file_size = Path(path).stat().st_size
        ttk.Label(
            playback_section,
            text=f"Length: {self._format_time(self.playback_duration)}    Size: {self._format_size(file_size)}",
        ).pack(anchor="w", pady=(0, 7))
        progress_row = ttk.Frame(playback_section)
        progress_row.pack(fill="x", pady=(0, 8))
        self.progress_var.set(0.0)
        self.progress_scale = ttk.Scale(
            progress_row,
            from_=0.0,
            to=max(self.playback_duration, 0.01),
            variable=self.progress_var,
        )
        self.progress_scale.pack(side="left", fill="x", expand=True)
        self.progress_scale.bind("<ButtonRelease-1>", self._commit_seek)
        self.progress_time_label = ttk.Label(progress_row, text=f"00:00 / {self._format_time(self.playback_duration)}")
        self.progress_time_label.pack(side="left", padx=(8, 0))

        playback_controls = ttk.Frame(playback_section)
        playback_controls.pack(anchor="w")
        play_button = ttk.Button(playback_controls, text="Play audio")
        play_button.pack(side="left")
        stop_button = ttk.Button(playback_controls, text="Stop", state="disabled")
        stop_button.pack(side="left", padx=(8, 0))
        play_button.configure(command=lambda: self._play_audio(path, play_button, stop_button))
        stop_button.configure(command=lambda: self._stop_audio(play_button, stop_button))
        ttk.Button(
            playback_controls,
            text="Export SRT…",
            command=self._export_srt,
        ).pack(side="left", padx=(12, 0))
        self.popup_play_button = play_button
        self.popup_stop_button = stop_button

        save_section = ttk.LabelFrame(frame, text="2. Choose where to save", padding=10)
        save_section.pack(fill="x", pady=(0, 10))
        name_row = ttk.Frame(save_section)
        name_row.pack(fill="x", pady=(0, 8))
        ttk.Label(name_row, text="File name").pack(side="left", padx=(0, 8))
        self.save_name_var = tk.StringVar(value=self._next_narration_name())
        ttk.Entry(name_row, textvariable=self.save_name_var).pack(side="left", fill="x", expand=True)

        folder_row = ttk.Frame(save_section)
        folder_row.pack(fill="x")
        ttk.Label(folder_row, text="Output folder").pack(side="left", padx=(0, 8))
        self.save_dir_var = tk.StringVar(value=str(OUTPUT_DIR))
        ttk.Entry(folder_row, textvariable=self.save_dir_var, state="readonly").pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(folder_row, text="Browse…", command=self._choose_save_dir).pack(side="left", padx=(8, 0))

        ttk.Button(save_section, text="Save WAV", command=self._save_generated_audio).pack(anchor="e", pady=(10, 0))

    @staticmethod
    def _format_time(seconds):
        seconds = max(0, int(seconds))
        if seconds >= 3600:
            return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    @staticmethod
    def _format_size(size):
        if size >= 1024 * 1024:
            return f"{size / (1024 * 1024):.1f} MB"
        return f"{size / 1024:.0f} KB"

    def _set_progress(self, seconds):
        self._updating_progress = True
        self.progress_var.set(seconds)
        self.progress_time_label.configure(
            text=f"{self._format_time(seconds)} / {self._format_time(self.playback_duration)}"
        )
        self._updating_progress = False

    def _commit_seek(self, _event=None):
        if self._updating_progress:
            return
        was_playing = self.playback_process is not None
        position = min(max(0.0, self.progress_var.get()), self.playback_duration)
        if was_playing:
            self._stop_audio(self.popup_play_button, self.popup_stop_button)
        self.playback_position = position
        self._set_progress(position)
        if was_playing and position < self.playback_duration:
            self._play_audio(str(self.generated_path), self.popup_play_button, self.popup_stop_button)

    def _export_srt(self):
        captions = []
        for event_type, content in parse_script(self.generated_script):
            if event_type == "pause":
                continue
            captions.extend(split_sentences(content))
        if not captions:
            messagebox.showinfo("No captions", "Add spoken text to the script before exporting subtitles.")
            return

        path = filedialog.asksaveasfilename(
            parent=self.audio_popup,
            title="Export subtitles",
            initialdir=str(self.generated_output_dir),
            initialfile=f"{self.save_name_var.get().strip() or 'narration'}.srt",
            defaultextension=".srt",
            filetypes=(("SubRip subtitles", "*.srt"),),
        )
        if not path:
            return

        total_chars = sum(max(1, len(caption)) for caption in captions)
        cursor = 0.0
        entries = []
        for index, caption in enumerate(captions, start=1):
            duration = self.playback_duration * len(caption) / total_chars
            end = self.playback_duration if index == len(captions) else cursor + duration
            entries.append(
                f"{index}\n{self._srt_timestamp(cursor)} --> {self._srt_timestamp(end)}\n{caption}\n"
            )
            cursor = end
        try:
            Path(path).write_text("\n".join(entries), encoding="utf-8")
        except OSError as exc:
            messagebox.showerror("Could not export subtitles", str(exc))
            return
        self.status_var.set(f"Subtitles saved to {path}")
        messagebox.showinfo("Subtitles exported", f"Saved SRT file:\n{path}\n\nTiming is estimated from text length.")

    @staticmethod
    def _srt_timestamp(seconds):
        milliseconds = max(0, int(seconds * 1000))
        hours, remainder = divmod(milliseconds, 3_600_000)
        minutes, remainder = divmod(remainder, 60_000)
        whole_seconds, milliseconds = divmod(remainder, 1000)
        return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{milliseconds:03d}"

    def _choose_save_dir(self):
        path = filedialog.askdirectory(
            title="Choose output folder",
            initialdir=self.save_dir_var.get() or str(OUTPUT_DIR),
            mustexist=True,
        )
        if path:
            self.save_dir_var.set(path)
            self.generated_output_dir = Path(path)
            self.save_name_var.set(self._next_narration_name())

    def _close_audio_popup(self, popup):
        self._stop_audio()
        if hasattr(self, "generated_path"):
            self.generated_path.unlink(missing_ok=True)
        popup.destroy()

    def _next_narration_name(self):
        output_dir = getattr(self, "generated_output_dir", OUTPUT_DIR)
        index = 1
        while (output_dir / f"narration-{index}.wav").exists():
            index += 1
        return f"narration-{index}"

    def _save_generated_audio(self):
        name = self.save_name_var.get().strip()
        if name.lower().endswith(".wav"):
            name = name[:-4]
        if not name or Path(name).name != name or name in {".", ".."}:
            messagebox.showerror("Invalid file name", "Enter a simple file name without a folder path.")
            return
        output_dir = Path(self.save_dir_var.get()).expanduser()
        if not output_dir.is_dir():
            messagebox.showerror("Invalid output folder", "Choose an existing output folder.")
            return
        self.generated_output_dir = output_dir
        destination = output_dir / f"{name}.wav"
        if destination.exists():
            replace = messagebox.askyesno(
                "Replace existing file?",
                f"{destination.name} already exists. Replace it?",
            )
            if not replace:
                return
        try:
            self._stop_audio()
            with tempfile.NamedTemporaryFile(
                prefix=".local-tts-save-", suffix=".wav", dir=output_dir, delete=False
            ) as staged_audio:
                staged_path = Path(staged_audio.name)
            shutil.copy2(self.generated_path, staged_path)
            os.replace(staged_path, destination)
            self.generated_path.unlink(missing_ok=True)
        except OSError as exc:
            if "staged_path" in locals():
                staged_path.unlink(missing_ok=True)
            messagebox.showerror("Could not save audio", str(exc))
            return
        self.status_var.set(f"Audio saved to {destination}")
        messagebox.showinfo("Audio saved", f"Saved as {destination}")
        self.audio_popup.destroy()

    def _play_audio(self, path, play_button, stop_button):
        self._stop_audio()
        if self.playback_duration and self.playback_position >= self.playback_duration:
            self.playback_position = 0.0
        try:
            if self.playback_position > 0:
                play_path = self._make_remaining_audio(path, self.playback_position)
                self.playback_temp_path = play_path
            else:
                play_path = path

            if sys.platform == "win32":
                winsound.PlaySound(str(play_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
                self.playback_process = "winsound"
            else:
                player = "afplay" if sys.platform == "darwin" else "aplay"
                executable = shutil.which(player)
                if not executable:
                    self._remove_playback_temp()
                    messagebox.showerror("Player not found", f"Install or add '{player}' to PATH to play audio.")
                    return
                self.playback_process = subprocess.Popen(
                    [executable, str(play_path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
            self.playback_started_at = time.monotonic()
            play_button.configure(state="disabled")
            stop_button.configure(state="normal")
            self._poll_playback(play_button, stop_button)
        except OSError as exc:
            self.playback_process = None
            self._remove_playback_temp()
            messagebox.showerror("Could not play audio", str(exc))

    def _make_remaining_audio(self, path, position):
        temp_file = tempfile.NamedTemporaryFile(prefix="local-tts-resume-", suffix=".wav", delete=False)
        temp_file.close()
        try:
            with wave.open(path, "rb") as source, wave.open(temp_file.name, "wb") as remaining:
                params = source.getparams()
                remaining.setparams(params)
                start_frame = min(int(position * params.framerate), source.getnframes())
                source.setpos(start_frame)
                remaining.writeframes(source.readframes(source.getnframes() - start_frame))
            return Path(temp_file.name)
        except Exception:
            Path(temp_file.name).unlink(missing_ok=True)
            raise

    def _poll_playback(self, play_button, stop_button):
        if self.playback_process is None:
            return
        if self.playback_process == "winsound":
            elapsed = time.monotonic() - self.playback_started_at
            if elapsed < self.playback_duration - self.playback_position:
                self._set_progress(min(self.playback_position + elapsed, self.playback_duration))
                self.after(150, lambda: self._poll_playback(play_button, stop_button))
                return
            self.playback_position = self.playback_duration
            self._set_progress(self.playback_position)
            self._finish_playback(play_button, stop_button)
        elif self.playback_process.poll() is None:
            elapsed = time.monotonic() - self.playback_started_at
            self._set_progress(min(self.playback_position + elapsed, self.playback_duration))
            self.after(150, lambda: self._poll_playback(play_button, stop_button))
        else:
            if self.playback_process.returncode == 0:
                self.playback_position = self.playback_duration
                self._set_progress(self.playback_position)
            else:
                self._update_playback_position()
            self._finish_playback(play_button, stop_button)

    def _update_playback_position(self):
        if self.playback_started_at is not None:
            elapsed = time.monotonic() - self.playback_started_at
            self.playback_position = min(self.playback_position + elapsed, self.playback_duration)
            self._set_progress(self.playback_position)

    def _finish_playback(self, play_button, stop_button):
        self.playback_process = None
        self.playback_started_at = None
        self._remove_playback_temp()
        play_button.configure(state="normal")
        stop_button.configure(state="disabled")

    def _remove_playback_temp(self):
        if self.playback_temp_path is not None:
            self.playback_temp_path.unlink(missing_ok=True)
            self.playback_temp_path = None

    def _stop_audio(self, play_button=None, stop_button=None):
        if self.playback_process is None:
            return
        self._update_playback_position()
        if self.playback_process == "winsound":
            winsound.PlaySound(None, winsound.SND_PURGE)
        elif self.playback_process is not None:
            self.playback_process.terminate()
            try:
                self.playback_process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self.playback_process.kill()
        self._remove_playback_temp()
        self.playback_process = None
        self.playback_started_at = None
        if play_button is not None:
            play_button.configure(state="normal")
        if stop_button is not None:
            stop_button.configure(state="disabled")


if __name__ == "__main__":
    NarrationApp().mainloop()
