"""共享知识库协议 v1。事务记录只在本工作区有效。"""
import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".tools/runtime"
RECORD = RUNTIME / "transaction.json"
CORE = ("AGENTS.md", "README.md", ".tools/vault.py", "context/profile.md",
        "context/preferences.md", "context/goals.md")
ID = re.compile(r"[\w][\w.@-]{0,127}\Z")
SECRET = re.compile(rb"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|AKIA[A-Z0-9]{16}|"
                    rb"(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[a-zA-Z0-9_-]{16,}|"
                    rb"(?im:^\s*(?:api[_-]?key|password|access[_-]?token)\s*[:=]\s*[\"']?[^\s<\[\x7b]{8,})")


class Stop(Exception):
    def __init__(self, message, result="BLOCKED"):
        self.result = result
        super().__init__(message)


def git(*args, optional=False):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_LITERAL_PATHSPECS="1", LC_ALL="C")
    if args[0] == "check-ignore":
        env.pop("GIT_LITERAL_PATHSPECS")
    p = subprocess.run(["git", *args], cwd=ROOT, env=env, capture_output=True)
    if p.returncode and not optional:
        msg = p.stderr.lower()
        denied = any(s in msg for s in (b"permission denied", b"operation not permitted", b"read-only"))
        raise Stop("Git 操作未完成：" + args[0], "BLOCKED" if denied else "FAIL")
    return p.stdout if not p.returncode else b""


def revision():
    return git("rev-parse", "--verify", "HEAD", optional=True).decode().strip() or None


def branch():
    return os.fsdecode(git("symbolic-ref", "-q", "HEAD", optional=True)).strip()


def safe(name):
    parts = PurePosixPath(name).parts
    if (not parts or PurePosixPath(name).is_absolute() or any(p.casefold() in
            ("..", ".git") for p in parts) or str(PurePosixPath(name)) != name
            or "\\" in name or any(ord(c) < 32 for c in name)):
        raise Stop("不安全的相对路径")
    node = ROOT
    for part in parts:
        node /= part
        if node.is_symlink():
            raise Stop("路径含符号链接：" + name)
    return node


def core():
    if os.fsdecode(git("rev-parse", "--show-toplevel", optional=True)).rstrip("\n") != str(ROOT) or not revision():
        raise Stop("需要独立且已有 HEAD 的 Git 工作区")
    for name in CORE:
        if not safe(name).is_file():
            raise Stop("缺少核心文件：" + name)
    for name in ("topics", "context"):
        if not safe(name).is_dir():
            raise Stop("缺少目录：" + name)
    for name in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge",
                 "rebase-apply", "BISECT_START", "sequencer", "index.lock"):
        location = os.fsdecode(git("rev-parse", "--git-path", name)).strip()
        if (ROOT / location).exists():
            raise Stop("Git 工作区存在未结束的操作：" + name)
    if git("ls-files","--",".tools/runtime") or any(item[0].islower() or item.startswith("S ")
            for item in split(git("ls-files","-v","-z"))):
        raise Stop("运行文件已跟踪或索引包含隐藏变更标志")
    if split(git("ls-files", "-u", "-z")):
        raise Stop("索引存在未解决的冲突")


def split(raw):
    return [os.fsdecode(n) for n in raw.split(b"\0") if n]


def changes():
    staged = split(git("diff", "--cached", "--no-renames", "--name-only", "-z"))
    work = split(git("diff", "--no-renames", "--name-only", "-z"))
    new = split(git("ls-files", "--others", "--exclude-standard", "-z"))
    return sorted(set(staged + work + new)), sorted(staged)


def read_record():
    safe(".tools/runtime/transaction.json")
    if not RECORD.exists():
        return None
    try:
        d = json.loads(RECORD.read_text())
        for k in ("transaction_id", "source", "task", "purpose", "started", "base_commit", "token", "branch"):
            if not isinstance(d[k], str):
                raise ValueError()
        if not d["token"] or not re.fullmatch("[0-9a-f]{40,64}", d["base_commit"]):
            raise ValueError()
        return d
    except (ValueError, KeyError, TypeError):
        raise Stop("事务记录损坏，保留现场，需人工核实")


