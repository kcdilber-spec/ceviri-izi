"""Yalnız ekleyen, özet zincirli yerel karar günlüğü.

Zincir, ara kayıtlardaki değişiklik ve silmeyi ortaya çıkarır. Günlüğün
sonundan silmeyi ya da zincirin baştan yeniden yazılmasını engellemez; baş
özeti (head) ayrıca saklanırsa bunlar da fark edilir.
"""
import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .model import EFFECTS, ProjectError, digest

try:
    import fcntl
except ImportError:  # pragma: no cover - POSIX dışı
    fcntl = None

DECISIONS = ("tercih_savunulabilir", "sorun", "kanıt_yetersiz", "yanlış_alarm")

def read(path):
    path = Path(path)
    if not path.exists():
        return []
    events, previous = [], ""
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
            body = {k: v for k, v in event.items() if k != "hash"}
            ok = (event["prev_hash"] == previous and event["hash"] == digest(body)
                  and event["seq"] == len(events) + 1)
        except (json.JSONDecodeError, KeyError, TypeError, AttributeError):
            ok = False
        if not ok:
            raise ProjectError(f"Karar günlüğü bozulmuş (satır {number}); yeni kayıt eklenmedi.")
        previous = event["hash"]
        events.append(event)
    return events

@contextmanager
def _locked(path):
    if fcntl is None:
        yield
        return
    with open(str(path) + ".lock", "a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)

def append(path, result, card_id, reviewer, decision, note, effect=None):
    """Karar yalnız güncel çözümlemede bulunan bir karta yazılır."""
    if decision not in DECISIONS:
        raise ProjectError("Bilinmeyen karar: " + str(decision))
    if effect and effect not in EFFECTS:
        raise ProjectError("Bilinmeyen etki: " + effect)
    if not reviewer.strip() or not note.strip():
        raise ProjectError("İnceleyen adı ve gerekçe gerekli.")
    matches = [c for c in result["cards"] if c["card_id"] == card_id]
    if len(matches) != 1:
        raise ProjectError("Kart güncel metinde yok (belge veya kural değişmiş olabilir): " + card_id)
    card = matches[0]
    path = Path(path)
    with _locked(path):
        events = read(path)
        event = {"seq": len(events) + 1, "card_id": card_id, "lineage": card["lineage"],
                 "project_id": result["project_id"], "project_digest": result["project_digest"],
                 "reviewer": reviewer.strip(), "decision": decision, "effect": effect or "",
                 "note": note.strip(), "time": datetime.now(timezone.utc).isoformat(),
                 "revision": 1 + sum(e["card_id"] == card_id for e in events),
                 "card_snapshot": card, "prev_hash": events[-1]["hash"] if events else ""}
        event["hash"] = digest(event)
        data = (json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8")
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            if os.write(fd, data) != len(data):
                raise ProjectError("Karar tam yazılamadı.")
            os.fsync(fd)
        finally:
            os.close(fd)
    return event

def attach(result, events):
    """Güncel kartlara geçmiş ekler; eski metne ait kararları taşımadan listeler."""
    current = {c["card_id"] for c in result["cards"]}
    for card in result["cards"]:
        card["history"] = [{k: e[k] for k in ("seq", "revision", "reviewer", "decision", "effect", "note", "time")}
                           for e in events if e["card_id"] == card["card_id"]]
        card["prior_decisions_not_carried"] = sum(
            e["lineage"] == card["lineage"] and e["card_id"] != card["card_id"]
            and e["project_id"] == result["project_id"] for e in events)
    result["stale_decisions"] = [
        {k: e[k] for k in ("seq", "card_id", "reviewer", "decision", "note", "time")}
        for e in events if e["project_id"] == result["project_id"] and e["card_id"] not in current]
    result["log_head"] = events[-1]["hash"] if events else ""
    return result
