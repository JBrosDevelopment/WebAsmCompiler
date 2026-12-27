use crate::{Buffer, BufferSlice, WasmType, read_sections::ExportKind::{Function, Memory}};

#[derive(Debug)]
pub struct TypeItem {
    index: u32,
    param_values: Vec<WasmType>,
    result_value: WasmType 
}

#[derive(Debug)]
pub struct TypeSection {
    slice: BufferSlice,
    count: u32,
    items: Vec<TypeItem>
}

pub fn read_type_section(buffer: &mut Buffer) -> Option<TypeSection> {
    let start: usize = buffer.index;
    let end: usize;
    let count: u32;
    let mut items: Vec<TypeItem> = vec![];


    if buffer.peek() != 0x01 {
        return None;
    }
    buffer.consume();
    
    let length = buffer.uleb128();
    end = buffer.index + length as usize;

    count = buffer.uleb128();
    let mut count_index: u32 = 0;

    while buffer.index < end {
        let byte = buffer.consume();

        if byte != 0x60 {
            panic!("Unsupported WASM type, only supports Functions in Type Section (0x60)")
        }

        let param_count = buffer.uleb128() as usize;
        let param_start = buffer.index;
        let param_end = param_start + param_count;
        let param_slice = BufferSlice::new(param_start, param_end);
        buffer.index = param_end;
        
        let result_count = buffer.uleb128() as usize;
        let result_start = buffer.index;
        let result_end = result_start + result_count;
        let result_slice = BufferSlice::new(result_start, result_end);
        buffer.index = result_end;

        let params = param_slice.to_wasm_type_vec(buffer);
        let returns = result_slice.to_wasm_type_vec(buffer);

        if returns.len() > 1 {
            panic!("Current Implementation only allows 1 return type in the Type Section.")
        }

        let return_type = returns.first().unwrap_or(&WasmType::VOID);
        let params_types = if params.len() == 0 { vec![WasmType::VOID] } else { params };
        
        let item = TypeItem { index: count_index, param_values: params_types, result_value: *return_type };
        items.push(item);

        count_index += 1;
    }

    if count_index != count {
        panic!("Incorrect <Type Count> in Type Section")
    }

    return Some(TypeSection { slice: BufferSlice::new(start, end), count, items })
}

#[derive(Debug)]
enum ImportKind {
    Function(FunctionItem),
    Memory(MemoryItem) 
}

#[derive(Debug)]
pub struct ImportItem {
    module_name: String,
    import_name: String,
    import_kind: ImportKind
}

#[derive(Debug)]
pub struct ImportSection {
    slice: BufferSlice,
    items: Vec<ImportItem>,
    memory_count: usize,
    function_count: usize
}

pub fn read_import_section(buffer: &mut Buffer) -> Option<ImportSection> {
    let start: usize = buffer.index;
    let end: usize;
    let count: usize;
    let mut items = vec![];

    if buffer.peek() != 0x02 {
        return None;
    }
    buffer.consume();

    let length = buffer.uleb128() as usize;
    end = buffer.index + length;
    
    count = buffer.uleb128() as usize;
    
    let mut function_count: usize = 0;
    let mut memory_count: usize = 0;

    while buffer.index < end { 
        let module_name_length = buffer.uleb128() as usize;
        let mut module_name = String::new();
        let module_name_end = buffer.index + module_name_length;
        while buffer.index < module_name_end {
            let c = buffer.consume() as char;
            module_name.push(c);
        }

        let import_name_length = buffer.uleb128() as usize;
        let mut import_name = String::new();
        let import_name_end = buffer.index + import_name_length;
        while buffer.index < import_name_end {
            let c = buffer.consume() as char;
            import_name.push(c);
        }

        let kind = buffer.consume();
        let import_kind: ImportKind = match kind {
            0x00 => { // function
                let type_index = buffer.uleb128();
                ImportKind::Function(FunctionItem { index: function_count as u32, type_index })
            }
            0x02 => { // memory
                let flags = buffer.consume();
                if !matches!(flags, 0x00 | 0x01 | 0x03 | 0x04 | 0x05 | 0x07) {
                    panic!("Invalid memory type flags");
                }

                let minimum: u32 = buffer.uleb128();
                
                let has_maximum = flags & 0x01 != 0;
                let maximum = if has_maximum { Some(buffer.uleb128()) } else { None };
            
                if maximum.is_some_and(|max| max < minimum) {
                    panic!("Invalid memory limits");
                }

                ImportKind::Memory(MemoryItem { index: memory_count as u32, flags, minimum, maximum })
            }
            _ => panic!("Unsupported Wasm Import Kind, Expected Function (0x00) or Memory (0x02)")
        };
        
        match import_kind {
            ImportKind::Function(..) => function_count += 1,
            ImportKind::Memory(..) => memory_count += 1,
        }

        let item = ImportItem { module_name, import_name, import_kind };
        items.push(item);
    }

    if function_count + memory_count != count {
        panic!("Incorrect <Import Count> in Import Section")
    }

    let slice = BufferSlice::new(start, end);
    return Some(ImportSection{ slice, items, memory_count, function_count })
}

