// S-ADVERSARIAL C++ boundary probes (run against ASan+UBSan build of core under timeout 600).
#include <atomic>
#include <chrono>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <functional>
#include <iostream>
#include <numeric>
#include <random>
#include <sstream>
#include <string>
#include <thread>
#include <typeinfo>
#include <vector>
#include "singvst/engine.hpp"
#include "singvst/errors.hpp"
#include "singvst/lyrics.hpp"
#include "singvst/midifile.hpp"
#include "singvst/ort_runtime.hpp"
#include "singvst/playback.hpp"
#include "singvst/synthesis.hpp"
#include "singvst/take_cache.hpp"
#include "singvst/voice.hpp"

using namespace singvst;
namespace fs = std::filesystem;

static fs::path R, W;
static std::string ORT_LIB, DUMMY_SO;

static std::string readFile(const fs::path& p)
{
    std::ifstream f(p, std::ios::binary);
    std::ostringstream ss; ss << f.rdbuf();
    return ss.str();
}
static std::string hexOf(const std::string& s)
{
    std::ostringstream os; os << "0x" << std::hex << std::hash<std::string>{}(s); return os.str();
}
static void run(const std::string& label, const std::function<std::string()>& fn)
{
    const auto t0 = std::chrono::steady_clock::now();
    const auto ms = [&] { return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - t0).count(); };
    try { const std::string out = fn(); std::cout << label << " -> RETURNED " << out << " (" << ms() << " ms)\n"; }
    catch (const ParseError& e) { std::cout << label << " -> ParseError(pos=" << e.position << "): " << e.what() << " (" << ms() << " ms)\n"; }
    catch (const ValidationError& e) { std::cout << label << " -> ValidationError: " << e.what() << " (" << ms() << " ms)\n"; }
    catch (const Cancelled& e) { std::cout << label << " -> Cancelled: " << e.what() << " (" << ms() << " ms)\n"; }
    catch (const std::exception& e) { std::cout << label << " -> OTHER-EXCEPTION " << typeid(e).name() << ": " << e.what() << "\n"; }
    catch (...) { std::cout << label << " -> NON-STD-EXCEPTION\n"; }
}
static std::string be32(std::uint32_t n) { return { (char)(n >> 24), (char)(n >> 16), (char)(n >> 8), (char)n }; }
static std::string varlen(std::uint32_t v)
{
    std::string s(1, (char)(v & 0x7F));
    while (v >>= 7) s.insert(s.begin(), (char)(0x80 | (v & 0x7F)));
    return s;
}
static std::string smf(std::string body)
{
    body += std::string("\x00\xFF\x2F\x00", 4);
    return std::string("MThd\0\0\0\x06\0\0\0\x01\x01\xE0", 14) + "MTrk" + be32((std::uint32_t)body.size()) + body;
}
static std::string manyNotes(int n)
{
    std::string body;
    for (int i = 0; i < n; ++i) body += varlen(0) + "\x90\x3C\x40" + varlen(48) + std::string("\x80\x3C\x00", 3);
    return smf(body);
}
static std::string lateNote(std::uint32_t endBeat)
{
    return smf(varlen((endBeat - 1) * 480u) + "\x90\x3E\x40" + varlen(480) + std::string("\x80\x3E\x00", 3));
}
static std::string replaceField(const std::string& text, const std::string& key, const std::string& rawVal)
{
    const auto k = text.find("\"" + key + "\"");
    if (k == std::string::npos) return text;
    const auto c = text.find(':', k);
    auto a = c + 1;
    while (a < text.size() && text[a] == ' ') ++a;
    std::size_t b = a;
    if (b < text.size() && text[b] == '"') { ++b; b = text.find('"', b); ++b; }
    else { while (b < text.size() && (isdigit((unsigned char)text[b]) || text[b] == '-')) ++b; }
    return text.substr(0, a) + rawVal + text.substr(b);
}
static VoiceManifest legacyManifest()
{
    VoiceManifest m; m.name = "fixture"; m.consent = "fixture"; m.guideLicence = "fixture";
    m.guide.steps = 20; m.guide.depth = 0.4;
    m.guide.files = { { "acoustic", "acoustic_legacy.onnx" }, { "vocoder", "vocoder.onnx" }, { "phonemes", "phonemes.txt" }, { "speaker", "speaker.emb" } };
    return m;
}
static fs::path copyPkg(const std::string& tag)
{
    fs::path dst = W / ("pkg-" + tag);
    fs::remove_all(dst);
    fs::copy(R / "tests" / "fixtures" / "voice-ca", dst, fs::copy_options::recursive);
    return dst;
}

