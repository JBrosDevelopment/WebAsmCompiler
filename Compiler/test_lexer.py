"""Compare the WAL lexer, parser and symbolizer against PythonTesting/Compiler.py.

Run with Python, Node.js and Wasmtime on PATH. Extra exports are added only
to a temporary test module.
"""
import importlib.util
import json
from pathlib import Path
import random
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

# Expected symbol IDs for identifier nodes in AST allocation order. Check the
# actual declaration independently of the comparison with the Python reference.
EXPECTED_BINDINGS = {
    'int a; int b; int f() { return b; }': [2],
    'int x; int f(int x) { { int x = 3; x++; } return x; }': [4, 3],
    'int first() { return second(); } int second() { return first(); }': [2, 1],
}


def parser_inputs():
    yield from [
        '', '// comment only', (ROOT / 'PythonTesting/compiler-input.cweb').read_text(),
        'int char = 1;', 'char x;', 'const int a = 0; float b; double c; long d;',
        'import int external(int a, double b); export void wrapper() { external(1, 2.5); }',
        'int f(); void g() {} int h(int n) { return n; }',
        'int f(int n) { while (n > 0) { if (n == 2) return n; else n--; } return 0; }',
        'void f() { { const int n = 1; } if (a) if (b) f(); else g(); return; }',
        'int a[]; int b[2][1 + 3]; int f() { b[i][j] = a[k]; return b[i][j]; }',
        'int f() { a = b = c; ++i; i++; --j; j--; return calls()(a, b + 1)[0]; }',
        'int f() { return (x + 2) * -y / 3; }', 'int f() { return !~*&x; }',
        'int f() { return "a b"; }', "int x = 'a';", 'int x = 1 /* foo */ + 2;',
        'int', 'int 3;', 'int a', 'int a =', 'int a = ;', 'void f(',
        'int f(int) {}', 'import int f() {}', 'int a[1;', 'void f() {',
        'int f() { return (1; }', 'int f() { g(1,); }', 'int f() { x += 1; }',
        'void f() { break; }', 'if (1) {}', 'const', 'int a = x[ ];',
        'int a = 3.2.1;', 'int a = "oops', '/*',
    ]
    operators = '= || && | ^ & == != < > <= >= << >> + - * / %'.split()
    for first in operators:
        for second in operators:
            yield f'int x = a {first} b {second} c;'
    # A flat expression exhausts the AST memory without deep recursion.
    yield 'int x = ' + ' + '.join(['1'] * 32768) + ';'


def symbolizer_inputs():
    yield from [
        '', 'int a;', *EXPECTED_BINDINGS,
        'int a = b; int b = 3;', 'const int a = 5; export int b = a;',
        'int f(int x) { return f(x); }', 'void f(); void g() { f(); }',
        'int f() { return h(g()); } import int g(); import int h(int a);',
        'import int a(); int x; export int f() { return a() + b(); } import int b();',
        'int f(int x, int y) { int z = x + y; return z; }',
        'void f(int a) { int b; { int c; { int d; d = b + c + a; } } }',
        'void f() { { int i; i = 1; } { int i; i = 2; } }',
        'int f(int a) { int b; return a; } int g(int b) { int a; return b; }',
        'int a[4]; int f(int i) { a[i] = -i; return a[i]; }',
        'int f(int i) { while (i) { if (i > 2) --i; else i = i - 1; } return i; }',
        'int a; int b; int c; void f() { a = b = c; }',
        'void f() { return; }', 'int a = missing;', 'int f() { return missing(); }',
        'void f() { { int a; } a++; }', 'void f(int x) {} void g() { x++; }',
        'int f(int x) { return y; int y; }', 'int a[2]; int f() { return a[bad]; }',
        'int foo; int fool; int bar; int f() { return fool + bar + foo; }',
    ]
    for depth in range(1, 9):
        yield 'int f(int n) {' + '{ int n = 1; ' * depth + 'n++; }' * depth + 'return n; }'
    # Exercise symbol and token indices that occupy more than one byte.
    yield ''.join(f'int value{i};' for i in range(260)) + 'int f() { return value259; }'


