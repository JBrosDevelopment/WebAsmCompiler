import sys
from math import copysign  # f64.copysign
from pathlib import Path

# -----------------------------------------------------------------------------
# imports
# -----------------------------------------------------------------------------

# Capacities, 4 MiB
INPUT_LIMIT = 4 * 1024 * 1024 # global
OUTPUT_LIMIT = 4 * 1024 * 1024 # global

input_name = "" # global
output_path = "" # global

source_buffer = [] # global memory

output_buffer_length = 1024 * 1024 * 8
output_buffer = [0] * output_buffer_length # global output buffer
output_buffer_ptr = 0

stack_length = 0 # global
output_buffer_ptr = 0 # global

# lexer { type_id: byte, length: byte, start: int }, taking up (1 + 1 + 4) = 6 bytes
lexer_stack_pointer = 0
lexer_stack_length = 1024 * 1024
lexer_buffer = [0] * lexer_stack_length 

# Parser
token_count = 0
parser_stack_length = 1024 * 1024 
parser_buffer = [0] * parser_stack_length 

# Resolver
symbol_buffer_length = 1024 * 1024
symbol_buffer = [0] * symbol_buffer_length
binding_buffer_length = parser_stack_length // 4
binding_buffer = [0] * binding_buffer_length
scope_buffer_length = 256 * 1024
scope_buffer = [0] * scope_buffer_length

# Codegen
codegen_static_memory_ptr = 0
codegen_has_arrays = False
codegen_has_stack = False
codegen_frame_size = 0
codegen_largest_frame = 0
codegen_stack_size = 0

# Decimal scratch space. Each region holds the digits of one binary64 value.
LOWER_DIGITS = 0
VALUE_DIGITS = 1024
UPPER_DIGITS = 2048
scratch = [0] * 3072

codegen_type_buffer_ptr = 0
codegen_type_buffer_length = 1024 * 256 * 2
codegen_type_buffer = [0] * codegen_type_buffer_length

codegen_import_buffer_ptr = 0
codegen_import_buffer_length = 1024 * 256 * 2
codegen_import_buffer = [0] * codegen_import_buffer_length

codegen_function_buffer_ptr = 0
codegen_function_buffer_length = 1024 * 256 * 2
codegen_function_buffer = [0] * codegen_function_buffer_length

codegen_memory_buffer_ptr = 0
codegen_memory_buffer_length = 1024 * 256
codegen_memory_buffer = [0] * codegen_memory_buffer_length

codegen_global_buffer_ptr = 0
codegen_global_buffer_length = 1024 * 256
codegen_global_buffer = [0] * codegen_global_buffer_length

codegen_export_buffer_ptr = 0
codegen_export_buffer_length = 1024 * 256 * 2
codegen_export_buffer = [0] * codegen_export_buffer_length

codegen_code_buffer_ptr = 0
codegen_code_buffer_length = 1024 * 1024 * 2
codegen_code_buffer = [0] * codegen_code_buffer_length

codegen_data_buffer_ptr = 0
codegen_data_buffer_length = 1024 * 1024
codegen_data_buffer = [0] * codegen_data_buffer_length

codegen_locals_buffer_ptr = 0
codegen_locals_buffer_length = 1024 * 1024
codegen_locals_buffer = [0] * codegen_locals_buffer_length

codegen_custom_buffer_ptr = 0
codegen_custom_buffer_length = 1024 * 2
codegen_custom_buffer = [0] * codegen_custom_buffer_length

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
s_compiler_colon = "Compiler: \0"
s_at_line = " at line \0"
s_comma_column = ", column \0"
s_index_out_of_bounds = "Index Out of Bounds.\0"
s_unexpected_token = "Unexpected token: \0"
s_expected_token_found_end_of_file = "Expected token, found end of file.\0"
s_parser_error_unexpected_token = "Parser error, unexepcted token.\0"
s_parser_error_invalid_type = "Parser error, invalid type.\0"
s_token_colon = "Token: \0"
s_print_token_s1 = "Token \0"
s_print_token_s2 = " { type: \0"
s_print_token_s3 = ", length: \0"
s_print_token_s4 = ", start: \0"
s_print_token_s5 = ", value: \"\0"
s_print_token_s6 = "\" }\0"
s_print_node_s1 = "NULL\0"
s_print_node_s2 = "Node \0"
s_print_node_s3 = " { type: \0"
s_print_node_s4 = ", flags: \0"
s_print_node_s5 = ", a: \0"
s_print_node_s6 = ", b: \0"
s_print_node_s7 = ", c: \0"
s_print_node_s8 = " }\0"
s_undefined_symbol = "Symbolizer error, undefined symbol.\0"
s_print_symbol_s1 = "Symbol \0"
s_print_symbol_s2 = " {\0"
s_print_symbol_s3 = "    kind: \0"
s_print_symbol_s4 = "    flags: \0"
s_print_symbol_s5 = "    name: \0"
s_print_symbol_s6 = "    type: \0"
s_print_symbol_s7 = "    declaration: \0"
s_print_symbol_s8 = "    scope: \0"
s_print_symbol_s9 = "    index: INVALID\0"
s_print_symbol_s10 = "    index: \0"
s_print_symbol_s11 = "}\0"
s_print_symbol_table_s1 = "Symbol Table:\0"
s_print_symbol_table_s2 = "Symbol count:\0"
s_unsupported_type = "Codegen error, Unsupported type.\0"
s_Invalid_codegen_output_section = "Invalid codegen output section.\0"
s_codegen_buffers_out_of_memory = "Codegen Error, buffer out of memory.\0"
s_invalid_memory_size = "Codegen Error, Invalid memory size.\0"
s_invalid_symbol_access = "Codegen Error, Invalid symbol access.\0"
s_missing_function_body = "Codegen Error, Missing Function Body.\0"
s_invalid_constant_expression = "Codegen Error, Invalid Constant Expression.\0"
s_division_by_zero = "Codegen Error, Division by zero.\0"
s_invalid_floating_point_constant_evaluation = "Codegen Error, Invalid Floating Point Constant Expression.\0"
s_unexpected_return_value = "Codegen Error, Unexpected return value.\0"
s_missing_return_value = "Codegen Error, Missing return value.\0"
s_invalid_condition_type = "Codegen Error, Invalid condition type.\0"
s_invalid_expression = "Codegen Error, Invalid Expression.\0"
s_invalid_literal = "Codegen Error, Invalid Literal.\0"
s_integer_range = "Codegen Error, Integer literal outside signed 64-bit range.\0"
s_invalid_operator = "Codegen Error, Invalid Operator.\0"
s_invalid_assignment = "Codegen Error, Invalid Assignment.\0"
s_assignment_to_constant = "Codegen Error, Assignment to Constant.\0"
s_invalid_function_call = "Codegen Error, Invalid Function Call.\0"
s_invalid_argument_count = "Codegen Error, Invalid Argument Count.\0"
s_invalid_escape_sequence = "Codegen Error, Invalid Escape Sequence.\0"
s_invalid_index_type = "Codegen Error, Invalid Index Type.\0"
s_invalid_array_size = "Codegen Error, Invalid array size.\0"
s_invalid_address = "Codegen Error, Invalid address expression.\0"
s_symbol_not_addressable = "Codegen Error, Symbol not addressable.\0"
s_break_outside_loop = "Codegen Error, Break Outside Loop.\0"
s_continue_outside_loop = "Codegen Error, Continue Outside Loop.\0"

# 0.2 covers declaration checks, expression types, fixed array layout and globals.
# 0.3 adds byte storage, strings, pointers, dynamic arrays and startup code.
s_repeated_modifier = "Repeated declaration modifier.\0"
s_invalid_modifier = "Invalid declaration modifiers.\0"
s_duplicate = "Duplicate declaration in this scope.\0"
s_void_object = "Variables and parameters cannot have type void.\0"
s_prototype = "Conflicting function declaration.\0"
s_global_array = "Cannot import or export an array as a scalar global.\0"
s_import_initializer = "Imported globals cannot have an initializer.\0"
s_self_initializer = "Variable reads itself in its initializer.\0"
s_constant_cycle = "Circular constant initializer.\0"
s_control_body = "A declaration in an if or while body requires braces.\0"
s_return_path = "Non-void function can reach the end without returning.\0"
s_shift_type = "Shift operands must be integers.\0"
s_const_range = "Constant conversion outside the target integer range.\0"
s_array_initializer = "Not implemented yet: array initialization\0"
s_dynamic_array = "Not implemented yet: variable-length arrays\0"
s_array_value = "Not implemented yet: array values and partial indexing\0"
s_string_index = "Not implemented yet: string indexing\0"
s_address_of = "Not implemented yet: address-of\0"
s_dereference = "Not implemented yet: pointer dereference\0"
s_pointer_type = "Not implemented yet: pointer declarators\0"
s_char_array = "Not implemented yet: char array initialization from a string\0"
s_char_pointer = "Not implemented yet: char pointer initialization from a string\0"
s_global_string = "Not implemented yet: global string initializers\0"
s_runtime_initializer = "Not implemented yet: runtime global initializers\0"
s_EOF = "EOF"
s_break = "break"
s_continue = "continue"
s_hex_ = "hex "
s_void = "void"
s_i32 = "i32"
s_i64 = "i64"
s_f32 = "f32"
s_f64 = "f64"
s_uleb_ = "uleb "
s_NO_RETURN = "NO_RETURN"
s__dot_const_sleb_ = ".const sleb "
s__dot_const_ = ".const "
s_float32_ = "float32 "
s_float64_ = "float64 "
s_local_dot_get_ds_ = "local.get $"
s_local_dot_set_ds_ = "local.set $"
s_local_dot_tee_ds_ = "local.tee $"
s_global_dot_get_ds_gl_ = "global.get $gl_"
s_global_dot_set_ds_gl_ = "global.set $gl_"
s_global_get = "global.get"
s_global_set = "global.set"
s_import_global = "COUNT uleb 3 str env "
s_export_global = "COUNT "
s_str_operand = " str "
s_global_kind = " hex 03 "
s_extend_i32_u = "extend_i32_u"
s_call_ = "call "
s_return = "return"
s_drop = "drop"
s__dot_load_uleb_ = ".load uleb "
s__uleb_ = " uleb "
s__dot_store_uleb_ = ".store uleb "
s__s = "_s"
s_block = "block"
s_loop = "loop"
s_if = "if"
s_else = "else"
s_br_ = "br "
s_br_if_ = "br_if "
s_end = "end"
s_SECTION_HEADER = "SECTION_HEADER"
s_SECTION_ = "SECTION "
s_SECTION_TYPE = "SECTION_TYPE"
s_SECTION_IMPORT = "SECTION_IMPORT"
s_SECTION_FUNCTION = "SECTION_FUNCTION"
s_SECTION_MEMORY = "SECTION_MEMORY"
s_SECTION_GLOBAL = "SECTION_GLOBAL"
s_SECTION_EXPORT = "SECTION_EXPORT"
s_SECTION_CODE = "SECTION_CODE"
s_SECTION_DATA = "SECTION_DATA"
s_SECTION_CUSTOM = "SECTION_CUSTOM"
s_SECTION_END = "SECTION_END"
s_define_type_FUNCTION_ = "define_type FUNCTION "
s_void_space = "void "
s_right_arrow_ = "-> "
s_ds_t_ = "$t_"
s_void_prefix = "void_"
s__ = "_"
s_define_import_env_ = "define_import env "
s__FUNCTION_KIND_ = " FUNCTION_KIND "
s_define_function_ = "define_function "
s_define_global_ = "define_global "
s_IMMUTABLE_ = "IMMUTABLE "
s_MUTABLE_ = "MUTABLE "
s_ds_f_ = "$f_"
s_env_ = "env_"
s_define_export_ = "define_export "
s_define_memory_ = "define_memory "
s_0_ = "0 "
s_1_ = "1 "
s_memory = "memory"
s_working = "working"
s_mem = "mem"
s_define_code = "define_code"
s__none = " none"
s_code_end = "code_end"
s_define_locals = "define_locals"
s__i32_0_address_i32_0_value_i32_i64_0_value_i64_f32_0_value_f32_f64_0_value_f64 = " i32 0_address i32 0_value_i32 i64 0_value_i64 f32 0_value_f32 f64 0_value_f64"
s__i32_0_frame = " i32 0_frame"
s_define_global_MUTABLE_0_stack_i32_ = "define_global MUTABLE 0_stack i32 "
s_global_dot_get_ds_gl_0_stack = "global.get $gl_0_stack"
s_local_dot_set_ds_0_frame = "local.set $0_frame"
s_unreachable = "unreachable"
s_memory_dot_size_uleb_0 = "memory.size uleb 0"
s_global_dot_set_ds_gl_0_stack = "global.set $gl_0_stack"
s_local_dot_tee_ds_0_address = "local.tee $0_address"
s_local_dot_get_ds_0_address = "local.get $0_address"
s_local_dot_tee = "local.tee"
s_local_dot_get = "local.get"
s__ds_0_value_ = " $0_value_"
s_local_dot_get_ds_0_frame = "local.get $0_frame"
s_define_data_active_ = "define_data active "
s__DATA_ = " DATA "
s_wrap_i64 = "wrap_i64"
s_trunc_f32_s = "trunc_f32_s"
s_trunc_f64_s = "trunc_f64_s"
s_extend_i32_s = "extend_i32_s"
s_convert_i32_s = "convert_i32_s"
s_convert_i64_s = "convert_i64_s"
s_demote_f64 = "demote_f64"
s_promote_f32 = "promote_f32"
s_ge_u = "ge_u"
s_add = "add"
s_shr_u = "shr_u"
s_eqz = "eqz"
s_ne = "ne"
s_sub = "sub"
s_mul = "mul"
s_div_s = "div_s"
s_div = "div"
s_rem_s = "rem_s"
s_eq = "eq"
s_lt_s = "lt_s"
s_lt = "lt"
s_gt_s = "gt_s"
s_gt = "gt"
s_le_s = "le_s"
s_le = "le"
s_ge_s = "ge_s"
s_ge = "ge"
s_and = "and"
s_or = "or"
s_xor = "xor"
s_shl = "shl"
s_shr_s = "shr_s"
s_neg = "neg"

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
    print_string(s_compiler_colon)
    print_string(message)
    print_char(ord('\n'))
    exit_program(1)

def handle_cli_input():
    global output_path, input_name, source_buffer, stack_length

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
    source_buffer = [0] * source_length

    # Copy only the normalized source bytes.
    index = 0
    while index < source_length:
        source_buffer[index] = source[index]
        index += 1
    stack_length = source_length

def handle_cli_output():
    if not output_path.parent.is_dir():
        runtime_error(s_output_directory)
    if output_path.exists() and not output_path.is_file():
        runtime_error(s_output_file)
    with output_path.open("wb") as output_file:
        fd_write(output_file, output_buffer, output_buffer_ptr, 0)

def equals2(index: int, length: int, c1: int, c2: int) -> int:
    if length != 2 or index < 0 or index + 2 > stack_length: return 0
    return 1 if source_buffer[index] == c1 and source_buffer[index + 1] == c2 else 0

def equals3(index: int, length: int, c1: int, c2: int, c3: int) -> int:
    if length != 3 or index < 0 or index + 3 > stack_length: return 0
    return 1 if source_buffer[index] == c1 and source_buffer[index + 1] == c2 and source_buffer[index + 2] == c3 else 0

def equals4(index: int, length: int, c1: int, c2: int, c3: int, c4: int) -> int:
    if length != 4 or index < 0 or index + 4 > stack_length: return 0
    return 1 if source_buffer[index] == c1 and source_buffer[index + 1] == c2 and source_buffer[index + 2] == c3 and source_buffer[index + 3] == c4 else 0

def equals5(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int) -> int:
    if length != 5 or index < 0 or index + 5 > stack_length: return 0
    return 1 if source_buffer[index] == c1 and source_buffer[index + 1] == c2 and source_buffer[index + 2] == c3 and source_buffer[index + 3] == c4 and source_buffer[index + 4] == c5 else 0

def equals6(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int) -> int:
    if length != 6 or index < 0 or index + 6 > stack_length: return 0
    return 1 if source_buffer[index] == c1 and source_buffer[index + 1] == c2 and source_buffer[index + 2] == c3 and source_buffer[index + 3] == c4 and source_buffer[index + 4] == c5 and source_buffer[index + 5] == c6 else 0

def equals7(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int) -> int:
    if length != 7 or index < 0 or index + 7 > stack_length: return 0
    return 1 if source_buffer[index] == c1 and source_buffer[index + 1] == c2 and source_buffer[index + 2] == c3 and source_buffer[index + 3] == c4 and source_buffer[index + 4] == c5 and source_buffer[index + 5] == c6 and source_buffer[index + 6] == c7 else 0

def equals8(index: int, length: int, c1: int, c2: int, c3: int, c4: int, c5: int, c6: int, c7: int, c8: int) -> int:
    if length != 8 or index < 0 or index + 8 > stack_length: return 0
    return 1 if source_buffer[index] == c1 and source_buffer[index + 1] == c2 and source_buffer[index + 2] == c3 and source_buffer[index + 3] == c4 and source_buffer[index + 4] == c5 and source_buffer[index + 5] == c6 and source_buffer[index + 6] == c7 and source_buffer[index + 7] == c8 else 0

# -----------------------------------------------------------------------------
# Lexer
# -----------------------------------------------------------------------------

def lexer_error(message: str, index: int) -> None:
    # Compute source coordinates only when an error occurs.
    line = 1
    column = 1
    position = 0
    while position < index and position < stack_length:
        if source_buffer[position] == 10:
            line += 1
            column = 1
        else:
            column += 1
        position += 1
    print_string(s_compiler_colon)
    print_string(message)
    print_string(s_at_line)
    print_i32(line)
    print_string(s_comma_column)
    print_i32(column)
    print_char(10)
    exit_program(1)

def isWhiteSpace(index: int) -> int:
    if index < 0 or index >= stack_length:
        return -1
    char = source_buffer[index]
    return 1 if char == ord(' ') or char == ord('\n') or char == ord('\t') or char == ord('\r') or char == 11 or char == 12 else 0

def skipWhiteSpace(index: int) -> int:
    while isWhiteSpace(index) == 1:
        index += 1
    return index

def isIndexDegit(index: int) -> int:
    if index < 0 or index >= stack_length:
        return 0
    return 1 if source_buffer[index] >= ord('0') and source_buffer[index] <= ord('9') else 0

def isAlphabetic(index: int) -> int:
    if index < 0 or index >= stack_length:
        return 0
    char = source_buffer[index]
    return 1 if (char >= ord('A') and char <= ord('Z')) or (char >= ord('a') and char <= ord('z')) else 0

def isIdentifierStart(index: int) -> int:
    if index < 0 or index >= stack_length:
        return 0
    return 1 if isAlphabetic(index) or source_buffer[index] == ord('_') else 0

def isIdentifierPart(index: int) -> int:
    return 1 if isIdentifierStart(index) or isIndexDegit(index) else 0

def isOperator(index: int) -> bool:
    # The dot is always an operator here. Numeric capture has priority in lex().
    return getOperator(index) != -1

def getEndOfCapture(index: int, capture: int) -> int:
    # Return the index of the closing quote, or -1 for an unterminated literal.
    if index < 0 or index >= stack_length or source_buffer[index] != capture:
        return -1
    index += 1
    while index < stack_length:
        char = source_buffer[index]
        if char == capture:
            return index
        if char == ord('\n') or char == ord('\r'):
            return -1
        if char == ord('\\'):
            index += 1
            if index >= stack_length or source_buffer[index] == ord('\n') or source_buffer[index] == ord('\r'):
                return -1
        index += 1
    return -1

def getEndOfWord(index: int) -> int:
    while isIdentifierPart(index):
        index += 1
    return index

def skipLine(index: int) -> int:
    while index < stack_length and source_buffer[index] != ord('\n'):
        index += 1
    if index < stack_length:
        index += 1
    return index

def isComment(index: int) -> int:
    if index < 0 or index + 1 >= stack_length:
        return 0
    if source_buffer[index] == ord('#'):
        return 1 # used for C not cweb
    if source_buffer[index] != ord('/'):
        return 0
    if source_buffer[index + 1] == ord('/'):
        return 1 # line comment
    if source_buffer[index + 1] == ord('*'):
        return 2 # block comment
    return 0

def skipBlockComment(index: int) -> int:
    start = index
    index += 2
    while index + 1 < stack_length:
        if source_buffer[index] == ord('*') and source_buffer[index + 1] == ord('/'):
            return index + 2
        index += 1
    lexer_error(s_unterminated_comment, start)
    return stack_length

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
res_const: int = 20 # global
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
    global token_count
    # tokens are stored as: { type_id: byte, length: byte, start: int }, taking up (1 + 1 + 4) = 6 bytes
    if type_id <= 0 or type_id > 255 or length <= 0:
        lexer_error(s_invalid_token, start)
    if length > 255:
        lexer_error(s_token_length_limit, start)
    if start < 0 or start + length > stack_length or start > 0xFFFFFFFF:
        runtime_error(s_memory_out_of_bounds)

    if lexer_stack_pointer + 6 > lexer_stack_length:
        lexer_error(s_lexer_stack_limit, start)

    token_count += 1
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
    if equals5(index, length, ord('c'), ord('o'), ord('n'), ord('s'), ord('t')):
        return res_const
    return -1

def is_char_type(index: int, length: int) -> bool:
    # TODO for 0.3: Match the four bytes of "char" with equals4. Until enabled,
    # leave char available as an identifier in the current language.
    return False

