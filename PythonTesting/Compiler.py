import sys
from pathlib import Path

# -----------------------------------------------------------------------------
# imports
# -----------------------------------------------------------------------------

# Capacities, 4 MiB
INPUT_LIMIT = 4 * 1024 * 1024 # global
OUTPUT_LIMIT = 4 * 1024 * 1024 # global

memory = [] # global memory
output_buffer = [] # global output buffer

stack_length = 0 # global

lexer_stack_pointer = 0 # global
lexer_stack_length = 1024 * 1024 # global
lexer_buffer = [0] * lexer_stack_length # global token buffer

parser_stack_pointer = 0 # global
parser_stack_length = 1024 * 1024 # global
parser_buffer = [] # global AST buffer

codegen_type_buffer = [] # global type buffer 
codegen_import_buffer = [] # global import buffer 
codegen_function_buffer = [] # global function buffer 
codegen_memory_buffer = [] # global memory buffer 
codegen_export_buffer = [] # global export buffer 
codegen_code_buffer = [] # global code buffer 
codegen_locals_buffer = [] # global locals buffer 
codegen_data_buffer = [] # global data buffer 
codegen_custom_buffer = [] # global custom buffer 

output_path = "" # global
input_name = "" # global

# strings
s_output_limit = "Generated binary exceeds the output buffer capacity\0"
s_cli_arguments = "Expected two arguments: input.cweb output.wal\0"
s_input_file = "Input file does not exist or is not a regular file\0"
s_same_input_output = "Input and output must be different files\0"
s_input_limit = "Source exceeds the input region capacity\0"
s_non_ascii_source = "Source must contain only ASCII bytes\0"
s_nul_source = "Source must not contain embedded NUL bytes\0"
s_output_directory = "Output directory does not exist\0"
s_output_file = "Output path is not a regular file\0"
s_memory_out_of_bounds = "Memory out of bounds\0"
s_lexer_stack_limit = "Lexer stack limit exceeded\0"
s_invalid_token = "Invalid token\0"
s_invalid_number = "Invalid numeric literal\0"
s_invalid_character = "Invalid character literal\0"
s_invalid_escape = "Invalid escape sequence\0"
s_unterminated_literal = "Unterminated literal\0"
s_unterminated_comment = "Unterminated block comment\0"
s_token_length_limit = "Token length exceeds 255 bytes\0"

other_builtin_type: int = 1 # global
other_identifier: int = 2 # global
other_unsigned_integer: int = 3 # global
other_signed_integer: int = 4 # global
other_decimal: int = 5 # global
other_string_literal: int = 6 # global
other_character_literal: int = 7 # global
res_export: int = 10 # global
res_import: int = 11 # global
res_if: int = 12 # global
res_else: int = 13 # global
res_while: int = 14 # global
res_return: int = 15 # global
res_break: int = 16 # global
res_continue: int = 17 # global
res_struct: int = 18 # global
res_typedef: int = 19 # global
op_add: int = 30 # `+` global
op_sub: int = 31 # `-` global
op_mul: int = 32 # `*` global
op_div: int = 33 # `/` global
op_mod: int = 34 # `%` global
op_bitwise_and: int = 35 # `&` global
op_bitwise_or: int = 36 # `|` global
op_bitwise_xor: int = 37 # `^`  global
op_shl: int = 38 # `<<` global
op_shr: int = 39 # `>>` global
op_eq: int = 40 # `==` global
op_neq: int = 41 # `!=` global
op_lt: int = 42 # `<` global
op_gt: int = 43 # `>` global
op_lte: int = 44 # `<=` global
op_gte: int = 45 # `>=` global
op_assign: int = 46 # `=` global
op_add_assign: int = 47 # `+=` global
op_sub_assign: int = 48 # `-=` global
op_mul_assign: int = 49 # `*=` global
op_div_assign: int = 50 # `/=` global
op_mod_assign: int = 51 # `%=` global
op_bitwise_and_assign: int = 52 # `&=` global
op_bitwise_or_assign: int = 53 # `|=` global
op_bitwise_xor_assign: int = 54 # `^=`  global
op_logical_and: int = 55 # `&&` global
op_logical_or: int = 56 # `||` global
op_logical_not: int = 57 # `!` global
op_bitwise_not: int = 58 # `~` global
op_bitwise_not_assign: int = 59 # `~=` global
op_increment: int = 60 # `++` global
op_decrement: int = 61 # `--` global
op_left_bracket: int = 62 # `[` global
op_right_bracket: int = 63 # `]` global
op_left_parenthesis: int = 64 # `(` global
op_right_parenthesis: int = 65 # `)` global
op_left_brace: int = 66 # `{` global
op_right_brace: int = 67 # `}` global
op_back_slash: int = 68 # `\` global
op_semicolon: int = 69 # `;` global
op_colon: int = 70 # `:` global
op_single_quote: int = 71 # `'` global
op_double_quote: int = 72 # `"` global
op_comma: int = 73 # `,` global
op_backtick: int = 74 # ` global
op_question_mark: int = 75 # `?` global
op_dot: int = 76 # `.` global
op_at: int = 77 # `@` global
op_hashtag: int = 78 # `#` global
op_dollar: int = 79 # `$` global

