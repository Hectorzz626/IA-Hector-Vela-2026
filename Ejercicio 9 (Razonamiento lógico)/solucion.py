#!/usr/bin/env python3
"""Ejercicio 9 — Razonamiento lógico: encadenamiento en la biblioteca.

Implementación propia (un solo archivo) de encadenamiento hacia adelante
y hacia atrás sobre cláusulas definidas (AIMA, cap. 9), sobre la base de
la biblioteca descrita en kb/biblioteca.yaml.

Uso:
    python3 solucion.py                                  # las 3 consultas con
                                                          # ambos algoritmos +
                                                          # variante de Luis
    python3 solucion.py --query AccesoNoche(Ana)          # una sola consulta
    python3 solucion.py --query AccesoNoche(Marta) --algo backward
    python3 solucion.py --con-credencial-luis --query AccesoNoche(Luis)
    python3 solucion.py --kb kb/biblioteca.yaml

Semántica implementada (la del ejercicio):
- Hacia adelante: por rondas. En cada ronda las reglas se recorren en el
  orden de la tabla y sus premisas se unifican, en orden, contra los hechos
  conocidos AL EMPEZAR la ronda. Un átomo nuevo no se usa como premisa
  hasta la ronda siguiente. No se re-añade un átomo que ya está. Se sigue
  hasta que una ronda no produce nada nuevo. Al final, la consulta se
  unifica con los hechos; si hay varias respuestas, cuenta la primera en
  el orden en que quedaron los hechos.
- Hacia atrás: se parte de la consulta. Para cada meta se prueban primero
  los hechos y después las reglas, en el orden de la tabla. La primera
  prueba que tiene éxito se acepta, no se buscan más. Si una meta ya está
  en la pila de metas, se corta ese camino. No se añaden hechos que la
  consulta no pida.

Autor: Héctor Jesús Vela Acosta — A21216275 — LCC, UADY.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

# ---------------------------------------------------------------------------
# Átomos y unificación
# ---------------------------------------------------------------------------

_ATOM_RE = re.compile(r"^([A-Za-z_]\w*)\s*(?:\((.*)\))?\s*$")
_STD_VAR_RE = re.compile(r"^([a-z]\w*?)_\d+$")


@dataclass(frozen=True)
class Atom:
    """Un predicado aplicado a términos, p. ej. Estudiante(Ana), Miembro(x)."""

    pred: str
    args: tuple[str, ...] = ()

    def __str__(self) -> str:
        if not self.args:
            return self.pred
        return f"{self.pred}({', '.join(self.args)})"


def parse_atom(text: str) -> Atom:
    text = text.strip()
    match = _ATOM_RE.match(text)
    if not match:
        raise ValueError(f"no se pudo leer el átomo: {text!r}")
    pred, raw_args = match.group(1), match.group(2)
    if raw_args is None or raw_args.strip() == "":
        return Atom(pred, ())
    args = tuple(part.strip() for part in raw_args.split(","))
    if any(not part for part in args):
        raise ValueError(f"argumento vacío en el átomo: {text!r}")
    return Atom(pred, args)


def is_var(term: str) -> bool:
    """Una variable empieza con minúscula (x); una constante, con mayúscula."""
    return bool(term) and term[0].islower()


def _apply_term(term: str, subst: dict[str, str]) -> str:
    seen: set[str] = set()
    while is_var(term) and term in subst and term not in seen:
        seen.add(term)
        term = subst[term]
    return term


def apply_atom(atom: Atom, subst: dict[str, str]) -> Atom:
    return Atom(atom.pred, tuple(_apply_term(a, subst) for a in atom.args))


def unify(a, b, subst: dict[str, str] | None = None) -> dict[str, str] | None:
    """Devuelve el unificador más general (MGU) o None si no unifican."""
    subst = dict(subst) if subst is not None else {}
    if isinstance(a, Atom) and isinstance(b, Atom):
        if a.pred != b.pred or len(a.args) != len(b.args):
            return None
        for left, right in zip(a.args, b.args):
            subst = unify(left, right, subst)
            if subst is None:
                return None
        return subst
    if isinstance(a, Atom) or isinstance(b, Atom):
        return None
    a = _apply_term(a, subst)
    b = _apply_term(b, subst)
    if a == b:
        return subst
    if is_var(a):
        subst[a] = b
        return subst
    if is_var(b):
        subst[b] = a
        return subst
    return None


def _base_var(name: str) -> str:
    """Quita el sufijo de estandarización (x_3 -> x) para mostrar la traza."""
    match = _STD_VAR_RE.match(name)
    return match.group(1) if match else name


def format_subst(subst: dict[str, str]) -> str:
    if not subst:
        return "{}"
    # Dos variables estandarizadas distintas (x_1, x_2) pueden ligarse al
    # mismo valor; se muestra una sola vez cada par variable/valor.
    seen: list[tuple[str, str]] = []
    for k, v in sorted(subst.items()):
        pair = (_base_var(k), v)
        if pair not in seen:
            seen.append(pair)
    parts = ", ".join(f"{k}/{v}" for k, v in seen)
    return "{" + parts + "}"


# ---------------------------------------------------------------------------
# Base de conocimiento (YAML)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Rule:
    rule_id: str
    premises: tuple[Atom, ...]
    head: Atom

    def __str__(self) -> str:
        body = " ∧ ".join(str(p) for p in self.premises) if self.premises else "true"
        return f"{self.rule_id}:  {body}  →  {self.head}"


@dataclass
class KnowledgeBase:
    facts: list[Atom]
    rules: list[Rule]
    query: Atom | None = None

    def copy(self) -> "KnowledgeBase":
        return KnowledgeBase(list(self.facts), list(self.rules), self.query)


def load_kb(path: str | Path) -> KnowledgeBase:
    path = Path(path)
    with path.open(encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    facts = [parse_atom(item) for item in (raw.get("facts") or [])]
    rules = []
    for i, item in enumerate(raw.get("rules") or [], start=1):
        rule_id = str(item.get("id") or f"R{i}")
        premises = tuple(parse_atom(p) for p in (item.get("if") or []))
        head = parse_atom(item["then"])
        rules.append(Rule(rule_id, premises, head))
    query_raw = raw.get("query")
    query = parse_atom(query_raw) if query_raw else None
    return KnowledgeBase(facts, rules, query)


def _standardize(rule: Rule, counter: int) -> Rule:
    """Renombra las variables de la regla para que dos disparos no choquen."""
    mapping: dict[str, str] = {}

    def rename(atom: Atom) -> Atom:
        new_args = []
        for arg in atom.args:
            if is_var(arg):
                mapping.setdefault(arg, f"{arg}_{counter}")
                new_args.append(mapping[arg])
            else:
                new_args.append(arg)
        return Atom(atom.pred, tuple(new_args))

    return Rule(rule.rule_id, tuple(rename(p) for p in rule.premises), rename(rule.head))


# ---------------------------------------------------------------------------
# Encadenamiento hacia adelante
# ---------------------------------------------------------------------------


@dataclass
class Result:
    proved: bool
    subst: dict[str, str] | None
    derived: list[Atom]  # adelante: átomos nuevos inferidos; atrás: metas visitadas
    events: list[str] = field(default_factory=list)


def _satisfy(premises: tuple[Atom, ...], facts: list[Atom],
             subst: dict[str, str]) -> list[dict[str, str]]:
    """Todas las sustituciones que satisfacen las premisas, en orden.

    Las premisas se unifican en orden, probando los hechos en el orden en
    que están; por eso el resultado es determinista.
    """
    if not premises:
        return [subst]
    first, rest = premises[0], premises[1:]
    goal = apply_atom(first, subst)
    results: list[dict[str, str]] = []
    for fact in facts:
        theta = unify(goal, fact, subst)
        if theta is not None:
            results.extend(_satisfy(rest, facts, theta))
    return results


def forward_chain(kb: KnowledgeBase, query: Atom, *, max_rounds: int = 50) -> Result:
    """Deriva TODAS las consecuencias y luego prueba la consulta."""
    facts = list(kb.facts)
    inferred: list[Atom] = []
    events = [
        f"Hechos iniciales ({len(facts)}): {', '.join(str(f) for f in facts)}",
        f"Consulta: {query}",
    ]
    counter = 0
    for round_no in range(1, max_rounds + 1):
        # Foto de los hechos al empezar la ronda: lo nuevo de esta ronda
        # no se usa como premisa hasta la ronda siguiente.
        snapshot = list(facts)
        new_atoms: list[Atom] = []
        events.append(f"--- Ronda {round_no} (hechos al empezar: {len(snapshot)}) ---")
        for rule in kb.rules:
            counter += 1
            fresh = _standardize(rule, counter)
            for theta in _satisfy(fresh.premises, snapshot, {}):
                head = apply_atom(fresh.head, theta)
                if head in facts or head in new_atoms:
                    continue
                new_atoms.append(head)
                inferred.append(head)
                events.append(f"  Dispara {rule.rule_id} {format_subst(theta)}  =>  {head}")
        if not new_atoms:
            events.append("  Sin átomos nuevos: punto fijo alcanzado.")
            break
        events.append(f"  Nuevos en esta ronda: {', '.join(str(a) for a in new_atoms)}")
        facts.extend(new_atoms)
    else:
        events.append("  Se alcanzó max_rounds.")

    for fact in facts:
        theta = unify(query, fact, {})
        if theta is not None:
            events.append(f"Consulta PROBADA: {query}")
            return Result(True, theta, inferred, events)
    events.append(f"Consulta NO probada: {query}")
    return Result(False, None, inferred, events)


# ---------------------------------------------------------------------------
# Encadenamiento hacia atrás
# ---------------------------------------------------------------------------


def backward_chain(kb: KnowledgeBase, query: Atom, *, max_depth: int = 25) -> Result:
    """Prueba la consulta reduciéndola a hechos; no deriva lo que no pide."""
    events = [f"Consulta: {query}"]
    counter = [0]
    goals_visited: list[Atom] = []

    def bc_or(goal: Atom, subst: dict[str, str], depth: int,
              stack: tuple[str, ...]) -> dict[str, str] | None:
        goal = apply_atom(goal, subst)
        pad = "  " * depth
        key = str(goal)
        if key in stack:
            events.append(f"{pad}ciclo: {goal} ya está en la pila de metas — se corta")
            return None
        events.append(f"{pad}meta   {goal}")
        goals_visited.append(goal)

        # Primero los hechos, después las reglas (en el orden de la tabla).
        for fact in kb.facts:
            theta = unify(goal, fact, subst)
            if theta is not None:
                events.append(f"{pad}hecho  {fact}  {format_subst(theta)}")
                return theta

        for rule in kb.rules:
            counter[0] += 1
            fresh = _standardize(rule, counter[0])
            theta = unify(goal, fresh.head, subst)
            if theta is None:
                continue
            events.append(f"{pad}regla  {rule.rule_id}  {format_subst(theta)}")
            answer = bc_and(fresh.premises, theta, depth + 1, stack + (key,))
            if answer is not None:
                return answer
            events.append(f"{pad}<- {rule.rule_id} no prueba {goal}; se prueba la siguiente regla")
        events.append(f"{pad}fallo  {goal}")
        return None

    def bc_and(premises: tuple[Atom, ...], subst: dict[str, str], depth: int,
               stack: tuple[str, ...]) -> dict[str, str] | None:
        if not premises:
            return subst
        first, rest = premises[0], premises[1:]
        theta = bc_or(first, subst, depth, stack)
        if theta is None:
            return None
        return bc_and(rest, theta, depth, stack)

    found = bc_or(query, {}, 0, ())
    proved = found is not None
    events.append("Consulta PROBADA." if proved else "Consulta NO probada.")
    return Result(proved, found, goals_visited, events)


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------


def show_kb(kb: KnowledgeBase) -> None:
    print("Hechos:")
    for fact in kb.facts:
        print(f"  {fact}")
    print("Reglas (en orden):")
    for rule in kb.rules:
        print(f"  {rule}")


def run_one(kb: KnowledgeBase, query: Atom, algo: str) -> None:
    print()
    print("=" * 72)
    print(f"CONSULTA: {query}")
    print("=" * 72)
    if algo in ("forward", "ambos"):
        print("--- Encadenamiento hacia adelante ---")
        res = forward_chain(kb, query)
        for event in res.events:
            print(event)
        print(f"Átomos nuevos inferidos ({len(res.derived)}), en orden: "
              f"{', '.join(str(a) for a in res.derived) or '(ninguno)'}")
        print(f"Resultado hacia adelante: {'PROBADA' if res.proved else 'NO PROBADA'}")
    if algo in ("backward", "ambos"):
        print("--- Encadenamiento hacia atrás ---")
        res = backward_chain(kb, query)
        for event in res.events:
            print(event)
        print(f"Metas visitadas ({len(res.derived)}): "
              f"{', '.join(str(a) for a in res.derived)}")
        print(f"Resultado hacia atrás: {'PROBADA' if res.proved else 'NO PROBADA'}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ejercicio 9: encadenamiento hacia adelante y hacia atrás "
                    "en la base de la biblioteca.")
    parser.add_argument("--kb", default="kb/biblioteca.yaml",
                        help="archivo YAML de la base (por defecto: kb/biblioteca.yaml)")
    parser.add_argument("--query", default=None,
                        help="una consulta, p. ej. AccesoNoche(Ana)")
    parser.add_argument("--algo", choices=["forward", "backward", "ambos"],
                        default="ambos", help="algoritmo a correr (por defecto: ambos)")
    parser.add_argument("--con-credencial-luis", action="store_true",
                        help="añade el hecho TieneCredencial(Luis) antes de correr")
    args = parser.parse_args(argv)

    kb_path = Path(args.kb)
    if not kb_path.exists():
        kb_path = Path(__file__).resolve().parent / args.kb
    kb = load_kb(kb_path)

    print("=" * 72)
    print("EJERCICIO 9 — RAZONAMIENTO LÓGICO: ENCADENAMIENTO EN LA BIBLIOTECA")
    print("=" * 72)
    print(f"Base: {kb_path}")
    show_kb(kb)
    if args.con_credencial_luis:
        kb.facts.append(parse_atom("TieneCredencial(Luis)"))
        print("VARIANTE: se añade el hecho TieneCredencial(Luis)")
        print(f"  Hechos ahora ({len(kb.facts)}): {', '.join(str(f) for f in kb.facts)}")

    queries = ([parse_atom(args.query)] if args.query else
               [parse_atom("AccesoNoche(Ana)"), parse_atom("AccesoNoche(Luis)"),
                parse_atom("AccesoNoche(Marta)")])
    for query in queries:
        run_one(kb, query, args.algo)

    # Variante del reporte: solo en la corrida completa (sin --query).
    if not args.query and not args.con_credencial_luis:
        print()
        print("=" * 72)
        print("VARIANTE DEL REPORTE: se añade TieneCredencial(Luis)")
        print("=" * 72)
        print("Pregunta: ¿AccesoNoche(Luis) queda probada si Luis sí tiene credencial?")
        kb2 = kb.copy()
        kb2.facts.append(parse_atom("TieneCredencial(Luis)"))
        print(f"Hechos ahora ({len(kb2.facts)}): {', '.join(str(f) for f in kb2.facts)}")
        run_one(kb2, parse_atom("AccesoNoche(Luis)"), "ambos")

    print()
    print("=" * 72)
    print("Fin de la corrida.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