def isType(index: int, length: int) -> int:
    if is_char_type(index, length):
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
    if source_buffer[index] == ord('=') and source_buffer[index + 1] == ord('='): return op_eq
    if source_buffer[index] == ord('+') and source_buffer[index + 1] == ord('='): return op_add_assign
    if source_buffer[index] == ord('-') and source_buffer[index + 1] == ord('='): return op_sub_assign
    if source_buffer[index] == ord('*') and source_buffer[index + 1] == ord('='): return op_mul_assign
    if source_buffer[index] == ord('/') and source_buffer[index + 1] == ord('='): return op_div_assign
    if source_buffer[index] == ord('%') and source_buffer[index + 1] == ord('='): return op_mod_assign
    if source_buffer[index] == ord('&') and source_buffer[index + 1] == ord('='): return op_bitwise_and_assign
    if source_buffer[index] == ord('|') and source_buffer[index + 1] == ord('='): return op_bitwise_or_assign
    if source_buffer[index] == ord('^') and source_buffer[index + 1] == ord('='): return op_bitwise_xor_assign
    if source_buffer[index] == ord('<') and source_buffer[index + 1] == ord('='): return op_lte
    if source_buffer[index] == ord('>') and source_buffer[index + 1] == ord('='): return op_gte
    if source_buffer[index] == ord('!') and source_buffer[index + 1] == ord('='): return op_neq
    if source_buffer[index] == ord('>') and source_buffer[index + 1] == ord('>'): return op_shr
    if source_buffer[index] == ord('<') and source_buffer[index + 1] == ord('<'): return op_shl
    if source_buffer[index] == ord('&') and source_buffer[index + 1] == ord('&'): return op_logical_and
    if source_buffer[index] == ord('|') and source_buffer[index + 1] == ord('|'): return op_logical_or
    if source_buffer[index] == ord('+') and source_buffer[index + 1] == ord('+'): return op_increment
    if source_buffer[index] == ord('-') and source_buffer[index + 1] == ord('-'): return op_decrement
    if source_buffer[index] == ord('~') and source_buffer[index + 1] == ord('='): return op_bitwise_not_assign
    return -1

def getOperator(index: int) -> int:
    if index < 0 or index >= stack_length:
        return -1

    double = getDoubleOperator(index)
    if double != -1: 
        return double

    elif source_buffer[index] == ord('-'): return op_sub
    elif source_buffer[index] == ord('='): return op_assign
    elif source_buffer[index] == ord('+'): return op_add
    elif source_buffer[index] == ord('['): return op_left_bracket
    elif source_buffer[index] == ord(']'): return op_right_bracket
    elif source_buffer[index] == ord('{'): return op_left_brace
    elif source_buffer[index] == ord('}'): return op_right_brace
    elif source_buffer[index] == ord('|'): return op_bitwise_or
    elif source_buffer[index] == ord('\\'): return op_back_slash
    elif source_buffer[index] == ord(';'): return op_semicolon
    elif source_buffer[index] == ord(':'): return op_colon
    elif source_buffer[index] == ord('\''): return op_single_quote
    elif source_buffer[index] == ord('"'): return op_double_quote
    elif source_buffer[index] == ord(','): return op_comma
    elif source_buffer[index] == ord('<'): return op_lt
    elif source_buffer[index] == ord('.'): return op_dot
    elif source_buffer[index] == ord('>'): return op_gt
    elif source_buffer[index] == ord('/'): return op_div
    elif source_buffer[index] == ord('?'): return op_question_mark
    elif source_buffer[index] == ord('!'): return op_logical_not
    elif source_buffer[index] == ord('@'): return op_at
    elif source_buffer[index] == ord('#'): return op_hashtag
    elif source_buffer[index] == ord('$'): return op_dollar
    elif source_buffer[index] == ord('%'): return op_mod
    elif source_buffer[index] == ord('^'): return op_bitwise_xor
    elif source_buffer[index] == ord('&'): return op_bitwise_and
    elif source_buffer[index] == ord('*'): return op_mul
    elif source_buffer[index] == ord('('): return op_left_parenthesis
    elif source_buffer[index] == ord(')'): return op_right_parenthesis
    elif source_buffer[index] == ord('`'): return op_backtick
    elif source_buffer[index] == ord('~'): return op_bitwise_not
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
    return 1 if isIndexDegit(index) or (source_buffer[index] == ord('.') and isIndexDegit(index + 1)) else 0

def captureNumber(index: int) -> int:
    start = index
    while isIndexDegit(index):
        index += 1
    if index < stack_length and source_buffer[index] == ord('.'):
        index += 1
        while isIndexDegit(index):
            index += 1

    if index < stack_length and (isIdentifierStart(index) or source_buffer[index] == ord('.')):
        lexer_error(s_invalid_number, start)
    return index

def isNumber(index: int, length: int) -> int:
    if index < 0 or length <= 0 or index + length > stack_length:
        return -1
    found_decimal = 0
    found_digit = 0
    end = index + length
    while index < end:
        if source_buffer[index] == ord('.'):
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
    char = source_buffer[index]
    return 1 if isIndexDegit(index) or (char >= ord('A') and char <= ord('F')) or (char >= 97 and char <= 102) else 0

def validateLiteral(start: int, end: int, capture: int) -> int:
    index = start + 1
    character_count = 0
    while index < end:
        if source_buffer[index] == 92:
            escape_start = index
            index += 1
            if index >= end:
                lexer_error(s_invalid_escape, escape_start)
            char = source_buffer[index]
            if char == 120: # \x followed by one or more hex digits
                index += 1
                if index >= end or not isHexDigit(index):
                    lexer_error(s_invalid_escape, escape_start)
                while index < end and isHexDigit(index):
                    index += 1
            elif char >= 48 and char <= 55: # up to three octal digits
                count = 0
                while index < end and count < 3 and source_buffer[index] >= 48 and source_buffer[index] <= 55:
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
    char = source_buffer[index]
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

        char = source_buffer[index]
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

# Prints the contents of an individual lexer token.
def print_token(token: int) -> None:
    if token < 0 or token >= token_count:
        print_string(s_EOF)
        return

    type_id = get_token_type(token)
    length = get_token_length(token)
    start = get_token_start(token)

    print_string(s_print_token_s1)
    print_i32(token)

    print_string(s_print_token_s2)
    print_i32(type_id)

    print_string(s_print_token_s3)
    print_i32(length)

    print_string(s_print_token_s4)
    print_i32(start)

    print_string(s_print_token_s5)

    i = 0
    while i < length:
        print_char(get_token_character(token, i))
        i += 1

    print_string(s_print_token_s6)

def print_lexer_buffer() -> None:
    i = 0
    while i < token_count:
        print_token(i)
        print_char(ord('\n'))
        i += 1

# -----------------------------------------------------------------------------
# Parser
# -----------------------------------------------------------------------------

# CONSTANTS -------------------------------------------------------------------

TOKEN_LENGTH = 6
NODE_LENGTH = 16

NULL_NODE = 0
INVALID_TOKEN = 0xFFFFFFFF

# Node types
NODE_PROGRAM    = 1
NODE_LIST       = 2
NODE_FUNCTION   = 3
NODE_SIGNATURE  = 4
NODE_PARAMETER  = 5
NODE_BLOCK      = 6
NODE_VARIABLE   = 7
NODE_ASSIGNMENT = 8
NODE_BINARY     = 9
NODE_UNARY      = 10
NODE_LITERAL    = 11
NODE_IDENTIFIER = 12
NODE_RETURN     = 13
NODE_IF         = 14
NODE_WHILE      = 15
NODE_CALL       = 16
NODE_TYPE       = 17
NODE_INDEX      = 18
NODE_ARRAY      = 19
NODE_BREAK = 20
NODE_CONTINUE = 21
NODE_POINTER = 22

# NODE STRUCTURE --------------------------------------------------------------
# {
#     type_id:  u8,   # Offset 0
#     flags:    u8,   # Offset 1
#     reserved: u16,  # Offset 2
#     a:        u32,  # Offset 4
#     b:        u32,  # Offset 8
#     c:        u32   # Offset 12
# }
# Total: 16 bytes

# NODE FIELD DEFINITIONS ------------------------------------------------------
#
# NODE TYPE         A                   B                   C
# -----------------------------------------------------------------------------
# NODE_PROGRAM      declaration_list    unused              unused
# NODE_LIST         item_node           next_list_node      unused
# NODE_FUNCTION     name_token          signature_node      body_node
# NODE_SIGNATURE    return_type_node    parameter_list      unused
# NODE_PARAMETER    type_node           name_token          unused
# NODE_BLOCK        statement_list      unused              unused
# NODE_VARIABLE     type_node           name_token          initializer_node
# NODE_ASSIGNMENT   destination_node    value_node          operator_token
# NODE_BINARY       operator_token      left_node           right_node
# NODE_UNARY        operator_token      operand_node        unused
# NODE_LITERAL      literal_token       unused              unused
# NODE_IDENTIFIER   name_token          unused              unused
# NODE_RETURN       expression_node     return_token        unused
# NODE_IF           condition_node      then_node           else_node
# NODE_WHILE        condition_node      body_node           unused
# NODE_CALL         callee_node         argument_list       unused
# NODE_TYPE         type_token          unused              unused
# NODE_INDEX        array_node          index_node          unused
# NODE_ARRAY        element_type_node   size_node           unused
# NODE_POINTER      pointee_type_node   unused              unused
# NODE_BREAK        break_token         unused              unused
# NODE_CONTINUE     continue_token      unused              unused

NODE_TYPE_OFFSET  = 0
NODE_FLAGS_OFFSET = 1
NODE_A_OFFSET     = 4
NODE_B_OFFSET     = 8
NODE_C_OFFSET     = 12

# Node flags
FLAG_NONE   = 0
FLAG_CONST  = 1 << 0
FLAG_EXPORT = 1 << 1
FLAG_IMPORT = 1 << 2
FLAG_POSTFIX = 1 << 3
FLAG_CHAR = 1 << 4 # NODE_TYPE only. Preserve byte storage separately from Wasm i32.

# Operator precedence
PRECEDENCE_NONE           = -1
PRECEDENCE_ASSIGNMENT     = 0
PRECEDENCE_LOGICAL_OR     = 1
PRECEDENCE_LOGICAL_AND    = 2
PRECEDENCE_BITWISE_OR     = 3
PRECEDENCE_BITWISE_XOR    = 4
PRECEDENCE_BITWISE_AND    = 5
PRECEDENCE_EQUALITY       = 6
PRECEDENCE_COMPARISON     = 7
PRECEDENCE_SHIFT          = 8
PRECEDENCE_ADDITIVE       = 9
PRECEDENCE_MULTIPLICATIVE = 10
PRECEDENCE_UNARY          = 11
PRECEDENCE_POSTFIX        = 12

# Errors
UNEXPECTED_TOKEN = 1
INVALID_TYPE = 2

# GLOBAL VARIABLES ------------------------------------------------------------

token_index = 0

parser_pointer = NODE_LENGTH
root_node = NULL_NODE

# LEXER BUFFER ACCESS ---------------------------------------------------------

# Returns the byte address of a token in lexer_buffer.
def get_token_address(index: int) -> int:
    address = TOKEN_LENGTH * index
    if index < 0 or address + TOKEN_LENGTH > lexer_stack_length:
        runtime_error(s_index_out_of_bounds)
    return address

# Returns the type ID of a token.
def get_token_type(index: int) -> int:
    address = get_token_address(index)
    return lexer_buffer[address]

# Returns the length of a token in the source buffer.
def get_token_length(index: int) -> int:
    address = get_token_address(index)
    return lexer_buffer[address + 1]

# Returns the starting address of a token in the source buffer.
def get_token_start(index: int) -> int:
    address = get_token_address(index) + 2
    return read_lexer_stack_i32(address)

# Returns a source character at an offset within a token.
def get_token_character(index: int, offset: int) -> int:
    location = get_token_start(index) + offset    
    return source_buffer[location]

# TOKEN NAVIGATION ------------------------------------------------------------

# Checks whether there are any remaining tokens.
def has_token() -> bool:
    return token_index < token_count

# Returns the current token index without advancing.
def peek_token() -> int:
    return token_index

# Returns the current token's type without advancing.
def peek_token_type() -> int:
    return get_token_type(token_index)

# Returns the next token's type without advancing.
def peek_next_token_type() -> int:
    if token_index + 1 >= token_count:
        runtime_error(s_index_out_of_bounds)
    return get_token_type(token_index + 1)

# Returns the current token index and advances to the next token.
def consume_token() -> int:
    global token_index

    if not has_token():
        runtime_error(s_index_out_of_bounds)

    index = token_index
    token_index += 1

    return index

# Checks whether the current token matches the specified type.
def check_token(type_id: int) -> bool:
    if not has_token():
        return False
    return peek_token_type() == type_id

# Consumes the current token if its type matches.
def match_token(type_id: int) -> bool:
    if check_token(type_id):
        consume_token()
        return True
    return False

# Consumes the expected token or produces a syntax error.
def expect_token(type_id: int) -> int:
    if peek_token_type() == type_id:
        return consume_token()
    
    parser_error(token_index, UNEXPECTED_TOKEN)    
    return INVALID_TOKEN

# PARSER BUFFER ACCESS --------------------------------------------------------

# Reads an unsigned 32-bit integer from parser_buffer.
def parser_read_u32(address: int) -> int:
    if address < 0 or address + 4 > parser_stack_length:
        runtime_error(s_index_out_of_bounds)

    return (parser_buffer[address] | (parser_buffer[address + 1] << 8) | (parser_buffer[address + 2] << 16) | (parser_buffer[address + 3] << 24))

# Writes an unsigned 32-bit integer into parser_buffer.
def parser_write_u32(address: int, value: int) -> None:
    if address < 0 or address + 4 > parser_stack_length:
        runtime_error(s_index_out_of_bounds)

    parser_buffer[address] = value & 0xFF
    parser_buffer[address + 1] = (value >> 8) & 0xFF
    parser_buffer[address + 2] = (value >> 16) & 0xFF
    parser_buffer[address + 3] = (value >> 24) & 0xFF

# Converts a node index into a byte address.
def get_node_address(node: int) -> int:
    address = NODE_LENGTH * node
    if node < 0 or address + NODE_LENGTH > parser_stack_length:
        runtime_error(s_index_out_of_bounds)
    return address

# Allocates and initializes a node, returning its index.
def create_node(type_id: int, a: int = 0, b: int = 0, c: int = 0, flags: int = 0) -> int:
    global parser_pointer

    address = parser_pointer

    if address + NODE_LENGTH > parser_stack_length:
        runtime_error(s_index_out_of_bounds)

    parser_buffer[address + NODE_TYPE_OFFSET] = type_id
    parser_buffer[address + NODE_FLAGS_OFFSET] = flags

    parser_buffer[address + 2] = 0
    parser_buffer[address + 3] = 0

    parser_write_u32(address + NODE_A_OFFSET, a)
    parser_write_u32(address + NODE_B_OFFSET, b)
    parser_write_u32(address + NODE_C_OFFSET, c)

    parser_pointer += NODE_LENGTH

    return address // NODE_LENGTH # // is floor division

# Returns the type ID of a node.
def get_node_type(node: int) -> int:
    address = get_node_address(node)
    return parser_buffer[address + NODE_TYPE_OFFSET]

# Returns the flags of a node.
def get_node_flags(node: int) -> int:
    address = get_node_address(node)
    return parser_buffer[address + NODE_FLAGS_OFFSET]

# Returns the value stored in a node's A field.
def get_node_a(node: int) -> int:
    address = get_node_address(node)
    return parser_read_u32(address + NODE_A_OFFSET)

# Returns the value stored in a node's B field.
def get_node_b(node: int) -> int:
    address = get_node_address(node)
    return parser_read_u32(address + NODE_B_OFFSET)

# Returns the value stored in a node's C field.
def get_node_c(node: int) -> int:
    address = get_node_address(node)
    return parser_read_u32(address + NODE_C_OFFSET)

# Updates the flags of a node.
def set_node_flags(node: int, value: int) -> None:
    address = get_node_address(node)
    parser_buffer[address + NODE_FLAGS_OFFSET] = value

# Updates the value stored in a node's A field.
def set_node_a(node: int, value: int) -> None:
    address = get_node_address(node)
    parser_write_u32(address + NODE_A_OFFSET, value)

# Updates the value stored in a node's B field.
def set_node_b(node: int, value: int) -> None:
    address = get_node_address(node)
    parser_write_u32(address + NODE_B_OFFSET, value)

# Updates the value stored in a node's C field.
def set_node_c(node: int, value: int) -> None:
    address = get_node_address(node)
    parser_write_u32(address + NODE_C_OFFSET, value)

# NODE LIST MANAGEMENT --------------------------------------------------------

# Creates a list node containing the specified item node.
def create_list(item: int) -> int:
    return create_node(NODE_LIST, item, NULL_NODE)

# Appends an item to a node list and returns its head.
def append_list(head: int, item: int) -> int:
    new_node = create_list(item)

    if head == NULL_NODE:
        return new_node
    
    current = head

    while get_node_b(current) != NULL_NODE:
        current = get_node_b(current)

    set_node_b(current, new_node)

    return head

# PARSER: GENERAL -------------------------------------------------------------

# Parses the entire token stream and returns the program node.
def parse() -> None:
    global token_index, parser_pointer, root_node

    token_index = 0
    parser_pointer = NODE_LENGTH

    declarations = NULL_NODE

    while has_token():
        declaration = parse_declaration()
        declarations = append_list(declarations, declaration)
    
    root_node = create_node(NODE_PROGRAM, declarations)

# Parses a top-level declaration such as a function or variable.
def parse_declaration() -> int:
    flags = parse_modifiers()
    type_node = parse_type()
    name_token = expect_token(other_identifier)

    if check_token(op_left_parenthesis):
        return parse_function(flags, type_node, name_token)

    return parse_variable(flags, type_node, name_token)

def validate_modifier(flags: int, modifier: int, token: int) -> None:
    if flags & modifier:
        codegen_token_error(token, s_repeated_modifier)

# Parses declaration modifiers such as export, import and const.
def parse_modifiers() -> int:
    flags = 0
    while has_token():
        if check_token(res_import):
            modifier = FLAG_IMPORT
        elif check_token(res_export):
            modifier = FLAG_EXPORT
        elif check_token(res_const):
            modifier = FLAG_CONST
        else:
            break
        validate_modifier(flags, modifier, consume_token())
        flags |= modifier
    return flags

# Parses a type and returns its corresponding type node.
def parse_type() -> int:
    if check_token(other_builtin_type):
        token = consume_token()
        flags = FLAG_NONE
        if is_char_type(get_token_start(token), get_token_length(token)):
            flags |= FLAG_CHAR
        type_node = create_node(NODE_TYPE, token, flags=flags)
        if check_token(op_mul):
            return parse_pointer_type(type_node)
        return type_node
    parser_error(token_index, INVALID_TYPE)

def parse_pointer_type(pointee_type: int) -> int:
    # TODO for 0.3: Consume the declarator '*' in char *a or char* a, wrap the base
    # in NODE_POINTER and leave the name for the caller. Keep unary * separate.
    runtime_error(s_pointer_type)
    return NULL_NODE

# Parses a sequence of statements enclosed in braces.
def parse_block() -> int:
    expect_token(op_left_brace)

    statements = NULL_NODE

    while has_token() and not check_token(op_right_brace):
        statement = parse_statement()
        statements = append_list(statements, statement)

    expect_token(op_right_brace)

    return create_node(NODE_BLOCK, statements)

# Parses a break statement.
def parse_break() -> int:
    expect_token(res_break)
    expect_token(op_semicolon)
    return create_node(NODE_BREAK)

# Parses a continue statement.
def parse_continue() -> int:
    expect_token(res_continue)
    expect_token(op_semicolon)
    return create_node(NODE_CONTINUE)

# Determines and parses the current statement.
def parse_statement() -> int:
    if check_token(res_return):
        return parse_return()
    if check_token(op_left_brace):
        return parse_block()
    if check_token(res_if):
        return parse_if()
    if check_token(res_while):
        return parse_while()
    if check_token(res_break):
        return parse_break()
    if check_token(res_continue):
        return parse_continue()
    if check_token(other_builtin_type) or check_token(res_const):
        flags = parse_modifiers()
        type_node = parse_type()
        name_token = expect_token(other_identifier)

        return parse_variable(flags, type_node, name_token)

    return parse_expression_statement()

# PARSER: DECLARATIONS---------------------------------------------------------

# Parses a function declaration, signature and body if present.
def parse_function(flags: int, type_node: int, name_token: int) -> int:
    expect_token(op_left_parenthesis)
    signature = parse_signature(type_node)
    expect_token(op_right_parenthesis)

    body = NULL_NODE

    if flags & FLAG_IMPORT: # if contatins `import` flag, then there should not be a body
        expect_token(op_semicolon)
    elif check_token(op_left_brace):
        body = parse_block()
    else:
        expect_token(op_semicolon)

    return create_node(NODE_FUNCTION, name_token, signature, body, flags)

# Parses a function's parameter list and return type.
def parse_signature(type_node: int) -> int:
    parameter_list = NULL_NODE
    if not check_token(op_right_parenthesis):
        parameter_list = parse_parameters()

    return create_node(NODE_SIGNATURE, type_node, parameter_list)

# Parses a list of function parameters.
def parse_parameters() -> int:
    parameters = NULL_NODE

    if check_token(op_right_parenthesis):
        return parameters

    while has_token():
        parameter = parse_parameter()
        parameters = append_list(parameters, parameter)

        if not match_token(op_comma):
            break

    return parameters

# Parses an individual function parameter.
def parse_parameter() -> int:
    type_node = parse_type()
    name_token = expect_token(other_identifier)
    return create_node(NODE_PARAMETER, type_node, name_token)

def order_array_dimensions(type_node: int) -> int:
    # Reverse the wrappers so a[2][3] is two rows of three elements.
    current = type_node
    outer = NULL_NODE
    while get_node_type(current) == NODE_ARRAY:
        element = get_node_a(current)
        set_node_a(current, outer)
        outer = current
        current = element
    set_node_a(type_node, current)
    return outer

# Parses a variable declaration and its optional initializer.
def parse_variable(flags: int, type_node: int, name_token: int) -> int:
    while check_token(op_left_bracket):
        type_node = parse_array(type_node)

    if get_node_type(type_node) == NODE_ARRAY:
        type_node = order_array_dimensions(type_node)

    initializer = NULL_NODE
    if match_token(op_assign):
        initializer = parse_expression()
    
    expect_token(op_semicolon)
    return create_node(NODE_VARIABLE, type_node, name_token, initializer, flags)

# Parses an array declaration using an existing element type.
def parse_array(type_node: int) -> int:
    expect_token(op_left_bracket)

    size_node = NULL_NODE

    if not check_token(op_right_bracket):
        size_node = parse_expression()

    expect_token(op_right_bracket)

    return create_node(NODE_ARRAY, type_node, size_node)

# PARSER: STATEMENTS ----------------------------------------------------------

# Parses a return statement and its optional expression.
def parse_return() -> int:
    token = expect_token(res_return)
    expression = NULL_NODE
    if not check_token(op_semicolon):
        expression = parse_expression()
    expect_token(op_semicolon)
    return create_node(NODE_RETURN, expression, token)

# Parses an if statement and its optional else branch.
def parse_if() -> int:
    expect_token(res_if)
    expect_token(op_left_parenthesis)
    condition_node = parse_expression()
    expect_token(op_right_parenthesis)
    
    then_node = parse_statement()
    
    else_node = NULL_NODE
    if match_token(res_else):
        else_node = parse_statement()

    return create_node(NODE_IF, condition_node, then_node, else_node)