def fd_read(fd, iovs_ptr, iovs_len, nread_ptr): # imported WASI function
    iovs_ptr.extend(fd.read(iovs_len))
    return 0

def fd_write(fd, iovs_ptr, iovs_len, nwritten_ptr): # imported WASI function 
    if fd == 2:
        fd = sys.stderr.buffer
    written = fd.write(bytes(iovs_ptr[:iovs_len]))
    if written != iovs_len:
        exit_program(1)
    return 0

def proc_exit(status): # imported WASI function
    sys.exit(status)

# -----------------------------------------------------------------------------
# helpers
# -----------------------------------------------------------------------------

def print_i32(value):
    value = value & 0xFFFFFFFF
    negative = value >= 0x80000000
    if negative:
        value = 0x100000000 - value
    digits = bytearray()
    while True:
        digits.append(48 + value % 10)
        value //= 10
        if value == 0:
            break
    if negative:
        digits.append(45)
    digits.reverse()
    fd_write(2, digits, len(digits), 0)

def print_char(value):
    fd_write(2, bytes([value & 255]), 1, 0) # bytes([value & 255]) just means an array of one byte with the value of value & 255 

def print_string(value: str):
    # Python strings stand in for WAL pointers to zero-terminated strings.
    data = value.split("\0", 1)[0].encode("utf-8")
    fd_write(2, data, len(data), 0)

def write_char(char: int):
    if len(output_buffer) >= OUTPUT_LIMIT:
        runtime_error(s_output_limit)
    output_buffer.append(char)

def exit_program(status):
    proc_exit(status)

def runtime_error(message: str):
    print_string("Assembler: ")
    print_string(message)
    print_char(10)
    exit_program(1)

def handle_cli_input():
    global output_path, input_name, memory, stack_length

    if len(sys.argv) != 3:
        runtime_error(s_cli_arguments)

    input_name = sys.argv[1]
    source_path = Path(input_name)
    output_path = Path(sys.argv[2])

    # validate the input and output paths
    if not source_path.is_file():
        runtime_error(s_input_file)
    if (source_path.resolve() == output_path.resolve() or (output_path.exists() and source_path.samefile(output_path))):
        runtime_error(s_same_input_output)

    # Read the source bytes into source, up to the input limit plus one extra byte to detect overflow.
    source = bytearray()
    with source_path.open("rb") as source_file:
        fd_read(source_file, source, INPUT_LIMIT + 1, 0)

    source_length = len(source) # in wasi, the nread_ptr would be used to get source byte count, but to simplify fd_read, len(source) is used

    if source_length > INPUT_LIMIT:
        runtime_error(s_input_limit)

    # Validate the source bytes.
    index = 0
    while index < source_length:
        character = source[index]
        if character > 127:
            runtime_error(s_non_ascii_source)
        if character == 0:
            runtime_error(s_nul_source)
        index += 1

    # Normalize line endings in place - The write position never moves ahead of the read position.
    # This is for CRLF normalization for end of line: `\n`, `\r\n`, `\r` -> `\n`
    read_index = 0
    write_index = 0
    while read_index < source_length:
        character = source[read_index]
        read_index += 1
        if character == ord('\r'):  # CR
            character = 10  # Replace with LF.
            # Consume the LF following CR, if present.
            if read_index < source_length:
                if source[read_index] == 10:
                    read_index += 1

        source[write_index] = character
        write_index += 1

    source_length = write_index

    # Allocate destination memory with room for the optional newline and padding.
    memory = [0] * source_length

    # Copy only the normalized source bytes.
    index = 0
    while index < source_length:
        memory[index] = source[index]
        index += 1
    
    stack_length = index # set stack length for len(memory) calculation

    # EOF padding is already zero from allocation.
    output_buffer.clear()

