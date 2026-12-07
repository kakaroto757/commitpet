"""Revisão estática de código: o pet fareja bugs sem nenhuma IA.

Tudo aqui é determinístico: AST do Python, expressões regulares e
verificações simples de estrutura. Nada de modelos, nada de rede.
"""

from __future__ import annotations

import ast
import json
import re
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set

try:  # tomllib só existe no Python 3.11+
    import tomllib
except ImportError:  # pragma: no cover - depende da versão do Python
    tomllib = None  # type: ignore[assignment]

MAX_FILE_SIZE = 200_000
MAX_FINDINGS_PER_FILE = 20
MAX_FILES = 200

SEVERITY_ORDER = {"bug": 0, "risco": 1, "aviso": 2}

SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "dist",
    "build",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "vendor",
    "target",
    ".tox",
    "site-packages",
}


@dataclass(frozen=True)
class Finding:
    """Um problema encontrado em uma linha."""

    line: int
    severity: str  # "bug", "risco" ou "aviso"
    message: str


@dataclass
class FileReport:
    """Resultado da revisão de um arquivo."""

    path: Path
    language: str
    findings: List[Finding] = field(default_factory=list)


LANGUAGES = {
    ".py": "Python",
    ".pyw": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".java": "Java",
    ".cs": "C#",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".php": "PHP",
    ".sh": "Shell",
    ".bash": "Shell",
    ".zsh": "Shell",
    ".json": "JSON",
    ".toml": "TOML",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".md": "Markdown",
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".sql": "SQL",
    ".lua": "Lua",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".swift": "Swift",
}

SHEBANGS = (
    ("python", "Python"),
    ("node", "JavaScript"),
    ("bash", "Shell"),
    ("zsh", "Shell"),
    ("/sh", "Shell"),
    ("ruby", "Ruby"),
    ("php", "PHP"),
)

C_LIKE = ("C", "C++", "Java", "C#", "Go", "Rust", "Kotlin", "Swift", "PHP", "Lua")


def detect_language(path: Path, first_line: str = "") -> Optional[str]:
    """Descobre a linguagem pela extensão e, se preciso, pelo shebang."""
    language = LANGUAGES.get(path.suffix.lower())
    if language:
        return language
    if first_line.startswith("#!"):
        lowered = first_line.lower()
        for needle, name in SHEBANGS:
            if needle in lowered:
                return name
    return None


