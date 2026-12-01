import { readFileSync } from "node:fs";

const program = readFileSync("Assembler/bin/fibonacci.wasm");

const imports = {
    env: {
        print_i32: (value) => {
            console.log(value)
        }
    }
}

const module = await WebAssembly.instantiate(program, imports);

module.instance.exports.fibonacci(45);