def handle_cli_output():
    if not output_path.parent.is_dir():
        runtime_error(s_output_directory)
    if output_path.exists() and not output_path.is_file():
        runtime_error(s_output_file)
    with output_path.open("wb") as output_file:
        #fd_write(output_file, output_buffer, len(output_buffer), 0)
        fd_write(2, output_buffer, len(output_buffer), 0) # FOR TESTING PRINT OUTPUT TO STD.ERR INSTEAD OF TO FILE

def read_memory(address: int) -> int:
    if address < 0 or address >= stack_length:
        runtime_error(s_memory_out_of_bounds)
    return memory[address]


def lexer_error(message: str, index: int) -> None:
    # Compute source coordinates only when an error occurs.
    line = 1
    column = 1
    position = 0
    while position < index and position < stack_length:
        if memory[position] == 10:
            line += 1
            column = 1
        else:
            column += 1
        position += 1
    print_string("Compiler: ")
    print_string(message)
    print_string(" at line ")
    print_i32(line)
    print_string(", column ")
    print_i32(column)
    print_char(10)
    exit_program(1)


def isWhiteSpace(index: int) -> int:
    if index < 0 or index >= stack_length:
        return -1
    char = memory[index]
    return 1 if char == ord(' ') or char == ord('\n') or char == ord('\t') or char == ord('\r') or char == 11 or char == 12 else 0

def skipWhiteSpace(index: int) -> int:
    while isWhiteSpace(index) == 1:
        index += 1
    return index

def isIndexDegit(index: int) -> int:
    if index < 0 or index >= stack_length:
        return 0
    return 1 if memory[index] >= ord('0') and memory[index] <= ord('9') else 0

def isAlphabetic(index: int) -> int:
    if index < 0 or index >= stack_length:
        return 0
    char = memory[index]
    return 1 if (char >= ord('A') and char <= ord('Z')) or (char >= ord('a') and char <= ord('z')) else 0

def isIdentifierStart(index: int) -> int:
    if index < 0 or index >= stack_length:
        return 0
    return 1 if isAlphabetic(index) or memory[index] == ord('_') else 0

def isIdentifierPart(index: int) -> int:
    return 1 if isIdentifierStart(index) or isIndexDegit(index) else 0

def isOperator(index: int) -> bool:
    # The dot is always an operator here. Numeric capture has priority in lex().
    return getOperator(index) != -1

def getEndOfCapture(index: int, capture: int) -> int:
    # Return the index of the closing quote, or -1 for an unterminated literal.
    if index < 0 or index >= stack_length or memory[index] != capture:
        return -1
    index += 1
    while index < stack_length:
        char = memory[index]
        if char == capture:
            return index
        if char == ord('\n') or char == ord('\r'):
            return -1
        if char == ord('\\'):
            index += 1
            if index >= stack_length or memory[index] == ord('10') or memory[index] == ord('\r'):
                return -1
        index += 1
    return -1

def getEndOfWord(index: int) -> int:
    while isIdentifierPart(index):
        index += 1
    return index

def skipLine(index: int) -> int:
    while index < stack_length and memory[index] != ord('10'):
        index += 1
    if index < stack_length:
        index += 1
    return index

def isComment(index: int) -> int:
    if index < 0 or index + 1 >= stack_length:
        return 0
    if memory[index] != ord('/'):
        return 0
    if memory[index + 1] == ord('/'):
        return 1 # line comment
    if memory[index + 1] == ord('*'):
        return 2 # block comment
    return 0

