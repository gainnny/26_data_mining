"""Collect AOP-Wiki event, KER, and prototypical stressor data for selected AOPs.

Source: official per-AOP XML endpoint https://aopwiki.org/aops/{id}.xml
Run from any directory: python data/collect_aop.py
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://aopwiki.org/aops/{aop_id}.xml"
AOP_IDS = (12, 13, 48, 17)
NS = {"a": "http://www.aopkb.org/aop-xml"}
DATE = dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def val(node: ET.Element | None, path: str, default: str = "") -> str:
    if node is None:
        return default
    child = node.find(path, NS)
    return " ".join("".join(child.itertext()).split()) if child is not None else default


def text(node: ET.Element | None) -> str:
    return " ".join("".join(node.itertext()).split()) if node is not None else ""


def rows_for(aop_id: int, root: ET.Element):
    aop = root.find("a:aop", NS)
    if aop is None:
        raise ValueError(f"No <aop> metadata in XML for AOP {aop_id}")
    metadata = {
        "aop_id": aop_id,
        "aop_title": val(aop, "a:title"),
        "aop_short_name": val(aop, "a:short-name"),
        "aop_status": val(aop, "a:status/a:oecd-status"),
        "aop_abstract": val(aop, "a:abstract"),
        "aop_wiki_url": f"https://aopwiki.org/aops/{aop_id}",
    }
    events = []
    for kind, path in (("MIE", "a:molecular-initiating-event"),
                       ("KE", "a:key-events/a:key-event"),
                       ("AO", "a:adverse-outcome")):
        for ref in aop.findall(path, NS):
            event_uuid = ref.get("key-event-id", "")
            node = next((e for e in root.findall("a:key-event", NS) if e.get("id") == event_uuid), None)
            title = val(node, "a:title") or text(ref)
            wiki_id = ""
            if node is not None:
                match = re.search(r"/events/(\d+)", val(node, "a:description"))
                wiki_id = match.group(1) if match else ""
            events.append({**metadata, "event_type": kind, "event_uuid": event_uuid,
                           "event_id": wiki_id, "event_name": title,
                           "short_name": val(node, "a:short-name"),
                           "biological_organization_level": val(node, "a:biological-organization-level"),
                           "description": val(node, "a:description"),
                           "measurement_methodology": val(node, "a:measurement-methodology"),
                           "source_url": f"https://aopwiki.org/events/{wiki_id}" if wiki_id else "",
                           "retrieved_at": DATE})

    kers = []
    event_names = {e.get("id", ""): val(e, "a:title") for e in root.findall("a:key-event", NS)}
    for rel in aop.findall("a:key-event-relationships/a:relationship", NS):
        rid = rel.get("id", "")
        node = next((e for e in root.findall("a:key-event-relationship", NS) if e.get("id") == rid), None)
        title = node.find("a:title", NS) if node is not None else None
        up = title.findtext("a:upstream-id", default="", namespaces=NS) if title is not None else ""
        down = title.findtext("a:downstream-id", default="", namespaces=NS) if title is not None else ""
        weight = node.find("a:weight-of-evidence/a:value", NS) if node is not None else None
        woe = text(weight) or val(rel, "a:evidence")
        level = ("High" if re.search(r"\bhigh\b", woe, re.I) else
                 "Moderate" if re.search(r"\bmoderate\b", woe, re.I) else
                 "Low" if re.search(r"\blow\b", woe, re.I) else "Not specified")
        kers.append({**metadata, "ker_uuid": rid, "relationship_number": "",
                     "upstream_event_uuid": up, "downstream_event_uuid": down,
                     "upstream_event_name": event_names.get(up, ""),
                     "downstream_event_name": event_names.get(down, ""),
                     "direction": "upstream→downstream" if up and down else "",
                     "weight_of_evidence": level,
                     "biological_plausibility": val(node, "a:weight-of-evidence/a:biological-plausibility"),
                     "empirical_support": val(node, "a:weight-of-evidence/a:emperical-support-linkage"),
                     "description": val(node, "a:description"), "source_url": metadata["aop_wiki_url"],
                     "retrieved_at": DATE})

    stressors = []
    for ref in aop.findall("a:aop-stressors/a:aop-stressor", NS):
        sid = ref.get("stressor-id", "")
        node = next((e for e in root.findall("a:stressor", NS) if e.get("id") == sid), None)
        stressors.append({**metadata, "stressor_uuid": sid, "stressor_name": val(node, "a:name"),
                          "evidence": val(ref, "a:evidence"),
                          "description": val(node, "a:description"),
                          "exposure_characterization": val(node, "a:exposure-characterization"),
                          "source_url": metadata["aop_wiki_url"], "retrieved_at": DATE})
    return events, kers, stressors, metadata


def resolve_relationship_numbers(session: requests.Session, aop_id: int, kers: list[dict], ker_rows):
    """Resolve XML UUID links against the official flat KER download."""
    aop_json_response = session.get(f"https://aopwiki.org/aops/{aop_id}.json", timeout=45)
    aop_json_response.raise_for_status()
    aop_json = aop_json_response.json()
    name_to_id = {}
    for collection in ("aop_mies", "aop_kes", "aop_aos"):
        for event in aop_json.get(collection, []):
            name_to_id[event.get("event", "").strip().casefold()] = str(event.get("event_id", ""))
    by_pair = {}
    for fields in ker_rows:
        if len(fields) < 6 or fields[0] != f"Aop:{aop_id}":
            continue
        upstream = fields[1].removeprefix("Event:")
        downstream = fields[2].removeprefix("Event:")
        relationship_id = fields[3].removeprefix("Relationship:")
        evidence_code = fields[5].strip() if len(fields) > 5 else ""
        evidence = {"1": "High", "2": "Moderate", "3": "Low", "5": "Not specified"}.get(evidence_code, "Not specified")
        by_pair[(upstream, downstream)] = (relationship_id, evidence)
    for row in kers:
        pair = (name_to_id.get(row.get("upstream_event_name", "").strip().casefold(), ""),
                name_to_id.get(row.get("downstream_event_name", "").strip().casefold(), ""))
        if pair in by_pair:
            relationship_id, evidence = by_pair[pair]
            row["relationship_number"] = relationship_id
            row["weight_of_evidence"] = evidence
            row["source_url"] = f"https://aopwiki.org/relationships/{relationship_id}"


def write_csv(path: Path, rows: list[dict]):
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main():
    session = requests.Session()
    session.headers["User-Agent"] = "AOP-Psychotropic-Interaction-Course-Project/1.0 (research data collection)"
    tsv_url = "https://aopwiki.org/downloads/aop_ke_ker.tsv"
    tsv_response = session.get(tsv_url, timeout=90)
    tsv_response.raise_for_status()
    ker_rows = list(csv.reader(io.StringIO(tsv_response.text), delimiter="\t"))
    all_events, all_kers, all_stressors, summaries, failures = [], [], [], [], []
    for aop_id in AOP_IDS:
        url = BASE.format(aop_id=aop_id)
        try:
            response = session.get(url, timeout=60)
            response.raise_for_status()
            root = ET.fromstring(response.content)
            ev, kr, st, metadata = rows_for(aop_id, root)
            resolve_relationship_numbers(session, aop_id, kr, ker_rows)
            all_events.extend(ev); all_kers.extend(kr); all_stressors.extend(st); summaries.append(metadata)
            print(f"AOP {aop_id}: events={len(ev)}, KERs={len(kr)}, stressors={len(st)} ({url})")
        except Exception as exc:
            failures.append(f"AOP {aop_id}: {type(exc).__name__}: {exc}")
        time.sleep(0.5)
    # XML uses UUIDs, while AOP-Wiki's official event JSON endpoint exposes
    # the numeric event IDs. Resolve the four project-critical nodes by title.
    for event_id in (381, 385, 386, 341):
        url = f"https://aopwiki.org/events/{event_id}.json"
        try:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            record = response.json()
            target = " ".join(record.get("title", "").split()).casefold()
            for row in all_events:
                if " ".join(row["event_name"].split()).casefold() == target:
                    row["event_id"] = event_id
                    row["source_url"] = url
        except Exception as exc:
            failures.append(f"Event {event_id}: {type(exc).__name__}: {exc}")
    (ROOT / "data").mkdir(exist_ok=True)
    write_csv(ROOT / "data/aop_events.csv", all_events)
    write_csv(ROOT / "data/aop_kers.csv", all_kers)
    write_csv(ROOT / "data/aop_stressors.csv", all_stressors)
    key_events = {str(i) for i in (381, 385, 386, 341)}
    found = {str(r["event_id"]) for r in all_events if r["event_id"]}
    log = ROOT / "experiment/attempt_log.md"
    with log.open("a", encoding="utf-8") as f:
        f.write(f"\n## AOP-Wiki 수집 ({DATE})\n\n")
        f.write("- 공식 동적 XML 조회 출처: `https://aopwiki.org/aops/{12,13,48,17}.xml` (각 AOP 별 URL 사용)\n")
        f.write("- 공식 다운로드 안내: `https://aopwiki.org/info_pages/5`; KER 번호·방향·evidence code는 공식 `https://aopwiki.org/downloads/aop_ke_ker.tsv`에서 확인하고 AOP JSON의 이벤트 ID와 UUID를 연결.\n")
        f.write(f"- 출력: data/aop_events.csv ({len(all_events)}행), data/aop_kers.csv ({len(all_kers)}행), data/aop_stressors.csv ({len(all_stressors)}행)\n")
        f.write(f"- 확인 대상 KE/AO 번호(381, 385, 386, 341) 중 event_id에서 확인된 번호: {', '.join(sorted(key_events & found)) or '없음'}. XML의 UUID와 공식 `/events/{{id}}.json` 제목을 대조해 숫자 ID를 보완함; 나머지 이벤트는 numeric ID가 공란일 수 있음.\n")
        specified = sum(r.get("weight_of_evidence") in {"High", "Moderate", "Low"} for r in all_kers)
        resolved = sum(bool(r.get("relationship_number")) for r in all_kers)
        f.write(f"- KER 숫자 관계 번호 연결: {resolved}/{len(all_kers)}. 공식 TSV의 evidence code를 공식 매핑(1=High, 2=Moderate, 3=Low, 5=Not Specified)으로 변환; 명시된 등급 {specified}/{len(all_kers)}건, code 5 또는 미기재만 `Not specified`. TSV의 상·하위 이벤트 ID를 AOP JSON 이벤트 ID와 대조해 방향을 연결.\n")
        if failures:
            f.write("- 수집 오류: " + "; ".join(failures) + "\n")
        if len(summaries) != len(AOP_IDS):
            f.write(f"- 일부 AOP 응답 실패: {len(summaries)}/{len(AOP_IDS)}개 수집 성공.\n")
    if failures:
        print("Failures:", *failures, sep="\n", file=sys.stderr)
        return 1
    print(f"Wrote {len(all_events)} events, {len(all_kers)} KERs, {len(all_stressors)} stressors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