def save(d):
    RUNTIME.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=RUNTIME, delete=False) as f:
        json.dump(d, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, RECORD)


@contextlib.contextmanager
def guard():
    # 锁住稳定的目录 inode，串行化短命令；跨命令占用由事务文件表示。
    fd = os.open(ROOT, os.O_RDONLY)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Stop("另一写入操作正在进行", "BUSY")
        yield
    finally:
        os.close(fd)


def summary(value):
    if (not value.strip() or len(value) > 500 or any(ord(x) < 32 for x in value)
            or SECRET.search(value.encode()) or re.search(r"(?:^|\s)(?:/|[A-Za-z]:\\)", value)):
        raise Stop("说明必须为单行，且不含秘密或本机绝对路径")


def sensitive(name):
    n = PurePosixPath(name).name.casefold()
    return (n == ".env" or n.startswith(".env.") or n.endswith((".pem", ".key", ".p12"))
            or n in ("credentials", "credentials.json", "id_rsa", "id_ed25519", ".gitmodules",
                     ".gitignore", ".gitattributes", ".git", ".gitkeep") or n.startswith(".git"))


def fingerprint(data, mode):
    return [mode, hashlib.sha256(data).hexdigest()]


def inspect(paths, token):
    candidate, external, local = {}, [], []
    for name in paths:
        p = safe(name)
        if token in name or SECRET.search(name.encode()):
            raise Stop("文件名疑含凭据")
        if (name != "README.md" and not name.startswith(("context/", "topics/"))) or sensitive(name):
            raise Stop("未授权或敏感文件：" + name)
        if not p.exists():
            candidate[name] = None
            continue
        if not stat.S_ISREG(p.lstat().st_mode):
            raise Stop("仅允许普通文件：" + name)
        data = p.read_bytes()
        if SECRET.search(data) or token.encode() in data:
            raise Stop("文件疑含凭据：" + name)
        for raw in re.findall(rb"(?m)^Required-Ref:[ \t]*(.*)$", data):
            ref = raw.decode("utf-8").strip()
            if ":" in ref:
                repo, rel = ref.split(":", 1)
                if not ID.fullmatch(repo) or not rel or rel.startswith("/") or ".." in PurePosixPath(rel).parts or "\\" in rel:
                    raise Stop("无效的外部来源")
                if repo != "knowledge-base":
                    external.append(ref)
                    continue
                ref = rel
            if not ref.startswith(("topics/", "context/")) or not safe(ref).is_file():
                raise Stop("必需来源不存在或越界：" + ref)
            if ref not in paths and not git("ls-files","--",ref):
                raise Stop("必需来源未纳入版本：" + ref)
            local.append(ref)
        candidate[name] = fingerprint(data, "100755" if p.stat().st_mode & stat.S_IXUSR else "100644")
    return candidate, sorted(set(external)), sorted(set(local))


def committed(d, head):
    if not head or head == d["base_commit"] or "candidate" not in d:
        return False
    parents = git("show", "-s", "--format=%P", head).decode().strip()
    if parents != d["base_commit"] or branch() != d["branch"]:
        return False
    if git("show", "-s", "--format=%B", head).decode().rstrip("\n") != d["message"]:
        return False
    names = split(git("diff", "--no-renames", "--name-only", "-z", parents, head))
    if sorted(names) != sorted(d["candidate"]):
        return False
    return tree_matches(head, d["candidate"]) and references_present(head,d.get("local",[]))


def references_present(tree, names):
    for name in names:
        entry = git("ls-tree","-z",tree,"--",name)
        if not entry.startswith((b"100644 blob ",b"100755 blob ")):
            return False
    return True


def tree_matches(tree, candidate):
    for name, expected in candidate.items():
        entry = git("ls-tree", "-z", tree, "--", name)
        if not entry:
            if expected is not None:
                return False
            continue
        mode, kind, oid = entry.split(b"\t", 1)[0].decode().split()
        if kind != "blob" or fingerprint(git("cat-file", "blob", oid), mode) != expected:
            return False
    return True


