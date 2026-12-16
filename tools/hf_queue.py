"""Cola de modelos de Hugging Face: descarga -> prueba de humo -> barrido completo -> (archivo) -> borrado.

Uso (desde la raíz del repo):
    uv run python tools/hf_queue.py status              # estado de cada entrada de hf_queue.yaml
    uv run python tools/hf_queue.py run [--only ID,...] [--limit N] [--dry-run]

Para cada entrada pendiente, de más reciente a más antigua:
  1. espera a que la GPU esté libre (sin fichero de pausa, `ollama ps` vacío y poca VRAM, de forma sostenida);
  2. elige la mayor cuantización de un solo modelo que quepa (`max_gb`) y la descarga con `ollama pull hf.co/...`;
  3. (HF) escribe modelfiles/<id>.Modelfile con el muestreo de generation_config.json del repo `base` y lo crea
     como `subbench/<id>`; (Ollama, campo `ollama:`) usa la plantilla y el muestreo oficiales de la biblioteca;
     añade las entradas a models.yaml (una por modo de razonamiento);
  4. prueba de humo (3 tareas): si todas dan format_error/backend_error, se descarta y se borra;
  5. barrido completo en el run `f4-local` (reanudable) y borrado de `subbench/<id>` y del `hf.co/...`; si el
     barrido falla tres veces, queda como error y el modelo no se borra.
El estado queda en hf_queue.state.json. Un modelo que falla no detiene la cola.

Archivo (opcional): si hay carpeta (`SUBBENCH_ARCHIVE_DIR` o el fichero local `.subbench-archive` con la ruta), los
modelos que aprueban al menos tanto como REFERENCE en las tareas que ambos han hecho se copian allí antes de
borrarlos, con la estructura de Ollama (`manifests*/`, `blobs/`): se restauran copiando la carpeta en OLLAMA_MODELS.
Si la copia falla, el modelo no se borra.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "hf_queue.yaml"
STATE = ROOT / "hf_queue.state.json"
MODELS = ROOT / "models.yaml"
SMOKE_IDS = "lec-001,fix-001,adap-001"
RUN_ID = "f4-local"
SWEEP_LOG = ROOT / "results" / "hf_queue.sweep.log"
REFERENCE = "gemma4-12b-q4km"  # the bar to be worth archiving
MIN_SHARED = 100
HF = "https://huggingface.co"
SAMPLING_MAP = {"temperature": "temperature", "top_p": "top_p", "top_k": "top_k",
                "repetition_penalty": "repeat_penalty", "presence_penalty": "presence_penalty",
                "min_p": "min_p"}  # fmt: skip
QUANT_RE = re.compile(r"[-.]((?:UD-)?(?:IQ\d\w*|Q\d\w*|MXFP4\w*|BF16|F16|F32))(?:-\d{5}-of-\d{5})?\.gguf$", re.I)


def hf_json(path: str):
    req = urllib.request.Request(f"{HF}{path}", headers={"User-Agent": "subagentbench-queue"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def sh(cmd: list[str], check=True, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=check, **kw)


def pick_quant(repo: str, max_gb: float) -> tuple[str, float]:
    """Mayor cuantización que cabe (suma de trozos si está partida). Evita F16/BF16/F32 salvo que no haya otra."""
    tree = hf_json(f"/api/models/{repo}/tree/main?recursive=true")
    sizes: dict[str, float] = {}
    for f in tree:
        p = f.get("path", "")
        if not p.endswith(".gguf") or "mmproj" in p.lower() or "imatrix" in p.lower():
            continue
        m = QUANT_RE.search(p)
        if m:
            sizes[m.group(1)] = sizes.get(m.group(1), 0) + f["size"] / 1e9
    fits = {q: s for q, s in sizes.items() if s <= max_gb}
    lowprec = {q: s for q, s in fits.items() if not re.fullmatch(r"(?i)bf16|f16|f32", q)}
    pool = lowprec or fits
    if not pool:
        raise RuntimeError(f"{repo}: ninguna cuantización cabe en {max_gb} GB (hay {sorted(sizes.items())})")
    q = max(pool, key=pool.get)
    return q, pool[q]


def sampling_params(base: str | None) -> list[str]:
    if not base:
        return []
    try:
        cfg = hf_json(f"/{base}/resolve/main/generation_config.json")
    except Exception:
        return []
    return [f"PARAMETER {dst} {cfg[src]}" for src, dst in SAMPLING_MAP.items() if cfg.get(src) is not None]


def leftovers(ps_output: str, catalogue: set[str]) -> list[str]:
    """Models of our own catalogue that `ollama ps` still shows as loaded."""
    loaded = [line.split()[0] for line in ps_output.splitlines()[1:] if line.split()]
    return [name for name in loaded if name in catalogue]


def unload_leftovers() -> None:
    """A finished sweep leaves its last model resident for ever, and gpu_free() would then wait for ever.
    Only for use when no sweep of ours is running. Models outside the catalogue are somebody else's."""
    catalogue = {m["model"] for m in yaml.safe_load(MODELS.read_text(encoding="utf-8"))["models"] if "model" in m}
    for name in leftovers(sh(["ollama", "ps"], check=False).stdout, catalogue):
        sh(["ollama", "stop", name], check=False)


