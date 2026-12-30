import sys
from pathlib import Path

# Capacities, 4 MiB
INPUT_LIMIT = 4 * 1024 * 1024 # global
OUTPUT_LIMIT = 4 * 1024 * 1024 # global
EOF_PADDING = 17 # global

memory = [] # global memory
output_buffer = [] # global output buffer

sectionMemory = list([0] * 1024 * 1024) # global
functionMemory = list([0] * 1024 * 1024) # global

output_path = "" # global
input_name = "" # global

# imported WASI function, did not use nread_ptr, but WAL version would write the number of bytes read to memory at that address.
# WASI will implement this function in the WAL version.
def fd_read(fd, iovs_ptr, iovs_len, nread_ptr):
    iovs_ptr.extend(fd.read(iovs_len))
    return 0

# imported WASI function, did not use nwritten_ptr, but WAL version would write the number of bytes written to memory at that address.
# WASI will implement this function in the WAL version. 
def fd_write(fd, iovs_ptr, iovs_len, nwritten_ptr): 
    if fd == 2:
        fd = sys.stderr.buffer
    written = fd.write(bytes(iovs_ptr[:iovs_len]))
    if written != iovs_len:
        exit_program(1)
    return 0

# imported WASI function
def proc_exit(status):
    sys.exit(status)

SECTION_BYTES_OUT = 0 # global
SECTION_LAST_BYTES_OUT = 0 # global
FUNCTION_BYTES_OUT = 0 # global
FUNCTION_LAST_BYTES_OUT = 0 # global
WRITING_TO_FUNCTION = 0 # global
LAST_SYMBOL_ID = 0 # global
CURRENT_SECTION: int = 0 # global
COUNT: int = 0 # global
IMPORT_FUNCTION_COUNT: int = 0 # global
IMPORT_MEMORY_COUNT: int = 0 # global
LOCAL_VARIABLE_COUNT: int = 0 # global
FUNCTION_SYMBOL_NAMES_START: int = 0 # global
FUNCTION_SYMBOL_VALUES_START: int = 0 # global
FUNCTION_SYMBOL_ID_START: int = 0 # global
PARSED_VALUE: int = 0 # global
STRING_LENGTH: int = 0 # global; includes the optional NUL byte