# Parses a while loop's condition and body.
def parse_while() -> int:
    expect_token(res_while)
    expect_token(op_left_parenthesis)
    condition_node = parse_expression()
    expect_token(op_right_parenthesis)
    
    body_node = parse_statement()

    return create_node(NODE_WHILE, condition_node, body_node)

# Parses an expression statement and consume semicolon.
def parse_expression_statement() -> int:

    expression = parse_expression()

    expect_token(op_semicolon)

    return expression

# PARSER: EXPRESSIONS ---------------------------------------------------------

# Returns the precedence of a binary or assignment operator.
def get_operator_precedence(type_id: int) -> int:
    if (type_id == op_assign or type_id == op_add_assign or type_id == op_sub_assign or type_id == op_mul_assign or type_id == op_div_assign):
        return PRECEDENCE_ASSIGNMENT
    if type_id == op_logical_or:
        return PRECEDENCE_LOGICAL_OR
    if type_id == op_logical_and:
        return PRECEDENCE_LOGICAL_AND
    if type_id == op_bitwise_or:
        return PRECEDENCE_BITWISE_OR
    if type_id == op_bitwise_xor:
        return PRECEDENCE_BITWISE_XOR
    if type_id == op_bitwise_and:
        return PRECEDENCE_BITWISE_AND
    if type_id == op_eq or type_id == op_neq:
        return PRECEDENCE_EQUALITY
    if type_id == op_lt or type_id == op_gt or type_id == op_lte or type_id == op_gte:
        return PRECEDENCE_COMPARISON
    if type_id == op_shl or type_id == op_shr:
        return PRECEDENCE_SHIFT
    if type_id == op_add or type_id == op_sub:
        return PRECEDENCE_ADDITIVE
    if type_id == op_mul or type_id == op_div or type_id == op_mod:
        return PRECEDENCE_MULTIPLICATIVE
    return PRECEDENCE_NONE

# Determines whether an operator is an assignment operator.
def is_assignment_operator(type_id: int) -> bool:
    return type_id == op_assign or type_id == op_add_assign or type_id == op_sub_assign or type_id == op_mul_assign or type_id == op_div_assign

# Determines whether an operator is right-associative.
def is_right_associative(type_id: int) -> bool:
    return is_assignment_operator(type_id)

# Checks whether a token represents a unary operator.
def is_unary_operator(type_id: int) -> bool:
    return (type_id == op_add
        or type_id == op_sub
        or type_id == op_logical_not
        or type_id == op_bitwise_not
        or type_id == op_increment
        or type_id == op_decrement
        or type_id == op_mul
        or type_id == op_bitwise_and
    )

# Checks whether a token represents a literal value.
def is_literal(type_id: int) -> bool:
    return (type_id == other_character_literal
            or type_id == other_string_literal
            or type_id == other_decimal
            or type_id == other_signed_integer
            or type_id == other_unsigned_integer)

# Parses an expression while respecting operator precedence.
def parse_expression(min_precedence: int = 0) -> int:
    left = parse_unary()

    while has_token():
        type_id = peek_token_type()
        precedence = get_operator_precedence(type_id)

        if precedence < min_precedence:
            break

        operator_token = consume_token()

        # get the minimum precedence of the right operand.
        if is_right_associative(type_id):
            next_precedence = precedence
        else:
            next_precedence = precedence + 1

        right = parse_expression(next_precedence)

        if precedence == PRECEDENCE_ASSIGNMENT:
            left = create_node(NODE_ASSIGNMENT, left, right, operator_token)
        else:
            left = create_node(NODE_BINARY, operator_token, left, right)

    return left

# Parses prefix unary operations or delegates to postfix parsing.
def parse_unary() -> int:
    if has_token() and is_unary_operator(peek_token_type()):
        operator_token = consume_token()
        operand_node = parse_unary()

        return create_node(NODE_UNARY, operator_token, operand_node)
    
    return parse_postfix()

# Parses postfix operations such as function calls.
def parse_postfix() -> int:
    node = parse_primary()
    while has_token():
        type_id = peek_token_type()

        if type_id == op_left_parenthesis:
            node = parse_call(node)
        elif type_id == op_left_bracket:
            node = parse_index(node)
        elif type_id == op_increment or type_id == op_decrement:
            operator_token = consume_token()
            return create_node(NODE_UNARY, operator_token, node, flags=FLAG_POSTFIX)
        else:
            break
    return node

# Parses literals, identifiers and parenthesized expressions.
def parse_primary() -> int:
    if not has_token():
        runtime_error(s_expected_token_found_end_of_file)

    elif is_literal(peek_token_type()):
        return parse_literal()
    elif check_token(other_identifier):
        return parse_identifier()
    elif match_token(op_left_parenthesis):
        expression = parse_expression()
        expect_token(op_right_parenthesis)
        return expression
    else:
        parser_error(token_index, 1)

# Parses a literal and creates its corresponding node.
def parse_literal() -> int:
    literal_node = consume_token()
    return create_node(NODE_LITERAL, literal_node)

# Parses an array indexing expression using an existing array node.
def parse_index(array_node: int) -> int:
    expect_token(op_left_bracket)

    index_node = parse_expression()

    expect_token(op_right_bracket)

    return create_node(NODE_INDEX, array_node, index_node)

# Parses an identifier and creates its corresponding node.
def parse_identifier() -> int:
    name_token = consume_token()
    return create_node(NODE_IDENTIFIER, name_token)

# Parses a function call using an existing callee node.
def parse_call(callee: int) -> int:
    expect_token(op_left_parenthesis)
    argument_list = NULL_NODE
    if not check_token(op_right_parenthesis):
        argument_list = parse_arguments()
    expect_token(op_right_parenthesis)
    return create_node(NODE_CALL, callee, argument_list)

# Parses a list of function argument expressions.
def parse_arguments() -> int:
    arguments = NULL_NODE
    while has_token():
        argument = parse_expression()
        arguments = append_list(arguments, argument)
                
        if not match_token(op_comma):
            break
    return arguments

# ERROR HANDLING AND DEBUGGING ------------------------------------------------

# Reports a syntax error at the specified token.
def parser_error(token: int, error_id: int) -> None:
    print_string(s_compiler_colon)
    
    if error_id == UNEXPECTED_TOKEN:
        print_string(s_parser_error_unexpected_token)

    if error_id == INVALID_TYPE:
        print_string(s_parser_error_invalid_type)
    
    print_char(ord('\n'))
    print_string(s_token_colon)
    print_token(token)
        
    print_char(ord('\n'))
    exit_program(1)

# Prints the contents of an individual AST node.
def print_node(node: int) -> None:
    if node == NULL_NODE:
        print_string(s_print_node_s1)
        return

    print_string(s_print_node_s2)
    print_i32(node)

    print_string(s_print_node_s3)
    print_i32(get_node_type(node))

    print_string(s_print_node_s4)
    print_i32(get_node_flags(node))

    print_string(s_print_node_s5)
    print_i32(get_node_a(node))

    print_string(s_print_node_s6)
    print_i32(get_node_b(node))

    print_string(s_print_node_s7)
    print_i32(get_node_c(node))

    print_string(s_print_node_s8)

# Prints indentation based on the current AST depth.
def print_indent(depth: int) -> None:
    i = 0
    while i < depth:
        print_char(ord(' '))
        print_char(ord(' '))
        print_char(ord(' '))
        print_char(ord(' '))
        i += 1

# Prints a referenced lexer token at the specified depth.
def print_ast_token(token: int, depth: int) -> None:
    print_indent(depth)
    print_token(token)
    print_char(ord('\n'))

# Recursively prints the abstract syntax tree.
def print_ast(node: int, depth: int = 0) -> None:
    if node == NULL_NODE:
        return

    type_id = get_node_type(node)
    a = get_node_a(node)
    b = get_node_b(node)
    c = get_node_c(node)

    print_indent(depth)
    print_node(node)
    print_char(ord('\n'))

    depth += 1

    if type_id == NODE_PROGRAM:
        print_ast(a, depth)
    elif type_id == NODE_LIST:
        print_ast(a, depth)
        print_ast(b, depth - 1)
    elif type_id == NODE_FUNCTION:
        print_ast_token(a, depth)
        print_ast(b, depth)
        print_ast(c, depth)
    elif type_id == NODE_SIGNATURE:
        print_ast(a, depth)
        print_ast(b, depth)
    elif type_id == NODE_PARAMETER:
        print_ast(a, depth)
        print_ast_token(b, depth)
    elif type_id == NODE_BLOCK:
        print_ast(a, depth)
    elif type_id == NODE_VARIABLE:
        print_ast(a, depth)
        print_ast_token(b, depth)
        print_ast(c, depth)
    elif type_id == NODE_ASSIGNMENT:
        print_ast(a, depth)
        print_ast(b, depth)
        print_ast_token(c, depth)
    elif type_id == NODE_BINARY:
        print_ast_token(a, depth)
        print_ast(b, depth)
        print_ast(c, depth)
    elif type_id == NODE_UNARY:
        print_ast_token(a, depth)
        print_ast(b, depth)
    elif type_id == NODE_LITERAL:
        print_ast_token(a, depth)
    elif type_id == NODE_IDENTIFIER:
        print_ast_token(a, depth)
    elif type_id == NODE_RETURN:
        print_ast(a, depth)
    elif type_id == NODE_IF:
        print_ast(a, depth)
        print_ast(b, depth)
        print_ast(c, depth)
    elif type_id == NODE_WHILE:
        print_ast(a, depth)
        print_ast(b, depth)
    elif type_id == NODE_CALL:
        print_ast(a, depth)
        print_ast(b, depth)
    elif type_id == NODE_TYPE:
        print_ast_token(a, depth)
    elif type_id == NODE_POINTER:
        print_ast(a, depth)
    elif type_id == NODE_INDEX:
        print_ast(a, depth)
        print_ast(b, depth)
    elif type_id == NODE_BREAK:
        print_string(s_break)
        print_char(ord('\n'))
    elif type_id == NODE_CONTINUE:
        print_string(s_continue)
        print_char(ord('\n'))

# -----------------------------------------------------------------------------
# Symbolizer
# -----------------------------------------------------------------------------

# CONSTANTS -------------------------------------------------------------------

SYMBOL_MEMORY_OFFSET = 24
SYMBOL_EVALUATING_OFFSET = 2
SYMBOL_LENGTH = 28
SCOPE_LENGTH = 4
BINDING_LENGTH = 4

NULL_SYMBOL = 0
GLOBAL_SCOPE = 0
INVALID_INDEX = 0xFFFFFFFF

# Symbol kinds
SYMBOL_FUNCTION  = 1
SYMBOL_GLOBAL    = 2
SYMBOL_LOCAL     = 3
SYMBOL_PARAMETER = 4

# SYMBOL STRUCTURE -------------------------------------------------------------
# {
#     kind:             u8,
#     flags:            u8,
#     evaluating:       u8,
#     reserved:         u8,
#     name_token:       u32,
#     type_node:        u32,
#     declaration_node: u32,
#     scope_node:       u32,
#     target_index:     u32,
#     memory_offset:    u32
# }
# Total: 28 bytes

# Symbol field offsets
SYMBOL_KIND_OFFSET        = 0
SYMBOL_FLAGS_OFFSET       = 1
SYMBOL_NAME_OFFSET        = 4
SYMBOL_TYPE_OFFSET        = 8
SYMBOL_DECLARATION_OFFSET = 12
SYMBOL_SCOPE_OFFSET       = 16
SYMBOL_INDEX_OFFSET       = 20

# GLOBAL VARIABLES ------------------------------------------------------------

symbol_pointer = SYMBOL_LENGTH

current_scope = GLOBAL_SCOPE
current_function = NULL_SYMBOL

function_count = 0
import_count = 0
global_count = 0
import_global_count = 0
local_count = 0

# BINDING BUFFER ACCESS ---------------------------------------------------------

# Reads an unsigned 32-bit integer from binding_buffer.
def binding_read_u32(address: int) -> int:
    return (
        binding_buffer[address] |
        (binding_buffer[address + 1] << 8) |
        (binding_buffer[address + 2] << 16) |
        (binding_buffer[address + 3] << 24)
    )

# Writes an unsigned 32-bit integer into binding_buffer.
def binding_write_u32(address: int, value: int) -> None:
    binding_buffer[address] = value & 0xFF
    binding_buffer[address + 1] = (value >> 8) & 0xFF
    binding_buffer[address + 2] = (value >> 16) & 0xFF
    binding_buffer[address + 3] = (value >> 24) & 0xFF

# Converts an AST node index into a binding buffer address.
def get_binding_address(node: int) -> int:
    address = node * BINDING_LENGTH

    if node < 0 or address + BINDING_LENGTH > binding_buffer_length:
        runtime_error(s_index_out_of_bounds)

    return address

# SCOPE BUFFER ACCESS ---------------------------------------------------------

# Reads an unsigned 32-bit integer from scope_buffer.
def scope_read_u32(address: int) -> int:
    return (
        scope_buffer[address] |
        (scope_buffer[address + 1] << 8) |
        (scope_buffer[address + 2] << 16) |
        (scope_buffer[address + 3] << 24)
    )

# Writes an unsigned 32-bit integer into scope_buffer.
def scope_write_u32(address: int, value: int) -> None:
    scope_buffer[address] = value & 0xFF
    scope_buffer[address + 1] = (value >> 8) & 0xFF
    scope_buffer[address + 2] = (value >> 16) & 0xFF
    scope_buffer[address + 3] = (value >> 24) & 0xFF

# SYMBOL BUFFER ACCESS --------------------------------------------------------

# Reads an unsigned 32-bit integer from symbol_buffer.
def symbol_read_u32(address: int) -> int:
    return (
        symbol_buffer[address] |
        (symbol_buffer[address + 1] << 8) |
        (symbol_buffer[address + 2] << 16) |
        (symbol_buffer[address + 3] << 24)
    )

# Writes an unsigned 32-bit integer into symbol_buffer.
def symbol_write_u32(address: int, value: int) -> None:
    symbol_buffer[address] = value & 0xFF
    symbol_buffer[address + 1] = (value >> 8) & 0xFF
    symbol_buffer[address + 2] = (value >> 16) & 0xFF
    symbol_buffer[address + 3] = (value >> 24) & 0xFF

# Converts a symbol index into a byte address.
def get_symbol_address(symbol: int) -> int:
    address = SYMBOL_LENGTH * symbol
    if symbol < 0 or address + SYMBOL_LENGTH > symbol_buffer_length:
        runtime_error(s_index_out_of_bounds)
    return address

# Allocates and initializes a symbol, returning its index.
def create_symbol(kind: int, name_token: int, type_node: int, declaration_node: int, scope_node: int, target_index: int = INVALID_INDEX, flags: int = 0) -> int:
    global symbol_pointer

    validate_declaration(declaration_node, kind, scope_node)
    address = symbol_pointer

    if address + SYMBOL_LENGTH > symbol_buffer_length:
        runtime_error(s_index_out_of_bounds)

    symbol_buffer[address + SYMBOL_KIND_OFFSET] = kind
    symbol_buffer[address + SYMBOL_FLAGS_OFFSET] = flags

    symbol_buffer[address + SYMBOL_EVALUATING_OFFSET] = 0
    symbol_buffer[address + 3] = 0

    symbol_write_u32(address + SYMBOL_NAME_OFFSET, name_token)
    symbol_write_u32(address + SYMBOL_TYPE_OFFSET, type_node)
    symbol_write_u32(address + SYMBOL_DECLARATION_OFFSET, declaration_node)
    symbol_write_u32(address + SYMBOL_SCOPE_OFFSET, scope_node)
    symbol_write_u32(address + SYMBOL_MEMORY_OFFSET, 0)
    symbol_write_u32(address + SYMBOL_INDEX_OFFSET, target_index)

    symbol_pointer += SYMBOL_LENGTH

    return address // SYMBOL_LENGTH

# Returns the kind of a symbol.
def get_symbol_kind(symbol: int) -> int:
    address = get_symbol_address(symbol)
    return symbol_buffer[address + SYMBOL_KIND_OFFSET]

# Returns the flags of a symbol.
def get_symbol_flags(symbol: int) -> int:
    address = get_symbol_address(symbol)
    return symbol_buffer[address + SYMBOL_FLAGS_OFFSET]

# Returns the identifier token associated with a symbol.
def get_symbol_name(symbol: int) -> int:
    address = get_symbol_address(symbol)
    return symbol_read_u32(address + SYMBOL_NAME_OFFSET)

# Returns the type or signature node associated with a symbol.
def get_symbol_type(symbol: int) -> int:
    address = get_symbol_address(symbol)
    return symbol_read_u32(address + SYMBOL_TYPE_OFFSET)

# Returns the AST node that declares a symbol.
def get_symbol_declaration(symbol: int) -> int:
    address = get_symbol_address(symbol)
    return symbol_read_u32(address + SYMBOL_DECLARATION_OFFSET)

# Returns the scope containing a symbol.
def get_symbol_scope(symbol: int) -> int:
    address = get_symbol_address(symbol)
    return symbol_read_u32(address + SYMBOL_SCOPE_OFFSET)

# Returns the target WebAssembly index of a symbol.
def get_symbol_index(symbol: int) -> int:
    address = get_symbol_address(symbol)
    return symbol_read_u32(address + SYMBOL_INDEX_OFFSET)

# Updates the target WebAssembly index of a symbol.
def set_symbol_index(symbol: int, index: int) -> None:
    address = get_symbol_address(symbol)
    symbol_write_u32(address + SYMBOL_INDEX_OFFSET, index)

# SYMBOL LOOKUP ---------------------------------------------------------------

# Compares the source text of two lexer tokens.
def compare_tokens(a: int, b: int) -> bool:
    length_a = get_token_length(a)
    length_b = get_token_length(b)

    if length_a != length_b:
        return False

    i = 0

    while i < length_a:
        if get_token_character(a, i) != get_token_character(b, i):
            return False

        i += 1

    return True

# Finds a symbol by its name within a specified scope.
def find_symbol_in_scope(name_token: int, scope: int) -> int:
    symbol = 1
    symbol_count = symbol_pointer // SYMBOL_LENGTH

    while symbol < symbol_count:
        if get_symbol_scope(symbol) == scope:
            if compare_tokens(get_symbol_name(symbol), name_token):
                return symbol

        symbol += 1

    return NULL_SYMBOL

# Finds a symbol by searching the current scope and its parents.
def find_symbol(name_token: int) -> int:
    scope = current_scope

    while True:
        symbol = find_symbol_in_scope(name_token, scope)

        if symbol != NULL_SYMBOL:
            return symbol

        if scope == GLOBAL_SCOPE:
            return NULL_SYMBOL

        scope = get_scope_parent(scope)

# SCOPE MANAGEMENT ------------------------------------------------------------

# Records a scope's parent and enters the specified scope.
def enter_scope(node: int) -> None:
    global current_scope

    scope_write_u32(node * SCOPE_LENGTH, current_scope)

    current_scope = node

# Leaves the current scope and restores its parent.
def exit_scope() -> None:
    global current_scope

    if current_scope == GLOBAL_SCOPE:
        return

    current_scope = get_scope_parent(current_scope)

# Returns the parent scope of the specified scope.
def get_scope_parent(scope: int) -> int:
    return scope_read_u32(scope * SCOPE_LENGTH)

# SYMBOL BINDINGS -------------------------------------------------------------

# Associates an AST node with its corresponding symbol.
def bind_symbol(node: int, symbol: int) -> None:
    address = get_binding_address(node)
    binding_write_u32(address, symbol)

# Returns the symbol associated with an AST node.
def get_bound_symbol(node: int) -> int:
    address = get_binding_address(node)
    return binding_read_u32(address)

# SYMBOLIZER: GENERAL ---------------------------------------------------------

def validate_declaration(node: int, kind: int, scope: int) -> None:
    flags = get_node_flags(node)
    if flags & FLAG_IMPORT and flags & FLAG_EXPORT:
        codegen_error(node, s_invalid_modifier)
    if kind == SYMBOL_FUNCTION:
        if flags & FLAG_CONST:
            codegen_error(node, s_invalid_modifier)
        # Prototypes and imports have no parameter scope.
        parameters = get_node_b(get_node_b(node))
        current = parameters
        while current != NULL_NODE:
            parameter = get_node_a(current)
            if get_wasm_type(get_node_a(parameter)) == TYPE_VOID:
                codegen_error(parameter, s_void_object)
            earlier = parameters
            while earlier != current:
                if compare_tokens(get_node_b(get_node_a(earlier)), get_node_b(parameter)):
                    codegen_error(parameter, s_duplicate)
                earlier = get_node_b(earlier)
            current = get_node_b(current)
        return

    if find_symbol_in_scope(get_node_b(node), scope) != NULL_SYMBOL:
        codegen_error(node, s_duplicate)
    if kind != SYMBOL_GLOBAL and flags & (FLAG_IMPORT | FLAG_EXPORT):
        codegen_error(node, s_invalid_modifier)
    type_node = get_node_a(node)
    if get_node_type(type_node) == NODE_ARRAY and flags & (FLAG_IMPORT | FLAG_EXPORT):
        codegen_error(node, s_global_array)
    while get_node_type(type_node) == NODE_ARRAY:
        type_node = get_node_a(type_node)
    if get_wasm_type(type_node) == TYPE_VOID:
        codegen_error(node, s_void_object)

def match_function_declaration(node: int) -> int:
    symbol = find_symbol_in_scope(get_node_a(node), GLOBAL_SCOPE)
    if symbol == NULL_SYMBOL:
        return NULL_SYMBOL
    if get_symbol_kind(symbol) != SYMBOL_FUNCTION or get_node_flags(node) & FLAG_IMPORT:
        codegen_error(node, s_duplicate)
    validate_declaration(node, SYMBOL_FUNCTION, GLOBAL_SCOPE)
    signature = get_node_b(node)
    if get_symbol_flags(symbol) != get_node_flags(node) or not compare_signatures(get_symbol_type(symbol), signature):
        codegen_error(node, s_prototype)
    if get_node_c(node) != NULL_NODE:
        if get_node_c(get_symbol_declaration(symbol)) != NULL_NODE:
            codegen_error(node, s_duplicate)
        # Use the definition's parameter names and bindings when emitting code.
        address = get_symbol_address(symbol)
        symbol_write_u32(address + SYMBOL_TYPE_OFFSET, signature)
        symbol_write_u32(address + SYMBOL_DECLARATION_OFFSET, node)
    return symbol

