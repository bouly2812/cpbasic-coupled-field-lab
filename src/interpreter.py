import sys
import os
import math
from typing import Dict, List, Tuple, Any
from lexer import tokenize_line, Token
from field_ops import FieldEngine

BUILTIN_FUNCS = {
    "SIN": math.sin,
    "COS": math.cos,
    "TAN": math.tan,
    "SQRT": math.sqrt,
    "ABS": abs,
    "LOG": math.log,
    "EXP": math.exp,
    "INT": int,
    "PI": lambda: math.pi,
}

class ExprParser:
    def __init__(self, tokens: List[Token], env: Dict[str, Any], fields: FieldEngine):
        self.tokens = tokens
        self.pos = 0
        self.env = env
        self.fields = fields

    def peek(self) -> Token | None:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self) -> Token:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def parse(self) -> Any:
        return self.parse_or()

    def parse_or(self) -> Any:
        left = self.parse_and()
        while (tok := self.peek()) and tok.type == "KEYWORD" and tok.value == "OR":
            self.consume()
            right = self.parse_and()
            left = bool(left) or bool(right)
        return left

    def parse_and(self) -> Any:
        left = self.parse_not()
        while (tok := self.peek()) and tok.type == "KEYWORD" and tok.value == "AND":
            self.consume()
            right = self.parse_not()
            left = bool(left) and bool(right)
        return left

    def parse_not(self) -> Any:
        tok = self.peek()
        if tok and tok.type == "KEYWORD" and tok.value == "NOT":
            self.consume()
            return not bool(self.parse_not())
        return self.parse_comparison()

    def parse_comparison(self) -> Any:
        left = self.parse_add_sub()
        tok = self.peek()
        if tok and tok.type == "OP" and tok.value in ("=", "<>", "<", ">", "<=", ">="):
            op = self.consume().value
            right = self.parse_add_sub()
            if op == "=": return left == right
            if op == "<>": return left != right
            if op == "<": return left < right
            if op == ">": return left > right
            if op == "<=": return left <= right
            if op == ">=": return left >= right
        return left

    def parse_add_sub(self) -> Any:
        left = self.parse_mul_div()
        while (tok := self.peek()) and tok.type == "OP" and tok.value in ("+", "-"):
            op = self.consume().value
            right = self.parse_mul_div()
            left = left + right if op == "+" else left - right
        return left

    def parse_mul_div(self) -> Any:
        left = self.parse_power()
        while (tok := self.peek()) and tok.type == "OP" and tok.value in ("*", "/"):
            op = self.consume().value
            right = self.parse_power()
            left = left * right if op == "*" else left / right
        return left

    def parse_power(self) -> Any:
        base = self.parse_unary()
        if (tok := self.peek()) and tok.type == "OP" and tok.value == "^":
            self.consume()
            exp = self.parse_power()
            return base ** exp
        return base

    def parse_unary(self) -> Any:
        tok = self.peek()
        if tok and tok.type == "OP" and tok.value == "-":
            self.consume()
            return -self.parse_unary()
        if tok and tok.type == "OP" and tok.value == "+":
            self.consume()
            return self.parse_unary()
        return self.parse_primary()

    def parse_primary(self) -> Any:
        tok = self.peek()
        if not tok:
            raise SyntaxError("Unerwartetes Zeilenende im Ausdruck")
        if tok.type == "NUMBER":
            self.consume()
            return float(tok.value) if "." in tok.value else int(tok.value)
        if tok.type == "STRING":
            self.consume()
            return tok.value
        if tok.type == "LPAREN":
            self.consume()
            val = self.parse()
            if not self.peek() or self.peek().type != "RPAREN":
                raise SyntaxError("Schließende Klammer ')' erwartet")
            self.consume()
            return val
        if tok.type == "IDENT":
            name = self.consume().value
            if (nxt := self.peek()) and nxt.type == "LPAREN":
                self.consume()
                args = []
                if self.peek() and self.peek().type != "RPAREN":
                    args.append(self.parse())
                    while self.peek() and self.peek().type == "COMMA":
                        self.consume()
                        args.append(self.parse())
                if not self.peek() or self.peek().type != "RPAREN":
                    raise SyntaxError(f"Schließende Klammer ')' nach {name} erwartet")
                self.consume()
                if name in BUILTIN_FUNCS:
                    return BUILTIN_FUNCS[name](*args)
                if name in self.fields.fields:
                    indices = tuple(int(a) for a in args)
                    return self.fields.get(name, indices)
                raise NameError(f"Unbekannte Funktion oder Feld: {name}")
            if name in self.env:
                return self.env[name]
            return 0.0
        raise SyntaxError(f"Unerwartetes Token: {tok}")