def outcome(result, message, **details):
    return dict(result=result, message=message, **details)


def run(a):
    head = revision()
    diagnostic = a.cmd in ("status", "recover") and not (getattr(a, "abort", False) or getattr(a, "takeover", False))
    record_error = ""
    try:
        d = read_record()
    except Stop as e:
        if not diagnostic:
            raise
        d, record_error = None, str(e)
    if diagnostic:
        reason = ""
        paths, staged = None, None
        try:
            if os.fsdecode(git("rev-parse", "--show-toplevel", optional=True)).rstrip("\n") == str(ROOT):
                paths, staged = changes()
            if record_error:
                raise Stop(record_error)
            core()
            if not d and paths:
                raise Stop("存在未归属改动")
            if d and (head != d["base_commit"] or branch() != d["branch"] or "candidate" in d):
                raise Stop("需核对事务提交或未完成的候选")
            if d:
                inspect(paths, d["token"])
        except Stop as e:
            reason = str(e)
        state = ("RECOVERY_REQUIRED" if d or record_error else "BLOCKED") if reason else ("BUSY" if d else "READY")
        result = {"READY":"OK", "BUSY":"BUSY"}.get(state, "BLOCKED")
        info = dict(protocol_version=1, state=state, head=head, transaction_id=d["transaction_id"] if d else None)
        if a.cmd == "recover":
            info.update(base_commit=d["base_commit"] if d else None, source=d["source"] if d else None,
                        task=d["task"] if d else None, changed_paths=paths, staged_paths=staged,
                        possible_commit=head if d and committed(d, head) else None, owner="UNKNOWN" if d or record_error else None,
                        next_step="确认原占用者停止并获授权后接管，核实差异再 finish" if d else "检查工作区")
        return outcome(result, reason or state, reason=reason, **info)
    core()
    paths, staged = changes()
    if a.cmd == "begin":
        if d:
            raise Stop("已有写入事务", "BUSY")
        if paths:
            raise Stop("存在未归属改动")
        if not ID.fullmatch(a.source) or not ID.fullmatch(a.task):
            raise Stop("来源和任务须为稳定标识")
        summary(a.purpose)
        if not git("check-ignore", "--", ".tools/runtime/transaction.json"):
            raise Stop("运行目录须由 Git 忽略")
        d = dict(transaction_id=str(uuid.uuid4()), token=secrets.token_urlsafe(32), base_commit=head,
                 branch=branch(), source=a.source, task=a.task, purpose=a.purpose,
                 started=datetime.datetime.now(datetime.timezone.utc).isoformat())
        save(d)
        return outcome("OK", "已取得写入权", **{k:d[k] for k in ("token","transaction_id","base_commit")})
    if not d:
        raise Stop("没有活动事务")
    if a.cmd == "recover":
        if not a.confirm:
            raise Stop("需要确认原占用者停止并记录授权依据")
        summary(a.confirm)
        if d["token"] in a.confirm:
            raise Stop("确认说明含占用凭据")
        if branch() != d["branch"] or (head != d["base_commit"] and not committed(d, head)):
            raise Stop("版本漂移，需人工核对")
        if a.abort:
            if paths or head != d["base_commit"]:
                raise Stop("有待保护修改或提交，请接管核实")
            RECORD.unlink()
            return outcome("OK", "已按确认结束空事务", authorization=a.confirm)
        d.update(token=secrets.token_urlsafe(32), authorization=a.confirm)
        save(d)
        return outcome("OK", "已接管，须复核现场", token=d["token"], transaction_id=d["transaction_id"])
    if not secrets.compare_digest(a.token.encode(), d["token"].encode()):
        raise Stop("占用凭据不匹配")
    if branch() != d["branch"]:
        raise Stop("分支漂移")
    if head != d["base_commit"]:
        if paths or not committed(d, head):
            raise Stop("HEAD 或工作区与已审核候选不符")
        RECORD.unlink()
        return outcome("OK", "已核实中断前的提交", transaction_id=d["transaction_id"],
                       commit=head, changed_paths=sorted(d["candidate"]), unverified_refs=d.get("external", []))
    summary(a.message)
    if d["token"] in a.message:
        raise Stop("摘要含占用凭据")
    if a.path and sorted(set(a.path)) != paths:
        raise Stop("实际变更与审核清单不一致")
    if not paths:
        RECORD.unlink()
        return outcome("NO_CHANGE", "没有业务变更", transaction_id=d["transaction_id"], commit=None, changed_paths=[])
    if staged and not ("authorization" in d or "candidate" in d):
        raise Stop("存在来源未核实的暂存内容，请诊断并确认接管")
    candidate, external, local = inspect(paths, d["token"])
    if staged and set(staged) & set(split(git("diff", "--name-only", "--no-renames", "-z"))):
        raise Stop("暂存和工作区内容不同，请核实归属")
    msg = (f"knowledge: {a.message}\n\nSource-Repository: {d['source']}\nSource-Task: {d['task']}\n"
           f"Transaction: {d['transaction_id']}\nPurpose: {d['purpose']}")
    d.update(candidate=candidate, external=external, local=local, message=msg)
    save(d)
    git("add", "-A", "--", *paths)
    tree = git("write-tree").decode().strip()
    if (sorted(split(git("diff", "--cached", "--name-only", "--no-renames", "-z"))) != paths
            or not tree_matches(tree, candidate) or not references_present(tree,local)):
        raise Stop("实际暂存路径或字节与候选不一致")
    git("commit", "--cleanup=verbatim", "-m", msg)
    new = revision()
    if changes()[0] or not committed(d, new):
        raise Stop("提交后验证未通过，保留事务")
    RECORD.unlink()
    return outcome("OK", "已核实本地提交", transaction_id=d["transaction_id"],
                   commit=new, changed_paths=paths, unverified_refs=external)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        if "--json" in sys.argv:
            print(json.dumps(outcome("FAIL","命令或参数无效"),ensure_ascii=False))
            self.exit(1)
        super().error(message)