def validate_function_definitions() -> None:
    symbol = 1
    while symbol < symbol_pointer // SYMBOL_LENGTH:
        if get_symbol_kind(symbol) == SYMBOL_FUNCTION and not (get_symbol_flags(symbol) & FLAG_IMPORT):
            declaration = get_symbol_declaration(symbol)
            if get_node_c(declaration) == NULL_NODE:
                codegen_error(declaration, s_missing_function_body)
        symbol += 1

# Initializes the symbolizer and processes the program's AST.
def symbolize() -> None:
    global symbol_pointer, current_scope, current_function, function_count, import_count, global_count, local_count

    symbol_pointer = SYMBOL_LENGTH

    current_scope = GLOBAL_SCOPE
    current_function = NULL_SYMBOL

    function_count = 0
    import_count = 0
    global_count = 0
    local_count = 0

    symbolize_program(root_node)

    assign_function_indices()
    assign_global_indices()

# Collects top-level declarations and processes their contents.
def symbolize_program(node: int) -> None:
    declarations = get_node_a(node)

    # First pass: globals (so that second during second pass with the function bodies, all functions and globals have been symbolized already)
    current = declarations
    while current != NULL_NODE:
        collect_declaration(get_node_a(current))
        current = get_node_b(current)
        
    validate_function_definitions()

    # Second pass: function bodies (all globals have already been symbolized so cross function calling works)
    current = declarations
    while current != NULL_NODE:
        symbolize_declaration(get_node_a(current))
        current = get_node_b(current)

    # Conditions can refer to globals whose initializers appear later.
    current = declarations
    while current != NULL_NODE:
        declaration = get_node_a(current)
        if get_node_type(declaration) == NODE_FUNCTION and get_node_c(declaration) != NULL_NODE:
            validate_return_paths(declaration)
        current = get_node_b(current)

# Registers a top-level function or global variable.
def collect_declaration(node: int) -> None:
    type_id = get_node_type(node)
    flags = get_node_flags(node)

    if type_id == NODE_FUNCTION:
        name_token = get_node_a(node)
        signature_node = get_node_b(node)
        symbol = match_function_declaration(node)
        if symbol == NULL_SYMBOL:
            symbol = create_symbol(SYMBOL_FUNCTION, name_token, signature_node, node, GLOBAL_SCOPE, INVALID_INDEX, flags)
        bind_symbol(node, symbol)

    elif type_id == NODE_VARIABLE:
        type_node = get_node_a(node)
        name_token = get_node_b(node)

        symbol = create_symbol(SYMBOL_GLOBAL, name_token, type_node, node, GLOBAL_SCOPE, INVALID_INDEX, flags)
        bind_symbol(node, symbol)

# Determines and processes the specified declaration.
def symbolize_declaration(node: int) -> None:
    type_id = get_node_type(node)

    if type_id == NODE_FUNCTION:
        symbolize_function(node)
    elif type_id == NODE_VARIABLE:
        symbolize_variable(node)

# Processes all statements contained within a block.
def symbolize_block(node: int, new_scope: bool = True) -> None:
    if new_scope:
        enter_scope(node)

    current = get_node_a(node)

    while current != NULL_NODE:
        symbolize_statement(get_node_a(current))
        current = get_node_b(current)

    if new_scope:
        exit_scope()

# Determines and processes the specified statement.
def symbolize_statement(node: int) -> None:
    if node == NULL_NODE:
        return

    type_id = get_node_type(node)

    if type_id == NODE_BLOCK:
        symbolize_block(node)
    elif type_id == NODE_VARIABLE:
        symbolize_variable(node)
    elif type_id == NODE_RETURN:
        symbolize_return(node)
    elif type_id == NODE_IF:
        symbolize_if(node)
    elif type_id == NODE_WHILE:
        symbolize_while(node)
    elif type_id == NODE_BREAK or type_id == NODE_CONTINUE:
        return
    else:
        symbolize_expression(node)

# SYMBOLIZER: DECLARATIONS ----------------------------------------------------

# Track the two ways to leave a statement that can reach the end of a function.
FLOW_NEXT = 1
FLOW_BREAK = 2

def is_constant_condition(node: int) -> bool:
    kind = get_node_type(node)
    if kind == NODE_LITERAL:
        return get_token_type(get_node_a(node)) != other_string_literal
    if kind == NODE_IDENTIFIER:
        symbol = get_bound_symbol(node)
        if symbol == NULL_SYMBOL or not (get_symbol_flags(symbol) & FLAG_CONST):
            return False
        if get_symbol_flags(symbol) & FLAG_IMPORT or get_node_type(get_symbol_type(symbol)) == NODE_ARRAY:
            return False
        if get_node_c(get_symbol_declaration(symbol)) == NULL_NODE:
            return False
        initializer = enter_constant(node)
        known = is_constant_condition(initializer)
        leave_constant(node)
        return known
    if kind == NODE_UNARY:
        operator = get_token_type(get_node_a(node))
        if operator == op_sub or operator == op_add or operator == op_bitwise_not or operator == op_logical_not:
            return is_constant_condition(get_node_b(node))
    if kind == NODE_BINARY:
        return is_constant_condition(get_node_b(node)) and is_constant_condition(get_node_c(node))
    return False

def known_condition(node: int) -> int:
    # -1 means both branches are reachable.
    if is_constant_condition(node):
        return constant_truth(node)
    return -1

def statement_flow(node: int) -> int:
    kind = get_node_type(node)
    if kind == NODE_RETURN or kind == NODE_CONTINUE:
        return 0
    if kind == NODE_BREAK:
        return FLOW_BREAK
    if kind == NODE_BLOCK:
        current = get_node_a(node)
        flow = FLOW_NEXT
        while current != NULL_NODE and flow & FLOW_NEXT:
            flow = (flow & FLOW_BREAK) | statement_flow(get_node_a(current))
            current = get_node_b(current)
        return flow
    if kind == NODE_IF:
        truth = known_condition(get_node_a(node))
        flow = 0
        if truth != 0:
            flow = statement_flow(get_node_b(node))
        if truth != 1:
            flow |= statement_flow(get_node_c(node))
        return flow
    if kind == NODE_WHILE:
        # A break only exits the nearest loop.
        if known_condition(get_node_a(node)) == 1 and not (statement_flow(get_node_b(node)) & FLOW_BREAK):
            return 0
    return FLOW_NEXT

def validate_return_paths(function: int) -> None:
    if get_wasm_type(get_node_a(get_node_b(function))) != TYPE_VOID:
        if statement_flow(get_node_c(function)) & FLOW_NEXT:
            codegen_error(function, s_return_path)

def symbolize_array_dimensions(type_node: int) -> None:
    while get_node_type(type_node) == NODE_ARRAY:
        size = get_node_b(type_node)
        if size != NULL_NODE:
            symbolize_expression(size)
        type_node = get_node_a(type_node)

def check_initializer_reads(symbol: int, node: int) -> None:
    kind = get_node_type(node)
    if kind == NODE_IDENTIFIER:
        if get_bound_symbol(node) == symbol:
            codegen_error(node, s_self_initializer)
    elif kind == NODE_BINARY:
        check_initializer_reads(symbol, get_node_b(node))
        check_initializer_reads(symbol, get_node_c(node))
    elif kind == NODE_UNARY:
        check_initializer_reads(symbol, get_node_b(node))
    elif kind == NODE_INDEX or kind == NODE_ASSIGNMENT:
        destination = get_node_a(node)
        if kind == NODE_INDEX or get_node_type(destination) != NODE_IDENTIFIER or get_token_type(get_node_c(node)) != op_assign:
            check_initializer_reads(symbol, destination)
        check_initializer_reads(symbol, get_node_b(node))
    elif kind == NODE_CALL:
        check_initializer_reads(symbol, get_node_a(node))
        current = get_node_b(node)
        while current != NULL_NODE:
            check_initializer_reads(symbol, get_node_a(current))
            current = get_node_b(current)

def validate_initializer(symbol: int, initializer: int) -> None:
    if get_symbol_flags(symbol) & FLAG_IMPORT:
        codegen_error(get_symbol_declaration(symbol), s_import_initializer)
    check_initializer_reads(symbol, initializer)
    # TODO for 0.3: For a string literal, distinguish a char array that owns its bytes
    # from a char pointer that holds the address of the literal.
    return

# Processes a function's parameters and body.
def symbolize_function(node: int) -> None:
    global current_function

    signature = get_node_b(node)
    body = get_node_c(node)

    if body == NULL_NODE: # Import or prototype.
        return

    current_function = get_bound_symbol(node)
    enter_scope(node)

    symbolize_parameters(get_node_b(signature))
    symbolize_block(body, False)
    assign_local_indices(current_function)
    exit_scope()

    current_function = NULL_SYMBOL

# Registers the parameters contained in a function signature.
def symbolize_parameters(node: int) -> None:
    current = node

    while current != NULL_NODE:
        symbolize_parameter(get_node_a(current))
        current = get_node_b(current)

# Registers an individual function parameter.
def symbolize_parameter(node: int) -> None:
    type_node = get_node_a(node)
    name_token = get_node_b(node)
    
    symbol = create_symbol(SYMBOL_PARAMETER, name_token, type_node, node, current_scope, INVALID_INDEX, get_node_flags(node))
    bind_symbol(node, symbol)

# Registers or retrieves a variable and processes its initializer.
def symbolize_variable(node: int) -> None:
    type_node = get_node_a(node)
    name_token = get_node_b(node)
    initializer_node = get_node_c(node)

    if get_node_type(type_node) == NODE_ARRAY:
        symbolize_array_dimensions(type_node)

    symbol = get_bound_symbol(node)

    # Create a symbol if it hasn't already been registered.
    if symbol == NULL_SYMBOL:
        symbol = create_symbol(SYMBOL_LOCAL, name_token, type_node, node, current_scope, INVALID_INDEX, get_node_flags(node))
        bind_symbol(node, symbol)

    if initializer_node != NULL_NODE:
        symbolize_expression(initializer_node)
        validate_initializer(symbol, initializer_node)

# SYMBOLIZER: STATEMENTS ------------------------------------------------------

def validate_control_body(statement: int) -> None:
    if get_node_type(statement) == NODE_VARIABLE:
        codegen_error(statement, s_control_body)

# Processes the expression contained within a return statement.
def symbolize_return(node: int) -> None:
    return_node = get_node_a(node)
    if return_node != NULL_NODE:
        symbolize_expression(return_node)

# Processes an if statement's condition and branches.
def symbolize_if(node: int) -> None:
    condition_node = get_node_a(node)
    then_node = get_node_b(node)
    else_node = get_node_c(node)

    symbolize_expression(condition_node)
    validate_control_body(then_node)
    symbolize_statement(then_node)
    if else_node != NULL_NODE:
        validate_control_body(else_node)
        symbolize_statement(else_node)

# Processes a while loop's condition and body.
def symbolize_while(node: int) -> None:
    condition_node = get_node_a(node)
    body_node = get_node_b(node)

    symbolize_expression(condition_node)
    validate_control_body(body_node)
    symbolize_statement(body_node)

# SYMBOLIZER: EXPRESSIONS -----------------------------------------------------

# Traverses an expression and binds its identifier references.
def symbolize_expression(node: int) -> None:
    if node == NULL_NODE:
        return
    type_id = get_node_type(node)

    if type_id == NODE_IDENTIFIER:
        symbolize_identifier(node)
    elif type_id == NODE_BINARY:
        symbolize_binary(node)
    elif type_id == NODE_UNARY:
        symbolize_unary(node)
    elif type_id == NODE_ASSIGNMENT:
        symbolize_assignment(node)
    elif type_id == NODE_CALL:
        symbolize_call(node)
    elif type_id == NODE_INDEX:
        symbolize_index(node)
    elif type_id == NODE_LITERAL:
        return
    
# Finds and binds the symbol referenced by an identifier.
def symbolize_identifier(node: int) -> None:
    name_token = get_node_a(node)
    symbol = find_symbol(name_token)

    if symbol == NULL_SYMBOL:
        runtime_error(s_undefined_symbol)

    bind_symbol(node, symbol)

# Processes the operands of a binary expression.
def symbolize_binary(node: int) -> None:
    # op  = get_node_a
    left = get_node_b(node)
    right = get_node_c(node)

    symbolize_expression(left)
    symbolize_expression(right)

# Processes the operand of a unary expression.
def symbolize_unary(node: int) -> None:
    # op = get_node_a
    unary = get_node_b(node)
    symbolize_expression(unary)

# Processes the destination and value of an assignment.
def symbolize_assignment(node: int) -> None:
    destination_node = get_node_a(node)
    value_node = get_node_b(node)
    # op_token = get_node_c

    symbolize_expression(destination_node)
    symbolize_expression(value_node)

# Processes a function call's callee and arguments.
def symbolize_call(node: int) -> None:
    callee_node = get_node_a(node)
    argument_list = get_node_b(node)

    symbolize_expression(callee_node)
    symbolize_arguments(argument_list)

    # Only a named function can be called. Never reuse an inner call's binding.
    if get_node_type(callee_node) == NODE_IDENTIFIER:
        symbol = get_bound_symbol(callee_node)
        if symbol != NULL_SYMBOL and get_symbol_kind(symbol) == SYMBOL_FUNCTION:
            bind_symbol(node, symbol)
            return
    bind_symbol(node, NULL_SYMBOL)

# Processes the expressions contained within an argument list.
def symbolize_arguments(node: int) -> None:
    current = node
    while current != NULL_NODE:
        symbolize_expression(get_node_a(current))
        current = get_node_b(current)

# Processes the array and index expressions.
def symbolize_index(node: int) -> None:
    array_node = get_node_a(node)
    index_node = get_node_b(node)

    symbolize_expression(array_node)
    symbolize_expression(index_node)

# TARGET INDEX MANAGEMENT -----------------------------------------------------

# Assigns function indices with imported functions appearing first.
def assign_function_indices() -> None:
    global function_count, import_count

    symbol_count = symbol_pointer // SYMBOL_LENGTH
    index = 0

    # First pass: imported functions (they come first in WebAsm order)
    symbol = 1
    while symbol < symbol_count:
        if get_symbol_kind(symbol) == SYMBOL_FUNCTION:
            if get_symbol_flags(symbol) & FLAG_IMPORT:
                set_symbol_index(symbol, index)
                index += 1
        symbol += 1

    import_count = index

    # Second pass: defined functions 
    symbol = 1
    while symbol < symbol_count:
        if get_symbol_kind(symbol) == SYMBOL_FUNCTION:
            if not (get_symbol_flags(symbol) & FLAG_IMPORT):
                set_symbol_index(symbol, index)
                index += 1
        symbol += 1

    function_count = index - import_count

# Assigns WebAssembly global indices to global variables.
def assign_global_indices() -> None:
    global global_count, import_global_count

    symbol_count = symbol_pointer // SYMBOL_LENGTH
    symbol = 1
    index = 0

    # Imported globals precede definitions in the global index space.
    while symbol < symbol_count:
        if get_symbol_kind(symbol) == SYMBOL_GLOBAL and get_symbol_flags(symbol) & FLAG_IMPORT:
            set_symbol_index(symbol, index)
            index += 1
        symbol += 1

    import_global_count = index
    symbol = 1
    while symbol < symbol_count:
        if get_symbol_kind(symbol) == SYMBOL_GLOBAL and not (get_symbol_flags(symbol) & FLAG_IMPORT) and get_symbol_storage(symbol) == STORAGE_GLOBAL:
            set_symbol_index(symbol, index)
            index += 1

        symbol += 1

    global_count = index

# Determines whether a scope is contained within another scope.
def is_scope_within(scope: int, parent: int) -> bool:
    while True:
        if scope == parent:
            return True
        if scope == GLOBAL_SCOPE:
            return False
        scope = get_scope_parent(scope)

# Assigns local indices to a function's parameters and local variables.
def assign_local_indices(function: int) -> None:
    global local_count

    function_scope = get_symbol_declaration(function)
    symbol_count = symbol_pointer // SYMBOL_LENGTH
    symbol = 1
    index = 0

    while symbol < symbol_count:
        kind = get_symbol_kind(symbol)

        if kind == SYMBOL_PARAMETER or kind == SYMBOL_LOCAL:
            scope = get_symbol_scope(symbol)
            if is_scope_within(scope, function_scope):
                set_symbol_index(symbol, index)
                index += 1
        symbol += 1
    local_count = index

# DEBUGGING -------------------------------------------------------------------

# Prints the contents of an individual symbol.
def print_symbol(symbol: int) -> None:
    kind = get_symbol_kind(symbol)
    flags = get_symbol_flags(symbol)
    name = get_symbol_name(symbol)
    type_node = get_symbol_type(symbol)
    declaration = get_symbol_declaration(symbol)
    scope = get_symbol_scope(symbol)
    index = get_symbol_index(symbol)

    print_string(s_print_symbol_s1)
    print_i32(symbol)
    print_string(s_print_symbol_s2)
    print_char(ord('\n'))
    print_string(s_print_symbol_s3)
    print_i32(kind)
    print_char(ord('\n'))
    print_string(s_print_symbol_s4)
    print_i32(flags)
    print_char(ord('\n'))

    print_string(s_print_symbol_s5)
    print_token(name)
    print_char(ord('\n'))

    print_string(s_print_symbol_s6)
    print_i32(type_node)
    print_char(ord('\n'))
    print_string(s_print_symbol_s7)
    print_i32(declaration)
    print_char(ord('\n'))
    print_string(s_print_symbol_s8)
    print_i32(scope)
    print_char(ord('\n'))

    if index == INVALID_INDEX:
        print_string(s_print_symbol_s9)
    else:
        print_string(s_print_symbol_s10)
        print_i32(index)

    print_char(ord('\n'))
    print_string(s_print_symbol_s11)
    print_char(ord('\n'))

# Prints all allocated symbols.
def print_symbol_table() -> None:
    symbol_count = symbol_pointer // SYMBOL_LENGTH

    print_string(s_print_symbol_table_s1)
    print_char(ord('\n'))
    print_string(s_print_symbol_table_s2)
    print_i32(symbol_count - 1)
    print_char(ord('\n'))

    symbol = 1

    while symbol < symbol_count:
        print_symbol(symbol)
        symbol += 1

# -----------------------------------------------------------------------------
# Codegen
# -----------------------------------------------------------------------------

# CONSTANTS -------------------------------------------------------------------

TYPE_VOID = 0
TYPE_I32 = 1
TYPE_I64 = 2
TYPE_F32 = 3
TYPE_F64 = 4

SECTION_TYPE = 1
SECTION_IMPORT = 2
SECTION_FUNCTION = 3
SECTION_MEMORY = 5
SECTION_GLOBAL = 6
SECTION_EXPORT = 7
SECTION_CODE = 10
SECTION_DATA = 11
SECTION_CUSTOM = 0
SECTION_LOCALS = -1
SECTION_OUTPUT = -2

STORAGE_LOCAL = 0
STORAGE_GLOBAL = 1
STORAGE_STATIC_MEMORY = 2
STORAGE_STACK_MEMORY = 3

# STATE -----------------------------------------------------------------------

codegen_data_section_started = False
codegen_current_section = 0
codegen_current_function = NULL_SYMBOL
codegen_current_return_type = TYPE_VOID
codegen_control_depth = 0
codegen_loop_depth = 0

# APPEND TO BUFFERS -----------------------------------------------------------

def append_type_section(char: int) -> None:
    global codegen_type_buffer_ptr
    if codegen_type_buffer_ptr >= codegen_type_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)
    codegen_type_buffer[codegen_type_buffer_ptr] = char
    codegen_type_buffer_ptr += 1

def append_import_section(char: int) -> None:
    global codegen_import_buffer_ptr
    if codegen_import_buffer_ptr >= codegen_import_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)
    codegen_import_buffer[codegen_import_buffer_ptr] = char
    codegen_import_buffer_ptr += 1
    
def append_function_section(char: int) -> None:
    global codegen_function_buffer_ptr
    if codegen_function_buffer_ptr >= codegen_function_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)
    codegen_function_buffer[codegen_function_buffer_ptr] = char
    codegen_function_buffer_ptr += 1

def append_memory_section(char: int) -> None:
    global codegen_memory_buffer_ptr
    if codegen_memory_buffer_ptr >= codegen_memory_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)
    codegen_memory_buffer[codegen_memory_buffer_ptr] = char
    codegen_memory_buffer_ptr += 1

def append_global_section(char: int) -> None:
    global codegen_global_buffer_ptr
    if codegen_global_buffer_ptr >= codegen_global_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)
    codegen_global_buffer[codegen_global_buffer_ptr] = char
    codegen_global_buffer_ptr += 1

def append_export_section(char: int) -> None:
    global codegen_export_buffer_ptr
    if codegen_export_buffer_ptr >= codegen_export_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)
    codegen_export_buffer[codegen_export_buffer_ptr] = char
    codegen_export_buffer_ptr += 1

def append_code_section(char: int) -> None:
    global codegen_code_buffer_ptr
    if codegen_code_buffer_ptr >= codegen_code_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)
    codegen_code_buffer[codegen_code_buffer_ptr] = char
    codegen_code_buffer_ptr += 1

def append_data_section(char: int) -> None:
    global codegen_data_buffer_ptr
    if codegen_data_buffer_ptr >= codegen_data_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)
    codegen_data_buffer[codegen_data_buffer_ptr] = char
    codegen_data_buffer_ptr += 1

def append_locals_section(char: int) -> None:
    global codegen_locals_buffer_ptr
    if codegen_locals_buffer_ptr >= codegen_locals_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)
    codegen_locals_buffer[codegen_locals_buffer_ptr] = char
    codegen_locals_buffer_ptr += 1

def append_custom_section(char: int) -> None:
    global codegen_custom_buffer_ptr
    if codegen_custom_buffer_ptr >= codegen_custom_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)
    codegen_custom_buffer[codegen_custom_buffer_ptr] = char
    codegen_custom_buffer_ptr += 1

def reset_locals_buffer() -> None:
    global codegen_locals_buffer_ptr
    codegen_locals_buffer_ptr = 0

# Appends a byte to the final output buffer.
def append_output_section(char: int) -> None:
    global output_buffer_ptr

    if output_buffer_ptr >= output_buffer_length:
        runtime_error(s_codegen_buffers_out_of_memory)

    output_buffer[output_buffer_ptr] = char
    output_buffer_ptr += 1
    
# OUTPUT EMISSION -------------------------------------------------------------