class CPBasicInterpreter:
    def __init__(self):
        self.raw_lines: Dict[int, str] = {}
        self.lines: List[Tuple[int, List[Token]]] = []
        self.line_map: Dict[int, int] = {}
        self.env: Dict[str, Any] = {}
        self.fields = FieldEngine()
        self.for_stack: List[Dict[str, Any]] = []
        self.gosub_stack: List[int] = []
        self.pc = 0

    def reset_runtime(self):
        self.env = {}
        self.fields = FieldEngine()
        self.for_stack = []
        self.gosub_stack = []
        self.pc = 0

    def set_line(self, line_num: int, code_part: str):
        stripped = code_part.strip()
        if not stripped:
            self.raw_lines.pop(line_num, None)
        else:
            self.raw_lines[line_num] = stripped
        self._rebuild_program()

    def _rebuild_program(self):
        parsed = []
        for num in sorted(self.raw_lines.keys()):
            tokens = tokenize_line(self.raw_lines[num])
            if tokens:
                parsed.append((num, tokens))
        self.lines = parsed
        self.line_map = {num: idx for idx, (num, _) in enumerate(self.lines)}

    def load_source(self, source: str):
        self.raw_lines.clear()
        for raw_line in source.splitlines():
            stripped = raw_line.strip()
            if not stripped:
                continue
            tokens = tokenize_line(stripped)
            if not tokens:
                continue
            if tokens[0].type != "NUMBER":
                raise SyntaxError(f"Zeilennummer erwartet in: {raw_line}")
            line_num = int(tokens[0].value)
            after_num = stripped[len(tokens[0].value):].strip()
            if after_num:
                self.raw_lines[line_num] = after_num
        self._rebuild_program()

    def eval_expr(self, tokens: List[Token]) -> Any:
        parser = ExprParser(tokens, self.env, self.fields)
        return parser.parse()

    def split_top_level(self, tokens: List[Token], sep_type: str) -> List[List[Token]]:
        parts = []
        current = []
        depth = 0
        for tok in tokens:
            if tok.type == "LPAREN":
                depth += 1
            elif tok.type == "RPAREN":
                depth -= 1
            if depth == 0 and tok.type == sep_type:
                parts.append(current)
                current = []
            else:
                current.append(tok)
        parts.append(current)
        return parts

    def _flatten_statements(self):
        flat = []
        first_idx_for_line = {}
        for line_num, tokens in self.lines:
            subs = [s for s in self.split_top_level(tokens, "COLON") if s]
            if not subs:
                continue
            first_idx_for_line[line_num] = len(flat)
            for s in subs:
                flat.append((line_num, s))
        self.lines = flat
        self.line_map = first_idx_for_line

    def _jump_to_line(self, target: int, line_num: int, kind: str = "GOTO"):
        if target not in self.line_map:
            raise RuntimeError(f"?UNDEF'D LINE NUMBER {target} in {kind} (Zeile {line_num})")
        self.pc = self.line_map[target]

    def run(self):
        self.reset_runtime()
        self._rebuild_program()
        self._flatten_statements()
        while self.pc < len(self.lines):
            line_num, tokens = self.lines[self.pc]
            jumped = self.execute_statement(line_num, tokens)
            if not jumped:
                self.pc += 1

    def execute_statement(self, line_num: int, tokens: List[Token]) -> bool:
        if not tokens:
            return False

        sub_stmts = self.split_top_level(tokens, "COLON")
        if len(sub_stmts) > 1:
            for sub in sub_stmts:
                if not sub:
                    continue
                jumped = self.execute_statement(line_num, sub)
                if jumped:
                    return True
            return False

        head = tokens[0]

        if head.type == "KEYWORD" and head.value == "REM":
            return False

        if head.type == "KEYWORD" and head.value in ("END", "STOP"):
            self.pc = len(self.lines)
            return True

        if head.type == "KEYWORD" and head.value == "DIM":
            items = self.split_top_level(tokens[1:], "COMMA")
            for item in items:
                if len(item) >= 4 and item[0].type == "IDENT" and item[1].type == "LPAREN" and item[-1].type == "RPAREN":
                    fname = item[0].value
                    dim_tokens = self.split_top_level(item[2:-1], "COMMA")
                    shape = tuple(int(self.eval_expr(dt)) for dt in dim_tokens)
                    self.fields.create_field(fname, shape)
                else:
                    raise SyntaxError(f"Ungültige DIM-Syntax in Zeile {line_num}")
            return False

        if (head.type == "KEYWORD" and head.value == "LET") or head.type == "IDENT":
            stmt = tokens[1:] if (head.type == "KEYWORD" and head.value == "LET") else tokens
            eq_idx = next((i for i, t in enumerate(stmt) if t.type == "OP" and t.value == "="), None)
            if eq_idx is None:
                raise SyntaxError(f"Zuweisung '=' erwartet in Zeile {line_num}")
            lhs = stmt[:eq_idx]
            rhs = stmt[eq_idx + 1:]
            val = self.eval_expr(rhs)
            if len(lhs) == 1 and lhs[0].type == "IDENT":
                self.env[lhs[0].value] = val
            elif len(lhs) >= 4 and lhs[0].type == "IDENT" and lhs[1].type == "LPAREN" and lhs[-1].type == "RPAREN":
                fname = lhs[0].value
                idx_tokens = self.split_top_level(lhs[2:-1], "COMMA")
                indices = tuple(int(self.eval_expr(it)) for it in idx_tokens)
                self.fields.set(fname, indices, val)
            else:
                raise SyntaxError(f"Ungültiges Zuweisungsziel in Zeile {line_num}")
            return False

        if head.type == "KEYWORD" and head.value == "INPUT":
            rest = tokens[1:]
            prompt = "? "
            var_tok = None
            if len(rest) >= 3 and rest[0].type == "STRING" and rest[1].type in ("SEMI", "COMMA"):
                prompt = rest[0].value + " "
                var_tok = rest[2]
            elif len(rest) == 1 and rest[0].type == "IDENT":
                var_tok = rest[0]
            else:
                raise SyntaxError(f"Ungültige INPUT-Syntax in Zeile {line_num}")
            raw_in = input(prompt)
            try:
                self.env[var_tok.value] = float(raw_in) if "." in raw_in else int(raw_in)
            except ValueError:
                self.env[var_tok.value] = raw_in
            return False

        if head.type == "KEYWORD" and head.value == "PRINT":
            rest = tokens[1:]
            if not rest:
                print()
                return False
            parts = self.split_top_level(rest, "SEMI")
            out_chunks = []
            for p in parts:
                if not p:
                    continue
                subparts = self.split_top_level(p, "COMMA")
                for sp in subparts:
                    if sp:
                        val = self.eval_expr(sp)
                        if isinstance(val, float):
                            out_chunks.append(f"{val:.6g}")
                        else:
                            out_chunks.append(str(val))
            print(" ".join(out_chunks))
            return False

        if head.type == "KEYWORD" and head.value == "GOTO":
            target = int(self.eval_expr(tokens[1:]))
            self._jump_to_line(target, line_num, "GOTO")
            return True

        if head.type == "KEYWORD" and head.value == "GOSUB":
            target = int(self.eval_expr(tokens[1:]))
            if target not in self.line_map:
                raise RuntimeError(f"?UNDEF'D LINE NUMBER {target} in GOSUB (Zeile {line_num})")
            self.gosub_stack.append(self.pc + 1)
            self.pc = self.line_map[target]
            return True

        if head.type == "KEYWORD" and head.value == "RETURN":
            if not self.gosub_stack:
                raise RuntimeError(f"RETURN ohne GOSUB in Zeile {line_num}")
            self.pc = self.gosub_stack.pop()
            return True

        if head.type == "KEYWORD" and head.value == "FOR":
            if len(tokens) < 6 or tokens[1].type != "IDENT" or tokens[2].value != "=":
                raise SyntaxError(f"Ungültige FOR-Syntax in Zeile {line_num}")
            var_name = tokens[1].value
            to_idx = next((i for i, t in enumerate(tokens) if t.type == "KEYWORD" and t.value == "TO"), None)
            if to_idx is None:
                raise SyntaxError(f"TO fehlt in FOR-Schleife (Zeile {line_num})")
            step_idx = next((i for i, t in enumerate(tokens) if t.type == "KEYWORD" and t.value == "STEP"), None)
            start_val = self.eval_expr(tokens[3:to_idx])
            if step_idx is not None:
                end_val = self.eval_expr(tokens[to_idx + 1:step_idx])
                step_val = self.eval_expr(tokens[step_idx + 1:])
            else:
                end_val = self.eval_expr(tokens[to_idx + 1:])
                step_val = 1
            self.env[var_name] = start_val
            self.for_stack.append({
                "var": var_name,
                "end": end_val,
                "step": step_val,
                "loop_pc": self.pc + 1
            })
            return False

        if head.type == "KEYWORD" and head.value == "NEXT":
            if not self.for_stack:
                raise RuntimeError(f"NEXT ohne FOR in Zeile {line_num}")
            frame = self.for_stack[-1]
            var_name = frame["var"]
            if len(tokens) > 1 and tokens[1].value != var_name:
                raise RuntimeError(f"NEXT {tokens[1].value} passt nicht zu FOR {var_name} in Zeile {line_num}")
            self.env[var_name] += frame["step"]
            cond = (self.env[var_name] <= frame["end"]) if frame["step"] >= 0 else (self.env[var_name] >= frame["end"])
            if cond:
                self.pc = frame["loop_pc"]
                return True
            else:
                self.for_stack.pop()
                return False

        if head.type == "KEYWORD" and head.value == "IF":
            then_idx = next((i for i, t in enumerate(tokens) if t.type == "KEYWORD" and t.value == "THEN"), None)
            if then_idx is None:
                raise SyntaxError(f"THEN fehlt in IF-Anweisung (Zeile {line_num})")
            else_idx = next((i for i, t in enumerate(tokens) if t.type == "KEYWORD" and t.value == "ELSE"), None)
            cond = self.eval_expr(tokens[1:then_idx])
            if else_idx is not None:
                then_tokens = tokens[then_idx + 1:else_idx]
                else_tokens = tokens[else_idx + 1:]
            else:
                then_tokens = tokens[then_idx + 1:]
                else_tokens = []
            chosen = then_tokens if cond else else_tokens
            if chosen:
                if len(chosen) == 1 and chosen[0].type == "NUMBER":
                    target = int(chosen[0].value)
                    self._jump_to_line(target, line_num, "IF...THEN")
                    return True
                return self.execute_statement(line_num, chosen)
            return False

        # --- Feld-Operatoren ---
        # COHERE TARGET, SOURCE, KAPPA [, DAMP]
        if head.type == "KEYWORD" and head.value == "COHERE":
            args = self.split_top_level(tokens[1:], "COMMA")
            kappa = float(self.eval_expr(args[2]))
            damp = float(self.eval_expr(args[3])) if len(args) > 3 else 0.0
            self.fields.cohere(args[0][0].value, args[1][0].value, kappa, damp)
            return False

        if head.type == "KEYWORD" and head.value == "RESONATE":
            args = self.split_top_level(tokens[1:], "COMMA")
            c0 = float(self.eval_expr(args[2])) if len(args) > 2 else 299792458.0
            alpha = float(self.eval_expr(args[3])) if len(args) > 3 else 1.0
            self.fields.resonate(args[0][0].value, args[1][0].value, c0, alpha)
            return False

        if head.type == "KEYWORD" and head.value == "EVOLVE":
            args = self.split_top_level(tokens[1:], "COMMA")
            dt = float(self.eval_expr(args[3])) if len(args) > 3 else 0.05
            self.fields.evolve(args[0][0].value, args[1][0].value, args[2][0].value, dt)
            return False

        if head.type == "KEYWORD" and head.value == "LIMEN":
            args = self.split_top_level(tokens[1:], "COMMA")
            out_var = args[0][0].value
            fname = args[1][0].value
            thresh = float(self.eval_expr(args[2]))
            self.env[out_var] = self.fields.limen(fname, thresh)
            return False

        if head.type == "KEYWORD" and head.value == "SIPHON":
            args = self.split_top_level(tokens[1:], "COMMA")
            self.fields.siphon(args[0][0].value, args[1][0].value, float(self.eval_expr(args[2])))
            return False

        # FEED FIELD_NAME, AMP [, "MODE" [, FREQ]]
        if head.type == "KEYWORD" and head.value == "FEED":
            args = self.split_top_level(tokens[1:], "COMMA")
            fname = args[0][0].value
            amp = float(self.eval_expr(args[1]))
            mode = str(self.eval_expr(args[2])) if len(args) > 2 else "COS"
            freq = float(self.eval_expr(args[3])) if len(args) > 3 else 0.4
            self.fields.feed(fname, amp, mode, freq)
            return False

        # STATS FIELD_NAME
        if head.type == "KEYWORD" and head.value == "STATS":
            args = self.split_top_level(tokens[1:], "COMMA")
            fname = args[0][0].value
            st = self.fields.stats(fname)
            self.env["STAT_MIN"] = st["min"]
            self.env["STAT_MAX"] = st["max"]
            self.env["STAT_MEAN"] = st["mean"]
            self.env["STAT_FLUX"] = st["flux"]
            print(f"STATS {fname}: MIN={st['min']:.6g} MAX={st['max']:.6g} MEAN={st['mean']:.6g} FLUX={st['flux']:.6g}")
            return False

        if head.type == "KEYWORD" and head.value == "BARPLOT":
            args = self.split_top_level(tokens[1:], "COMMA")
            fname = args[0][0].value
            width = int(self.eval_expr(args[1])) if len(args) > 1 else 32
            self.fields.barplot(fname, width)
            return False

        if head.type == "KEYWORD" and head.value == "GRAD":
            args = self.split_top_level(tokens[1:], "COMMA")
            self.fields.gradient(args[0][0].value, args[1][0].value)
            return False

        if head.type == "KEYWORD" and head.value == "FLUX":
            args = self.split_top_level(tokens[1:], "COMMA")
            self.env[args[0][0].value] = self.fields.flux(args[1][0].value)
            return False

        if head.type == "KEYWORD" and head.value == "EXPORT":
            args = self.split_top_level(tokens[1:], "COMMA")
            if len(args) < 2 or args[0][0].type != "STRING":
                raise SyntaxError(f"EXPORT erwartet Dateinamen und mindestens ein Feld (Zeile {line_num})")
            filepath = args[0][0].value
            fnames = [a[0].value for a in args[1:]]
            self.fields.export_json(filepath, fnames, self.env)
            return False

        if head.type == "KEYWORD" and head.value == "IMPORT":
            args = self.split_top_level(tokens[1:], "COMMA")
            if len(args) != 1 or args[0][0].type != "STRING":
                raise SyntaxError(f"IMPORT erwartet genau einen Dateinamen als String (Zeile {line_num})")
            self.fields.import_json(args[0][0].value, self.env)
            return False

        raise SyntaxError(f"Unbekannte Anweisung in Zeile {line_num}: {head.value}")


