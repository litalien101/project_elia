# Voice

**ELIA means Expert-Layered Inference Architecture.**

Voice does not require a single speech-capable LLM. Treat input and output as
two replaceable components:

- **ASR:** automatic speech recognition turns microphone audio into text.
- **TTS:** text-to-speech turns an approved response into spoken audio.

TTS can use an OS voice or a small local synthesis engine without any LLM. ASR
can use a local model on CPU, but accuracy and latency depend on hardware,
language, noise, and model size. Benchmark before promising real-time
conversation. A local LLM is a separate, optional component for understanding
or generating language; it is not a prerequisite for speaking text aloud.

## First interaction

1. Ask for microphone permission and start only after push-to-talk.
2. Show a live or final transcript and let the user correct it.
3. Route the confirmed text through the normal memory and decision path.
4. Read the response aloud only when voice output is enabled.
5. For consequential actions, show the same confirmation UI as typed input.

## Evaluation

Measure word error rate on consented, representative samples; first-token and
full-utterance latency; CPU and peak RAM; performance in target languages;
noise sensitivity; and whether audio leaves the device. Keep audio retention
off by default. Do not use private conversations as benchmark fixtures in this
repository.