def skipBlockComment(index: int) -> int:
    start = index
    index += 2
    while index + 1 < stack_length:
        if memory[index] == ord('*') and memory[index + 1] == ord('/'):
            return index + 2
        index += 1
    lexer_error(s_unterminated_comment, start)
    return stack_length

def equals1(index: int, length: int, c1: int) -> int:
    if length != 1 or index < 0 or index + 1 > stack_length: return 0
    return 1 if memory[index] == c1 else 0

def equals2(index: int, length: int, c1: int, c2: int) -> int:
    if length != 2 or index < 0 or index + 2 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 else 0

def equals3(index: int, length: int, c1: int, c2: int, c3: int) -> int:
    if length != 3 or index < 0 or index + 3 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 else 0

def equals4(index: int, length: int, c1: int, c2: int, c3: int, c4: int) -> int:
    if length != 4 or index < 0 or index + 4 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 else 0

def equals5(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int) -> int:
    if length != 5 or index < 0 or index + 5 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 else 0

def equals6(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int) -> int:
    if length != 6 or index < 0 or index + 6 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 else 0

def equals7(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int) -> int:
    if length != 7 or index < 0 or index + 7 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 else 0

def equals8(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int) -> int:
    if length != 8 or index < 0 or index + 8 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 else 0

def equals9(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int) -> int:
    if length != 9 or index < 0 or index + 9 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 else 0

def equals10(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int) -> int:
    if length != 10 or index < 0 or index + 10 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 else 0

def equals11(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int) -> int:
    if length != 11 or index < 0 or index + 11 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 else 0

def equals12(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int, c12: int) -> int:
    if length != 12 or index < 0 or index + 12 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and memory[index + 11] == c12 else 0

def equals13(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int, c12: int, c13: int) -> int:
    if length != 13 or index < 0 or index + 13 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and memory[index + 11] == c12 and memory[index + 12] == c13 else 0

def equals14(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int, c12: int, c13: int, c14: int) -> int:
    if length != 14 or index < 0 or index + 14 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and memory[index + 11] == c12 and memory[index + 12] == c13 and memory[index + 13] == c14 else 0

def equals15(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int, c12: int, c13: int, c14: int, c15: int) -> int:
    if length != 15 or index < 0 or index + 15 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and memory[index + 11] == c12 and memory[index + 12] == c13 and memory[index + 13] == c14 and memory[index + 14] == c15 else 0

def equals16(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int, c12: int, c13: int, c14: int, c15: int, c16: int) -> int:
    if length != 16 or index < 0 or index + 16 > stack_length: return 0
    return 1 if memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and memory[index + 11] == c12 and memory[index + 12] == c13 and memory[index + 13] == c14 and memory[index + 14] == c15 and memory[index + 15] == c16 else 0

# -----------------------------------------------------------------------------
# Lexer
# -----------------------------------------------------------------------------

def update_lexer_stack_pointer(value: int) -> None:
    global lexer_stack_pointer
    if value < 0 or value > lexer_stack_length:
        runtime_error(s_lexer_stack_limit)
    lexer_stack_pointer = value

def increment_lexer_stack_pointer(increment: int) -> None:
    update_lexer_stack_pointer(lexer_stack_pointer + increment)

def write_to_lexer_stack(value: int) -> None:
    if lexer_stack_pointer < 0 or lexer_stack_pointer >= lexer_stack_length:
        runtime_error(s_lexer_stack_limit)
    if value < 0 or value > 255:
        runtime_error(s_invalid_token)
    lexer_buffer[lexer_stack_pointer] = value
    increment_lexer_stack_pointer(1)

def read_lexer_stack_i32(address: int) -> int:
    if address < 0 or address + 4 > lexer_stack_pointer:
        runtime_error(s_lexer_stack_limit)
    return lexer_buffer[address] + (lexer_buffer[address + 1] << 8) + (lexer_buffer[address + 2] << 16) + (lexer_buffer[address + 3] << 24)