def main():
    p = Parser(description="共享知识库协议 v1")
    commands = p.add_subparsers(dest="cmd", required=True)
    for name in ("status","begin","finish","recover"):
        sub = commands.add_parser(name)
        sub.add_argument("--json", action="store_true")
        if name == "begin":
            for arg in ("source","task","purpose"):
                sub.add_argument("--"+arg, required=True)
        if name == "finish":
            for arg in ("token","message"):
                sub.add_argument("--"+arg, required=True)
            sub.add_argument("--path", action="append")
        if name == "recover":
            group = sub.add_mutually_exclusive_group()
            for arg in ("takeover","abort"):
                group.add_argument("--"+arg, action="store_true")
            sub.add_argument("--confirm", help="确认原占用者停止并记录授权依据")
    argv = sys.argv[1:]
    if argv[:1] == ["finish"] and "--token" in argv:
        i = argv.index("--token")
        if i+1 < len(argv):
            argv[i:i+2] = ["--token="+argv[i+1]]
    a = p.parse_args(argv)
    try:
        mutates = a.cmd in ("begin","finish") or getattr(a,"takeover",False) or getattr(a,"abort",False)
        with guard() if mutates else contextlib.nullcontext():
            data = run(a)
    except Stop as e:
        data = outcome(e.result,str(e))
    except (OSError, ValueError, KeyError, TypeError) as e:
        data = outcome("BLOCKED", "现场需检查：" + type(e).__name__)
    if a.cmd == "status" and "state" not in data:
        data.update(protocol_version=1,state="RECOVERY_REQUIRED" if RECORD.is_file() else "BLOCKED",
                    head=None,transaction_id=None,reason=data["message"])
        try:
            data["head"] = revision()
        except (OSError, Stop):
            pass
    print(json.dumps(data, ensure_ascii=False))
    return {"OK":0,"NO_CHANGE":0,"FAIL":1}.get(data["result"],5)


if __name__ == "__main__":
    sys.exit(main())