def _read_text(path: Path) -> Optional[str]:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if len(data) > MAX_FILE_SIZE or b"\0" in data[:8192]:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def collect_files(target: Path) -> List[Path]:
    """Lista arquivos de código a partir de um arquivo ou pasta."""
    target = Path(target)
    if target.is_file():
        return [target]
    if not target.is_dir():
        return []
    files = []
    for path in sorted(target.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        try:
            if path.stat().st_size > MAX_FILE_SIZE:
                continue
        except OSError:
            continue
        files.append(path)
    return files


def review_file(path: Path) -> Optional[FileReport]:
    """Revisa um arquivo (ou devolve None se não for código reconhecido)."""
    text = _read_text(path)
    if text is None:
        return None
    first_line = text.splitlines()[0] if text else ""
    language = detect_language(path, first_line)
    if language is None:
        return None

    findings: List[Finding] = []
    findings.extend(_generic_checks(text))
    if language == "Python":
        findings.extend(_check_python(text))
    elif language in ("JavaScript", "TypeScript"):
        findings.extend(_check_javascript(text))
    elif language == "Shell":
        findings.extend(_check_shell(text))
    elif language == "JSON":
        findings.extend(_check_json(text))
    elif language == "TOML":
        findings.extend(_check_toml(text))
    elif language == "YAML":
        findings.extend(_check_yaml(text))
    elif language == "Markdown":
        findings.extend(_check_markdown(text))
    elif language == "SQL":
        findings.extend(_check_sql(text))
    elif language == "Rust":
        findings.extend(_check_c_like(text, language))
        findings.extend(_check_rust(text))
    elif language == "Go":
        findings.extend(_check_c_like(text, language))
        findings.extend(_check_go(text))
    elif language == "PHP":
        findings.extend(_check_c_like(text, language))
    elif language == "Ruby":
        findings.extend(_check_ruby(text))
    elif language == "CSS":
        findings.extend(_check_brackets(_strip_code(text), "CSS"))
    elif language in C_LIKE:
        findings.extend(_check_c_like(text, language))

    findings.sort(key=lambda f: (f.line, SEVERITY_ORDER.get(f.severity, 9)))
    return FileReport(path=path, language=language, findings=findings[:MAX_FINDINGS_PER_FILE])


# --------------------------------------------------------------------------
# Genérico
# --------------------------------------------------------------------------

_CONFLICT_START = re.compile(r"^<{7}(\s|$)")
_CONFLICT_END = re.compile(r"^>{7}(\s|$)")


def _generic_checks(text: str) -> List[Finding]:
    findings = []
    for number, line in enumerate(text.splitlines(), 1):
        if _CONFLICT_START.match(line):
            findings.append(Finding(number, "bug", "marcador de conflito de merge não resolvido"))
        elif _CONFLICT_END.match(line):
            findings.append(Finding(number, "bug", "marcador de conflito de merge não resolvido"))
    return findings


# --------------------------------------------------------------------------
# Python (AST)
# --------------------------------------------------------------------------

def _call_name(func: ast.AST) -> str:
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        prefix = _call_name(func.value)
        return "{}.{}".format(prefix, func.attr) if prefix else func.attr
    return ""


def _is_broad_exception(node: ast.AST) -> bool:
    names = []
    if isinstance(node, ast.Name):
        names = [node.id]
    elif isinstance(node, ast.Tuple):
        names = [element.id for element in node.elts if isinstance(element, ast.Name)]
    return any(name in ("Exception", "BaseException") for name in names)


class _PythonVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.findings: List[Finding] = []

    def _add(self, node: ast.AST, severity: str, message: str) -> None:
        self.findings.append(Finding(getattr(node, "lineno", 1), severity, message))

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is None:
            self._add(node, "aviso", "except sem tipo captura qualquer erro (até Ctrl+C)")
        elif _is_broad_exception(node.type) and len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
            self._add(node, "aviso", "except silencioso: o erro é engolido sem tratamento")
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        defaults = list(node.args.defaults) + [
            default for default in node.args.kw_defaults if default is not None
        ]
        for default in defaults:
            mutable = isinstance(default, (ast.List, ast.Dict, ast.Set))
            if (
                not mutable
                and isinstance(default, ast.Call)
                and isinstance(default.func, ast.Name)
                and default.func.id in ("list", "dict", "set")
            ):
                mutable = True
            if mutable:
                self._add(
                    default,
                    "bug",
                    "argumento padrão mutável em {}() - use None e crie dentro da função".format(node.name),
                )
        self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Compare(self, node: ast.Compare) -> None:
        for op, comparator in zip(node.ops, node.comparators):
            if not isinstance(comparator, ast.Constant):
                continue
            value = comparator.value
            if isinstance(op, (ast.Eq, ast.NotEq)) and value is None:
                self._add(node, "aviso", "compare com None usando 'is' / 'is not'")
            elif isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(value, bool):
                self._add(node, "aviso", "comparação direta com True/False é redundante")
            elif (
                isinstance(op, (ast.Is, ast.IsNot))
                and value is not None
                and value is not Ellipsis
                and not isinstance(value, bool)
            ):
                self._add(node, "bug", "comparação 'is' com literal - use ==")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        name = _call_name(node.func)
        if name in ("eval", "exec"):
            self._add(node, "risco", "{}() executa código arbitrário - cuidado com entradas externas".format(name))
        elif name == "os.system":
            self._add(node, "risco", "os.system() roda via shell - prefira subprocess sem shell")
        elif name.startswith("subprocess."):
            for keyword in node.keywords:
                if (
                    keyword.arg == "shell"
                    and isinstance(keyword.value, ast.Constant)
                    and keyword.value.value is True
                ):
                    self._add(node, "risco", "shell=True com entrada externa pode permitir injeção de comandos")
        self.generic_visit(node)

    def visit_Dict(self, node: ast.Dict) -> None:
        seen = set()
        for key in node.keys:
            if isinstance(key, ast.Constant):
                if key.value in seen:
                    self._add(key, "bug", "chave duplicada no dicionário: {!r}".format(key.value))
                seen.add(key.value)
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        iterator = node.iter
        if (
            isinstance(iterator, ast.Call)
            and isinstance(iterator.func, ast.Name)
            and iterator.func.id == "range"
            and iterator.args
            and isinstance(iterator.args[0], ast.Call)
            and isinstance(iterator.args[0].func, ast.Name)
            and iterator.args[0].func.id == "len"
        ):
            self._add(node, "aviso", "for com range(len(x)) - prefira enumerate(x)")
        self.generic_visit(node)


def _unreachable_code(tree: ast.Module) -> List[Finding]:
    findings = []
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if not isinstance(body, list):
            continue
        for index, statement in enumerate(body[:-1]):
            if isinstance(statement, (ast.Return, ast.Raise, ast.Continue, ast.Break)):
                following = body[index + 1]
                findings.append(
                    Finding(
                        following.lineno,
                        "aviso",
                        "código inalcançável depois de '{}'".format(type(statement).__name__.lower()),
                    )
                )
                break
    return findings


def _unused_imports(tree: ast.Module) -> List[Finding]:
    imported: Dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported[alias.asname or alias.name.split(".")[0]] = node.lineno
        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                continue
            for alias in node.names:
                if alias.name == "*":
                    return []
                imported[alias.asname or alias.name] = node.lineno

    used: Set[str] = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    # Nomes citados em strings (anotações, __all__, registro dinâmico).
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            used.update(re.findall(r"[A-Za-z_]\w*", node.value))

    findings = []
    for name, line in imported.items():
        if name not in used:
            findings.append(Finding(line, "aviso", "import não usado: {}".format(name)))
    return findings


def _open_without_close(tree: ast.Module, text: str) -> List[Finding]:
    if ".close()" in text.replace(" ", ""):
        return []
    inside_with: Set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.With):
            for item in node.items:
                for child in ast.walk(item.context_expr):
                    inside_with.add(id(child))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and _call_name(node.func) == "open" and id(node) not in inside_with:
            return [Finding(node.lineno, "aviso", "open() sem 'with' e sem close() - pode vazar arquivo")]
    return []


