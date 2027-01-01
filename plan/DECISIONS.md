# Decisions, interfaces and decision rules

Every rule here is the specification the frozen tests enforce. `C-###` = claim in research/claims.json; `T-###` / `T-P##` = test;
`S-###` = plan step; `G-###` = human gate; `A-###` = assumption; `PK-##` = prevention rule in research/PRIOR_KNOWLEDGE.md.
Numbers that describe quality or speed are **unmeasured defaults** until a measurement step records them (PK-29).

---

## Architecture and platform

### D-001 Plugin framework
JUCE 9.0.3 (C-012), CMake ≥ 3.22, `project(... LANGUAGES C CXX)`, C++20, brace initialisation (PK-37). Formats: VST3 and
Standalone. Platforms: Windows x64 (MSVC, `windows-2022` runner) and Linux x64 (GCC 13, `ubuntu-24.04`) (A-008). macOS/AU are
out of scope. `COPY_PLUGIN_AFTER_BUILD FALSE`, `JUCE_VST3_CAN_REPLACE_VST2=0`, `JUCE_WEB_BROWSER=0`, `JUCE_USE_CURL=0` (PK-47).
`plugin/PluginProcessor.h` carries `static_assert (JUCE_MAJOR_VERSION == 9)`. The core library (`singvst_core`), the CLI and
the core tests do **not** use JUCE (JUCE modules compile into every target that links them, so sharing them between the core
and the plugin would duplicate symbols): JSON uses nlohmann/json 3.12.0 (MIT, C-049), SHA-256 and the MIDI-file reader (D-031)
are implemented in the core. Only the plugin and its tests link JUCE. Linux build packages are JUCE's documented list
(`docs/Linux Dependencies.md` at 9.0.3; C-050), including `libxi-dev`.

### D-002 Inference runtime
ONNX Runtime 1.31.0 CPU prebuilt packages from GitHub Releases (C-014), SHA-256 checked at configure time:
`onnxruntime-linux-x64-1.31.0.tgz` `cc5c72baf5ae5c8238a6841f0897227be2d02826b9cf98eaf02fdefaeeb03a57`,
`onnxruntime-win-x64-1.31.0.zip` `3958d8a44984160692c1b4ffd0de3cb48f8c39f9d34bb31e433db06e30b82195`.
Only the headers are used at compile time; nothing links `onnxruntime` (D-024). One process-wide `Ort::Env`; every session uses
`ORT_ENABLE_ALL`, inter-op threads 1, intra-op threads `min(4, max(1, hardware_concurrency / 2))`, the session config
entry `session.set_denormal_as_zero` = `1` (R-045), and the CPU memory arena disabled (`DisableCpuMemArena`) so a long
phrase's peak is not retained (R-060).

### D-003 Interfaces and stubs
The public interfaces are the headers `core/include/singvst/*.hpp`, `plugin/PluginProcessor.h` and the Python signatures in
`python/singvst_train/*.py`. Until a step implements them, C++ stubs (`core/src/stubs.cpp`, `plugin/PluginProcessor.cpp`)
throw `singvst::NotImplemented` (a `std::logic_error`, so no test that expects `ValidationError`, `ParseError` or
`Cancelled` can pass against a stub — PK-25) and Python stubs raise `NotImplementedError`. Interfaces freeze with the tests
(Phase 2E). The implementer adds private helpers freely but never changes a frozen signature or documented behaviour.

### D-020 Architecture: guide singer + voice converter
Pitch and lyrics are first sung by a **guide** (DiffSinger acoustic model + vocoder, ONNX; C-006, C-009) and the guide audio is
then **converted** to the target voice by an RVC v2 model trained on the owner's recordings (C-001, C-003). Rejected:
so-vits-svc (AGPL-3.0, archived; C-002); fine-tuning DiffSinger on the owner's data (needs phoneme-labelled singing — a later
option, out of scope); reusing RVCRealtimeVST (Windows-only Python worker; C-024). The guide voicebank is TIGER v102 (C-036)
subject to gate G-005; a different DiffSinger voicebank with the same input conventions can be packed instead (D-008).

---

## Lyrics, pronunciation and alignment

### D-004 Lyric grammar (`parseLyrics`)
Input is UTF-8; positions are 0-based **byte** offsets. Whitespace is space, tab, CR, LF. The scanner repeats:
1. Skip whitespace.
2. `]` here → `ParseError` at its offset.
3. `[` starts a phoneme group that ends at the next `]`. A `[` inside the group → `ParseError` at that inner `[`. No `]`
   before the end → `ParseError` at the opening `[`. The content is split on whitespace and each phone lower-cased (ASCII).
   If the byte after `]` is `-`, it is consumed and the token's `continuesWord` is true. An empty group (`[]`, `[ ]`) yields
   no token. Otherwise one `Phonemes` token.
4. `+` yields one `Extend` token.
5. Otherwise a *word* runs up to the next whitespace, `[`, `]`, `+` or end. It is split on `-`. Each part is cleaned: ASCII
   letters and digits are kept lower-cased, `'` is kept, every byte ≥ 0x80 is kept unchanged, everything else is dropped.
   Empty parts are dropped. Each remaining part is one `Text` token; all but the last have `continuesWord = true`; the last
   has it only if the word ends with `-` (so `Hel- lo` continues across whitespace).
Tests: T-001…T-006.

### D-005 Pronunciation dictionary and syllables
`Dictionary::fromCmuText`: for each line, drop text from the first `#`, trim; skip empty lines and lines starting with `;;;`.
The first field is the word; a word ending in `(<digits>)` is a variant and is skipped. Words are lower-cased (ASCII); the
first entry of a word wins. Phones are normalised: trailing digits removed, lower-cased. `size()` counts distinct words;
`hasPhone(p)` normalises `p` the same way. The plugin and CLI embed CMUdict at commit 74790861 (C-016,
`third_party/cmudict/cmudict.dict`, SHA-256 `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`, BSD-style
licence kept beside it). The plugin and the CLI load `cmudict.dict` from the folder of their own binary, where the build copies it
next to the ONNX Runtime library (D-024); the CLI's `--dict` overrides. Vowels: `aa ae ah ao aw ay eh er ey ih iy ow oy uh uw` (normalised).
`syllabify(phones, n)`: let `V` be the vowel indices. No vowel: `n == 1` → `[phones]`, else `ValidationError`. `n == 0` or
`n > |V|` → `ValidationError`. Otherwise cut between consecutive vowels `V[j-1]`, `V[j]` for `j = 1..n-1` after
`V[j-1] + 1 + floor(c/2)` phones, where `c` is the number of consonants between them (coda gets `floor(c/2)`, onset
`ceil(c/2)`); everything after the cut for `j = n-1` (including further vowels) is the last syllable. Tests: T-007…T-012.

### D-006 Monophony and alignment
`toMonophonic`: (1) discard notes with `endBeat - startBeat <= 1e-9`; (2) stable-sort by `startBeat`; (3) group
consecutive notes whose start is within `1e-9` beats of the group's first start — they are simultaneous — and keep the
highest pitch of each group (ties: the first in input order), unchanged; (4) walk the kept notes in order: if the previous
note ends after this note's start, its end becomes this note's start; (5) discard notes of length `<= 1e-9`.

`align(notes, tokens, dict)` builds **units** from tokens, in order:
- A `Text` group = a `Text` token plus the following `Text` tokens while the previous one has `continuesWord`. Its word is
  the concatenation of the group's texts and `g` is the group size. Unknown word → warning `unknown word '<word>'` and `g`
  units `["ah"]`. Otherwise `k` = vowel count of the pronunciation, `m = 1` if `k == 0` else `min(g, k)`, units =
  `syllabify(pron, m)`; if `g > m`, warning `word '<word>' has <g> syllables marked but <max(k,1)> vowel(s)` and `g - m`
  extension units.
- A `Phonemes` token: phones present in the dictionary (`hasPhone`) or equal to `sp`/`ap` are kept (`sp` → `SP`, `ap` →
  `AP`); others → warning `unknown phonemes <space-separated list>`; one unit of the kept phones, or `["ah"]` if none.
- An `Extend` token: one extension unit.
Each note `j` takes unit `j`; notes beyond the units are *surplus*. A syllable unit assigns its phones. An extension or
surplus note with no earlier assignment gets `["ah"]`, `isExtension = true` (and, for an `Extend` unit, the warning
`melisma '+' with no preceding syllable`); otherwise it gets `[v]`, `isExtension = true`, where `v` is the last vowel of the
previous assignment's phones, or its last phone if it has no vowel. Then warnings `<n> note(s) have no lyric` when there are
surplus notes and `<n> syllable(s) have no note` when units exceed notes. Warnings appear in the order produced. `align`
never throws for content. Tests: T-013…T-018.

---

## Timing, pitch and gain

### D-007 Phoneme layout, pitch curve, frames
Beats → seconds: `sec(b) = (b - first note's startBeat) * 60 / bpm`.
`layoutPhonemes(notes, bpm, c = 0.06)` requires notes sorted, non-overlapping (start ≥ previous end − 1e-9 beats), of positive
length, each with ≥ 1 phone; otherwise `ValidationError`. Segments: each note is a note segment `[s, e)`; a gap of more than
`1e-12` s before a note is a gap segment. For a note segment with phones `ph` and first vowel at `fv`:
- onset = `ph[:fv]`, coda = `ph[fv+1:]` (everything after the first vowel, including later vowels);
- coda: total `min(len(coda)·c, 0.4·dur)`, split equally, at the segment's tail;
- onset: for the first segment, total `min(len·c, 0.4·dur)` at its own head; otherwise total `min(len·c, 0.4·prevdur)`
  appended to the **previous** segment's tail (a gap or a note), after its own coda;
- a segment with no vowel keeps its tail and shares the rest equally among its phones;
- if a note segment's head + tail exceed `0.8·dur`, both are scaled by `0.8·dur / (head + tail)`.
Each segment emits head spans, then the nucleus (`SP` for a gap, the first vowel for a note; or the equal split), then tail
spans; the last span of a segment ends exactly at the segment end. Spans are contiguous from 0 to the last note's end.

`midiToHz(m) = 440 · 2^((m − 69)/12)` (A4 = MIDI 69 = 440 Hz; PK-32, PK-36).
`f0Curve(notes, bpm, fr, total, port, vib, vhz)` has `ceil(total·fr − 1e-9)` frames at times `i/fr`, 0 = unvoiced. Frame
`i` belongs to note `[s, e)` when `s ≤ i/fr < e` (tolerance 1e-12 s). A note is *legato* when its start equals the previous
note's end within 1e-9 beats; then over its first `pw = min(port, e − s)` seconds the pitch moves from the previous note's
frequency along `exp(ln fp + (ln f − ln fp)(1 − cos(π u))/2)`, `u = (t − s)/pw`. Vibrato multiplies by
`2^(vib · sin(2π·vhz·(t − s)) / 1200)` (phase 0 at the note start, also during portamento).

`rvcCoarsePitch(h)`: `m = 1127 ln(1 + h/700)`; if `m > 0`: `m = (m − m50)·254/(m1100 − m50) + 1`; clamp to [1, 255];
round half to even (numpy `rint`; C-021).

`spansToFrameDurations(spans, fr)`: `N` spans, `total = floor(lastEnd·fr + 0.5)`; `N == 0` or `total < N` →
`ValidationError`. Boundaries `B[-1] = 0`, `B[k] = min(max(floor(end_k·fr + 0.5), B[k−1] + 1), total − (N − 1 − k))`,
`B[N−1] = total`; durations `B[k] − B[k−1]` (each ≥ 1, sum exactly `total`).