def gpu_free(pause_file: str | None) -> bool:
    if pause_file and Path(pause_file).exists():
        return False
    ps = sh(["ollama", "ps"], check=False).stdout.strip().splitlines()
    if len(ps) > 1:
        return False
    smi = sh(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], check=False).stdout
    return smi.strip().isdigit() and int(smi.strip()) < 5000


def wait_gpu(pause_file: str | None, sustained_s: int = 120) -> None:
    ok_since = None
    while True:
        if gpu_free(pause_file):
            ok_since = ok_since or time.time()
            if time.time() - ok_since >= sustained_s:
                return
        else:
            ok_since = None
        time.sleep(15)


def add_models_yaml(entry: dict, quant: str, ollama_name: str, from_ollama: bool) -> list[str]:
    """Añade al final de models.yaml una entrada por modo (si no existen ya). Devuelve los ids."""
    text = MODELS.read_text(encoding="utf-8")
    existing = {m["id"] for m in yaml.safe_load(text)["models"]}
    modes = entry.get("modes", [None])
    ids, block = [], []
    for mode in modes:
        mid = f"{entry['id']}-{'think' if mode else 'nothink'}" if len(modes) > 1 else entry["id"]
        ids.append(mid)
        if mid in existing:
            continue
        lines = [f"  - id: {mid}", f"    label: {entry['label']}", "    backend: ollama", f"    model: {ollama_name}",
                 f"    family: {entry['family']}"]  # fmt: skip
        if entry.get("params_b"):
            lines.append(f"    params_b: {entry['params_b']}")
        if entry.get("active_b"):
            lines.append(f"    active_b: {entry['active_b']}")
        repo_name = ollama_name.split(":")[0]  # "name" is in the library; "vendor/name" is the vendor's own page
        page = repo_name if "/" in repo_name else f"library/{repo_name}"
        source = f"https://ollama.com/{page}" if from_ollama else f"{HF}/{entry['repo']}"
        lines += [f"    quant: {quant}", f"    think: {'null' if mode is None else str(mode).lower()}",
                  "    num_ctx: 16384", "    tier: local", f"    source: {source}"]  # fmt: skip
        if not from_ollama:
            lines.append(f"    modelfile: modelfiles/{entry['id']}.Modelfile")
        block.append("\n".join(lines))
    if block:
        note = entry.get("note", "added by tools/hf_queue.py")
        head = f"\n  # {entry['label']} ({entry.get('released', '?')}): {note}.\n"
        MODELS.write_text(text.rstrip("\n") + "\n" + head + "\n".join(block) + "\n", encoding="utf-8")
    return ids


def smoke_ok(ids: list[str]) -> bool:
    rid = f"smoke-hfq-{ids[0]}"
    sh(
        ["uv", "run", "subbench", "run", "--models", ids[0], "--ids", SMOKE_IDS, "--reps", "1", "--run-id", rid],
        check=False,
        cwd=ROOT,
    )
    raw = ROOT / "results" / "runs" / rid / "raw.jsonl"
    if not raw.exists():
        return False
    recs = [json.loads(line) for line in raw.read_text(encoding="utf-8").splitlines() if line.strip()]
    return any(r["status"] not in ("format_error", "backend_error") for r in recs)


def run_sweep(ids: list[str], tries: int = 3) -> bool:
    """Full sweep of `ids`; a crash is retried (the run resumes) and its output kept in SWEEP_LOG."""
    cmd = ["uv", "run", "subbench", "run", "--models", ",".join(ids), "--reps", "1", "--run-id", RUN_ID]
    for attempt in range(1, tries + 1):
        with SWEEP_LOG.open("a", encoding="utf-8") as log:
            log.write(f"\n=== {time.strftime('%Y-%m-%dT%H:%M:%S')} {','.join(ids)} intento {attempt}\n")
            log.flush()
            env = os.environ | {"PYTHONUTF8": "1"}
            code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=False, cwd=ROOT, env=env).returncode
        if code == 0:
            return True
        print(f"[{ids[0]}] el barrido ha fallado (código {code}), intento {attempt}; ver {SWEEP_LOG.name}", flush=True)
    return False