int main(int argc, char** argv)
{
    if (argc < 6) { std::cerr << "args required\n"; return 2; }
    const std::string c = argv[1];
    R = argv[2]; W = argv[3]; ORT_LIB = argv[4]; DUMMY_SO = argv[5];
    fs::create_directories(W);
    std::cout << "CASE " << c << " repo=\"" << R.string() << "\" work=\"" << W.string() << "\"\n";

    if (c == "lyrics") {
        run("plain lyric + extend + bracket phone", [] { return std::to_string(parseLyrics("la + [a]").size()) + " tokens"; });
        run("unclosed bracket", [] { parseLyrics("la [a"); return std::string("no throw"); });
        run("nested bracket", [] { parseLyrics("la [[a]"); return std::string("no throw"); });
        run("lone close bracket", [] { parseLyrics("la ]"); return std::string("no throw"); });
        run("embedded NUL byte", [] { return std::to_string(parseLyrics(std::string("la\0[a]", 6)).size()); });
        run("invalid UTF-8 bytes 0xff 0xfe", [] { return std::to_string(parseLyrics(std::string("\xff\xfe", 2)).size()); });
        run("CRLF + tabs + control chars", [] { return std::to_string(parseLyrics("la\r\n\tla\x01").size()); });
        run("2 MB single syllable token", [] { return std::to_string(parseLyrics(std::string(2 * 1024 * 1024, 'a')).size()); });
        run("100000 '+' extend tokens", [] { std::string s; for (int i = 0; i < 100000; ++i) s += "+ "; return std::to_string(parseLyrics(s).size()); });
    } else if (c == "lyrics_deep") {
        run("200000 open brackets", [] { parseLyrics(std::string(200000, '[')); return std::string("no throw"); });
    } else if (c == "midi") {
        run("fixture lyrics.mid", [&] { return std::to_string(importMidi(readFile(R / "tests/fixtures/lyrics.mid")).notes.size()) + " notes"; });
        run("truncated 10-byte header", [] { importMidi(std::string("MThd\0\0\0\x06\0\0", 10)); return std::string("no throw"); });
        run("track chunk length 0xffffffff with 4 data bytes", [] { std::string s = std::string("MThd\0\0\0\x06\0\0\0\x01\x01\xE0", 14) + "MTrk\xff\xff\xff\xff\x90\x3C\x40"; importMidi(s); return std::string("no throw"); });
        run("running status first without status byte", [] { importMidi(smf("\x3C\x40" + varlen(10) + "\x80\x3C\x00")); return std::string("no throw"); });
        run("format 2 SMF rejected", [&] { importMidi(readFile(R / "tests/fixtures/format2.mid")); return std::string("no throw"); });
        run("SMPTE time division SMF rejected or handled", [&] { return std::to_string(importMidi(readFile(R / "tests/fixtures/smpte.mid")).notes.size()) + " notes"; });
        run("5000 notes (at limit)", [] { return std::to_string(importMidi(manyNotes(5000)).notes.size()) + " notes"; });
        run("5001 notes exceeds 5000-note limit", [] { importMidi(manyNotes(5001)); return std::string("no throw"); });
        run("note ending at 900.5 s exceeds 900 s limit", [] { importMidi(lateNote(1801)); return std::string("no throw"); });
        run("varlen meta length huge but truncated", [] { importMidi(smf(std::string("\x00\xff\x01\xff\xff\xff\xff\x7f", 9))); return std::string("no throw"); });
        const std::string base = readFile(R / "tests/fixtures/lyrics.mid");
        int nonVal = 0, ok = 0, val = 0;
        std::mt19937 rng(42);
        for (int i = 0; i < 300; ++i) {
            std::string m = base;
            for (int k = 0; k < 4; ++k) m[rng() % m.size()] = (char)(rng() % 256);
            try { (void)importMidi(m); ++ok; } catch (const ValidationError&) { ++val; } catch (...) { ++nonVal; }
        }
        std::cout << "300 seeded fuzz mutations: accepted=" << ok << " ValidationError=" << val
                  << " non-ValidationError std::exception count = " << nonVal << "\n";
    } else if (c == "voice") {
        const std::string base = readFile(R / "tests/fixtures/voice-ca/manifest.json");
        const fs::path pkgDir = R / "tests" / "fixtures" / "voice-ca";
        run("baseline validatePackage", [&] { validatePackage(pkgDir, parseManifest(base)); return std::string("package valid"); });
        for (auto p : { std::string("../escape.onnx"), std::string("/etc/passwd"), std::string("guide\\a.onnx"),
                       std::string("guide//a.onnx"), std::string("./guide/acoustic_ca.onnx"), std::string("caf\xc3\xa9.onnx") }) {
            run("path variant " + p, [&] { auto m = parseManifest(base); m.guide.files["acoustic"] = p; validatePackage(pkgDir, m); return std::string("accepted"); });
        }
        run("empty consent parseManifest", [&] { parseManifest(replaceField(base, "consent", "\"\"")); return std::string("accepted"); });
        run("format_version 2 parseManifest", [&] { parseManifest(replaceField(base, "format_version", "2")); return std::string("accepted"); });
        {
            auto d = copyPkg("corrupt"); fs::path f = d / "guide/languages.json"; std::string s = readFile(f); s[0] ^= 1; { std::ofstream o(f, std::ios::binary); o << s; }
            run("1-bit corruption languages.json", [&] { validatePackage(d, parseManifest(base)); return std::string("accepted"); });
        }
        {
            auto d = copyPkg("trunc"); fs::resize_file(d / "guide/vocoder.onnx", 128);
            run("truncated vocoder file", [&] { validatePackage(d, parseManifest(base)); return std::string("accepted"); });
        }
        {
            auto d = copyPkg("link1"); fs::path f = d / "guide/phonemes.json"; fs::remove(f); std::error_code ec; fs::create_symlink("/etc/passwd", f, ec);
            run("symlink to /etc/passwd", [&] { validatePackage(d, parseManifest(base)); return std::string("accepted"); });
        }
        {
            auto d = copyPkg("link2"); fs::path ext = W / "external-identical.json"; { std::ofstream o(ext, std::ios::binary); o << readFile(d / "guide/phonemes.json"); }
            fs::path f = d / "guide/phonemes.json"; fs::remove(f); std::error_code ec; fs::create_symlink(fs::absolute(ext), f, ec);
            run("symlink to identical external content", [&] { validatePackage(d, parseManifest(base)); return std::string("accepted"); });
        }
        run("maxFileBytes=1000 limit", [&] { validatePackage(pkgDir, parseManifest(base), 1000); return std::string("accepted"); });
    } else if (c == "voice_deep") {
        const std::string base = readFile(R / "tests/fixtures/voice-ca/manifest.json");
        const auto pos = base.rfind('}');
        const std::string s = base.substr(0, pos) + ",\"extra\":" + std::string(30000, '[') + "1" + std::string(30000, ']') + base.substr(pos);
        run("parseManifest 30000-deep nested unknown array field", [&] { parseManifest(s); return std::string("accepted"); });
        run("parseManifest 30000-deep root brackets", [&] { parseManifest(std::string(30000, '[') + std::string(30000, ']')); return std::string("accepted"); });
    } else if (c == "jsonstate") {
        run("empty object {}", [] { pluginStateFromJson("{}"); return std::string("ok"); });
        run("non-object []", [] { pluginStateFromJson("[]"); return std::string("ok"); });
        run("version 2 state", [] { PluginState s; s.lyrics = "la"; pluginStateFromJson(replaceField(toJson(s), "version", "2")); return std::string("ok"); });
        run("wrong field type lyrics=42", [] { PluginState s; s.lyrics = "la"; pluginStateFromJson(replaceField(toJson(s), "lyrics", "42")); return std::string("ok"); });
        run("lone surrogate \\ud800 in lyrics", [] { pluginStateFromJson("{\"version\":1,\"lyrics\":\"\\ud800\"}"); return std::string("ok"); });
        run("100000 notes resource input", [] { PluginState s; for (int i = 0; i < 100000; ++i) s.notes.push_back({ (double)i, (double)i + 0.5, 60 }); return std::to_string(pluginStateFromJson(toJson(s)).notes.size()) + " notes parsed"; });
        run("negative seed into uint64 field", [] { PluginState s; pluginStateFromJson(replaceField(toJson(s), "seed", "-1")); auto r = pluginStateFromJson(replaceField(toJson(s), "seed", "-1")); return "seed=" + std::to_string(r.params.seed); });
    } else if (c == "jsonstate_deep") {
        run("pluginStateFromJson 50000-deep nested brackets", [] { pluginStateFromJson(std::string(50000, '[') + std::string(50000, ']')); return std::string("ok"); });
    } else if (c == "takecache") {
        const fs::path dir = W / "takes";
        fs::create_directories(dir);
        RenderedTake t; t.sampleRate = 48000; t.samples = { 0.1f, -0.2f, 0.3f }; t.contentHash = 111;
        run("storeTake + loadTake baseline", [&] { bool st = storeTake(dir, t); auto l = loadTake(dir, 111); return std::string(st && l ? "stored and loaded" : "failed"); });
        run("bad magic byte -> miss without throw", [&] { RenderedTake u = t; u.contentHash = 222; storeTake(dir, u); auto p = dir / takeFileName(222); std::fstream f(p, std::ios::in | std::ios::out | std::ios::binary); char bad = 'X'; f.seekp(0); f.write(&bad, 1); f.close(); return loadTake(dir, 222) ? std::string("HIT") : std::string("miss"); });
        run("truncated payload -> miss without throw", [&] { RenderedTake u = t; u.contentHash = 333; storeTake(dir, u); fs::resize_file(dir / takeFileName(333), 8); return loadTake(dir, 333) ? std::string("HIT") : std::string("miss"); });
        run("all 0xff header n=UINT64_MAX overflow probe -> miss without throw", [&] { RenderedTake u = t; u.contentHash = 444; storeTake(dir, u); std::ofstream o(dir / takeFileName(444), std::ios::binary | std::ios::trunc); std::string ff(64, (char)0xff); o.write(ff.data(), ff.size()); o.close(); return loadTake(dir, 444) ? std::string("HIT") : std::string("miss"); });
        run("wrong requested contentHash lookup", [&] { return loadTake(dir, 999999) ? std::string("HIT") : std::string("miss"); });
        run("nonexistent cache dir lookup", [&] { return loadTake(W / "no-such-cache", 111) ? std::string("HIT") : std::string("miss"); });
    } else if (c == "ortlib") {
        run("loadOrtRuntime nonexistent path", [] { loadOrtRuntime("/nonexistent/libonnxruntime.so"); return std::string("loaded"); });
        run("loadOrtRuntime /etc/passwd (not a library)", [] { loadOrtRuntime("/etc/passwd"); return std::string("loaded"); });
        run("loadOrtRuntime valid .so without OrtGetApiBase export", [&] { loadOrtRuntime(DUMMY_SO); return std::string("loaded"); });
    } else if (c == "onnx") {
        loadOrtRuntime(ORT_LIB);
        const fs::path fx = R / "tests" / "fixtures" / "onnx";
        run("baseline GuideEngine::load fixture models", [&] { auto g = GuideEngine::load(legacyManifest(), fx); return "loaded sr=" + std::to_string(g->sampleRate()); });
        {
            auto m = legacyManifest(); m.guide.files["acoustic"] = "acoustic_external.onnx";
            run("GuideEngine::load external-data acoustic model", [&] { auto g = GuideEngine::load(m, W / "onnx"); return std::string("loaded"); });
        }
        {
            auto m = legacyManifest(); m.guide.files["acoustic"] = "absurd.onnx";
            run("GuideEngine::load absurd-dim input model", [&] { auto g = GuideEngine::load(m, W / "onnx"); return "LOADED absurd model sr=" + std::to_string(g->sampleRate()); });
        }
        {
            auto m = legacyManifest(); m.guide.files["acoustic"] = "corrupt.onnx";
            run("GuideEngine::load corrupt.onnx as acoustic", [&] { auto g = GuideEngine::load(m, fx); return std::string("loaded"); });
        }
        {
            auto m = legacyManifest(); m.guide.files["acoustic"] = "../onnx/corrupt.onnx";
            run("GuideEngine::load acoustic path '../onnx/corrupt.onnx'", [&] { auto g = GuideEngine::load(m, fx); return std::string("loaded"); });
        }
    } else if (c == "cancel") {
        loadOrtRuntime(ORT_LIB);
        auto g = GuideEngine::load(legacyManifest(), R / "tests" / "fixtures" / "onnx");
        std::vector<PhonemeSpan> spans { { "aa", 0.0, 0.5 } };
        auto durs = spansToFrameDurations(spans, (double)g->sampleRate() / g->hopSize());
        std::vector<float> f0;
        f0.assign((size_t)std::accumulate(durs.begin(), durs.end(), (long long)0), 220.0f);
        std::atomic<bool> flag { true };
        int cancelled = 0; const auto t0 = std::chrono::steady_clock::now();
        for (int i = 0; i < 20; ++i) { try { (void)g->render(spans, f0, flag); } catch (const Cancelled&) { ++cancelled; } }
        std::cout << "20 pre-cancelled render calls under storm: cancelled=" << cancelled << "/20 in "
                  << std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - t0).count() << " ms total\n";
        TakeSlot slot;
        std::thread writer([&] { for (int i = 0; i < 20000; ++i) { auto t = std::make_unique<RenderedTake>(); t->contentHash = (uint64_t)i; t->samples = { 0.5f }; slot.publish(std::move(t)); } });
        size_t reads = 0;
        for (int i = 0; i < 200000; ++i) { const RenderedTake* p = slot.acquire(); if (p) ++reads; slot.release(); }
        writer.join();
        const RenderedTake* lastP = slot.acquire(); const size_t lastSeen = lastP ? 1 : 0; slot.release(); slot.collect();
        std::cout << "TakeSlot concurrent publish/acquire/release stress completed (reads observing a take = " << reads << ", final current non-null = " << lastSeen << ")\n";
    } else {
        std::cerr << "unknown case " << c << "\n"; return 2;
    }
    std::cout << "CASE-DONE " << c << "\n";
    return 0;
}