#[derive(Debug)]
pub struct FunctionItem {
    index: u32,
    type_index: u32
}
#[derive(Debug)]
pub struct FunctionSection {
    slice: BufferSlice,
    items: Vec<FunctionItem>
}

pub fn read_function_section(buffer: &mut Buffer, import_section: &Option<ImportSection>) -> Option<FunctionSection> {
    let start: usize = buffer.index;
    let end: usize;
    let count: usize;
    let mut items = vec![];

    if buffer.peek() != 0x03 {
        return None;
    }
    buffer.consume();

    let mut function_index_offset = 0;
    if let Some(sec) = import_section {
        function_index_offset = sec.function_count;
    }

    let length = buffer.uleb128() as usize;
    end = buffer.index + length;
    
    count = buffer.uleb128() as usize;

    let mut count_index: usize = function_index_offset;

    while buffer.index < end { 
        let type_index = buffer.uleb128();

        let item = FunctionItem { index: count_index as u32, type_index };
        items.push(item);
        count_index += 1;
    }

    if (count_index - function_index_offset) != count {
        panic!("Incorrect <Function Count> in Function Section")
    }

    let slice = BufferSlice::new(start, end);
    return Some(FunctionSection{ slice, items })
}

#[derive(Debug)]
pub struct MemoryItem {
    index: u32,
    flags: u8,
    minimum: u32,
    maximum: Option<u32>
}

#[derive(Debug)]
pub struct MemorySection {
    slice: BufferSlice,
    items: Vec<MemoryItem>
}

pub fn read_memory_section(buffer: &mut Buffer, import_section: &Option<ImportSection>) -> Option<MemorySection> {
    let start: usize = buffer.index;
    let end: usize;
    let count: usize;
    let mut items = vec![];

    if buffer.peek() != 0x05 {
        return None;
    }
    buffer.consume();

    let mut memory_index_offset = 0;
    if let Some(sec) = import_section {
        memory_index_offset = sec.function_count;
    }

    let length = buffer.uleb128() as usize;
    end = buffer.index + length;
    
    count = buffer.uleb128() as usize;

    let mut count_index: usize = memory_index_offset;

    while buffer.index < end { 
        let flags = buffer.consume();
        if !matches!(flags, 0x00 | 0x01 | 0x03 | 0x04 | 0x05 | 0x07) {
            panic!("Invalid memory type flags");
        }

        let minimum: u32 = buffer.uleb128();
        
        let has_maximum = flags & 0x01 != 0;
        let maximum = if has_maximum { Some(buffer.uleb128()) } else { None };
    
        if maximum.is_some_and(|max| max < minimum) {
            panic!("Invalid memory limits");
        }

        let item = MemoryItem { index: count_index as u32, flags, minimum, maximum };
        items.push(item);

        count_index += 1;
    }

    if (count_index - memory_index_offset) != count {
        panic!("Incorrect <Memory Count> in Memory Section")
    }

    let slice = BufferSlice::new(start, end);
    return Some(MemorySection { slice, items })
}


#[derive(Debug)]
pub struct GlobalItem {
    index: u32,
    is_mutable: bool,
    wasm_type: WasmType,
    instruction_slice: BufferSlice
}

#[derive(Debug)]
pub struct GlobalSection {
    slice: BufferSlice,
    items: Vec<GlobalItem>
}

pub fn read_global_section(buffer: &mut Buffer) -> Option<GlobalSection> {
    let start: usize = buffer.index;
    let end: usize;
    let count: u32;
    let mut items = vec![];

    if buffer.peek() != 0x06 {
        return None;
    }
    buffer.consume();

    let length = buffer.uleb128() as usize;
    end = buffer.index + length;
    
    count = buffer.uleb128();

    let mut count_index: u32 = 0;

    while buffer.index < end { 
        let wasm_type = match buffer.consume() {
            0x7F => WasmType::I32,
            0x7E => WasmType::I64,
            0x7D => WasmType::F32,
            0x7C => WasmType::F64,
            _ => panic!("Incorrect Wasm Type, Expected I32, I64, F32, F64 (0x7C - 0x7F)")
        };

        let is_mutable = if buffer.consume() == 1 { true } else { false };

        let slice_start = buffer.index;
        while buffer.consume() != 0x0B {} // loop until the `end` op
        let slice_end = buffer.index - 1;

        let instruction_slice = BufferSlice::new(slice_start, slice_end);
        let item = GlobalItem { instruction_slice, is_mutable, wasm_type, index: count_index };
        items.push(item);

        count_index += 1;
    }

    if count_index != count {
        panic!("Incorrect <Global Count> in Global Section")
    }

    let slice = BufferSlice::new(start, end);
    return Some(GlobalSection { slice, items })
}

#[derive(Debug)]
pub enum ExportKind {
    Function(u32), // 0x00 - function index
    Memory(u32) // 0x02 - memory index
}
#[derive(Debug)]
pub struct ExportItem {
    name: String,
    kind: ExportKind
}
#[derive(Debug)]
pub struct ExportSection {
    slice: BufferSlice,
    items: Vec<ExportItem>
}