def ollama_size_gb(name: str) -> float | None:
    for line in sh(["ollama", "list"], check=False).stdout.splitlines()[1:]:
        cols = line.split()
        if cols and cols[0] == name:
            m = re.search(r"([\d.]+)\s*(GB|MB)", line)
            return float(m.group(1)) / (1000 if m.group(2) == "MB" else 1) if m else None
    return None


def archive_dir() -> Path | None:
    cfg = ROOT / ".subbench-archive"
    value = os.environ.get("SUBBENCH_ARCHIVE_DIR") or (cfg.read_text(encoding="utf-8").strip() if cfg.exists() else "")
    return Path(value) if value else None


def pass_rates(ids: list[str], raw: Path) -> dict[str, tuple[float, float]]:
    """For each id with enough shared items: (its pass rate, the reference's) on the items both have done."""
    done: dict[str, dict] = {}
    if raw.exists():
        for line in raw.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.setdefault(r["model_id"], {})[(r["task_id"], r["lang"], r["harness"])] = bool(r["passed"])
    ref, out = done.get(REFERENCE, {}), {}
    for mid in ids:
        shared = ref.keys() & done.get(mid, {}).keys()
        if len(shared) >= MIN_SHARED:
            out[mid] = (sum(done[mid][k] for k in shared) / len(shared), sum(ref[k] for k in shared) / len(shared))
    return out


def archive(names: list[str], dest: Path, store: Path) -> int:
    """Copies the manifests of `names` and their blobs from the Ollama store, checking each blob's SHA-256.
    Returns the number of blobs. Raises if nothing is found or a copy does not match."""
    wanted = []
    for name in names:
        repo, _, tag = name.partition(":")
        parts = repo.split("/")
        wanted.append(
            "/".join(["library", *parts] if len(parts) == 1 else parts).lower() + f"/{tag or 'latest'}".lower()
        )
    digests: set[str] = set()
    for tree in store.glob("manifests*"):
        for mf in tree.rglob("*"):
            rel = mf.relative_to(tree).as_posix().lower()
            if mf.is_file() and any(rel == w or rel.endswith("/" + w) for w in wanted):
                digests.update(re.findall(r"sha256:([0-9a-f]{64})", mf.read_text(encoding="utf-8")))
                target = dest / mf.relative_to(store)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(mf, target)
    blobs = [b for d in sorted(digests) if (b := store / "blobs" / f"sha256-{d}").is_file()]
    if not blobs:
        raise RuntimeError(f"no se encuentran los bloques de {names} en {store}")
    (dest / "blobs").mkdir(parents=True, exist_ok=True)
    for blob in blobs:
        target = dest / "blobs" / blob.name
        shutil.copyfile(blob, target)
        h = hashlib.sha256()
        with target.open("rb") as f:
            while chunk := f.read(16 << 20):
                h.update(chunk)
        if h.hexdigest() != blob.name.removeprefix("sha256-"):
            raise RuntimeError(f"copia dañada: {target}")
    return len(blobs)


def archive_if_good(entry: dict, ids: list[str], names: list[str], st: dict) -> None:
    root = archive_dir()
    if root is None:
        return
    rates = pass_rates(ids, ROOT / "results" / "runs" / RUN_ID / "raw.jsonl")
    good = {m: r for m, r in rates.items() if r[0] >= r[1]}
    if not good:
        st["archived"] = False
        return
    dest = root / entry["id"]
    store = Path(os.environ.get("OLLAMA_MODELS") or Path.home() / ".ollama" / "models")
    archive(names, dest, store)
    mf = ROOT / "modelfiles" / f"{entry['id']}.Modelfile"
    if mf.exists():
        shutil.copyfile(mf, dest / mf.name)
    scores = ", ".join(f"{m}: aprueba {r[0]:.0%} ({REFERENCE}: {r[1]:.0%})" for m, r in good.items())
    (dest / "ORIGEN.txt").write_text(
        f"{entry['label']}\n{names}\n{HF}/{entry['repo']}\narchivado {time.strftime('%Y-%m-%d')}\n{scores}\n"
        "Restaurar: copiar manifests*/ y blobs/ dentro de OLLAMA_MODELS.\n",
        encoding="utf-8",
    )
    st["archived"] = str(dest.name)