def write_lexer_stack_i32(address: int, value: int) -> None:
    if address != lexer_stack_pointer or address < 0 or address + 4 > lexer_stack_length:
        runtime_error(s_lexer_stack_limit)
    if value < 0 or value > 0xFFFFFFFF:
        runtime_error(s_memory_out_of_bounds)
    lexer_buffer[address] = value & 0xFF
    lexer_buffer[address + 1] = (value >> 8) & 0xFF
    lexer_buffer[address + 2] = (value >> 16) & 0xFF
    lexer_buffer[address + 3] = (value >> 24) & 0xFF
    increment_lexer_stack_pointer(4)

def write_token(type_id: int, length: int, start: int) -> None:
    # tokens are stored as: { type_id: byte, length: byte, start: int }, taking up (1 + 1 + 4) = 6 bytes
    if type_id <= 0 or type_id > 255 or length <= 0:
        lexer_error(s_invalid_token, start)
    if length > 255:
        lexer_error(s_token_length_limit, start)
    if start < 0 or start + length > stack_length or start > 0xFFFFFFFF:
        runtime_error(s_memory_out_of_bounds)

    if lexer_stack_pointer + 6 > lexer_stack_length:
        lexer_error(s_lexer_stack_limit, start)

    write_to_lexer_stack(type_id)
    write_to_lexer_stack(length)
    write_lexer_stack_i32(lexer_stack_pointer, start)

def isKeyword(index: int, length: int) -> int:
    # export, import, if, else, while, return, break, continue, struct, typedef
    if equals6(index, length, ord('e'), ord('x'), ord('p'), ord('o'), ord('r'), ord('t')):
        return res_export
    if equals6(index, length, ord('i'), ord('m'), ord('p'), ord('o'), ord('r'), ord('t')):
        return res_import
    if equals2(index, length, ord('i'), ord('f')):
        return res_if
    if equals4(index, length, ord('e'), ord('l'), ord('s'), ord('e')):
        return res_else
    if equals5(index, length, ord('w'), ord('h'), ord('i'), ord('l'), ord('e')):
        return res_while
    if equals6(index, length, ord('r'), ord('e'), ord('t'), ord('u'), ord('r'), ord('n')):
        return res_return
    if equals5(index, length, ord('b'), ord('r'), ord('e'), ord('a'), ord('k')):
        return res_break
    if equals8(index, length, ord('c'), ord('o'), ord('n'), ord('t'), ord('i'), ord('n'), ord('u'), ord('e')):
        return res_continue
    if equals6(index, length, ord('s'), ord('t'), ord('r'), ord('u'), ord('c'), ord('t')):
        return res_struct
    if equals7(index, length, ord('t'), ord('y'), ord('p'), ord('e'), ord('d'), ord('e'), ord('f')):
        return res_typedef
    return -1

def isType(index: int, length: int) -> int:
    # char, void, float, double, int, long
    if equals4(index, length, ord('c'), ord('h'), ord('a'), ord('r')):
        return other_builtin_type
    if equals4(index, length, ord('v'), ord('o'), ord('i'), ord('d')):
        return other_builtin_type
    if equals5(index, length, ord('f'), ord('l'), ord('o'), ord('a'), ord('t')):
        return other_builtin_type
    if equals6(index, length, ord('d'), ord('o'), ord('u'), ord('b'), ord('l'), ord('e')):
        return other_builtin_type
    if equals3(index, length, ord('i'), ord('n'), ord('t')):
        return other_builtin_type
    if equals4(index, length, ord('l'), ord('o'), ord('n'), ord('g')):
        return other_builtin_type
    return -1