def run(*args):
    result = subprocess.run(args, cwd=ROOT, capture_output=True, timeout=60)
    if result.returncode:
        raise AssertionError(result.stderr.decode(errors='replace'))
    return result.stdout


def main():
    spec = importlib.util.spec_from_file_location('reference_compiler', ROOT / 'PythonTesting/Compiler.py')
    reference = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reference)
    source = (ROOT / 'Compiler/compiler.0.0.wal').read_text()
    globals_block = re.search(r'define_globals 0[^\n]*\n(.*?)\nend', source, re.S)[1]
    globals_map = {name: index * 4 for index, name in enumerate(re.findall(r'^\s+i32 (\w+)', globals_block, re.M))}
    token_values = {name: value for name, value in vars(reference).items()
                    if name.startswith(('other_', 'res_', 'op_')) and isinstance(value, int)}
    tests = []

    def case(text, function='lex', args=(), **setup):
        text = text.encode('ascii') if isinstance(text, str) else text
        tests.append(dict(source=list(text), function=function, args=list(args), **setup))

    # Full token streams: comments, boundaries, every token family, escapes.
    examples = [
        '', ' \t\n\r\v\f', '#', '#ignored\nname', '//comment', '/*comment*/',
        'a/**/b // trailing\n c', '/* outer /* still one comment */ end',
        'export import if else while return break continue struct typedef const',
        'char void float double int long', 'exported Import _a A0 a_b charlie',
        '== += -= *= /= %= &= |= ^= <= >= != >> << && || ++ -- ~=',
        '- = + [ ] { } | \\ ; : , < . > / ? ! @ $ % ^ & * ( ) ` ~',
        '0 123 0.5 .5 5. -1 +2 1-2 1+2 . - .25',
        '"" "hello world" \'x\' \' \'',
        r'''"\" \' \? \\ \a \b \f \n \r \t \v"''',
        r'''"\xA \x1234 \0 \07 \123 \1234" '\xFF' '\123' '\n' '\\' '\"' '\'' ''',
        '"; // /* # are text"',
        'a' * 255, '"' + 'x' * 253 + '"',
        '# comment\r\nconst int value = 123;\n',
        (ROOT / 'PythonTesting/compiler-input.cweb').read_text(),
    ]
    for text in examples:
        case(text)
    for text in [
        '123abc', '1.2.3', '.5x', '0x10', '1e3', '"unterminated', "'unterminated",
        '"line\nbreak"', '"line\rbreak"', '"escaped\\\nnewline"', '"escaped\\\rnewline"',
        '"trailing\\', '/* unterminated', "''", "'ab'", r"'\q'", r'"\x"',
        r'"\8"', "'\\1234'", 'a' * 256, '"' + 'x' * 254 + '"',
        'first\n  "bad\\q"', 'first\n  1.2.3', 'first\n  /* unfinished', '\x01', '\0',
    ]:
        case(text)

    # Exact helper boundaries, including guard arithmetic near signed i32 limits.
    for name in ('isWhiteSpace', 'skipWhiteSpace', 'isIndexDegit', 'isAlphabetic',
                 'isIdentifierStart', 'isIdentifierPart', 'isOperator', 'getEndOfWord',
                 'isComment', 'getDoubleOperator', 'getOperator', 'isNumberStart', 'isHexDigit'):
        for index in (-1, 0, 1, 5, 6, 2147483647):
            case(' a9_.#', name, [index])
    for value in range(128):
        for name in ('getOperator', 'isWhiteSpace', 'isIdentifierStart', 'isNumberStart', 'isHexDigit'):
            case(bytes([value]), name, [0])
    for width in range(2, 9):  # The current Python lexer defines equals2 through equals8.
        word = 'abcdefghij'[:width]
        for index, length, chars in [
            (0, width, word), (0, width - 1, word), (0, width, word[:-1] + 'z'),
            (-1, width, word), (1, width, word), (2147483647, width, word),
        ]:
            case(word, 'equals' + str(width), [index, length, *map(ord, chars)])
    for name in ('isKeyword', 'isType', 'isValidIdentifier', 'isNumber', 'getTypeId'):
        for text in ('if', 'const', 'int', '_id9', '123', '.5', '1.', '.', '1.2.3', 'ab!', '++'):
            for length in (0, len(text), len(text) + 1):
                case(text, name, [0, length])
    case('a b c', capacity=18)
    case('a b c d', capacity=18)
    case('name', capacity=5)
    case('a b', token_count=7)  # Python lex resets its pointer, not token_count.
    for value in (-1, 0, 1, 32, 33):
        case('', 'update_lexer_stack_pointer', [value], capacity=32)
    for value in (-1, 0, 255, 256):
        case('', 'write_to_lexer_stack', [value])
    case('', 'write_to_lexer_stack', [1], capacity=0)
    for value in (-1, 0, 0x12345678, 0x7fffffff):
        case('', 'write_lexer_stack_i32', [0, value])
    case('', 'write_lexer_stack_i32', [1, 123])
    case('', 'write_lexer_stack_i32', [0, 123], capacity=3)
    for address in (-1, 0, 1, 4, 2147483647):
        case('', 'read_lexer_stack_i32', [address], initial_bytes=[0x78, 0x56, 0x34, 0x12])
    for args in ((0, 1, 0), (256, 1, 0), (1, 0, 0), (1, 256, 0),
                 (1, 1, -1), (1, 2, 0), (1, 2147483647, 1)):
        case('x', 'write_token', args)

    randomizer = random.Random(12012)
    atoms = ['name', '_id2', 'const', 'int', 'return', '0', '.5', '5.', '123', '+=',
             '!=', '>>', '(', ')', '{', '}', ';', r'"hello\n"', "'x'", '/*note*/']
    for _ in range(150):
        case(' '.join(randomizer.choice(atoms) for _ in range(randomizer.randrange(1, 35))))
    for _ in range(150):
        case(''.join(randomizer.choice('a0_ .+/*#\n\t\\\'"=;') for _ in range(randomizer.randrange(1, 40))))
    case('a ' * (1048576 // 6 + 1))  # Exhaust the actual 1 MiB token buffer.

    lexer_cases = len(tests)
    for text in parser_inputs():
        case(text, 'parse')
    parser_cases = len(tests) - lexer_cases
    for text in symbolizer_inputs():
        case(text, 'symbolize', identifiers=EXPECTED_BINDINGS.get(text))
    symbol_state = ['symbol_pointer', 'current_scope', 'current_function',
                    'function_count', 'import_count', 'global_count', 'local_count']

    output = []
    reference.print_string = lambda value: output.append(value.split('\0', 1)[0])
    reference.print_i32 = lambda value: output.append(str(value))
    reference.print_char = lambda value: output.append(chr(value & 255))
    for test in tests:
        resolving = test['function'] == 'symbolize'
        parsing = resolving or test['function'] == 'parse'
        if resolving:
            reference.binding_buffer[:] = [0] * reference.binding_buffer_length
            reference.scope_buffer[:] = [0] * reference.scope_buffer_length
        if parsing:
            # Each source file starts in a fresh module. Clear old lookahead at EOF.
            reference.lexer_buffer[:reference.lexer_stack_pointer] = [0] * reference.lexer_stack_pointer
            reference.token_index = reference.root_node = 0
            reference.parser_pointer = reference.NODE_LENGTH
        reference.source_buffer = test['source']
        reference.stack_length = len(test['source'])
        reference.lexer_stack_length = test.get('capacity', 1048576)
        initial = test.get('initial_bytes', [])
        reference.lexer_stack_pointer = len(initial)
        reference.token_count = test.get('token_count', 0)
        reference.lexer_buffer[:len(initial)] = initial
        output.clear()
        result = None
        status = 0
        try:
            if parsing:
                reference.lex()
            if resolving:
                reference.parse()
            result = getattr(reference, test['function'])(*test['args'])
            if resolving:
                reference.print_symbol_table()
            elif parsing:
                reference.print_ast(reference.root_node)
        except SystemExit as error:
            status = error.code
        test['expected'] = dict(
            result=result, status=status,
            # The existing WAL runtime uses the compiler's prefix for runtime errors.
            stderr=''.join(output).replace('Assembler: ', 'Compiler: '),
            pointer=reference.lexer_stack_pointer, count=reference.token_count,
            bytes=bytes(reference.lexer_buffer[:reference.lexer_stack_pointer]).hex(),
        )
        if parsing:
            test['expected'].update(index=reference.token_index, root=reference.root_node,
                                    ast=bytes(reference.parser_buffer[:reference.parser_pointer]).hex())
        if resolving:
            nodes = reference.parser_pointer // reference.NODE_LENGTH
            test['expected'].update(
                state={name: getattr(reference, name) for name in symbol_state},
                symbols=bytes(reference.symbol_buffer[:reference.symbol_pointer]).hex(),
                bindings=bytes(reference.binding_buffer[:nodes * reference.BINDING_LENGTH]).hex(),
                scopes=bytes(reference.scope_buffer[:nodes * reference.SCOPE_LENGTH]).hex(),
            )

    node_script = r'''
const fs = require('node:fs'), assert = require('node:assert/strict');
const payload = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const moduleBytes = fs.readFileSync(process.argv[3]);
const moduleObject = new WebAssembly.Module(moduleBytes);
let instance, stderr = '';
const imports = {wasi_snapshot_preview1: {}};
for (const {name} of WebAssembly.Module.imports(moduleObject)) {
    imports.wasi_snapshot_preview1[name] = () => { throw Error('Unexpected WASI call: ' + name); };
}
class Exit { constructor(status) { this.status = status; } }
imports.wasi_snapshot_preview1.proc_exit = status => { throw new Exit(status); };
imports.wasi_snapshot_preview1.fd_write = (fd, iovs, count, written) => {
    assert.equal(fd, 2);
    const data = new DataView(instance.exports.memory.buffer);
    let total = 0;
    for (let i = 0; i < count; i++) {
        const pointer = data.getUint32(iovs + i * 8, true);
        const length = data.getUint32(iovs + i * 8 + 4, true);
        stderr += Buffer.from(instance.exports.memory.buffer, pointer, length).toString('ascii');
        total += length;
    }
    data.setUint32(written, total, true);
    return 0;
};
instance = new WebAssembly.Instance(moduleObject, imports);
const data = new DataView(instance.exports.memory.buffer);
const source = new Uint8Array(instance.exports.test_source.buffer);
const lexer = Buffer.from(instance.exports.test_lexer.buffer);
const parser = Buffer.from(instance.exports.test_parser.buffer);
const symbols = Buffer.from(instance.exports.test_symbols.buffer);
const bindings = Buffer.from(instance.exports.test_binding.buffer);
const scopes = Buffer.from(instance.exports.test_scope.buffer);
const get = name => data.getUint32(payload.globals[name], true);
const set = (name, value) => data.setUint32(payload.globals[name], value, true);
for (const [name, value] of Object.entries(payload.tokens)) assert.equal(get(name), value, name);
assert.equal(get('parser_pointer'), 16);
assert.equal(get('parser_stack_length'), parser.length);
assert.equal(get('symbol_pointer'), 24);
assert.equal(get('symbol_buffer_length'), symbols.length);
assert.equal(get('binding_buffer_length'), bindings.length);
assert.equal(get('scope_buffer_length'), scopes.length);
for (let i = 0; i < payload.tests.length; i++) {
    const test = payload.tests[i];
    const resolving = test.function === 'symbolize';
    const parsing = resolving || test.function === 'parse';
    if (resolving) {
        bindings.fill(0);
        scopes.fill(0);
    }
    if (parsing) {
        lexer.fill(0, 0, get('lexer_stack_pointer'));
        set('token_index', 0);
        set('root_node', 0);
        set('parser_pointer', 16);
    }
    source.fill(0); source.set(test.source);
    const initial = test.initial_bytes || [];
    lexer.set(initial);
    set('stack_length', test.source.length);
    set('lexer_stack_length', test.capacity ?? 1048576);
    set('lexer_stack_pointer', initial.length);
    set('token_count', test.token_count || 0);
    stderr = '';
    let result = null, status = 0;
    try {
        if (parsing) instance.exports.test_lex();
        if (resolving) instance.exports.test_parse();
        result = instance.exports['test_' + test.function](...test.args) ?? null;
        if (resolving) instance.exports.test_print_symbol_table();
        else if (parsing) instance.exports.test_print_ast(get('root_node'), 0);
    }
    catch (error) { if (error instanceof Exit) status = error.status; else throw error; }
    const actual = {result, status, stderr, pointer: get('lexer_stack_pointer'),
                    count: get('token_count'), bytes: lexer.subarray(0, get('lexer_stack_pointer')).toString('hex')};
    if (parsing) Object.assign(actual, {index: get('token_index'), root: get('root_node'),
        ast: parser.subarray(0, get('parser_pointer')).toString('hex')});
    if (resolving) {
        const nodeBytes = (get('parser_pointer') / 16) * 4;
        actual.state = Object.fromEntries(payload.symbolState.map(name => [name, get(name)]));
        actual.symbols = symbols.subarray(0, get('symbol_pointer')).toString('hex');
        actual.bindings = bindings.subarray(0, nodeBytes).toString('hex');
        actual.scopes = scopes.subarray(0, nodeBytes).toString('hex');
        if (test.identifiers) {
            const ids = [];
            for (let node = 1; node * 16 < get('parser_pointer'); node++) {
                if (parser[node * 16] === 12) ids.push(bindings.readUInt32LE(node * 4));
            }
            assert.deepEqual(ids, test.identifiers, Buffer.from(test.source).toString('ascii'));
        }
    }
    // WebAssembly i32 results are exposed as signed JS integers.
    if (typeof test.expected.result === 'number' || typeof test.expected.result === 'boolean')
        test.expected.result = Number(test.expected.result) | 0;
    try { assert.deepEqual(actual, test.expected); }
    catch (error) {
        console.error('Case', i, test.function, test.args, JSON.stringify(Buffer.from(test.source).toString('ascii').slice(0, 300)));
        throw error;
    }
}
console.log('Matched Python for ' + payload.lexerCases + ' lexer, ' + payload.parserCases +
    ' parser and ' + (payload.tests.length - payload.lexerCases - payload.parserCases) + ' symbolizer cases.');
'''
    with tempfile.TemporaryDirectory(prefix='.lexer-test-', dir=ROOT) as directory:
        temporary = Path(directory)
        def relative(file):
            return Path(file).relative_to(ROOT).as_posix()
        assembler = temporary / 'assembler.wasm'
        run('wasmtime', 'run', '--dir', '.', 'Assembler/bin/assembler.1.2.wal.wasm',
            'Assembler/assembler.1.3.wal', relative(assembler))
        exports = '\n'.join(f'    define_export test_{name} FUNCTION_KIND $f_{name}'
                            for name in sorted({test['function'] for test in tests}))
        exports += '\n    define_export test_source MEMORY_KIND $m_source\n    define_export test_lexer MEMORY_KIND $m_lexer\n'
        exports += '    define_export test_parser MEMORY_KIND $m_parser\n    define_export test_print_ast FUNCTION_KIND $f_print_ast\n'
        for name in ('symbols', 'binding', 'scope'):
            exports += f'    define_export test_{name} MEMORY_KIND $m_{name}\n'
        exports += '    define_export test_print_symbol_table FUNCTION_KIND $f_print_symbol_table\n'
        position = source.index('SECTION_END', source.index('SECTION SECTION_EXPORT'))
        instrumented = temporary / 'compiler.wal'
        instrumented.write_text(source[:position] + exports + source[position:])
        binary = temporary / 'compiler.wasm'
        run('wasmtime', 'run', '--dir', '.', relative(assembler), relative(instrumented), relative(binary))
        payload = temporary / 'cases.json'
        payload.write_text(json.dumps(dict(globals=globals_map, tokens=token_values, tests=tests,
                                           lexerCases=lexer_cases, parserCases=parser_cases,
                                           symbolState=symbol_state)))
        driver = temporary / 'compare.cjs'
        driver.write_text(node_script)
        print(run('node', str(driver), str(payload), str(binary)).decode(), end='')


if __name__ == '__main__':
    main()
