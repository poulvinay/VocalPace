# Local TTS Narration Rules

**Project:** Local Piper TTS  
**Default Voice:** `en_US-ryan-medium`  
**Audio Format:** WAV  
**Engine:** Piper TTS  
**Purpose:** Generate natural, clear, conversational narration with consistent pacing and pauses.

---

## 1. Basic Writing Rules

Follow these rules when creating a `.txt` narration script:

1. Write plain text using UTF-8 encoding.
2. Keep headings on separate lines.
3. Use square brackets `[]` for headings and feature names.
4. Separate paragraphs using blank lines.
5. Write complete sentences with natural punctuation.
6. Use commas for short pauses and full stops for sentence endings.
7. Use question marks for questions.
8. Avoid unnecessary repeated punctuation such as `,,,`, `,,` or `...`.
9. Do not include Markdown formatting such as `**bold**` or `# Heading` in the narration file.
10. Do not write stage directions such as `[speak slowly]` or `[excited]`; unsupported labels may be spoken as text.

## 2. Supported Script Syntax

| Syntax | Purpose | Behaviour |
|---|---|---|
| Normal text | Opening or paragraph | Standard narration |
| `[Introduction]` | Section heading | Slower heading voice |
| `[Key Features]` | Section heading | Slower heading voice |
| `[Why Rails 8?]` | Section heading | Slower heading voice |
| `[Feature: Solid Queue]` | Feature title | Feature-name pacing |
| `[Solid Queue]` | Feature title shortcut | Feature-name pacing |
| `[Pause: 1.0]` | Manual pause | Adds 1 second of silence |
| Blank line | Paragraph separator | Adds paragraph pause |

Pause values are specified in seconds. For example:

```text
[Pause: 0.5]
```

Adds half a second of silence.

## 3. Heading Rules

Use square brackets around section headings.

Example:

```text
[Introduction]

So, what exactly is Ruby on Rails 8?

[Key Features]

Here are some exciting features of Rails 8.

[Why Rails 8?]

Rails 8 focuses on simplicity and productivity.

[Closing with Call to Action]

Thanks for watching. Happy coding!
```

### Heading behaviour

- Headings are not spoken with the square brackets.
- Headings use a slower speaking profile.
- A pause follows each heading.
- Section headings change the narration profile for the following paragraphs.
- The closing heading activates the closing narration profile.

## 4. Feature Rules

Use the recommended feature syntax:

```text
[Feature: Solid Queue]

Run background jobs directly using your database.

[Feature: Solid Cache]

Store cached data without needing Redis.

[Feature: Solid Cable]

Handle real-time communication using your database.
```

### Feature behaviour

- Feature names use the feature-name profile.
- Feature descriptions use the feature-description profile.
- A pause separates feature names from descriptions.
- Each feature should be written as a separate block.

Prefer `[Feature: Name]` over ordinary bracketed labels because it makes the intention explicit.

## 5. Paragraph and Sentence Rules

Write paragraphs as natural spoken language.

**Good:**

```text
Ruby on Rails 8 is a powerful web development framework.

It helps developers build full-stack applications faster, with less complexity and fewer external dependencies.
```

**Avoid:**

```text
Ruby on Rails 8,,, is a powerful web development framework,,,
```

### Punctuation guidelines

| Punctuation | Recommended usage |
|---|---|
| `.` | Normal sentence ending |
| `,` | Short natural pause |
| `?` | Questions |
| `!` | Emphasis or enthusiasm |
| `:` | Introduces an explanation |
| `—` | Natural spoken interruption or contrast |

Use punctuation naturally. Do not use multiple commas to force long pauses.

## 6. Manual Pause Rules

Use manual pauses when a moment needs more breathing room.

Example:

```text
Welcome to our latest tutorial.

[Pause: 0.8]

Today, we're exploring Ruby on Rails 8.

[Pause: 1.2]

Let's get started!
```

Suggested pause durations:

| Duration | Usage |
|---|---|
| 0.2–0.3 sec | Short transition |
| 0.4–0.5 sec | Paragraph separation |
| 0.6–0.8 sec | Section transition |
| 1.0–1.5 sec | Dramatic or important pause |
| 2.0 sec | Long deliberate pause |

Manual pauses are actual silence, not spoken instructions.

## 7. Narration Pace Profiles

The current `tts.py` configuration uses the following profiles.

| Content type | Speed | Paragraph pause |
|---|---:|---:|
| Opening | 1.02× | 0.50 sec |
| Heading | 0.92× | 0.75 sec |
| Paragraph | 1.00× | 0.42 sec |
| Feature name | 0.97× | 0.28 sec |
| Feature description | 1.00× | 0.42 sec |
| Closing | 1.04× | 0.48 sec |

### Speed interpretation

- `1.00` = Normal speed.
- Below `1.00` = Slower narration.
- Above `1.00` = Faster narration.

The script converts speed into Piper's `length_scale` automatically.

## 8. Recommended Narration Structure

Use this structure for educational and technical videos:

```text
Opening statement or hook.

Brief introduction.

[Introduction]

Introduce the topic and explain what it means.

[Key Features]

Introduce the main features.

[Feature: Feature Name]

Explain the feature in one or two sentences.

[Feature: Another Feature]

Explain the next feature.

[Why This Matters]

Explain the benefits and practical importance.

[Closing with Call to Action]

Summarize the topic.

End with a follow, subscribe, or engagement message.
```

## 9. Voice and Pronunciation Rules

Default voice:

```text
en_US-ryan-medium
```

Guidelines:

- Keep the same voice throughout one recording.
- Write technical terms with their correct spelling.
- Use consistent names for frameworks, tools, and technologies.
- Avoid unnecessary abbreviations.
- Write acronyms in a way that Piper can pronounce correctly.
- Test unfamiliar technical names before generating a long recording.
- Keep sentences concise for better speech rhythm.

If a technical term is consistently mispronounced, use a pronunciation-friendly spelling in the narration text only after checking that it preserves the intended meaning.

## 10. File Naming Convention

Use descriptive names for input and output files.

Examples:

```text
samples/scripts/rails8.txt
outputs/rails8-final.wav

samples/scripts/voice-test.txt
outputs/voice-test-ryan.wav

samples/voice_introductions/ryan.txt
outputs/ryan.wav
```

## 11. Generate Audio

Default Ryan voice:

```bash
python tts.py -i samples/scripts/rails8.txt -o outputs/rails8-final.wav
```

Select another downloaded voice:

```bash
python tts.py -i samples/scripts/rails8.txt -o outputs/rails8-test.wav --voice en_US-lessac-medium
```

Play the generated recording:

```bash
aplay outputs/rails8-final.wav
```

## 12. Final Quality Checklist

Before generating audio, verify:

- [ ] Headings are enclosed in square brackets.
- [ ] Feature names use `[Feature: Name]`.
- [ ] Paragraphs are separated by blank lines.
- [ ] Sentences have natural punctuation.
- [ ] Manual pauses use `[Pause: seconds]`.
- [ ] No unnecessary repeated commas or punctuation.
- [ ] Technical terms are correctly spelled.
- [ ] The closing section is clearly marked.
- [ ] The output filename is descriptive.
- [ ] The generated audio has been listened to and checked.

---

## Core Principle

**Write for the ear, not just for the eyes.**

A good narration script should sound like a person explaining something naturally, not someone reading a document aloud.

Prioritize clarity, natural rhythm, meaningful pauses, consistent pronunciation, and a smooth transition between sections.