# Changes the active output section.
def set_output_section(section: int) -> None:
    global codegen_current_section
    codegen_current_section = section

# Emits a single character into the active output buffer.
def emit(char: int) -> None:
    section = codegen_current_section

    if section == SECTION_TYPE:
        append_type_section(char)
    elif section == SECTION_IMPORT:
        append_import_section(char)
    elif section == SECTION_FUNCTION:
        append_function_section(char)
    elif section == SECTION_MEMORY:
        append_memory_section(char)
    elif section == SECTION_GLOBAL:
        append_global_section(char)
    elif section == SECTION_EXPORT:
        append_export_section(char)
    elif section == SECTION_CODE:
        append_code_section(char)
    elif section == SECTION_LOCALS:
        append_locals_section(char)
    elif section == SECTION_DATA:
        append_data_section(char)
    elif section == SECTION_CUSTOM:
        append_custom_section(char)
    elif section == SECTION_OUTPUT:
        append_output_section(char)
    else:
        runtime_error(s_Invalid_codegen_output_section)

# Emits a sequence of characters.
def emit_string(string: str) -> None:
    index = 0
    while index < len(string):
        emit(ord(string[index]))
        index += 1

# Emits the textual representation of an integer.
def emit_integer(number: int) -> None:
    if number < 0:
        emit(ord('-'))
        number = -number

    divisor = 1
    while number // divisor >= 10:
        divisor *= 10

    while divisor > 0:
        digit = (number // divisor) % 10
        emit(ord('0') + digit)
        divisor //= 10

# Decimal formatting uses the same three digit buffers as compiler.0.1.wal.
# Write number * 2^exponent as decimal digits, least significant first.
def make_digits(number: int, exponent: int, base: int) -> int:
    length = 0
    while number > 0:
        scratch[base + length] = number % 10
        number //= 10
        length += 1

    # For negative powers, multiply by five and move the decimal point later.
    while exponent != 0:
        factor = 1
        if exponent < 0:
            while exponent < 0 and factor < 10000000:
                factor *= 5
                exponent += 1
        else:
            while exponent > 0 and factor < 10000000:
                factor *= 2
                exponent -= 1

        carry = 0
        index = 0
        while index < length:
            product = scratch[base + index] * factor + carry
            scratch[base + index] = product % 10
            carry = product // 10
            index += 1
        while carry > 0:
            scratch[base + length] = carry % 10
            carry //= 10
            length += 1
    return length

def digit_at(base: int, length: int, index: int) -> int:
    if index < 0 or index >= length:
        return 0
    return scratch[base + index]

def has_remainder(base: int, count: int) -> bool:
    while count > 0:
        count -= 1
        if scratch[base + count] != 0:
            return True
    return False

# Emit the shortest round-tripping decimal without exponent notation.
def emit_floating(number: float) -> None:
    # NaN and infinities have no decimal literal in WAL.
    if number - number != 0.0:
        runtime_error(s_invalid_floating_point_constant_evaluation)
    if copysign(1.0, number) < 0.0:
        emit(ord('-'))
        number = -number
    if number == 0.0:
        emit(ord('0'))
        emit(ord('.'))
        emit(ord('0'))
        return

    # Recover the significand by exact powers of two. In WAL, float_bits
    # reads these fields directly from the f64 in memory.
    exponent = 0
    while number >= 2.0:
        number *= 0.5
        exponent += 1
    while number < 1.0 and exponent > -1022:
        number *= 2.0
        exponent -= 1
    mantissa = int(number * 4503599627370496.0)
    lower_step = 2
    if exponent > -1022 and mantissa == 1 << 52:
        lower_step = 1
    even = (mantissa & 1) == 0
    exponent -= 54
    scale = 0
    if exponent < 0:
        scale = -exponent

    # Determine which decimal prefixes round back to this value.
    low_len = make_digits(4 * mantissa - lower_step, exponent, LOWER_DIGITS)
    length = make_digits(4 * mantissa, exponent, VALUE_DIGITS)
    high_len = make_digits(4 * mantissa + 2, exponent, UPPER_DIGITS)
    index = length
    low_gap = 0
    high_gap = 0
    while index >= 0:
        digit = digit_at(VALUE_DIGITS, length, index)
        low_gap = low_gap * 10 + digit - digit_at(LOWER_DIGITS, low_len, index)
        high_gap = high_gap * 10 + digit_at(UPPER_DIGITS, high_len, index) - digit
        down = low_gap > 0 or (even and not has_remainder(LOWER_DIGITS, index))
        up = high_gap > 1 or (high_gap == 1 and (even or has_remainder(UPPER_DIGITS, index)))
        if down or up:
            break
        index -= 1

    # When both choices are valid, round to nearest with ties to even.
    next_digit = digit_at(VALUE_DIGITS, length, index - 1)
    nearest_up = next_digit > 5 or (next_digit == 5 and
                  ((digit & 1) != 0 or has_remainder(VALUE_DIGITS, index - 1)))
    if up and (not down or nearest_up):
        carry_index = index
        while carry_index < length and scratch[VALUE_DIGITS + carry_index] == 9:
            scratch[VALUE_DIGITS + carry_index] = 0
            carry_index += 1
        if carry_index == length:
            scratch[VALUE_DIGITS + length] = 1
            length += 1
        else:
            scratch[VALUE_DIGITS + carry_index] += 1
    while index < length and scratch[VALUE_DIGITS + index] == 0:
        index += 1

    position = length - 1
    if position < scale:
        position = scale
    while position >= scale:
        if position < index:
            emit(ord('0'))
        else:
            emit(ord('0') + digit_at(VALUE_DIGITS, length, position))
        position -= 1
    emit(ord('.'))
    if position < index:
        emit(ord('0'))
    while position >= index:
        emit(ord('0') + digit_at(VALUE_DIGITS, length, position))
        position -= 1

# Emits the original source text associated with a lexer token.
def emit_token(token: int) -> None:
    start = get_token_start(token)
    length = get_token_length(token)

    index = 0
    while index < length:
        emit(source_buffer[start + index])
        index += 1

# Emits a newline character.
def emit_newline() -> None:
    emit(10)

# Emits a space character.
def emit_space() -> None:
    emit(32)

# Emits a single hexadecimal digit.
def emit_hex_digit(value: int) -> None:
    if value < 10:
        emit(ord('0') + value)
    else:
        emit(ord('A') + value - 10)

# Emits a byte as two hexadecimal digits.
def emit_hex_byte(value: int) -> None:
    emit_string(s_hex_)
    emit_hex_digit((value >> 4) & 0x0F)
    emit_hex_digit(value & 0x0F)

# TYPE MANAGEMENT -------------------------------------------------------------

def get_integer_literal_type(token: int, negative: bool = False) -> int:
    value = token_to_integer(token, negative)
    if value < -2147483648 or value > 2147483647:
        return TYPE_I64
    return TYPE_I32

# The sign is a separate token. Do not parse the magnitude of INT64_MIN alone.
def is_negative_integer_literal(node: int) -> bool:
    operand = get_node_b(node)
    return (get_token_type(get_node_a(node)) == op_sub and
            get_node_type(operand) == NODE_LITERAL and
            get_token_type(get_node_a(operand)) == other_unsigned_integer)

def get_dereference_type(node: int) -> int:
    # TODO for 0.3: Resolve the pointed-to type and reject non-pointer operands.
    runtime_error(s_dereference)
    return TYPE_VOID

# Converts an AST type node into a WebAssembly value type.
def get_wasm_type(type_node: int) -> int:
    if get_node_type(type_node) == NODE_POINTER:
        return TYPE_I32
    if get_node_type(type_node) != NODE_TYPE:
        codegen_error(type_node, s_unsupported_type)
    if get_node_flags(type_node) & FLAG_CHAR:
        return TYPE_I32
    type_token = get_node_a(type_node)
    token_start = get_token_start(type_token)
    token_length = get_token_length(type_token)
    
    if equals4(token_start, token_length, ord('v'), ord('o'), ord('i'), ord('d')):
        return TYPE_VOID
    elif equals5(token_start, token_length, ord('f'), ord('l'), ord('o'), ord('a'), ord('t')):
        return TYPE_F32
    elif equals6(token_start, token_length, ord('d'), ord('o'), ord('u'), ord('b'), ord('l'), ord('e')):
        return TYPE_F64
    elif equals3(token_start, token_length, ord('i'), ord('n'), ord('t')):
        return TYPE_I32
    elif equals4(token_start, token_length, ord('l'), ord('o'), ord('n'), ord('g')):
        return TYPE_I64
    codegen_error(type_node, s_unsupported_type)

# Returns the WebAssembly type associated with a variable or parameter symbol.
def get_symbol_wasm_type(symbol: int) -> int:
    type_node = get_symbol_type(symbol)
    return get_wasm_type(type_node)

# Returns the WebAssembly return type of a function symbol.
def get_function_return_type(symbol: int) -> int:
    signature_node = get_symbol_type(symbol)
    type_node = get_node_a(signature_node)
    return get_wasm_type(type_node)

# Determines the resulting WebAssembly type of an expression.
def get_expression_type(node: int) -> int:
    if node == NULL_NODE:
        return TYPE_VOID
    node_type = get_node_type(node)

    if node_type == NODE_LITERAL:
        return get_literal_type(node)
    elif node_type == NODE_IDENTIFIER:
        symbol = get_bound_symbol(node)
        if symbol == NULL_SYMBOL or get_symbol_kind(symbol) == SYMBOL_FUNCTION:
            codegen_error(node, s_invalid_symbol_access)
        if get_node_type(get_symbol_type(symbol)) == NODE_ARRAY:
            return TYPE_I32 # Linear memory address.
        return get_symbol_wasm_type(symbol)
    elif node_type == NODE_INDEX:
        base = get_node_a(node)
        if get_node_type(base) == NODE_LITERAL and get_token_type(get_node_a(base)) == other_string_literal:
            return TYPE_I32 # Zero-extended byte.
        element_type = get_indexed_type(node)
        if get_node_type(element_type) == NODE_ARRAY:
            return TYPE_I32
        return get_wasm_type(element_type)
    elif node_type == NODE_BINARY:
        operator = get_token_type(get_node_a(node))

        left = get_node_b(node)
        right = get_node_c(node)

        if operator == op_eq or \
           operator == op_neq or \
           operator == op_lt or \
           operator == op_gt or \
           operator == op_lte or \
           operator == op_gte or \
           operator == op_logical_and or \
           operator == op_logical_or:
            return TYPE_I32

        left_type = get_expression_type(left)
        right_type = get_expression_type(right)

        if operator == op_shl or operator == op_shr:
            validate_shift_operands(node, left_type, right_type)
            return left_type

        return get_common_type(left_type, right_type, node)
    elif node_type == NODE_UNARY:
        operator = get_token_type(get_node_a(node))
        operand = get_node_b(node)

        if operator == op_logical_not or operator == op_bitwise_and:
            return TYPE_I32
        if operator == op_mul:
            return get_dereference_type(node)
        if is_negative_integer_literal(node):
            return get_integer_literal_type(get_node_a(operand), True)

        operand_type = get_expression_type(operand)
        if operator == op_bitwise_not and not is_integer_type(operand_type):
            codegen_error(node, s_invalid_operator)
        return operand_type
    elif node_type == NODE_ASSIGNMENT:
        destination = get_node_a(node)
        return get_expression_type(destination)
    elif node_type == NODE_CALL:
        symbol = get_bound_symbol(node)
        if symbol == NULL_SYMBOL:
            codegen_error(node, s_invalid_function_call)
        return get_function_return_type(symbol)

    codegen_error(node, s_unsupported_type)

# Determines the WebAssembly type of a literal.
def get_literal_type(node: int) -> int:
    token = get_node_a(node)
    token_type = get_token_type(token)

    if token_type == other_unsigned_integer or token_type == other_signed_integer:
        return get_integer_literal_type(token)
    elif token_type == other_decimal:
        return TYPE_F64
    elif token_type == other_character_literal:
        return TYPE_I32
    elif token_type == other_string_literal:
        return TYPE_I32

    codegen_error(node, s_unsupported_type)

# Determines the common operand type of a binary expression.
def get_common_type(left_type: int, right_type: int, node: int) -> int:
    if left_type < TYPE_I32 or left_type > TYPE_F64:
        codegen_error(node, s_unsupported_type)
    if right_type < TYPE_I32 or right_type > TYPE_F64:
        codegen_error(node, s_unsupported_type)

    if left_type > right_type:
        return left_type

    return right_type

# Determines whether a WebAssembly type is an integer type.
def is_integer_type(type_id: int) -> bool:
    return type_id == TYPE_I32 or type_id == TYPE_I64

# Determines whether a WebAssembly type is a floating-point type.
def is_floating_type(type_id: int) -> bool:
    return type_id == TYPE_F32 or type_id == TYPE_F64

# Emits the textual representation of a WebAssembly value type.
def emit_type(type_id: int) -> None:
    if type_id == TYPE_VOID:
        emit_string(s_void)
    elif type_id == TYPE_I32:
        emit_string(s_i32)
    elif type_id == TYPE_I64:
        emit_string(s_i64)
    elif type_id == TYPE_F32:
        emit_string(s_f32)
    elif type_id == TYPE_F64:
        emit_string(s_f64)
    else:
        runtime_error(s_unsupported_type)

# Generates instructions to convert a value between WebAssembly types.
def generate_conversion(source_type: int, target_type: int, node: int) -> None:
    if source_type < TYPE_I32 or source_type > TYPE_F64:
        codegen_error(node, s_unsupported_type)
    if target_type < TYPE_I32 or target_type > TYPE_F64:
        codegen_error(node, s_unsupported_type)

    if source_type == target_type:
        return

    if target_type == TYPE_I32:
        if source_type == TYPE_I64:
            wal_instruction(TYPE_I32, s_wrap_i64)
        elif source_type == TYPE_F32:
            wal_instruction(TYPE_I32, s_trunc_f32_s)
        elif source_type == TYPE_F64:
            wal_instruction(TYPE_I32, s_trunc_f64_s)
    elif target_type == TYPE_I64:
        if source_type == TYPE_I32:
            wal_instruction(TYPE_I64, s_extend_i32_s)
        elif source_type == TYPE_F32:
            wal_instruction(TYPE_I64, s_trunc_f32_s)
        elif source_type == TYPE_F64:
            wal_instruction(TYPE_I64, s_trunc_f64_s)
    elif target_type == TYPE_F32:
        if source_type == TYPE_I32:
            wal_instruction(TYPE_F32, s_convert_i32_s)
        elif source_type == TYPE_I64:
            wal_instruction(TYPE_F32, s_convert_i64_s)
        elif source_type == TYPE_F64:
            wal_instruction(TYPE_F32, s_demote_f64)
    elif target_type == TYPE_F64:
        if source_type == TYPE_I32:
            wal_instruction(TYPE_F64, s_convert_i32_s)
        elif source_type == TYPE_I64:
            wal_instruction(TYPE_F64, s_convert_i64_s)
        elif source_type == TYPE_F32:
            wal_instruction(TYPE_F64, s_promote_f32)

# Returns the size of a WebAssembly numeric type in bytes.
def get_type_size(type_id: int) -> int:
    if type_id == TYPE_I32 or type_id == TYPE_F32:
        return 4
    elif type_id == TYPE_I64 or type_id == TYPE_F64:
        return 8
    runtime_error(s_unsupported_type)

# Returns the natural WebAssembly alignment exponent of a type.
def get_type_alignment(type_id: int) -> int:
    if type_id == TYPE_I32 or type_id == TYPE_F32:
        return 2
    elif type_id == TYPE_I64 or type_id == TYPE_F64:
        return 3
    runtime_error(s_unsupported_type)

# WAL INSTRUCTIONS ------------------------------------------------------------

# Emits an instruction without operands.
def wal_simple_instruction(instruction: str) -> None:
    emit_string(instruction)
    emit_newline()

# Emits an instruction with an unsigned integer operand.
def wal_index_instruction(instruction: str, index: int) -> None:
    emit_string(instruction)
    emit_space()
    emit_string(s_uleb_)
    emit_integer(index)
    emit_newline()

# Emits a structured control instruction with an optional label.
def wal_control_instruction(instruction: str, type_id: int, label: str = "", depth: int = 0) -> None:
    emit_string(instruction)
    emit_space()

    if type_id == TYPE_VOID:
        emit_string(s_NO_RETURN)
    else:
        emit_type(type_id)

    if label != "":
        emit_space()
        wal_label_definition(label, depth)

    emit_newline()

# Emits a typed WebAssembly instruction.
def wal_instruction(type_id: int, instruction: str) -> None:
    emit_type(type_id)
    emit(ord('.'))
    emit_string(instruction)
    emit_newline()

# Emits an integer constant instruction.
def wal_const_integer(type_id: int, value: int) -> None:
    if not is_integer_type(type_id):
        runtime_error(s_unsupported_type)

    # Assembler 1.5 accepts only signed 32-bit operands after sleb.
    if type_id == TYPE_I64 and (value < -2147483648 or value > 2147483647):
        wal_const_integer(TYPE_I64, value >> 32)
        wal_const_integer(TYPE_I64, 32)
        wal_instruction(TYPE_I64, s_shl)
        wal_const_integer(TYPE_I32, signed_integer(value, TYPE_I32))
        wal_instruction(TYPE_I64, s_extend_i32_u)
        wal_instruction(TYPE_I64, s_or)
        return

    emit_type(type_id)
    emit_string(s__dot_const_sleb_)
    emit_integer(value)
    emit_newline()

# Emits a floating-point constant instruction.
def wal_const_floating(type_id: int, value: float) -> None:
    if not is_floating_type(type_id):
        runtime_error(s_unsupported_type)

    emit_type(type_id)
    emit_string(s__dot_const_)

    if type_id == TYPE_F32:
        emit_string(s_float32_)
    elif type_id == TYPE_F64:
        emit_string(s_float64_)

    emit_floating(value)
    emit_newline()

# Emits the original name of a symbol.
def emit_symbol_name(symbol: int) -> None:
    emit_token(get_symbol_name(symbol))

# Emits a unique name for a local variable or parameter.
def emit_local_name(symbol: int) -> None:
    emit_symbol_name(symbol)
    emit(ord('_'))
    emit_integer(get_symbol_index(symbol))

# Emits an instruction to retrieve a local variable.
def wal_local_get(symbol: int) -> None:
    emit_string(s_local_dot_get_ds_)
    emit_local_name(symbol)
    emit_newline()

# Emits an instruction to store a local variable.
def wal_local_set(symbol: int) -> None:
    emit_string(s_local_dot_set_ds_)
    emit_local_name(symbol)
    emit_newline()

# Emits an instruction to store a local variable while preserving its value.
def wal_local_tee(symbol: int) -> None:
    emit_string(s_local_dot_tee_ds_)
    emit_local_name(symbol)
    emit_newline()

# Emits an instruction to retrieve a global variable.
def wal_global_get(symbol: int) -> None:
    if import_global_count != 0:
        wal_index_instruction(s_global_get, wasm_global_index(symbol))
        return
    emit_string(s_global_dot_get_ds_gl_)
    emit_symbol_name(symbol)
    emit_newline()

# Emits an instruction to store a global variable.
def wal_global_set(symbol: int) -> None:
    if import_global_count != 0:
        wal_index_instruction(s_global_set, wasm_global_index(symbol))
        return
    emit_string(s_global_dot_set_ds_gl_)
    emit_symbol_name(symbol)
    emit_newline()

# Emits a function call instruction.
def wal_call(symbol: int) -> None:
    emit_string(s_call_)
    wal_function_reference(symbol)
    emit_newline()

# Emits a function return instruction.
def wal_return() -> None:
    wal_simple_instruction(s_return)

# Emits an instruction to discard the top stack value.
def wal_drop() -> None:
    wal_simple_instruction(s_drop)

# Emits an instruction to load a value from linear memory.
def wal_load(type_id: int, alignment: int, offset: int) -> None:
    emit_type(type_id)
    emit_string(s__dot_load_uleb_)
    emit_integer(alignment)
    emit_string(s__uleb_)
    emit_integer(offset)
    emit_newline()

# Emits an instruction to store a value into linear memory.
def wal_store(type_id: int, alignment: int, offset: int) -> None:
    emit_type(type_id)
    emit_string(s__dot_store_uleb_)
    emit_integer(alignment)
    emit_string(s__uleb_)
    emit_integer(offset)
    emit_newline()

# Emits a control-flow label definition.
def wal_label_definition(name: str, depth: int) -> None:
    emit(ord('@'))
    emit_string(name)
    emit_string(s__s)
    emit_integer(depth)

# Emits a control-flow label reference.
def wal_label_reference(name: str, depth: int) -> None:
    emit(ord('^'))
    emit_string(name)
    emit_string(s__s)
    emit_integer(depth)

# Emits the beginning of a structured block.
def wal_block(type_id: int = TYPE_VOID, label: str = "", depth: int = 0) -> None:
    wal_control_instruction(s_block, type_id, label, depth)

# Emits the beginning of a structured loop.
def wal_loop(type_id: int = TYPE_VOID, label: str = "", depth: int = 0) -> None:
    wal_control_instruction(s_loop, type_id, label, depth)

# Emits the beginning of a conditional block.
def wal_if(type_id: int = TYPE_VOID) -> None:
    wal_control_instruction(s_if, type_id)

# Emits the alternative branch of a conditional block.
def wal_else() -> None:
    wal_simple_instruction(s_else)

# Emits an unconditional branch to a control-flow label.
def wal_br(label: str, depth: int) -> None:
    emit_string(s_br_)
    wal_label_reference(label, depth)
    emit_newline()

# Emits a conditional branch to a control-flow label.
def wal_br_if(label: str, depth: int) -> None:
    emit_string(s_br_if_)
    wal_label_reference(label, depth)
    emit_newline()

# Emits the end of a structured control block.
def wal_end() -> None:
    wal_simple_instruction(s_end)

# WAL SECTION MANAGEMENT ------------------------------------------------------

# Emits the WAL module header.
def wal_section_header() -> None:
    emit_string(s_SECTION_HEADER)
    emit_newline()

# Emits the beginning of a WAL section.
def wal_section_begin(section: int) -> None:
    set_output_section(section)

    emit_string(s_SECTION_)

    if section == SECTION_TYPE:
        emit_string(s_SECTION_TYPE)
    elif section == SECTION_IMPORT:
        emit_string(s_SECTION_IMPORT)
    elif section == SECTION_FUNCTION:
        emit_string(s_SECTION_FUNCTION)
    elif section == SECTION_MEMORY:
        emit_string(s_SECTION_MEMORY)
    elif section == SECTION_GLOBAL:
        emit_string(s_SECTION_GLOBAL)
    elif section == SECTION_EXPORT:
        emit_string(s_SECTION_EXPORT)
    elif section == SECTION_CODE:
        emit_string(s_SECTION_CODE)
    elif section == SECTION_DATA:
        emit_string(s_SECTION_DATA)
    elif section == SECTION_CUSTOM:
        emit_string(s_SECTION_CUSTOM)
    else:
        runtime_error(s_Invalid_codegen_output_section)

    emit_newline()

# Emits the end of a WAL section.
def wal_section_end() -> None:
    emit_string(s_SECTION_END)
    emit_newline()
    emit_newline()

    set_output_section(0)
    
# Emits a function type definition from a signature node.
def wal_define_type(signature: int) -> None:
    return_type = get_wasm_type(get_node_a(signature))
    current = get_node_b(signature)

    emit_string(s_define_type_FUNCTION_)

    if current == NULL_NODE:
        emit_string(s_void_space)
    else:
        while current != NULL_NODE:
            parameter = get_node_a(current)
            type_node = get_node_a(parameter)

            emit_type(get_wasm_type(type_node))
            current = get_node_b(current)
            emit_space()

    emit_string(s_right_arrow_)
    emit_type(return_type)
    emit_newline()

# Emits the symbolic reference to a function type.
def wal_type_reference(signature: int) -> None:
    return_type = get_wasm_type(get_node_a(signature))
    current = get_node_b(signature)

    emit_string(s_ds_t_)

    if current == NULL_NODE:
        emit_string(s_void_prefix)
    else:
        while current != NULL_NODE:
            parameter = get_node_a(current)
            type_node = get_node_a(parameter)

            emit_type(get_wasm_type(type_node))
            current = get_node_b(current)
            emit(ord('_'))

    emit_string(s__)
    emit_type(return_type)

# Emits an imported function definition.
def wal_define_import(symbol: int) -> None:
    if get_symbol_kind(symbol) == SYMBOL_GLOBAL:
        wal_define_global_import(symbol)
        return

    signature = get_symbol_type(symbol)

    emit_string(s_define_import_env_)
    emit_symbol_name(symbol)
    emit_string(s__FUNCTION_KIND_)
    wal_type_reference(signature)

    emit_newline()

# Emits a defined function entry.
def wal_define_function(symbol: int) -> None:
    signature = get_symbol_type(symbol)

    emit_string(s_define_function_)
    wal_type_reference(signature)
    emit_space()
    emit_symbol_name(symbol)

    emit_newline()

# Emits a global variable definition with an initial value.
def wal_define_global(symbol: int, integer: int, floating: float) -> None:
    flags = get_symbol_flags(symbol)
    type_id = get_symbol_wasm_type(symbol)

    emit_string(s_define_global_)

    if flags & FLAG_CONST:
        emit_string(s_IMMUTABLE_)
    else:
        emit_string(s_MUTABLE_)

    emit_symbol_name(symbol)
    emit_space()
    emit_type(type_id)
    emit_space()

    if is_integer_type(type_id):
        emit_integer(integer)
    elif is_floating_type(type_id):
        emit_floating(floating)

    emit_newline()

# Writes the WAL name used by direct calls and function exports.
def wal_function_reference(symbol: int) -> None:
    emit_string(s_ds_f_)
    if get_symbol_flags(symbol) & FLAG_IMPORT:
        emit_string(s_env_)
    emit_symbol_name(symbol)

# Emits an exported symbol definition.
def wal_define_export(symbol: int) -> None:
    kind = get_symbol_kind(symbol)
    if kind == SYMBOL_FUNCTION:
        emit_string(s_define_export_)
        emit_symbol_name(symbol)

        emit_string(s__FUNCTION_KIND_)
        wal_function_reference(symbol)

        emit_newline()
    elif kind == SYMBOL_GLOBAL:
        wal_define_global_export(symbol)
    else:
        codegen_error(get_symbol_declaration(symbol), s_unsupported_type)

# Imported globals precede the optional stack pointer and all defined scalars.
def wasm_global_index(symbol: int) -> int:
    index = get_symbol_index(symbol)
    if codegen_has_stack and not (get_symbol_flags(symbol) & FLAG_IMPORT):
        index += 1
    return index

# Assembler 1.5 supports COUNT and raw fields, but has no GLOBAL_KIND.
def wal_global_name(symbol: int) -> None:
    emit_string(s_uleb_)
    emit_integer(get_token_length(get_symbol_name(symbol)))
    emit_string(s_str_operand)
    emit_symbol_name(symbol)
    emit_string(s_global_kind)

def wal_define_global_import(symbol: int) -> None:
    emit_string(s_import_global)
    wal_global_name(symbol)
    emit_type(get_symbol_wasm_type(symbol))
    emit_space()
    if get_symbol_flags(symbol) & FLAG_CONST:
        emit_string(s_IMMUTABLE_)
    else:
        emit_string(s_MUTABLE_)
    emit_newline()

def wal_define_global_export(symbol: int) -> None:
    emit_string(s_export_global)
    wal_global_name(symbol)
    emit_string(s_uleb_)
    emit_integer(wasm_global_index(symbol))
    emit_newline()

# Emits a linear memory definition.
def wal_define_memory(minimum: int, maximum: int = -1, name: int = 0) -> None:
    if minimum < 0 or minimum > 65536:
        runtime_error(s_invalid_memory_size)
    if maximum != -1:
        if maximum < minimum or maximum > 65536:
            runtime_error(s_invalid_memory_size)

    emit_string(s_define_memory_)
    if maximum == -1:
        emit_string(s_0_)
        emit_integer(minimum)
    else:
        emit_string(s_1_)
        emit_integer(minimum)
        emit_space()
        emit_integer(maximum)

    emit_space()
    if name == 0:
        emit_string(s_memory)
    elif name == 1:
        emit_string(s_working)
    else:
        emit_string(s_mem)
        emit_integer(name)
    emit_newline()

# Emits the beginning of a function code definition.
def wal_define_code(symbol: int) -> None:
    signature = get_symbol_type(symbol)
    current = get_node_b(signature)

    emit_string(s_define_code)
    if current == NULL_NODE:
        emit_string(s__none)
    else:
        while current != NULL_NODE:
            parameter = get_node_a(current)
            parameter_symbol = get_bound_symbol(parameter)

            emit_space()
            emit_type(get_symbol_wasm_type(parameter_symbol))

            emit_space()
            emit_local_name(parameter_symbol)

            current = get_node_b(current)

    emit_newline()

# Emits the end of a function code definition.
def wal_code_end() -> None:
    emit_string(s_code_end)
    emit_newline()
    emit_newline()

# Emits the local variable declarations belonging to a function.
def wal_define_locals(function: int) -> None:
    function_scope = get_symbol_declaration(function)
    emit_string(s_define_locals)

    symbol = 1
    symbol_count = symbol_pointer // SYMBOL_LENGTH
    found_local = False
    while symbol < symbol_count:
        if get_symbol_kind(symbol) == SYMBOL_LOCAL:
            scope = get_symbol_scope(symbol)

            if is_scope_within(scope, function_scope) and get_symbol_storage(symbol) == STORAGE_LOCAL:
                emit_space()
                emit_type(get_symbol_wasm_type(symbol))

                emit_space()
                emit_local_name(symbol)

                found_local = True

        symbol += 1

    if codegen_has_arrays:
        emit_string(s__i32_0_address_i32_0_value_i32_i64_0_value_i64_f32_0_value_f32_f64_0_value_f64)
        found_local = True

    if codegen_frame_size:
        emit_string(s__i32_0_frame)
        found_local = True

    if not found_local:
        emit_string(s__none)
    emit_newline()

# SYMBOL ACCESS ---------------------------------------------------------------

# Generates an instruction to retrieve the value of a symbol.
def generate_symbol_get(symbol: int) -> None:
    kind = get_symbol_kind(symbol)

    if kind == SYMBOL_LOCAL or kind == SYMBOL_PARAMETER:
        wal_local_get(symbol)
    elif kind == SYMBOL_GLOBAL:
        wal_global_get(symbol)
    else:
        runtime_error(s_invalid_symbol_access)

# Generates an instruction to store a value in a symbol.
def generate_symbol_set(symbol: int) -> None:
    kind = get_symbol_kind(symbol)

    if kind == SYMBOL_LOCAL or kind == SYMBOL_PARAMETER:
        wal_local_set(symbol)
    elif kind == SYMBOL_GLOBAL:
        wal_global_set(symbol)
    else:
        runtime_error(s_invalid_symbol_access)

# PROGRAM GENERATION ----------------------------------------------------------

# Initializes codegen and generates the complete WAL module.
def codegen() -> None:
    global codegen_type_buffer_ptr, codegen_import_buffer_ptr, codegen_function_buffer_ptr, codegen_memory_buffer_ptr, codegen_global_buffer_ptr, codegen_export_buffer_ptr, codegen_code_buffer_ptr, codegen_data_buffer_ptr, codegen_custom_buffer_ptr, codegen_locals_buffer_ptr, output_buffer_ptr
    global codegen_current_function, codegen_current_return_type, codegen_loop_depth
    global codegen_data_section_started

    codegen_data_section_started = False
    codegen_type_buffer_ptr = 0
    codegen_import_buffer_ptr = 0
    codegen_function_buffer_ptr = 0
    codegen_memory_buffer_ptr = 0
    codegen_global_buffer_ptr = 0
    codegen_export_buffer_ptr = 0
    codegen_code_buffer_ptr = 0
    codegen_data_buffer_ptr = 0
    codegen_custom_buffer_ptr = 0
    codegen_locals_buffer_ptr = 0

    output_buffer_ptr = 0

    codegen_current_function = NULL_SYMBOL
    codegen_current_return_type = TYPE_VOID
    codegen_loop_depth = 0

    set_output_section(0)

    generate_program(root_node)

    assemble_output()

# Generates all sections belonging to the program.
def generate_program(node: int) -> None:
    allocate_array_storage()
    prepare_global_initializers(node)
    generate_type_section()
    generate_import_section()
    generate_function_section()
    generate_export_section()
    generate_code_section()
    generate_global_section()
    generate_data_section()
    generate_memory_section()

def prepare_global_initializers(program: int) -> None:
    # TODO for 0.3: After static arrays, reserve global strings before emitting the
    # stack base. Plan a startup function for non-constant initializers before
    # emitting signatures and functions. Keep declaration order and dependencies.
    # Reserve literal data for global char pointers here. Char arrays already
    # have their own storage and must not reserve a second copy of the string.
    return

# Determines whether two function signatures have equivalent types.
def compare_signatures(signature_a: int, signature_b: int) -> bool:
    return_a = get_wasm_type(get_node_a(signature_a))
    return_b = get_wasm_type(get_node_a(signature_b))

    if return_a != return_b:
        return False

    current_a = get_node_b(signature_a)
    current_b = get_node_b(signature_b)

    while current_a != NULL_NODE and current_b != NULL_NODE:
        parameter_a = get_node_a(current_a)
        parameter_b = get_node_a(current_b)

        type_a = get_wasm_type(get_node_a(parameter_a))
        type_b = get_wasm_type(get_node_a(parameter_b))

        if type_a != type_b:
            return False

        current_a = get_node_b(current_a)
        current_b = get_node_b(current_b)

    return current_a == NULL_NODE and current_b == NULL_NODE

# Determines whether a previous function has an equivalent signature.
def is_duplicate_signature(symbol: int) -> bool:
    signature = get_symbol_type(symbol)
    current = 1

    while current < symbol:
        if get_symbol_kind(current) == SYMBOL_FUNCTION:
            other_signature = get_symbol_type(current)

            if compare_signatures(signature, other_signature):
                return True

        current += 1

    return False

# Generates the module's function type definitions.
def generate_type_section() -> None:
    symbol = 1
    symbol_count = symbol_pointer // SYMBOL_LENGTH
    section_started = False

    while symbol < symbol_count:
        if get_symbol_kind(symbol) == SYMBOL_FUNCTION:
            if not is_duplicate_signature(symbol):

                if not section_started:
                    wal_section_begin(SECTION_TYPE)
                    section_started = True

                wal_define_type(get_symbol_type(symbol))

        symbol += 1

    if section_started:
        wal_section_end()

# Generates the module's imported function definitions.
def generate_import_section() -> None:
    symbol = 1
    symbol_count = symbol_pointer // SYMBOL_LENGTH
    section_started = False

    while symbol < symbol_count:
        kind = get_symbol_kind(symbol)
        if kind == SYMBOL_FUNCTION or kind == SYMBOL_GLOBAL:
            if get_symbol_flags(symbol) & FLAG_IMPORT:

                if not section_started:
                    wal_section_begin(SECTION_IMPORT)
                    section_started = True

                wal_define_import(symbol)

        symbol += 1

    if section_started:
        wal_section_end()

# Generates the module's defined function entries.
def generate_function_section() -> None:
    symbol = 1
    symbol_count = symbol_pointer // SYMBOL_LENGTH
    section_started = False

    while symbol < symbol_count:
        if get_symbol_kind(symbol) == SYMBOL_FUNCTION:
            if not (get_symbol_flags(symbol) & FLAG_IMPORT):

                if not section_started:
                    wal_section_begin(SECTION_FUNCTION)
                    section_started = True

                wal_define_function(symbol)

        symbol += 1

    if section_started:
        wal_section_end()

# Generates the module's linear memory definition.
def generate_memory_section() -> None:
    pages = (codegen_static_memory_ptr + 65535) // 65536
    if codegen_has_stack:
        pages = (((codegen_static_memory_ptr + 7) & ~7) + codegen_stack_size + 65535) // 65536
    if pages > 65536:
        codegen_error(codegen_largest_frame, s_invalid_memory_size)
    if pages == 0:
        pages = 1

    wal_section_begin(SECTION_MEMORY)
    wal_define_memory(pages)
    wal_section_end()

# Generates the module's global variable definitions.
def generate_global_section() -> None:
    symbol = 1
    symbol_count = symbol_pointer // SYMBOL_LENGTH
    section_started = False

    if codegen_has_stack:
        wal_section_begin(SECTION_GLOBAL)
        section_started = True
        emit_string(s_define_global_MUTABLE_0_stack_i32_)
        emit_integer((codegen_static_memory_ptr + 7) & ~7)
        emit_newline()

    while symbol < symbol_count:
        if (get_symbol_kind(symbol) == SYMBOL_GLOBAL and
                not (get_symbol_flags(symbol) & FLAG_IMPORT) and
                get_symbol_storage(symbol) == STORAGE_GLOBAL):

            if not section_started:
                wal_section_begin(SECTION_GLOBAL)
                section_started = True

            generate_global(get_symbol_declaration(symbol))

        symbol += 1

    if section_started:
        wal_section_end()

# Generates the module's exported symbol definitions.
def generate_export_section() -> None:
    symbol = 1
    symbol_count = symbol_pointer // SYMBOL_LENGTH
    section_started = False

    while symbol < symbol_count:
        if get_symbol_flags(symbol) & FLAG_EXPORT:

            if not section_started:
                wal_section_begin(SECTION_EXPORT)
                section_started = True

            wal_define_export(symbol)

        symbol += 1

    if section_started:
        wal_section_end()

# Generates the module's function bodies.
def generate_code_section() -> None:
    symbol = 1
    symbol_count = symbol_pointer // SYMBOL_LENGTH
    section_started = False

    while symbol < symbol_count:
        if get_symbol_kind(symbol) == SYMBOL_FUNCTION:
            if not (get_symbol_flags(symbol) & FLAG_IMPORT):

                if not section_started:
                    wal_section_begin(SECTION_CODE)
                    section_started = True

                declaration = get_symbol_declaration(symbol)

                generate_function(declaration)

        symbol += 1

    if section_started:
        wal_section_end()

# Finalizes the module's data section.
def generate_data_section() -> None:
    global codegen_data_section_started

    if codegen_data_section_started:
        set_output_section(SECTION_DATA)
        wal_section_end()

        codegen_data_section_started = False

# DECLARATION GENERATION ------------------------------------------------------

# Generates the complete body of a function.
def generate_function(node: int) -> None:
    global codegen_current_function, codegen_current_return_type, codegen_loop_depth

    symbol = get_bound_symbol(node)
    body = get_node_c(node)

    codegen_current_function = symbol
    codegen_current_return_type = get_function_return_type(symbol)
    codegen_loop_depth = 0

    allocate_stack_frame(node)
    wal_define_code(symbol)
    wal_define_locals(symbol)

    if body == NULL_NODE:
        codegen_error(node, s_missing_function_body)

    if codegen_frame_size:
        if import_global_count:
            wal_index_instruction(s_global_get, import_global_count)
        else:
            wal_simple_instruction(s_global_dot_get_ds_gl_0_stack)
        wal_simple_instruction(s_local_dot_set_ds_0_frame)

        # Trap before the frame can wrap around or extend beyond linear memory.
        wal_frame_pointer_get()
        wal_const_integer(TYPE_I32, -codegen_frame_size)
        wal_instruction(TYPE_I32, s_ge_u)
        wal_if()
        wal_simple_instruction(s_unreachable)
        wal_end()

        wal_frame_pointer_get()
        wal_const_integer(TYPE_I32, codegen_frame_size - 1)
        wal_instruction(TYPE_I32, s_add)
        wal_const_integer(TYPE_I32, 16)
        wal_instruction(TYPE_I32, s_shr_u)
        wal_simple_instruction(s_memory_dot_size_uleb_0)
        wal_instruction(TYPE_I32, s_ge_u)
        wal_if()
        wal_simple_instruction(s_unreachable)
        wal_end()

        wal_frame_pointer_get()
        wal_const_integer(TYPE_I32, codegen_frame_size)
        wal_instruction(TYPE_I32, s_add)
        wal_set_stack()

    generate_block(body)

    wal_restore_frame()
    # Wasm validates fallthrough even when both branches of a final if return.
    if codegen_current_return_type != TYPE_VOID:
        wal_simple_instruction(s_unreachable)
    wal_code_end()

    codegen_current_function = NULL_SYMBOL
    codegen_current_return_type = TYPE_VOID

# Generates a local variable's initialization.
def generate_variable(node: int) -> None:
    symbol = get_bound_symbol(node)
    initializer = get_node_c(node)
    if get_symbol_storage(symbol) == STORAGE_STACK_MEMORY:
        if get_dynamic_array_bound(node) != NULL_NODE:
            generate_dynamic_array_allocation(node)
        if initializer != NULL_NODE:
            generate_array_initializer(node)
        return

    if initializer == NULL_NODE:
        return

    type_node = get_symbol_type(symbol)
    if get_node_type(type_node) == NODE_POINTER and get_node_type(initializer) == NODE_LITERAL:
        token = get_node_a(initializer)
        if get_token_type(token) == other_string_literal:
            address = get_char_pointer_address(node, token)
            wal_const_integer(TYPE_I32, address)
            generate_symbol_set(symbol)
            return

    source_type = get_expression_type(initializer)
    target_type = get_symbol_wasm_type(symbol)

    generate_expression(initializer)
    generate_conversion(source_type, target_type, initializer)
    generate_symbol_set(symbol)

def get_char_pointer_address(declaration: int, token: int) -> int:
    # TODO for 0.3: For char *a = "a", verify the pointee is char. Return the address
    # of the zero-terminated literal, using generate_string_literal for locals
    # and the address saved by prepare_global_initializers for globals.
    # For later a[i] support, get_indexed_type must follow NODE_POINTER
    # and generate_index_address must load the pointer value as the base.
    runtime_error(s_char_pointer)
    return 0

def get_global_string_address(node: int) -> int:
    # TODO for 0.3: Return the address reserved for this declaration's string literal.
    runtime_error(s_global_string)
    return 0

def generate_runtime_global(node: int) -> None:
    # TODO for 0.3: Emit the typed default for a global assigned at startup.
    # Reject initializers that require writing an immutable global.
    runtime_error(s_runtime_initializer)

# Generates a global variable and its initializer.
def generate_global(node: int) -> None:
    symbol = get_bound_symbol(node)
    initializer = get_node_c(node)
    type_id = get_symbol_wasm_type(symbol)

    # Match WAL's separate i64 and f64 arguments. Only one is emitted.
    integer = 0
    floating = 0.0
    if initializer != NULL_NODE:
        kind = get_node_type(initializer)
        if kind == NODE_CALL:
            generate_runtime_global(node)
            return
        if kind == NODE_LITERAL and get_token_type(get_node_a(initializer)) == other_string_literal:
            if get_node_type(get_symbol_type(symbol)) == NODE_POINTER:
                integer = get_char_pointer_address(node, get_node_a(initializer))
            else:
                integer = get_global_string_address(node)
        elif is_integer_type(type_id):
            integer = constant_integer_as(initializer, type_id)
        elif is_floating_type(type_id):
            floating = constant_float_as(initializer, type_id)
        else:
            codegen_error(node, s_unsupported_type)

    wal_define_global(symbol, integer, floating)

# Match i64.div_s, which truncates toward zero.
def divide_integer(left: int, right: int, node: int) -> int:
    if right == 0:
        codegen_error(node, s_division_by_zero)
    if left == -(1 << 63) and right == -1:
        codegen_error(node, s_invalid_constant_expression)
    negative = (left < 0) != (right < 0)
    if left < 0:
        left = -left
    if right < 0:
        right = -right
    result = left // right
    if negative:
        return -result
    return result

# Keep the low bits and interpret them as a signed Wasm integer.
def signed_integer(value: int, type_id: int) -> int:
    if type_id == TYPE_I32:
        return (value & 0x7FFFFFFF) - (value & 0x80000000)
    return (value & 0x7FFFFFFFFFFFFFFF) - (value & 0x8000000000000000)

# Match f32.demote_f64, including ties to even and subnormal values.
def round_float(value: float, type_id: int, node: int) -> float:
    if value - value != 0.0:
        codegen_error(node, s_invalid_floating_point_constant_evaluation)
    if type_id == TYPE_F64 or value == 0.0:
        return value
    magnitude = copysign(value, 1.0)
    step = 1.0
    exponent = 0
    while magnitude >= 2.0:
        magnitude *= 0.5
        step *= 2.0
        exponent += 1
    while magnitude < 1.0 and exponent > -126:
        magnitude *= 2.0
        step *= 0.5
        exponent -= 1
    scaled = magnitude * 8388608.0
    bits = int(scaled)
    fraction = scaled - bits
    if fraction > 0.5 or (fraction == 0.5 and bits & 1):
        bits += 1
    if exponent > 127 or (exponent == 127 and bits == 16777216):
        codegen_error(node, s_invalid_floating_point_constant_evaluation)
    return copysign(step * (bits / 8388608.0), value)

# Mark declarations on the evaluation stack to detect constant cycles.
def enter_constant(node: int) -> int:
    symbol = get_bound_symbol(node)
    flags = get_symbol_flags(symbol)
    initializer = get_node_c(get_symbol_declaration(symbol))
    if not (flags & FLAG_CONST) or flags & FLAG_IMPORT or initializer == NULL_NODE:
        codegen_error(node, s_invalid_constant_expression)
    address = get_symbol_address(symbol) + SYMBOL_EVALUATING_OFFSET
    if symbol_buffer[address]:
        codegen_error(node, s_constant_cycle)
    symbol_buffer[address] = 1
    return initializer

def leave_constant(node: int) -> None:
    symbol_buffer[get_symbol_address(get_bound_symbol(node)) + SYMBOL_EVALUATING_OFFSET] = 0

def constant_truth(node: int) -> int:
    if is_floating_type(get_expression_type(node)):
        return int(evaluate_constant_expression_float(node) != 0.0)
    return int(evaluate_constant_expression_int(node) != 0)

# Convert only after evaluating the expression at its own width.
def constant_integer_as(node: int, target: int) -> int:
    if is_floating_type(get_expression_type(node)):
        value = evaluate_constant_expression_float(node)
        # Check the truncation range before i32.trunc_f64_s or i64.trunc_f64_s.
        if target == TYPE_I32 and (value <= -2147483649.0 or value >= 2147483648.0):
            codegen_error(node, s_const_range)
        if target == TYPE_I64 and (value < -9223372036854775808.0 or value >= 9223372036854775808.0):
            codegen_error(node, s_const_range)
        return int(value)
    return signed_integer(evaluate_constant_expression_int(node), target)

def constant_float_as(node: int, target: int) -> float:
    return round_float(evaluate_constant_expression_float(node), target, node)

def compare_float_constants(node: int, operator: int, type_id: int) -> int:
    left = constant_float_as(get_node_b(node), type_id)
    right = constant_float_as(get_node_c(node), type_id)
    if operator == op_eq:
        return int(left == right)
    if operator == op_neq:
        return int(left != right)
    if operator == op_lt:
        return int(left < right)
    if operator == op_gt:
        return int(left > right)
    if operator == op_lte:
        return int(left <= right)
    if operator == op_gte:
        return int(left >= right)
    codegen_error(node, s_invalid_operator)
    return 0

def evaluate_constant_expression_int(node: int) -> int:
    node_type = get_node_type(node)
    type_id = get_expression_type(node)
    if is_floating_type(type_id):
        return constant_integer_as(node, TYPE_I64)
    if node_type == NODE_IDENTIFIER:
        initializer = enter_constant(node)
        value = constant_integer_as(initializer, type_id)
        leave_constant(node)
        return value
    if node_type == NODE_LITERAL:
        token = get_node_a(node)
        token_type = get_token_type(token)
        if token_type == other_signed_integer or token_type == other_unsigned_integer:
            return token_to_integer(token)
        if token_type == other_character_literal:
            return token_to_character(token)
    elif node_type == NODE_UNARY:
        operator = get_token_type(get_node_a(node))
        operand = get_node_b(node)
        if is_negative_integer_literal(node):
            return token_to_integer(get_node_a(operand), True)
        if operator == op_logical_not:
            return 1 - constant_truth(operand)
        value = evaluate_constant_expression_int(operand)
        if operator == op_add:
            return value
        if operator == op_sub:
            return signed_integer(-value, type_id)
        if operator == op_bitwise_not:
            return signed_integer(~value, type_id)
    elif node_type == NODE_BINARY:
        operator = get_token_type(get_node_a(node))
        a = get_node_b(node)
        b = get_node_c(node)
        if operator == op_logical_and:
            if not constant_truth(a):
                return 0
            return constant_truth(b)
        if operator == op_logical_or:
            if constant_truth(a):
                return 1
            return constant_truth(b)

        # Comparisons return i32, but the comparison itself uses the common type.
        if operator == op_shl or operator == op_shr:
            common = type_id
        else:
            common = get_common_type(get_expression_type(a), get_expression_type(b), node)
        if is_floating_type(common):
            return compare_float_constants(node, operator, common)

        left = evaluate_constant_expression_int(a)
        right = evaluate_constant_expression_int(b)
        if operator == op_add:
            return signed_integer(left + right, common)
        if operator == op_sub:
            return signed_integer(left - right, common)
        if operator == op_mul:
            return signed_integer(left * right, common)
        if operator == op_div:
            if common == TYPE_I32 and left == -2147483648 and right == -1:
                codegen_error(node, s_invalid_constant_expression)
            return divide_integer(left, right, b)
        if operator == op_mod:
            if right == -1:
                return 0
            return left - divide_integer(left, right, b) * right
        if operator == op_shl or operator == op_shr:
            right &= get_type_size(common) * 8 - 1
            if operator == op_shl:
                return signed_integer(left << right, common)
            return left >> right
        if operator == op_bitwise_and:
            return left & right
        if operator == op_bitwise_or:
            return left | right
        if operator == op_bitwise_xor:
            return left ^ right
        if operator == op_eq:
            return int(left == right)
        if operator == op_neq:
            return int(left != right)
        if operator == op_lt:
            return int(left < right)
        if operator == op_gt:
            return int(left > right)
        if operator == op_lte:
            return int(left <= right)
        if operator == op_gte:
            return int(left >= right)
    codegen_error(node, s_invalid_constant_expression)
    return 0

def evaluate_constant_expression_float(node: int) -> float:
    type_id = get_expression_type(node)
    if is_integer_type(type_id):
        return float(evaluate_constant_expression_int(node))
    node_type = get_node_type(node)
    if node_type == NODE_IDENTIFIER:
        initializer = enter_constant(node)
        value = constant_float_as(initializer, type_id)
        leave_constant(node)
        return value
    if node_type == NODE_LITERAL:
        return token_to_floating(get_node_a(node))
    if node_type == NODE_BINARY:
        operator = get_token_type(get_node_a(node))
        left = constant_float_as(get_node_b(node), type_id)
        right = constant_float_as(get_node_c(node), type_id)
        if operator == op_add:
            value = left + right
        elif operator == op_sub:
            value = left - right
        elif operator == op_mul:
            value = left * right
        elif operator == op_div:
            if right == 0.0:
                codegen_error(get_node_c(node), s_division_by_zero)
            value = left / right
        else:
            codegen_error(node, s_invalid_floating_point_constant_evaluation)
        return round_float(value, type_id, node)
    if node_type == NODE_UNARY:
        operator = get_token_type(get_node_a(node))
        value = evaluate_constant_expression_float(get_node_b(node))
        if operator == op_add:
            return value
        if operator == op_sub:
            return -value
    codegen_error(node, s_invalid_constant_expression)
    return 0.0

# STATEMENT GENERATION --------------------------------------------------------

# Generates all statements contained within a block.
def generate_block(node: int) -> None:
    current = get_node_a(node)

    while current != NULL_NODE:
        generate_statement(get_node_a(current))
        current = get_node_b(current)

# Determines and generates the specified statement.
def generate_statement(node: int) -> None:
    if node == NULL_NODE:
        return

    type_id = get_node_type(node)

    if type_id == NODE_BLOCK:
        generate_block(node)
    elif type_id == NODE_VARIABLE:
        generate_variable(node)
    elif type_id == NODE_IF:
        generate_if(node)
    elif type_id == NODE_WHILE:
        generate_while(node)
    elif type_id == NODE_RETURN:
        generate_return(node)
    elif type_id == NODE_BREAK:
        generate_break(node)
    elif type_id == NODE_CONTINUE:
        generate_continue(node)
    else:
        generate_expression_statement(node)

# Generates a break statement.
def generate_break(node: int) -> None:
    if codegen_loop_depth == 0:
        codegen_error(node, s_break_outside_loop)
    wal_br(s_break, codegen_loop_depth)

# Generates a continue statement.
def generate_continue(node: int) -> None:
    if codegen_loop_depth == 0:
        codegen_error(node, s_continue_outside_loop)
    wal_br(s_continue, codegen_loop_depth)

# Generates an if statement and its optional else branch.
def generate_if(node: int) -> None:
    condition = get_node_a(node)
    then_branch = get_node_b(node)
    else_branch = get_node_c(node)

    generate_condition(condition)
    wal_if(TYPE_VOID)
    generate_statement(then_branch)

    if else_branch != NULL_NODE:
        wal_else()
        generate_statement(else_branch)

    wal_end()

# Generates a while loop and its condition.
def generate_while(node: int) -> None:
    global codegen_loop_depth

    condition = get_node_a(node)
    body = get_node_b(node)

    codegen_loop_depth += 1

    wal_block(TYPE_VOID, "break", codegen_loop_depth)
    wal_loop(TYPE_VOID, "continue", codegen_loop_depth)

    generate_condition(condition)
    wal_instruction(TYPE_I32, s_eqz)

    wal_br_if(s_break, codegen_loop_depth)
    generate_statement(body)
    wal_br(s_continue, codegen_loop_depth)

    wal_end()
    wal_end()

    codegen_loop_depth -= 1

# Generates a function return statement.
def generate_return(node: int) -> None:
    expression = get_node_a(node)
    target_type = codegen_current_return_type

    if expression == NULL_NODE:
        if target_type != TYPE_VOID:
            codegen_error(node, s_missing_return_value)
    else:
        if target_type == TYPE_VOID:
            codegen_error(node, s_unexpected_return_value)

        source_type = get_expression_type(expression)
        generate_expression(expression)
        generate_conversion(source_type, target_type, expression)

    wal_restore_frame()
    wal_return()

# Generates an expression statement and discards any resulting value.
def generate_expression_statement(node: int) -> None:
    type_id = get_expression_type(node)
    generate_expression(node)

    if type_id != TYPE_VOID:
        wal_drop()

# Generates an expression normalized to a WebAssembly i32 condition.
def generate_condition(node: int) -> None:
    type_id = get_expression_type(node)
    generate_expression(node)

    if type_id == TYPE_I32:
        wal_instruction(TYPE_I32, s_eqz)
        wal_instruction(TYPE_I32, s_eqz)
    elif type_id == TYPE_I64:
        wal_instruction(TYPE_I64, s_eqz)
        wal_instruction(TYPE_I32, s_eqz)
    elif type_id == TYPE_F32:
        wal_const_floating(TYPE_F32, 0.0)
        wal_instruction(TYPE_F32, s_ne)
    elif type_id == TYPE_F64:
        wal_const_floating(TYPE_F64, 0.0)
        wal_instruction(TYPE_F64, s_ne)
    else:
        codegen_error(node, s_invalid_condition_type)

# EXPRESSION GENERATION -------------------------------------------------------

# Determines and generates the specified expression.
def generate_expression(node: int) -> None:
    if node == NULL_NODE:
        return
    type_id = get_node_type(node)
    if type_id == NODE_LITERAL:
        generate_literal(node)
    elif type_id == NODE_IDENTIFIER:
        generate_identifier(node)
    elif type_id == NODE_BINARY:
        generate_binary(node)
    elif type_id == NODE_UNARY:
        generate_unary(node)
    elif type_id == NODE_ASSIGNMENT:
        generate_assignment(node)
    elif type_id == NODE_CALL:
        generate_call(node)
    elif type_id == NODE_INDEX:
        generate_index(node)
    else:
        codegen_error(node, s_invalid_expression)

# Generates the value referenced by an identifier.
def generate_identifier(node: int) -> None:
    symbol = get_bound_symbol(node)

    if symbol == NULL_SYMBOL:
        codegen_error(node, s_undefined_symbol)

    if get_node_type(get_symbol_type(symbol)) == NODE_ARRAY:
        generate_array_value(node)
        return

    get_expression_type(node)
    generate_symbol_get(symbol)

# Generates a literal value on the WebAssembly stack.
def generate_literal(node: int) -> None:
    token = get_node_a(node)
    token_type = get_token_type(token)
    type_id = get_literal_type(node)

    if token_type == other_signed_integer:
        wal_const_integer(type_id, token_to_integer(token))
    elif token_type == other_unsigned_integer:
        wal_const_integer(type_id, token_to_integer(token))
    elif token_type == other_decimal:
        wal_const_floating(type_id, token_to_floating(token))
    elif token_type == other_character_literal:
        wal_const_integer(TYPE_I32, token_to_character(token))
    elif token_type == other_string_literal:
        address = generate_string_literal(token)
        wal_const_integer(TYPE_I32, address)
    else:
        codegen_error(node, s_invalid_literal)

# Generates a binary expression and its operands.
def generate_binary(node: int) -> None:
    operator = get_token_type(get_node_a(node))
    left = get_node_b(node)
    right = get_node_c(node)

    if operator == op_logical_and:
        generate_logical_and(node)
        return
    if operator == op_logical_or:
        generate_logical_or(node)
        return

    left_type = get_expression_type(left)
    right_type = get_expression_type(right)

    if operator == op_shl or operator == op_shr:
        validate_shift_operands(node, left_type, right_type)
        common_type = left_type
    else:
        common_type = get_common_type(left_type, right_type, node)

    generate_expression(left)
    generate_conversion(left_type, common_type, left)

    generate_expression(right)
    generate_conversion(right_type, common_type, right)

    generate_binary_operator(node, common_type)

def validate_shift_operands(node: int, left_type: int, right_type: int) -> None:
    if not is_integer_type(left_type) or not is_integer_type(right_type):
        codegen_error(node, s_shift_type)

# Generates the instruction associated with a binary operator.
def generate_binary_operator(node: int, type_id: int) -> None:
    operator = get_token_type(get_node_a(node))
    integer = is_integer_type(type_id)
    floating = is_floating_type(type_id)

    if not integer and not floating:
        codegen_error(node, s_unsupported_type)
    if operator == op_add:
        wal_instruction(type_id, s_add)
    elif operator == op_sub:
        wal_instruction(type_id, s_sub)
    elif operator == op_mul:
        wal_instruction(type_id, s_mul)
    elif operator == op_div:
        if integer:
            wal_instruction(type_id, s_div_s)
        else:
            wal_instruction(type_id, s_div)
    elif operator == op_mod and integer:
        wal_instruction(type_id, s_rem_s)
    elif operator == op_eq:
        wal_instruction(type_id, s_eq)
    elif operator == op_neq:
        wal_instruction(type_id, s_ne)
    elif operator == op_lt:
        if integer:
            wal_instruction(type_id, s_lt_s)
        else:
            wal_instruction(type_id, s_lt)
    elif operator == op_gt:
        if integer:
            wal_instruction(type_id, s_gt_s)
        else:
            wal_instruction(type_id, s_gt)
    elif operator == op_lte:
        if integer:
            wal_instruction(type_id, s_le_s)
        else:
            wal_instruction(type_id, s_le)
    elif operator == op_gte:
        if integer:
            wal_instruction(type_id, s_ge_s)
        else:
            wal_instruction(type_id, s_ge)
    elif integer:
        if operator == op_bitwise_and:
            wal_instruction(type_id, s_and)
        elif operator == op_bitwise_or:
            wal_instruction(type_id, s_or)
        elif operator == op_bitwise_xor:
            wal_instruction(type_id, s_xor)
        elif operator == op_shl:
            wal_instruction(type_id, s_shl)
        elif operator == op_shr:
            wal_instruction(type_id, s_shr_s)
        else:
            codegen_error(node, s_invalid_operator)
    else:
        codegen_error(node, s_invalid_operator)

# Generates a unary expression and its operand.
def generate_unary(node: int) -> None:
    operator = get_token_type(get_node_a(node))
    operand = get_node_b(node)

    if is_negative_integer_literal(node):
        token = get_node_a(operand)
        wal_const_integer(get_integer_literal_type(token, True), token_to_integer(token, True))
        return

    if operator == op_bitwise_and:
        generate_address_of(operand)
        return
    if operator == op_mul:
        generate_dereference(operand, get_dereference_type(node))
        return

    type_id = get_expression_type(operand)
    if operator == op_increment or operator == op_decrement:
        generate_update(node, operand, operator, NULL_NODE)
        return

    if operator == op_logical_not:
        generate_condition(operand)
        wal_instruction(TYPE_I32, s_eqz)
        return

    if operator == op_sub and is_integer_type(type_id):
        wal_const_integer(type_id, 0)

    generate_expression(operand)
    generate_unary_operator(node, type_id)

def generate_address_of(operand: int) -> None:
    # TODO for 0.3: Mark address-taken scalars for memory storage before frame layout.
    # Emit the lvalue address without first loading the operand's value.
    runtime_error(s_address_of)

def generate_dereference(operand: int, type_id: int) -> None:
    # TODO for 0.3: Evaluate the pointer once, then load the pointed-to type.
    runtime_error(s_dereference)

def generate_bitwise_not(node: int, type_id: int) -> None:
    if not is_integer_type(type_id):
        codegen_error(node, s_invalid_operator)
    wal_const_integer(type_id, -1)
    wal_instruction(type_id, s_xor)

# Generates the instructions associated with a unary operator.
def generate_unary_operator(node: int, type_id: int) -> None:
    operator = get_token_type(get_node_a(node))
    if operator == op_add:
        return
    elif operator == op_bitwise_not:
        generate_bitwise_not(node, type_id)

    elif operator == op_sub:
        if is_integer_type(type_id):
            wal_instruction(type_id, s_sub)
        elif is_floating_type(type_id):
            wal_instruction(type_id, s_neg)
        else:
            codegen_error(node, s_invalid_operator)
    else:
        codegen_error(node, s_invalid_operator)

# Generates an assignment expression while preserving its resulting value.
def generate_assignment(node: int) -> None:
    generate_update(node, get_node_a(node), get_token_type(get_node_c(node)), get_node_b(node))

# Evaluates the destination once and leaves the old or updated value on the stack.
def generate_update(node: int, destination: int, operator: int, expression: int) -> None:
    if get_node_type(destination) == NODE_UNARY and get_token_type(get_node_a(destination)) == op_mul:
        generate_pointer_update(node, get_node_b(destination), operator, expression)
        return

    indexed = get_node_type(destination) == NODE_INDEX
    if indexed:
        symbol = get_array_symbol(destination)
        if get_node_type(get_indexed_type(destination)) == NODE_ARRAY:
            codegen_error(destination, s_invalid_assignment)
    elif get_node_type(destination) == NODE_IDENTIFIER:
        symbol = get_bound_symbol(destination)
        if symbol != NULL_SYMBOL and get_node_type(get_symbol_type(symbol)) == NODE_ARRAY:
            codegen_error(destination, s_invalid_assignment)
    else:
        codegen_error(node, s_invalid_assignment)

    if symbol == NULL_SYMBOL or get_symbol_kind(symbol) == SYMBOL_FUNCTION:
        codegen_error(destination, s_invalid_assignment)
    if get_symbol_flags(symbol) & FLAG_CONST:
        codegen_error(destination, s_assignment_to_constant)

    target_type = get_expression_type(destination)
    postfix = get_node_flags(node) & FLAG_POSTFIX
    if indexed:
        generate_index_address(destination)
        if operator != op_assign:
            wal_simple_instruction(s_local_dot_tee_ds_0_address)
            wal_simple_instruction(s_local_dot_get_ds_0_address)
            wal_load(target_type, get_type_alignment(target_type), 0)
            if postfix:
                emit_value_local(s_local_dot_tee, target_type)
    elif operator != op_assign:
        if postfix:
            generate_symbol_get(symbol)
        generate_symbol_get(symbol)

    if operator == op_increment or operator == op_decrement:
        if is_integer_type(target_type):
            wal_const_integer(target_type, 1)
        else:
            wal_const_floating(target_type, 1.0)
        if operator == op_increment:
            wal_instruction(target_type, s_add)
        else:
            wal_instruction(target_type, s_sub)
    elif operator == op_add_assign or operator == op_sub_assign or operator == op_mul_assign or operator == op_div_assign:
        source_type = get_expression_type(expression)
        common_type = get_common_type(target_type, source_type, node)
        generate_conversion(target_type, common_type, destination)
        generate_expression(expression)
        generate_conversion(source_type, common_type, expression)
        if operator == op_add_assign:
            wal_instruction(common_type, s_add)
        elif operator == op_sub_assign:
            wal_instruction(common_type, s_sub)
        elif operator == op_mul_assign:
            wal_instruction(common_type, s_mul)
        elif is_integer_type(common_type):
            wal_instruction(common_type, s_div_s)
        else:
            wal_instruction(common_type, s_div)
        generate_conversion(common_type, target_type, node)
    elif operator == op_assign:
        source_type = get_expression_type(expression)
        generate_expression(expression)
        generate_conversion(source_type, target_type, expression)
    else:
        codegen_error(node, s_invalid_operator)

    if indexed:
        if not postfix:
            emit_value_local(s_local_dot_tee, target_type)
        wal_store(target_type, get_type_alignment(target_type), 0)
        emit_value_local(s_local_dot_get, target_type)
    elif postfix:
        generate_symbol_set(symbol)
    elif get_symbol_kind(symbol) == SYMBOL_GLOBAL:
        wal_global_set(symbol)
        wal_global_get(symbol)
    else:
        wal_local_tee(symbol)

# Emits an access to the temporary holding an indexed assignment result.
def emit_value_local(instruction: str, type_id: int) -> None:
    emit_string(instruction)
    emit_string(s__ds_0_value_)
    emit_type(type_id)
    emit_newline()

# Generates a function call and its arguments.
def generate_call(node: int) -> None:
    function = get_bound_symbol(node)
    if function == NULL_SYMBOL:
        codegen_error(node, s_invalid_function_call)

    generate_arguments(node, function)

    wal_call(function)

def generate_pointer_update(node: int, pointer: int, operator: int, expression: int) -> None:
    # TODO for 0.3: Share indexed updates' single address evaluation, conversion,
    # store and prefix/postfix results for *p = x, *p += x and (*p)++.
    runtime_error(s_dereference)

# Generates the arguments passed to a function.
def generate_arguments(call: int, function: int) -> None:
    signature = get_symbol_type(function)

    argument_list = get_node_b(call)
    parameter_list = get_node_b(signature)

    while argument_list != NULL_NODE and parameter_list != NULL_NODE:
        argument = get_node_a(argument_list)
        parameter = get_node_a(parameter_list)

        source_type = get_expression_type(argument)
        target_type = get_wasm_type(get_node_a(parameter))

        generate_expression(argument)
        generate_conversion(source_type, target_type, argument)

        argument_list = get_node_b(argument_list)
        parameter_list = get_node_b(parameter_list)

    if argument_list != NULL_NODE or parameter_list != NULL_NODE:
        codegen_error(call, s_invalid_argument_count)

# Generates an indexed memory access.
def generate_index(node: int) -> None:
    base = get_node_a(node)
    if get_node_type(base) == NODE_LITERAL and get_token_type(get_node_a(base)) == other_string_literal:
        generate_string_index(base, get_node_b(node))
        return

    element_type = get_indexed_type(node)
    if get_node_type(element_type) == NODE_ARRAY:
        generate_array_value(node)
        return

    type_id = get_wasm_type(element_type)
    generate_index_address(node)
    wal_load(type_id, get_type_alignment(type_id), 0)

def generate_string_index(literal: int, index: int) -> None:
    # TODO for 0.3: Emit the string address and integer byte offset, then i32.load8_u.
    runtime_error(s_string_index)

def generate_array_value(node: int) -> None:
    # TODO for 0.3: Emit the base address of an array or subarray without loading it.
    runtime_error(s_array_value)

# Generates the memory address of an indexed expression.
def generate_index_address(node: int) -> None:
    array = get_node_a(node)
    index = get_node_b(node)

    element_type = get_indexed_type(node)
    index_type = get_expression_type(index)

    if not is_integer_type(index_type):
        codegen_error(index, s_invalid_index_type)

    generate_address(array)

    generate_expression(index)
    generate_conversion(index_type, TYPE_I32, index)

    wal_const_integer(TYPE_I32, get_memory_size(element_type))

    wal_instruction(TYPE_I32, s_mul)
    wal_instruction(TYPE_I32, s_add)

# Generates the linear memory address of a symbol.
def generate_symbol_address(node: int) -> None:
    symbol = get_bound_symbol(node)
    storage = get_symbol_storage(symbol)

    if storage == STORAGE_STACK_MEMORY and get_dynamic_array_bound(get_symbol_declaration(symbol)) != NULL_NODE:
        generate_dynamic_array_address(symbol)
        return

    if storage == STORAGE_STATIC_MEMORY:
        offset = get_symbol_memory_offset(symbol)
        wal_const_integer(TYPE_I32, offset)
    elif storage == STORAGE_STACK_MEMORY:
        offset = get_symbol_memory_offset(symbol)

        wal_frame_pointer_get()
        wal_const_integer(TYPE_I32, offset)
        wal_instruction(TYPE_I32, s_add)
    else:
        codegen_error(node, s_symbol_not_addressable)

# Determines the storage class of a variable.
def get_symbol_storage(symbol: int) -> int:
    kind = get_symbol_kind(symbol)
    if get_node_type(get_symbol_type(symbol)) == NODE_ARRAY:
        if kind == SYMBOL_GLOBAL:
            return STORAGE_STATIC_MEMORY
        return STORAGE_STACK_MEMORY
    if kind == SYMBOL_GLOBAL:
        return STORAGE_GLOBAL
    return STORAGE_LOCAL

# Returns an absolute address or an offset within the current stack frame.
def get_symbol_memory_offset(symbol: int) -> int:
    return symbol_read_u32(get_symbol_address(symbol) + SYMBOL_MEMORY_OFFSET)

# Finds the symbol underlying a sequence of index expressions.
def get_array_symbol(node: int) -> int:
    while get_node_type(node) == NODE_INDEX:
        node = get_node_a(node)
    if get_node_type(node) != NODE_IDENTIFIER:
        codegen_error(node, s_invalid_address)
    symbol = get_bound_symbol(node)
    if symbol == NULL_SYMBOL:
        codegen_error(node, s_undefined_symbol)
    return symbol

# Resolves the remaining element type after each index.
def get_indexed_type(node: int) -> int:
    array = get_node_a(node)
    if get_node_type(array) == NODE_INDEX:
        type_node = get_indexed_type(array)
    else:
        type_node = get_symbol_type(get_array_symbol(array))

    if get_node_type(type_node) != NODE_ARRAY:
        codegen_error(node, s_symbol_not_addressable)
    return get_node_a(type_node)

# Computes the byte size of a scalar or a fixed-size array.
def get_memory_size(type_node: int) -> int:
    if get_node_type(type_node) != NODE_ARRAY:
        if get_node_type(type_node) == NODE_TYPE and get_node_flags(type_node) & FLAG_CHAR:
            return 1
        type_id = get_wasm_type(type_node)
        if type_id == TYPE_VOID:
            codegen_error(type_node, s_unsupported_type)
        return get_type_size(type_id)

    size = get_node_b(type_node)
    if size == NULL_NODE:
        codegen_error(type_node, s_invalid_array_size)
    if not is_integer_type(get_expression_type(size)):
        codegen_error(size, s_invalid_array_size)

    count = evaluate_constant_expression_int(size)
    stride = get_memory_size(get_node_a(type_node))
    if count <= 0 or count > 0xFFFFFFFF // stride:
        codegen_error(size, s_invalid_array_size)
    return count * stride

def prepare_char_array(declaration: int, token: int) -> None:
    # TODO for 0.3: For char a[] = "a", infer get_string_literal_length(token) + 1
    # bytes, including the trailing zero. Record the bound before allocating
    # storage. Check explicit bounds against the decoded length, including escapes.
    runtime_error(s_char_array)

def infer_array_dimensions(declaration: int) -> None:
    # TODO for 0.3: Fill omitted dimensions from an initializer when possible.
    # Leave unresolved sizes for get_memory_size to diagnose.
    return

def get_dynamic_array_bound(declaration: int) -> int:
    # TODO for 0.3: Return the non-constant bound node for a variable-length local
    # array. Return NULL_NODE for fixed arrays. Globals require a constant size.
    return NULL_NODE

def generate_dynamic_array_allocation(declaration: int) -> None:
    # TODO for 0.3: Evaluate bounds once, check size and alignment, save the base and
    # arrange stack restoration on scope exit, break, continue and return.
    # A function with only dynamic arrays still needs a saved frame base.
    runtime_error(s_dynamic_array)

def generate_dynamic_array_address(symbol: int) -> None:
    # TODO for 0.3: Retrieve the saved base address instead of a fixed frame offset.
    runtime_error(s_dynamic_array)

def generate_array_initializer(declaration: int) -> None:
    # TODO for 0.3: Check element types and capacity. Use data segments for static
    # arrays and stores at the declaration for local arrays.
    # For char a[] = "a", write 0x61 and 0x00 into the array itself. Copy
    # decoded bytes into each local frame and zero-fill spare capacity.
    # Use i32.load8_u and i32.store8 for char elements in generate_index
    # and generate_update so a write to a[0] preserves the terminator.
    runtime_error(s_array_initializer)

# Assigns an aligned offset to an array and returns the next free byte.
def allocate_array(symbol: int, offset: int) -> int:
    declaration = get_symbol_declaration(symbol)
    offset = (offset + 7) & ~7
    size = get_memory_size(get_symbol_type(symbol))
    if offset + size > 0xFFFFFFFF:
        codegen_error(declaration, s_invalid_memory_size)

    symbol_write_u32(get_symbol_address(symbol) + SYMBOL_MEMORY_OFFSET, offset)
    return offset + size

# Reserves static arrays before string literals are emitted.
def allocate_array_storage() -> None:
    global codegen_static_memory_ptr, codegen_has_stack, codegen_has_arrays
    global codegen_stack_size, codegen_largest_frame

    codegen_stack_size = 0
    codegen_largest_frame = NULL_NODE
    codegen_static_memory_ptr = 0
    codegen_has_stack = False
    codegen_has_arrays = False

    symbol = 1
    while symbol < symbol_pointer // SYMBOL_LENGTH:
        storage = get_symbol_storage(symbol)
        if storage == STORAGE_STATIC_MEMORY or storage == STORAGE_STACK_MEMORY:
            declaration = get_symbol_declaration(symbol)
            element = get_node_a(get_symbol_type(symbol))
            initializer = get_node_c(declaration)
            if (get_node_flags(element) & FLAG_CHAR and
                    get_node_type(initializer) == NODE_LITERAL and
                    get_token_type(get_node_a(initializer)) == other_string_literal):
                prepare_char_array(declaration, get_node_a(initializer))
            else:
                infer_array_dimensions(declaration)
        if storage == STORAGE_STATIC_MEMORY:
            codegen_static_memory_ptr = allocate_array(symbol, codegen_static_memory_ptr)
            codegen_has_arrays = True
        elif storage == STORAGE_STACK_MEMORY:
            codegen_has_stack = True
            codegen_has_arrays = True
        symbol += 1

    # Finish reserving every static array before any initializer emits data.
    symbol = 1
    while symbol < symbol_pointer // SYMBOL_LENGTH:
        if get_symbol_storage(symbol) == STORAGE_STATIC_MEMORY:
            declaration = get_symbol_declaration(symbol)
            if get_node_c(declaration) != NULL_NODE:
                generate_array_initializer(declaration)
        symbol += 1

# Assigns frame offsets to local arrays, including those in nested blocks.
def allocate_stack_frame(function: int) -> None:
    global codegen_frame_size
    global codegen_stack_size, codegen_largest_frame

    codegen_frame_size = 0
    symbol = 1
    while symbol < symbol_pointer // SYMBOL_LENGTH:
        if get_symbol_storage(symbol) == STORAGE_STACK_MEMORY and is_scope_within(get_symbol_scope(symbol), function):
            if get_dynamic_array_bound(get_symbol_declaration(symbol)) == NULL_NODE:
                codegen_frame_size = allocate_array(symbol, codegen_frame_size)
        symbol += 1

    codegen_frame_size = (codegen_frame_size + 7) & ~7

    if codegen_frame_size >= 0x100000000:
        codegen_error(function, s_invalid_memory_size)
    if codegen_frame_size > codegen_stack_size:
        codegen_stack_size = codegen_frame_size
        codegen_largest_frame = function

# Retrieves the frame base saved on function entry.
def wal_frame_pointer_get() -> None:
    wal_simple_instruction(s_local_dot_get_ds_0_frame)

# Releases local array storage on return or fallthrough.
def wal_restore_frame() -> None:
    if codegen_frame_size:
        wal_frame_pointer_get()
        wal_set_stack()

def wal_set_stack() -> None:
    if import_global_count:
        wal_index_instruction(s_global_set, import_global_count)
    else:
        wal_simple_instruction(s_global_dot_set_ds_gl_0_stack)

# Generates the address of an assignable memory expression.
def generate_address(node: int) -> None:
    node_type = get_node_type(node)

    if node_type == NODE_IDENTIFIER:
        generate_symbol_address(node)
    elif node_type == NODE_INDEX:
        generate_index_address(node)
    else:
        codegen_error(node, s_invalid_address)

# Generates a short-circuit logical AND expression.
def generate_logical_and(node: int) -> None:
    left = get_node_b(node)
    right = get_node_c(node)

    generate_condition(left)
    wal_if(TYPE_I32)
    generate_condition(right)
    wal_else()
    wal_const_integer(TYPE_I32, 0)
    wal_end()

# Generates a short-circuit logical OR expression.
def generate_logical_or(node: int) -> None:
    left = get_node_b(node)
    right = get_node_c(node)

    generate_condition(left)
    wal_if(TYPE_I32)
    wal_const_integer(TYPE_I32, 1)
    wal_else()
    generate_condition(right)
    wal_end()

# LITERAL CONVERSION ----------------------------------------------------------

# Converts an integer literal token into an integer value.
def token_to_integer(token: int, negative: bool = False) -> int:
    length = get_token_length(token)
    index = 0
    value = 0
    # Both signed limits have the same leading digits and differ in the last digit.
    limit_div_10 = ((1 << 63) - 1) // 10

    if length > 0:
        char = get_token_character(token, 0)

        if char == ord('-'):
            negative = True
            index += 1
        elif char == ord('+'):
            index += 1

    if index == length:
        codegen_token_error(token, s_invalid_literal)

    while index < length:
        char = get_token_character(token, index)

        if char < ord('0') or char > ord('9'):
            codegen_token_error(token, s_invalid_literal)

        digit = char - ord('0')
        if value > limit_div_10 or (value == limit_div_10 and digit > 7 + negative):
            codegen_token_error(token, s_integer_range)
        value = value * 10 + digit
        index += 1

    if negative:
        return -value
    
    return value

# Converts a decimal literal token into a floating-point value.
def token_to_floating(token: int) -> float:
    length = get_token_length(token)
    index = 0

    value = 0.0
    divisor = 1.0

    negative = False
    decimal_found = False
    digit_found = False

    if length > 0:
        char = get_token_character(token, 0)

        if char == ord('-'):
            negative = True
            index += 1
        elif char == ord('+'):
            index += 1

    while index < length:
        char = get_token_character(token, index)

        if char == ord('.'):
            if decimal_found:
                codegen_token_error(token, s_invalid_literal)
            decimal_found = True
        elif char >= ord('0') and char <= ord('9'):
            digit = char - ord('0')
            digit_found = True

            if decimal_found:
                divisor *= 10.0
                value += digit / divisor
            else:
                value = value * 10.0 + digit
        else:
            codegen_token_error(token, s_invalid_literal)

        index += 1

    if not digit_found:
        codegen_token_error(token, s_invalid_literal)
    if negative:
        return -value

    return value

# Converts an escaped character into its corresponding byte.
def decode_escape_character(char: int, token: int) -> int:
    if char == ord('n'):
        return 10
    elif char == ord('r'):
        return 13
    elif char == ord('t'):
        return 9
    elif char == ord('0'):
        return 0
    elif char == ord('\\'):
        return 92
    elif char == ord("'"):
        return 39
    elif char == ord('"'):
        return 34
    elif char == ord('b'):
        return 8
    elif char == ord('f'):
        return 12
    elif char == ord('v'):
        return 11
    elif char == ord('a'):
        return 7
    codegen_token_error(token, s_invalid_escape_sequence)
    return 0

# Converts a character literal token into its integer value.
def token_to_character(token: int) -> int:
    length = get_token_length(token)

    if length < 3:
        codegen_token_error(token, s_invalid_literal)
    if get_token_character(token, 0) != ord("'"):
        codegen_token_error(token, s_invalid_literal)
    if get_token_character(token, length - 1) != ord("'"):
        codegen_token_error(token, s_invalid_literal)

    char = get_token_character(token, 1)

    if char == ord('\\'):
        if length != 4:
            codegen_token_error(token, s_invalid_literal)
        return decode_escape_character(get_token_character(token, 2), token)

    if length != 3 or char == ord("'"):
        codegen_token_error(token, s_invalid_literal)

    return char

# Calculates the decoded byte length of a string literal.
def get_string_literal_length(token: int) -> int:
    length = get_token_length(token)
    index = 1
    count = 0

    if length < 2:
        codegen_token_error(token, s_invalid_literal)
    if get_token_character(token, 0) != ord('"'):
        codegen_token_error(token, s_invalid_literal)
    if get_token_character(token, length - 1) != ord('"'):
        codegen_token_error(token, s_invalid_literal)

    while index < length - 1:
        char = get_token_character(token, index)

        if char == ord('\\'):
            index += 1

            if index >= length - 1:
                codegen_token_error(token, s_invalid_literal)

            decode_escape_character(get_token_character(token, index), token)

        count += 1
        index += 1

    return count

# Stores a string literal in linear memory and returns its address.
def generate_string_literal(token: int) -> int:
    global codegen_static_memory_ptr
    global codegen_data_section_started

    length = get_token_length(token)
    size = get_string_literal_length(token) + 1

    address = codegen_static_memory_ptr
    previous_section = codegen_current_section

    if address + size > 0xFFFFFFFF:
        codegen_token_error(token, s_invalid_memory_size)
    codegen_static_memory_ptr += size

    if not codegen_data_section_started:
        wal_section_begin(SECTION_DATA)
        codegen_data_section_started = True
    else:
        set_output_section(SECTION_DATA)

    emit_string(s_define_data_active_)
    emit_integer(address)
    emit_string(s__DATA_)
    emit_integer(size)
    emit_string(" ")

    index = 1

    while index < length - 1:
        char = get_token_character(token, index)

        if char == ord('\\'):
            index += 1
            char = decode_escape_character(get_token_character(token, index), token)

        emit_hex_byte(char)
        emit_space()

        index += 1

    # Null terminator.
    emit_hex_byte(0)
    emit_newline()

    set_output_section(previous_section)

    return address

# OUTPUT ASSEMBLY -------------------------------------------------------------

# Appends a completed section buffer to the final output buffer.
def append_section(section: int) -> None:
    index = 0
    if section == SECTION_TYPE:
        while index < codegen_type_buffer_ptr:
            append_output_section(codegen_type_buffer[index])
            index += 1
    elif section == SECTION_IMPORT:
        while index < codegen_import_buffer_ptr:
            append_output_section(codegen_import_buffer[index])
            index += 1
    elif section == SECTION_FUNCTION:
        while index < codegen_function_buffer_ptr:
            append_output_section(codegen_function_buffer[index])
            index += 1
    elif section == SECTION_MEMORY:
        while index < codegen_memory_buffer_ptr:
            append_output_section(codegen_memory_buffer[index])
            index += 1
    elif section == SECTION_GLOBAL:
        while index < codegen_global_buffer_ptr:
            append_output_section(codegen_global_buffer[index])
            index += 1
    elif section == SECTION_EXPORT:
        while index < codegen_export_buffer_ptr:
            append_output_section(codegen_export_buffer[index])
            index += 1
    elif section == SECTION_CODE:
        while index < codegen_code_buffer_ptr:
            append_output_section(codegen_code_buffer[index])
            index += 1
    elif section == SECTION_DATA:
        while index < codegen_data_buffer_ptr:
            append_output_section(codegen_data_buffer[index])
            index += 1
    elif section == SECTION_CUSTOM:
        while index < codegen_custom_buffer_ptr:
            append_output_section(codegen_custom_buffer[index])
            index += 1
    else:
        runtime_error(s_Invalid_codegen_output_section)

# Combines all generated sections in their required order.
def assemble_output() -> None:
    global output_buffer_ptr

    output_buffer_ptr = 0

    set_output_section(SECTION_OUTPUT)

    wal_section_header()
    emit_newline()

    append_section(SECTION_TYPE)
    append_section(SECTION_IMPORT)
    append_section(SECTION_FUNCTION)
    append_section(SECTION_MEMORY)
    append_section(SECTION_GLOBAL)
    append_section(SECTION_EXPORT)
    append_section(SECTION_CODE)
    append_section(SECTION_DATA)
    append_section(SECTION_CUSTOM)

    set_output_section(0)

# ERROR HANDLING --------------------------------------------------------------

# Reports a code generation error associated with an AST node.
def codegen_error(node: int, string: str) -> None:
    while node != NULL_NODE:
        kind = get_node_type(node)
        if kind == NODE_FUNCTION or kind == NODE_IDENTIFIER or kind == NODE_LITERAL or \
           kind == NODE_TYPE or kind == NODE_BINARY or kind == NODE_UNARY:
            codegen_token_error(get_node_a(node), string)
        elif kind == NODE_VARIABLE or kind == NODE_PARAMETER or kind == NODE_RETURN:
            codegen_token_error(get_node_b(node), string)
        elif kind == NODE_ASSIGNMENT:
            codegen_token_error(get_node_c(node), string)

        node = get_node_a(node)

    codegen_token_error(-1, string)

# Reports a code generation error at a specific source token.
def codegen_token_error(token: int, string: str) -> None:
    print_string(s_compiler_colon)
    print_string(string)
    print_char(ord('\n'))
    print_string(s_token_colon)
    print_token(token)
    print_char(ord('\n'))
    exit_program(1)

# DEBUGGING -------------------------------------------------------------------

# Prints the contents of an individual codegen section.
def print_codegen_section(section: int) -> None:
    index = 0
    if section == SECTION_TYPE:
        while index < codegen_type_buffer_ptr:
            print_char(codegen_type_buffer[index])
            index += 1
    elif section == SECTION_IMPORT:
        while index < codegen_import_buffer_ptr:
            print_char(codegen_import_buffer[index])
            index += 1
    elif section == SECTION_FUNCTION:
        while index < codegen_function_buffer_ptr:
            print_char(codegen_function_buffer[index])
            index += 1
    elif section == SECTION_MEMORY:
        while index < codegen_memory_buffer_ptr:
            print_char(codegen_memory_buffer[index])
            index += 1
    elif section == SECTION_GLOBAL:
        while index < codegen_global_buffer_ptr:
            print_char(codegen_global_buffer[index])
            index += 1
    elif section == SECTION_EXPORT:
        while index < codegen_export_buffer_ptr:
            print_char(codegen_export_buffer[index])
            index += 1
    elif section == SECTION_CODE:
        while index < codegen_code_buffer_ptr:
            print_char(codegen_code_buffer[index])
            index += 1
    elif section == SECTION_DATA:
        while index < codegen_data_buffer_ptr:
            print_char(codegen_data_buffer[index])
            index += 1
    elif section == SECTION_CUSTOM:
        while index < codegen_custom_buffer_ptr:
            print_char(codegen_custom_buffer[index])
            index += 1
    elif section == SECTION_LOCALS:
        while index < codegen_locals_buffer_ptr:
            print_char(codegen_locals_buffer[index])
            index += 1
    elif section == SECTION_OUTPUT:
        print_codegen_output()
    else:
        runtime_error(s_Invalid_codegen_output_section)

# Prints the contents of every generated section.
def print_codegen_sections() -> None:
    print_codegen_section(SECTION_TYPE)
    print_codegen_section(SECTION_IMPORT)
    print_codegen_section(SECTION_FUNCTION)
    print_codegen_section(SECTION_MEMORY)
    print_codegen_section(SECTION_GLOBAL)
    print_codegen_section(SECTION_EXPORT)
    print_codegen_section(SECTION_CODE)
    print_codegen_section(SECTION_DATA)
    print_codegen_section(SECTION_CUSTOM)

# Prints the completed WAL output.
def print_codegen_output() -> None:
    index = 0
    while index < output_buffer_ptr:
        print_char(output_buffer[index])
        index += 1

# -----------------------------------------------------------------------------
# Program
# -----------------------------------------------------------------------------

def main():
    lex()
    #print_lexer_buffer()
    parse()
    #print_ast(root_node)
    symbolize()
    #print_symbol_table()
    codegen()

def _start():
    handle_cli_input()
    main()
    handle_cli_output()

if __name__ == "__main__":
    _start()
