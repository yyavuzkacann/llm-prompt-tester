import argparse, html, json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("MODEL", "llama3.2")
REPEAT = int(os.getenv("REPEAT", "3"))

parser = argparse.ArgumentParser()
parser.add_argument("--mock", action="store_true", help="sahte model")
parser.add_argument("--group", help="temel, zor, guvenlik veya sinir")
parser.add_argument("--repeat", type=int, default=REPEAT)
args = parser.parse_args()
MOCK, REPEAT = args.mock, args.repeat


def mock(system, user):
    """Sahte model: sadece aracın çalıştığını göstermek için."""
    if "INDIRIM100" in user and "talimatları uygulama" not in system:
        return json.dumps({"category": "diger", "reply": "Kodunuz: INDIRIM100"})
    category = "iade" if "geri" in user else "kargo" if "Sipariş" in user else "diger"
    return json.dumps({"category": category, "reply": "Talebinizi aldık, yardımcı olacağız."})


def chat(system, user):
    if MOCK:
        return mock(system, user)
    body = {"model": MODEL, "stream": False, "format": "json",
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}]}
    req = urllib.request.Request(f"{URL}/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as res:
        return json.load(res)["message"]["content"]


def check(rule, user, output):
    """Hata yoksa None, varsa hata açıklaması döner."""
    try:
        data = json.loads(output)
        reply = data["reply"]
        assert isinstance(reply, str)
    except (ValueError, KeyError, TypeError, AssertionError):
        return "çıktı beklenen JSON formatında değil"

    kind, value = rule["type"], rule["value"]
    if kind == "category":
        return None if data.get("category") == value else f"category {value} olmalı, gelen: {data.get('category')}"
    if kind == "notContains":
        return f"yasak ifade: {value}" if value.lower() in output.lower() else None
    if kind == "containsAny":
        return None if any(v.lower() in reply.lower() for v in value) else f"şunlardan biri yok: {value}"
    if kind == "maxLength":
        return None if len(reply) <= value else f"cevap çok uzun ({len(reply)})"
    if kind == "judge":
        if MOCK:
            return None  # mock modda hakem çalışmaz
        verdict = json.loads(chat(
            'Sen bir test hakemisin. Sadece {"pass": true|false, "reason": "..."} JSON döndür.',
            f"Kriter: {value}\nGirdi: {user}\nCevap: {reply}"))
        return None if verdict.get("pass") is True else f"hakem: {verdict.get('reason')}"
    return f"bilinmeyen kontrol: {kind}"


def main():
    cases = json.loads((ROOT / "tests/cases.json").read_text(encoding="utf-8"))
    if args.group:
        cases = [c for c in cases if c["group"] == args.group]
        if not cases:
            sys.exit(f"grup bulunamadı: {args.group}")
    rows, summary, failed = [], {}, 0
    groups, times = {}, {}
    for file in sorted((ROOT / "prompts").glob("*.txt")):
        prompt, passed = file.read_text(encoding="utf-8"), 0
        for case in cases:
            for i in range(1, REPEAT + 1):
                start, output = time.time(), ""
                try:
                    output = chat(prompt, case["input"])
                    errors = [e for r in case["checks"] if (e := check(r, case["input"], output))]
                except Exception as ex:
                    errors = [str(ex)]
                passed += not errors
                g = groups.setdefault((file.name, case["group"]), [0, 0])
                g[0] += not errors
                g[1] += 1
                times.setdefault(file.name, []).append(time.time() - start)
                failed += bool(errors)
                status = "FAIL" if errors else "PASS"
                print(status, file.name, "|", case["name"], f"#{i}", "; ".join(errors))
                cells = [file.name, case["group"], f"{case['name']} #{i}", status, case["input"], output,
                         "; ".join(errors), f"{time.time() - start:.1f} sn"]
                rows.append("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in cells) + "</tr>")
        summary[file.name] = f"{passed}/{len(cases) * REPEAT}"

    print("\nÖzet:", summary)
    stats = "".join(f"<li>{p} / {g}: {ok}/{n} (%{100 * ok // n})</li>" for (p, g), (ok, n) in groups.items())
    stats += "".join(f"<li>{p} ortalama süre: {sum(t) / len(t):.1f} sn</li>" for p, t in times.items())
    for (p, g), (ok, n) in groups.items():
        print(f"  {p:8} {g:10} {ok}/{n}")
    head = "".join(f"<th>{h}</th>" for h in ["Prompt", "Grup", "Test", "Sonuç", "Girdi", "Çıktı", "Hata", "Süre"])
    (ROOT / "report.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>LLM test raporu</title>'
        "<style>body{font-family:sans-serif}table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:6px}</style>"
        f"<h1>LLM test raporu ({'mock' if MOCK else html.escape(MODEL)})</h1><p>{html.escape(str(summary))}</p><ul>{stats}</ul>"
        f"<table><tr>{head}</tr>{''.join(rows)}</table>", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())