The oracle `research/spikes/oracle/oracle.py` implements D-004…D-007, D-009, D-012 (noise) and passes the invariant checks in
`properties.py` (lesson L-20261014T203000Z). Tests: T-019…T-026.
`m50 = 1127·ln(1 + 50/700)` and `m1100 = 1127·ln(1 + 1100/700)` (RVC's f0_min/f0_max in mel; C-021).

### D-021 Gain staging
Renders are kept **unclipped** in `RenderedTake::samples` and `unclippedPeak` records their peak (PK-30). The only clipping
is at the output: `softClip(x, c = 0.98)`: non-finite → 0; `|x| ≤ 0.8c` → `x`; else
`sign(x)·(0.8c + 0.2c·tanh((|x| − 0.8c)/(0.2c)))` — odd, monotonic, never exceeds `c` (it equals `c` only where `tanh`
rounds to 1 in floating point). The `gain` parameter
(−36…+12 dB) is applied before the soft clip. The CLI applies the same output stage unless `--raw`. Tests: T-027, T-033.

---

## Voice package

### D-008 Voice package format v1
A directory with `manifest.json` and the files it references (never committed to any repository — A-011, D-026):
```
{ "format": "singvoice", "format_version": 1, "name": "<non-empty>", "consent": "<non-empty>", "guide_licence": "<non-empty>",
  "guide": { "type": "diffsinger", "sample_rate": 44100, "hop_size": 512, "language": "en", "steps": 20, "depth": 0.4,
             "files": { "acoustic": "...", "vocoder": "...", "phonemes": "...", ["speaker": "..."], ["languages": "..."] } },
  "converter": null | { "type": "rvc-v2", "sample_rate": 48000 | 32000, "speaker_id": 0, "files": { "synth": "...", "content": "..." } },
  "sha256": { "<relative path>": "<64 lower-case hex>", ... } }
```
Required keys: `format`, `format_version`, `name`, `consent`, `guide_licence`, `guide.type`, `guide.sample_rate`,
`guide.hop_size`, `guide.steps`, `guide.depth`, `guide.files`, `sha256`, and — when `converter` is an object — `type`,
`sample_rate`, `files`. Defaults: `guide.language` = `en`, `converter.speaker_id` = 0, `converter` absent = null. A missing
required key is a violation. Rules (each violation → `ValidationError` naming the field): valid JSON object; exact `format`/`format_version`; non-empty
strings; `guide.type == "diffsinger"`, `sample_rate == 44100`, `hop_size == 512`, `steps` integer 1…1000, `depth` number in
(0, 1], `language` non-empty (default `en` when absent); required file roles present, no unknown role; `converter` absent,
null, or `type == "rvc-v2"`, `sample_rate` ∈ {48000, 32000} (C-005), `speaker_id` integer ≥ 0 (default 0), roles `synth`
and `content` only; every file path is *safe* — non-empty `/`-separated segments of `[A-Za-z0-9._-]`, no segment `.` or
`..`, no leading `/`, no `\`, no `:` — and the set of `sha256` keys equals the set of referenced paths, each value 64
lower-case hex digits. Unknown top-level keys are ignored. `validatePackage` then checks each referenced file is a regular
file under the directory, at most `maxFileBytes`, with a matching SHA-256 (`sha256Hex`, FIPS 180-4, implemented in the core; D-001). Speaker embedding file:
raw little-endian float32. Phonemes file: `.json` = object phone → integer id; otherwise text, id = 0-based line index
(lines split on `\n`, a trailing `\r` removed, a final empty line ignored) (C-033). `pack_voice` (Python) writes this format;
T-P13 checks the C++ parser accepts what it writes. Tests: T-028…T-031, T-P13, T-P14.

---

## Inference

### D-011 Resampler
`resample(x, from, to)`: identity (same vector) when rates match; output length `round(len·to/from)` (half away from 0).
Kaiser-windowed sinc, β = 8.6, cutoff `fc = 0.95·min(from, to)/2`, half-width 32 zero crossings of the `fc` sinc; `y[m] =
Σ x[n]·h(m·from/to − n)` with `h` normalised to unit DC gain; samples outside the input are 0. Tests (T-040): length rule,
identity, 1 kHz sine 48 k→16 k peak within 1 % in the interior, DC gain within 1e-3 in the interior, a 20 kHz tone at
44.1 k→16 k attenuated below −40 dB.

### D-012 ONNX contracts
**Guide (`GuideEngine`).** Inputs are discovered from the acoustic model at load. Required: `tokens` int64[1,n],
`durations` int64[1,n], `f0` float[1,T]. Supported optional inputs: `gender` float[1,T] (= 0), `velocity` float[1,T]
(= 1), `spk_embed` float[1,T,E] (the speaker file repeated per frame; E must equal the file's value count and a static model
dimension if one is declared, else `ValidationError`; required when the model has this input), `languages` int64[1,n],
`steps` int64, `depth` (float or int64), `speedup` int64. Any other input name (e.g. `energy`, `breathiness`, `voicing`,
`tension`) → `ValidationError` at load. Scalars are fed at the rank the model declares (0 or 1; C-041).
Step/depth inputs (C-034): with `steps`: steps = `guide.steps`, `depth` (float) = `guide.depth`. With `speedup` (legacy):
if the model has `depth`: `d = llround(depth·1000)`, `speedup = max(1, d / steps)`, `d = d / speedup · speedup` (integer
division), feed `depth` int64 = d; without `depth`: `speedup` = the largest divisor of 1000 that is ≤ `1000 / steps`.
Tokens: span phoneme `p` → id of `p`, else of `<language>/<p>`, else `ValidationError("unknown phoneme '<p>'")`; `languages`
= the languages-map id of `guide.language` for tokens found through the prefix, 0 otherwise (C-035).
Rendering (`render(spans, f0)`): `durations = spansToFrameDurations(spans, 44100/512)`; `f0.size()` must equal their sum,
else `ValidationError`. Unvoiced frames (0) take the value of the nearest voiced frame over the whole take (ties → the
earlier frame); no voiced frame at all → `ValidationError`. The take is split into **phrases** at `SP` spans of ≥ 22 frames
(≈ 0.25 s): those frames are output as exact zeros; every other maximal run of spans is a phrase rendered on its own with 8
`SP` frames before and after; a phrase longer than 2584 frames (30 s) is split further, recursively, at its longest
internal `SP` span, else at the span boundary nearest its middle frame whose next span starts with a consonant (`isVowel`,
D-005 — so the seam falls before an onset, not inside a vowel), else at the span boundary nearest its middle; an internal
`SP` span shorter than 22 frames belongs whole to the earlier part; each part is padded like any phrase and the output
length stays exactly `sum(durations)·512`, so memory per model run is bounded (R-060, R-077) (C-038; padded f0 = the phrase's first/last value; per-frame inputs cover the padded length).
Acoustic output `mel` float[1,T+16,128] goes to the vocoder with the padded f0 (inputs `mel`, `f0`; output `waveform`
float[1,(T+16)·512]); 8·512 samples are trimmed from each end. Output length is exactly `sum(durations)·512`. `cancel` is
checked before every model run → `Cancelled`; while a model run is in flight a watcher polls `cancel` every 10 ms and calls
`Ort::RunOptions::SetTerminate()` on that run's `RunOptions`, and the resulting ONNX Runtime error is reported as
`Cancelled` (R-025). The acoustic model draws its own noise (C-040): the guide is not reproducible — the plugin recalls
takes from the take cache (D-038), never by re-rendering. Both engines reject at load, with `ValidationError`, a model
whose initializers use external data (R-027), detected by a bounded protobuf walk of the model bytes: ModelProto field 7
(graph) → GraphProto field 5 (initializer) → TensorProto field 14 (`data_location`) = 1 (EXTERNAL) or any field 13
(`external_data`); malformed bytes → `ValidationError`. S-008 verifies it with a throw-away check (not a committed test: `tests/` is frozen; model runs are counted through a
private debug hook in `core/src/guide_engine.cpp` — environment variable `SINGVST_DEBUG_RUNS=1` prints one stderr line per
model run, a model run being one guide part (the acoustic `Run` call and the vocoder `Run` call of one part of a split
phrase), printed after both as `guide part <i>: frames <n>`) — a program under
`research/spikes/s008-external-data/` linked against `../build-core/core/libsingvst_core.a`, loading a copy of a fixture model saved
by `onnx.save(..., save_as_external_data=True)`.

**Converter (`ConverterEngine`).** `content` model: input `source` float[1,N] at 16 kHz → output `units` float[1,Tc,768]
(RVC v2: hubert final layer, 320-sample hop; C-020). `synth` model: inputs `phone` float[1,T,768], `phone_lengths`
int64[1] (= T), `pitch` int64[1,T], `pitchf` float[1,T], `ds` int64[1] (= `speaker_id`), `rnd` float[1,192,T]; output
`audio` float[1,1,T·hop] with `hop = sample_rate/100` (C-048: 480 at 48 kHz). Conversion of a take: resample the guide to
16 kHz; `T = min(len(f0), floor(N16/160))`; `pitch[t] = rvcCoarsePitch(f0[t])`, `pitchf[t] = f0[t]`; prior noise
`rnd[c][t] = standardNormal(seed, 192·T)[c·T + t]` for the **whole take** (C-003; the exporter scales it by 0.66666 inside
the graph). The take is processed in **chunks**: core frame ranges `[1500k, min(1500(k+1), T))`, each with up to 100 frames of context
on each side (clipped to `[0, T)`): the chunk's 16 kHz slice goes through `content`, each unit is repeated twice (50 → 100 fps), the result is cut or
extended (repeating the last unit) to the chunk's frame count, `synth` runs on the chunk's frames with the matching slices of
`pitch`, `pitchf` and `rnd`, and only the core frames' samples are kept. Output length is `T·hop`. Deterministic for a seed on
one platform. `standardNormal(seed, n)`: SplitMix64 from `seed`; per pair `u1 = ((x1>>11)+1)·2^-53`, `u2 = (x2>>11)·2^-53`,
`z0 = √(−2 ln u1) cos 2πu2`, `z1 = √(−2 ln u1) sin 2πu2`; order z0, z1, …; double precision, stored as float.
Golden values (oracle): seed 0 → −0.452757740, 0.207766039, 2.650605812, −0.490422825, −0.988604125; seed 42 → 0.414719750,
0.652681222, −0.891886214, 1.326833563, 1.729593088. Tests: T-039, T-042…T-047, T-P19.

### D-024 Runtime loading
ONNX Runtime is loaded by **explicit absolute path**, never by search order (C-026, C-042): `dlopen(path, RTLD_NOW |
RTLD_LOCAL)` on Linux, `LoadLibraryExW(path, nullptr, LOAD_WITH_ALTERED_SEARCH_PATH)` on Windows; `OrtGetApiBase` resolved by
name; `GetApi(ORT_API_VERSION)` must be non-null and `GetVersionString()` must equal `1.31.0`; then `Ort::InitApi`. The core
is compiled with `ORT_API_MANUAL_INIT`. Library location: the plugin uses the bundled file (`bundledOrtFileName()`) in the
same folder as its own binary inside the VST3 bundle (`Contents/x86_64-win/` or `Contents/x86_64-linux/`) or the Standalone
executable; the CLI uses `--ort-lib` or the file beside its executable; tests use `SINGVST_TEST_ORT_LIB` (compile-time
absolute path). The build copies the library to those places. Tests: T-041 (both OSes in CI), T-059 (pluginval).

### D-013 Render pipeline and background renderer
`renderTake`: `mono = toMonophonic(notes)`; no notes → `ValidationError`; `align` (warnings appended); `layoutPhonemes(bpm)`;
`durations = spansToFrameDurations(spans, 44100/512)`; `f0g = f0Curve(…, fr = 44100/512, total = sum(durations)/fr,
portamento, vibrato)`; `guide.render`; if `conversionEnabled` and a converter is present: `f0c = f0Curve(…, fr = 100, total =
len(guide)/44100, …)`, `converter.convert(guide, 44100, f0c, seed)`; finally `resample` to `outputSampleRate`.
`startBeat` = first monophonic note's start, `bpm`, `sampleRate`, `unclippedPeak = peakAbs(samples)`, `contentHash =
phraseHash(request.notes, request.tokens, request.params)` (the request as submitted). No clipping.
`Renderer`: one worker thread. `submit` sets the in-flight job's cancel flag and queues the new request (only the newest
queued request is kept). A request whose hash equals the current Ready take's `contentHash` is not rendered (status stays
Ready). On success the take replaces `latest()` and status is Ready; on an exception status is Failed, `lastError()` holds
`what()`, and `latest()` keeps the previous take; a `Cancelled` job is discarded silently. `renderCount()` counts completed,
non-discarded renders. The destructor cancels and joins (never detaches); with the D-012 terminate watcher a real
engine stops within one graph node, and T-051 bounds the fake at 5 s. Engines are owned through `std::shared_ptr`: the
`RenderFn` a job runs holds its own references, so loading another voice or destroying the plugin never frees an engine a
running job uses (R-025). Before `align`, `renderTake` rejects a monophonic take of more than 5000 notes or ending more
than 900 s after its first note at `params.bpm`, with a `ValidationError` naming the limit (D-038, T-070; R-027).
Tests: T-048…T-052, T-070.

---

## Playback and plugin

### D-009 Host time mapping and phrase hash
Take sample for host PPQ `q`: stale when `|hostBpm − take.bpm| > tol` → none; else `k = floor((q − startBeat)·60/bpm·sr + 0.5)`,
valid when `0 ≤ k < size`, where `bpm` = `take.bpm` (the take's own tempo, set when it was rendered) and `sr` =
`take.sampleRate`; `hostBpm` only decides staleness (T-032). `phraseHash`: FNV-1a 64 (offset 14695981039346656037, prime 1099511628211) over the UTF-8 string
made of, per note, `n:<start %.9f>:<end %.9f>:<midi>;`, per token `t:<kind 0|1|2>:<text>:<phonemes joined by ' '>:<0|1>;`,
then `p:<voiceId>:<bpm %.9f>:<outputSampleRate>:<0|1 conversion>:<portamento %.9f>:<vibrato %.9f>:<seed>;`
(`%.9f` = C `printf`, '.' decimal point regardless of locale). Golden: one note (0, 1, 60), token `la`, params
(`v1`, 120, 48000, true, 0.06, 0, 0) → `14710552853263154277`. Tests: T-032, T-034.

### D-022 Audio thread
`processBlock` never locks, allocates, frees or waits (PK-38). The current take is handed over through `TakeSlot`
(single writer = message thread — the D-010 resample worker hands its take to the message thread with
`juce::MessageManager::callAsync`, which publishes it; single reader = audio thread): `publish` stores the new take as current and retires the old
one; `acquire` marks the current take in use and returns it; `release` clears the mark; `collect` (writer side, timer) frees
retired takes not in use. **Protocol** (R-024; all atomics `seq_cst`; `BUSY` = the address of a private static sentinel):
`acquire`: `inUse.store(BUSY)`; `p = current.load()`; `inUse.store(p)`; return `p`. `release`: `inUse.store(nullptr)`.
`publish` (writer mutex): `old = current.exchange(new)`; a non-null `old` goes to `retired`. `collect` (writer mutex): `u =
inUse.load()`; `u == BUSY` → free nothing; else free every retired take `!= u`. S-005 implements exactly this sequence.
`renderBlock` (header) produces the mono signal; the plugin renders into channel 0 and copies it to the other channels (no
scratch buffer). Incoming MIDI is ignored except while capturing (D-010). **Plugin threading** (R-026): the capture buffer
is a single-producer/single-consumer FIFO (`juce::AbstractFifo` over 4096 preallocated events) allocated once in the
constructor. The capture state is one `std::atomic<int>` holding the three public values `Idle`, `Armed`, `Capturing` and
three internal ones — `Stopping` (reported as `Capturing`), `Cancelling` and `CancelAck` (both reported as `Idle`):
every transition is a compare-and-swap on both threads (R-078): the message thread moves `Idle`→`Armed`,
`Armed`→`Idle` and `Capturing`→`Cancelling` (disarm during a capture);
`processBlock` moves `Armed`→`Capturing` and `Capturing`→`Stopping` and writes FIFO events only while `Capturing`; a
failed CAS means the other thread won and the loser does nothing — except `arm(true)` in `Cancelling`/`CancelAck`, which sets a
pending-arm flag the timer applies after storing `Idle` (R-105); the timer, after draining the FIFO in `Stopping`,
finishes the capture (stored notes replaced; the warning `stored notes replaced; the previous take stays in the take cache`
is held by the message thread from capture finish until the next capture finish or import, and while held it is appended
after the render or import warnings in every `lastWarnings()` result, whatever renders or cache hits follow (D-010), R-093,
R-106),
or, once `processBlock` has acknowledged a cancel by moving `Cancelling`→`CancelAck` at the start of its next block (it
writes no event in either state; the timer also proceeds when no block has arrived for 2 s), discards the drained events
(stored notes kept), then resets the FIFO indices and stores `Idle` — the indices are never reset while the audio
thread may write (R-064). Host bpm, sample rate and transport state reach the message thread
through `std::atomic` values written by `processBlock`; every other piece of state (lyrics, stored notes, voice, engines,
render parameters) is guarded by one message-side mutex that `processBlock` never takes, and `get/setStateInformation`
take it too. `processBlock` runs under `juce::ScopedNoDenormals` (R-045). Tests: T-033, T-037, T-038, T-055.

### D-010 Plugin behaviour and parameters
Parameters are exactly `kParams` (`params.hpp`), in that order, JUCE `ParameterID{id, 1}` (PK-40); `docs/PARAMETERS.md` is
generated from the same table (S-018). Lyrics come from the editor's text box or from **MIDI-file import**, because hosts
cannot pass lyric text to a JUCE VST3 (C-011): import uses `importMidi` (D-031) and replaces the stored notes,
lyrics and bpm; a malformed or SMPTE file → `false` + `lastError`, nothing replaced. Capture: `Idle → Armed` (arm button) → `Capturing` (first block with transport playing
while armed; event positions = block PPQ + sample offset · bpm / (60 · sample rate)) → on the first stopped block:
`CaptureRecorder::finish` at the end of the last playing block (its PPQ + block length in beats),
stored notes replaced, bpm taken from the host, render submitted, back to `Idle`; disarm returns to `Idle` and keeps stored
notes. Renders are submitted (message thread, 4 Hz timer) after: capture end, import, voice load, lyric edits (500 ms after
the last keystroke), changes of `convert`/`portamento`/`vibrato`/`seed`, a host tempo differing from the take's by > 0.1
bpm. A host sample rate differing from the take's never re-renders (R-059, R-072): `RenderParams::outputSampleRate` is
always 48000 (the state default), so the request and its cache key never depend on the host rate; the plugin owns a
second worker (one `std::thread`, newest request wins) that, whenever the original take (the Renderer's `latest()` or a
cache hit) or the host rate changes, computes `resampleTake(original, hostRate)` (D-038, T-071) — always from the
original, never from a resampled copy — or takes the original itself when the rates match (before the first
`prepareToPlay` the host rate is unknown, stored as 0, and counts as matching, so `resampleTake` is never called with a rate
≤ 0), and hands it to the message
thread (`juce::MessageManager::callAsync`), which publishes it only if the job's generation number is still the newest; `renderStatus()` is `Rendering` while the Renderer
is busy or the newest worker generation is not yet published, and `Ready` only after that publish (R-100); the timer posts
the worker job as soon as it sees `latest()` change; the posted closure publishes only if a shared `alive` flag
(`std::shared_ptr<std::atomic<bool>>` captured by the closure, cleared first in the destructor) is still set, as well as
the generation condition above (R-091); the processor's destructor sets the worker's stop flag and joins it before `TakeSlot` is destroyed. `gain` never triggers a render. Blocking conditions are checked in this order and only the first that holds is reported:
no voice, lyrics that fail to parse, no stored notes. No voice loaded → no render and
`lastError()` = `Load a voice`. Lyrics that fail `parseLyrics` → no render, `lastError()` = `Lyrics: <ParseError message>`.
No stored notes → no render and no error (status stays as it was). The renderer's function is
`cachedRender(fn, <user application data>/sing-vst/takes)` (`juce::File::userApplicationDataDirectory`; D-038), so a
restored project, a voice reload or an undo plays the stored take bit-for-bit instead of a new performance (R-017); the
cache is never pruned automatically (README says where it is). The status line shows the loaded voice's manifest name
and the first 8 hex digits of its `voice_sha256` (R-015); `createEditor()` passes the editor (PluginEditor.h is not frozen)
a `std::function<EditorStatus()>` that reads these values from the processor's `Impl` under the message mutex — the
editor's only channel for them besides the frozen accessors. On restore the plugin first looks the restored request up
in the take cache (`phraseHash` of the stored notes, `parseLyrics` of the stored lyrics and the stored params, whose
`voiceId` is the voice's SHA) and publishes a hit even when the voice folder cannot be found (status "voice not found —
playing the stored take", which is also `lastError()`); a miss on a restored project with notes adds the warning `approved take not found in the take
cache; a new performance was rendered` (R-059). The status line also shows the cache's total size (R-058). `lastWarnings()` = the warnings of the most recent import or completed render, whichever was
last (a later one replaces them, never appends), followed by D-022's capture warning while it is held. Capture never allocates on the audio thread (D-022, whose **Plugin threading** rule wins: the 4096-event FIFO is
allocated once in the constructor; D-022 governs the capture state and FIFO reset); the
audio thread appends `(ppq, note, on/off)` without allocating (events beyond 4096 are dropped and counted); the message-thread
timer feeds them to `CaptureRecorder`, and after the stop it stores the notes (a dropped-event count > 0 adds the warning
`capture buffer full: <n> events dropped`). The plugin finds `cmudict.dict` and the ONNX Runtime library beside its own
binary (`juce::File::currentExecutableFile`, which is the plug-in module itself when hosted; D-024). State = `PluginState` JSON (UTF-8) carrying lyrics, voice path, stored notes, render params and
gain; restore applies the parameters, loads the voice if the path exists (else `lastError`, notes and lyrics kept) and
submits a render; malformed state → defaults kept and `lastError` set. Tests: T-035, T-036, T-053…T-058.

### D-027 Editor
One resizable window: lyrics text editor (multi-line), buttons *Load voice…*, *Import MIDI…*, *Arm capture* (toggle),
a status line (render status, last error) and a warnings list, and the five parameters as sliders/toggle (generated from
`kParams`). File dialogs use `juce::FileChooser::launchAsync`; the editor runs no modal loop (R-048). Behaviour that cannot be exercised headless (layout, focus, file dialogs, keystroke debounce feel) is
**implemented, unverified** and listed in the G-001 checklist (PK-39).

### D-031 Standard MIDI File import (`importMidi`)
The bytes are untrusted (PK-42): every read is bounds-checked and any violation → `ValidationError` naming it. Limits
(R-027, T-069): more than 5000 notes, or a note ending more than 900 s after time 0 at the file's `bpm`, → `ValidationError`
naming the limit. Running status persists across meta (`FF`) and sysex (`F0`/`F7`) events, as common readers do (R-046).
Header `MThd`, length ≥ 6, format 0 or 1 (2 → error), track count, division: bit 15 set (SMPTE) → error; PPQ must be > 0.
Chunks follow; `MTrk` chunks are parsed, other chunk types are skipped by their length; a length past the end → error.
Events: delta time as a variable-length quantity of at most 4 bytes; running status for channel messages (a data byte with
no running status → error); `8x` note-off, `9x` note-on (velocity 0 = note-off), `Ax`/`Bx`/`Ex` two data bytes, `Cx`/`Dx`
one; `F0`/`F7` sysex skipped by length; `FF` meta: type, length, data — `05` lyric, `51` tempo (3 bytes, µs per quarter;
other lengths → error), `2F` end of track; other metas ignored. Notes: keyed by (channel, key); a note-on while the key is
held closes the held note at that tick and starts a new one; a note-off with nothing held is ignored; notes still held at
the end of their track close at the track's last tick; zero-length notes are dropped; beats = ticks / PPQ; sorted by
(start, pitch). Lyrics: all lyric events of all tracks ordered by (tick, track, order in track), each trimmed of ASCII
whitespace, empty ones skipped, joined with one space (so `hel-`, `lo` → `hel- lo`, D-004). Tempo: the event with the lowest
tick (then lowest track) sets `bpm = 60e6 / µs`; none → 120; any tempo event at a later tick with a different value adds the
warning `tempo changes after beat <b> are ignored` (b = its beat, `%g`). Tests: T-064…T-066.

### D-014 CLI `singvst-render`
`singvst-render --voice DIR --midi FILE --out FILE.wav [--lyrics TEXT | --lyrics-file FILE] [--dict FILE] [--seed N]
[--no-convert] [--bpm X] [--rate HZ] [--gain-db X] [--raw] [--ort-lib PATH]` and `singvst-render --check-voice DIR`.
Notes, lyrics and tempo come from the MIDI file as in D-010 unless overridden. Output: mono 32-bit float WAV at `--rate`
(default 48000), soft-clipped (D-021) unless `--raw`, plus `<out>.provenance.json` with `git_commit` (compile-time),
`voice_sha256` (of manifest.json), `params`, `seeds` (`{"converter": <seed>}`), `utc_timestamp`, `hardware`, `threads`, `ort_version`, `warnings`,
`unclipped_peak`, `render_seconds`, `audio_seconds`. `git_commit` is written into a generated header by a build-time custom
command that runs on every build, so an incremental rebuild never stamps an old commit (R-047). Shapes: `params` = the effective options after defaults, `{"bpm",
"rate", "gain_db", "raw", "convert", "dict", "lyrics_source": "midi"|"text"|"file"}`; `hardware` = `{"os": <uname
sysname + release, or the Windows version>, "cpu": <CPU model string, or "unknown">, "logical_cores":
std::thread::hardware_concurrency()}`; `threads` = the ONNX Runtime intra-op thread count used (integer);
`render_seconds` = wall-clock seconds of the `renderTake` call only (model, dictionary and runtime loading excluded);
`audio_seconds` = output samples / `--rate`. `--seed` defaults to 0. `--check-voice` prints `ok <name>` (exit 0). Exit codes: 0 success; 2
usage, missing file or invalid voice (stderr names the cause, containing the word `voice` for voice errors); 3 render
failure. Mechanical rule: the CLI itself calls, in order, argument parsing, `parseManifest` + `validatePackage`, engine loading,
`importMidi`, `parseLyrics`, dictionary loading and `toMonophonic` (empty result → "no notes"); any exception from these
exits 2. It then calls `renderTake`; **any** exception from `renderTake` (including `ValidationError`, e.g. an unknown
phoneme, and ONNX Runtime errors) exits 3.
`--check-voice` runs `parseManifest`, `validatePackage`, `GuideEngine::load` and, when present, `ConverterEngine::load`.
`RenderParams::voiceId` is the voice's `voice_sha256` (SHA-256 of its manifest.json) in the CLI and the plugin, so loading a
different voice always changes the phrase hash. Tests: T-P13, T-P18.

---

## Training, evaluation and Python toolkit

### D-015 Python toolkit
Package `python/singvst_train` (Python 3.12): `prepare`, `pipeline`, `provenance`, `metrics`, `pack`, `security`,
`rvc_files`, `export_rvc`, `evaluate`, `cli`. Signatures are frozen in the stubs. The result files — `dataset.json`
(`prepare`) and `report.json` (`evaluate`) — get a provenance sidecar (renders get the D-014 one; intermediate files —
`split.json`, ONNX exports, the voice package, `verdict.json` (derived from `report.json`), `budget.json` — get none)
`<file>.provenance.json` with `git_commit`, `lockfile_sha256`, `seeds`, `params`, `utc_timestamp` (ISO-8601 `Z`),
`hardware` (platform, CPU, GPU name or `none`), `threads` (protocol 2B.2). pyworld is loaded through its compiled extension
(`metrics.load_pyworld`) because `import pyworld` fails with setuptools 84 (C-046). The frozen interface record
`tests/python/interfaces.json` (signatures, docstring hashes, constants; `tools/gen/interfaces.py`) is checked by T-P27.
Tests: T-P01…T-P15, T-P24…T-P27.

### D-016 Training on a free hosted GPU
Training runs where the owner has a free GPU (A-009): **Google Colab** free tier (primary) or **Kaggle** (fallback), driven by
`notebooks/train_voice_colab.ipynb` / `notebooks/train_voice_kaggle.ipynb`, which the owner runs at gate G-004 (the
implementer cannot reach these hosts; C-044). Rules (C-017, C-018, C-019): the first code cell runs `nvidia-smi`; a consent
cell requires `CONSENT_CONFIRMED = True` plus a one-line attestation (A-011); every training action is a notebook cell that
calls `python -m singvst_train.cli <command>` — no web UI, no tunnels, no `--share`; data moves to and from Drive (or Kaggle
datasets) as single `tar` archives, except the RVC experiment and weights, which D-035 keeps on Drive through symlinks (R-033). Stages are resumable (`pipeline.run_stages`, markers on Drive) and RVC resumes from the
newest checkpoint in `logs/<exp>` (C-047), which is kept on Drive (Colab) or in the output dataset (Kaggle); checkpoints every
10 epochs with `-l 1 -sw 1` (C-022). The notebooks pin RVC 81eed5e, install its CUDA requirements from the official indexes
(D-019), download the RVC assets from Hugging Face (C-032), and run: prepare → RVC preprocess/f0/features/train (48 kHz, v2,
f0, rmvpe; C-022, C-029, C-030) → export (D-012) → build `singvst-render` (core only) → evaluate (D-017) → pack (D-008) →
archive to Drive. Budget: ≤ 20 GPU-hours per voice (A-015), each session ≤ 10 h of work.

### D-017 Evaluation (unknown outcomes)
Procedure (frozen as `eval/PROCEDURE.md` and implemented in `evaluate.py`; values recorded at G-001, never typed — PK-05):
the five original **evaluation phrases** in `eval/phrases/` (MIDI with lyric meta events; written for this project, no
third-party lyrics) are transposed by one whole-semitone shift so their pooled median pitch is nearest the median F0 of the
**held-out** recordings (eval/PROCEDURE.md wins over any other wording),
then rendered with `singvst-render` (seed 0) with and without conversion, `evaluate.REPEATS` = 5 times each because the
guide's noise is unseeded (C-040); every metric is the mean over the repeats and `spread.json` holds the per-repeat values
(R-018). At G-001 a threshold that lies within a metric's [min, max] spread is reported as **indeterminate** for that
metric (`spread.json`'s "numeric report keys" are exactly the seven metrics `speaker_similarity`, `guide_similarity`,
`f0_rms_cents`, `octave_fraction`, `wer`, `guide_wer`, `realtime_factor`; inclusive bounds; for `similarity_gain` the per-repeat values are `speaker_similarity[i] − guide_similarity[i]`). `ceiling.json` (held-out against training-file embeddings) is shown beside the similarity as its same-singer
ceiling (R-032); similarity is a proxy that only the G-001 listening record confirms.
- **Speaker similarity**: cosine between the Resemblyzer 0.1.4 embedding (C-028) of each converted render and the mean
  embedding of the held-out source recordings (10 % by file, `split_heldout`, never trained on); the guide-only render gives
  the **baseline** (PK-35); gain = converted − baseline.
- **F0 accuracy**: pyworld harvest + stonemask (f0 50–1100 Hz, 10 ms) on each converted render; per note, frames more than
  50 ms from both note edges (PK-33); RMS of cents error against `midiToHz` (A4 = 440 Hz); frames with |error| > 600 cents are
  counted as tracker octave errors, reported, and excluded (PK-31).
- **Intelligibility**: Whisper `small.en` (openai-whisper 20250625) transcript of each converted render; WER against the
  phrase lyrics after `normalise_text`.
- **Speed**: real-time factor of `singvst-render` on the notebook's CPU (render seconds / audio seconds), and on the owner's
  computer at G-001.
`eval/thresholds.json` holds the **unmeasured defaults** (similarity ≥ 0.75, gain ≥ 0.15, F0 ≤ 25 cents RMS, WER ≤ 0.25,
RTF ≤ 1.0) with `"status": "unmeasured-default"`; `judge` reports verdicts against them, and G-001 decides which values bind
(PK-29). The metrics themselves are validated on known-answer signals (T-P09…T-P11; PK-31).

### D-019 Python environments
1. Toolkit (CI, sandbox): `python/requirements-lock.txt` (complete `pip freeze --all`, includes pip/setuptools/wheel;
   pip-audit clean; reproduced exactly in a clean venv on 2026-10-14). 2. RVC training (notebooks): RVC's own
   `requirments_cu128_py312.txt` with the mirror indexes replaced by pypi.org / download.pytorch.org (C-023), plus the toolkit
   installed `--no-deps` and `onnx==1.23.2` and `onnxruntime==1.31.0` for export (same pins as the lock; the cu128 export is
   checked in the notebook by running T-P19 before training — D-035), `resemblyzer==0.1.4`, `openai-whisper==20250625` for evaluation.
3. CI export-parity job: RVC's `requirments_cpu_py312.txt` (torch 2.4.1+cpu) the same way.

### D-025 De-reverb
Optional and **off by default**. The candidate (audio-separator 0.47.0 with the MelBand-Roformer de-reverb model; C-043) has no
stated model licence, so the owner decides at G-004 whether to use it; otherwise the owner supplies dry recordings (or the
dryest subset). `prepare --dereverb` is the only switch. audio-separator 0.47.0 requires numpy ≥ 2 and RVC's requirement
file numpy < 2, so the two cannot share a venv (C-066): the notebook installs it in its own venv (D-035 §Notebook
environment) and `prepare.dereverb(in_dir, out_dir)` runs one subprocess `[os.environ["SINGVST_SEPARATOR_PYTHON"], "-c",
<script>]` (variable unset → `RuntimeError`) whose script, for each sorted `*.wav` `f` of `in_dir`, does exactly
`from audio_separator.separator import Separator` (once), `s = Separator(output_dir=str(out_dir),
output_single_stem="noreverb")` and `s.load_model(model_filename="dereverb_mel_band_roformer_anvuew_sdr_19.1729.ckpt")`
(once), then `s.separate(str(f), custom_output_names={"noreverb": f.stem})`, which writes `out_dir/<f.stem>.wav` (stem
names match case-insensitively; C-066); afterwards every expected file must exist, else `RuntimeError` naming the missing
ones; it returns the sorted output paths. The stem name comes from the model's YAML, downloaded at `load_model`, so it is
listed in `docs/UNVERIFIED.md` (S-016).

---

## Process

### D-018 Continuous integration
GitHub Actions workflow `.github/workflows/ci.yml`, triggered on push and pull request (no `workflow_dispatch` on the critical
path; PK-15). Jobs: `repo` (freeze manifest, workflow lint, ignore rules, claim references, secret scan, lock audit),
`cpp` (matrix `ubuntu-24.04`, `windows-2022`: on Linux `sudo locale-gen de_DE.UTF-8` for T-034 (C-056) and plugin tests
under `xvfb-run -a`; build, ctest, pluginval 1.0.4 strictness 5 with `--skip-gui-tests`
on Linux under xvfb; C-015), `sanitizers` (Linux, ASan+UBSan for all C++ tests; TSan for T-038, T-050, T-051), `python`
(toolkit tests with the Linux CLI artifact), `python-torch` (export parity T-P19). Action major tags per C-045. Results are
read through the GitHub REST API (jobs, steps, check-run annotations), because the Actions results host is unreachable from the
sandbox (C-044, PK-14); failing steps emit `::error::` annotations with the failing test names.

### D-023 Red-verification exemptions
Tests that check repository or environment properties, not stub behaviour, are exempt from "must fail against stubs":
T-059 (pluginval: the silent stub plugin is a valid VST3), T-060 (freeze manifest), T-061 (workflow lint), T-062 (ignore
rules), T-P21 (lock reproducible and audit clean), T-P22 (cited IDs exist), T-P23 (README citations; red until S-018 writes the README section),
T-P27 (interface record). Record: research/spikes/red-verification/. Every other test must fail cleanly (PK-25).

### D-026 Licences
sing-vst code: Apache-2.0. JUCE 9.0.3: AGPLv3 or commercial (C-012) — any distributed plugin binary is under AGPLv3 unless the
owner holds a JUCE licence; no binaries are released by this plan (G-002). ONNX Runtime: MIT (shipped beside the binary with
its licence). CMUdict: BSD-style (licence file beside the dictionary). RVC: MIT (C-001); its pretrained base models are trained
on VCTK (C-031). TIGER guide voicebank: CC BY-NC-ND 4.0 + Commons Clause / MIT-style non-commercial (C-037) — personal,
non-commercial use only, **never committed, bundled or redistributed**; voice packages that contain it stay on the owner's
machine or private Drive (G-005). openvpi vocoders (fallback only): CC BY-NC-SA 4.0 (C-007). `THIRD_PARTY_NOTICES.md` lists
all of these (S-018).

### D-029 Git and checkpoint rules
The implementer works on `impl-<run_id>` (from the generation branch). Every command that writes into the repository ends
with `bash tools/save.sh "<msg>" <paths>` (commit + push in the same call; lesson L-20261014T195500Z); one commit per plan
step at minimum, rewriting `.checkpoints/state.json` with `tools/checkpoint.py`, appending `EXECUTION_LOG.md`; the last call
of every turn is `bash tools/turn_end_check.sh` (PK-01, PK-03). At the end a pull request impl → `main` is opened (S-019);
merging it is the owner's decision.

### D-030 Claims about behaviour
Every sentence in README.md or docs/ that states behaviour cites a test ID — except `docs/UNVERIFIED.md`, whose bullets are
explicitly labelled implemented-but-unverified behaviour (PK-04, PK-39); statements about how the voice *sounds* appear only
with a G-001 listening record (PK-04, PK-46). T-P23 checks the citations exist.

### D-032 Figures (2C)
The `computational` profile applies 2C only to deliverable figures. This plan has none: results are `report.json`, its
provenance sidecar and audio renders reviewed at G-001. No `figures/SPEC.md` is produced; if the owner later asks for plots
of the evaluation, that is a new planning amendment.

### D-033 Implementation conventions
Code compiles with GCC ≥ 11 and MSVC 2022 (no `<format>`, `<print>`, `std::expected` or `std::atomic<std::shared_ptr>`;
the notebook builds the CLI with the hosted image's compiler, R-023); S-010 checks it with a `g++-11` build of
`singvst-render`. Private helpers and private headers live in `core/src/` (never `core/include/singvst/`, whose files are all frozen;
T-060). Each core step adds `core/src/<module>.cpp` for its header and **deletes the matching definitions from
`core/src/stubs.cpp`** in the same commit (`core/CMakeLists.txt` globs `src/*.cpp`, so a duplicate definition is a link
error, not a silent override). The plugin step replaces `plugin/PluginProcessor.cpp` and adds `plugin/PluginEditor.*`; the
CLI step replaces `cli/main.cpp`; Python steps replace the bodies in `python/singvst_train/*.py` without touching any
signature or docstring (T-P27). Helpers in those modules are named with a leading underscore, no new upper-case module constants
are added, and heavy optional packages (torch, onnx, onnxruntime in export code, audio_separator, resemblyzer, whisper) are
imported inside the functions that use them, so the toolkit imports in the lock venv (T-P25, T-P27). Private helpers may be
added freely in new modules named with a leading underscore. `standardNormal` (declared in engine.hpp) lives in
`core/src/random.cpp` (S-007).

### D-034 Protocol version
The run started under planning protocol v3.2 and adopts **v3.3** (qualitycoding/skills `9636a79`, read 2026-10-15) from
Phase 3 onward: checkpoints carry `sequence`, `active_step_id`, `execution_context` and `active_variables`, are written
atomically (`state.tmp.json` → `state.json`) with a snapshot in `.checkpoints/snapshots/`, on every save and before every
high-latency action (subagent, long build, web research, gate wait) — `tools/checkpoint.py`, called by `tools/save.sh`.
The implementer resumes with the zero-context procedure of v3.3 1.2.3 (HANDOFF.md §Resume).

### D-035 Toolkit CLI and training notebook
**Exit codes and errors:** as `cli.main` (0 success, 2 usage or input error, 3 run failure; `singvst-train: <command>: <message>`
on stderr). Paths are absolute or relative to the working directory.
| Command | Options | Effect |
|---|---|---|
| `split` | `--files-dir D --seed N [--fraction 0.1] --out F` | as the `build_parser` docstring |
| `prepare` | `--in D --out D [--sr 48000] [--threshold-db -40] [--min-sec 2] [--max-sec 15] [--dereverb] [--lockfile F]` | for each `*.wav` in `--in` (sorted): read with soundfile, average channels, resample to `--sr` (`scipy.signal.resample_poly`), `slice_on_silence`, `normalise` each slice, write `OUT/segments/<stem>_<k:03d>.wav` (PCM_16; `k` 0-based, in the order `slice_on_silence` returns the slices), then `build_dataset_manifest(OUT, segments, params)` with segment `file` = `segments/<stem>_<k:03d>.wav`, `source` = the input file name, `start`/`end` = sample indices of the resampled signal, `params` = the CLI options as a dict, and a provenance sidecar for `OUT/dataset.json` (`params` the same dict, `seeds` `{}`, `lockfile` = `--lockfile`, default the repository's `python/requirements-lock.txt`); `--dereverb` first runs `prepare.dereverb(IN, OUT/dry)` and uses `OUT/dry`; no input audio → exit 2 |
| `rvc-files` | `--exp-dir D --rvc-root D [--sr-tag 48k] [--speaker-id 0] [--seed 0]` | `write_filelist` + `copy_config`; prints both paths |
| `rvc-train-command` | `--exp-name S [--sr-tag 48k] [--batch-size 8] [--epochs 200] [--save-every 10] [--gpus 0] [--python PY]` | prints `train_command(...)` as one JSON list (`--python` default `sys.executable`) |
| `export` | `--rvc-root D (--weights F \| --exp-name S) --out-dir D` | `export_synth` → `OUT/rvc_synth.onnx`, `export_content` → `OUT/content.onnx`; `--exp-name` uses `latest_weights` |
| `make-test-weights` | `--rvc-root D --out F [--seed 0]` | `make_test_weights` |
| `pack` | `--out D --name S --consent S --guide-licence S --acoustic F --vocoder F --phonemes F [--speaker F] [--languages F] [--synth F --content F] [--language en] [--steps 20] [--depth 0.4] [--converter-sample-rate 48000] [--speaker-id 0]` | `pack_voice` (`--synth`/`--content` together or not at all) |
| `evaluate` | `--voice D --heldout D --phrases D --render-bin F --out D [--seed 0] [--thresholds eval/thresholds.json] [--lockfile F]` | `evaluate_voice` (`lockfile` = `--lockfile`; held-out files = the sorted `*.wav` directly in `--heldout`, read with soundfile and averaged to mono before `metrics.extract_f0` (Resemblyzer gets the paths); `evaluate_voice` itself — for the CLI and for T-P20 alike — turns a `ValueError` from
a metric or a failed render into the report "invalid: <reason>" with `null` metrics and returns it instead of raising (PROCEDURE validity checks); an invalid run still writes
`spread.json` with `null` for every per-repeat value it could not compute (a key's `min` and `max` are `null` when any of its values is `null`), keeps every render already written, and writes
`report.json`, its sidecar and `verdict.json`), then writes
`OUT/verdict.json` = `metrics.judge(report, thresholds)` for a measured report, or `{"all": false, "status": <the report's
status>}` for an invalid one (judge is not called); exit 0 whenever `report.json` was written, 3 otherwise; the report's provenance `params` = `{"voice_name": <manifest name>, "voice_sha256", "phrases": <dir>, "heldout_files": <count>}`, `seeds` = `{"converter": <seed>}` (eval/PROCEDURE.md) |
| `provenance` | `--result F --params JSON --seeds JSON [--repo .] [--lockfile python/requirements-lock.txt]` | `collect` + `write_sidecar` |

`prepare` and `evaluate` (which the notebook runs with cwd `<run>`, not a git checkout) call `provenance.collect` with
`repo_root` = the repository holding the `singvst_train` package (`Path(singvst_train.__file__).resolve().parents[2]`),
never the working directory, so the sidecar's `git_commit` is the checked-out commit S-019 compares with.

**Notebook environment.** Every Python command of the notebook runs in a uv-managed Python 3.12 venv, whatever the runtime's
Python (C-060): `pip install uv==0.13.1`; `uv venv --python 3.12 --python-preference only-managed $VENV`;
`os.environ["PATH"] = f"{VENV}/bin:" + os.environ["PATH"]`, so every later `!python …` — spelled exactly
`python -m singvst_train.cli <cmd>` for toolkit calls (T-P17) — and RVC's scripts run in the venv. Installs, all with
`uv pip install --python $VENV/bin/python`, in this order (R-020: each package name comes from exactly one index):
(i) `--index-url https://download.pytorch.org/whl/cu128 torch==2.7.1+cu128 torchaudio==2.7.1+cu128` — RVC's cu128 file
does **not** list torch; its header comment prescribes this pair as a separate first stage (C-062); (ii) `--index-url
https://pypi.org/simple -r rvc-req.txt`, where `rvc-req.txt` is RVC's `requirments_cu128_py312.txt` without its index lines
(`grep -vE -- '--(extra-)?index-url'`); (iii) `uv pip uninstall onnxruntime-gpu onnxruntime` (RVC's file pins
onnxruntime-gpu < 1.20, which provides the same `onnxruntime` package; C-023); (iv) from PyPI: `onnx==1.23.2
onnxruntime==1.31.0 pyworld==0.3.5 mido==1.3.3 pytest==9.1.1 nbformat==5.10.4 PyYAML==6.0.3 openai-whisper==20250625
webrtcvad-wheels==2.0.14`, then `resemblyzer==0.1.4 --no-deps` (its
`webrtcvad` dependency imports `pkg_resources` unconditionally; `webrtcvad-wheels` provides the same module through
`importlib.metadata`, and librosa, numpy, scipy and torch are already installed; C-062); (v) the toolkit with
`-e <sing-vst>/python --no-deps`. Only when `DEREVERB`: a second venv `<LOCAL>/sep` (`uv venv --python 3.12
--python-preference only-managed <LOCAL>/sep`) gets (i) the same torch pair from the PyTorch index and (ii) `--index-url
https://pypi.org/simple audio-separator==0.47.0` — never the main venv (D-025, C-066); its `uv pip freeze` goes to
`<run>/out/env/<session>.sep-freeze.txt`, and `os.environ["SINGVST_SEPARATOR_PYTHON"]` = `<LOCAL>/sep/bin/python`. Every session (step (4e), after the Colab mount) writes `uv pip freeze --python
$VENV/bin/python` to `<run>/out/env/<session>.freeze.txt` and `<run>/out/env/<session>.json` = `{"python", "torch",
"cuda", "gpu", "driver", "image"}` (`<session>` = the session's UTC start, `YYYYmmddTHHMMSSZ`; files of earlier
sessions are kept, R-054; `--lockfile` arguments name the current session's freeze file) (`torch.__version__`,
`torch.version.cuda`, `torch.cuda.get_device_name(0)`, `nvidia-smi --query-gpu=driver_version`, the platform name)
(R-019). `ffmpeg` must be on PATH for Whisper (C-059): `which ffmpeg || apt-get install -y ffmpeg`. The Colab Drive is
mounted **after** these installs (R-020), at step (4d).
**Paths.** Colab: `<root>` = `/content/drive/MyDrive/singvst/<VOICE>`, `<rvc>` = `/content/rvc`, `<sing-vst>` =
`/content/sing-vst`, `VENV` = `/content/py312`, recordings in `<root>/raw/`. Kaggle: `<root>` = `/kaggle/working`, `<rvc>` =
`/tmp/rvc`, `<sing-vst>` = `/tmp/sing-vst`, `VENV` = `/tmp/py312`, recordings in the input dataset
`/kaggle/input/singvst-<VOICE>/` (read-only; `raw/` below means that folder). `<LOCAL>` = `/content/local` (Colab) or
`/tmp/local` (Kaggle): local disk for the build tree and the binary — no executable or build tree is ever placed on Drive
(R-052). **Runs** (R-013, R-014, R-015, R-053): the first G-004 issue (`RUN` 1), each G-001 `retrain` and each
`switch-platform` response start a new run number `RUN` = the previous `RUN` + 1 (a number is never reused, so a switch
before any session leaves an unused number); `failed:`, `owner-fixed:`, `prune:` and post-`raise-budget-to` re-issues keep
`RUN` and its experiment; `owner-fixed:` and `prune:` re-issues keep `EXPECTED_COMMIT` (no notebook change) and change
only `RESUME` (by its rule), `PRUNE`, `PRIOR_VOICE_GPU_HOURS` and `KILLED_HOURS`, while `failed:` and `raise-budget-to` re-issues also take the new head. Every absolute path in
this decision is written through `PATH_ROOTS` (below): `/content/…` = `PATH_ROOTS["content"]`, `/kaggle/…` =
`PATH_ROOTS["kaggle"]`, `/tmp/…` = `PATH_ROOTS["tmp"]`. Each run has its own run root `<run>` = `<root>/run<RUN>/`, holding `params.json`, `state/`,
`raw_wav/`, `split.json`, `train/`, `heldout/`, `prepared/` and `out/`; the RVC experiment name is `<exp>` =
`<VOICE>-run<RUN>`, and `pack --name <exp>`. Nothing of one run is read, overwritten or deleted by another; earlier runs'
voice packages stay where they are. `<rvc>` and `<sing-vst>` are re-cloned every session; the RVC experiment and weights
live on persistent storage: `<rvc>/logs/<exp>` and `<rvc>/assets/weights` are symlinks to `<root>/logs/<exp>` and
`<root>/weights` (this rule wins over D-016's "single tar archives" for the experiment; R-033). Stage-table paths starting
`logs/` or `assets/` are under `<rvc>`; `raw/` is the recordings folder above (`<root>/raw/` or the Kaggle input dataset);
all other relative paths are under `<run>`. RVC commands (cells (9), (11)) run with
cwd `<rvc>`; every other command runs with cwd `<run>`.
**Owner-edited cells:** (2) consent and (2a) parameters only; GATE-G-004.md states what to enter. In (2) the owner sets
`CONSENT_CONFIRMED = True` and `ATTESTATION` = "I confirm these recordings are my own voice, or are used with the
singer's consent, and that this use is within the platform's terms." (A-011). **Parameters cell** (2a): `VOICE = "myvoice"`
(lower-case letters, digits and `-`), `RUN = 1`, `EXPECTED_COMMIT = "<40-hex commit named in GATE-G-004.md>"`,
`RESUME = False` (Kaggle: True exactly when an earlier Kaggle version of this voice has a `state.tar` in its output — the
single definition below; HF Jobs: the durable-job-manifest rule of D-045; R-068, R-130), `PLATFORM_EXPECTED = ""` in both notebooks (GATE-G-004.md states `"colab"` or `"kaggle"`;
the standalone D-045 runner requires `"hf_jobs"`; cell (3) raises `OwnerAction` "PLATFORM_EXPECTED is '<value>' but this is the <PLATFORM> notebook: use the notebook
GATE-G-004.md names" when it differs from the notebook's own `PLATFORM`, including when left empty; R-082),
`PRUNE = ""` (Kaggle: the `<exp>` a `prune:` response named, as its re-issued GATE-G-004.md states; one-shot:
`restore_state` skips `logs/<PRUNE>/` and `weights/<PRUNE>_e*_s*.pth` (snapshots of the discarded training) only when the restored state holds no `pruned-<PRUNE>` marker, and then writes
`WORKING/pruned-<PRUNE>`, which `pack_state` packs; `pack_state` always packs all of `logs/`; so only the first version
after the `prune:` re-issue restarts that run's training and every later version resumes it; ignored on Colab, where the
owner deletes the folder; R-102, R-112), `PRIOR_VOICE_GPU_HOURS = 0.0` (the GPU hours of this voice that this
platform's own accounting does not hold — the other platforms' runs and every unlogged Kaggle version; always ledger
`total` minus the ledger value for `PLATFORM_EXPECTED`, with a missing `hf_jobs` value read as 0.0 — as
GATE-G-004.md states from the repository ledger `results/<VOICE>/ledger.json`, 4 decimals, R-082, R-095, R-097),
`KILLED_HOURS = 0.0` (Kaggle: the sum of the `killed` run times, in hours as §Voice ledger converts them, of this
issue's earlier versions; the owner adds each killed version's time before starting the next version, as GATE-G-004.md
says; on Colab cell (3) raises `OwnerAction` unless it is 0.0, since Colab's killed sessions are covered by the heartbeat; R-095), `DEREVERB = False`, `EPOCHS = 200` (a multiple of 10, asserted in (2a); `train_command` requires `--save-every` 10 to divide
it), `SPEAKER_ID = 0`, `GUIDE = "tiger"` (or the G-005 alternative). At step (4e) — after the Colab mount, so
nothing is written under the Drive path before it is mounted — the first session of a
run writes `<run>/params.json` = exactly `{VOICE, RUN, PLATFORM, DEREVERB, EPOCHS, SPEAKER_ID, GUIDE}` (a platform change
within a run therefore stops with the parameters message: a switch needs a new RUN, R-082) (`RESUME` and `EXPECTED_COMMIT`
change between sessions and are never part of it; each session's commit goes to `budget.json` `sessions[].commit`); every later session asserts its values equal the file's, else stops with
an `owner:` line "parameters changed within run <RUN>: answer `owner-fixed: params` and wait for a new GATE-G-004.md" (R-013, R-102). `params.json` is an input of every stage.
`--consent` = the attestation text; `--guide-licence` = the D-035 §Guide voicebank string. **Memory and disk check**
(cell (10a), PK-43): print GPU name, GPU memory, RAM and free space on `<root>`'s file system; batch size 8 when GPU memory ≥
14 GiB, else 4; RAM < 10 GiB → stop with a message to choose a High-RAM runtime; free space < 3 × the size of `raw/` +
8 GiB (features, G/D checkpoints and their `.bak`, 20 weight snapshots; on Kaggle twice that, because `state.tar` is written
beside its inputs) → stop with a message to free Drive space,
naming earlier runs' `logs/<exp>/` as the largest deletable items (R-033, R-063); on Kaggle the `owner:` line says "switch to
Colab (`switch-platform`)" instead, because Kaggle state cannot be pruned by hand (R-102).
**GPU time** = the wall-clock time of the stages rvc-f0, rvc-features, train, export and evaluate, prepare when
`DEREVERB` (the separator runs on the GPU), plus cell (16) (`t-p20`); cell (12)'s parity check runs inside the export
stage's `run` and cell (15)'s `ceiling.json` inside the evaluate stage's `run`, so they count as those stages. This
stage-based measure remains the meaning of `budget.json` and `budget-voice.json` on HF Jobs too; it is distinct from HF's
provider-billed Starting + Running time, which D-045 records separately in the voice ledger (R-122). Cell (1)
sets `SESSION_T0 = CLOCK()` before `!nvidia-smi`; `SESSION` (the session's UTC start, `YYYYmmddTHHMMSSZ`) is derived from
it in cell (3); each session also records `session_hours` = `CLOCK()` − `SESSION_T0` at its end, which is what platform
quotas charge (R-062).
**Kernel and helpers** (shared by all cells; names fixed): the notebook kernel (not the venv) runs the orchestration; after
step (4a) it does `sys.path.insert(0, f"{SINGVST}/python")` and imports `pipeline` lazily inside `make_stages` and later
cells (`pipeline.py` is standard-library only). Globals: `PLATFORM` ("colab"|"kaggle" in a notebook, "hf_jobs" in the
D-045 runner), `ROOT`, `RUNDIR`, `LOCAL`, `RVC`,
`SINGVST`, `VENV`, `SESSION`, `SESSION_T0`, `STOP` (bool), `STOP_REASON` (str, `""` until a stop), `WORKING` (Kaggle:
`PATH_ROOTS["kaggle"] + "/working"`; Colab: `None`), `BUDGET_HOURS` (20), `CLOCK = globals().get("CLOCK", time.time)`
(seconds; every duration in this decision is measured with it), `HEARTBEAT_INTERVAL = globals().get("HEARTBEAT_INTERVAL",
300)` (seconds), `CURRENT_STAGE` (the stage name `timed` is running, else `None`), `HEARTBEAT` (the heartbeat
`threading.Thread` or `None`), `HEARTBEAT_ERROR` (the exception it stored, or `None`), `heartbeat_write()` (one heartbeat
write: this session's `gpu_hours`, `session_hours` and `stage_hours` — including the running stage's elapsed time under
`CURRENT_STAGE` — into `budget.json` and `budget-voice.json`; the thread calls it every `HEARTBEAT_INTERVAL` s and the
dry run calls it directly), `timed(name: str, fn: Callable[[], None]) -> None` (the wrapper `make_stages` puts around
every stage's command: checks the heartbeat is alive with no stored exception, raises `SessionEnd` when the session has
run ≥ 9.5 h, prints `hours: platform <p> voice <v>`, sets `CURRENT_STAGE`, runs `fn`, and in a `finally` adds the
elapsed hours to `stage_hours[name]` for GPU-time stages and clears `CURRENT_STAGE`), `class SessionEnd(Exception)`,
`class OwnerAction(Exception)` (raised as `OwnerAction(cell, message)`), `class BudgetStop(Exception)` (the train stage's
budget stop with no loadable snapshot), `write_params()` (step (4e)),
`start_session()` (step (4e), after `write_params()`: appends this session's `sessions[]` entry — `seq`, `restored_from`,
`prior` = `PRIOR_VOICE_GPU_HOURS`, `commit`, `start`, `end` null, `gpu_hours` 0, `session_hours` 0, `stage_hours` {},
`stages_run` [], `killed_hours` = `KILLED_HOURS`, `restored_from` = the global `RESTORED_FROM` — and starts the heartbeat),
`PRIOR_HF_JOB_HOURS` (HF Jobs only: the ledger's `hf_jobs` value before this issue, supplied separately as D-045 says;
it is not inferred from the stage-based `budget-voice.json`), `RESTORED_FROM` (cell (3) sets it to
`restore_state`'s return value on Kaggle and to `None` on Colab; the dry run sets it the same way before each
`start_session`), `make_dirs()` (step (4e): creates `<run>/` with `state/`, `out/` and `out/env/`, `<root>/logs/<exp>/`
and `<root>/weights/`, and the symlinks `<rvc>/logs/<exp>` → `<root>/logs/<exp>` and `<rvc>/assets/weights` →
`<root>/weights`), `end_session() -> None` (cell (17)'s `finally` body, identical for the `STOP` and normal branches: sets this session's `end`
and `gpu_hours` if the normal branch has not, writes the budget files, prints the final `hours:` line, on Kaggle calls
`pack_state(WORKING)` — the only call of `pack_state` in a session — then prints
`STOP_REASON` when set and, as its last line on Kaggle, `seq <n> state.tar <sha256>`), `pack_state(dst_dir: str) -> str`
(writes `dst_dir/state.tar` and `.sha256`, prints `state.tar written`, returns the hash), `restore_state(input_root: str,
resume: bool) -> str | None` (globs `input_root/*/state.tar`, applies the `RESUME` rules below raising `OwnerAction`,
verifies, copies and extracts into `WORKING`, returns the hash or `None`; cell (3) calls it with `PATH_ROOTS["kaggle"] +
"/input"` and `RESUME`), `guarded(cell: int, body: Callable[[], None]) -> None` (below), `run_cell(cell: int) ->
list[str]` (`by_name = {s.name: s for s in make_stages(RUNDIR, RVC, sh)}`; `ran = pipeline.run_stages([by_name[n] for n in
CELL_STAGES[cell]], Path(RUNDIR) / "state")`; prints `ran`, appends it to this session's `stages_run` and returns it), and
`CELL_STAGES = {7: ["split"], 8: ["prepare"], 9: ["rvc-preprocess", "rvc-f0", "rvc-features"], 10: ["rvc-files"],
11: ["train"], 12: ["export"], 13: ["render-bin"], 14: ["pack"], 15: ["evaluate"]}` — each of cells (7)–(15) is
`guarded(<n>, body)` with a body that calls `run_cell(<n>)` once (plus that cell's own checks), so `run_stages` runs on
exactly the cell's slice and its "every later stage runs too" applies within a cell only;
`PLATFORM` is a constant set in cell (3) of each notebook; cell (3) derives
every path from `PATH_ROOTS = globals().get("PATH_ROOTS", {"content": "/content", "kaggle": "/kaggle", "tmp": "/tmp"})`,
so the S-016 dry run remaps them by pre-setting `PATH_ROOTS`. `sh(cmd, cwd, timeout=None) -> (rc, output)` runs `bash -c
cmd` in `cwd` in a new process group (`start_new_session=True`) with `VENV/bin` first on PATH, streams and captures
stdout+stderr, and on timeout sends SIGTERM to the whole group (RVC's `train.py` trains in `multiprocessing` child
processes, C-065), then SIGKILL to the group after 60 s, returning rc 124; after a train-stage timeout the notebook
checks the process group is gone (`os.killpg(pgid, 0)` raises `ProcessLookupError`; else SIGKILL the group again and
re-check once, then stop) and prints `nvidia-smi --query-compute-apps=pid,used_memory --format=csv` for information only —
PIDs from it are never killed (R-070, R-094); venv-side Python checks (the checkpoint guard's `torch.load`) run
through `sh` and print their result. A non-train stage whose command returns rc ≠ 0 raises `RuntimeError` (command and
last 50 output lines). **Train-stage outcomes:** `train.py` exits 0 and `<exp>.pth` exists → complete; the stage timeout
is computed by the main thread's exact counters as `t = min(t_session, t_budget)` with `t_session` = 10 h − elapsed −
0.5 h and `t_budget` = `BUDGET_HOURS` − 1 h − the voice total (`PRIOR_VOICE_GPU_HOURS` + `KILLED_HOURS` + Σ `runs`; 1 h reserved for
export, evaluate and T-P20; R-075; `BUDGET_HOURS = 20` is a constant of cell (3), A-015, changed only by a `raise-budget-to`
amendment). When
`t_budget` is the smaller term and ≤ 0, or binds and `sh` returns 124 → DR-13 copy of the newest `<exp>_e<N>_s<M>.pth`
that loads (checked newest first with `torch.load` through `sh`) → complete; with none, the stage raises `BudgetStop`,
which `guarded` turns into `STOP_REASON` = `budget: no checkpoint` — on seeing that line the owner answers
`budget-exhausted` (plan/GATES.md G-004), which S-017 takes to G-001 as a result with no evaluation (R-086); when
`t_session` binds and is ≤ 0 or `sh` returns 124 → `STOP = True` and `raise SessionEnd` (no marker; the next session
resumes); checkpoint guard or restart detection fails, or any other rc ≠ 0 → `RuntimeError` (a real failure, reported
as `failed:`). On restart detection the notebook first copies `G_2333333.pth.bak`/`D_2333333.pth.bak` (still at `e0`)
back over the restarted files and writes `logs/<exp>/RESTART_DETECTED`; while that file exists the guard never
overwrites a `.bak` (R-076); the first later session whose post-train check passes refreshes `.bak` and deletes the marker (R-092). `.bak` files are named `<file>.pth.bak`, which RVC's `G_*.pth` glob does not match. Cells call `run_stages` inside `guarded`,
which handles `SessionEnd` (no cell-local catch). The 9.5-h check before each stage also raises `SessionEnd`.
**Guarded cells** (R-069): from cell (5) through (16), each cell's body runs inside `guarded(<cell number>, body)`, which does
nothing when `STOP` is set and otherwise catches every exception, setting `STOP = True` in every case: `SessionEnd` →
`STOP_REASON` = "start a new session"; `BudgetStop` → `STOP_REASON` = `budget: no checkpoint`; `OwnerAction` (raised by every stop the owner can fix: too few recordings (7), RAM or disk (10a), an unreadable
checkpoint (11)) → `STOP_REASON` = `owner: <cell> <message>` (R-087); any other exception → its traceback is printed,
`STOP = True` and `STOP_REASON` = `failed: <cell number> <first line of the error>` — the line the owner pastes as the G-004
response. So no cell from (5) on raises and every version reaches cell (17), which is not guarded: it runs its `STOP` or normal
branch inside its own `try`/`finally`, whose `finally` always stops the heartbeat, writes the budget files and (Kaggle)
runs `pack_state`. Cells (1)–(4) are not guarded and may raise; every stop there that the owner can fix (the
`PLATFORM_EXPECTED` mismatch, the `RESUME` messages and the parameters message of cell (3)/(4e), (4c)) raises `OwnerAction`,
which the raising helper itself prints as `owner: <cell> <message>` before raising (`<cell>` = `3` for cell (3)'s
platform, `KILLED_HOURS` and `RESUME` checks, `4c` for the GPU check, `4e` for `write_params()`) — so every `owner:` line the G-004 response quotes is printed by the
notebook, from a guarded cell's `STOP_REASON` or from cells (3)–(4); if (4f) raises after (4e) wrote its files, (4) first closes this session's
`sessions[]` entry (`end`, its `gpu_hours`) and stops the heartbeat, then re-raises; every budget sum includes every entry, using its last
heartbeat `gpu_hours` when `end` is missing (an abnormally ended session; S-017 reports it, R-095). **Evaluation outcome** (R-071, R-084, PROCEDURE validity rules): a T-P20 failure is a result exactly when `t-p20.xml`
has the `<testcase>` `test_P20_evaluation_procedure_produces_a_complete_measured_report` whose only child is a
`<failure>` whose text's last non-empty line matches `^tests/python/test_evaluate\.py:\d+: AssertionError$` — an
assertion in T-P20's own body (status, keys, renders, spread, finiteness); a `need_env` assertion ends in `conftest.py`, an
exception from the toolkit names another file or exception type, and an `<error>` child is a setup failure, so each of
those exit-1 outcomes is `failed: 16` (R-099; pytest 9.1.1 junit format, C-067); cell (16) applies this rule and S-017
re-applies it. A result is never a guarded failure — an invalid report is the intended outcome of PROCEDURE's validity checks, and T-P20 runs its own
evaluation draw; `t-p20.xml` is always uploaded and S-017 takes the outcome to G-001. Only pytest exits 2–5 (error,
interruption, usage, no tests collected) are a guarded `failed: 16`. T-P20 is never re-run to obtain a pass (Rule 9).
**Ending a session** (R-055): a stop condition (9.5 h, train timeout, or a guarded failure) sets `STOP = True`; every later cell
starts with `if STOP:` printing "skipped — start a new session", so a Kaggle version always completes without an error
and keeps its output (outputs are limited to 500 items, C-064 — hence `state.tar`). This applies on both platforms; with
`STOP` set, cell (17) only stops the heartbeat, writes `budget.json` and `budget-voice.json` a final time, (Kaggle) writes
`state.tar`, and prints `STOP_REASON` — no upload tar.
Kaggle's weekly quota cannot be read from code: the notebook prints a reminder to check it in Kaggle's settings before the
train stage.
**Notebook layout** (Colab: Google Drive folder `MyDrive/singvst/<VOICE>/`; Kaggle: input dataset `singvst-<VOICE>` and the
notebook's `/kaggle/working` output): `raw/` the owner's recordings (WAV or FLAC; the split stage first writes every one as
WAV to `raw_wav/<stem>.wav` with soundfile, same sample rate, subtype PCM_24), `<run>/state/` stage markers
(`pipeline.run_stages`), `logs/<exp>/` the RVC experiment (kept for resume, C-047), `<run>/out/` exports, voice package and
evaluation. Cells, in order (19 code cells): (1) `!nvidia-smi` (Kaggle: also the visibility reminder);
(2) consent (`CONSENT_CONFIRMED = False`, `ATTESTATION = ""`, then `assert CONSENT_CONFIRMED and ATTESTATION`); (2a) the
Parameters cell; (3) set paths and define `make_stages(run, rvc, sh)` (the cell containing `def make_stages`; it returns
the eleven `pipeline.Stage` objects of the stage table, each stage's `run` being `lambda: timed(<name>, <body>)` whose body calls the global `sh(<command>, cwd=<RVC or RUNDIR per the cwd rule>, timeout=<None, or the train timeout>)`
(looked up at call time, so the S-016 dry run can replace `sh`),
using the globals
`VOICE`, `RUN`, `EPOCHS`, `DEREVERB`, `SPEAKER_ID`, `GUIDE`; cells (7)–(15) call `run_stages` on its slices); cell (3) also defines every helper and global of §Kernel and helpers (`SessionEnd`, `STOP`, `STOP_REASON`, `SESSION`,
`sh`, `guarded`, `run_cell`, `write_params`, `start_session`, `end_session`, the heartbeat helpers), `pack_state(dst_dir)`
(called by `end_session`) and `restore_state(input_root, resume)` (called by cell (3), Kaggle only); the S-016 dry run
calls all of them directly (R-079). Kaggle only: restore the previous session (R-016, R-055, R-068) — `prev =
glob(f"{input_root}/*/state.tar")` inside `restore_state`; the Parameters cell's `RESUME` (the single definition: True
exactly when an earlier Kaggle version of this voice has a `state.tar` in its output — attach the most recent such version;
False only while none has; GATE-G-004.md states this rule and the owner applies it) decides: `RESUME` and no match → `OwnerAction` "attach the previous version's
output (Add Input → Your Work)"; not `RESUME` and a match → `OwnerAction` "set RESUME = True"; more than one match →
`OwnerAction` naming them; one → its `state.tar.sha256` must match, then `restore_state` first copies `state.tar` and
`state.tar.sha256` into `WORKING` (so even a version that fails in cell (4) carries them in its output, R-088), checks
every member is a regular file or directory with a relative path and no `..` (on any Python version), and extracts it into
`WORKING` (it holds every `run*/`, `logs/`, `weights/`, `assets-archive/`, `budget-voice.json`; `logs/<PRUNE>/` is skipped)
and `start_session` records the restored tar's SHA-256 (checked against `state.tar.sha256`) as `restored_from`. On both
platforms `start_session` sets `seq` = 1 + the largest `seq` in every `<root>/run*/out/budget.json` present at step (4e)
(on Kaggle after the restore; 0 when there is none), so `seq` counts this voice's sessions per platform across RUNs; the
platform's first session has `seq` 1 and `restored_from` null, and on Colab `restored_from` is always null; cell (17) prints `seq <n> state.tar <sha256>` as its last line, which the owner
copies from every Kaggle version's log into the G-004 response (a tar cannot hold its own hash; R-068, R-083); (4) in exactly this order (R-051; stops in (4c) and (4e) raise `OwnerAction` and print an `owner:` line, R-102): (a) clone sing-vst and check out `EXPECTED_COMMIT` (`git rev-parse HEAD` must equal
it, else stop; R-029) and RVC 81eed5e; (b) create the venv and install exactly as §Notebook environment; (c) the GPU's
compute capability must be in `torch.cuda.get_arch_list()`, else stop naming both (R-044); (d) Colab only:
`drive.mount('/content/drive')` — no cell writes under `/content/drive` before this point; (e) `make_dirs()`,
`write_params()` (write or check `<run>/params.json`, above), write this session's
freeze and env files, then `start_session()` (its `sessions[]` entry with its commit, and the budget heartbeat; §Time and
budget);
(f) build `singvst-render` on local disk, never on Drive (R-052): `g++ --version`; `cmake -S <sing-vst> -B
<LOCAL>/build-render -DCMAKE_BUILD_TYPE=Release -DSINGVST_BUILD_PLUGIN=OFF -DSINGVST_BUILD_TESTS=OFF && cmake --build
<LOCAL>/build-render --target singvst-render --parallel 4` (C-055), then run `<LOCAL>/build-render/cli/singvst-render
--check-voice <sing-vst>/tests/fixtures/voice-convert`, which must print `ok …` — a failure stops the run before GPU time
is spent (R-023);
(5) RVC assets, with cwd `<rvc>`, `HF` = the `hf` of a separate venv for huggingface_hub 2.2.0 (C-054) and `REV` = the
SHA recorded in plan/ENVIRONMENT.md by S-013 — RVC 81eed5e README.md lines 170-180 (C-052) with `--revision $REV` for
`main`: `$HF download lj1995/VoiceConversionWebUI --revision $REV --include "hubert_base/*" --local-dir assets`; `$HF
download lj1995/VoiceConversionWebUI rmvpe.pt --revision $REV --local-dir assets/rmvpe`; `$HF download
lj1995/VoiceConversionWebUI --revision $REV --include "pretrained/*" "pretrained_v2/*" --local-dir assets`; `$HF download
lj1995/VoiceConversionWebUI mute.zip --revision $REV --local-dir .model-downloads` and `python -m zipfile -e
.model-downloads/mute.zip logs` — giving `assets/hubert_base/` (T-P19), `assets/rmvpe/rmvpe.pt`, `assets/pretrained/`,
`assets/pretrained_v2/` and `logs/mute/`; each file is taken from
`<root>/assets-archive/` when present there and matching the hash recorded in `assets-archive/SHA256SUMS` (`sha256sum -c`),
else downloaded, copied there and their hashes appended to `SHA256SUMS` (a mismatch → delete and re-download)
(R-042); (6) checks before any GPU stage: `SINGVST_RVC_ROOT=<rvc> python -m pytest -q -m torch` (T-P19) from the sing-vst
checkout, and `python -c "import resemblyzer, whisper; whisper.load_model('small.en')"` (R-022; the Whisper weights are
archived like (5)) — stop if either fails; (7) the split stage: write `raw_wav/`, `python -m singvst_train.cli split
--files-dir raw_wav --seed 0 --out split.json`, then copy each name of `split.json` `train` into `train/` and of `heldout`
into `heldout/`; stop before training when `heldout/` is empty or holds < 30 s, or `train/` holds < 10 min, with a message to
supply at least 10 recordings (R-031); (8) `prepare --in train --out prepared --lockfile out/env/<session>.freeze.txt`; (9) in the RVC
checkout: `python train/preprocess.py <run>/prepared/segments 48000 <n_cpu = os.cpu_count()> <rvc>/logs/<exp> False 3.0`;
`python train/dataset/extract_f0.py cuda 1 0 0 <rvc>/logs/<exp> False`; `python train/dataset/extract_hubert_feature.py
cuda 1 0 0 <rvc>/logs/<exp> v2 False` (full precision, RVC's fp32 path, works on every GPU type; rmvpe is RVC's fixed f0
method in cuda mode; argv verified in C-057); (10) `rvc-files`; (10a) the Memory and disk check; (11) the train stage:
**checkpoint guard** (R-035, R-057) — when `logs/<exp>/G_2333333.pth` or `D_2333333.pth` exists, each must load with
`torch.load(path, map_location="cpu")` (exactly as RVC loads it, C-063) and `e0` = the G checkpoint's `"iteration"`; a file that fails is replaced by its `.bak` when that loads,
else the cell stops (`owner:` "checkpoint unreadable; delete logs/<exp> to restart this run" — on Kaggle "answer `prune:
<exp>`", which the next GATE-G-004.md turns into `PRUNE = "<exp>"`, the one-shot skip of the Parameters cell; a RUN is
pruned at most once, so when `WORKING/pruned-<exp>` already exists the Kaggle line says instead "answer `switch-platform:
colab`"; R-102, R-112); after the check both are copied to
`.bak`; then run the JSON argv printed by `rvc-train-command` (RVC resumes from `logs/<exp>` automatically, C-047, C-061;
no retrieval index is trained — the converter does not use it, D-012); after it exits, in a session that started with a
checkpoint: the G checkpoint's `"iteration"` must be ≥ `e0` (a restart from the pretrained model saves lower epochs),
and the `logs/<exp>/train.log` lines written in this session must contain neither RVC's pretrained-fallback message
"已加载生成器预训练模型" nor its en_US translation "Loaded generator pretrained model" (RVC logs through `i18n`, C-063);
else stop ("training restarted from the pretrained model"); **completion**: the stage is
complete when `assets/weights/<exp>.pth` exists (RVC writes it at `total_epoch` and exits, C-061); (12) `export --exp-name
<exp>`, then `python -c` calling `export_rvc.parity(<rvc>, <rvc>/assets/weights/<exp>.pth, <run>/out/conv/rvc_synth.onnx)` — above
1e-3 → stop (DR-14, R-050); (13) the render-bin stage: `mkdir -p <LOCAL>/bin && cp <LOCAL>/build-render/cli/singvst-render
<LOCAL>/build-render/cli/cmudict.dict <LOCAL>/build-render/cli/onnxruntime-LICENSE.txt
<LOCAL>/build-render/cli/libonnxruntime.so* <LOCAL>/bin/` (the build copies the runtime files beside the binary; D-024,
D-005; `<LOCAL>` is rebuilt every session, so a resumed session re-runs render-bin, and evaluate too when the rebuilt binary's bytes differ — a deterministic rebuild
of the same commit may leave evaluate skipped, R-107); (14) the guide voicebank (§Guide voicebank,
into `<root>/voicebank/`, the zip archived like (5)) and `python -m singvst_train.cli pack --out out/voice --name <exp> …`,
then `out/training.json` = `{"voice_name": <exp>, "epochs_requested": EPOCHS, "epochs_trained": <budget.json `stopped_by_budget` when
set, else EPOCHS (R-104)>, "stopped_by_budget": <bool: budget.json's value is not null>, "raw_minutes": <Σ duration of the
`raw_wav/` files, in minutes>, "weights_sha256", "env_files": [the session freeze/env files], "stage_commits":
{stage: commit it last ran under}, "commit"}` (R-019, R-054; `make_stages` records `stage_commits` in
`<run>/state/commits.json` whenever a stage runs);
(15) `python -m singvst_train.cli evaluate --voice out/voice --heldout heldout --phrases <sing-vst>/eval/phrases
--render-bin <LOCAL>/bin/singvst-render --out out/eval --thresholds <sing-vst>/eval/thresholds.json --lockfile
out/env/<session>.freeze.txt`; then `out/eval/ceiling.json` = `{"heldout_vs_train": mean over held-out files of cosine(embedding of
the file, mean embedding of the `train/` files)}` with the PROCEDURE step 4 Resemblyzer settings (R-032); (16) first sets `SINGVST_VOICE` = `<run>/out/voice`, `SINGVST_HELDOUT` = `<run>/heldout` and `SINGVST_RENDER_BIN` =
`<LOCAL>/bin/singvst-render` (absolute paths, in `os.environ`) and asserts that each of those paths exists (else `failed:
16`, R-099), then — inside `timed("t-p20", …)`, so it gets the 9.5-h check and its `stage_hours` — with cwd `<sing-vst>`: `python -m pytest -q -m
voice tests/python/test_evaluate.py --junitxml=<run>/out/eval/t-p20.xml` (T-P20); §Evaluation outcome decides whether a failure is a guarded failure (R-071); (17) stop the budget
heartbeat and write `budget.json` a final time; `tar -C <run>/out -cf <root>/out-run<RUN>.tar .` (members `./conv/`, `./voice/`, `./eval/…`; Drive / Kaggle output); write
`<root>/upload-run<RUN>.tar` holding the upload files (§Upload) and print its `sha256sum` line (R-036, R-056); Kaggle: then
`end_session` (the `finally`) calls `pack_state`, which writes `/kaggle/working/state.tar` (+ `state.tar.sha256`) of every `run*/`, `logs/`, `weights/`, `assets-archive/`, `pruned-*` and `budget-voice.json`, deletes those
untarred copies and `voicebank/` (re-extracted from `assets-archive/` each session), asserts `/kaggle/working` holds
at most 20 items and prints "state.tar written" (R-055, R-073).
Every stage from (7) runs through `pipeline.run_stages` with markers in `<run>/state/` and these inputs → outputs; every
stage also has `params.json` as an input (R-013); the notebook prints the list `run_stages` returns and appends it to
`budget.json` `sessions[].stages_run` (the RVC experiment directory `logs/<exp>/` and its `G_*.pth`/`D_*.pth` checkpoints are
**never** a stage output, so a rerun never deletes them; C-047):
| Stage | Inputs | Outputs |
|---|---|---|
| split | `raw/` | `raw_wav/`, `split.json`, `train/`, `heldout/` |
| prepare | `train/` | `prepared/` |
| rvc-preprocess | `prepared/segments` | `logs/<exp>/0_gt_wavs`, `logs/<exp>/1_16k_wavs` |
| rvc-f0 | `logs/<exp>/1_16k_wavs` | `logs/<exp>/2a_f0`, `logs/<exp>/2b-f0nsf` |
| rvc-features | `logs/<exp>/1_16k_wavs` | `logs/<exp>/3_feature768` |
| rvc-files | `logs/<exp>/0_gt_wavs`, `…/3_feature768`, `…/2a_f0`, `…/2b-f0nsf` | `logs/<exp>/filelist.txt`, `logs/<exp>/config.json` |
| train | `logs/<exp>/filelist.txt`, `logs/<exp>/config.json` | `assets/weights/<exp>.pth` |
| export | `assets/weights/<exp>.pth` | `out/conv/` |
| render-bin | `<LOCAL>/build-render/cli/singvst-render` | `<LOCAL>/bin/` |
| pack | `out/conv/`, `<root>/voicebank/` | `out/voice/`, `out/training.json` |
| evaluate | `out/voice/`, `heldout/`, `<LOCAL>/bin/` | `out/eval/` |
**Time and budget.** `out/budget.json` holds `{"gpu_hours", "stopped_by_budget": <epoch N of the copied weights, or null>, "sessions": [{"seq", "restored_from", "prior", "commit", "start",
"end", "gpu_hours", "session_hours", "stage_hours", "killed_hours", "stages_run"}]}` (`end` is set by the final budget write — before the upload tar in
the normal branch, by `end_session` otherwise; `prior` = the `PRIOR_VOICE_GPU_HOURS` the session ran with;
`killed_hours` = its `KILLED_HOURS`; `stage_hours` = `{<stage>: h}`, the wall-clock hours of each GPU-time stage —
prepare (with `DEREVERB`), rvc-f0, rvc-features, train, export, evaluate, and `t-p20` for cell (16) — in this session,
written by `timed` at each stage's end and by every heartbeat for the running stage, so Σ `stage_hours` = the session's
`gpu_hours` at every write, R-109), and `<root>/budget-voice.json` holds this platform's own `{"runs": {RUN: gpu_hours}}`; the voice total the notebook
enforces (`t_budget`, the `BUDGET_HOURS` stop) is `PRIOR_VOICE_GPU_HOURS` + `KILLED_HOURS` + Σ `runs`. Formulas:
`runs[RUN]` = `budget.json` `gpu_hours` = Σ `gpu_hours` over every `sessions[]` entry of this RUN's `budget.json` (an entry
without `end` contributes its last heartbeat value); at any moment the notebook computes Σ `runs` as Σ `runs[r]` for
`r` ≠ `RUN` from `budget-voice.json` plus `runs[RUN]` recomputed with the live session's in-memory `gpu_hours`, so the
running session is counted once and without the heartbeat's lag; every write of `budget-voice.json` sets
`runs[RUN]` from that formula. `timed` (before each stage) and `end_session` print `hours: platform <p> voice <v>` (`p` =
Σ `runs`, `v` = the voice total, both rounded up to 4 decimals as §Voice ledger says);
which figure a G-004 response reports is defined in §Voice ledger (A-015 is per voice; R-062).
**Voice ledger** (PK-77; R-082, R-095, R-097): the authoritative record of the voice's GPU hours is
`results/<VOICE>/ledger.json` in the repository, `{"colab": h, "kaggle": h, "hf_jobs": h, "unlogged": h, "total": h, "issues": [...]}`;
a missing file means every numeric field 0.0 and no issues; a missing `hf_jobs` key in an existing ledger also reads as
0.0. S-017 **sets** the answered issue's record — re-entering a response
replaces the record in place, never adds a second one — then recomputes the five numeric fields and commits the file: for a
`consent:` response after its action 2a checks pass (until then 2a uses the issued values in GATE-G-004.md), for every
other response at once; when the files are re-asked twice and S-017 ends in `BLOCKED.md`, the record is written from
the response as given with `"unverified": true`. With `hours-used: none` or `budget-voice: none` the record's
`platform_hours` is the platform's ledger value before this record (0.0 when there is none). A `stop` with no figure changes nothing (S-RETRO notes that the ledger
omits that issue); a `stop` that carries figures is recorded like any other response (R-113).
Record: `{"issue": "run<RUN>.<k>"` (the name its gate file gets when archived, S-017 action 3), `"run"`: the issue's `RUN`, `"platform"`:
the issue's `PLATFORM_EXPECTED` — the platform whose notebook produced the figure, never a `switch-platform` target —
`"switch_to"`: the target of a `switch-platform` response (else absent), `"prior"`: the issued `PRIOR_VOICE_GPU_HOURS`,
`"platform_hours"`, `"versions"`: the response's Kaggle lines, oldest first, each `{"seq", "sha256"}`,
`{"killed_hours": h}` or `{"no_gpu": true}`, `"jobs"`: the response's HF Jobs lines, oldest first, each
`{"id", "status", "billable_secs" (or null when the line says `unavailable`), "timeout_secs", "billed_hours"}`,
`"unverified"`: `true` only as above, else `false`}` (`versions` and `jobs` are present only for their respective
platforms; R-111, R-122); for a Colab `consent:` the uploaded `budget-voice.json` is the source even when the record is unverified.
`platform_hours` comes from a file or a notebook line, never from memory (R-082, R-095): **Colab** — Σ `runs` of the
`budget-voice.json` attached with the response (the uploaded one for `consent:`; for every other Colab response the
owner downloads `MyDrive/singvst/<VOICE>/budget-voice.json` from Google Drive, which needs no runtime and includes every
heartbeat of a killed session, and writes `hours-used: drive`); when that file does not exist because no Colab session of this voice ever reached step
(4e), the owner answers `budget-voice: none` and the platform's previous ledger value is kept. **Kaggle** — the `p` of the
last `hours:` line above the newest `seq <n> state.tar` line among this issue's versions — the one `end_session` printed (equal to
Σ `runs` inside the `state.tar` that version packed); a version reported `killed` is never a source; with no `seq` line in
this issue the owner answers `hours-used: none` and the platform's previous ledger value is kept. A platform's figure
never decreases (each is a cumulative Σ `runs`): a figure below the platform's ledger value — computed without the record
being replaced and without `unverified` records — is asked for again (at most twice, then `BLOCKED.md`). HF Jobs is
cumulative across the unique job records above rather than file-sourced from `budget-voice.json`. For a Kaggle
`consent:`, `p` must equal Σ `runs` of the uploaded `budget-voice.json` (S-017 action 2a). **HF Jobs** — the response's
`budget-job:` lines are the source, never the stage-based `budget-voice.json` and never a successful final budget write.
Every Job launched for this issue appears exactly once, including `ERROR`, `CANCELED`, `DELETED`, timeout and killed Jobs;
`budget-job: none` means no Job ran. All Jobs must be terminal. For a Job whose `started_at` is set, integer
`billable_secs` = `min(durations.total_secs, timeout_secs)`. This server-side total is a conservative upper bound for
Starting + Running (it can also include unbilled scheduling); `running_secs` alone is forbidden because it omits Starting.
A Job that never started has `billable_secs` = 0 even if its scheduling total is nonzero. `unavailable` is reserved for a
started Job whose `total_secs` cannot be read and uses `ceil(timeout_secs / 60)` minutes as the conservative bound;
otherwise billed time is `ceil(billable_secs / 60)` minutes. Convert each Job's billed minutes independently to hours with
the round-up rule below. On a new issue, `platform_hours` is the prior HF Jobs cumulative value plus Σ its unique Job IDs'
`billed_hours`. Re-entering a response replaces that issue's record, then all HF records are replayed in issue order and
each HF record's `platform_hours` is recomputed as the cumulative unique-Job hours through that issue. A Job ID belongs to
its earliest issue and is counted once, using the corrected record of that owning issue; repeating it in a later issue is
rejected rather than counted again. A correction to the owning issue may add a missing Job or raise a
duration, but may not remove an already counted Job, lower any duration, reuse an ID with a different timeout, or lower
`platform_hours`; violations are asked for again under the gate's two-attempt rule. Unknown durations therefore remain in
`hf_jobs`, never escape into an unreported category (R-122, R-123).
Kaggle version lines, oldest first: `seq <n> state.tar <sha256>` for a version that printed one; `no-gpu` for a version
that printed no `hours:` line at all (it ran no GPU-time stage — a stop in cells (1)–(4)), counted 0; `killed <run
time>` for any other version. A `killed` run time `<h>h <m>m <s>s` (a missing component is 0) is (h·3600 + m·60 + s) /
3600 hours, rounded up to 4 decimals per version; when the Versions panel shows no run time for it, the owner writes
`killed ?`, counted 12 h (the session limit, C-019; UNVERIFIED panel field). Totals: `colab` and `kaggle` = the `platform_hours` of the newest record — the last element of `issues` — on that
platform (Colab/Kaggle figures already sum all of that platform's runs, so they are set, never summed), 0 when none;
`hf_jobs` = Σ `billed_hours` over the unique HF Job IDs obtained by replaying the records above, 0 when none; `unlogged` = Σ
`killed_hours` over all records; `total` = `colab` + `kaggle` + `hf_jobs` + `unlogged`. Every stored hour value,
`PRIOR_VOICE_GPU_HOURS`, `PRIOR_HF_JOB_HOURS`
and the totals are held as integer ten-thousandths of an hour: a measured or converted value `x` becomes
`math.ceil(round(x·10⁴, 6))` once (rounded **up**, the `round` removing float noise so an exact 4-decimal value is not
raised), and sums, differences and comparisons are done on those integers; the S-017 `prior` and `killed_hours` checks
compare them exactly (`killed_hours` = Σ of the per-version values). The integers exist only in memory: every JSON
file (`budget.json`, `budget-voice.json`, `ledger.json`) and every printed figure holds decimal hours with at most 4
decimals (integer ÷ 10⁴, e.g. 3.3334). So hours on another platform or in a killed version are never dropped. A background thread started at step (4e) — a module-level singleton: (4e) stops and joins any heartbeat left from an
earlier run of the cells in the same runtime before starting a new one, and each write re-reads the files and updates only
its own `<session>` entry (R-074) — rewrites both with
`pipeline.atomic_write_text` every 5 minutes with the running session's GPU time, so a killed session loses at most 5
minutes of accounting; `gpu_hours` is therefore a lower bound and GATE-G-001.md says so (R-034). The thread stores any
exception instead of dying silently; before every stage and in cell (17) the notebook checks the thread is alive and has
stored no exception, else stops naming it (R-051). Before each stage the notebook prints the session's elapsed time, the
cumulative `gpu_hours` and (Kaggle) the reminder to check the weekly quota, and stops with "start a new session" when the
session has run ≥ 9.5 h. The train stage runs `train.py` with the timeout of §Kernel and helpers (session term, budget term with 1 h reserved);
on timeout the next session resumes it (C-047; the checkpoint guard covers a save cut by the timeout). When the budget term binds (A-015) the train stage copies the newest `assets/weights/<exp>_e<N>_s<M>.pth` (`latest_weights`) to
`assets/weights/<exp>.pth`, records `"stopped_by_budget": <N>` in `budget.json` and completes (DR-13). **Epochs:**
`--epochs` = `EPOCHS` (200 unless GATE-G-004.md states another value); the owner reports the value used in the G-004
response; `--save-every` 10.
**Upload to the implementer (G-004):** `upload-run<RUN>.tar`, whose members are exactly, at the tar root: `report.json`,
`report.json.provenance.json`, `verdict.json`, `spread.json`, `ceiling.json`, `t-p20.xml` (all from `out/eval/`),
`budget.json`, `training.json` (from `out/`), `budget-voice.json` (from `<root>`), `commits.json` (from `state/`, the final
stage→commit table, R-054) and the directory `env/` (from `out/env/`, every session's freeze and env file), attached to the conversation, plus the `sha256sum` line cell (17) printed (the only part
that may be pasted as text; R-056).
Renders and voice packages stay on the owner's Drive or machine (A-011, T-062).
**Visibility (R-021):** the Kaggle dataset `singvst-<VOICE>` and the Kaggle notebook are **Private** and no version is
published; the Drive folder is not shared. On HF Jobs the automatic `jobs-artifacts` bucket and the explicit output bucket
are private, recordings are mounted read-only, outputs use a `:rw` private bucket mount, and no repository, bucket or
artifact is made public (D-045, R-125, R-127). Cell (1) of the Kaggle notebook prints this reminder; GATE-G-004.md requires it.

**Guide voicebank** (when G-005 answers `use-tiger`): the owner downloads
`https://github.com/spicytigermeat/tiger_diffsinger/releases/download/v102/TIGER_DS_v102_PACK.zip` inside the notebook,
checks SHA-256 `925ca2ad44287757d26628608b2744381e75748042d0e6fae356ee8cdae19f4e`, unzips it to `<root>/voicebank/pack/`, then unzips
`<root>/voicebank/pack/Voice Library/TIGER_DS_v102.zip` to `<root>/voicebank/tiger/`. Roles (relative to `voicebank/tiger/`): `acoustic` = `dsacoustic/tiger_acou.onnx`, `phonemes` = `dsacoustic/phonemes.txt`,
`speaker` = `dsacoustic/tiger_fresh.emb`, `vocoder` = `dsvocoder/tgm_hifigan.onnx` (research/spikes/tiger-guide). `steps` 20;
`depth` = `min(0.4, max_depth)` where `max_depth` is read from `dsacoustic/dsconfig.yaml` (divided by 1000 when it is > 1,
the legacy integer convention; C-034), 0.4 when the key is absent — the caller clamps, `pack_voice` does not (errata E-3).
`guide_licence` = "TIGER DiffSinger v102, CC BY-NC-ND 4.0 + Commons Clause, personal non-commercial use (C-037)".

### D-038 Pre-mortem round 1 hardening (premortem/round-1.md)
**Take cache** (R-017; `core/include/singvst/take_cache.hpp`, T-067, T-068). File `<16 lower-case hex digits of
contentHash>.take`, little-endian: `"SVTAKE01"` (8 bytes), `contentHash` u64, `startBeat` f64, `bpm` f64, `sampleRate` i32,
`unclippedPeak` f32, sample count `n` u64 (48-byte header), `n` × f32 samples, then FNV-1a-64 (D-009 constants) of all
preceding bytes (u64): size = 56 + 4n. `storeTake` writes `<name>.tmp` then renames; `loadTake` checks the size before
allocating, then magic, stored hash = requested hash, `sampleRate` > 0, `n` ≤ 901 × `sampleRate` (900 s plus frame-rounding slack, R-067), and the checksum; any
failure is a miss. `cachedRender` keys by `phraseHash(request)` and stores only a take whose `contentHash` equals it.
Implemented by S-009 (planning sketch: research/spikes/premortem-r1/take_cache_sketch.cpp passes T-067/T-068).
**resampleTake** (R-072; T-071): playback copy at another rate, from the original take only (D-010).
**Limits** (R-027): 5000 notes and 900 s per take, in `importMidi` (D-031, T-069, S-006) and `renderTake` (D-013, T-070,
S-009); external-data ONNX models rejected at engine load (D-012, S-008).
**Index of round-1 mitigations:** R-013/R-014/R-015/R-016/R-019/R-020/R-021/R-022/R-023/R-029/R-031/R-033/R-034/R-035/
R-042/R-044/R-050 → D-035 (notebook); R-017 → D-010, D-012, take cache; R-018/R-032 → D-017, eval/PROCEDURE.md,
`evaluate.REPEATS`; R-024/R-026/R-045 → D-022, D-002; R-025 → D-012, D-013; R-027 → limits; R-030/R-036/R-037 →
plan/GATES.md and S-017; R-038 → S-019 and research/PRIOR_KNOWLEDGE.md; R-039/R-040 → ci.yml, tools/ci_annotate.py;
R-041 → S-018 README; R-046 → D-031; R-047 → D-014; R-048 → D-027. R-028 (Medium) and R-043 (Low) stay open with the
partial controls listed in premortem/RISK_REGISTER.md.

### D-036 CI waiting, attempts and local loops
CI runs are read with `gh api "repos/qualitycoding/sing-vst/actions/runs?branch=<impl>&head_sha=<sha>&per_page=5"` (quoted;
the run for the commit just pushed). Poll every 5 minutes, at most 90 minutes; a run cancelled by a newer push is replaced by
the newer push's run; a run cancelled or failed for infrastructure reasons (runner lost, network) is re-run once with
`gh run rerun <id>`. A test **passes in CI** when its job step concluded `success`, or — for a step that runs several tests —
the step's `test-summary` notice annotation (written by `tools/ci_annotate.py` on every run, `if: always()`) lists its ID
under `passed:`. Missing summary notice → the run is unreadable: re-run once, then `BLOCKED.md`. The per-case `::error::`
annotations are diagnostics only (GitHub caps their number per step). If `gh run rerun` is refused (permission), trigger a
new run instead by appending a row to `EXECUTION_LOG.md` and saving (a new commit). One **attempt** for a CI-only test (T-059, T-P19, the
Windows parts of T-041…T-047; and, on the no-root path of S-000 action 3, T-034 and T-053…T-059) is one CI run of a new commit. No torch is installed locally (download.pytorch.org is
unreachable from the workspace; C-044); RVC is cloned locally to `../rvc` at 81eed5e for reading only.

### D-037 Errata for frozen comments
Frozen files cannot be edited, so comments that are wrong are corrected here and win over the comment:
- E-1 `core/include/singvst/params.hpp`: "T-049 checks the plugin exposes exactly these" → the test is **T-053**.
- E-2 `plugin/PluginProcessor.h`: `publishTakeForTesting` is used by **T-055** (not T-050/T-051).
- E-3 `core/include/singvst/voice.hpp` `GuideSpec::depth`: "clamped … by the packer" → the **caller of `pack`** clamps
  (D-035 §Guide voicebank); `pack_voice` validates (0, 1] only. The struct default 1.0 is never used: `depth` is required.
- E-4 test docstrings name sub-tests by function (`test_P13b_…`, `test_P19b_…`); they are parts of **T-P13** and **T-P19**.
- E-5 `tests/python/test_evaluate.py` T-P26 docstring "toward the training data's median pitch" → the **held-out**
  recordings' median F0 (D-017, eval/PROCEDURE.md).
- E-7 `core/include/singvst/synthesis.hpp` `f0Curve`: "i in [0, ceil(totalSec * frameRateHz))" → `ceil(total·fr − 1e-9)`
  frames (D-007, T-024).
- E-8 `core/include/singvst/g2p.hpp` `hasPhone`: "occurs in any entry" → in any **kept** entry (the first entry of a word;
  ignored duplicate lines do not count; D-005, T-007).
- E-6 `tests/cpp/test_playback.cpp` T-034 comment "CI installs de_DE.UTF-8 (D-018)" — true from this amendment on (D-018).


### D-039 Owner's Phase 5 decision on the residual risks (premortem/RESIDUAL.md)
The owner answered the Phase 5 escalation on 2026-10-21 with "Review", i.e. option 2 `review`: before implementation, one
extra pre-mortem round (premortem/round-6.md) and a cold read restricted to the GPU-hour accounting — D-035 §Time and
budget and §Voice ledger, plan/GATES.md G-001 `retrain` and G-004, plan/PLAN.md S-016 and S-017 and the HANDOFF
`raise-budget` path — run as a planning amendment. The status stays BLOCKED until that round ends with no Critical or High
finding; R-082, R-095 and R-097 are then re-rated from the round's audit. **Outcome:** round 6 rated R-082 and R-095
inadequate (Critical) and R-097 partially adequate; their fixes and R-109…R-115 were applied and checked by cold reads
11–14, not by a further round, so the status stays BLOCKED and premortem/RESIDUAL.md asks the owner again.


### D-040 Owner accepts the residual GPU-hour accounting risks (premortem/RESIDUAL.md)
On 2026-10-22 the owner answered the escalation after pre-mortem round 6 with "Accept" (option 1 `accept`): R-082,
R-095 and R-097 are accepted with the mitigations now in D-035 §Time and budget and §Voice ledger, plan/GATES.md G-001
and G-004, and S-016/S-017 (register status `accepted`, Phase 4.6). The Critical/High risks of premortem/RESIDUAL.md
section B proceed under their planned controls, proven by the named tests, the S-016 dry run and the G-004/G-001
evidence. The plan status becomes READY; implementation starts at S-000 as HANDOFF.md says.

---

### D-041 Protocol v3.6 adopted mid-run; Amendment 01 (plan/AMENDMENT-01.md)
On 2026-10-30, with S-000…S-016 passed and S-017 halted at G-004, the owner asked for the plan to follow planning protocol
**v3.6** (`qualitycoding/skills` `b361dab`), which supersedes v3.3 (D-034). plan/AMENDMENT-01.md compares the two and lists
the retroactive steps AM-01…AM-10 for the work done so far: protocol excerpts and HANDOFF at v3.6 (Rules 6 and 14 restated),
the environment-class probe (0.1), the push cadence with an `ls-remote` check (Rule 6), the honest-verification audit
(Rule 14), a post-condition audit of the completed steps, pin and command verification (1.3.6), a deviation-completeness
check (3.7.1 1a), the assumption and premise audit (4.7), and a re-pinned G-004 when a notebook changes. No frozen file
changes, so no re-freeze; the amendment's cold read and pre-mortem run with Amendment 02 (D-042), which adds the new review
steps (3.8) and the Rule 14 post-conditions to the remaining steps.
**Targets (Rule 14 per-environment rule).** SC-4…SC-7 are unknown-outcome thresholds judged at G-001 (2B.4, PK-29): they are
recorded, never gated in CI, and only the owner relaxes or binds them. The RTF target `realtime_factor_max` 1.0 names two
environments: (a) the hosted runtime's CPU, measured by `evaluate` in cell (15) (Colab or Kaggle, CPU class printed in
`report.json.provenance.json` `hardware`); (b) the owner's computer at G-001 (five `singvst-render` runs, plan/GATES.md
G-001). Pre-decided miss rule for each: record the value with its environment; a miss on (a) alone is reported and does not
decide (hosted CPUs are shared and slower, C-039 measured RTF 1.10 on 2 threads); a miss on (b) is a G-001 decision
(`retrain` with fewer steps/depth or a smaller model, or `proceed-with-thresholds`) — the implementer never relaxes it (DR-08).