pub fn read_export_section(buffer: &mut Buffer) -> Option<ExportSection> {
    let start: usize = buffer.index;
    let end: usize;
    let count: u32;
    let mut items = vec![];

    if buffer.peek() != 0x07 {
        return None;
    }
    buffer.consume();

    let length = buffer.uleb128() as usize;
    end = buffer.index + length;
    
    count = buffer.uleb128();

    let mut count_index: u32 = 0;

    while buffer.index < end { 
        let name_length = buffer.uleb128() as usize;
        let mut name = String::new();
        let name_end = buffer.index + name_length;
        while buffer.index < name_end {
            let c = buffer.consume() as char;
            name.push(c);
        }

        let kind = match buffer.consume() {
            0x00 => Function(buffer.uleb128()),
            0x02 => Memory(buffer.uleb128()),
            _ => panic!("Unsupported Export Section Kind, Expected Function (0x00) or Memory (0x02)")
        };
        
        let item = ExportItem { kind, name };
        items.push(item);

        count_index += 1;
    }

    if count_index != count {
        panic!("Incorrect <Export Count> in Export Section")
    }

    let slice = BufferSlice::new(start, end);
    return Some(ExportSection { slice, items })
}

#[derive(Debug)]
pub struct LocalVariableDeclaration {
    count: u32, 
    wasm_type: WasmType
}

#[derive(Debug)]
pub struct CodeItem {
    function_index: u32,
    function_size: u32,
    local_declarations: Vec<LocalVariableDeclaration>,
    instruction_slice: BufferSlice
}

#[derive(Debug)]
pub struct CodeSection {
    slice: BufferSlice,
    items: Vec<CodeItem>
}

pub fn read_code_section(buffer: &mut Buffer) -> Option<CodeSection> {
    let start: usize = buffer.index;
    let end: usize;
    let count: u32;
    let mut items = vec![];

    if buffer.peek() != 0x0A {
        return None;
    }
    buffer.consume();

    let length = buffer.uleb128() as usize;
    end = buffer.index + length;
    
    count = buffer.uleb128();

    let mut count_index: u32 = 0;

    while buffer.index < end { 
        let function_size = buffer.uleb128();
        let function_end = buffer.index.checked_add(function_size as usize).expect("Function size overflow");

        let local_declaration_count = buffer.uleb128();
        let mut local_declarations = vec![];

        for _ in 0..local_declaration_count {
            let local_wasm_type_count = buffer.uleb128();
            let wasm_type = match buffer.consume() {
                0x7F => WasmType::I32,
                0x7E => WasmType::I64,
                0x7D => WasmType::F32,
                0x7C => WasmType::F64,
                a => {println!("{}", a); panic!("Incorrect Wasm Type, Expected I32, I64, F32, F64 (0x7C - 0x7F)");}
            };
            local_declarations.push(LocalVariableDeclaration { count: local_wasm_type_count, wasm_type });
        }

        if buffer.get_at(function_end - 1) != 0x0B {
            panic!("Missing function end opcode");
        }

        let instruction_slice = BufferSlice::new(buffer.index, function_end - 1);
        buffer.index = function_end;

        let item = CodeItem { instruction_slice, local_declarations, function_size, function_index: count_index };
        items.push(item);

        count_index += 1;
    }

    if count_index != count {
        panic!("Incorrect <Code Count> in Code Section")
    }

    let slice = BufferSlice::new(start, end);
    return Some(CodeSection { slice, items })
}

#[derive(Debug)]
enum DataMode {
    Active {
        offset: BufferSlice,
    },
    Passive,
}

#[derive(Debug)]
pub struct DataItem {
    mode: DataMode,
    data: BufferSlice
}

#[derive(Debug)]
pub struct DataSection {
    slice: BufferSlice,
    items: Vec<DataItem>
}

pub fn read_data_section(buffer: &mut Buffer) -> Option<DataSection> {
    let start: usize = buffer.index;
    let end: usize;
    let count: u32;
    let mut items = vec![];

    if buffer.peek() != 0x0B {
        return None;
    }
    buffer.consume();

    let length = buffer.uleb128() as usize;
    end = buffer.index + length;
    
    count = buffer.uleb128();

    let mut count_index: u32 = 0;

    while buffer.index < end { 
        let mode = match buffer.consume() {
            0x00 => {
                let offset_start = buffer.index;
                while buffer.consume() != 0x0B { }
                let offset_end = buffer.index - 1;
                let offset = BufferSlice::new(offset_start, offset_end);

                DataMode::Active { offset }
            }
            0x01 => {
                DataMode::Passive
            }
            _ => panic!("Unsupported or invalid Data Mode in Data Section (0x00 or 0x01)")
        };
        
        let data_length = buffer.uleb128();
        let data_start = buffer.index;
        for _ in 0..data_length { buffer.consume(); }
        let data_end = buffer.index - 1;
        let data = BufferSlice::new(data_start, data_end);

        let item = DataItem { data, mode };
        items.push(item);

        count_index += 1;
    }

    if count_index != count {
        panic!("Incorrect <Data Count> in Data Section")
    }

    let slice = BufferSlice::new(start, end);
    return Some(DataSection { slice, items })
}