# All named things use the same two flat stacks. 
# Names are stored as ID, KIND, STR_LENGTH, STRING_BYTES.
# Values are stored as ID, VALUE.
# KIND 0 is a normal variable, KIND 1 is a control-flow label.
SYMBOL_VARIABLE = 0
SYMBOL_LABEL = 1
symbol_names = [0] * (64 * 1024 // 4) # 64 KiB of i32 slots
symbol_names_stack_index: int = 0 # global
symbol_values = [0] * (64 * 1024 // 4) # 64 KiB of i32 slots
symbol_values_stack_index: int = 0 # global

LABEL_SCOPE = 0 # global
LABEL_FIRST_SYMBOL_ID = 0 # global; labels from earlier functions are invalid

# Tracing
CURRENT_LINE = 1 # global

# Strings
s_ei_start = "Error `\0"
s_ei_end = "`: \0"
s_vdne_start = "Variable `\0"
s_vdne_end = "` does not exist.\n\0"
s_ihc_start = "Invalid hex character `\0"
s_ihc_end = "`, valid characters (0-9 and A-F).\n\0"
s_ibc_start = "Invalid binary character `\0"
s_ibc_end = "`, valid characters (0 and 1).\n\0"
s_iuc_start = "Invalid uleb character `\0"
s_iuc_end = "`, valid characters (0-9).\n\0"
s_iac_start = "Invalid ascii character `\0"
s_iac_end = "`, Expected a single character with ascii value within 1-127.\n\0"
s_ise_start = "Invalid SLEB 128 encoding `\0"
s_ise_end = "`, expected decimal digits with an optional leading minus sign, within the signed range of the target type.\n\0"
s_ifpn_start = "Invalid Floating-Point number `\0"
s_ifpn_end = "`, valid characters are (0-9, '-', and '.'), expects atleast 1 digit after sign if present, and number must not exceed exponent limit (i.e. 1.7976931348623157e+308).\n\0"
s_sizilc_start = "Scope is zero invalid label call `\0"
s_sizilc_end = "`.\n\0"
s_ik_start = "Invalid keyword `\0"
s_ik_end = "`.\n\0"
s_ldne_start = "Label `\0"
s_ldne_end = "` does not exist.\n\0"
s_ecind_start = "Error Code `\0"
s_ecind_end = "` is not defined.\n\0"
s_eool_start = "Error occurred on line `\0"
s_eool_end = "`.\n\0"
s_ois_start = "Occurred in Section `\0"
s_ois_end = "`.\n\0"
s_ois_TYPE = "TYPE\0"
s_ois_IMPORT = "IMPORT\0"
s_ois_FUNCTION = "FUNCTION\0"
s_ois_MEMORY = "MEMORY\0"
s_ois_GLOBAL = "GLOBAL\0"
s_ois_EXPORT = "EXPORT\0"
s_ois_CODE = "CODE\0"
s_ois_DATA = "DATA\0"
s_ois_CUSTOM = "CUSTOM\0"
s_pf = "Program Fault.\0"
s_idsuw_start = "Invalid define syntax. Unexpected word `\0"
s_define_type_end = "`. Valid syntax is 'define_type FUNCTION <parameter1_type> <parameter2_type...> -> <return_type>'. Additionally can not have void as parameter type unless it is the only parameter. Void is a valid return type.\n\0"
s_define_import_end = "`. Valid syntax is 'define_import <module> <name> FUNCTION_KIND <type_index>' or 'define_import <module> <name> MEMORY_KIND <flags> <min> [<max>]'. Memory flags: 0 = minimum only, 1 = minimum and maximum; sizes are in 64 KiB pages.\n\0"
s_define_function_end = "`. Valid syntax is 'define_function <type_index> <name>'\n\0"
s_define_export_end = "`. Valid syntax is 'define_export FUNCTION_KIND <function_index> <name>'\n\0"
s_define_memory_end = "`. Valid syntax is 'define_memory <flags> <min> [<max>] <name>'. Flags: 0 = minimum only, 1 = minimum and maximum; sizes are in 64 KiB pages, with 0 <= min <= max <= 65536.\n\0"
s_define_data_end = "`. Syntax: define_data active <offset> STRING/STRING_NT \"text\" or DATA <length> <bytes>; passive omits the offset.\n\0"
s_define_code_end = "`. Valid syntax is 'define_code <parameter1_type> <parameter1_name> <parameters...>' or 'define_code none' AND expected next keyword to be 'define_locals'\n\0"
s_define_locals_end = "`. Valid syntax is 'define_locals <local1_type> <local1_name> <locals...>' or 'define_locals none'\n\0"
s_define_strings_end = "`. Syntax: define_strings <address> <name> <STRING/STRING_NT> <quoted text> ... end.\n\0"
s_define_globals_end = "`. Syntax: define_globals <address> <i32/i64/f32/f64> <name> ... end (outside a function).\n\0"
s_define_global_end = "`. Syntax: define_global <MUTABLE/IMMUTABLE> <NAME> <TYPE> <VALUE>\n\0"

# runtime error strings
s_output_limit = "Generated binary exceeds the output buffer capacity\0"
s_cli_arguments = "Expected two arguments: python Assembler.py input.wal output.wasm\0"
s_input_file = "Input file does not exist or is not a regular file\0"
s_same_input_output = "Input and output must be different files\0"
s_input_limit = "Source exceeds the input region capacity\0"
s_non_ascii_source = "Source must contain only ASCII bytes\0"
s_nul_source = "Source must not contain embedded NUL bytes\0"
s_eof_padding = "Source leaves insufficient room for EOF padding\0"
s_output_directory = "Output directory does not exist\0"
s_output_file = "Output path is not a regular file\0"
s_function_capacity = "Function scratch buffer capacity exceeded\0"
s_section_capacity = "Section scratch buffer capacity exceeded\0"
s_symbol_names_capacity = "Symbol-name buffer capacity exceeded\0"
s_symbol_values_capacity = "Symbol-value buffer capacity exceeded\0"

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
    global output_path, input_name, memory

    if len(sys.argv) != 3:
        # The `python` command will not be in the WAL version, this is for the Python PythonTesting version.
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
        if character == 13:  # CR
            character = 10  # Replace with LF.
            # Consume the LF following CR, if present.
            if read_index < source_length:
                if source[read_index] == 10:
                    read_index += 1

        source[write_index] = character
        write_index += 1

    source_length = write_index

    # Determine whether a trailing newline is needed.
    needs_newline = 1
    if source_length > 0:
        if source[source_length - 1] == 10:
            needs_newline = 0

    # Reserve space for the newline and EOF padding before writing them.
    if source_length + needs_newline + EOF_PADDING > INPUT_LIMIT:
        runtime_error(s_eof_padding)

    # Allocate destination memory with room for the optional newline and padding.
    memory = [0] * (source_length + needs_newline + EOF_PADDING)

    # Copy only the normalized source bytes.
    index = 0
    while index < source_length:
        memory[index] = source[index]
        index += 1

    if needs_newline == 1:
        memory[source_length] = 10
        source_length += 1

    # EOF padding is already zero from allocation.
    output_buffer.clear()

def handle_cli_output():
    if not output_path.parent.is_dir():
        runtime_error(s_output_directory)
    if output_path.exists() and not output_path.is_file():
        runtime_error(s_output_file)
    with output_path.open("wb") as output_file:
        fd_write(output_file, output_buffer, len(output_buffer), 0)

def writeSectionChar(char: int) -> None:
    global SECTION_BYTES_OUT
    global FUNCTION_BYTES_OUT
    global WRITING_TO_FUNCTION
    if WRITING_TO_FUNCTION == 1:
        if FUNCTION_BYTES_OUT >= len(functionMemory):
            runtime_error(s_function_capacity)
        functionMemory[FUNCTION_BYTES_OUT] = char
        FUNCTION_BYTES_OUT = FUNCTION_BYTES_OUT + 1
    else:
        if SECTION_BYTES_OUT >= len(sectionMemory):
            runtime_error(s_section_capacity)
        sectionMemory[SECTION_BYTES_OUT] = char
        SECTION_BYTES_OUT = SECTION_BYTES_OUT + 1 

def writeSection(writing_function: int, type: int, length: int, start: int) -> None:
    section_length = length
    count = COUNT
    
    if writing_function == 0:
        write_char(type)
        remaining_count = count
        if count == 0 and type != 0:
            length += 1 # Empty vector sections still encode their zero count.
        while remaining_count > 0:
            length += 1
            remaining_count >>= 7

    # write length and count as ULEB128
    length_byte = 0

    while True:
        length_byte = length & 0x7F

        if length >= 128:
            length_byte |= 0x80

        if writing_function == 1:
            writeSectionChar(length_byte)
        else:
            write_char(length_byte)
        length = length >> 7
        if length == 0:
            break

    count_byte = 0
    if count == 0 and writing_function == 0 and type != 0:
        write_char(0)

    while count > 0 and writing_function == 0: # The zero count was handled above.
        count_byte = count & 0x7F

        if count >= 128:
            count_byte |= 0x80

        write_char(count_byte)
        count = count >> 7

    # write section data
    index = start

    while index < start + section_length:
        if writing_function == 1:
            writeSectionChar(functionMemory[index])
        else:
            write_char(sectionMemory[index])
        index += 1

def isWhiteSpace(index: int) -> int:
    return memory[index] == ord(' ') or memory[index] == ord('\t') or memory[index] == ord('\n')

def skipWhiteSpace(index: int) -> int:
    global CURRENT_LINE
    while True:
        if memory[index] == ord('\n'):
            CURRENT_LINE = CURRENT_LINE + 1
        if not isWhiteSpace(index):
            break
        index = index + 1
    return index

def isComment(index: int) -> int:
    return memory[index] == ord(';')

def skipComment(index: int) -> int:
    while True:
        if memory[index] == ord('\n'):
            break
        index = index + 1
    return index

def equals2(index: int, c1: int, c2: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and isWhiteSpace(index + 2)

def equals3(index: int, c1: int, c2: int, c3: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and isWhiteSpace(index + 3)

def equals4(index: int, c1: int, c2: int, c3: int, c4: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and isWhiteSpace(index + 4)

def equals5(index: int, c1: int, c2: int, c3: int, c4: int, c5: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and isWhiteSpace(index + 5)

def equals6(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and isWhiteSpace(index + 6)

def equals7(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and isWhiteSpace(index + 7)

def equals8(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and isWhiteSpace(index + 8)

def equals9(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and isWhiteSpace(index + 9)

def equals10(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and isWhiteSpace(index + 10)

def equals11(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and isWhiteSpace(index + 11)

def equals12(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int, c12: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and memory[index + 11] == c12 and isWhiteSpace(index + 12)

def equals13(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int, c12: int, c13: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and memory[index + 11] == c12 and memory[index + 12] == c13 and isWhiteSpace(index + 13)

def equals14(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int, c12: int, c13: int, c14: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and memory[index + 11] == c12 and memory[index + 12] == c13 and memory[index + 13] == c14 and isWhiteSpace(index + 14)

def equals15(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int, c12: int, c13: int, c14: int, c15: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and memory[index + 11] == c12 and memory[index + 12] == c13 and memory[index + 13] == c14 and memory[index + 14] == c15 and isWhiteSpace(index + 15)

def equals16(index: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int, c9: int, c10: int, c11: int, c12: int, c13: int, c14: int, c15: int, c16: int) -> int:
    return memory[index] == c1 and memory[index + 1] == c2 and memory[index + 2] == c3 and memory[index + 3] == c4 and memory[index + 4] == c5 and memory[index + 5] == c6 and memory[index + 6] == c7 and memory[index + 7] == c8 and memory[index + 8] == c9 and memory[index + 9] == c10 and memory[index + 10] == c11 and memory[index + 11] == c12 and memory[index + 12] == c13 and memory[index + 13] == c14 and memory[index + 14] == c15 and memory[index + 15] == c16 and isWhiteSpace(index + 16)

def error(index, value):
    print_string(s_ei_start)
    print_i32(value)
    print_string(s_ei_end)
    index_pointer = index
    if value == 0x01:
        print_string(s_ihc_start)
        print_char(memory[index_pointer])
        print_string(s_ihc_end)
    if value == 0x02:
        print_string(s_ibc_start)
        print_char(memory[index_pointer])
        print_string(s_ibc_end)
    if value == 0x03:
        print_string(s_vdne_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_vdne_end)
    if value == 0x04:
        print_string(s_ik_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_ik_end)
    if value == 0x05:
        print_string(s_ldne_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_ldne_end)
    if value == 0x06:
        print_string(s_sizilc_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_sizilc_end)
    if value == 0x07:
        print_string(s_iac_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_iac_end)
    if value == 0x08:
        print_string(s_ise_start)
        print_char(memory[index_pointer])
        print_string(s_ise_end)
    if value == 0x09:
        print_string(s_iuc_start)
        print_char(memory[index_pointer])
        print_string(s_iuc_end)
    if value == 0x0A:
        print_string(s_ifpn_start)
        print_char(memory[index_pointer])
        print_string(s_ifpn_end)
    if value == 0x0B:
        print_string(s_idsuw_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_define_type_end)
    if value == 0x0C:
        print_string(s_idsuw_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_define_import_end)
    if value == 0x0D:
        print_string(s_idsuw_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_define_function_end)
    if value == 0x0E:
        print_string(s_idsuw_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_define_export_end)
    if value == 0x0F:
        print_string(s_idsuw_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_define_memory_end)
    if value == 0x10:
        print_string(s_idsuw_start)
        while memory[index_pointer] != 0 and not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_define_data_end)
    if value == 0x11:
        print_string(s_idsuw_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_define_code_end)
    if value == 0x12:
        print_string(s_idsuw_start)
        while not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_define_locals_end)
    if value == 0x13 or value == 0x14:
        print_string(s_idsuw_start)
        while memory[index_pointer] != 0 and not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_define_strings_end if value == 0x13 else s_define_globals_end)
    if value == 0x15:
        print_string(s_idsuw_start)
        while memory[index_pointer] != 0 and not isWhiteSpace(index_pointer):
            print_char(memory[index_pointer])
            index_pointer += 1
        print_string(s_define_global_end)
    if value > 0x15 or value < 0x01:
        print_i32(value)
        print_string(s_ecind_end)

    print_string(s_ois_start)
    if CURRENT_SECTION == 0x00:
        print_string(s_ois_CUSTOM)
    if CURRENT_SECTION == 0x01:
        print_string(s_ois_TYPE)
    if CURRENT_SECTION == 0x02:
        print_string(s_ois_IMPORT)
    if CURRENT_SECTION == 0x03:
        print_string(s_ois_FUNCTION)
    if CURRENT_SECTION == 0x05:
        print_string(s_ois_MEMORY)
    if CURRENT_SECTION == 0x06:
        print_string(s_ois_GLOBAL)
    if CURRENT_SECTION == 0x07:
        print_string(s_ois_EXPORT)
    if CURRENT_SECTION == 0x0A:
        print_string(s_ois_CODE)
    if CURRENT_SECTION == 0x0B:
        print_string(s_ois_DATA)
    print_string("` of file `")
    print_string(input_name)
    print_string("`.\n")
        
    print_string(s_eool_start)
    print_i32(CURRENT_LINE)
    print_string(s_eool_end)

    index_pointer = index
    while index_pointer > 0 and memory[index_pointer - 1] != ord('\n'):
        index_pointer -= 1
    start_of_line = index_pointer
    
    print_char(ord('\n'))
    while memory[index_pointer] != 0 and memory[index_pointer] != ord('\n'):
        print_char(memory[index_pointer])
        index_pointer += 1
    print_char(ord('\n'))
    while start_of_line < index:
        print_char(ord(' '))
        start_of_line += 1
    while memory[start_of_line] != 0 and not isWhiteSpace(start_of_line):
        print_char(ord('~'))
        start_of_line += 1
    print_char(ord('\n'))
    print_char(ord('\n'))

    print_string(s_pf)
    exit_program(value)

def writeByte(number: int):
    byte = 0

    if number == 0:
        writeSectionChar(0x00)
        return

    while number > 0:
        byte = number & 0x7F
        if number >= 128:
            byte |= 0x80
        writeSectionChar(byte)
        number = number >> 7

def writeSignedByte(number: int):
    while True:
        byte = number & 0x7F
        number >>= 7

        finished = (
            (number == 0 and (byte & 0x40) == 0) or
            (number == -1 and (byte & 0x40) != 0)
        )

        if not finished:
            byte |= 0x80

        writeSectionChar(byte)

        if finished:
            return

def writeFromHex(index: int) -> int:
    index = skipWhiteSpace(index)
    result = 0
    val = 0
    char = 0
    
    while True:
        char = memory[index]

        if char >= ord('0') and char <= ord('9'):
            val = char - ord('0')
        elif char >= ord('A') and char <= ord('F'):
            val = char - ord('A') + 10
        elif char >= ord('a') and char <= ord('f'):
            val = char - ord('a') + 10
        else:
            error(index, 0x01)
        
        result = result * 16 + val

        index = index + 1
        if isWhiteSpace(index):
            break
    
    writeByte(result)

    return index

def writeFromBin(index: int) -> int:
    index = skipWhiteSpace(index)
    result = 0
    val = 0
    char = 0
    
    while True:
        char = memory[index]

        if char == ord('0') or char == ord('1'):
            val = char - ord('0')
        else:
            error(index, 0x02)
        
        result = (result << 1) | val

        index = index + 1
        if isWhiteSpace(index):
            break
    
    writeByte(result)

    return index

def writeFromString(index: int) -> int:
    index = skipWhiteSpace(index)
    while True:
        writeSectionChar(memory[index])

        index = index + 1
        if isWhiteSpace(index):
            break
    return index

def writeFromUleb(index: int) -> int:
    index = skipWhiteSpace(index)
    result = 0
    digit = 0

    while True:
        
        if memory[index] < ord('0') or memory[index] > ord('9'):
            error(index, 0x09)

        digit = memory[index] - ord('0')
        result = result * 10 + digit

        index += 1
        if isWhiteSpace(index):
            break

    writeByte(result)
    return index

def writeFromSleb(index: int, bits: int = 32) -> int:
    index = skipWhiteSpace(index)
    number_start = index
    negative = 0
    number = 0

    if memory[index] == ord('-'):
        negative = 1
        index += 1

    if memory[index] < ord('0') or memory[index] > ord('9'):
        error(number_start, 0x08)

    while memory[index] != 0 and not isWhiteSpace(index):
        char = memory[index]

        if char < ord('0') or char > ord('9'):
            error(index, 0x08)

        number = number * 10 + char - ord('0')
        if number > (1 << (bits - 1)) - 1 + negative:
            error(number_start, 0x08 if CURRENT_SECTION == 6 else 0x04)
        index += 1

    if negative:
        number = -number

    writeSignedByte(number)
    return index

def writeFromAscii(index: int) -> int:
    index = skipWhiteSpace(index)
    char = memory[index]

    if char > 127:
        error(index, 0x07)

    if memory[index + 1] != 0 and not isWhiteSpace(index + 1):
        error(index, 0x07)

    if char >= 64:
        writeSectionChar(char | 0x80)
        writeSectionChar(0)
    else:
        writeSectionChar(char)

    return index + 1

def writeFromFloat32(index: int) -> int:
    return writeFromFloat(index, 23, 8, 127)

def writeFromFloat64(index: int) -> int:
    return writeFromFloat(index, 52, 11, 1023)

def writeFromFloat(index: int, fraction_bits: int, exponent_bits: int, bias: int) -> int:
    index = skipWhiteSpace(index)
    number_start = index

    negative = 0
    decimal_seen = 0
    digit_count = 0

    number = 0.0
    scale = 1.0

    if memory[index] == 45:
        negative = 1
        index += 1

    while memory[index] != 0 and not isWhiteSpace(index):
        char = memory[index]

        if char == 46:
            if decimal_seen:
                error(index, 0x0A)

            decimal_seen = 1

        else:
            if char < 48 or char > 57:
                error(index, 0x0A)

            number = number * 10.0 + (char - 48)
            digit_count += 1

            if decimal_seen:
                scale *= 10.0

            if number > 1.7976931348623157e308:
                error(number_start, 0x0A)

            if scale > 1.7976931348623157e308:
                error(number_start, 0x0A)

        index += 1

    if digit_count == 0:
        error(number_start, 0x0A)

    number = number / scale

    writeFloatBits(number, negative, fraction_bits, exponent_bits, bias, number_start)
    return index

def writeFloatBits(number: float, negative: int, fraction_bits: int, exponent_bits: int, bias: int, number_start: int):
    exponent = 0
    encoded_exponent = 0
    fraction = 0
    exponent_limit = (1 << exponent_bits) - 1

    if number != 0.0:
        while number >= 2.0: # Normalize towards 1 <= number < 2.
            number /= 2.0
            exponent += 1

        while number < 1.0 and exponent > 1 - bias: # Stop at the smallest normal exponent.
            number *= 2.0
            exponent -= 1

        if number < 1.0: # Subnormal: no implicit leading 1.
            encoded_exponent = 0
        else:
            encoded_exponent = exponent + bias
            number -= 1.0

        if encoded_exponent >= exponent_limit:
            error(number_start, 0x0A)

        # Extract the fraction one binary digit at a time.
        bit_index = 0

        while bit_index < fraction_bits:
            number *= 2.0
            fraction <<= 1

            if number >= 1.0:
                fraction |= 1
                number -= 1.0

            bit_index += 1

        # Round to nearest, resolving exact ties towards even.
        if number > 0.5 or (
            number == 0.5 and (fraction & 1) != 0
        ):
            fraction += 1

        # Rounding can carry into the exponent.
        if fraction == (1 << fraction_bits):
            fraction = 0
            encoded_exponent += 1

        if encoded_exponent >= exponent_limit:
            error(number_start, 0x0A)

    bits = (negative << (fraction_bits + exponent_bits)) | (encoded_exponent << fraction_bits) | fraction

    byte_count = (1 + exponent_bits + fraction_bits) // 8
    byte_index = 0

    # Least-significant byte first: little endian.
    while byte_index < byte_count:
        writeSectionChar(bits & 0xFF)
        bits >>= 8
        byte_index += 1

def check_symbol_capacity(name_length: int):
    if symbol_names_stack_index + 3 + name_length > len(symbol_names):
        runtime_error(s_symbol_names_capacity)
    if symbol_values_stack_index + 2 > len(symbol_values):
        runtime_error(s_symbol_values_capacity)

def setVariable(index: int) -> int:
    global LAST_SYMBOL_ID
    global symbol_names_stack_index
    global symbol_values_stack_index

    variable_name_start = index
    variable_name_length = 0
    loop_index = 0
    result = 0

    while memory[index + variable_name_length] != 0 and not isWhiteSpace(index + variable_name_length):
        variable_name_length += 1
    index += variable_name_length

    index = skipWhiteSpace(index)

    # Get value
    while True:
        digit = memory[index] - ord('0')
        result = result * 10 + digit
        index += 1

        if isWhiteSpace(index):
            break

    # Check if variable already exists
    name_index = 0

    while name_index < symbol_names_stack_index:
        symbol_id = symbol_names[name_index]
        symbol_kind = symbol_names[name_index + 1]
        name_length = symbol_names[name_index + 2]

        if symbol_kind == SYMBOL_VARIABLE and name_length == variable_name_length:
            matches = True

            for i in range(variable_name_length):
                if symbol_names[name_index + 3 + i] != memory[variable_name_start + i]:
                    matches = False
                    break

            if matches:
                # Find existing value by symbol ID
                value_index = 0

                while value_index < symbol_values_stack_index:
                    if symbol_values[value_index] == symbol_id:
                        symbol_values[value_index + 1] = result
                        return index

                    value_index += 2

        # Move to next symbol
        name_index += 3 + name_length

    # Variable does not exist; create it
    check_symbol_capacity(variable_name_length)

    # Store variable name
    symbol_names[symbol_names_stack_index] = LAST_SYMBOL_ID
    symbol_names_stack_index += 1

    symbol_names[symbol_names_stack_index] = SYMBOL_VARIABLE
    symbol_names_stack_index += 1

    symbol_names[symbol_names_stack_index] = variable_name_length
    symbol_names_stack_index += 1

    while loop_index < variable_name_length:
        symbol_names[symbol_names_stack_index] = memory[variable_name_start + loop_index]
        symbol_names_stack_index += 1
        loop_index += 1

    # Store variable value
    symbol_values[symbol_values_stack_index] = LAST_SYMBOL_ID
    symbol_values_stack_index += 1

    symbol_values[symbol_values_stack_index] = result
    symbol_values_stack_index += 1

    LAST_SYMBOL_ID += 1

    return index

def getVariable(index: int, signed_bits: int = 0) -> int:
    variable_name_start = index
    variable_name_length = 0
    vname_pointer = 0
    variable_id = 0
    matches = 0
    stored_name_length = 0

    while memory[index + variable_name_length] != 0 and not isWhiteSpace(index + variable_name_length):
        variable_name_length += 1
    index += variable_name_length

    # Search symbol names for a normal variable.
    while vname_pointer < symbol_names_stack_index:
        variable_id = symbol_names[vname_pointer]
        vname_pointer += 1

        symbol_kind = symbol_names[vname_pointer]
        vname_pointer += 1

        stored_name_length = symbol_names[vname_pointer]
        vname_pointer += 1

        matches = 1

        # Lengths must match first
        if stored_name_length != variable_name_length:
            matches = 0
        if symbol_kind != SYMBOL_VARIABLE:
            matches = 0

        # Compare characters
        loop_index = 0
        while loop_index < stored_name_length:

            if matches == 1:
                if memory[variable_name_start + loop_index] != symbol_names[vname_pointer + loop_index]:
                    matches = 0

            loop_index += 1

        if matches == 1:
            value_pointer = 0
            while value_pointer < symbol_values_stack_index:
                if symbol_values[value_pointer] == variable_id:
                    value = symbol_values[value_pointer + 1]

                    if signed_bits:
                        if value < -(1 << (signed_bits - 1)) or value >= (1 << signed_bits):
                            error(variable_name_start, 0x04)
                        # Accept the unsigned spelling of an integer bit pattern.
                        if value >= (1 << (signed_bits - 1)):
                            value -= 1 << signed_bits
                        writeSignedByte(value)
                    else:
                        writeByte(value)
                    return index

                value_pointer += 2

        vname_pointer += stored_name_length

    error(variable_name_start, 0x03)

def setLabel(index: int) -> int:
    global LAST_SYMBOL_ID
    global symbol_names_stack_index
    global symbol_values_stack_index

    label_start = index
    label_length = 0
    loop_index = 0

    while memory[index + label_length] != 0 and not isWhiteSpace(index + label_length):
        label_length += 1
    index += label_length

    if label_length == 0 or LABEL_SCOPE == 0:
        error(label_start, 0x05)

    check_symbol_capacity(label_length)

    # Store label name: ID, kind, length, then each character byte.
    symbol_names[symbol_names_stack_index] = LAST_SYMBOL_ID
    symbol_names_stack_index += 1
    symbol_names[symbol_names_stack_index] = SYMBOL_LABEL
    symbol_names_stack_index += 1
    symbol_names[symbol_names_stack_index] = label_length
    symbol_names_stack_index += 1
    while loop_index < label_length:
        symbol_names[symbol_names_stack_index] = memory[label_start + loop_index]
        symbol_names_stack_index += 1
        loop_index += 1

    # Store label value: ID and the control-flow scope it refers to.
    symbol_values[symbol_values_stack_index] = LAST_SYMBOL_ID
    symbol_values_stack_index += 1
    symbol_values[symbol_values_stack_index] = LABEL_SCOPE
    symbol_values_stack_index += 1

    LAST_SYMBOL_ID += 1
    return index

def getLabel(index: int) -> int:
    label_start = index
    label_length = 0
    name_pointer = 0
    label_id = 0
    stored_length = 0
    matches = 0

    while memory[index + label_length] != 0 and not isWhiteSpace(index + label_length):
        label_length += 1
    index += label_length

    while name_pointer < symbol_names_stack_index:
        label_id = symbol_names[name_pointer]
        name_pointer += 1
        symbol_kind = symbol_names[name_pointer]
        name_pointer += 1
        stored_length = symbol_names[name_pointer]
        name_pointer += 1
        matches = 1

        if stored_length != label_length:
            matches = 0
        if symbol_kind != SYMBOL_LABEL:
            matches = 0
        if label_id < LABEL_FIRST_SYMBOL_ID:
            matches = 0

        loop_index = 0
        while loop_index < stored_length:
            if matches == 1:
                if memory[label_start + loop_index] != symbol_names[name_pointer + loop_index]:
                    matches = 0
            loop_index += 1

        if matches == 1:
            value_pointer = 0
            while value_pointer < symbol_values_stack_index:
                if symbol_values[value_pointer] == label_id:
                    label_scope = symbol_values[value_pointer + 1]
                    branch_depth = LABEL_SCOPE - label_scope
                    if branch_depth < 0:
                        error(label_start, 0x06)
                    writeByte(branch_depth)
                    return index
                value_pointer += 2

        name_pointer += stored_length

    error(label_start, 0x05)

def handle_defines_type(index: int) -> int:
    global COUNT, symbol_names_stack_index, symbol_names
    # define_type FUNCTION f64 f64 -> f64
    # 0x60 0x01 0x7C 0x01 0x7C
    # defines variable: #t_f64__f64 0
    index = skipWhiteSpace(index + 11)

    if equals8(index, ord('F'), ord('U'), ord('N'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N')):
        index += 8
        writeSectionChar(0x60)
    else:
        error(index, 0x0B)

    void_return_type = 0
    void_parameter = 0
    parameter_count = 0
    arrow_occured = 0
    index_temp = index
    arrow_index = 0
    while True:
        index_temp = skipWhiteSpace(index_temp)
        if equals2(index_temp, ord('-'), ord('>')):
            arrow_index = index_temp
            arrow_occured = 1
        elif equals4(index_temp, ord('v'), ord('o'), ord('i'), ord('d')):
            if arrow_occured != 0:
                void_return_type = 1
            else:
                void_parameter += 1
        while not isWhiteSpace(index_temp):
            index_temp += 1

        if arrow_occured == 0:
            parameter_count += 1
        else:
            arrow_occured += 1
        
        if arrow_occured == 3:
            break

        if index_temp - index > 100:
            error(index, 0x0B)

    if void_parameter > 1 or (parameter_count != void_parameter and void_parameter > 0):
        error(index, 0x0B)

    # add variable name to symbol table
    variable_name_length = ((parameter_count + 1) * 4) + 2 # type has 4 bytes (3 for type 1 for underscore), parameter `(i32_)` + return type `_i32`, `t_` has 2 bytes
    if void_return_type == 1: # void is 4 bytes long
        variable_name_length += 1
    if void_parameter == 1: # void is 4 bytes long
        variable_name_length += 1

    add_variable_properties_from_defines(variable_name_length)

    symbol_names[symbol_names_stack_index] = ord('t')
    symbol_names[symbol_names_stack_index + 1] = ord('_')
    symbol_names_stack_index += 2

    if void_parameter == 1:
        writeSectionChar(0x00) # write no parameters
        index = arrow_index # start at the arrow
        symbol_names[symbol_names_stack_index] = ord('v')
        symbol_names[symbol_names_stack_index + 1] = ord('o')
        symbol_names[symbol_names_stack_index + 2] = ord('i')
        symbol_names[symbol_names_stack_index + 3] = ord('d')
        symbol_names[symbol_names_stack_index + 4] = ord('_')
        symbol_names_stack_index += 5
    else:
        writeSectionChar(parameter_count)

    found_arrow = 0
    while True:
        index = skipWhiteSpace(index)
        type_start = index

        if equals3(index, ord('i'), ord('3'), ord('2')):
            writeSectionChar(0x7F)
            index += 3
        elif equals3(index, ord('i'), ord('6'), ord('4')):
            writeSectionChar(0x7E)
            index += 3
        elif equals3(index, ord('f'), ord('3'), ord('2')):
            writeSectionChar(0x7D)
            index += 3
        elif equals3(index, ord('f'), ord('6'), ord('4')):
            writeSectionChar(0x7C)
            index += 3
        elif equals2(index, ord('-'), ord('>')):
            found_arrow = -1
            if void_return_type == 1:
                index += 2 # skip arrow
                index = skipWhiteSpace(index)
                index += 4 # skip void
                writeSectionChar(0x00)
                symbol_names[symbol_names_stack_index] = ord('_')
                symbol_names[symbol_names_stack_index + 1] = ord('v')
                symbol_names[symbol_names_stack_index + 2] = ord('o')
                symbol_names[symbol_names_stack_index + 3] = ord('i')
                symbol_names[symbol_names_stack_index + 4] = ord('d')
                symbol_names_stack_index += 5
                break
            writeSectionChar(0x01)
            index += 2
        else:
            error(index, 0x0B)
        
        if found_arrow == 1:
            symbol_names[symbol_names_stack_index] = ord('_')
            symbol_names[symbol_names_stack_index + 1] = memory[type_start]
            symbol_names[symbol_names_stack_index + 2] = memory[type_start + 1]
            symbol_names[symbol_names_stack_index + 3] = memory[type_start + 2]
            symbol_names_stack_index += 4
            break
        
        if found_arrow == -1:
            found_arrow = 1
        elif found_arrow != 0:
            found_arrow += 1

        if found_arrow == 0:
            symbol_names[symbol_names_stack_index] = memory[type_start]
            symbol_names[symbol_names_stack_index + 1] = memory[type_start + 1]
            symbol_names[symbol_names_stack_index + 2] = memory[type_start + 2]
            symbol_names[symbol_names_stack_index + 3] = ord('_')
            symbol_names_stack_index += 4

    add_variable_value_from_defines(COUNT)

    COUNT += 1
    return index

def write_memory_limits(index: int, error_code: int) -> int:
    # Both imported and locally defined memories contain inline limits.
    # Only ordinary, unshared 32-bit memories (flags 0 and 1) are supported.
    flags = 0
    minimum = 0
    field = 0
    while field < 2 + flags:
        index = skipWhiteSpace(index)
        start = index
        # Reuse the existing unsigned-number/symbol encoders, then read the
        # emitted ULEB value to validate the flags and page bounds.
        output_start = SECTION_BYTES_OUT
        if memory[index] == ord('$'):
            index = getVariable(index + 1)
        else:
            index = writeFromUleb(index)
        value = 0
        shift = 0
        position = output_start
        while position < SECTION_BYTES_OUT:
            value |= (sectionMemory[position] & 0x7F) << shift
            shift += 7
            position += 1
        if field == 0:
            if value != 0 and value != 1:
                error(start, error_code)
            flags = value
        elif field == 1:
            if value > 65536:
                error(start, error_code)
            minimum = value
        elif value < minimum or value > 65536:
            error(start, error_code)
        field += 1
    return index


def handle_defines_import(index: int) -> int:
    global COUNT, IMPORT_FUNCTION_COUNT, IMPORT_MEMORY_COUNT, symbol_names_stack_index, symbol_names
    # define_import env memory MEMORY_KIND 0 1
    # define_import env memory MEMORY_KIND 1 1 10
    # define_import env print_f64 FUNCTION_KIND $t_f64__void
    # defines variable #f_env_print_f64 0
    index = skipWhiteSpace(index + 14)
    
    is_function = 0
    module_start = 0
    module_end = 0
    name_start = 0
    name_end = 0
    
    twice = 0 # once for <module_name> and once for <function_name/import_name>
    while twice < 2:
        twice += 1

        if twice == 1:
            module_start = index
        else:
            name_start = index

        end = index
        while memory[end] != 0 and not isWhiteSpace(end):
            end += 1
        
        if end - index == 0:
            error(index, 0x0C)
        
        writeSectionChar(end - index)
        
        while index < end:
            writeSectionChar(memory[index])
            index += 1
        
        if twice == 1:
            module_end = end
        else:
            name_end = end

        index = skipWhiteSpace(index)
            
    if equals13(index, ord('F'), ord('U'), ord('N'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('K'), ord('I'), ord('N'), ord('D')):
        writeSectionChar(0x00)
        index += 13
        is_function = 1
    elif equals11(index, ord('M'), ord('E'), ord('M'), ord('O'), ord('R'), ord('Y'), ord('_'), ord('K'), ord('I'), ord('N'), ord('D')):
        writeSectionChar(0x02)
        index += 11
    else:
        error(index, 0x0C)
    
    index = skipWhiteSpace(index)

    if not is_function:
        index = write_memory_limits(index, 0x0C)
    elif memory[index] == ord('$'):
        index = getVariable(index + 1)
    else:
        index = writeFromUleb(index)

    add_variable_properties_from_defines(3 + module_end - module_start + name_end - name_start)
    
    if is_function: 
        symbol_names[symbol_names_stack_index] = ord('f')
    else: 
        symbol_names[symbol_names_stack_index] = ord('m')
    
    symbol_names[symbol_names_stack_index + 1] = ord('_')
    symbol_names_stack_index += 2
    while module_start < module_end:
        symbol_names[symbol_names_stack_index] = memory[module_start]
        symbol_names_stack_index += 1
        module_start += 1
    symbol_names[symbol_names_stack_index] = ord('_')
    symbol_names_stack_index += 1
    while name_start < name_end:
        symbol_names[symbol_names_stack_index] = memory[name_start]
        symbol_names_stack_index += 1
        name_start += 1
    add_variable_value_from_defines(IMPORT_FUNCTION_COUNT if is_function else IMPORT_MEMORY_COUNT)

    if is_function: 
        IMPORT_FUNCTION_COUNT += 1
    else: 
        IMPORT_MEMORY_COUNT += 1

    COUNT += 1
    return index

def handle_defines_function(index: int) -> int:
    global COUNT, symbol_names_stack_index, symbol_names
    # define_function $t_f64_f64__f64 pythagorean
    # 0x01 ; index
    # defines variable #f_pythagorean 1

    index = skipWhiteSpace(index + 15)

    if memory[index] == ord('$'):
        index = index = getVariable(index + 1)
    else:
        index = index = writeFromUleb(index)
    
    index = skipWhiteSpace(index)

    name_start = index
    while not isWhiteSpace(index):
        index += 1
    name_length = index - name_start

    if name_length == 0:
        error(index, 0x0D)

    add_variable_properties_from_defines(name_length + 2)

    symbol_names[symbol_names_stack_index] = ord('f')
    symbol_names[symbol_names_stack_index + 1] = ord('_')
    symbol_names_stack_index += 2

    add_variable_properties_name_from_defines(index, name_start) # the rest of the name after the `f_`
    add_variable_value_from_defines(IMPORT_FUNCTION_COUNT + COUNT)
    
    COUNT += 1
    return index

def handle_defines_export(index: int) -> int:
    global COUNT
    # define_export main FUNCTION_KIND $f_main
    index = skipWhiteSpace(index + 14)

    length = 0
    while memory[index + length] != 0 and not isWhiteSpace(index + length):
        length += 1
    
    if length == 0:
        error(index, 0x0E)
    
    writeSectionChar(length)
    
    start = index
    while index < start + length:
        writeSectionChar(memory[index])
        index += 1
    
    index = skipWhiteSpace(index)

    if equals13(index, ord('F'), ord('U'), ord('N'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('K'), ord('I'), ord('N'), ord('D')):
        writeSectionChar(0x00)
        index += 13
    elif equals11(index, ord('M'), ord('E'), ord('M'), ord('O'), ord('R'), ord('Y'), ord('_'), ord('K'), ord('I'), ord('N'), ord('D')):
        writeSectionChar(0x02)
        index += 11
    else:
        error(index, 0x0E)
    
    index = skipWhiteSpace(index)

    if memory[index] == ord('$'):
        index = getVariable(index + 1)
    else:
        index = writeFromUleb(index)
    
    COUNT += 1
    return index

def handle_defines_memory(index: int) -> int:
    global COUNT, symbol_names_stack_index, symbol_names
    # define_memory 0 97 section_memory
    # define_memory 1 1 10 section_memory (minimum 1, maximum 10 pages)
    # defines memory index #m_section_memory, after all imported memories
    # 0x00 0x61

    index = skipWhiteSpace(index + 14)

    index = write_memory_limits(index, 0x0F)
    
    index = skipWhiteSpace(index)

    name_start = index
    while not isWhiteSpace(index):
        index += 1
    name_length = index - name_start

    if name_length == 0:
        error(index, 0x0F)

    add_variable_properties_from_defines(name_length + 2)

    symbol_names[symbol_names_stack_index] = ord('m')
    symbol_names[symbol_names_stack_index + 1] = ord('_')
    symbol_names_stack_index += 2

    add_variable_properties_name_from_defines(index, name_start) # the rest of the name after the `m_`
    add_variable_value_from_defines(IMPORT_MEMORY_COUNT + COUNT)
    
    COUNT += 1
    return index

def skipWhiteSpaceAndComments(index: int) -> int: # allows define_globals and define_strings to have comments in between lines
    index = skipWhiteSpace(index)
    while isComment(index):
        index = skipWhiteSpace(skipComment(index))
    return index

def read_unsigned(index: int, error_code: int) -> int:
    global PARSED_VALUE
    index = skipWhiteSpaceAndComments(index)
    end = index
    while memory[end] != 0 and not isWhiteSpace(end):
        end += 1
    if memory[index] == ord('$'):
        start = index + 1
        pointer = 0
        while pointer < symbol_names_stack_index:
            length = symbol_names[pointer + 2]
            if (symbol_names[pointer + 1] == SYMBOL_VARIABLE and
                    length == end - start and
                    symbol_names[pointer + 3:pointer + 3 + length] == memory[start:end]):
                value_pointer = 0
                while value_pointer < symbol_values_stack_index:
                    if symbol_values[value_pointer] == symbol_names[pointer]:
                        PARSED_VALUE = symbol_values[value_pointer + 1]
                        if PARSED_VALUE < 0 or PARSED_VALUE > 0xFFFFFFFF:
                            error(index, error_code)
                        return end
                    value_pointer += 2
            pointer += 3 + length
        error(start, 0x03)
    if index == end:
        error(index, error_code)
    value = 0
    while index < end:
        digit = memory[index] - ord('0')
        if digit < 0 or digit > 9 or value > (0xFFFFFFFF - digit) // 10:
            error(index, error_code)
        value = value * 10 + digit
        index += 1
    PARSED_VALUE = value
    return index

def read_string(index: int, error_code: int, emit: int = 1) -> int:
    global CURRENT_LINE, STRING_LENGTH
    index = skipWhiteSpaceAndComments(index)
    terminated = 0
    if equals6(index, ord('S'), ord('T'), ord('R'), ord('I'), ord('N'), ord('G')):
        index += 6
    elif equals9(index, ord('S'), ord('T'), ord('R'), ord('I'), ord('N'), ord('G'), ord('_'), ord('N'), ord('T')):
        terminated = 1
        index += 9
    else:
        error(index, error_code)
    index = skipWhiteSpaceAndComments(index)
    if memory[index] != ord('"'):
        error(index, error_code)
    index += 1
    end = index
    while memory[end] != ord('"'):
        if memory[end] == 0:
            error(end, error_code)
        if memory[end] == 10:
            CURRENT_LINE += 1
        end += 1
    STRING_LENGTH = end - index + terminated
    if emit:
        writeByte(STRING_LENGTH)
        while index < end:
            writeSectionChar(memory[index])
            index += 1
        if terminated:
            writeSectionChar(0)
    return end + 1

def add_address_symbol(start: int, end: int, prefix: int, address: int) -> None:
    global symbol_names_stack_index
    add_variable_properties_from_defines(end - start + 2)
    symbol_names[symbol_names_stack_index] = prefix
    symbol_names[symbol_names_stack_index + 1] = ord('_')
    symbol_names_stack_index += 2
    add_variable_properties_name_from_defines(end, start)
    add_variable_value_from_defines(address)

def handle_defines_strings(index: int) -> int:
    # Define addresses only, in any section or function. define_data writes bytes.
    index = read_unsigned(index + 14, 0x13)
    address = PARSED_VALUE
    while True:
        index = skipWhiteSpaceAndComments(index)
        if equals3(index, ord('e'), ord('n'), ord('d')):
            return index + 3
        start = index
        while memory[index] != 0 and not isWhiteSpace(index):
            index += 1
        if start == index:
            error(index, 0x13)
        add_address_symbol(start, index, ord('s'), address)

        index = read_string(index, 0x13, 0)
        if STRING_LENGTH > 0xFFFFFFFF - address:
            error(index, 0x13)
        address += STRING_LENGTH

def handle_defines_globals(index: int) -> int:
    # These are linear-memory addresses, not Wasm global indices. No bytes
    # are emitted, and no alignment padding is inserted between entries.
    if WRITING_TO_FUNCTION:
        error(index, 0x14)
    index = read_unsigned(index + 14, 0x14)
    address = PARSED_VALUE
    while True:
        index = skipWhiteSpaceAndComments(index)
        if equals3(index, ord('e'), ord('n'), ord('d')):
            return index + 3
        if equals3(index, ord('i'), ord('3'), ord('2')) or equals3(index, ord('f'), ord('3'), ord('2')):
            size = 4
        elif equals3(index, ord('i'), ord('6'), ord('4')) or equals3(index, ord('f'), ord('6'), ord('4')):
            size = 8
        else:
            error(index, 0x14)
        index = skipWhiteSpaceAndComments(index + 3)
        start = index
        while memory[index] != 0 and not isWhiteSpace(index):
            index += 1
        if start == index or equals3(start, ord('e'), ord('n'), ord('d')):
            error(start, 0x14)
        if size > 0xFFFFFFFF - address:
            error(start, 0x14)
        add_address_symbol(start, index, ord('g'), address)
        address += size

def handle_defines_data(index: int) -> int:
    global COUNT
    if CURRENT_SECTION != 11 or WRITING_TO_FUNCTION:
        error(index, 0x10)
    index = skipWhiteSpaceAndComments(index + 11)
    if equals6(index, ord('a'), ord('c'), ord('t'), ord('i'), ord('v'), ord('e')):
        writeByte(0)
        index = read_unsigned(index + 6, 0x10)
        writeSectionChar(0x41)
        offset = PARSED_VALUE
        writeSignedByte(offset if offset < 0x80000000 else offset - 0x100000000)
        writeSectionChar(0x0B)
    elif equals7(index, ord('p'), ord('a'), ord('s'), ord('s'), ord('i'), ord('v'), ord('e')):
        writeByte(1)
        index += 7
    else:
        error(index, 0x10)
    index = skipWhiteSpaceAndComments(index)
    if equals4(index, ord('D'), ord('A'), ord('T'), ord('A')):
        index = read_unsigned(index + 4, 0x10)
        if PARSED_VALUE > INPUT_LIMIT:
            error(index, 0x10)
        writeByte(PARSED_VALUE)
    else:
        index = read_string(index, 0x10)
    COUNT += 1
    return index

def handle_defines_global(index: int) -> int:
    global COUNT, symbol_names_stack_index
    # define_global <MUTABLE/IMMUTABLE> <name> <type> <value>
    # defines variable: $gl_name

    if CURRENT_SECTION != 6 or WRITING_TO_FUNCTION:
        error(index, 0x15)
    index = skipWhiteSpace(index + 13)

    # Parse mutability FIRST, but save it for later
    mutability = 0
    if equals7(index, ord('M'), ord('U'), ord('T'), ord('A'), ord('B'), ord('L'), ord('E')):
        mutability = 0x01
        index += 7
    elif equals9(index, ord('I'), ord('M'), ord('M'), ord('U'), ord('T'), ord('A'), ord('B'), ord('L'), ord('E')):
        mutability = 0x00
        index += 9
    else:
        error(index, 0x15)

    index = skipWhiteSpace(index)

    # Parse name
    name_start = index
    name_length = 0
    while memory[name_start + name_length] != 0 and not isWhiteSpace(name_start + name_length):
        name_length += 1

    if name_length == 0:
        error(index, 0x15)

    name_end = name_start + name_length
    index = skipWhiteSpace(name_end)

    add_variable_properties_from_defines(name_length + 3)

    symbol_names[symbol_names_stack_index] = ord('g')
    symbol_names[symbol_names_stack_index + 1] = ord('l')
    symbol_names[symbol_names_stack_index + 2] = ord('_')
    symbol_names_stack_index += 3

    add_variable_properties_name_from_defines(name_end, name_start)
    add_variable_value_from_defines(COUNT)

    # Parse and write valtype FIRST, then determine const opcode
    const_op = 0
    if equals3(index, ord('i'), ord('3'), ord('2')):
        writeSectionChar(0x7F)
        const_op = 0x41
    elif equals3(index, ord('i'), ord('6'), ord('4')):
        writeSectionChar(0x7E)
        const_op = 0x42
    elif equals3(index, ord('f'), ord('3'), ord('2')):
        writeSectionChar(0x7D)
        const_op = 0x43
    elif equals3(index, ord('f'), ord('6'), ord('4')):
        writeSectionChar(0x7C)
        const_op = 0x44
    else:
        error(index, 0x15)

    index += 3

    # Now write mutability (valtype -> mut order required by Wasm)
    writeSectionChar(mutability)

    index = skipWhiteSpace(index)

    # Write init expression: <const_op> <encoded_value> 0x0B
    writeSectionChar(const_op)
    if memory[index] == 0:
        error(index, 0x15)
    if const_op == 0x41:
        index = writeFromSleb(index)
    elif const_op == 0x42:
        index = writeFromSleb(index, 64)
    elif const_op == 0x43:
        index = writeFromFloat32(index)
    else:
        index = writeFromFloat64(index)

    writeSectionChar(0x0B) # END

    COUNT += 1
    return index

def handle_defines_code(index: int) -> int:
    global COUNT, WRITING_TO_FUNCTION, LABEL_SCOPE, LABEL_FIRST_SYMBOL_ID, FUNCTION_LAST_BYTES_OUT, LOCAL_VARIABLE_COUNT, FUNCTION_SYMBOL_NAMES_START, FUNCTION_SYMBOL_VALUES_START, FUNCTION_SYMBOL_ID_START
    # define_code f64 a f64 b
    # define variables: #a 0 #b 1

    index = skipWhiteSpace(index + 11)

    FUNCTION_SYMBOL_NAMES_START = symbol_names_stack_index
    FUNCTION_SYMBOL_VALUES_START = symbol_values_stack_index
    FUNCTION_SYMBOL_ID_START = LAST_SYMBOL_ID

    FUNCTION_LAST_BYTES_OUT = FUNCTION_BYTES_OUT
    WRITING_TO_FUNCTION = 1
    LABEL_SCOPE = 0
    LABEL_FIRST_SYMBOL_ID = LAST_SYMBOL_ID
    COUNT += 1
    LOCAL_VARIABLE_COUNT = 0

    if equals4(index, ord('n'), ord('o'), ord('n'), ord('e')):
        return index + 4
    
    while memory[index] != 0:
        index = skipWhiteSpaceAndComments(index)

        if equals3(index, ord('i'), ord('3'), ord('2')):
            index = skipWhiteSpace(index + 3)
        elif equals3(index, ord('f'), ord('3'), ord('2')):
            index = skipWhiteSpace(index + 3)
        elif equals3(index, ord('i'), ord('6'), ord('4')):
            index = skipWhiteSpace(index + 3)
        elif equals3(index, ord('f'), ord('6'), ord('4')):
            index = skipWhiteSpace(index + 3)
        elif equals13(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('l'), ord('o'), ord('c'), ord('a'), ord('l'), ord('s')):
            return index
        elif equals14(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('s'), ord('t'), ord('r'), ord('i'), ord('n'), ord('g'), ord('s')):
            index = handle_defines_strings(index)
            continue
        else:
            error(index, 0x11)

        name_start = index
        while not isWhiteSpace(index):
            index += 1
        name_length = index - name_start
        
        add_variable_properties_from_defines(name_length)
        add_variable_properties_name_from_defines(index, name_start)
        add_variable_value_from_defines(LOCAL_VARIABLE_COUNT)

        LOCAL_VARIABLE_COUNT += 1
    
    return index

def handle_defines_locals(index: int) -> int:
    global LOCAL_VARIABLE_COUNT
    # define_locals none
    # define_locals f32 a i32 b
    # define variables: #a 0 #b 1
    # 0x02 0x01 0x7D 0x01 0x7F
    
    index = skipWhiteSpace(index + 13)

    if equals4(index, ord('n'), ord('o'), ord('n'), ord('e')):
        writeSectionChar(0x00)
        return index + 4
    
    locals_start = index
    local_count = 0

    while memory[index] != 0:
        index = skipWhiteSpace(index)
        if equals3(index, ord('i'), ord('3'), ord('2')):
            local_count += 1
        elif equals3(index, ord('f'), ord('3'), ord('2')):
            local_count += 1
        elif equals3(index, ord('i'), ord('6'), ord('4')):
            local_count += 1
        elif equals3(index, ord('f'), ord('6'), ord('4')):
            local_count += 1
        else:
            break
        
        index = skipWhiteSpace(index + 3)

        name_start = index
        while not isWhiteSpace(index):
            index += 1
        name_length = index - name_start

        if name_length == 0:
            error(index, 0x12)

        add_variable_properties_from_defines(name_length)
        add_variable_properties_name_from_defines(index, name_start)
        add_variable_value_from_defines(LOCAL_VARIABLE_COUNT)
        LOCAL_VARIABLE_COUNT += 1

    if local_count == 0:
        error(index, 0x12)

    # One (count=1, type) group per local is valid Wasm and preserves the
    # source order used for symbol indices, including interleaved types.
    writeByte(local_count)
    read_index = locals_start
    while local_count > 0:
        # The first pass already updated CURRENT_LINE; do not count it again.
        while isWhiteSpace(read_index):
            read_index += 1
        local_type = 0x7F
        if memory[read_index] == ord('f'):
            local_type -= 2
        if memory[read_index + 1] == ord('6'):
            local_type -= 1
        writeByte(1)
        writeSectionChar(local_type)
        read_index += 3
        while isWhiteSpace(read_index):
            read_index += 1
        while not isWhiteSpace(read_index):
            read_index += 1
        local_count -= 1

    return index

def add_variable_properties_from_defines(variable_name_length: int) -> None:
    global symbol_names_stack_index, symbol_names
    check_symbol_capacity(variable_name_length)
    symbol_names[symbol_names_stack_index] = LAST_SYMBOL_ID
    symbol_names_stack_index += 1

    symbol_names[symbol_names_stack_index] = SYMBOL_VARIABLE
    symbol_names_stack_index += 1

    symbol_names[symbol_names_stack_index] = variable_name_length
    symbol_names_stack_index += 1

def add_variable_properties_name_from_defines(index: int, variable_name_start: int) -> None:
    global symbol_names_stack_index, symbol_names
    while variable_name_start < index:
        symbol_names[symbol_names_stack_index] = memory[variable_name_start]
        symbol_names_stack_index += 1
        variable_name_start += 1

def add_variable_value_from_defines(value: int) -> None:
    global LAST_SYMBOL_ID, symbol_values, symbol_values_stack_index
    symbol_values[symbol_values_stack_index] = LAST_SYMBOL_ID
    symbol_values_stack_index += 1

    symbol_values[symbol_values_stack_index] = value
    symbol_values_stack_index += 1

    LAST_SYMBOL_ID += 1

def parseCmd(index: int) -> int:
    global LABEL_SCOPE
    i32_arithmatic = 0x6A
    i32_comparison = 0x45 + 1 # dont include eqz because f32 and f64 dont have it
    i64_arithmatic = 0x7C
    i64_comparison = 0x50 + 1 # same ^
    f32_arithmatic = 0x92
    f32_comparison = 0x5B
    f64_arithmatic = 0xA0
    f64_comparison = 0x61
    type_arithmatic = 0
    type_comparison = 0
    type = 10
    if memory[index] == ord('i') and memory[index + 1] == ord('3') and memory[index + 2] == ord('2') and memory[index + 3] == ord('.'):
        type = 0x00
        type_arithmatic = i32_arithmatic
        type_comparison = i32_comparison
    if memory[index] == ord('i') and memory[index + 1] == ord('6') and memory[index + 2] == ord('4') and memory[index + 3] == ord('.'):
        type = 0x01
        type_arithmatic = i64_arithmatic
        type_comparison = i64_comparison
    if memory[index] == ord('f') and memory[index + 1] == ord('3') and memory[index + 2] == ord('2') and memory[index + 3] == ord('.'):
        type = 0x02
        type_arithmatic = f32_arithmatic
        type_comparison = f32_comparison
    if memory[index] == ord('f') and memory[index + 1] == ord('6') and memory[index + 2] == ord('4') and memory[index + 3] == ord('.'):
        type = 0x03
        type_arithmatic = f64_arithmatic
        type_comparison = f64_comparison

    # control flow
    if equals11(index, *map(ord, 'unreachable')):
        writeSectionChar(0x00)
        return index + 11
    if equals5(index, ord('b'), ord('l'), ord('o'), ord('c'), ord('k')):
        writeSectionChar(0x02)
        LABEL_SCOPE += 1
        return index + 5
    if equals4(index, ord('l'), ord('o'), ord('o'), ord('p')):
        writeSectionChar(0x03)
        LABEL_SCOPE += 1
        return index + 4
    if equals2(index, ord('i'), ord('f')):
        writeSectionChar(0x04)
        LABEL_SCOPE += 1
        return index + 2
    if equals4(index, ord('e'), ord('l'), ord('s'), ord('e')):
        writeSectionChar(0x05)
        return index + 4
    if equals3(index, ord('e'), ord('n'), ord('d')):
        writeSectionChar(0x0B)
        if LABEL_SCOPE > 0:
            LABEL_SCOPE -= 1
        return index + 3
    if equals2(index, ord('b'), ord('r')):
        writeSectionChar(0x0C)
        return index + 2
    if equals5(index, ord('b'), ord('r'), ord('_'), ord('i'), ord('f')):
        writeSectionChar(0x0D)
        return index + 5
    if equals6(index, ord('r'), ord('e'), ord('t'), ord('u'), ord('r'), ord('n')):
        writeSectionChar(0x0F)
        return index + 6
    # functions
    if equals4(index, ord('c'), ord('a'), ord('l'), ord('l')):
        writeSectionChar(0x10)
        return index + 4
    if equals13(index, ord('c'), ord('a'), ord('l'), ord('l'), ord('_'), ord('i'), ord('n'), ord('d'), ord('i'), ord('r'), ord('e'), ord('c'), ord('t')):
        writeSectionChar(0x11)
        return index + 13
    # stack
    if equals4(index, ord('d'), ord('r'), ord('o'), ord('p')):
        writeSectionChar(0x1A)
        return index + 4
    # locals
    if equals9(index, ord('l'), ord('o'), ord('c'), ord('a'), ord('l'), ord('.'), ord('g'), ord('e'), ord('t')):
        writeSectionChar(0x20)
        return index + 9
    if equals9(index, ord('l'), ord('o'), ord('c'), ord('a'), ord('l'), ord('.'), ord('s'), ord('e'), ord('t')):
        writeSectionChar(0x21)
        return index + 9
    if equals9(index, ord('l'), ord('o'), ord('c'), ord('a'), ord('l'), ord('.'), ord('t'), ord('e'), ord('e')):
        writeSectionChar(0x22)
        return index + 9
    # global
    if equals10(index, ord('g'), ord('l'), ord('o'), ord('b'), ord('a'), ord('l'), ord('.'), ord('g'), ord('e'), ord('t')):
        writeSectionChar(0x23)
        return index + 10
    if equals10(index, ord('g'), ord('l'), ord('o'), ord('b'), ord('a'), ord('l'), ord('.'), ord('s'), ord('e'), ord('t')):
        writeSectionChar(0x24)
        return index + 10
    # The following uleb operand supplies the memory index.
    if equals11(index, *map(ord, 'memory.size')):
        writeSectionChar(0x3F)
        return index + 11
    # type specific instructions
    if type != 10: 
        index += 4
        # constants
        if equals5(index, ord('c'), ord('o'), ord('n'), ord('s'), ord('t')):
            writeSectionChar(0x41 + type)
            if type == 0 or type == 1:
                operand_index = skipWhiteSpace(index + 5)
                while isComment(operand_index):
                    operand_index = skipWhiteSpace(skipComment(operand_index))
                if memory[operand_index] == ord('$'):
                    return getVariable(operand_index + 1, 32 if type == 0 else 64)
                return operand_index
            return index + 5
        #arithmetic
        if type == 2 or type == 3:
            if equals3(index, ord('d'), ord('i'), ord('v')):
                writeSectionChar(type_arithmatic + 3)
                return index + 3
            if equals3(index, ord('n'), ord('e'), ord('g')):
                writeSectionChar(type_arithmatic - 6)
                return index + 3
        if equals3(index, ord('a'), ord('d'), ord('d')):
            writeSectionChar(type_arithmatic + 0)
            return index + 3
        if equals3(index, ord('s'), ord('u'), ord('b')):
            writeSectionChar(type_arithmatic + 1)
            return index + 3
        if equals3(index, ord('m'), ord('u'), ord('l')):
            writeSectionChar(type_arithmatic + 2)
            return index + 3
        if equals5(index, ord('d'), ord('i'), ord('v'), ord('_'), ord('s')):
            writeSectionChar(type_arithmatic + 3)
            return index + 5
        if equals5(index, ord('d'), ord('i'), ord('v'), ord('_'), ord('u')):
            writeSectionChar(type_arithmatic + 4)
            return index + 5
        if equals5(index, ord('r'), ord('e'), ord('m'), ord('_'), ord('s')):
            writeSectionChar(type_arithmatic + 5)
            return index + 5
        if equals5(index, ord('r'), ord('e'), ord('m'), ord('_'), ord('u')):
            writeSectionChar(type_arithmatic + 6)
            return index + 5
        if equals3(index, ord('a'), ord('n'), ord('d')):
            writeSectionChar(type_arithmatic + 7)
            return index + 3
        if equals2(index, ord('o'), ord('r')):
            writeSectionChar(type_arithmatic + 8)
            return index + 2
        if equals3(index, ord('x'), ord('o'), ord('r')):
            writeSectionChar(type_arithmatic + 9)
            return index + 3
        if equals3(index, ord('s'), ord('h'), ord('l')):
            writeSectionChar(type_arithmatic + 10)
            return index + 3
        if equals5(index, ord('s'), ord('h'), ord('r'), ord('_'), ord('s')):
            writeSectionChar(type_arithmatic + 11)
            return index + 5
        if equals5(index, ord('s'), ord('h'), ord('r'), ord('_'), ord('u')):
            writeSectionChar(type_arithmatic + 12)
            return index + 5
        if equals4(index, ord('r'), ord('o'), ord('t'), ord('l')):
            writeSectionChar(type_arithmatic + 13)
            return index + 4
        if equals4(index, ord('r'), ord('o'), ord('t'), ord('r')):
            writeSectionChar(type_arithmatic + 14)
            return index + 4
        # comparisons
        if (type == 0 or type == 1) and equals3(index, ord('e'), ord('q'), ord('z')):
            writeSectionChar(type_comparison - 1)
            return index + 3
        if equals2(index, ord('e'), ord('q')):
            writeSectionChar(type_comparison + 0)
            return index + 2
        if equals2(index, ord('n'), ord('e')):
            writeSectionChar(type_comparison + 1)
            return index + 2
        if type == 0 or type == 1:
            if equals4(index, ord('l'), ord('t'), ord('_'), ord('s')):
                writeSectionChar(type_comparison + 2)
                return index + 4
            if equals4(index, ord('l'), ord('t'), ord('_'), ord('u')):
                writeSectionChar(type_comparison + 3)
                return index + 4
            if equals4(index, ord('g'), ord('t'), ord('_'), ord('s')):
                writeSectionChar(type_comparison + 4)
                return index + 4
            if equals4(index, ord('g'), ord('t'), ord('_'), ord('u')):
                writeSectionChar(type_comparison + 5)
                return index + 4
            if equals4(index, ord('l'), ord('e'), ord('_'), ord('s')):
                writeSectionChar(type_comparison + 6)
                return index + 4
            if equals4(index, ord('l'), ord('e'), ord('_'), ord('u')):
                writeSectionChar(type_comparison + 7)
                return index + 4
            if equals4(index, ord('g'), ord('e'), ord('_'), ord('s')):
                writeSectionChar(type_comparison + 8)
                return index + 4
            if equals4(index, ord('g'), ord('e'), ord('_'), ord('u')):
                writeSectionChar(type_comparison + 9)
                return index + 4
        if type == 2 or type == 3:
            if equals2(index, ord('l'), ord('t')):
                writeSectionChar(type_comparison + 2)
                return index + 2
            if equals2(index, ord('g'), ord('t')):
                writeSectionChar(type_comparison + 3)
                return index + 2
            if equals2(index, ord('l'), ord('e')):
                writeSectionChar(type_comparison + 4)
                return index + 2
            if equals2(index, ord('g'), ord('e')):
                writeSectionChar(type_comparison + 5)
                return index + 2
        # memory loads
        if equals4(index, ord('l'), ord('o'), ord('a'), ord('d')):
            writeSectionChar(0x28 + type)
            return index + 4
        if type == 0 or type == 1:
            if equals7(index, ord('l'), ord('o'), ord('a'), ord('d'), ord('8'), ord('_'), ord('s')):
                writeSectionChar(0x2C + type*4)
                return index + 7
            if equals7(index, ord('l'), ord('o'), ord('a'), ord('d'), ord('8'), ord('_'), ord('u')):
                writeSectionChar(0x2D + type*4)
                return index + 7
            if equals8(index, ord('l'), ord('o'), ord('a'), ord('d'), ord('1'), ord('6'), ord('_'), ord('s')):
                writeSectionChar(0x2E + type*4)
                return index + 8
            if equals8(index, ord('l'), ord('o'), ord('a'), ord('d'), ord('1'), ord('6'), ord('_'), ord('u')):
                writeSectionChar(0x2F + type*4)
                return index + 8
        if type == 1:
            if equals8(index, ord('l'), ord('o'), ord('a'), ord('d'), ord('3'), ord('2'), ord('_'), ord('s')):
                writeSectionChar(0x34)
                return index + 8
            if equals8(index, ord('l'), ord('o'), ord('a'), ord('d'), ord('3'), ord('2'), ord('_'), ord('u')):
                writeSectionChar(0x35)
                return index + 8
        # memory stores
        if equals5(index, ord('s'), ord('t'), ord('o'), ord('r'), ord('e')):
            writeSectionChar(0x36 + type)
            return index + 5
        if type == 0 or type == 1:
            if equals6(index, ord('s'), ord('t'), ord('o'), ord('r'), ord('e'), ord('8')):
                writeSectionChar(0x3A + type*2)
                return index + 6
            if equals7(index, ord('s'), ord('t'), ord('o'), ord('r'), ord('e'), ord('1'), ord('6')):
                writeSectionChar(0x3B + type*2)
                return index + 7
        if type == 1:
            if equals7(index, ord('s'), ord('t'), ord('o'), ord('r'), ord('e'), ord('3'), ord('2')):
                writeSectionChar(0x3E)
                return index + 7
        # conversions
        if type == 0:
            if equals8(index, ord('w'), ord('r'), ord('a'), ord('p'), ord('_'), ord('i'), ord('6'), ord('4')):
                writeSectionChar(0xA7)
                return index + 8
        if type == 1:
            if equals12(index, ord('e'), ord('x'), ord('t'), ord('e'), ord('n'), ord('d'), ord('_'), ord('i'), ord('3'), ord('2'), ord('_'), ord('s')):
                writeSectionChar(0xAC)
                return index + 12
            if equals12(index, ord('e'), ord('x'), ord('t'), ord('e'), ord('n'), ord('d'), ord('_'), ord('i'), ord('3'), ord('2'), ord('_'), ord('u')):
                writeSectionChar(0xAD)
                return index + 12
        if type == 2:
            if equals10(index, ord('d'), ord('e'), ord('m'), ord('o'), ord('t'), ord('e'), ord('_'), ord('f'), ord('6'), ord('4')):
                writeSectionChar(0xB6)
                return index + 10
        if type == 3:
            if equals11(index, ord('p'), ord('r'), ord('o'), ord('m'), ord('o'), ord('t'), ord('e'), ord('_'), ord('f'), ord('3'), ord('2')):
                writeSectionChar(0xBB)
                return index + 11
        if type == 0 or type == 1:
            if equals11(index, ord('t'), ord('r'), ord('u'), ord('n'), ord('c'), ord('_'), ord('f'), ord('3'), ord('2'), ord('_'), ord('s')):
                writeSectionChar(0xA8 + type * 6)
                return index + 11
            if equals11(index, ord('t'), ord('r'), ord('u'), ord('n'), ord('c'), ord('_'), ord('f'), ord('3'), ord('2'), ord('_'), ord('u')):
                writeSectionChar(0xA9 + type * 6)
                return index + 11
            if equals11(index, ord('t'), ord('r'), ord('u'), ord('n'), ord('c'), ord('_'), ord('f'), ord('6'), ord('4'), ord('_'), ord('s')):
                writeSectionChar(0xAA + type * 6)
                return index + 11
            if equals11(index, ord('t'), ord('r'), ord('u'), ord('n'), ord('c'), ord('_'), ord('f'), ord('6'), ord('4'), ord('_'), ord('u')):
                writeSectionChar(0xAB + type * 6)
                return index + 11
        if type == 2 or type == 3:
            if equals13(index, ord('c'), ord('o'), ord('n'), ord('v'), ord('e'), ord('r'), ord('t'), ord('_'), ord('i'), ord('3'), ord('2'), ord('_'), ord('s')):
                writeSectionChar(0xB2 + (type - 2) * 5)
                return index + 13
            if equals13(index, ord('c'), ord('o'), ord('n'), ord('v'), ord('e'), ord('r'), ord('t'), ord('_'), ord('i'), ord('3'), ord('2'), ord('_'), ord('u')):
                writeSectionChar(0xB3 + (type - 2) * 5)
                return index + 13
            if equals13(index, ord('c'), ord('o'), ord('n'), ord('v'), ord('e'), ord('r'), ord('t'), ord('_'), ord('i'), ord('6'), ord('4'), ord('_'), ord('s')):
                writeSectionChar(0xB4 + (type - 2) * 5)
                return index + 13
            if equals13(index, ord('c'), ord('o'), ord('n'), ord('v'), ord('e'), ord('r'), ord('t'), ord('_'), ord('i'), ord('6'), ord('4'), ord('_'), ord('u')):
                writeSectionChar(0xB5 + (type - 2) * 5)
                return index + 13
            
    return index 

def parseWord(index: int) -> int:
    global SECTION_LAST_BYTES_OUT
    global SECTION_BYTES_OUT
    global FUNCTION_LAST_BYTES_OUT
    global FUNCTION_BYTES_OUT
    global CURRENT_SECTION
    global WRITING_TO_FUNCTION
    global LABEL_SCOPE
    global LABEL_FIRST_SYMBOL_ID
    global COUNT
    global symbol_names_stack_index
    global symbol_values_stack_index
    global LAST_SYMBOL_ID
    if equals3(index, ord('i'), ord('3'), ord('2')):
        writeSectionChar(0x7F)
        return index + 3
    if equals3(index, ord('i'), ord('6'), ord('4')):
        writeSectionChar(0x7E)
        return index + 3
    if equals3(index, ord('f'), ord('3'), ord('2')):
        writeSectionChar(0x7D)
        return index + 3
    if equals3(index, ord('f'), ord('6'), ord('4')):
        writeSectionChar(0x7C)
        return index + 3
    if equals3(index, ord('h'), ord('e'), ord('x')):
        return writeFromHex(index + 3)
    if equals3(index, ord('b'), ord('i'), ord('n')):
        return writeFromBin(index + 3)
    if equals3(index, ord('s'), ord('t'), ord('r')):
        return writeFromString(index + 3)
    if equals4(index, ord('u'), ord('l'), ord('e'), ord('b')):
        return writeFromUleb(index + 4)
    if equals4(index, ord('s'), ord('l'), ord('e'), ord('b')):
        return writeFromSleb(index + 4)
    if equals5(index, ord('a'), ord('s'), ord('c'), ord('i'), ord('i')):
        return writeFromAscii(index + 5)
    if equals7(index, ord('f'), ord('l'), ord('o'), ord('a'), ord('t'), ord('3'), ord('2')):
        return writeFromFloat32(index + 7)
    if equals7(index, ord('f'), ord('l'), ord('o'), ord('a'), ord('t'), ord('6'), ord('4')):
        return writeFromFloat64(index + 7)
    if equals7(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N')):
        SECTION_LAST_BYTES_OUT = SECTION_BYTES_OUT
        COUNT = 0
        return index + 7
    if equals11(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('E'), ord('N'), ord('D')):
        writeSection(WRITING_TO_FUNCTION, CURRENT_SECTION, SECTION_BYTES_OUT - SECTION_LAST_BYTES_OUT, SECTION_LAST_BYTES_OUT)
        CURRENT_SECTION = 0
        return index + 11
    if equals14(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('H'), ord('E'), ord('A'), ord('D'), ord('E'), ord('R')):
        write_char(0x00)
        write_char(0x61)
        write_char(0x73)
        write_char(0x6D)
        write_char(0x01)
        write_char(0x00)
        write_char(0x00)
        write_char(0x00)
        return index + 14
    if equals12(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('T'), ord('Y'), ord('P'), ord('E')):
        CURRENT_SECTION = 0x01
        return index + 12
    if equals14(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('I'), ord('M'), ord('P'), ord('O'), ord('R'), ord('T')):
        CURRENT_SECTION = 0x02
        return index + 14
    if equals16(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('F'), ord('U'), ord('N'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N')):
        CURRENT_SECTION = 0x03
        return index + 16
    if equals14(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('M'), ord('E'), ord('M'), ord('O'), ord('R'), ord('Y')):
        CURRENT_SECTION = 0x05
        return index + 14
    if equals14(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('E'), ord('X'), ord('P'), ord('O'), ord('R'), ord('T')):
        CURRENT_SECTION = 0x07
        return index + 14
    if equals12(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('C'), ord('O'), ord('D'), ord('E')):
        CURRENT_SECTION = 0x0A
        return index + 12
    if equals12(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('D'), ord('A'), ord('T'), ord('A')):
        CURRENT_SECTION = 0x0B
        return index + 12
    if equals14(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('C'), ord('U'), ord('S'), ord('T'), ord('O'), ord('M')):
        CURRENT_SECTION = 0x00
        return index + 14
    if equals14(index, ord('S'), ord('E'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('G'), ord('L'), ord('O'), ord('B'), ord('A'), ord('L')):
        CURRENT_SECTION = 0x06
        return index + 14
    if equals8(index, ord('F'), ord('U'), ord('N'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N')):
        writeSectionChar(0x60)
        return index + 8
    if equals13(index, ord('F'), ord('U'), ord('N'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('K'), ord('I'), ord('N'), ord('D')):
        writeSectionChar(0x00)
        return index + 13
    if equals11(index, ord('M'), ord('E'), ord('M'), ord('O'), ord('R'), ord('Y'), ord('_'), ord('K'), ord('I'), ord('N'), ord('D')):
        writeSectionChar(0x02)
        return index + 11
    if equals14(index, ord('F'), ord('U'), ord('N'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('S'), ord('T'), ord('A'), ord('R'), ord('T')):
        FUNCTION_LAST_BYTES_OUT = FUNCTION_BYTES_OUT
        WRITING_TO_FUNCTION = 1
        LABEL_SCOPE = 0
        LABEL_FIRST_SYMBOL_ID = LAST_SYMBOL_ID
        return index + 14
    if equals12(index, ord('F'), ord('U'), ord('N'), ord('C'), ord('T'), ord('I'), ord('O'), ord('N'), ord('_'), ord('E'), ord('N'), ord('D')):
        WRITING_TO_FUNCTION = 0
        writeSection(1, 0, FUNCTION_BYTES_OUT - FUNCTION_LAST_BYTES_OUT, FUNCTION_LAST_BYTES_OUT)
        LABEL_SCOPE = 0
        return index + 12
    if equals9(index, ord('N'), ord('O'), ord('_'), ord('R'), ord('E'), ord('T'), ord('U'), ord('R'), ord('N')):
        writeSectionChar(0x40)
        return index + 9
    if equals5(index, ord('C'), ord('O'), ord('U'), ord('N'), ord('T')):
        COUNT += 1
        return index + 5
    if equals7(index, ord('M'), ord('U'), ord('T'), ord('A'), ord('B'), ord('L'), ord('E')):
        writeSectionChar(1)
        return index + 7
    if equals9(index, ord('I'), ord('M'), ord('M'), ord('U'), ord('T'), ord('A'), ord('B'), ord('L'), ord('E')):
        writeSectionChar(0)
        return index + 9
    if equals11(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('t'), ord('y'), ord('p'), ord('e')):
        return handle_defines_type(index)
    if equals13(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('i'), ord('m'), ord('p'), ord('o'), ord('r'), ord('t')):
        return handle_defines_import(index)
    if equals15(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('f'), ord('u'), ord('n'), ord('c'), ord('t'), ord('i'), ord('o'), ord('n')):
        return handle_defines_function(index)    
    if equals13(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('e'), ord('x'), ord('p'), ord('o'), ord('r'), ord('t')):
        return handle_defines_export(index)
    if equals13(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('m'), ord('e'), ord('m'), ord('o'), ord('r'), ord('y')):
        return handle_defines_memory(index)
    if equals11(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('d'), ord('a'), ord('t'), ord('a')):
        return handle_defines_data(index)
    if equals13(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('g'), ord('l'), ord('o'), ord('b'), ord('a'), ord('l')):
        return handle_defines_global(index)
    if equals14(index, *map(ord, 'define_strings')):
        return handle_defines_strings(index)
    if equals14(index, *map(ord, 'define_globals')):
        return handle_defines_globals(index)
    if equals11(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('c'), ord('o'), ord('d'), ord('e')):
        return handle_defines_code(index)
    if equals13(index, ord('d'), ord('e'), ord('f'), ord('i'), ord('n'), ord('e'), ord('_'), ord('l'), ord('o'), ord('c'), ord('a'), ord('l'), ord('s')):
        return handle_defines_locals(index)
    if equals8(index, ord('c'), ord('o'), ord('d'), ord('e'), ord('_'), ord('e'), ord('n'), ord('d')):
        # end opcode
        writeSectionChar(0x0B) 
        # reset symbol stack
        symbol_names_stack_index = FUNCTION_SYMBOL_NAMES_START
        symbol_values_stack_index = FUNCTION_SYMBOL_VALUES_START
        LAST_SYMBOL_ID = FUNCTION_SYMBOL_ID_START
        # end function section
        WRITING_TO_FUNCTION = 0
        writeSection(1, 0, FUNCTION_BYTES_OUT - FUNCTION_LAST_BYTES_OUT, FUNCTION_LAST_BYTES_OUT)
        LABEL_SCOPE = 0
        return index + 8
    if isComment(index):
        return skipComment(index)
    if memory[index] == ord('#'):
        return setVariable(index + 1)
    if memory[index] == ord('$'):
        return getVariable(index + 1)
    if memory[index] == ord('@'):
        return setLabel(index + 1)
    if memory[index] == ord('^'):
        return getLabel(index + 1)
    if memory[index] == 0:
        return -67
    
    parse_index = parseCmd(index)
    
    if parse_index != index:
        return parse_index

    error(index, 0x04)

def main():
    index = 0
    while True:
        index = skipWhiteSpace(index)
        index = parseWord(index)

        if index >= len(memory) or index == -67:
            break

def _start():
    handle_cli_input()
    main()
    handle_cli_output()

_start()
