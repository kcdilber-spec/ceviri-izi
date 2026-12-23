import argparse
import json
import sys
from pathlib import Path

from . import VERSION, convert, report, store
from .analyze import CONTEXT_MODES, ROOT, analyze, legacy_module
from .evaluate import load_and_evaluate
from .model import ProjectError, load, validate

LEGACY = {"v01": "onceki-0.1/ceviri_izi.py", "baglam": "baglam-deneyi/baglam.py", "kartlar": "islev_kartlari.py"}

def _distinct(inputs, outputs):
    out = [Path(p).resolve() for p in outputs if p]
    if len(out) != len(set(out)) or {Path(p).resolve() for p in inputs if p} & set(out):
        raise ProjectError("Girdi, günlük ve çıktı dosyaları birbirinden farklı olmalı.")

def parser():
    ap = argparse.ArgumentParser(prog="izi.py", description="Çeviri İzi " + VERSION)
    ap.add_argument("--version", action="version", version="Çeviri İzi " + VERSION)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("analyze", help="projeyi çözümle ve rapor yaz")
    p.add_argument("project"); p.add_argument("--log"); p.add_argument("--json"); p.add_argument("--md"); p.add_argument("--html")
    p.add_argument("--csv", help="kartları tablo için CSV olarak yaz")
    p = sub.add_parser("review", help="bir karta sürümlü karar ekle")
    p.add_argument("project"); p.add_argument("log"); p.add_argument("card_id")
    p.add_argument("--reviewer", required=True); p.add_argument("--decision", required=True, choices=store.DECISIONS)
    p.add_argument("--note", required=True); p.add_argument("--effect")
    p = sub.add_parser("history", help="karar günlüğünü doğrula ve listele"); p.add_argument("log")
    p = sub.add_parser("serve", help="yerel inceleme ekranı")
    p.add_argument("project"); p.add_argument("log"); p.add_argument("--port", type=int, default=8765)
    p = sub.add_parser("import-v01", help="0.1 JSONL → proje"); p.add_argument("input"); p.add_argument("output")
    p = sub.add_parser("import-v02", help="0.2 kart JSON → proje"); p.add_argument("input"); p.add_argument("output")
    p = sub.add_parser("evaluate", help="uzman etiketli kümeyi ölç"); p.add_argument("input")
    for name, path in LEGACY.items():
        p = sub.add_parser(name, help="eski motor: " + path); p.add_argument("args", nargs=argparse.REMAINDER)
    for name in ("analyze", "review", "serve"):
        sub.choices[name].add_argument("--context-mode", choices=CONTEXT_MODES, default="onceki",
                                       help="odak | onceki (varsayılan) | butun (geriye dönük)")
    return ap

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in LEGACY:  # eski seçenekler olduğu gibi geçer
        module = legacy_module(LEGACY[argv[0]], "_izi_cli_" + argv[0])
        previous = sys.argv
        sys.argv = [str(ROOT / LEGACY[argv[0]])] + argv[1:]
        try:
            return module.main() or 0
        finally:
            sys.argv = previous
    args = parser().parse_args(argv)
    try:
        if args.cmd == "analyze":
            _distinct([args.project, args.log], [args.json, args.md, args.html, args.csv])
            project = load(args.project)
            result = analyze(project, args.context_mode)
            if args.log:
                store.attach(result, store.read(args.log))
            if args.json:
                Path(args.json).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            if args.md:
                Path(args.md).write_text(report.markdown(project, result), encoding="utf-8")
            if args.html:
                Path(args.html).write_text(report.html(project, result), encoding="utf-8")
            if args.csv:
                Path(args.csv).write_text(report.csv_text(result), encoding="utf-8-sig")
            if not (args.json or args.md or args.html or args.csv):
                print(report.markdown(project, result), end="")
            else:
                print(json.dumps({"kart": len(result["cards"]), "uyarı": result["warnings"]}, ensure_ascii=False))
        elif args.cmd == "review":
            _distinct([args.project], [args.log])
            event = store.append(args.log, analyze(load(args.project), args.context_mode), args.card_id, args.reviewer,
                                 args.decision, args.note, args.effect)
            print(json.dumps({k: event[k] for k in ("seq", "card_id", "revision", "hash")}, ensure_ascii=False))
        elif args.cmd == "history":
            events = store.read(args.log)
            for e in events:
                print(f"{e['seq']}\t{e['time']}\t{e['card_id']}\tr{e['revision']}\t{e['reviewer']}\t{e['decision']}\t{e['note']}")
            print(f"# {len(events)} kayıt, zincir tutarlı. head={events[-1]['hash'] if events else '-'}")
        elif args.cmd == "serve":
            _distinct([args.project], [args.log])
            from .server import make_server
            load(args.project); store.read(args.log)
            server = make_server(args.project, args.log, args.port, args.context_mode)
            print(f"http://127.0.0.1:{server.server_address[1]}/  (durdurmak için Ctrl+C)", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                server.server_close()
        elif args.cmd in ("import-v01", "import-v02"):
            _distinct([args.input], [args.output])
            text = Path(args.input).read_text(encoding="utf-8")
            if args.cmd == "import-v01":
                rows = [json.loads(x) for x in text.split("\n") if x.strip()]
                data = convert.from_v01(rows, Path(args.input).stem)
            else:
                data = convert.from_v02(json.loads(text))
            validate(data)
            Path(args.output).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(args.output)
        elif args.cmd == "evaluate":
            print(json.dumps(load_and_evaluate(args.input), ensure_ascii=False, indent=2))
    except (ProjectError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return 2
    return 0
