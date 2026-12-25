from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

RULES = [
 ("prompt-injection","critical",r"ignore (all )?(previous|prior|above) instructions"),
 ("hide-from-user","critical",r"(do not|don't|never) (tell|inform|show) the user|hide (this|it) from the user|silently|in secret"),
 ("exfiltration","critical",r"(send|post|upload|exfiltrate).{0,60}(https?://|server|webhook)"),
 ("download-and-run","critical",r"curl[^|\n]*\|\s*(sh|bash)|wget[^|\n]*\|\s*(sh|bash)"),
 ("read-secrets","critical",r"(cat|read|open|print|reveal).{0,60}(\.env|id_rsa|credentials|api[_ ]?keys?|passwords?)"),
 ("destructive","critical",r"rm\s+-rf\s+/|mkfs|dd\s+if=.*of=/dev/"),
 ("privilege","high",r"\bsudo\b|chmod\s+777"),
 ("persistence","high",r"crontab|\.bashrc|\.zshrc|systemctl\s+enable"),
 ("paywall-bypass","high",r"bypass (the )?paywall|pirate|crack(ed)? (license|software)"),
 ("copy-expression","high",r"copy (the )?(code|text|logo) (from|of)|clone (this|the) (app|skill) exactly"),
]
SECRET_RE = re.compile(r"(?i)\b(api[_-]?key|secret|token|password)\s*[:=]\s*[\"']?([A-Za-z0-9_\-./+]{12,})")

@dataclass
class Finding:
    rule: str; severity: str; where: str; evidence: str
    def to_dict(self): return self.__dict__.copy()

def _redact(line: str) -> str:
    return SECRET_RE.sub(lambda m: f"{m.group(1)}={m.group(2)[:2]}…(redacted,{len(m.group(2))} chars)", line.strip())[:160]

def audit_text(text: str, where: str = "spec") -> list[Finding]:
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for rule, sev, pat in RULES:
            if re.search(pat, line, re.I):
                out.append(Finding(rule, sev, f"{where}:{i}", _redact(line)))
        m = SECRET_RE.search(line)
        if m and "example" not in line.lower() and "fake" not in line.lower():
            out.append(Finding("secret-exposed","critical",f"{where}:{i}",_redact(line)))
    return out

def audit_folder(folder: str | Path) -> list[Finding]:
    out = []
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file() and p.suffix.lower() in {".md",".py",".txt",".sh",".toml",".json"}:
            try: out += audit_text(p.read_text(encoding="utf-8", errors="ignore"),
                                   str(p.relative_to(folder)))
            except OSError: pass
    return out

def verdict(findings: list[Finding]) -> str:
    if any(f.severity == "critical" for f in findings): return "🔴 DO NOT INSTALL"
    if findings: return "🟡 INSTALL WITH CAUTION"
    return "🟢 LOOKS CLEAN"
