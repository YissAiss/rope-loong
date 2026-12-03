# -*- coding: utf-8 -*-
import ast
import io
import os
import sys
import tokenize


def strip_docstrings(src):
    tree = ast.parse(src)
    lines = src.splitlines(keepends=True)
    edits = []

    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = getattr(node, 'body', None)
        if not body:
            continue
        first = body[0]
        if not (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)):
            continue
        edits.append((first.lineno, first.end_lineno, len(body) == 1, first.col_offset))

    for lineno, end_lineno, sole, col in sorted(edits, key=lambda e: e[0], reverse=True):
        start = lineno - 1
        if sole:
            indent = lines[start][:col]
            if not indent.strip():
                indent = ' ' * col
            lines[start:end_lineno] = [indent + 'pass\n']
        else:
            del lines[start:end_lineno]

    return ''.join(lines)


def strip_comments(src):
    lines = src.splitlines(keepends=True)
    drop = []
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT:
            row = tok.start[0]
            col = tok.start[1]
            line = lines[row - 1]
            body = line[:col]
            if body.strip():
                lines[row - 1] = body.rstrip() + ('\n' if line.endswith('\n') else '')
            else:
                drop.append(row - 1)
    for idx in reversed(drop):
        del lines[idx]
    return ''.join(lines)


def clean(path):
    src = io.open(path, encoding='utf-8').read()
    try:
        out = strip_docstrings(src)
        out = strip_comments(out)
        out = out.lstrip('\n').rstrip() + '\n'
        compile(out, path, 'exec')
    except SyntaxError as exc:
        print('FAIL  %s : %s' % (path, exc))
        return False
    io.open(path, 'w', encoding='utf-8', newline='\n').write(out)
    print('ok    %s  %d -> %d lines' % (path, src.count('\n'), out.count('\n')))
    return True


def main(paths):
    bad = 0
    for p in paths:
        if not clean(p):
            bad += 1
    print('failed files:', bad)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
