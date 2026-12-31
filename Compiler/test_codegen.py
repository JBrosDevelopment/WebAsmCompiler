"""Compile CWeb with both CLIs, compare WAL, then assemble and execute it.

Run with Python, Wasmtime and Node.js on PATH.
"""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WASMTIME = ['wasmtime', 'run', '--dir', '.']
ASSEMBLER = WASMTIME + ['Assembler/bin/assembler.1.5.wal.wasm']
REFERENCE = [sys.executable, '-B', 'PythonTesting/Compiler.py']

PROGRAMS = [
    ((ROOT / 'PythonTesting/compiler-input.cweb').read_text(), """
        wasm.fibonacci(8);
        assert.deepEqual(output, [0, 1, 1, 2, 3, 5, 8, 13]);
    """),
    # Exercise multiple reads and writes through the 16 KiB WASI staging buffer.
    ('/*' + ' ' * 17000 + '*/ export int chunks() { int x = 0;'
     + 'x += 1; ' * 500 + 'return x; }', 'assert.equal(wasm.chunks(), 500);'),
    ("""
        long minimum = -9223372036854775808;
        long maximum = 9223372036854775807;
        export long bounds(int x) {
            if (x) return maximum;
            else return minimum;
        }
        export int partial(int x) { if (x) return 1; }
    """, """
        assert.equal(wasm.bounds(1), 9223372036854775807n);
        assert.equal(wasm.bounds(0), -9223372036854775808n);
        assert.equal(wasm.partial(1), 1);
        assert.throws(() => wasm.partial(0), WebAssembly.RuntimeError);
    """),
    ("""
        int total = (7 * 6 - 1) / 2;
        export int update(int x) {
            total -= x;
            total *= 3;
            return total /= 2;
        }
        export long wide(long x) { x -= 2; x *= 3; return x /= 4; }
        export double real(double x) { x -= 0.25; x *= 1.5; return x /= 2; }
        export float single(float x) { x -= 1; x *= 3; return x /= 2; }
        export int mixed(int x) { x *= 1.5; x -= 0.5; return x /= 2.5; }
    """, """
        assert.equal(wasm.update(25), -7);
        assert.equal(wasm.update(1), -12);
        assert.equal(wasm.wide(10000000002n), 7500000000n);
        assert.equal(wasm.real(2.25), 1.5);
        assert.equal(wasm.single(4), 4.5);
        assert.equal(wasm.mixed(9), 4);
    """),
    ("""
        int grid[3][3];
        export int arrays(int x) {
            int a[3];
            int i = 0;
            a[0] = x;
            a[i++] -= 2;
            a[0] *= 4;
            a[0] /= 3;
            grid[1][2] = a[0]++;
            return i * 100 + grid[1][2] * 10 + a[0];
        }
    """, """
        assert.equal(wasm.arrays(8), 189);
        assert.equal(wasm.arrays(5), 145);
    """),
    ("""
        int twice(int x) { return x * 2; }
        export int loops(int n) {
            int sum = 0;
            while (n > 0) {
                --n;
                if (n == 3) continue;
                if (n == 1) break;
                if (n && (n < 6 || ++sum)) sum += twice(n);
            }
            return sum;
        }
    """, "assert.equal(wasm.loops(7), 35);"),
    (r"""
        double ratio = 1.0 / 3.0;
        export double tiny() { return 0.000001; }
        export double fraction() { return ratio; }
        export int text() { return "hello\n\t\\"; }
        export int next() { return "next"; }
        export int character() { return '\n'; }
    """, """
        assert.ok(Math.abs(wasm.tiny() - 0.000001) < 1e-20);
        assert.ok(Math.abs(wasm.fraction() - 1/3) < 1e-15);
        assert.equal(wasm.text(), 0);
        assert.equal(wasm.next(), 9);
        assert.equal(wasm.character(), 10);
    """),
]

ERRORS = [
    ('void f() { break; }', 'Break Outside Loop'),
    ('void f() { continue; }', 'Continue Outside Loop'),
    ('void f() { const int x = 1; x *= 2; }', 'Assignment to Constant'),
    ('int a = 3 / 0;', 'Division by zero'),
    ('int a[0];', 'Invalid array size'),
    ('void f() { int a[1073741823]; }', 'Invalid memory size'),
    ('void f() { return 42; }', 'Unexpected return value'),
    ('long x = 9223372036854775808;', 'outside signed 64-bit range'),
    ('long x = -9223372036854775809;', 'outside signed 64-bit range'),
    ('long x = -92233720368547758080;', 'outside signed 64-bit range'),
]

DRIVER = """
    const assert = require('node:assert/strict');
    const output = [];
    const env = { print_i32(value) { output.push(value); } };
    const binary = require('node:fs').readFileSync(process.argv[1]);
    const wasm = new WebAssembly.Instance(new WebAssembly.Module(binary), {env}).exports;
"""


def run(command, *args, error=None):
    result = subprocess.run([*command, *args], cwd=ROOT, capture_output=True, timeout=30)
    assert result.returncode == (1 if error else 0), (command, error, result.stdout, result.stderr)
    assert not result.stdout, result.stdout
    if error:
        assert error.encode() in result.stderr, result.stderr
    else:
        assert not result.stderr, result.stderr
    return result.stderr.replace(b'\r\n', b'\n')


def main():
    with tempfile.TemporaryDirectory(dir=ROOT, prefix='.codegen-test-') as tmp:
        folder = Path(tmp).relative_to(ROOT)
        compiler = (folder / 'compiler.wasm').as_posix()
        source = folder / 'input.cweb'
        expected = folder / 'expected.wal'
        actual = folder / 'actual.wal'
        binary = (folder / 'program.wasm').as_posix()
        run(ASSEMBLER, 'Compiler/compiler.0.0.wal', compiler)
        for program, checks in PROGRAMS:
            source.write_text(program)
            run(REFERENCE, source.as_posix(), expected.as_posix())
            run(WASMTIME + [compiler], source.as_posix(), actual.as_posix())
            assert expected.read_bytes() == actual.read_bytes(), (program, expected.read_text(), actual.read_text())
            run(ASSEMBLER, actual.as_posix(), binary)
            run(['node', '-e', DRIVER + checks], binary)

        for program, error in ERRORS:
            source.write_text(program)
            expected.write_bytes(b'unchanged')
            actual.write_bytes(b'unchanged')
            message = run(REFERENCE, source.as_posix(), expected.as_posix(), error=error)
            assert run(WASMTIME + [compiler], source.as_posix(), actual.as_posix(), error=error) == message
            assert expected.read_bytes() == actual.read_bytes() == b'unchanged', program
    print(f'Matched Python and executed {len(PROGRAMS)} programs. Verified {len(ERRORS)} errors.')


if __name__ == '__main__':
    main()