def _check_python(text: str) -> List[Finding]:
    findings: List[Finding] = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            compile(text, "<memória>", "exec")
        except SyntaxError as exc:
            findings.append(Finding(exc.lineno or 1, "bug", "erro de sintaxe: {}".format(exc.msg)))
            return findings
        except ValueError as exc:
            findings.append(Finding(1, "bug", "não consegui compilar: {}".format(exc)))
            return findings
        tree = ast.parse(text)
    visitor = _PythonVisitor()
    visitor.visit(tree)
    findings.extend(visitor.findings)
    findings.extend(_unreachable_code(tree))
    findings.extend(_unused_imports(tree))
    findings.extend(_open_without_close(tree, text))
    return findings


# --------------------------------------------------------------------------
# Remoção de strings e comentários (para linguagens "C-like")
# --------------------------------------------------------------------------

def _strip_code(text: str, line_comment: str = "//") -> str:
    """Troca strings, comentários e regex literais por espaços, preservando as linhas."""
    out = []
    index = 0
    length = len(text)
    in_line = False
    in_block = False
    quote = None
    last = ""
    # Um '/' depois desses caracteres costuma abrir um regex, não uma divisão.
    regex_after = set("=(:,[!&|?{};+-*%<>~^")
    while index < length:
        char = text[index]
        following = text[index + 1] if index + 1 < length else ""
        if in_line:
            if char == "\n":
                in_line = False
                out.append(char)
            else:
                out.append(" ")
        elif in_block:
            if char == "*" and following == "/":
                in_block = False
                out.append("  ")
                index += 1
            elif char == "\n":
                out.append(char)
            else:
                out.append(" ")
        elif quote:
            if char == "\\" and following:
                out.append("  ")
                index += 1
            elif char == quote:
                quote = None
                out.append(" ")
                last = ")"
            elif char == "\n" and quote != "`":
                quote = None
                out.append(char)
            else:
                out.append(" ")
        else:
            if char == "/" and following == "/":
                in_line = True
                out.append("  ")
                index += 1
            elif char == "/" and following == "*":
                in_block = True
                out.append("  ")
                index += 1
            elif char == "/" and last in regex_after and following not in (" ", "\t"):
                # Provável regex literal: procura o '/' de fechamento.
                cursor = index + 1
                in_class = False
                closed = False
                while cursor < length and text[cursor] != "\n":
                    current = text[cursor]
                    if current == "\\":
                        cursor += 2
                        continue
                    if current == "[":
                        in_class = True
                    elif current == "]":
                        in_class = False
                    elif current == "/" and not in_class:
                        closed = True
                        break
                    cursor += 1
                if closed:
                    out.append(" " * (cursor - index + 1))
                    index = cursor
                    last = ")"
                else:
                    out.append(char)
            elif char in "\"'`":
                quote = char
                out.append(" ")
            else:
                out.append(char)
                if not char.isspace():
                    last = char
        index += 1
    return "".join(out)