def getDoubleOperator(index: int) -> int:
    if index < 0 or index + 1 >= stack_length:
        return -1
    if memory[index] == ord('=') and memory[index + 1] == ord('='): return op_eq
    if memory[index] == ord('+') and memory[index + 1] == ord('='): return op_add_assign
    if memory[index] == ord('-') and memory[index + 1] == ord('='): return op_sub_assign
    if memory[index] == ord('*') and memory[index + 1] == ord('='): return op_mul_assign
    if memory[index] == ord('/') and memory[index + 1] == ord('='): return op_div_assign
    if memory[index] == ord('%') and memory[index + 1] == ord('='): return op_mod_assign
    if memory[index] == ord('&') and memory[index + 1] == ord('='): return op_bitwise_and_assign
    if memory[index] == ord('|') and memory[index + 1] == ord('='): return op_bitwise_or_assign
    if memory[index] == ord('^') and memory[index + 1] == ord('='): return op_bitwise_xor_assign
    if memory[index] == ord('<') and memory[index + 1] == ord('='): return op_lte
    if memory[index] == ord('>') and memory[index + 1] == ord('='): return op_gte
    if memory[index] == ord('!') and memory[index + 1] == ord('='): return op_neq
    if memory[index] == ord('>') and memory[index + 1] == ord('>'): return op_shr
    if memory[index] == ord('<') and memory[index + 1] == ord('<'): return op_shl
    if memory[index] == ord('&') and memory[index + 1] == ord('&'): return op_logical_and
    if memory[index] == ord('|') and memory[index + 1] == ord('|'): return op_logical_or
    if memory[index] == ord('+') and memory[index + 1] == ord('+'): return op_increment
    if memory[index] == ord('-') and memory[index + 1] == ord('-'): return op_decrement
    if memory[index] == ord('~') and memory[index + 1] == ord('='): return op_bitwise_not_assign
    return -1

def getOperator(index: int) -> int:
    if index < 0 or index >= stack_length:
        return -1

    double = getDoubleOperator(index)
    if double != -1: 
        return double

    elif memory[index] == ord('-'): return op_sub
    elif memory[index] == ord('='): return op_assign
    elif memory[index] == ord('+'): return op_add
    elif memory[index] == ord('['): return op_left_bracket
    elif memory[index] == ord(']'): return op_right_bracket
    elif memory[index] == ord('{'): return op_left_brace
    elif memory[index] == ord('}'): return op_right_brace
    elif memory[index] == ord('|'): return op_bitwise_or
    elif memory[index] == ord('\\'): return op_back_slash
    elif memory[index] == ord(';'): return op_semicolon
    elif memory[index] == ord(':'): return op_colon
    elif memory[index] == ord('\''): return op_single_quote
    elif memory[index] == ord('"'): return op_double_quote
    elif memory[index] == ord(','): return op_comma
    elif memory[index] == ord('<'): return op_lt
    elif memory[index] == ord('.'): return op_dot
    elif memory[index] == ord('>'): return op_gt
    elif memory[index] == ord('/'): return op_div
    elif memory[index] == ord('?'): return op_question_mark
    elif memory[index] == ord('!'): return op_logical_not
    elif memory[index] == ord('@'): return op_at
    elif memory[index] == ord('#'): return op_hashtag
    elif memory[index] == ord('$'): return op_dollar
    elif memory[index] == ord('%'): return op_mod
    elif memory[index] == ord('^'): return op_bitwise_xor
    elif memory[index] == ord('&'): return op_bitwise_and
    elif memory[index] == ord('*'): return op_mul
    elif memory[index] == ord('('): return op_left_parenthesis
    elif memory[index] == ord(')'): return op_right_parenthesis
    elif memory[index] == ord('`'): return op_backtick
    elif memory[index] == ord('~'): return op_bitwise_not
    else: return -1

def isValidIdentifier(index: int, length: int) -> int:
    if index < 0 or length <= 0 or index + length > stack_length:
        return -1
    if not isIdentifierStart(index):
        return -1
    end = index + length
    index += 1
    while index < end:
        if not isIdentifierPart(index):
            return -1
        index += 1
    return other_identifier

def isNumberStart(index: int) -> int:
    if index < 0 or index >= stack_length:
        return 0
    return 1 if isIndexDegit(index) or (memory[index] == 46 and isIndexDegit(index + 1)) else 0

def captureNumber(index: int) -> int:
    start = index
    while isIndexDegit(index):
        index += 1
    if index < stack_length and memory[index] == 46:
        index += 1
        while isIndexDegit(index):
            index += 1

    if index < stack_length and (isIdentifierStart(index) or memory[index] == 46):
        lexer_error(s_invalid_number, start)
    return index

