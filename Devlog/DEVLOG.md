# Web Assembly Compiler

This Project is to folliow the evolution of the Computers from opcode to programming languages. First is to learn the opcodes and how to run programs in web assembly binary. After I do this, I will create my own Assembly language for the web assembly binary. Once I have that, I can create my own C type programming language that will compile into my Assembly language and then into the web assembly binary.

**[WEB ASSEMBLY OPCODES](.\Opcodes.md)**

# Contents

- [Web Assembly Compiler](#web-assembly-compiler)
- [Contents](#contents)
- [Setting Up WebAsm](#setting-up-webasm)
  - [First Program](#first-program)
  - [Insert Data into Program](#insert-data-into-program)
- [Assembler](#assembler)
  - [First Step, Replacing Characters](#first-step-replacing-characters)
  - [Second Step, Input is Text and Output is bytes](#second-step-input-is-text-and-output-is-bytes)
  - [Third Step, Define the Assembly Language](#third-step-define-the-assembly-language)
    - [Encoding Bytes](#encoding-bytes)
    - [Comments](#comments)
    - [Assembler Variables](#assembler-variables)
    - [Defining Sections](#defining-sections)
    - [TYPE Section](#type-section)
    - [IMPORT Section](#import-section)
    - [FUNCTION Section](#function-section)
    - [MEMORY Section](#memory-section)
    - [EXPORT Section](#export-section)
    - [CODE Section](#code-section)
    - [DATA Section *\[Added in Assembler.0.5\]*](#data-section-added-in-assembler05)
    - [CUSTOM Section *\[Added in Assembler.1.1\]*](#custom-section-added-in-assembler11)
    - [Define Keywords *\[Added in Assembler.1.1\]*](#define-keywords-added-in-assembler11)
      - [define\_strings *\[Added in Assembler.1.3\]*](#define_strings-added-in-assembler13)
    - [Python Assembler Equivalent](#python-assembler-equivalent)
    - [Implementing the Assembler in WebAsm](#implementing-the-assembler-in-webasm)
    - [Bootstrapping and Adding Versions](#bootstrapping-and-adding-versions)
      - [assembler.0.3 - Error Handling](#assembler03---error-handling)
      - [assembler.0.4 - Adding ascii keyword](#assembler04---adding-ascii-keyword)
      - [assembler.0.5 - Adding sleb keyword, adding the DATA section, and optimizing assembler](#assembler05---adding-sleb-keyword-adding-the-data-section-and-optimizing-assembler)
      - [assembler.0.6 - Added Strings to Data Section, Fixed Bug by adding Error Message, and optimized assembler with `sleb`](#assembler06---added-strings-to-data-section-fixed-bug-by-adding-error-message-and-optimized-assembler-with-sleb)
      - [assembler.0.7 - Encoding Floating Points Numbers](#assembler07---encoding-floating-points-numbers)
      - [assembler.0.8 - Increased Symbol Memory](#assembler08---increased-symbol-memory)
  - [Finalizing the Assembler](#finalizing-the-assembler)
    - [WASI](#wasi)
      - [WASI Hello World Example](#wasi-hello-world-example)
    - [Adding WASI to the Assembler](#adding-wasi-to-the-assembler)
      - [assembler.1.0 - Adding WASI to the Assembler](#assembler10---adding-wasi-to-the-assembler)
      - [assembler.1.1 - `define` directives](#assembler11---define-directives)
      - [assembler.1.2 - Updated assembler codebase](#assembler12---updated-assembler-codebase)
      - [assembler.1.3 - define\_strings keyword](#assembler13---define_strings-keyword)
      - [assembler.1.4 - SECTION\_GLOBAL and `define_global`](#assembler14---section_global-and-define_global)
      - [assembler.1.5 - Added Floating point and Memory keywords](#assembler15---added-floating-point-and-memory-keywords)
- [Compiler](#compiler)
  - [Converting CWeb to WAL example](#converting-cweb-to-wal-example)
  - [Outlining CWeb Version 1](#outlining-cweb-version-1)
  - [Beginning Work](#beginning-work)
    - [Lexer](#lexer)
    - [Parser](#parser)
    - [Symbolizer](#symbolizer)
    - [Codegen](#codegen)

# Setting Up WebAsm

## First Program

First thing I did was set up a javascript file that would load a `wasm` file and run it. I use program.wasm as the target. I also had to create a function to create the file and fill it with the binary data. With the help of ChatGPT to guide me, I was able to make a simple program that would run and I used node js for fast console output. 

I created a program that would add two numbers and print the result. I used the `print_i32` function from the `env` module to print the result. The program is very simple, but it was a good starting point for me to learn how to create a web assembly binary file.

Here is the Binary that I used to create the `program.wasm` file.

```js
// HEADER
0x00, 0x61, 0x73, 0x6D, // magic number
0x01, 0x00, 0x00, 0x00, // version

// TYPE
0x01, 0x08,  // 01 = Type Section, 08= length of section in `8` bytes
0x02, // There are 2 function types

0x60, 0x01, 0x7F, 0x00, // 60=function type, 01=1 parameter, 7F=i32, 00=0 return values
0x60, 0x00, 0x00, // 60=function type, 00=0 parameters, 00=0 return values

// IMPORT
0x02, 0x11, // 02 = Import Section, 11= length of section in `17` bytes
0x01, // 01 = 1 import
0x03, 0x65, 0x6E, 0x76, // 03 = length of module name, "env"; rest = "env"
0x09, 0x70, 0x72, 0x69, 0x6E, 0x74, 0x5F, 0x69, 0x33, 0x32, // 09= length of function name, print_i32
0x00, 0x00, // 00 = import kind (function), 00 = type index (0)

// FUNCTION
0x03, 0x02, // 03 = Function Section, 02= length of section in `2` bytes
0x01, // 01 = 1 function
0x01, // 01 = type index (1)

// EXPORT
0x07, 0x08, // 07 = Export Section, 08= length of section in `8` bytes
0x01, // 01 = 1 export
0x04, 0x6D, 0x61, 0x69, 0x6E, // 04 = length of export name, "main"; rest = "main"
0x00, 0x01, // 00 = export kind (function), 01 = function index (1)

// CODE SECTION
0x0A, 0x0B, // 0A = Code Section, 08= length of section in `11` bytes
0x01, // 01 = number of function bodies
0x09, // 09 = size of function body in `9` bytes
0x00, // 00 = local variable count (0)
0x41, 0x06, // 41 = i32.const, 06 = value 6
0x41, 0x07, // 41 = i32.const, 07 = value 7
0x6A, // 6A = i32.add
0x10, 0x00, // 10 = call, 00 = function index (print_i32)
0x0B // 0B = end
```

And it sure enough outputed:

```
13
```

The psuedocode for the program is as follows:

```js
import from "env" function print_i32(i32) -> void

function main() -> void {
    print_i32(add(6, 7))
}
```

## Insert Data into Program

Okay we're going to try to effect the output with some input from the javascript file. I will create a file named, input.cwa (custom web assembly), then I will read this file in javascript and convert it into binary and feed it into the webasm program. I will do this by exporting a memory page inside the program.wasm file. 

To do this, I added a memory output to the wasm program.wasm file.

```js
// MEMORY
0x05, 0x03, // 05 = Memory Section, 03= length of section in `3` bytes
0x01, // 01 = 1 page of memory (65,536 bytes)
0x00, 0x01, // 00 = limit flags (0 = no max), 01 = minumum size (1)

// ... later in the program.wasm file:

// export "memory"
0x06, 0x6D, 0x65, 0x6D, 0x6F, 0x72, 0x79, // 06 = length of export name, "memory"; rest = "memory"
0x02, 0x00, // 02 = export kind (memory), 00 = memory index (0)
```

I also wanted to pass `byteLength` as a parameter into the main function. I needed to update the Type section in the program.wasm file.

```js
// main(i32) -> void
0x60, 0x01, 0x7F, 0x00, // 60=function type, 00=1 parameters, 7F=i32, 00=0 return values
```

And then after I added it as an export to the javascript part so that I could access it.

```js
const memory = instance.exports.memory;
const bytes = new Uint8Array(memory.buffer);
const byteLength = 3;
// test bytes
bytes[0] = 10;
bytes[1] = 20;
bytes[2] = 30;

// Start the program and pass the byteLength parameter into the function
instance.exports.main(byteLength);
```

To access the memory, I used `i32.load8_u` (`0x2D`) to load a single byte from memory. Then I made a loop using `loop` (`0x03`). After a bit of time figuring out how that all works and counting the amount of bytes in the program again and again, I ended with the opcode version using 39 bytes for the new main function with a working loop:

```js
// This is the pseudo code version of the opcode for the updated main function taking a total of 39 bytes
function main(byteLength: i32) -> void {
    var index: i32 = 0
    var sum: i32 = 0
    block loop:
        sum = (memory[index] as i32) + sum
        print_i32(memory[index])
        index = index + 1
        if index < byteLength {
            goto loop
        }
    end
    print_i32(sum)
}
```

The above code is coded really weird with the `block` and the `goto` statement, but that is closest way of writing this code in a more readable format. The way Web Assembly works, there is no exact loop that then loops back to the beginning. it does use an opcode named loop, but it is more of a block than a loop. It also has a branch `br` (`0x0C`) and a conditional branch `br_if` (`0x0D`), and these will return to a depth defined, or can also break if you return to a  surrounding block. But also if the code reaches the `end` of the loop it breaks instead of looping back. It's interesting the way it works but once you understand it it makes sense.

# Assembler

## First Step, Replacing Characters

So for the assembler, we're going to start with replacing characters from the input and then converting that into the opcode. Say `add` is `a` and such, if the character is not in the list it will just ignore it. This way we can start making the assembler and then later have this a little bit more usable assembler and integrate on top of it.

Here is the psuedo code version of the opcode binary in the program.wasm

```js
import from "env" function print_i32(i32) -> void
import from "env" function write_char(i32) -> void

function main() -> void {
    var bytes: i32 = 0
    var char: i32 = 0
    var lastWasEOF: i32 = 0

    block loop:
        char = memory[bytes]
        bytes = bytes + 1

        // commonly used opcodes
        if char == 97 { // unicode for `a`
            char = 0x6A // opcode for `add`
        }
        if char == 105 { // unicode for `i`
            char = 0x41 // opcode for `i32.const`
        }
        if char == 99 { // unicode for `c`
            char = 0x10 // opcode for `call`
        }
        if char == 103 { // unicode for `g`
            char = 0x20 // opcode for `i32.get`
        }
        if char == 115 { // unicode for `s`
            char = 0x21 // opcode for `i32.set`
        }
        if char == 108 { // unicode for `l`
            char = 0x2D // opcode for `i32.load8_u`
        }

        if lastWasEOF == 1 && char == ENDOFFILEBYTE {
            break // technically branches out of depth
        }
        
        lastWasEOF = if char == ENDOFFILEBYTE {
            1
        } else {
            0
        }

        write_char(char)

        goto loop
    end
    
    print_i32(bytes)
}
```

## Second Step, Input is Text and Output is bytes

Okay so the next step is to make the Input a text file and the output bytes. Right now, it has no idea when a byte is an instruction and when a byte is a number or such. Unfortunately we can not use the program from the first step to work on this, because any number input will just be the byte value and not the ASCI code for the number.

```js
import from "env" function print_i32(i32) -> void
import from "env" function write_char(i32) -> void

function main() -> void {
    var bytes: i32 = 0
    var char: i32 = 0
    var cmd: i32 = 0
    var number: i32 = 0
    var startWord: i32 = 0
    var wordLength: i32 = 0
    var stateCMD: i32 = 1 // 0=not command byte, 1=next byte is command, 2=byte is command

    block loop:
        char = memory[bytes]
        bytes = bytes + 1

        if char == ENDOFFILEBYTE {
            break
        }

        if char == '\n' as i32 {
            stateCMD = 1 // next byte is command
            startWord = bytes + 1
        }

        else if char == ' ' as i32 || char == '\t' as i32 || char == ';' as i32 {
            if stateCMD == 2 { // End Of Command
                stateCMD = 0
                cmd = WordToCMD(startWord, wordLength)

                if cmd == 0xFB { // check for error
                    print_i32(0xFB)
                    return
                }
                
                write_char(cmd)
            }
            else if stateCMD == 0 { // End Of Argument
                number = WordToI32(startWord, wordLength)

                if number == 0xFC { // check for error
                    print_i32(0xFC)
                    return
                }

                writeULEB128(number)
            }
            startWord = bytes + 1 // next byte is start of word
            wordLength = 0
            goto loop
        }

        // if valid char
        else if (char >= 'a' && char <= 'z') || (char >= 'A' && char <= 'Z') || (char >= '0' && char <= '9') || char == '_' {
            if stateCMD == 1 {
                stateCMD = 2
            }
            wordLength = wordLength + 1
        } else {
            print_i32(0xFD) // error code invalid char
            return
        }

        goto loop
    end

    // END OF FILE SEQUENCE
    write_char(0xFE)
    
    print_i32(bytes)
}

function WordToCMD(startWord: i32, wordLength: i32) -> i32 {
    if wordLength == 3 && memory[startWord] == 'a' && memory[startWord + 1] == 'd' && memory[startWord + 2] == 'd' {
        return 0x6A // opcode for `i32.add`
    }
    if wordLength == 3 && memory[startWord] == 'm' && memory[startWord + 1] == 'u' && memory[startWord + 2] == 'l' {
        return 0x6C // opcode for `i32.mul`
    }
    if wordLength == 3 && memory[startWord] == 's' && memory[startWord + 1] == 'u' && memory[startWord + 2] == 'b' {
        return 0x6B // opcode for `i32.sub`
    }
    if wordLength == 3 && memory[startWord] == 'a' && memory[startWord + 1] == 'n' && memory[startWord + 2] == 'd' {
        return 0x71 // opcode for `i32.and`
    }
    if wordLength == 2 && memory[startWord] == 'o' && memory[startWord + 1] == 'r'  {
        return 0x72 // opcode for `i32.or`
    }
    if wordLength == 3 && memory[startWord] == 's' && memory[startWord + 1] == 'h' && memory[startWord + 2] == 'r'  {
        return 0x76 // opcode for `i32.shr_u`
    }
    if wordLength == 5 && memory[startWord] == 'c' && memory[startWord + 1] == 'o' && memory[startWord + 2] == 'n' && memory[startWord + 3] == 's' && memory[startWord + 4] == 't' { 
        return 0x41 // opcode for `i32.const`
    }
    if wordLength == 4 && memory[startWord] == 'c' && memory[startWord + 1] == 'a' && memory[startWord + 2] == 'l' && memory[startWord + 3] == 'l' {
        return 0x10 // opcode for `call`
    }
    if wordLength == 3 && memory[startWord] == 'g' && memory[startWord + 1] == 'e' && memory[startWord + 2] == 't' { 
        return 0x20 // opcode for `local.get`
    }
    if wordLength == 3 && memory[startWord] == 's' && memory[startWord + 1] == 'e' && memory[startWord + 2] == 't' { 
        return 0x21 // opcode for `local.set`
    }
    if wordLength == 4 && memory[startWord] == 'l' && memory[startWord + 1] == 'o' && memory[startWord + 2] == 'a' && memory[startWord + 3] == 'd' { 
        return 0x2D // opcode for `i32.load8_u`
    }
    if wordLength == 2 && memory[startWord] == 'i' && memory[startWord + 1] == 'f' { 
        return 0x04 // opcode for `if`
    }
    if wordLength == 4 && memory[startWord] == 'e' && memory[startWord + 1] == 'l' && memory[startWord + 2] == 's' && memory[startWord + 3] == 'e' { 
        return 0x05 // opcode for `else`
    }
    if wordLength == 5 && memory[startWord] == 'b' && memory[startWord + 1] == 'l' && memory[startWord + 2] == 'o' && memory[startWord + 3] == 'c' && memory[startWord + 4] == 'k' { 
        return 0x02 // opcode for `block`
    }
    if wordLength == 4 && memory[startWord] == 'l' && memory[startWord + 1] == 'o' && memory[startWord + 2] == 'o' && memory[startWord + 3] == 'p' { 
        return 0x03 // opcode for `loop`
    }
    if wordLength == 3 && memory[startWord] == 'e' && memory[startWord + 1] == 'n' && memory[startWord + 2] == 'd' { 
        return 0x0B // opcode for `end`
    }
    if wordLength == 2 && memory[startWord] == 'b' && memory[startWord + 1] == 'r' { 
        return 0x0C // opcode for `br`
    }
    if wordLength == 5 && memory[startWord] == 'b' && memory[startWord + 1] == 'r' && memory[startWord + 2] == '_' && memory[startWord + 3] == 'i' && memory[startWord + 4] == 'f' { 
        return 0x0D // opcode for `br_if`
    }
    if wordLength == 3 && memory[startWord] == 'r' && memory[startWord + 1] == 'e' && memory[startWord + 2] == 't' { 
        return 0x0F // opcode for `return`
    }
    if wordLength == 2 && memory[startWord] == 'e' && memory[startWord + 1] == 'q' { 
        return 0x46 // opcode for `i32.eq`
    }
    if wordLength == 2 && memory[startWord] == 'n' && memory[startWord + 1] == 'q' { 
        return 0x47 // opcode for `i32.nq`
    }
    if wordLength == 2 && memory[startWord] == 'l' && memory[startWord + 1] == 't' { 
        return 0x49 // opcode for `i32.lt_u`
    }
    if wordLength == 2 && memory[startWord] == 'l' && memory[startWord + 1] == 'e' { 
        return 0x4D // opcode for `i32.le_u`
    }
    if wordLength == 2 && memory[startWord] == 'g' && memory[startWord + 1] == 't' { 
        return 0x4B // opcode for `i32.gt_u`
    }
    if wordLength == 2 && memory[startWord] == 'g' && memory[startWord + 1] == 'e' { 
        return 0x4F // opcode for `i32.ge_u`
    }
    return 0xFB
}

function WordToI32(startWord: i32, wordLength) -> i32 {
    var char: i32 = 0
    var digit: i32 = 0
    var product: i32 = 0
    var index: i32 = 0
    loop: // no block because no need to break out, instead code reaches 'end' and breaks
        char = memory[startWord + index]

        if char < '0' as i32 || char > '9' {
            return 0xFC
        }

        digit = char - 48
        product = product * 10 + digit

        index = index + 1
        if index < wordLength {
            goto loop
        } // else, reaches 'end' and breaks
    end

    return product
}

function IntoULEB128(number: i32) -> i32 {
    var byte: i32 = number & 0x7F

    if number >= 128 {
        byte = byte | 0x80
    }

    return byte
}

function WriteULEB128(number: i32) -> void {
    var byte: i32 = 0

    loop: // no block because no need to break out, instead code reaches 'end' and breaks
        byte = IntoULEB128(number)
        write_char(byte)

        number = number >> 7

        if number > 0 {
            goto loop
        } // else, reaches 'end' and breaks
    end
}

/*
example input code
const 1
load 0 0
const 3
add
call 0 
*/
```

Surprisingly, after a lot of work, it worked! This is not the end goal though. This assembler is extremely limited, and only really works with the CODE section of the WebAsm binary. Even though I worked so hard to get this one to work, I'm going to scrap it for now and start going over what I want the assembly language to look like.

## Third Step, Define the Assembly Language

The assembly language needs to have the following goals:
- [x] Be extremely simple to map to binary
- [x] Assemble all WebAsm sections, not just the CODE section
  - This includes importing and exporting functions, defining memory, and defining functions
- [ ] Be able to look at the assembly language and understand what the program is doing. This is especially true with the other Sections, when defining functions or memory
  - This didn't really happen to work that well with the way the assembler was set up, so I might make this better in the future, but for now it will be a little more complex to read than I would like.
- [x] Be relatively easy to program the assembler in the WebAsm binary
- [x] Does not need to have complete mapping of WebAsm opcodes, just enough to be able to write a simple program

Some of these goals are simple enough, others are more complex.

### Encoding Bytes

Right now, we want to be able to encode number and bytes in a bunch of different ways for simplicity. We'll use prefixes to define how the number or byte is encoded. The following are the prefixes that will be used:

- `hex` - Hexadecimal, 2 bytes per digit, e.g. `hex FF` = 255
- `bin` - Binary, 8 bytes per digit, e.g. `bin 11111111` = 255
- `uleb` - Unsigned LEB128, e.g. `uleb 255` = 255
- `str` - String, e.g. `str Hello` = 72 101 108 108 111
  - Remember usually the length of strings is required before the string, so use `uleb 3 str abc` to encode the string "abc" with the length of 3 before it.
- `ascii` [*[Added in assembler.0.4]*](#assembler04---adding-ascii-keyword) - Encodes a single ASCII character as a positive signed LEB128 value for instructions: `ascii a` = `97` but the bytes are `0xE1 0x00`.
  - ASCII values below 64 use one byte; values from 64 through 127 require two bytes to preserve the positive sign.
  - `str` writes raw bytes. For example, `str a` emits `0x61`, which `i32.const` interprets as `-31` because its immediate uses signed LEB128.
  - Use `ascii` for character constants and `str` for raw string data, such as import and export names.
- `sleb` [*[Added in assembler.0.5]*](#assembler05---adding-sleb-keyword-adding-the-data-section-and-optimizing-assembler) - Encodes in Signed LEB128, e.g. `sleb -50`
  - This is useful for the CODE section especially with `i32.const` which expects its immidiete to be in SLEB 128 format.
- `float32` [*[Added in assembler.0.7]*](#assembler07---encoding-floating-points-numbers) - Encodes 4 byte floating point numbers: `float32 1.5` = `00 00 C0 3F`
  - This data type is only useful for operands that expect floating point numbers like `f32.const`
- `float64` [*[Added in assembler.0.7]*](#assembler07---encoding-floating-points-numbers) - Encodes 8 byte floating point numbers: `float 1.5` = `00 00 00 00 00 00 F8 3F`
  - This data type is only useful for operands that expect floating point numbers like `f64.const`

### Comments

I think comments would be a nice touch and not hard to add so the `;` will start a comment and will continue until the end of the line. The assembler will ignore everything after the `;` on that line.

### Assembler Variables

The `$` will be used to access a variable that can be used later in the program. The `#` will be used to define it. The variable will be replaced with the value of the variable when the assembler sees it. The value is required to be in integer format. The following is an example of how to define and use a variable:

```
; define
#<variable_name> <value>
; access
$<variable_name>
```

This can be anywhere in a line, for example `FUNCTION uleb 1 i32 #main_type 0` is valid and will replace `$main_type` with `0` when the assembler sees it in the future. In this line, `const $main_type` is the same as `const 0`.

### Defining Sections

To define a section, we will use the following syntax:

```
SECTION <section_name> 
; contents
END_SECTION
```

This will allow the assembler to start counting bytes when it sees the `SECTION` keyword, and stop counting when it sees the `END_SECTION` keyword. The section name will be a predefined that will convert to the binary section name. The following are the section names that will be used:

- `SECTION_HEADER` - Header Section -> Converts to `0x00, 0x61, 0x73, 0x6D, 0x01, 0x00, 0x00, 0x00`
- `SECTION_TYPE` - Type Section -> Converts to `0x01`
- `SECTION_IMPORT` - Import Section -> Converts to `0x02`
- `SECTION_FUNCTION` - Function Section -> Converts to `0x03`
- `SECTION_MEMORY` - Memory Section -> Converts to `0x05`
- `SECTION_EXPORT` - Export Section -> Converts to `0x07`
- `SECTION_CODE` - Code Section -> Converts to `0x0A`
- `SECTION_DATA` *[Added in assembler.0.5]* - Data Section -> Converts to `0x0B`

More might come later but these are the main sections we'll use for now.

### TYPE Section

The Type Section will translate directly into bytes, but it will be easier to read and write than just straight bytes because terms like `FUNCTION` -> `0x60` and `i32` -> `0x7F` will be used. The following is an example of how to define a function type in the TYPE section:

```
SECTION SECTION_TYPE
FUNCTION uleb 3 i32 i32 i32 uleb 1 i32 #three_in_1_out 0
FUNCTION uleb 1 i32 uleb 0 #print_i32_type 1
SECTION_END
```

The `uleb 3 i32 i32 i32` are the parameters of the function, and the `i32` is the return type of the function.

The `$three_in_1_out` and `$print_i32_type` are the labels that can be used to reference this type later. If `$three_in_1_out` is used later in the program, it will be replaced with the index -> `0` because it's the first type defined.

### IMPORT Section

The Import sections will also directly translate into bytes. These use strings so the `str` encoding will be used for the module and function names. The following is an example of how to define an import in the IMPORT section:

```
SECTION SECTION_IMPORT
uleb 3 str env uleb 9 str print_i32 FUNCTION_KIND $print_i32_type
SECTION_END
```

`FUNCTION_KIND` is a predefined that will convert to `0x00` for the import kind. The `$print_i32_type` is the label that was defined in the TYPE section, and it will be replaced with the index of the type when the assembler sees it.

### FUNCTION Section

The Function section is pretty simple, it just defines the functions that will be used in the CODE section.

```
SECTION SECTION_FUNCTION
#main 0 $main_type
#other_func 1 $three_in_1_out
SECTION_END
```

The `#main` and `#other_func` are labels defined in the TYPE_SECTION and they translate to the index of the type that corrosponds to the function. The `$main_type` and `$three_in_1_out` are the labels that were defined in the TYPE section, and they will be replaced with the index of the type when the assembler sees them.

### MEMORY Section

The memory section won't be used much in the beginning, so for now I will just keep it simple and it translates directly into bytes. The following is an example of how to define a memory in the MEMORY section:

```
SECTION SECTION_MEMORY
; 1 page of memory, no max, min size 1 page. Define variable for memory index 0
uleb 1 uleb 0 uleb 1 #memory 0
SECTION_END
```

### EXPORT Section

The export section is also pretty simple, it just defines the functions that will be exported from the program. The following is an example of how to define an export in the EXPORT section:

```
SECTION SECTION_EXPORT
uleb 2 
uleb 4 str main FUNCTION_KIND $main
uleb 6 str memory MEMORY_KIND $memory
SECTION_END
```

### CODE Section

The CODE section is where the main program code will be defined. This is where the bulk of the assembly language will be used. Every opcode that will be supported will have a defined keyword that will translate to the opcode. `FUNCTION_START` and `FUNCTION_END` will be used to track how many bytes are in the function declaration.. The following is an example of how to define a function in the CODE section:

```
SECTION SECTION_CODE
uleb 2

FUNCTION_START ; main function
    uleb 0 ; declaration group
    i32.const uleb 6
    i32.const uleb 7
    i32.add
    call $print_i32
    end
FUNCTION_END

FUNCTION_START ; other_func function
    uleb 1 ; declaration group
    uleb 3 i32 #x 0 #y 1 #z 2 ; local variables
    
    block NO_RETURN @block1
        loop NO_RETURN @loop1
            local.get $x
            local.get $y
            i32.mul
            local.get $z
            i32.mul
            local.set $x
            
            local.get $x
            i32.const uleb 500
            i32.lt
            br_if ^block1
        end
    end
    local.get $x
    return
    end
FUNCTION_END

SECTION_END
```

You can view the opcodes for the above code in the [Opcodes.md](Opcodes.md) file.

The `@` and the `^` are used to define and reference labels for the `block`, `loop`, and `br_if` opcodes. The `@block1` and `@loop1` are labels that can be used to reference the block and loop, and the `^block1` is used to reference the block when using the `br_if` opcode. This is to make it easier to use brances in the language instead of counting the depth.

### DATA Section [*[Added in Assembler.0.5]*](#assembler05---adding-sleb-keyword-changing-constant-strings-and-optimizing-assembler)

This section was added in assembler.0.5 update. In this section you can define values to be stored in memory during initialization before the code gets executed. This is useful especially for strings. 

```
SECTION SECTION_DATA
	<count>

	<0 = active, 1 = passive>
	<destination address defined through `i32.const` and `end`>
	<bytes length>
	<data raw bytes>
	
    ; example
    uleb 0
	i32.const $destination end
	uleb 12
	str Hello hex 20 str World!

SECTION_END
```

### CUSTOM Section [*[Added in Assembler.1.1]*](#assembler11---define-directives)

This section will be assembled into the binary but is ignored by the WebAssembly runtime. This means any data in this section will not effect the output of the wasm file.

```
SECTION SECTION_CUSTOM
uleb 0 uleb 1 ; this can be for testing purposes or for whatever but doesn't effect output. 
SECTION_END
```

### Define Keywords [*[Added in Assembler.1.1]*](#assembler11---define-directives)

* `define_type FUNCTION <parameters> -> <result>` \
  Types: i32, i64, f32, f64. Use void for no parameters or no result. \
  Example: `define_type FUNCTION f64 f64 -> f64` \
  Generated symbol: `$t_f64_f64__f64`.
* `define_import <module> <name> FUNCTION_KIND <type index>` \
  Example: `define_import env print_i32 FUNCTION_KIND $t_i32__void` \
  Generated symbol: `$f_env_print_i32`. 
* `define_import <module> <name> MEMORY_KIND <flags> <min> [<max>]` \
  Example: `define_import env memory MEMORY_KIND 0 1` \
  Generated symbol: `$m_env_memory`.
* `define_function <type index> <name>` \
  Example: `define_function $t_void__void main` -> $f_main. \
  Function bodies must follow declaration order. 
* `define_memory <flags> <min> [<max>] <name>` \
  Example: `define_memory 1 1 2 working` -> $m_working \
  Flags 0: minimum only. Flags 1: minimum and maximum. \
  Sizes are 64 KiB pages; 0 <= min <= max <= 65536 when max is supplied. \
  Imported and defined memories are separate. Imported indices come first. \
  Shared memory and memory64 are not supported by these directives.
* `define_export <name> FUNCTION_KIND <function index>`
* `define_export <name> MEMORY_KIND <memory index>` \
  Export names must be unique across all kinds.
* `define_code none`
* `define_code <type> <parameter name> [<type> <parameter name> ...]` \
  Follow with define_locals none, or: \
  `define_locals <type> <local name> [<type> <local name> ...]` \
  Finish with code_end. Each local generates its own variable `$name`. \
  It writes the function's final end opcode. \
  Use end only for nested blocks/loops/ifs inside a DEFINE body. \
  Locals follow parameters and preserve source order, including mixed types.
* `define_data active <offset> STRING "text"`
* `define_data active <offset> STRING_NT "text"`
* `define_data active <offset> DATA <length> <raw bytes>` \
  `STRING_NT` includes a trailing null terminating zero. Active segments target memory 0. \
  For passive segments, use passive instead of active and OMIT the offset: \
  `define_data passive STRING "text"`
* [*[Added in Assembler.1.4]*](#assembler14---section_global-and-define_global) `define_global <MUTABLE/IMMUTABLE> <NAME> <TYPE> <VALUE>` \
  Example, `define_global MUTABLE count i32 0` \
  Generated Symbol: `$gl_count`

Example program using these features:
```
SECTION_HEADER

SECTION SECTION_TYPE
define_type FUNCTION void -> void
define_type FUNCTION f64 -> void
define_type FUNCTION f64 f64 -> f64
SECTION_END

SECTION SECTION_IMPORT
define_import env print_f64 FUNCTION_KIND $t_f64__void
SECTION_END

SECTION SECTION_FUNCTION
define_function $t_void__void main
define_function $t_f64_f64__f64 something
SECTION_END

SECTION SECTION_EXPORT
define_export main FUNCTION_KIND $f_main
SECTION_END

SECTION SECTION_CODE
    define_code none
        define_locals none
        f64.const float64 1.55
        f64.const float64 7.99
        call $f_something
        call $f_env_print_f64
    code_end

    define_code f64 a f64 b
        define_locals 
            f64 c
            f64 d
        local.get $a
        local.get $b
        f64.mul
        local.set $c
        local.get $a
        local.get $b
        f64.div_s
        local.tee $d
        
        local.get $c
        f64.add
    code_end
SECTION_END
```

#### define_strings [*[Added in Assembler.1.3]*](#assembler13---define_strings-keyword)

Assembler 1.3 added the `define_strings` and `define_globals` keywords.

`define_strings` is used to easily define a string. STRING is normal string, STRING_NT is a null terminated string, adding `\0` to the end of the string automatically. This is usefull because escape characters are not supported

```
define_strings <starting_address> 
    <name>  <STRING or STRING_NT> <" string "> ; generates $s_name variable
end
```

It can be used like this:

```
define_strings 6000
    error_1 STRING_NT "Error 1 occured"       ; this is equivalent to: #error_1 0
    warning_2 STRING_NT "Warning 2 occured"   ; this is equivalent to: #warning_2 16
end
```

`define_globals` is used to easily define globals. Each global can have their own type and they will be spaced apart the correct amount.

```
define_globals <starting_address>
    <type> <name> ; generates $g_name variable
    <type> <name2> ; generates $g_name2 variable
    ...
end
```

It can be used like this:

```
define_globals 5000
    i32 COUNT
    i32 stack_ptr
    i32 stack_length
end
```

### Python Assembler Equivalent

Before I try to implement this in WebAsm, I will write the assembler in python. The finished version is [PythonTesting/Assembler.py](PythonTesting/Assembler.py). What is discouraging is that the final assembler is **880 lines** of python code. This will be a LOT of WebAsm code when I get to converting it. But the python assembler output a binary file based on the input code in the python file at the top. The text file will be the assembly language, and the binary file will be the WebAsm binary. You can run the assembler with the following commands:

```
PS D:\WebAsmCompiler> python .\PythonTesting\Assembler.py
/* ... output ... */ 
PS D:\WebAsmCompiler> node .\PythonTesting\bin\run_program_wasm.js
42
```

The output is `42` because the finished program is a simple program that doubles a number `21` and prints it to the console. It can be seen below:

```
SECTION_HEADER

SECTION SECTION_TYPE
uleb 3 ; type count
FUNCTION uleb 1 i32 uleb 0 #print_i32_type 0
FUNCTION uleb 0 uleb 0 #main_type 1
FUNCTION uleb 1 i32 uleb 1 i32 #double_type 2
SECTION_END

SECTION SECTION_IMPORT
uleb 1 ; import count
uleb 3 str env uleb 9 str print_i32 FUNCTION_KIND $print_i32_type
SECTION_END

SECTION SECTION_FUNCTION
uleb 2 ; function count
#main 1 $main_type
#double 2 $double_type
SECTION_END

SECTION SECTION_EXPORT
uleb 1 ; export count
uleb 4 str main FUNCTION_KIND $main
SECTION_END

SECTION SECTION_CODE
uleb 2 ; function count

FUNCTION_START ; main()
    uleb 0
    i32.const uleb 21
    call $double
    call $print_i32_type
    end
FUNCTION_END

FUNCTION_START ; double(i32) -> i32
    uleb 0
    local.get uleb 0
    local.get uleb 0
    i32.add
    end
FUNCTION_END

SECTION_END
```

And this assembles into:

```
0x00, 0x61, 0x73, 0x6d, 0x01, 0x00, 0x00, 0x00,  
0x01, 0x0c, 0x60, 0x01, 0x7f, 0x00, 0x60, 0x00,  
0x00, 0x60, 0x01, 0x7f, 0x01, 0x7f, 0x02, 0x11,  
0x01, 0x03, 0x65, 0x6e, 0x76, 0x09, 0x70, 0x72,  
0x69, 0x6e, 0x74, 0x5f, 0x69, 0x33, 0x32, 0x00,  
0x00, 0x03, 0x03, 0x02, 0x01, 0x02, 0x07, 0x08,  
0x01, 0x04, 0x6d, 0x61, 0x69, 0x6e, 0x00, 0x01,  
0x0a, 0x12, 0x02, 0x08, 0x00, 0x41, 0x15, 0x10,  
0x02, 0x10, 0x00, 0x0b, 0x07, 0x00, 0x20, 0x00,  
0x20, 0x00, 0x6a, 0x0b,  
```

Some cool things I ran into is that `i32`, `i64`, `f32`, and `f64` each have their own `add`, `sub`, etc. opcodes, so instead of checking each one, there are shortcuts. For example, `i32.add` is `0x6A`, `i64.add` is `0x7C`, `f32.add` is `0x92`, and `f64.add` is `0xA0`. So instead of checking for each one, I can just check for the type and then add the offset to the base opcode. Small things like these were some cool things I ran into while making the assembler. I also had to use multiple memory variables to store the section bytes, so that at the end of the section I can check the difference between the start and the end of section to get the byte count, and then write the byte count at the start of the section followed by the section contents. This was a little tricky to figure out, but I got it working in the end. I had to do the same thing with `FUNCTION_START` and `FUNCTION_END` to get the byte count of the function body. I also had to use a variable to store the current section, so that when I see a `SECTION_END` I can write the byte count at the start of the section. 

### Implementing the Assembler in WebAsm

Because of how large the python file came out to be (800 lines), instead of implementing the assembler in WebAsm, I will use the python assembler only to create the first iteration of the WebAsm assembler. This means I will use the python WebAsm assembler to assemble my input assembly program that does the same thing as the python assembler. This is better than trying to implement the assembler in the bytecode because of how much effort it would take. I know it is a drawback, but the [Replacing Assembler](#second-step-input-is-text-and-output-is-bytes) took so long to implement, and that was just 120 lines of python code. The full assembler is 880 lines of python code, and that would be a nightmare to implement in WebAsm. So for now, I will use the python assembler to create the first iteration of the WebAsm assembler. 

I actually don't want to lose interest in this project, and I know making this first iteration would be easier in the Assembly language, but it would still take a lot of time in effort. So I have decided to get Chat GPT (6.1 Sol) to make the assembler in the Assembly language. Chat GPT will make the assembler in the [assembler.0.1.wal](./Assembler/assembler.0.1.wal) (.wal = WebAsm Assembly Language) file. 

For full transparency this is the entire message I sent to Chat GPT (6.1 Sol) to make the assembler in the Assembly language:

```
Here are the parameters:
- create an assembler in .wal format (this is a custom web assembly I made (WebAsm Assembly Language))
- Base this assembler DIRECTLY off of the python file: Assembler/assembler.0.0.py
- In the end, the python file will assemble your wal program and this new program will be used instead of the python file
- Please ask if you have any questions, and if you find any bugs in the python file, please stop and alert me to it and offer the fix. DO NOT edit the python file without asking my permission first.
- Please directly convert the python file into the wal program the best you can. Provide comments on each line that is converted.
- Read README.md to figure out how the wal assembly syntax looks like. Also you can look at the example at the top of the python file.
- Your entire code should stay limited to Assembler/assembler.0.1.wal
```

Besides showing me many bug fixes for my python assembler, it did in fact create the assembler in the Assembly language. The assembler is in the [assembler.0.1.wal](./Assembler/assembler.0.1.wal) file. I will be using this assembler to assemble my input assembly program that does the same thing as the python assembler. This is a huge step forward in this project, and I am excited to see what I can do with this new assembler. It is crazy how it just did it, and if you open up the file you will see it is 9000 lines long, which is insane. It works perfectly, very surprisingly. The final `bin/assembler.0.1.wasm` file is **14.5 KB** (14,879 Bytes).

I then created an [assembler.0.2.wal](./Assembler/assembler.0.2.wal) file that adds `MEMORY_KIND` and `COUNT` keywords. I made the changes myself and put them in the [Assembler.py](./PythonTesting/Assembler.py) and made the changes in the [assembler.0.2.wal](./Assembler/assembler.0.2.wal) file. I had Chat GPT then make the file easier to read and formatted it better, as well as using the `$`, `#`, `@`, and `^` symbols for variables and labels making the code more readable. The changes I made in the file also had bugs and Chat GPT was able to catch the bugs and help me fix them. The final file reached 7939 lines of code 11,860 Bytes. The reason it is smaller is because the way Chat GPT was matching character and tokens made no sense to me, and I suggested using `str A` and then adding `uleb 128` instead of using a `i32.shl` and other weird things. This really optimized the code by a signifigent amount. 

For example assembler.0.1.wal does this, taking 8 bytes per adding a chacter to the stack:

```
i32.const uleb 1
i32.const uleb 6
i32.shl
i32.const uleb 6
i32.or
```

And assembler.0.2.wal does this, taking 5 bytes per adding character to the stack:

```
i32.const uleb 128
i32.const str F
i32.add
```

Saving 3 bytes or %37 smaller. When I was going through the code I was confused on why Chat GPT did this so when I was able to make it easier to read and saving space it was a no-brainer.

### Bootstrapping and Adding Versions

I assembled the 0.1 assembler and used the outputted wasm file to assemble the 0.1 assembly file again, effectively checking if the assembler could assemble itself. It succeffully did so and both files were identical. I did the same thing with 0.2 and now versions 0.1 and 0.2 both fully work and are valid assemblers. Version 0.2 has more a couple more features, is lot easier to read the code, and is more optimized. 

```js
// to run the assembler.0.1 wasm and input the same program (assembler.0.1.wal) and output assembler.0.1.wasm2, which should be equal to the original
// node ./Assembler/bin/runner.js ./Assembler/assembler.0.1.wal ./Assembler/bin/assembler.0.1.wal.wasm2
// to assemble assembler.0.2.wal into assembler.0.2.wal.wasm from the assembler.0.1.wal.wasm assembler
// node ./Assembler/bin/runner.js ./Assembler/assembler.0.2.wal ./Assembler/bin/assembler.0.2.wal.wasm

import { readFileSync, writeFileSync } from 'fs';

const inputFile = 'Assembler/bin/assembler.0.2.wal.wasm';

const sourcePath = process.argv[2];
const outputPath = process.argv[3];

if (!sourcePath || !outputPath) 
    throw new Error('Supply input WAL and output WASM paths');

const text = readFileSync(sourcePath, 'utf8').replace(/\r\n?/g, '\n');
if (/[^\x00-\x7f]/.test(text)) 
    throw new Error('This assembler accepts ASCII source');

const source = Buffer.from(text, 'ascii');
if (source.length + 17 >= 4194304) 
    throw new Error('Input exceeds 4 MiB source region');

const output = [];

const module = new WebAssembly.Module(readFileSync(inputFile));

const instance = new WebAssembly.Instance(module, {
  env: {
    print_i32: n => process.stdout.write(String(n)),
    print_char: n => process.stdout.write(String.fromCharCode(n)),
    write_char: n => output.push(n),
    exit_program: n => {
      throw new Error('Assembler error ' + n);
    }
  }
});

const memory = new Uint8Array(instance.exports.memory.buffer);

memory.set(source); 
memory.fill(0, source.length, source.length + 17);

instance.exports.main();

writeFileSync(outputPath, Buffer.from(output));
```

This is the only JavaScript neccissary to use the WebAsm Assembler, and the Python code has been completely seperated and is no longer apart of the tool chain. Each iteration I make upon the assembler will come from the previous assembler itself and not from any outside code.

#### assembler.0.3 - Error Handling

For any program, error handling and error messages are neccisary for ease of development. This will also add the need for `print_string` as another JavaScript import. The import will look like this: `function print_string(pointer: i32, length: i32) -> void`. Because strings will be passed as memory pointers, All strings will have to be set in memory before the program starts. So in the `main` entry function of the Assembly program, I will store all the strings and save their locations as variables using the `#` and `$` syntax in the assembler.

Here is an example error message: 

```
PS D:\WebAsmCompiler> node Assembler/bin/run_wasm.js program.wasm
Error: Variable `print_i32` does not exist.
Occured in Section `CODE`.
Error occured on line `56`:
call $print_i32
     ~~~~~~~~~~
Program Fault.
```

#### assembler.0.4 - Adding ascii keyword

So the current implementation for pushing a string character to the stack is as so:

```
i32.const uleb 128
i32.const str [CHAR]
i32.add
```

This is because of the way the `str` keyword is implemented. It was designed for the name of functions or exports in other sections, but when pushing to the stack in the CODE section, it doesn't give the correct value because of ULEB encoding. To encode the correct character, 128 needs to be added to it. This wastes a lot of space and I don't know why I didn't think of this earlier but adding the new `ascii` keyword will keep it from having to add 128 each time:

```
i32.const ascii [CHAR]
```

Also this updated optimized the assembler binary by removing unreachable code left over from assembler.0.1 made by ChatGPT. 

#### assembler.0.5 - Adding sleb keyword, adding the DATA section, and optimizing assembler

The `sleb` keyword will encode a value according to the Signed LEB128 format. This will be neccisary for when operations like `i32.const` which expect the value to be in Signed LEB 128 format. This just makes everything more convienent and it should have been implemented earlier.

The way strings are implemented is a bunch of addresses and in the main function setting the values in these a addresses to their corresponding characters. This is unnecessary and the better thing to do is to set these strings in memory. To fix this I'll add the DATA Section to the assembler. The [specs of this section can be found above](#data-section-added-in-assembler05). The next update I'll make it actually add the strings to the DATA section. This update will be for the implementation of it.

The next thing is implementing the `ascii` keyword into the assembler to optimize the binary, saving a lot of space (19kb -> 17kb).

#### assembler.0.6 - Added Strings to Data Section, Fixed Bug by adding Error Message, and optimized assembler with `sleb`

This update is implementing the changes brought up in the previous updates into the assembler. Moving Strings to the DATA section To optimze the size of the binary and the efficiency of the `main` function. I will also change the strings to be null terminated instead of printing by length. This means changing `print_string(ptr, length)` to `print_string(ptr)`. This function will print characters until it reaches the `\0` character.

Currently when encoding a uleb number, if the input is not 0-9 there is no error warning, and it will crash at runtime. To fix this, in the `writeFromUleb`, check to make sure the input is within the digits 0-9. 

There are a few times in the code when trying to encde a specific value that the limitations of uleb encoding occur when the value was expected to be in SLEB 128 format. For example in the code:

```
i32.const uleb 128
i32.const uleb 52
i32.sub
```

could be shortened to:

```
i32.const sleb 76
```

To encode the correct number.

The binary is 12,287 bytes, down from 17,218 bytes for 0.5. The smallest assembler yet! The DATA section for strings along with the sleb keyword for encoding saved a lot more space than I thought it would.

#### assembler.0.7 - Encoding Floating Points Numbers

This update allows a way to encode Floating Point numbers. This is to start experimenting with f32 and f64 operations and for future work with the compiler supporting floats. I wanted to make one encoding keyword `float`, but I don't think there's a way to do this when differentiating between 4 and 8 byte floats. This is because `f64.const` expects 8 immediate bytes, while `f32.const` expects 4 immediate bytes. 

It turns out floating point arithmatic is a beast. This was not easy for me to understand. [This article](https://eryktr.github.io/2022/06/representation-of-numbers-in-computer-memory-iee754.html) by [Eryk Trzeciakiewicz](https://eryktr.github.io/author/eryktr/) was a very helpful source in trying to understand how this works. After even learning how it worked I tried my best to implement these functions into the Assembler.py file, but I had ChatGPT check it to make sure I did it correct and unsurprisingly its version was far better than mine. I ended up just using ChatGPT's version so I didn't have to worry about my code breaking. 

Here is an example of using the new `float32` and `float64` keywords

```
f32.const float32 -50.31
f32.const float32 1.1
f32.add

f64.const float64 400.0001
f64.floor
```

This update will also add new error messages around encoding floats

This update concludes the assembler.0.x versions, the next step is to start the main versions of the assembler with assembler.1.x.

#### assembler.0.8 - Increased Symbol Memory 

This update just adds more memory for the symbol section of memory having to store `$`, `#`, `^`, and `@` labels/variables.

The size of the section grows from 4,096 to 16,384 slots (64 KiB)

## Finalizing the Assembler

Right now the assembler requires a javascript host to run the WebAsm binary and supply the imported functions. This is makes sense but there is a better way this could be done, and that is to introduce WASI (Web Assembly System Interface) to this assembler. This will allow the javascript host to not have to worry about supplying the imported function, putting the input file into memory, or outputting the results. This can be done with the `wasi` npm package making a universal host for the assembler. This will also allow the assembler to be run in a terminal without having to use node.js with the `wasmtime`. This will be a huge step forward in making this assembler more user friendly and easier to use.

### WASI

WASI is a system interface for WebAssembly that allows WebAssembly modules to interact with the host environment in a standardized way. It provides a set of APIs for performing common tasks such as file I/O, networking, and process management. By using WASI, I can make the assembler more portable and easier to use across different platforms.

#### WASI Hello World Example

Here's a small example of how the WASI could work in this project. The code will needs a `_start` function that will be the entry point of the program. This function will use the `fd_write` function from WASI to write "Hello World!\n" to stdout. The code is as follows:

First here is the WAL code and it will be a simple hello world program.

```
SECTION_HEADER

SECTION SECTION_TYPE
    ; Type 0: _start() -> void
    COUNT FUNCTION uleb 0 uleb 0 #_start_type 0

    ; Type 1: fd_write(fd, iovs, iovs_count, nwritten) -> errno
    COUNT FUNCTION uleb 4 i32 i32 i32 i32 uleb 1 i32 #fd_write_type 1
SECTION_END

SECTION SECTION_IMPORT
    ; Import function index 0 from WASI.
    COUNT uleb 22 str wasi_snapshot_preview1
    uleb 8 str fd_write FUNCTION_KIND $fd_write_type
    #fd_write 0
SECTION_END

SECTION SECTION_FUNCTION
    ; Imported functions come first, so _start has function index 1.
    COUNT $_start_type #start 1
SECTION_END

SECTION SECTION_MEMORY
    ; One memory with a minimum size of one page (64 KiB).
    uleb 1 uleb 0 uleb 1
SECTION_END

SECTION SECTION_EXPORT
    COUNT uleb 6 str memory MEMORY_KIND uleb 0
    COUNT uleb 6 str _start FUNCTION_KIND $start
SECTION_END

SECTION SECTION_CODE
    uleb 1

    FUNCTION_START
        uleb 0 ; No local variables.

        ; Create an iovec: two adjacent i32 values describing our text.
        ; memory[0..3] = text address, 16.
        i32.const sleb 0
        i32.const sleb 16
        i32.store uleb 2 uleb 0

        ; memory[4..7] = text length, 13 bytes.
        i32.const sleb 4
        i32.const sleb 13
        i32.store uleb 2 uleb 0

        ; fd_write(1, 0, 1, 8)
        i32.const sleb 1 ; File descriptor 1 means stdout.
        i32.const sleb 0 ; Address of our iovec.
        i32.const sleb 1 ; Number of iovecs, not number of bytes.
        i32.const sleb 8 ; Address where WASI stores bytes written.
        call $fd_write

        ; fd_write returns an error code: 0 means success.
        i32.const sleb 0
        i32.ne
        if NO_RETURN
            ; error occured, handle it here
        end

        end
    FUNCTION_END
SECTION_END

SECTION SECTION_DATA
    ; Active data segment placed at memory address 16.
    COUNT uleb 0
    i32.const sleb 16 end

    ; "Hello World!\n" is 13 bytes.
    uleb 13
    str Hello hex 20 str World! hex 0A
SECTION_END
```

First I'd need to compile it,
```
node Assembler/assemble.js 0.7 hello-wasi.wal hello-wasi.wasm
```

But once it is compiled I could run it with `wasmtime` with the following command:

```
wasmtime run Assembler/bin/hello-wasi.wasm
```

Or I could use javascript to host this program with the following code:

```
import { readFile } from 'node:fs/promises';
import { WASI } from 'node:wasi';

const wasmPath = process.argv[2];

if (!wasmPath) {
    throw new Error('Supply a WASM file path');
}

const wasi = new WASI({
    version: 'preview1',
    args: [wasmPath, ...process.argv.slice(3)],
});

const wasmBytes = await readFile(wasmPath);

const { instance } = await WebAssembly.instantiate(
    wasmBytes,
    wasi.getImportObject(),
);

process.exitCode = wasi.start(instance);
```

And use node.js to run the program with the following command:

```
node Assembler/run-wasi.mjs Assembler/bin/hello-wasi.wasm
```

### Adding WASI to the Assembler

First I needed to install `wasi` from the [GitHub Repo](https://github.com/bytecodealliance/wasmtime/releases/tag/v50.0.1). Then I tested the hello world program above and it worked perfectly. Then I used the python `PythonTesting/Assembler.py` to modify the assembler to use `fd_read` and `fd_write` to read and write the input and output files. I also made the CLI for the assembler to be able to run the assembler with command line arguments. I also added runtime error handling and the `_start` function to the assembler. After adding all this in the python file, which was no small feat, I worked on converting the changes to the new assembler.1.0.wal file. 

This whole transition was a difficult process and took me a minute to wrap my head around it. Chat GPT very much helped me with this update, and I was able to verify a lot of its code and for it to verify a lot of my code. 

#### assembler.1.0 - Adding WASI to the Assembler

Version 1.0 adds WASI support to the assembler. \
The following host functions will be reimplemented in WAL:

| Existing function 	| New implementation										   	|
|-----------------------|---------------------------------------------------------------|
| print_string(pointer)	| Find the terminator, then write the bytes to stderr			|
| print_char(value)		| Store one byte in scratch memory and write it to stderr		|
| print_i32(value)		| Format decimal digits in memory, then write them to stderr	|
| write_char(value)		| Append a byte to an output buffer								|
| exit_program(status)	| Exit through WASI proc_exit 									|

This update adds WASI imports used by the diagnostic helpers, \
input loader, output writer, and program termination.
* fd_read(i32, i32, i32, i32) -> i32
* fd_write(i32, i32, i32, i32) -> i32
* proc_exit(i32) -> void

For the fd_read and fd_write, here are the following parameters and their meanings:

| Parameters |
|------------------------------------------------------------------------------------------|
| 1. fd (i32): Descriptor to read from or write to. Standard descriptors: 0 = stdin, 1 = stdout, 2 = stderr. |
| 2. iovs_ptr (i32): Pointer to an array of iovec structures in linear memory. fd_read: buffers receiving bytes from the descriptor. fd_write: buffers containing bytes to send to the descriptor. |
| 3. iovs_len (i32): Number of iovec structures in the array. |
| 4. bytes_transferred_ptr (i32): Pointer to a 32-bit byte count in memory. Named nread_ptr for fd_read and nwritten_ptr for fd_write. |

| Return Value |
|------------------------------------------------------------------------------------------|
| Returns a WASI errno (error code) as an i32. 0 (__WASI_ERRNO_SUCCESS) means success. 	   |
| Non-zero values indicate an error (e.g., __WASI_ERRNO_BADF for invalid file descriptor). |

In WASI, the entry function is `_start`. WASI can also help take care of reading the file so that this doesn't have to be done by the JS host. \
The outline below will show this take place.

WASI can read command line arguments so creating a simple CLI for the assembler will keep the need from the host to import the file to memory. \
A simple CLI would have to import this from WASI:
* **args_sizes_get**: Determine argument count and storage requirements
* **args_get**: Copy argument pointers and strings into memory
* **fd_prestat_get**: Inspect host-provided directory descriptors
* **fd_prestat_dir_name**: Read their guest-visible names
* **path_open**: Open source and output files
* **fd_close**: Close opened files

When done the assembler interface could look like this:
```
> wasmtime --dir . assembler.wasm input.wal output.wasm
```

This CLI will be handled in the functions: `handle_cli_input() -> void` and `handle_cli_output() -> void` \
The execution flow will be as follows:

This version targets WASI Preview 1. \
Imports come from wasi_snapshot_preview1. \
Export _start() -> void and linear memory as "memory".

```
_start(): 
  handle_cli_input()
  main()
  handle_cli_output()
  return successfully
```

Any failure prints a diagnostic to stderr and exits with \
a nonzero status. Assembly failure must not continue to output.

```
handle_cli_input():
  Obtain argument count and argument-buffer size.
  Reserve bounded storage and read the arguments.
  Require program name, input path, and output path.
  Retain both filename pointers for later use.
  Locate the host-provided directory used for relative paths.
  Open the input file and retain its descriptor.
  Read source bytes in a loop, checking errors and capacity.
  Close the input file.
  Reject unsupported non-ASCII source bytes.
  Normalize CRLF and lone CR into LF.
  Append a newline if needed for the current parser.
  Append 17 zero bytes, with space reserved beforehand.
  Initialize the output-buffer length to zero.
```

The complete generated binary is buffered in memory. \
The output file is opened only after assembly succeeds. \
The output buffer must not overlap source or assembler workspace. \

```
write_char(value):
  Ensure the output buffer has room.
  Append one byte.
  Increment the output length.
```

```
handle_cli_output():
  Open the output with write access and create/truncate flags.
  Write exactly OUTPUT_LENGTH bytes, handling partial writes.
  Treat a successful zero-byte write with data remaining
  as a failure to avoid an infinite loop.
  Close the output file and check the result.
```

This update will also add the supplied input filename to error output. \
Display the guest-visible input path; do not assume an absolute host path.
```
PS D:\WebAsmCompiler> wasmtime --dir . assembler.wasm program.wal program.wasm
Error: Variable `x` does not exist.
Occurred in Section `CODE` of file `program.wal`.
Error occurred on line `56`:
i32.const $x
          ~~
Program Fault.
```

This update has a major change in direction for this project by adding WASI so it deserves to be the assembler.1.0 update. \ 
A few more updates will come before the assembler is in a position to be ready for the compiler to use it. 

---

To be transparent I used Chat GPT to make assembler.1.0.wal based off of assembler.0.7.wal but with the changes implemented in the Assembler.py. Because of the scale of assembler.0.7 and the scale of the changes made in this update this seemed like the best use of time so I don't get stuck on this for too long of a time. 

#### assembler.1.1 - `define` directives

This update was another beast. I made all the updates in the Assembler.py myself, and then got ChatGPT to implement the changes in the assembler.1.1.wal file. In this update, I added the following keywords:

- `define_type`
- `define_import`
- `define_function`
- `define_memory`
- `define_export`
- `define_code`
- `code_end`
- `define_locals`
- `define_data`
- `SECTION_CUSTOM`

All the `define_<type>` keywords have their uses described above in the [Define Keywords](#define-keywords-added-in-assembler11) Section.

I also made it so that when a variable `#<name> <value>` is set multiple times, they all point to the same variable instead of multiple variables with the same name. This will keep the symbol stack smaller and prevent potential errors.

I also made local variables and parameters defined in the `define_code` and `define_locals` keywords be local to the function itself. This means when entering a function it saves the current stack pointer before adding any locals or parameters. This is so when exiting the function it returns to that saved stack position and any new variables made are forgotten allowing future functions to share the same local variable name.

I added the `SECTION_CUSTOM` for any  debugging or future need of this section. This section is assembled into the wasm binary but is ignored by the wasm runtime host.

The define keywords are a feature I've been wanting to add for a while. I have a feeling only 1 more update is needed before moving onto the compiler! Yeah this update was definitely a leap forward for this project. 

#### assembler.1.2 - Updated assembler codebase

Updated the codebase to use DEFINE syntax for types, imports, functions, memory, exports, function bodies, locals, and data segments. \
Locals use scoped names such as $index and $result instead of function prefixes or numeric local indices

#### assembler.1.3 - define_strings keyword

Added the `define_strings` and `define_globals` keywords.

`define_strings` is used to easily define a string. STRING is normal string, STRING_NT is a null terminated string, adding `\0` to the end of the string automatically. This is usefull because escape characters are not supported

```
define_strings <starting_address> 
    <name>  <STRING or STRING_NT> <" string "> ; generates $s_name variable
    <name2> <STRING or STRING_NT> <" string "> ; generates $s_name2 variable
    ...
end
```

`define_globals` is used to easily define globals. Each global can have their own type and they will be spaced apart the correct amount.

```
define_globals <starting_address>
    <type> <name> ; generates $g_name variable
    <type> <name2> ; generates $g_name2 variable
    ...
end
```

#### assembler.1.4 - SECTION_GLOBAL and `define_global`

Added the `SECTION_GLOBAL` section to the Web Assembler, as well as the `define_global` directive. The `define_global` directive defines variables with the `$gl_<NAME>` prefix. This update also implemented the changes made in Assembler.1.3 with the `define_strings` and `define_globals` directives into the codebase.

The Global Section follows in Web Assembly follows this specification:

```
0x06 ; GLOBAL SECTION ID
0x0E ; BYTE LENGTH (14 bytes)
0x02 ; COUNT (2 globals)

; Global 0: mutable i32 = 7
0x7F ; i32
0x01 ; MUTABLE
0x41 ; i32.const
0x07 ; 7
0x0B ; END

; Global 1: immutable f32 = 8.0
0x7D ; f32
0x00 ; IMMUTABLE
0x43 ; f32.const
0x00 0x00 0x00 0x41 ; 8.0 (IEEE 754 little-endian)
0x0B ; END
```

To use `SECTION_GLOBAL`, use the following syntax (MUTABLE = 1, IMMUTABLE = 0):

```
SECTION SECTION_GLOBAL
COUNT i32 MUTABLE i32.const sleb 7 end
SECTION_END
```

To use `define_global` in this section, use the following syntax:

```
define_global <MUTABLE/IMMUTABLE> <NAME> <TYPE> <VALUE> ; creates variable $gl_<NAME>
define_global MUTABLE count i32 0 ; creates variable $gl_count
```

#### assembler.1.5 - Added Floating point and Memory keywords

This is a small update that just adds the following keywords:

- `f32.div`
- `f64.div`
- `f32.neg`
- `f64.neg`
- `memory.size`
- `unreachable`

# Compiler

The Assembler is now "powerful" enough to start working on the compiler. I want the syntax for the compiler to compile to be C like. I want the language to be compilable by the GCC compiler into a C object file. Basically the vision is to have this language, I'll call it CWeb (`.cweb` file), to be able to be compiled into Web Assembly through this project and into an executable binary through gcc/clang/msvc. So basically CWeb is a subset of C. Not every C file can be compiled by a CWeb compiler, but every CWeb file can be compiled through a C compiler. Similarly to C++ being a superset of C, except CWeb is a subset and is a less powerful version of C.

For this project, I want the compiler to have a build system, so that there would be a module object and many functions to build the module. For example in pseudo-code, a function `module.add_type(new TypeObject([i32, i32], [void]))`, which creates a type `(i32, i32) -> void` in the type section. This is so that after the compiler is finished it is already in a state that can be translated to a build system easily. 

Here is an example of how I want CWeb to look:

```c
//! export main
#include<import.hweb>
#include<math.hweb>
#define export // macro for CWeb -- not read by CWeb compiler but read by C compilers

typedef struct { // CWeb doesn't allow structs to be created without typedef before it.
    double sideA;// This allows getting variables easier not having to watch out for struct keyword
    double sideB;
    double sideC;
} Triangle;

int right_triangle(Triangle* t); // CWeb allows forward heading functions

// this macro tells the compiler to export main to be exposed to JS or WASI host
export int main() {
    Triangle tri = { 3, 4, 5 }; // only allowed way to initialize struct in CWeb
    if (right_triangle(&tri)) {
        print("Right Triangle!");
    } else {
        print("Not Right Triangle");
    }
    return 0;
}

int right_triangle(Triangle* t) {
    return t->sideC == double_sqrt(t->sideA * t->sideA + t->sideB * t->sideB)
}
```

and in import.hweb:

```c
// import is keyword for CWeb but not for C. Import will import from JS or WASI host.
#define import extern // CWeb macro for C compiler -- ignored by CWeb, macro used by C compiler

import void print(char* str);
```

and in math.hweb
```c
// builtin is keyword for CWeb but not for C. builtin is for functions that need to be defined for CWeb but the implementation is a builtin opcode
// For C compilers, it can also use extern because it needs to be implemented somewhere else.
#define builtin extern // CWeb macro for C 

builtin double double_sqrt(double value);
builtin float float_sqrt(float value);
builtin long long_sqrt(long value);
builtin int int_sqrt(int value);

// any other math functions...
double double_pow(double number, int exponent) {
    for (int i = 1; i < exponent; i ++) number *= number;
    return number;
}
```

## Converting CWeb to WAL example

This could be an example program and how it could be converted to WAL

main.cweb:

```c
#define export // not read by CWeb but read by GCC
#define import extern // not read by CWeb but read by GCC

import void print_int(int num);

export int main() {
    int a = -5;
    int b = 23;
    int c = a + b;
    print_int(c);
    return c;
}
```

This could be converted into:

```
SECTION_HEADER

SECTION SECTION_TYPE
define_type FUNCTION void -> i32
define_type FUNCTION i32 -> void
SECTION_END

SECTION SECTION_IMPORT
define_import import print_int FUNCTION_KIND $t_i32__void
SECTION_END

SECTION SECTION_FUNCTION
define_function $t_void__i32 main
SECTION_END

SECTION SECTION_EXPORT
define_export main FUNCTION_KIND $f_main
SECTION_END

SECTION SECTION_CODE
define_code none
    define locals
        i32 a
        i32 b
        i32 c
    i32.const sleb -5
    local.tee $a
    i32.const sleb 23
    local.tee $b
    i32.add
    local.tee $c
    call $f_import_print_int
    local.get $c
    return
code_end
SECTION_END
```

And if it was compiled by GCC, it would output a valid object file, but you would need to include a header file and link that to the object file for the finished executable.

## Outlining CWeb Version 1

I'm going to first before anything outline what is included in the first version of CWeb, at-least for earlier versions, and what won't be added.

| Feature | Syntax | C | CWeb | Note |
|--|--|--|--|--|
| Variable Declaration | `<type> <name> = <value>` | :white_check_mark: | :x: | will be added later |
| Empty Declaration | `<type> <name>` | :white_check_mark: | :white_check_mark: | |
| Set Variables | `<name> = <value>` | :white_check_mark: | :white_check_mark: | |
| Empty Multi-Variable Declaration | `<type> <name>, <name>` | :white_check_mark: | :x: | |
| Multi-Variable Declaration | `<type> <name> = <value>, <name> = <value>` | :white_check_mark: | :x: | |
| Const Variables | `const <type> <name>` | :white_check_mark: | :x: | |
| Pointers | `<type> *<name>` | :white_check_mark: | :x: | will be added later |
| Address Of | `&<name>` | :white_check_mark: | :x: | will be added later |
| Structs | `struct <name> { <properties> }` | :white_check_mark: | :x: | will be added later |
| Sequential Struct Initialization | `{ <value>, <value> ... }` | :white_check_mark: | :white_check_mark: |
| Struct Designated Initializers | `{ .<name> = <value, .<name> = value ...}` | :white_check_mark: | :x: |
| Functions | `<type> <name>(<parameters>) { <body> }` | :white_check_mark: | :white_check_mark: | |
| Import Functions | `import <function_declaration>(){}` | :x: | :white_check_mark: | added macro remapping `import` to `extern` for C |
| Builtin Functions | `builtin <function_declaration>(){}` | :x: | :white_check_mark: | added macro remapping `builtin` to `extern` for C |
| Export Functions | `export <function_declaration>(){}` | :x: | :white_check_mark: | added empty macro `export` for C |
| Type Define | `typedef <type> <name>` | :white_check_mark: | :white_check_mark: | |
| if/else statements | `if (<condition>) <block> else <block>` | :white_check_mark: | :white_check_mark: | |
| while loop | `while (<condition>) <block> | :white_check_mark: | :white_check_mark: | |
| do-while loop | `do <block> while (<condition>)` | :white_check_mark: | :x: | will be added later |
| for loops | `for (<initalizer>;<condition>;<update>) <block>` | :white_check_mark: | :x: | will be added later |
| strings | `"<text>"` | :white_check_mark: | :white_check_mark: | |
| switch statements | `switch (<selector>) {}` | :x: | :x: | might be added later... |

## Beginning Work

The compiler will have this workflow: Source -> Lexer (Tokens) -> Parser (AST) -> Symbolizer (AST with Symbols) -> Codegen (C output). I began work in a seperate Compiler.py file, then began translation into `Compiler/compiler.0.0.wal` file.

### Lexer

First thing I implemented was the Lexer. This wasn't too hard, and basically it works like this
- Skips whitespace newlines, and comments
- Reads a word, number, string, or operator
- If it is string, capture characters until end of string
- If it is a number, get end of number, looking out for `.`
- If it is a word, get the `lexer_id` of the word checking if it is a reserved keyword or not
- If it is an operator and is is apart of a two operator long operation, ie `&&`, `+=`, etc, then adjust accordingly and get the `lexer_id` of the operator
- Store the token into lexer buffer as: `{ lexer_id: u8, length: u8, start: i32 }`
  - `lexer_id` is the id of the token: `EXPORT: export`, `SEMICOLON: ;`, `OP_AND: &&`, etc.
  - `length` is the length of the token in chars
  - `start` is the starting index of the token in the source buffer

Repeat this until there is no more tokens.

Also another issue is that WAL doesn't have structs built into it, so storing these tokens meant remembering the offset of the properties of the tokens and applying the offset when getting the property. 

I was able to finish the lexer fairly easily and started translating it into WAL. I updated WAL to Assembler.1.3 for easier use with define_globals and define_strings. I also found I could have multiple memories defined in the MEMORY section each for its own dedicate purpose (Lexer gets its own memory, parser its own, etc.) making memory a lot easier. The compiler is going to be complicated, but the WAL file is going to be prettier than the Assembler's WAL file.

The input `cweb` file:

```c
export void main() {
    int a = 2;
    a = a + 5;
}
```

Gets tokened into:

```
Token 0 { type: 10, length: 6, start: 16, value: "export" }
Token 1 { type: 1, length: 4, start: 23, value: "void" }
Token 2 { type: 2, length: 4, start: 28, value: "main" }
Token 3 { type: 64, length: 1, start: 32, value: "(" }
Token 4 { type: 65, length: 1, start: 33, value: ")" }
Token 5 { type: 66, length: 1, start: 35, value: "{" }
Token 6 { type: 1, length: 3, start: 41, value: "int" }
Token 7 { type: 2, length: 1, start: 45, value: "a" }
Token 8 { type: 46, length: 1, start: 47, value: "=" }
Token 9 { type: 3, length: 1, start: 49, value: "2" }
Token 10 { type: 69, length: 1, start: 50, value: ";" }
Token 11 { type: 2, length: 1, start: 56, value: "a" }
Token 12 { type: 46, length: 1, start: 58, value: "=" }
Token 13 { type: 2, length: 1, start: 60, value: "a" }
Token 14 { type: 30, length: 1, start: 62, value: "+" }
Token 15 { type: 3, length: 1, start: 64, value: "5" }
Token 16 { type: 69, length: 1, start: 65, value: ";" }
Token 17 { type: 67, length: 1, start: 67, value: "}" }
```

I made a `print_lexer_buffer()` function to test the lexer.

### Parser

After working on the lexer, the parser seemed a daunting challenge. For example, how would I even store an entire AST (Abstract Syntax Tree) in a memory buffer. After a bit of testing around, I asked ChatGPT to give me an example parser outline without the implementation of any function. It gave me a really nice system to use, by having a bunch of different node objects, but each stored in the same amount of space, 16 bytes. When a node would need to point to another node or token, it would use the node or token's index in the buffer as its "pointer". This was originally very complex once I added everything, but as I started working it became more clear and after a few bug fixes in the end it worked relatively easily. I also created functions to print the AST so I can test the output to what it should be.

Here is an outline of what the parser does:
- create the Program Node
- parse declarations (declaring functions / variables)
- if inside a function, parse the block of code
- parse statement declarations (function calls, assignments, if statements, etc)
- In each of these, parse into NODE objects
- Most likely, parse_expression would be called (conditions, assignments, arguments, etc).
- Parsing an expression involves keeping track of precendence, so that `4 + 3 * 2` would be parsed as `(4 + (3 * 2))` in the correct order.

After parsing the root PROGRAM node is saved for the next step of the program. The root node holds the entire AST. 

The input `cweb` file:

```c
export void main() {
    int a = 2;
    a = a + 5;
}
```

Gets parsed into this AST. This is the output of the `print_ast(root_node)`:

```
Node 16 { type: 1, flags: 0, a: 15, b: 0, c: 0 }
    Node 15 { type: 2, flags: 0, a: 14, b: 0, c: 0 }
        Node 14 { type: 3, flags: 2, a: 2, b: 2, c: 13 }
            Token 2 { type: 2, length: 4, start: 28, value: "main" }
            Node 2 { type: 4, flags: 0, a: 1, b: 0, c: 0 }
                Node 1 { type: 17, flags: 0, a: 1, b: 0, c: 0 }
                    Token 1 { type: 1, length: 4, start: 23, value: "void" }
            Node 13 { type: 6, flags: 0, a: 6, b: 0, c: 0 }
                Node 6 { type: 2, flags: 0, a: 5, b: 12, c: 0 }
                    Node 5 { type: 7, flags: 0, a: 3, b: 7, c: 4 }
                        Node 3 { type: 17, flags: 0, a: 6, b: 0, c: 0 }
                            Token 6 { type: 1, length: 3, start: 41, value: "int" }
                        Token 7 { type: 2, length: 1, start: 45, value: "a" }
                        Node 4 { type: 11, flags: 0, a: 9, b: 0, c: 0 }
                            Token 9 { type: 3, length: 1, start: 49, value: "2" }
                Node 12 { type: 2, flags: 0, a: 11, b: 0, c: 0 }
                    Node 11 { type: 8, flags: 0, a: 7, b: 10, c: 12 }
                        Node 7 { type: 12, flags: 0, a: 11, b: 0, c: 0 }
                            Token 11 { type: 2, length: 1, start: 56, value: "a" }
                        Node 10 { type: 9, flags: 0, a: 14, b: 8, c: 9 }
                            Token 14 { type: 30, length: 1, start: 62, value: "+" }
                            Node 8 { type: 12, flags: 0, a: 13, b: 0, c: 0 }
                                Token 13 { type: 2, length: 1, start: 60, value: "a" }
                            Node 9 { type: 11, flags: 0, a: 15, b: 0, c: 0 }
                                Token 15 { type: 3, length: 1, start: 64, value: "5" }
                        Token 12 { type: 46, length: 1, start: 58, value: "=" }
```

This is the simplified AST (made after not by the program):

```
[16] ROOT
└── [15] LIST
    └── [14] FUNCTION "main" [EXPORT]
        ├── [2] SIGNATURE
        │   └── [1] TYPE "void"
        └── [13] BLOCK
            ├── [6] LIST
            │   └── [5] VARIABLE
            │       ├── [3] TYPE "int"
            │       ├── Name: "a"
            │       └── [4] LITERAL "2"
            └── [12] LIST
                └── [11] ASSIGNMENT "="
                    ├── [7] IDENTIFIER "a"
                    └── [10] BINARY "+"
                        ├── [8] IDENTIFIER "a"
                        └── [9] LITERAL "5"
```

### Symbolizer

The symbolizer will go through the Abstract Syntax Tree and check each identifier. If there is a declaration statement, it will add it to the symbol stack, and any future reference to that symbol in the AST will be kept track in the binding buffer. This buffer mirrors the AST parser buffer, and each node in the AST has a corresponding "node" in the binding buffer. This can be calculated by `node * BINDING_LENGTH` or `node * 4`, while a normal AST node would be calculated by `node * NODE_LENGTH` or `node * 16`. There is also the scope buffer, and this is used to keep track of different identifiers with the same name. In python all you need to do is `enter_scope(node)` and this will set the scope in scope_buffer and any symbols created while entered will have their scope adjusted to the correct number. Then `exit_scope()` would be used at the end of the block of code being symbolized.

The symbolizer was easier than the parser because the AST was already made, but it was still harder than I thought it was going to be. Again I got Chat GPT to make an outline for me on how I could tackle this step, and after a bit of work I implemented the design. 

The input `cweb` file:

```c
export void main() {
    int a = 2;
    a = a + 5;
}
```

Produces this output with the `print_symbol_table()` function:

```
Symbol Table:
Symbol count:2
Symbol 1 {
    kind: 1
    flags: 2
    name: Token 2 { type: 2, length: 4, start: 28, value: "main" }
    type: 2
    declaration: 14
    scope: 0
    index: 0
}
Symbol 2 {
    kind: 3
    flags: 0
    name: Token 7 { type: 2, length: 1, start: 45, value: "a" }
    type: 3
    declaration: 5
    scope: 14
    index: 0
}
```

### Codegen