_BRACKET_PAIRS = {")": "(", "]": "[", "}": "{"}


def _check_brackets(clean: str, language: str) -> List[Finding]:
    stack: List[tuple] = []
    line = 1
    for char in clean:
        if char == "\n":
            line += 1
        elif char in "([{":
            stack.append((char, line))
        elif char in ")]}":
            if not stack:
                return [Finding(line, "bug", "fecha '{}' sem nada aberto ({})".format(char, language))]
            opener, opened_at = stack.pop()
            if opener != _BRACKET_PAIRS[char]:
                return [
                    Finding(
                        line,
                        "bug",
                        "'{}' fecha '{}' aberto na linha {}".format(char, opener, opened_at),
                    )
                ]
    if stack:
        opener, opened_at = stack[-1]
        return [Finding(opened_at, "bug", "'{}' aberto aqui nunca foi fechado ({})".format(opener, language))]
    return []


# --------------------------------------------------------------------------
# JavaScript / TypeScript
# --------------------------------------------------------------------------

_IF_CONDITION = re.compile(r"\b(if|while)\s*\(([^)]*)\)")
_SINGLE_EQUAL = re.compile(r"(^|[^=!<>])=([^=>]|$)")


def _check_javascript(text: str) -> List[Finding]:
    findings = []
    clean = _strip_code(text)
    for number, (line, code) in enumerate(zip(text.splitlines(), clean.splitlines()), 1):
        if re.search(r"(?<![=!<>])==(?!=)", code) or re.search(r"(?<![=!<>])!=(?!=)", code):
            findings.append(Finding(number, "aviso", "igualdade fraca (== / !=) - prefira === / !=="))
        if re.search(r"\bvar\s+\w", code):
            findings.append(Finding(number, "aviso", "use let/const no lugar de var"))
        if re.search(r"\bdebugger\b", code):
            findings.append(Finding(number, "aviso", "debugger esquecido no código"))
        if re.search(r"\beval\s*\(", code):
            findings.append(Finding(number, "risco", "eval() executa código arbitrário"))
        for match in _IF_CONDITION.finditer(code):
            if _SINGLE_EQUAL.search(match.group(2)):
                findings.append(Finding(number, "bug", "atribuição dentro de '{}' - era == mesmo?".format(match.group(1))))
        if re.search(r"catch\s*\([^)]*\)\s*\{\s*\}", code):
            findings.append(Finding(number, "aviso", "catch vazio engole o erro"))
    findings.extend(_check_brackets(clean, "JavaScript"))
    return findings


# --------------------------------------------------------------------------
# Linguagens C-like (C, C++, Java, C#, Go, Rust, PHP...)
# --------------------------------------------------------------------------

_UNSAFE_CALLS = (
    (re.compile(r"\bgets\s*\("), "risco", "gets() não tem limite de tamanho - use fgets()"),
    (
        re.compile(r"\b(strcpy|strcat|sprintf)\s*\("),
        "aviso",
        "função sem limite de tamanho - prefira strncpy/strncat/snprintf",
    ),
    (re.compile(r"\b(system|popen)\s*\("), "risco", "execução de comando via shell"),
)


def _check_c_like(text: str, language: str) -> List[Finding]:
    findings = []
    clean = _strip_code(text)
    for number, code in enumerate(clean.splitlines(), 1):
        for pattern, severity, message in _UNSAFE_CALLS:
            if pattern.search(code):
                findings.append(Finding(number, severity, message))
        for match in _IF_CONDITION.finditer(code):
            if _SINGLE_EQUAL.search(match.group(2)):
                findings.append(
                    Finding(number, "bug", "atribuição dentro de '{}' - era == mesmo?".format(match.group(1)))
                )
        if re.search(r"catch\s*\([^)]*\)\s*\{\s*\}", code):
            findings.append(Finding(number, "aviso", "catch vazio engole o erro"))
        if language == "Go" and re.search(r"\bpanic\s*\(", code):
            findings.append(Finding(number, "aviso", "panic() derruba o programa - prefira retornar erro"))
        if language == "Rust" and re.search(r"\.unwrap\s*\(\s*\)", code):
            findings.append(Finding(number, "aviso", ".unwrap() pode causar panic - trate o erro"))
        if language == "PHP" and re.search(r"\b(mysql_\w+|extract)\s*\(", code):
            findings.append(Finding(number, "risco", "função perigosa/obsoleta em PHP"))
    findings.extend(_check_brackets(clean, language))
    return findings