def start_repl():
    print("=============================================")
    print(" CPBasic v3.2 - Field, Limen & Feeder Core ")
    print(" Befehle: LIST | RUN | NEW | SAVE | LOAD | EXIT")
    print("=============================================")
    print("READY.")
    interp = CPBasicInterpreter()
    while True:
        try:
            line = input()
        except (EOFError, KeyboardInterrupt):
            print("\nBYE.")
            break
        stripped = line.strip()
        if not stripped:
            continue
        upper = stripped.upper()

        if upper in ("EXIT", "QUIT"):
            print("BYE.")
            break
        elif upper == "NEW":
            interp.raw_lines.clear()
            interp._rebuild_program()
            interp.reset_runtime()
            print("READY.")
        elif upper == "LIST":
            for num in sorted(interp.raw_lines.keys()):
                print(f"{num} {interp.raw_lines[num]}")
            print("READY.")
        elif upper == "RUN":
            try:
                interp.run()
            except Exception as e:
                print(f"?ERROR: {e}")
            print("READY.")
        elif upper.startswith("SAVE "):
            fname = stripped[5:].strip().strip('"')
            with open(fname, "w", encoding="utf-8") as f:
                for num in sorted(interp.raw_lines.keys()):
                    f.write(f"{num} {interp.raw_lines[num]}\n")
            print(f"SAVED TO {fname}")
            print("READY.")
        elif upper.startswith("LOAD "):
            fname = stripped[5:].strip().strip('"')
            if not os.path.exists(fname):
                print(f"?FILE NOT FOUND: {fname}")
            else:
                with open(fname, "r", encoding="utf-8") as f:
                    interp.load_source(f.read())
                print(f"LOADED {fname}")
            print("READY.")
        else:
            parts = stripped.split(maxsplit=1)
            if parts[0].isdigit():
                num = int(parts[0])
                rest = parts[1] if len(parts) > 1 else ""
                interp.set_line(num, rest)
            else:
                try:
                    toks = tokenize_line(stripped)
                    interp.execute_statement(0, toks)
                except Exception as e:
                    print(f"?ERROR: {e}")
                print("READY.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        start_repl()
    else:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            code = f.read()
        interp = CPBasicInterpreter()
        interp.load_source(code)
        interp.run()