def isNumber(index: int, length: int) -> int:
    if index < 0 or length <= 0 or index + length > stack_length:
        return -1
    found_decimal = 0
    found_digit = 0
    end = index + length
    while index < end:
        if memory[index] == 46:
            if found_decimal:
                return -1
            found_decimal = 1
        elif isIndexDegit(index):
            found_digit = 1
        else:
            return -1
        index += 1
    if not found_digit:
        return -1
    return other_decimal if found_decimal else other_unsigned_integer

def isHexDigit(index: int) -> int:
    if index < 0 or index >= stack_length:
        return 0
    char = memory[index]
    return 1 if isIndexDegit(index) or (char >= ord('A') and char <= ord('F')) or (char >= 97 and char <= 102) else 0

def validateLiteral(start: int, end: int, capture: int) -> int:
    index = start + 1
    character_count = 0
    while index < end:
        if memory[index] == 92:
            escape_start = index
            index += 1
            if index >= end:
                lexer_error(s_invalid_escape, escape_start)
            char = memory[index]
            if char == 120: # \x followed by one or more hex digits
                index += 1
                if index >= end or not isHexDigit(index):
                    lexer_error(s_invalid_escape, escape_start)
                while index < end and isHexDigit(index):
                    index += 1
            elif char >= 48 and char <= 55: # up to three octal digits
                count = 0
                while index < end and count < 3 and memory[index] >= 48 and memory[index] <= 55:
                    index += 1
                    count += 1
            elif char == 39 or char == 34 or char == 63 or char == 92 or char == 97 or char == 98 or char == 102 or char == 110 or char == 114 or char == 116 or char == 118:
                index += 1
            else:
                lexer_error(s_invalid_escape, escape_start)
        else:
            index += 1
        character_count += 1
    if capture == 39:
        if character_count != 1:
            lexer_error(s_invalid_character, start)
        return other_character_literal
    return other_string_literal

def getTypeId(index: int, length: int) -> int:
    if index < 0 or length <= 0 or index + length > stack_length:
        return -1
    char = memory[index]
    if char == 34 or char == 39:
        end = getEndOfCapture(index, char)
        if end != index + length - 1:
            return -1
        return validateLiteral(index, end, char)
    if isIdentifierStart(index):
        if isValidIdentifier(index, length) == -1:
            return -1
        keyword = isKeyword(index, length)
        if keyword != -1:
            return keyword
        ty = isType(index, length)
        if ty != -1:
            return ty
        return other_identifier
    if isNumberStart(index):
        return isNumber(index, length)
    double = getDoubleOperator(index)
    if double != -1:
        return double if length == 2 else -1
    if length == 1:
        return getOperator(index)
    return -1

def lex():
    update_lexer_stack_pointer(0)
    index = 0
    while index < stack_length:
        index = skipWhiteSpace(index)
        if index >= stack_length:
            break
        start = index
        comment = isComment(index)
        if comment == 1:
            index = skipLine(index)
            continue
        if comment == 2:
            index = skipBlockComment(index)
            continue

        char = memory[index]
        if char == 34 or char == 39:
            end = getEndOfCapture(index, char)
            if end == -1:
                lexer_error(s_unterminated_literal, start)
            index = end + 1
        elif isNumberStart(index):
            index = captureNumber(index)
        elif isIdentifierStart(index):
            index = getEndOfWord(index)
        elif isOperator(index):
            if getDoubleOperator(index) != -1:
                index += 2
            else:
                index += 1
        else:
            lexer_error(s_invalid_token, start)

        length = index - start
        type_id = getTypeId(start, length)
        if type_id == -1 or length <= 0:
            lexer_error(s_invalid_token, start)
        write_token(type_id, length, start)

# -----------------------------------------------------------------------------
# Parser
# -----------------------------------------------------------------------------
def parse():
    pass

# -----------------------------------------------------------------------------
# Codegen helpers
# -----------------------------------------------------------------------------

# -----------------------------------------------------------------------------
# Compiler
# -----------------------------------------------------------------------------
def compile():
    pass

def main():
    lex()
    parse()
    compile()

def _start():
    handle_cli_input()
    main()
    handle_cli_output()

if __name__ == "__main__":
    _start()