def _check_rust(text: str) -> List[Finding]:
    findings = []
    for number, line in enumerate(text.splitlines(), 1):
        if re.search(r"\bunsafe\b", line):
            findings.append(Finding(number, "aviso", "bloco unsafe - garanta as invariantes de memória"))
    return findings


def _check_go(text: str) -> List[Finding]:
    findings = []
    for number, line in enumerate(text.splitlines(), 1):
        if re.search(r"\berr\s*==\s*nil\s*\{\s*\}", line):
            findings.append(Finding(number, "aviso", "erro verificado mas ignorado"))
    return findings


def _check_ruby(text: str) -> List[Finding]:
    findings = []
    for number, line in enumerate(text.splitlines(), 1):
        if re.search(r"\beval\s*\(", line):
            findings.append(Finding(number, "risco", "eval() executa código arbitrário"))
    return findings


# --------------------------------------------------------------------------
# Shell
# --------------------------------------------------------------------------

def _check_shell(text: str) -> List[Finding]:
    findings = []
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if stripped.startswith("#"):
            continue
        match = re.search(r"\brm\s+-[a-z]*[rf][a-z]*\s+(.+)$", line)
        if match:
            argument = match.group(1).strip()
            if argument.startswith("$") or argument.startswith("`"):
                findings.append(
                    Finding(
                        number,
                        "risco",
                        "rm -rf com variável sem aspas - se vier vazia ou errada, apaga mais do que devia",
                    )
                )
        if re.search(r"\beval\s+", line):
            findings.append(Finding(number, "risco", "eval executa o que estiver na string"))
    return findings


# --------------------------------------------------------------------------
# JSON / TOML / YAML / Markdown / SQL
# --------------------------------------------------------------------------

def _check_json(text: str) -> List[Finding]:
    findings: List[Finding] = []
    duplicates: List[str] = []

    def hook(pairs):
        seen = set()
        for key, _ in pairs:
            if key in seen:
                duplicates.append(key)
            seen.add(key)
        return dict(pairs)

    try:
        json.loads(text, object_pairs_hook=hook)
    except json.JSONDecodeError as exc:
        findings.append(
            Finding(exc.lineno, "bug", "JSON inválido: {} (coluna {})".format(exc.msg, exc.colno))
        )
        return findings
    for key in duplicates:
        matches = [match.start() for match in re.finditer(r'"{}"\s*:'.format(re.escape(key)), text)]
        line = text.count("\n", 0, matches[1]) + 1 if len(matches) >= 2 else 1
        findings.append(Finding(line, "bug", "chave duplicada no JSON: {!r}".format(key)))
    return findings


def _check_toml(text: str) -> List[Finding]:
    if tomllib is None:
        return []
    try:
        tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return [Finding(1, "bug", "TOML inválido: {}".format(exc))]
    return []


def _check_yaml(text: str) -> List[Finding]:
    findings = []
    for number, line in enumerate(text.splitlines(), 1):
        if re.match(r"^ *\t", line):
            findings.append(Finding(number, "bug", "YAML não aceita TAB na indentação - use espaços"))
    return findings


def _check_markdown(text: str) -> List[Finding]:
    fences = sum(1 for line in text.splitlines() if re.match(r"^\s*(```|~~~)", line))
    if fences % 2:
        return [Finding(1, "aviso", "cerca de código (```) não fechada")]
    return []


def _check_sql(text: str) -> List[Finding]:
    findings = []
    line = 1
    for statement in re.split(r";", text):
        lowered = statement.lower()
        if re.search(r"\b(update|delete)\b", lowered) and "where" not in lowered:
            findings.append(Finding(line, "risco", "UPDATE/DELETE sem WHERE - atinge a tabela inteira"))
        if re.search(r"\bselect\s+\*", lowered):
            findings.append(Finding(line, "aviso", "SELECT * dificulta mudanças no esquema"))
        line += statement.count("\n")
    return findings