def process(entry: dict, state: dict, pause_file: str | None) -> None:
    eid = entry["id"]
    st = state.setdefault(eid, {})
    st["started"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    keep = False
    max_gb = entry.get("max_gb", 13.4)
    from_ollama = bool(entry.get("ollama"))  # biblioteca de Ollama: plantilla, renderer y muestreo oficiales
    if from_ollama:
        ollama_name = entry["ollama"]
        pull_name, tag, size = ollama_name, ollama_name.split(":")[-1], None
        created = False
    else:
        tag, size = pick_quant(entry["repo"], max_gb)
        pull_name = f"hf.co/{entry['repo']}:{tag}"
        ollama_name = f"subbench/{eid}:{tag.lower()}"
        created = True
    print(f"[{eid}] {pull_name}" + (f" ({size:.1f} GB)" if size else ""), flush=True)
    try:
        wait_gpu(pause_file)
        sh(["ollama", "pull", pull_name])
        if from_ollama:
            size = ollama_size_gb(ollama_name)
            if size and size > max_gb:
                st["status"] = f"descartado: {ollama_name} ocupa {size} GB (> {max_gb})"
                return
        st.update(quant=tag, size_gb=round(size, 1) if size else None, source="ollama" if from_ollama else "hf")
        if created:
            mf = ROOT / "modelfiles" / f"{eid}.Modelfile"
            lines = [f"# {entry['label']} from {HF}/{entry['repo']} ({tag}); sampling from the generation_config.json "
                     f"of {entry.get('base', '?')}. Build: ollama create {ollama_name} -f modelfiles/{eid}.Modelfile",
                     f"FROM {pull_name}"]  # fmt: skip
            if entry.get("renderer"):  # el GGUF convertido por Ollama puede romper el razonamiento (ver CLAUDE.md)
                parser = entry.get("parser", entry["renderer"])
                lines += ["TEMPLATE {{ .Prompt }}", f"RENDERER {entry['renderer']}", f"PARSER {parser}"]
            mf.write_text("\n".join(lines + sampling_params(entry.get("base"))) + "\n", encoding="utf-8")
            sh(["ollama", "create", ollama_name, "-f", str(mf)])
        ids = add_models_yaml(entry, tag, ollama_name, from_ollama)
        wait_gpu(pause_file, 30)
        if not smoke_ok(ids):
            st["status"] = "descartado: la prueba de humo falla (¿plantilla o arquitectura no soportada?)"
            return
        if not run_sweep(ids):
            keep = True  # incomplete: leave it installed to resume with --only
            st["status"] = f"error: barrido incompleto (ver results/{SWEEP_LOG.name}); el modelo sigue instalado"
            return
        st["status"] = "hecho"
        try:
            archive_if_good(entry, ids, sorted({ollama_name, pull_name}), st)
        except Exception as e:  # noqa: BLE001 - keep the model installed so it can be archived by hand
            keep = True
            st["archived"] = f"error: {str(e)[:300]}; el modelo sigue instalado"
    except Exception as e:  # noqa: BLE001 - un modelo roto no debe parar la cola
        st["status"] = f"error: {str(e)[:300]}"
    finally:
        unload_leftovers()  # before removing it: `ollama rm` does not free the GPU
        for name in set() if keep else {ollama_name, pull_name}:
            sh(["ollama", "rm", name], check=False)
        st["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["status", "run"])
    ap.add_argument("--only", help="ids separados por comas")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--dry-run", action="store_true", help="solo muestra qué cuantización se elegiría")
    a = ap.parse_args()
    queue = yaml.safe_load(QUEUE.read_text(encoding="utf-8"))["queue"]
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    if a.cmd == "status":
        for e in queue:
            print(f"{e.get('released', '?')}  {e['id']:34} {state.get(e['id'], {}).get('status', 'pendiente')}")
        return 0
    pause = os.environ.get("SUBBENCH_GPU_PAUSE_FILE")
    todo = [e for e in queue if not state.get(e["id"], {}).get("status")]
    if a.only:
        todo = [e for e in queue if e["id"] in a.only.split(",")]
    if not a.dry_run:
        unload_leftovers()  # the queue is started when no other sweep of ours is running
    for e in todo[: a.limit]:
        if a.dry_run and e.get("ollama"):
            print(f"{e['id']:34} ollama pull {e['ollama']}")
        elif a.dry_run:
            tag, size = pick_quant(e["repo"], e.get("max_gb", 13.4))
            print(f"{e['id']:34} {e['repo']}:{tag} ({size:.1f} GB)")
        else:
            process(e, state, pause)
    return 0


if __name__ == "__main__":
    sys.exit(main())