### D-042 Amendment 02: the v3.6 phases added to the remaining plan (plan/AMENDMENT-02.md)
The remaining steps gain what protocol v3.6 requires of a `software` plan and of every step (D-041): **`S-REVIEW`** (3.8.1, traditional
code review of the whole implementation diff), **`S-ADVERSARIAL`** (3.8.2, attempts to break every boundary) and **`S-MUTATE`**
(3.8.3, mutation testing of the Python toolkit, D-044). They come after S-016 in plan order and depend on S-016 only, so they run
**while halted at G-004** (HANDOFF §Steps: a later step that does not depend on a gate's outcome continues); a code change made later
(S-017 notebook fixes, S-018) is reviewed at S-019 as a delta against the S-REVIEW commit. Every remaining `Done when` names its
artifacts' post-conditions (Rule 14) and `tools/check_postconditions.py` (AM-05) is extended by each step with its own artifacts;
S-RETRO answers 3.7.1 (1a), deviation completeness, by the AM-07 method; S-KNOW verifies its store pushes with `git ls-remote`
(Rule 6). Critical/High review findings block S-019. A finding whose fix needs a new or changed frozen test is a planning
amendment: the implementer writes `TEST_CHALLENGE.md` (for a change) or the review report's "tests to add" table and halts (2E.4). A Critical/High fix that changes
what the notebook checks out (`notebooks/`, `python/`, `core/`, `cli/`, `eval/`) while GATE-G-004.md is open and unanswered re-issues it
pinned to the fixed head (archived as S-017 action 3 says; no re-issue limit is consumed because no response exists) — pre-mortem
round 7, R-119. The owner may already be running the archived pin when the re-issue lands: a response whose
`budget.json` sessions ran the archived `EXPECTED_COMMIT` is processed by S-017 as usual when the fix changed no file the notebook
executes (`notebooks/`, `python/`, `eval/`); otherwise its files are committed under `results/<VOICE>/run<RUN>/` with an
EXECUTION_LOG note `pre-fix`, G-001 is not issued from it, and G-004 is re-issued with the same `RUN`, the next `k`, the fixed
head as `EXPECTED_COMMIT` and `RESUME` by the D-035 rule; no re-issue limit is consumed (the cause is the implementer's) — R-120.

### D-043 Corrections from the assumption and premise audit (premortem/ASSUMPTION_AUDIT.md, AM-08)
Four items were falsified; each was already corrected in the implementation, so this decision brings the plan text in line.
(1) **D-012 converter contract**: RVC v2 draws random numbers in two places, the prior noise and the NSF source's `SineGen`
(`torch.randn_like`, amplitude `sine_amp/3` on unvoiced frames; K-20261024T151050Z-rvc-sinegen-noise supersedes C-003's item).
The exported synthesiser takes both from `rnd`: the prior noise as `rnd·0.66666`, and the source noise as `rnd` read frame-major,
each value held for `hop / 192` = 2.5 samples at 48 kHz (python/singvst_train/export_rvc.py). One seed therefore fixes the whole
converter output (T-P19). How fricatives sound with it is judged at G-001 (docs/UNVERIFIED.md).
(2) **D-036 and S-000 action 3**: "no torch locally", "huggingface.co unreachable" and "plugin checks CI-only without root" are
**conditions on the implementer's own S-000 probe**, not facts: when the probe shows the PyTorch index and Hugging Face reachable,
the implementer may build `../venv-torch` from RVC's CPU requirement file exactly as the CI job does; without root it first tries
the user-space sysroot (K-20261024T144526Z-juce-linux-build-without-root) before falling back to CI. CI stays the evidence of
record for every CI-named test (D-036).
(3) **C-048**: RVC 81eed5e's 48k config has `upsample_rates` [12,10,2,2] (product 480), not 10,6,2,2,2; nothing depended on the
factors.
(4) The no-root premise above also covers T-034's German locale: `localedef` into a user directory with `LOCPATH` set runs it
locally (S-005).

### D-044 Mutation testing scope and target (S-MUTATE; protocol 3.8.3)
**In scope:** the toolkit modules whose behaviour the frozen Python suite decides: `pipeline.py`, `prepare.py`, `metrics.py`,
`pack.py`, `rvc_files.py`, `security.py`, `provenance.py` and `cli.py`, each with its own test files. **Excluded:** `evaluate.py`
and `export_rvc.py` (their paths run only with Resemblyzer/Whisper or torch, i.e. in T-P20 on the GPU and T-P19 in CI;
mutants there would survive for lack of a runnable test, not for lack of a test). **Tool:** mutmut 3.8.1 with the closure in
`python/requirements-mutate.txt` (installed `--no-deps` on top of the toolkit lock, so pytest stays 9.1.1), run in a generated
workspace with the package under `src/` because mutmut 3 names mutants by module path and the frozen `conftest.py` adds
`python/` to `sys.path` (spike research/spikes/mutmut: the workspace layout, a `.pth` file for the T-P25 child process, and a
git commit for T-P08b). **Score:** (killed + timeout) / total per module; a mutant mutmut reports as "no tests" (mutated code no
selected test reaches) counts as a gap, not as excluded. **Measured baseline** at impl f3ad77b (research/spikes/mutmut/output.txt,
2290 mutants): the seven library modules together 1335 mutants, 959 killed or timed out, **0.718**; per module security 0.804,
rvc_files 0.800, pack 0.767, metrics 0.763, pipeline 0.686, prepare 0.638 (63 no tests), provenance 0.601; `cli.py` 955 mutants,
0.234 (372 no tests: the frozen tests call `cli.main` in-process only for `--help` and `split`; the other subcommands are thin
wrappers over the library modules). **Target (budget that gates, Rule 14), fixed before S-MUTATE runs:** the seven library
modules ≥ **0.80** together and each ≥ **0.70**; `cli.py` ≥ **0.50**. Justified-equivalent mutants leave the denominator only
when each is listed with its class (equivalent mutant; message or log text only; defensive branch the frozen contract makes
unreachable). Every other survivor or no-tests mutant gets a proposed test in `reviews/MUTATION.md`'s "tests to add" table. The
baseline shows the target cannot be met without new tests, and frozen tests are planning-side (2E.4), so the expected outcome of
S-MUTATE is a halt with that table for a planning amendment that adds the tests, after which S-MUTATE re-runs; a miss after that
amendment halts again with the survivors named (R-121). The implementer never lowers the target or edits a test.
**C++ opt-out:** the core and plugin are not mutation-tested. Mull, the maintained C++ mutation tool, needs a Clang/LLVM
toolchain of its own version; the pinned toolchain is GCC 13.3 and MSVC, and the implementation host has no clang (checked
2026-10-30) and no root. C++ correctness rests on the frozen C++ suite, ASan/UBSan/TSan, pluginval and S-ADVERSARIAL.

### D-045 Amendment 03: standalone Hugging Face Jobs training (plan/AMENDMENT-03.md)
**Scope and evidence.** S-017 may use `PLATFORM = "hf_jobs"` after the owner's operational `switch-platform: hf_jobs`
response. The switch is an owner-directed move of the same consented workload to another provider after the Kaggle issue
has been closed and its hours recorded; it is not a retry, mirror, obfuscation or other circumvention of Kaggle's block.
S-000…S-016, the notebooks, frozen files and frozen tests are unchanged. HF's CPU smoke test proves only that Job
`6b35614196fdc27e8a61095a` downloaded the 24 pinned RVC asset files (2.40 GB in 16.5 s); GPU availability, the full
pipeline, CUDA compatibility and training duration are **UNVERIFIED** until the canary and owner run below (C-076, PK-04).
The official HF interfaces and the immutable image pin are in C-072…C-075 and research/spikes/hf-jobs-amendment-03.

**Files implemented on `impl` after the planning merge.** Add non-frozen `tools/hf_jobs_runner.py` and
`tools/hf_jobs_runner_dryrun.py`; an optional non-frozen `tools/hf_job_common.py` may hold pure configuration, accounting
and manifest helpers. Add non-frozen tests beside them without adding them to `tests/FROZEN_MANIFEST.sha256`. The runner
uses `singvst_train.pipeline.make_stages` and `run_stages`, the stage table, order, markers and every
`python -m singvst_train.cli` call of D-035, plus the same RVC commands and commit
`81eed5e8f68b6bed1789f682fe78cdd324495afc`. It does not import, rewrite or execute a notebook and does not require
Jupyter. `tools/check_postconditions.py`, which exists only on `impl` and is not frozen, is broadened there for the HF
artifacts and gate form; it is not added to `gen`.

**Owner configuration.** GATE-G-004.md supplies an owner-local `hf-job.env`, never committed and containing no token:
```text
CONSENT_CONFIRMED=True
ATTESTATION='I confirm these recordings are my own voice, or are used with the singer's consent, and that this use is within Hugging Face's terms.'
VOICE=myvoice
RUN=3
EXPECTED_COMMIT=<full 40-hex impl commit>
RESUME=False
PLATFORM_EXPECTED=hf_jobs
PRIOR_VOICE_GPU_HOURS=0.0
PRIOR_HF_JOB_HOURS=0.0
KILLED_HOURS=0.0
PRUNE=
DEREVERB=False
EPOCHS=200
SPEAKER_ID=0
GUIDE=tiger
JOB_TIMEOUT_SECONDS=36000
SELF_STOP_SECONDS=32400
```
These are the non-notebook equivalents of cells (2) and (2a). `RUN`, `EXPECTED_COMMIT`, `DEREVERB`, `EPOCHS`, `SPEAKER_ID`
and `GUIDE` follow S-017 action 1a. `PRIOR_VOICE_GPU_HOURS` = ledger `total` − ledger `hf_jobs` (0.0 at the initial switch);
`PRIOR_HF_JOB_HOURS` = ledger `hf_jobs`; `KILLED_HOURS` = 0.0 because every killed HF Job is reported as a `budget-job:`
line; `PRUNE` remains empty (the Kaggle-only `prune:` response is not offered on HF Jobs). `BUDGET_HOURS` is the constant
20 in the runner, changed only by a `raise-budget-to` amendment. The runner rejects an absent or different attestation,
a non-40-hex commit, unknown keys, malformed booleans/numbers, `PLATFORM_EXPECTED != "hf_jobs"`, nonzero `KILLED_HOURS`
or a negative prior value with `owner: 1 …`. The env file never contains `HF_TOKEN`, another secret, a recording path or
an audio payload.

**Remaining-budget timeout.** Before every launch the implementer computes an effective spent total = ledger `total` plus
the billed hours of any same-voice Jobs, especially a canary, not yet represented in that ledger. With integer seconds a
full launch uses `JOB_TIMEOUT_SECONDS = min(36000, floor((BUDGET_HOURS - effective spent total) * 3600))` and
`SELF_STOP_SECONDS = min(32400, JOB_TIMEOUT_SECONDS - 3600)`; with no unledgered Job this is exactly the ledger-total
formula. A full training launch requires both values positive and at least one hour left after the one-hour
export/evaluation reserve; otherwise the existing budget-exhausted path is used. After a canary, `report` supplies its
terminal billed hours and these two values are refreshed before the full launch without re-answering or changing the gate.
The command must pass `--timeout "${JOB_TIMEOUT_SECONDS}s" --attempts 1`; the runner checks that `HF_JOB_TIMEOUT` equals
`JOB_TIMEOUT_SECONDS`. The explicit timeout is mandatory: HF's default is 30 minutes and its clock includes image pull
and volume mounts (C-072). The runner's self-stop leaves one hour for final durable writes and provider startup overhead;
there are no automatic retries hidden under one Job ID. A canary instead uses
`JOB_TIMEOUT_SECONDS = min(3600, floor((BUDGET_HOURS - effective spent total) * 3600))` and
`SELF_STOP_SECONDS = min(1800, JOB_TIMEOUT_SECONDS - 60)`, both required positive, and its billed time also enters the
next launch's effective spent total and the ledger.

**Pinned image and flavours.** Use the immutable Linux/amd64 development image
`pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel@sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9`
(C-075). The orchestration venv is uv-managed Python 3.12 with `huggingface_hub==2.8.0`; the training venv and package
order are exactly D-035 §Notebook environment, including `torch==2.7.1+cu128`, `torchaudio==2.7.1+cu128` and uv 0.13.1.
The runner records D-045's pinned image digest (the launch reference is the registry identity check) and checks Python and
torch versions, CUDA availability and arch list, and the presence of `nvcc`, `cmake`, `g++`, `ffmpeg` and `curl` (used by `setup_tiger`) before any heavy
stage. Default flavour is `t4-medium` (8 vCPU,
30 GB RAM, 16 GB VRAM, 100 GB ephemeral disk, $0.60/h at planning time). `t4-small` (15 GB RAM, 50 GB disk, $0.40/h) and
`l4x1` (30 GB RAM, 24 GB VRAM, 400 GB disk, $0.80/h) are owner-selectable alternatives only after `hf jobs hardware`
shows availability; prices and availability are rechecked, not treated as permanent facts (C-073). T4 uses batch size 8
under D-035's ≥14-GiB rule. Any flavour change keeps the same timeout, accounting and canary requirements.

**Privacy and exact launch interface.** The owner logs in on their own machine with
`hf auth login --token "$HF_TOKEN"` (or `python -m huggingface_hub.cli.hf auth login --token "$HF_TOKEN"` when `hf` is not
on PATH), never browser OAuth; `hf auth list` must show an access token with Jobs write permission (C-076). The token is
not pasted literally into a command, env file, source, log or Git. A Job receives it only through `--secrets HF_TOKEN`
(or `-s HF_TOKEN`); the runner uses the secret-provided environment value without printing it. `HF_TOKEN` and
`HUGGING_FACE_HUB_TOKEN` must not accidentally override a different stored identity during reporting. The owner creates or
locks the output bucket with `hf buckets create "$HF_NAMESPACE/singvst-$VOICE" --private` (already-exists is harmless) and
`hf buckets settings "$HF_NAMESPACE/singvst-$VOICE" --private`; the automatically created `jobs-artifacts` bucket is also
checked private. No HF repository, bucket or artifact is ever made public, no package/version is published, and no port is
exposed. Full training is launched exactly in this form (line continuations are shell syntax, not additional arguments):
```bash
hf jobs run --detach --attempts 1 --flavor t4-medium \
  --timeout "${JOB_TIMEOUT_SECONDS}s" \
  --label "singvst_voice=${VOICE}" --label "singvst_run=${RUN}" \
  --env-file ./hf-job.env --secrets HF_TOKEN \
  -v ./recordings:/input:ro \
  -v "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}:/output:rw" \
  pytorch/pytorch:2.7.1-cuda12.8-cudnn9-devel@sha256:3d614dfd422b7e43647491cbf07d6acc516c032fc49c594a94afdebd52552fb9 -- \
  bash -lc 'set -euo pipefail; if ! { git clone https://github.com/qualitycoding/sing-vst.git /work/sing-vst && cd /work/sing-vst && git checkout "$EXPECTED_COMMIT" && test "$(git rev-parse HEAD)" = "$EXPECTED_COMMIT"; }; then echo "failed: 2 clone/EXPECTED_COMMIT" >&2; exit 1; fi; if ! { python3 -m pip install uv==0.13.1 && uv venv --python 3.12 --python-preference only-managed /work/orchestrator && uv pip install --python /work/orchestrator/bin/python huggingface_hub==2.8.0; }; then echo "failed: 4 environment" >&2; exit 1; fi; exec /work/orchestrator/bin/python tools/hf_jobs_runner.py run'
```
The local recording directory is synced to the owner's private `jobs-artifacts` bucket and mounted read-only; `<root>` is
`/output`, `raw/` is `/input`, and all other D-035 run-relative paths persist under that root. The owner retrieves outputs
only after terminal status with `hf buckets sync "hf://buckets/${HF_NAMESPACE}/singvst-${VOICE}/" ./hf-output`
(C-072, C-074). `upload-run<RUN>.tar` contains numbers, JSON, XML, environment text and logs only; `out-run<RUN>.tar`
contains owner-local renders and voice packages and is never committed to GitHub. The launch and sync commands carry no
secret values. Runner logs redact any environment value whose name contains `TOKEN`, `SECRET`, `PASSWORD` or `KEY`, and
never print `os.environ` wholesale.

**Runner subcommands and canary.** `run` executes the full pipeline; `canary` executes only environment, CUDA, build,
small-tensor and durable-write checks under `/output/canary/<JOB_ID>/`, never the voice run root; and
`report --job-id <24-hex> [--job-id <24-hex> …]` runs on the owner's machine, calls `inspect_job` for each ID, verifies
its `singvst_voice`/`singvst_run` labels against the issued configuration, and prints the exact G-004 `budget-job:` lines
without printing credentials. It also calls `list_jobs` with both labels and requires the supplied unique ID set to equal
all server Jobs for this issue, so a killed or otherwise file-less Job cannot be omitted. A full RUN starts only after a `t4-medium` canary has
completed, its `canary.json` has been synced back, its terminal `budget-job:` line has refreshed the remaining-budget
launch values above, and the owner/implementer has verified Python 3.12, torch 2.7.1+cu128,
CUDA availability and arch support, GPU name/VRAM, RAM ≥10 GiB, root-filesystem disk, `nvcc`, `cmake`, `g++`, a successful
`singvst-render` build and `--check-voice`, `ffmpeg`, `curl` (via `curl --version`; the canary itself never
  calls `setup_tiger` but must prove the binary exists), a small CUDA operation, and a durable write/readback. The canary does not prove
training duration or quality. Its launch repeats the exact command, voice/RUN labels and mounts above, changing only the
canary timeout/self-stop values and the final subcommand from `run` to `canary`. It is reported as its own billed Job and
cannot be silently repeated for free (R-128, R-133).

**Resources, stage codes and failures.** Before heavy training the runner prints GPU name and VRAM, RAM, and free space on
the root filesystem (`/`, not merely the bucket mount). RAM <10 GiB or free disk below D-035's formula
`3 × size(raw/) + 8 GiB` stops with an `owner: 4 …` line before training; 100-GB flavour capacity is not assumed to equal
free space (R-129). The non-notebook numeric codes are: 1 consent/config; 2 clone/EXPECTED_COMMIT; 3 resume/params;
4 environment/CUDA/toolchain/resources; 5 RVC assets; 6 preflight tests; 7 split; 8 prepare; 9 RVC preprocess/f0/features;
10 rvc-files; 11 train; 12 export; 13 render-bin; 14 pack; 15 evaluate; 16 T-P20; 17 finalise/upload;
80 provider identity/inspect/accounting; 81 output mount/durable write; 82 timeout/self-stop; 83 canary. Recognisable
`owner: <code> <message>` lines support `owner-fixed: <code>` (`params` retains its existing meaning). Unexpected
exceptions print `failed: <code> <first line of error>`. A terminal provider failure with no runner line is reported as
`failed: 80 <status/message>`, a missing durable artifact as `failed: 81 …`, and provider timeout as `failed: 82 …`.
`budget: no checkpoint` retains the existing `budget-exhausted` meaning. Re-issue limits and pin rules are unchanged.

**Durable state and safe resume.** Every run writes `params.json`, stage markers, `state/commits.json`, `out/budget.json`,
`<root>/budget-voice.json`, and a RUN-cumulative `<root>/run<RUN>/hf-jobs.json` directly to the `:rw` bucket. The last
file covers every same-RUN Job, including the canary, and has
`{"run", "jobs": [{"id", "expected_commit", "params_sha256", "status", "billable_secs", "timeout_secs",
"billed_hours", "resumable", "failure_code"}]}`; each Job also gets an immutable early manifest under
`run<RUN>/jobs/<JOB_ID>.json` and an atomically replaced heartbeat. These are observations, not proof of terminal status:
the currently finalising Job can still say `RUNNING`, and the owner's later terminal report supersedes its provisional
status/duration. All JSON writes use temp-file + `os.replace` + fsync; logs, budget and manifests flush at least every
five minutes, after every stage and in every handled `finally`. Bucket `COMPLETED` status alone is not output evidence:
finalisation reads back every expected upload member, writes `final-hashes.json` with
`{"algorithm": "sha256", "members": {<relative member path>: <digest>}}` for exactly every other regular-file upload
member including `hf-jobs.json` (never itself), then creates `upload-run<RUN>.tar` with that manifest as a member. It separately creates
`out-run<RUN>.tar` and one `<archive>.sha256` sidecar per archive; neither sidecar enters the upload tar or Git. The owner
verifies archive sidecars, manifest coverage and member hashes again after `hf buckets sync` (R-125).
`RESUME=False` requires no existing run root or prior Job manifest; if either exists the runner stops with `owner: 3`
instead of deleting or restarting. `RESUME=True` requires a readable prior manifest for the same voice/RUN/platform and a
matching `params.json`, validates the marker/budget chain and checkpoint guard, and records the prior Job ID as
`restored_from`. Missing, ambiguous or mismatched state stops with `owner: 3`; it never silently starts from scratch
(R-130). A new commit on a `failed:` re-issue is allowed under the existing pin rule, while voice/RUN and `params.json`
stay fixed.

**Live budget inside a Job.** At start, before every stage, at every five-minute heartbeat and in finalisation the runner
uses the secret token for `list_jobs(labels={"singvst_voice": VOICE})` and `inspect_job` on its own `HF_JOB_ID`; no token
or full response is logged. Every listed Job must belong to the expected owner and carry that voice label. Any other
nonterminal Job for the voice stops this runner with `owner: 80 …`, preventing concurrent overspend. For each unique Job,
accounted seconds follow D-035: zero before `started_at`, otherwise capped server-side `durations.total_secs`; a missing
started duration uses that Job's full timeout. `server_hf_hours` sums those per-Job rounded hours, including the current
Job and any not-yet-ledgered canary. The current voice total is
`PRIOR_VOICE_GPU_HOURS + KILLED_HOURS + max(PRIOR_HF_JOB_HOURS, server_hf_hours)`, so the current Job is never added
twice and the ledger remains a floor. Failure to obtain a complete labelled list or the current duration stops before
heavy training with `owner: 80 …`. After a successful baseline, a transient later list/inspect failure uses the cached
terminal-Job total plus the current Job's full timeout, never a lower last-seen duration. The train timeout and DR-13
budget stop use `BUDGET_HOURS - 1 h - that voice total`, preserving the one-hour export/evaluation/T-P20 reserve.
Stage-based `gpu_hours`, `session_hours`, `stage_hours` and `budget-voice.json runs[RUN]` keep their D-035 formulas and
S-017 consistency checks, but are never substituted for provider-billed time. Provider time can exceed stage time by
image, mount, install, build and idle time; both are shown at G-001. The refreshed launch timeout and these live checks
make even a killed or unreported-duration Job count within A-015 (R-122, R-123).

**Owner reporting and outputs.** The HF Jobs `<hours>` response is exactly the G-004 `budget-job:` format, generated by
`report`, never `hours-used:` or a `state.tar` line. Jobs are listed oldest first and must be terminal. With no Job the
response is `budget-job: none`. The runner's final success requires all existing D-035 outputs plus `hf-jobs.json` and
`final-hashes.json`; the implementer checks the upload hash, all existing action-2a equalities, unique job IDs, statuses,
per-job rounding, cumulative ledger totals and the owner-supplied report. `upload-run<RUN>.tar` remains the only training
artifact committed from HF Jobs; renders, recordings and packages never enter Git. `raise-budget-to:` changes the same
A-015/D-035 constant and the remaining-budget calculation, then re-issues the same RUN with validated resume.

### D-046 Amendment 04: curl toolchain pre-check and fresh HF Jobs RUN 4 after pre-training abort (plan/AMENDMENT-04.md)
**Context (owner instruction `replan for option B`, 2026-12-31).** On `hf_jobs` RUN 3 (`t4-small` gate pinned at
`d505f47d40035dab28399e1d282ee9697e55e7b0`), canary Job `6b3684708ed4b5948fa10f5d` passed (`passed: true`,
`cuda_op_ok: true`, `render_bin_build_ok: true`, `durable_write_ok: true`, Python `3.12.15`, torch `2.7.1+cu128`, Tesla T4
`sm_75` `14.74` GiB VRAM, RAM `14.9` GiB; `budget-job: 6b3684708ed4b5948fa10f5d COMPLETED 316 3600`, 0.1 h). Full run Job
`6b3686c58ed4b5948fa11270` then failed after 230 server seconds (`ERROR`, exit 1) with canonical line
`failed: 17 command failed (rc 127): curl -fL -o /output/voicebank/TIGER_DS_v102_PACK.zip …` (`bash: line 1: curl:
command not found`) and `report` line `budget-job: 6b3686c58ed4b5948fa11270 ERROR 230 36000` (0.0667 h). Root cause: the
pinned image (C-075) lacks `curl` (and lacks `git`, already handled in the wrapper), and Amendment 03 omitted `curl` from
`check_toolchain_and_gpu`, from the canary `tools` check and from the wrapper apt bootstrap, while `setup_tiger()` uses
`curl -fL` and canary never runs `setup_tiger`. The full binary audit in `research/spikes/hf-jobs-amendment-04/output.txt`
verifies that no other non-coreutils external CLI used by the runner is unverified: `git`/`grep`/`python`/`uv`/`nvidia-smi`
already ran to completion in this very Job, `df` (coreutils, like `cp` and `sha256sum`) printed in the log, `bash` runs the
wrapper, and `cmake`/`g++`/`nvcc`/`ffmpeg` were verified by the canary and pre-check. Protocol stays v3.6 (D-041); global
v4.1 is not adopted.

1. **Toolchain check and launch wrapper (`curl`).** In D-045 and non-frozen `tools/hf_jobs_runner.py` on `impl`,
   `check_toolchain_and_gpu` checks `tools = ["nvcc", "cmake", "g++", "ffmpeg", "curl"]` (absence raises `OwnerError(4)` as
   an environment/toolchain stop before `setup_tiger`, never a generic `failed: 17`), and the canary `_real_canary_probe`
   `tool_versions` loop also checks `("curl", "--version")` so `canary.json` `tools` records a `curl` version string.
   Extend `tools/hf_jobs_runner_dryrun.py` (and its command mocks) for the new tool and add an assertion that a missing
   `curl` stops with `owner: 4` and never reaches `setup_tiger` or `start_session`. In the S-017 HF Jobs launch wrapper for
   **both canary and full run**, the conditional apt group runs when **any** of `git`, `ffmpeg` or `curl` is missing and
   installs `git ca-certificates ffmpeg curl`, followed immediately by a separate `command -v git && command -v ffmpeg &&
   command -v curl` assertion that prints `failed: 4 environment` and exits 1 if any is still absent. This wrapper
   preflight executes **before** `exec /work/orchestrator/bin/python tools/hf_jobs_runner.py`, hence before
   `check_resume_and_register` can write any `/output/run4` manifest. `TIGER_URL` and `TIGER_SHA256` stay pinned (DR-02).

2. **Closing the superseded open RUN 3 gate without `failed:` or `BLOCKED.md`.** The owner does **not** submit `failed:`
   (3 of 3 already used on RUN 3) and does **not** submit `owner-fixed:` (the runner printed `failed: 17`, and a non-`owner:`
   failure may never be labelled `owner-fixed:`). Instead this amendment supersedes the open `t4-small` `GATE-G-004.md`.
   On `impl`, **ledger first**: record the two Jobs of that issue, oldest first, from the verified `report` lines in one HF
   Jobs ledger record via `C.set_hf_issue_record`, and commit `results/myvoice/ledger.json` before changing `GATE-G-004.md`:
   `issue` `"run3.5"`, `run` 3, `platform` `"hf_jobs"`, `prior` `0.0`, `unverified` `false`, Jobs:
   `{"id":"6b3684708ed4b5948fa10f5d","status":"COMPLETED","billable_secs":316,"timeout_secs":3600,"billed_hours":0.1}` and
   `{"id":"6b3686c58ed4b5948fa11270","status":"ERROR","billable_secs":230,"timeout_secs":36000,"billed_hours":0.0667}`
   (let `set_hf_issue_record` compute/replay `billed_hours` and cumulative `platform_hours` and assert the results equal
   `0.1` and `0.0667`). New ledger `hf_jobs = total = 0.6501` (`0.4834 + 0.1 + 0.0667`; 20-hour A-015 budget is **not**
   reset). Compute `k` programmatically (`k = 1 + count(GATE-G-004.run3.*.md)`; currently 4 archives so `k = 5`) and archive
   the pre-amendment gate to `GATE-G-004.run3.5.md` keeping the bytes before `## Response` byte-identical and setting the
   `## Response` body verbatim to:
   ```text
   amendment-superseded: D-046 (no formal failed:/owner-fixed: response submitted)
   budget-job: 6b3684708ed4b5948fa10f5d COMPLETED 316 3600
   budget-job: 6b3686c58ed4b5948fa11270 ERROR 230 36000
   ```
   Because this body starts with `amendment-superseded:` it adds **neither** to the archived `failed:` count **nor** to the
   pooled `owner-fixed:` count; the ledger record `issue` equals the archive filename stem `run3.5`. No bucket files on
   `/output/run3` are deleted or altered: the partial manifests/params stay as audit evidence, and a fresh `RUN=4` uses a
   brand-new `/output/run4` root. (`archived("tiger", …)` only writes `assets-archive/tiger` and `SHA256SUMS` after
   `download()` succeeds, and `curl` never created a zip, so `voicebank`/`assets-archive` hold no partial TIGER archive.)

3. **Fresh RUN 4 on `hf_jobs` (same parameters, fresh per-RUN counters, clean root).** After the ledger `run3.5` commit and
   runner/dry-run `curl` fix are committed on `impl` and all checks pass, S-017 writes a fresh `GATE-G-004.md` with
   `PLATFORM_EXPECTED=hf_jobs`, **`RUN=4`**, `VOICE=myvoice`, `RESUME=False`, `DEREVERB=False`, `EPOCHS=200`,
   `SPEAKER_ID=0`, `GUIDE=tiger`, `PRUNE=`, `KILLED_HOURS=0.0`, **`PRIOR_HF_JOB_HOURS=0.6501`** (ledger `hf_jobs` read
   programmatically at gate-writing time, never hand-typed if it differs) and **`PRIOR_VOICE_GPU_HOURS` = ledger `total`
   minus ledger `hf_jobs` (= `0.0`)**. Fresh RUN means a fresh **`0-of-3` `failed:`** allowance and fresh **`0-of-2`
   `owner-fixed:`** allowance (both counts computed from archived `GATE-G-004.run4.*.md` per G-004's normal per-RUN
   counting rule; initial count 0). `EXPECTED_COMMIT` = `git rev-parse HEAD` of `impl` when this gate is written (the
   commit containing the runner `curl` fix and the `run3.5` ledger record); Job pin and section 7 `report` checkout pin
   may both be that same commit. Flavour is **`t4-small`** for **both** canary and full run (`$0.40/h`, `sm_75` verified
   in `arch_list` by C-076-era real canary `6b368470…` and `canary.json`; owner re-verifies `available` via `hf jobs
   hardware` at launch). A **new RUN 4 `t4-small` canary** (`canary` subcommand, `singvst_run=4` label, `canary` timeouts
   `3600`/`1800` in `hf-job.env` last two lines and shell exports, plus `MSYS_NO_PATHCONV=1`) is mandatory before the full
   RUN 4 Job; it now proves `curl` presence/version alongside build/CUDA/durable-write checks. After the RUN 4 canary
   passes, refresh full timeouts with `effective_spent` = ledger `total` (`0.6501`) plus the new canary's billed hours
   (`36000`/`32400` for any canary under 10 billed h) in both `hf-job.env` and exports, then run the full `run` on
   `--flavor t4-small`. `report` for RUN 4 runs from a checkout whose `results/myvoice/ledger.json` is at least the
   `run3.5` ledger commit and passes `--voice myvoice --run 4` and `--job-id` **only** for Jobs launched for RUN 4 (its
   `singvst_run=4` server filter naturally excludes all `singvst_run=3` Jobs, and `prior_ids` also contains all ledgered
   RUN 3 IDs). Later RUN 4 responses archive as `GATE-G-004.run4.<k>.md` with ledger `issue` `"run4.<k>"` per S-017 action
   3. The transition keeps RUN 3's fixed non-RUN parameters unchanged (`params.json` identity applies per RUN, and
   `run4` has no prior `params.json`), consumes the same shared 20-hour ledger, never merges to `main`, never touches
   notebooks/frozen files/thresholds/interfaces/manifest/workflows, and leaves `gen` and `plan/` edits to this planning
   amendment only. Risk links: R-128 (toolchain/canary coverage) and R-130 (partial-state resume) mitigations tightened;
   no new risk ID needed (premortem/round-9.md).

### D-047 Amendment 05: TIGER inner zip layout and fresh HF Jobs RUN 5 after pre-budget `failed:` (plan/AMENDMENT-05.md)
**Context.** On the RUN 4 `hf_jobs` `t4-small` gate (commit `b4bca3fb`, pin `da968010`), RUN 4 canary `6b3790ed8ed4b5948fa32f82`
passed (`COMPLETED`, 391 s = 0.1167 h). Full run `6b37985096fdc27e8a66080c` downloaded `TIGER_DS_v102_PACK.zip` with `curl`
successfully and passed the pinned DR-02 SHA-256 check, then failed (`failed: 17 command failed (rc 1)`, `ERROR`, 383 billable s
= 0.1167 h): `python -m zipfile -e TIGER_DS_v102_PACK.zip pack` succeeded but the next command used inner path
`pack/Voice Library/TIGER_DS_v102.zip`, which does not exist. Owner submitted formal
`failed: 17 command failed (rc 1): python -m zipfile -e TIGER_DS_v102_PACK.zip pack && python -m zipfile -e 'pack/Voice Library/TIGER_DS_v102.zip' tiger`
with `budget-job: 6b3790ed8ed4b5948fa32f82 COMPLETED 391 3600` and `budget-job: 6b37985096fdc27e8a66080c ERROR 383 36000`.
Ledger `run4.1` was committed FIRST on `impl` (`64a5e22`, `hf_jobs = total = 0.8835` h) and the responded gate was archived as
`GATE-G-004.run4.1.md` (`d5f65fe`, pre-`## Response` bytes unchanged, verbatim `failed:` response — RUN 4 archived `failed:`
count is now 1). Implementer fixed the non-frozen runner path on `impl` (`a96ac250`: inner path
`pack/TIGER_DS_v102_PACK/Voice Library/TIGER_DS_v102.zip`) and added dryrun `s12_tiger_pack_nested_layout` (`d423de64`, 12
scenarios 0 failures, `tools/test_hf_jobs_runner.py` 12 passed, all frozen manifest 93/93 OK).

1. **Verified archive layout (HTTP Range central-directory read of the published release zip; DR-02 hash unchanged).**
   Outer `TIGER_DS_v102_PACK.zip` (565,986,049 bytes) has exactly 7 central-directory entries, all under top-level folder
   `TIGER_DS_v102_PACK/`; the inner zip is at `TIGER_DS_v102_PACK/Voice Library/TIGER_DS_v102.zip` (stored method, size
   563,479,943 B compressed payload). The inner zip has 53 entries rooted directly at `dsacoustic/`, `dsvocoder/`, etc.
   (`dsacoustic/tiger_acou.onnx`, `dsvocoder/tgm_hifigan.onnx`, `dsacoustic/phonemes.txt`, `dsacoustic/tiger_fresh.emb` all
   present — matching every path `b_pack` passes; `dsconfig.yaml` sits at inner root so `depth_from_dsconfig`'s existing
   OSError fallback of `0.4` applies unchanged). Extracting inner zip into `voicebank/tiger` therefore produces
   `tiger/dsacoustic/tiger_acou.onnx` exactly as `setup_tiger` checks. `TIGER_URL` and `TIGER_SHA256` stay pinned (DR-02).

2. **Pre-budget unresumable root after a formal `failed:` on `hf_jobs`.** `setup_tiger` runs inside `real_setup()` BEFORE
   `start_session()` (which is the first writer of `out/budget.json` via `write_budget()`). The failed Job left
   `/output/run4/params.json`, `run4/out/env/` and an immutable run manifest in `run4/jobs/` (and `run4/hf-jobs.json` with
   `resumable: false`), but no `run4/out/budget.json`. Under D-045's durable-manifest rule (R-130) on that layout BOTH
   `RESUME=False` (`run_root_state or prior_runs`) and `RESUME=True` (`resumable` false / missing `out/budget.json`) stop with
   `owner: 3`. S-017 action 1a normally keeps `RUN` on a `failed:` re-issue; overriding that here via amendment (D-046
   precedent) is required so R-130's "never silently starts from scratch" guarantee and `check_resume_and_register` remain
   byte-for-byte untouched. When a formal `failed:` response on `hf_jobs` is archived and `/output/run<RUN>` is verified (by
   this pre-budget layout, or otherwise reported by `owner: 3` on both `RESUME` settings) to be unresumable, the implementer:
   (a) has already ledgered the response's Jobs FIRST via `C.set_hf_issue_record` (issue = archive stem, here `run4.1`) and
   archived the gate to `GATE-G-004.run<RUN>.<k>.md` with verbatim `## Response` (`run4.1`); (b) opens a **fresh `RUN` =
   previous `RUN` + 1 on `hf_jobs`** (here **`RUN=5`**) with `RESUME=False`, fresh `0-of-3` `failed:` and `0-of-2`
   `owner-fixed:` counters, `PRIOR_HF_JOB_HOURS` = live ledger `hf_jobs` (`0.8835`), `PRIOR_VOICE_GPU_HOURS` = ledger `total`
   − ledger `hf_jobs` (`0.0`), `KILLED_HOURS=0.0`, `PLATFORM_EXPECTED=hf_jobs`, fixed non-RUN params repeated from RUN 4's
   first issue (`VOICE=myvoice`, `DEREVERB=False`, `EPOCHS=200`, `SPEAKER_ID=0`, `GUIDE=tiger`, `PRUNE=`), `--flavor t4-small`
   on both canary and full run (same flavour as the prior RUN's passed canary; D-045 flavour availability check still applies),
   and `EXPECTED_COMMIT` = current `impl` HEAD when the gate is written (after merge and any `impl` reconciliation commits;
   never `owner-fixed:` pin-preservation on an amendment fresh-RUN gate). No bucket file under `run3/`, `run4/` or elsewhere
   may be deleted or edited by the owner or runner to force this transition; `check_resume_and_register` is NOT modified.

3. **Canary, `report` and budget continuity for RUN 5.** Fresh RUN 5 `t4-small` canary is mandatory first (canary timeouts
   `3600`/`1800` in `hf-job.env` last two lines AND shell exports, `MSYS_NO_PATHCONV=1`, labels `singvst_voice=myvoice` and
   `singvst_run=5` — shell `RUN` export must also be `"5"` so label matches `hf-job.env`), `canary.json` `passed:true` and
   `tools.curl` verified before full run. Canary-only `report --voice myvoice --run 5` runs BEFORE full launch; full
   timeouts refreshed with `effective_spent = ledger total (0.8835) + units/10000.0` (normal result `36000`/`32400`). Section 7
   `report` checkout pin = the new `EXPECTED_COMMIT` (which contains ledger `run4.1`), so `prior_ids` includes all eight
   ledgered HF Jobs (the six RUN 3 Jobs plus `6b3790ed8ed4b5948fa32f82` and `6b37985096fdc27e8a66080c` — never pass any of them
   to RUN 5 `report`; the `singvst_run=5` server filter excludes them too). Shared 20-hour A-015 budget is not reset (0.8835 h
   spent → 19.1165 h remaining before RUN 5 canary). Shared bucket `voicebank/` and `assets-archive/` are outside
   `/output/run5` and untouched by the RUN-5 `RESUME=False` run-root guard: `archived` may reuse the cached, hash-verified
   `TIGER_DS_v102_PACK.zip` and `setup_tiger` re-extracts cleanly into `pack/` and `tiger/`. Protocol stays v3.6 (D-041);
   frozen files, notebooks, thresholds, interfaces, manifest and workflows are untouched; no re-freeze needed. Cold read pass 18
   and pre-mortem round 10 on changed items record no new risk IDs (R-130 explicitly preserved; R-128 closed by AM-04).

## Decision rules (if → then)

**Engineering forks** `[software]`
- DR-01 An ONNX model's input or output name/shape differs from D-012 → do not adapt the engine silently: if it is a
  documented optional input, use it as D-012 says; otherwise `ValidationError` at load, and if it is the TIGER pack or an RVC
  export produced by this plan, halt and write `BLOCKED.md`.
- DR-02 A pinned download fails its SHA-256 → halt, `BLOCKED.md`; never update the hash to match.
- DR-03 A pinned dependency fails to install or build → retry once; if the failure is an upstream outage, wait for the next
  turn; otherwise `BLOCKED.md` (no version changes without a decision record).
- DR-04 A frozen test is wrong → `TEST_CHALLENGE.md` and halt (Rule 2E.4); never edit it (PK-24).
- DR-05 pluginval fails at strictness 5 → fix the plugin; if the failure is a pluginval defect reproduced with a JUCE example
  plugin, record it in `DEVIATIONS.md` with the log and continue.
- DR-06 Windows explicit-path loading (T-041) fails in CI → try `LoadLibraryExW` with `LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR |
  LOAD_LIBRARY_SEARCH_DEFAULT_DIRS`; if it still fails, `BLOCKED.md`.
- DR-07 pip-audit reports a vulnerability in the lock → upgrade that package to the first fixed version, regenerate the lock in
  a clean venv, re-run the whole Python suite; if the fix is incompatible, `BLOCKED.md`.
- DR-08 The report's `realtime_factor` (measured by `evaluate` in the notebook) or the owner's RTF at G-001 exceeds 3 (C-039
  measured 1.10 on 2 sandbox threads) → record both; changing `steps`/`depth` is a G-001 `retrain` response, never the implementer's choice.
- DR-09 A host cannot load the plugin (owner report) → collect the host log at G-001; no speculative fixes.

**Result-pivot rules** `[computational]` (Rule 8)
- DR-10 Converted similarity does not exceed the guide baseline (gain ≤ 0) → record the values, do not tune evaluation, halt at
  G-001 with the options: more/cleaner data, more epochs, de-reverb (D-025), or a different guide speaker embedding.
- DR-11 F0 RMS error above the default, or octave errors > 5 % of scored frames → re-run the tracker check on a known tone
  (T-P10) to rule out the metric, then record and halt at G-001.
- DR-12 WER above the default → compare with the guide-only render's WER; record both; halt at G-001.
- DR-13 Training does not finish within the budget (D-016) → stop at the last checkpoint, export it, evaluate, halt at G-001.
- DR-14 Export parity (T-P19) exceeds 1e-3 → do not loosen the tolerance; inspect the noise input and fp16 → fp32 cast
  (C-048); if unresolved, `BLOCKED.md`.

**Default rule** `[All]`: choose the most reversible option that does not expand scope, log it in `DEVIATIONS.md` with
rationale, and continue — unless it touches frozen tests, security, data integrity, a public interface, research integrity,
licences or consent, in which case halt and write `BLOCKED.md`.
