use crate::read_sections::*;
use std::fs::File;
use std::io::Read;

mod read_sections;

#[derive(Debug)]
struct Buffer {
    buffer: Vec<u8>,
    index: usize
}
impl Buffer {
    fn peek(&self) -> u8 {
        if self.index >= self.buffer.len() {
            panic!("Invalid Buffer index range")
        }
        self.buffer[self.index]
    }
    fn consume(&mut self) -> u8 {
        let num = self.peek();
        self.index += 1;
        return num
    }
    fn get_at(&self, index: usize) -> u8 {
        if index >= self.buffer.len() {
            panic!("Invalid Buffer index range")
        }
        self.buffer[index]
    }
    fn len(&self) -> usize {
        self.buffer.len()
    }
    fn uleb128(&mut self) -> u32 {
        let mut result: u32 = 0;
    
        for shift in (0..32).step_by(7) {
            let byte = self.consume();
            if shift == 28 && byte > 0x0F {
                panic!("ULEB128 overflow");
            }
            result |= ((byte & 0x7F) as u32) << shift;
            if byte & 0x80 == 0 {
                return result;
            }
        }
        panic!("Invalid ULEB128 encoding");
    }
    fn is_at_end(&self) -> bool {
        self.index >= self.buffer.len()
    }
}

#[derive(Debug, Clone, Copy)]
struct BufferSlice {
    start: usize,
    end: usize,
}

impl BufferSlice {
    fn new(start: usize, end: usize) -> Self {
        assert!(start <= end, "Invalid BufferSlice range");
        Self { start, end }
    }
    fn is_empty(&self) -> bool {
        self.start == self.end
    }
    fn len(&self) -> usize {
        self.end - self.start
    }
    fn at_index(&self, buffer: &Buffer, index: usize) -> u8 {
        if index >= self.len() {
            panic!("Index out of bounds of BufferSlice");
        }

        buffer.get_at(self.start + index)
    }
    fn to_wasm_type_vec(&self, buffer: &Buffer) -> Vec<WasmType> {
        let mut index = 0;
        let mut types = vec![];
        while index < self.len() {
            let byte = self.at_index(buffer, index);
            let wasm_type = match byte {
                0x7F => WasmType::I32,
                0x7E => WasmType::I64,
                0x7D => WasmType::F32,
                0x7C => WasmType::F64,
                _ => panic!("Incorrect Wasm Type, Expected I32, I64, F32, F64 (0x7C - 0x7F)")
            };
            types.push(wasm_type);
            index += 1;
        }
        types
    }
}

#[derive(Debug, Clone, Copy)]
enum WasmType {
    I32, I64, F32, F64, VOID
}

fn get_input() -> Buffer {
    /*Buffer {
        buffer: vec![
            0x00, 0x61, 0x73, 0x6D, 0x01, 0x00, 0x00, 0x00, 0x01, 

            0x01, 10, 2, 
                0x60, 0x00, 0x01, 0x7F, 
                0x60, 0x03, 0x7F, 0x7C, 0x7D, 0x00, 

            0x02, 30, 3, 
                3, b'e', b'n', b'v', 2, b'i', b'o', 0x00, 0x01,
                3, b'e', b'n', b'v', 3, b'o', b'r', b'd', 0x00, 0x01,
                3, b'e', b'n', b'v', 2, b'm', b'm', 0x02, 0x05, 0x01, 0x10,
            
            0x03, 3, 2,
                0x00,
                0x01,
            
            0x05, 9, 3,
                0x00, 0x01,
                0x01, 0x02, 0x10,
                0x01, 0x04, 0x20,
            
            0x06, 12, 2, 
                0x7F, 0x01, 0x41, 0x0A, 0x0B, 
                0x7F, 0x00, 0x41, 0xE4, 0x00, 0x0B,

            0x07, 17, 2, 
                4, b'm', b'a', b'i', b'n', 0x00, 0x03, 
                6, b'm', b'e', b'm', b'e', b'r', b'y', 0x02, 0x04, 
            
            0x0A, 15, 2,
                4, 0, 0x41, 0x01, 0x0B,
                8, 1, 2, 0x7F, 0x41, 0x05, 0x41, 0x06, 0x6A, 0x0B,
            
            0x0B, 18, 2, 
                0x00, 0x41, 0x10, 0x0B, 5, b'H', b'E', b'L', b'L', b'O',
                0x01, 5, b'W', b'o', b'R', b'L', b'D',
        ],
        index: 0
    }*/
    let mut file = match File::open("../Assembler/bin/assembler.0.0.wal.wasm") {
        Ok(v) => v,
        Err(_) => panic!("Error finding File") 
    };
    let mut data = Vec::new();
    match file.read_to_end(&mut data) {
        Ok(v) => v,
        Err(_) => panic!("Error reading file")
    };
    Buffer { buffer: data, index: 0 }
}

fn read_header_section(buffer: &mut Buffer) {
    assert!(buffer.buffer.starts_with(&[0x00, 0x61, 0x73, 0x6D, 0x01, 0x00, 0x00, 0x00]));
    buffer.index += 8;
}

#[derive(Debug)]
pub struct Program {
    section_type: Option<TypeSection>,
    section_import: Option<ImportSection>,
    section_function: Option<FunctionSection>,
    section_memory: Option<MemorySection>,
    section_global: Option<GlobalSection>,
    section_export: Option<ExportSection>,
    section_code: Option<CodeSection>,
    section_data: Option<DataSection>,
}

fn main() {
    let mut buffer: Buffer = get_input();

    if !buffer.is_at_end() {
        read_header_section(&mut buffer); 
    }
    let section_type = (!buffer.is_at_end()).then(|| read_sections::read_type_section(&mut buffer)).flatten();
    let section_import = (!buffer.is_at_end()).then(|| read_sections::read_import_section(&mut buffer)).flatten();
    let section_function = (!buffer.is_at_end()).then(|| read_sections::read_function_section(&mut buffer, &section_import)).flatten();
    let section_memory = (!buffer.is_at_end()).then(|| read_sections::read_memory_section(&mut buffer, &section_import)).flatten();
    let section_global = (!buffer.is_at_end()).then(|| read_sections::read_global_section(&mut buffer)).flatten();
    let section_export = (!buffer.is_at_end()).then(|| read_sections::read_export_section(&mut buffer)).flatten();
    let section_code = (!buffer.is_at_end()).then(|| read_sections::read_code_section(&mut buffer)).flatten();
    let section_data = (!buffer.is_at_end()).then(|| read_sections::read_data_section(&mut buffer)).flatten();

    let program = Program { section_type, section_import, section_function, section_memory, section_global, section_export, section_code, section_data };

    print!("{:#?}", program)
}
