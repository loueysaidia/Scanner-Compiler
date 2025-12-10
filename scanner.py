import re
from enum import Enum
from dataclasses import dataclass
from typing import List, Optional, Tuple

class TokenType(Enum):
    # Keywords
    PROGRAMME = "PROGRAMME"
    CONSTANTE = "CONSTANTE"
    VARIABLE = "VARIABLE"
    DEBUT = "DEBUT"
    FIN = "FIN"
    SI = "SI"
    ALORS = "ALORS"
    SINON = "SINON"
    TANTQUE = "TANTQUE"
    FAIRE = "FAIRE"
    REPETER = "REPETER"
    JUSQUA = "JUSQUA"
    POUR = "POUR"
    ALLANT = "ALLANT"
    DE = "DE"
    A = "A"
    PAS = "PAS"
    ENTIER = "ENTIER"
    REEL = "REEL"
    
    # Operators
    PLUS = "PLUS"
    MINUS = "MINUS"
    MULT = "MULT"
    DIV = "DIV"
    MOD = "MOD"
    ET = "ET"
    OU = "OU"
    
    # Relational Operators
    LT = "LT"  # <
    GT = "GT"  # >
    EQ = "EQ"  # =
    LE = "LE"  # <=
    GE = "GE"  # >=
    NE = "NE"  # <>
    
    # Delimiters
    SEMICOLON = "SEMICOLON"
    COLON = "COLON"
    COMMA = "COMMA"
    DOT = "DOT"
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    ASSIGN = "ASSIGN"  # :=
    
    # Identifiers and Constants
    IDENTIFIER = "IDENTIFIER"
    INTEGER_CONST = "INTEGER_CONST"
    REAL_CONST = "REAL_CONST"
    
    # Special
    EOF = "EOF"
    ERROR = "ERROR"

@dataclass
class Token:
    type: TokenType
    value: str
    line: int
    column: int
    
    def __str__(self):
        return f"<{self.type.value}, '{self.value}', L{self.line}:C{self.column}>"

@dataclass
class SymbolTableEntry:
    name: str
    token_type: TokenType
    line: int
    
    def __str__(self):
        return f"{self.name} | {self.token_type.value} | Line {self.line}"

@dataclass
class ConstantTableEntry:
    value: str
    const_type: str  # 'INTEGER', 'REAL', or 'NAMED'
    line: int
    
    def __str__(self):
        return f"{self.value} | {self.const_type} | Line {self.line}"

@dataclass
class CharacterTableEntry:
    character: str
    ascii_code: int
    category: str  # 'LETTER', 'DIGIT', 'SPECIAL', 'OPERATOR', 'DELIMITER'
    count: int
    
    def __str__(self):
        return f"'{self.character}' | ASCII: {self.ascii_code} | {self.category} | Count: {self.count}"

class Scanner:
    def __init__(self, source_code: str):
        self.source = source_code
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: List[Token] = []
        self.symbol_table: dict[str, SymbolTableEntry] = {}
        self.constant_table: dict[str, ConstantTableEntry] = {}
        self.character_table: dict[str, CharacterTableEntry] = {}
        self.errors: List[str] = []
        
        # Keywords mapping
        self.keywords = {
            'programme': TokenType.PROGRAMME,
            'constante': TokenType.CONSTANTE,
            'variable': TokenType.VARIABLE,
            'debut': TokenType.DEBUT,
            'fin': TokenType.FIN,
            'si': TokenType.SI,
            'alors': TokenType.ALORS,
            'sinon': TokenType.SINON,
            'tantque': TokenType.TANTQUE,
            'faire': TokenType.FAIRE,
            'repeter': TokenType.REPETER,
            'jusqu\'a': TokenType.JUSQUA,
            'jusqua': TokenType.JUSQUA,
            'pour': TokenType.POUR,
            'allant': TokenType.ALLANT,
            'de': TokenType.DE,
            'a': TokenType.A,
            'pas': TokenType.PAS,
            'entier': TokenType.ENTIER,
            'reel': TokenType.REEL,
            'div': TokenType.DIV,
            'mod': TokenType.MOD,
            'et': TokenType.ET,
            'ou': TokenType.OU,
        }
    
    def current_char(self) -> Optional[str]:
        if self.pos >= len(self.source):
            return None
        return self.source[self.pos]
    
    def peek_char(self, offset: int = 1) -> Optional[str]:
        pos = self.pos + offset
        if pos >= len(self.source):
            return None
        return self.source[pos]
    
    def advance(self):
        if self.pos < len(self.source):
            char = self.source[self.pos]
            
            # Track ONLY special characters (operators and delimiters) in character table
            if char in '+-*/<>=;:,.()\{\}\'':
                # Determine character category
                if char in '+-*/<>=':
                    category = 'OPERATOR'
                elif char in ';:,.()\{\}':
                    category = 'DELIMITER'
                else:
                    category = 'SPECIAL'
                
                if char in self.character_table:
                    self.character_table[char].count += 1
                else:
                    self.character_table[char] = CharacterTableEntry(
                        character=char,
                        ascii_code=ord(char),
                        category=category,
                        count=1
                    )
            
            if char == '\n':
                self.line += 1
                self.column = 1
            else:
                self.column += 1
            self.pos += 1
    
    def skip_whitespace(self):
        while self.current_char() and self.current_char() in ' \t\n\r':
            self.advance()
    
    def skip_comment(self):
        # Handle both {comment} and (*comment*) style comments
        start_line = self.line
        start_col = self.column
        
        if self.current_char() == '{':
            self.advance()
            while self.current_char() and self.current_char() != '}':
                self.advance()
            if self.current_char() == '}':
                self.advance()
            else:
                self.errors.append(f"Lexical Error at L{start_line}:C{start_col}: Unclosed comment - missing '}}' ")
        elif self.current_char() == '(' and self.peek_char() == '*':
            self.advance()  # skip (
            self.advance()  # skip *
            while self.current_char():
                if self.current_char() == '*' and self.peek_char() == ')':
                    self.advance()  # skip *
                    self.advance()  # skip )
                    return
                self.advance()
            self.errors.append(f"Lexical Error at L{start_line}:C{start_col}: Unclosed comment - missing '*)'")

    
    def read_number(self) -> Token:
        start_line = self.line
        start_col = self.column
        num_str = ''
        is_real = False
        has_error = False
        
        while self.current_char() and self.current_char().isdigit():
            num_str += self.current_char()
            self.advance()
        
        # Check for decimal point
        if self.current_char() == '.':
            # Check if next character is a digit
            if self.peek_char() and self.peek_char().isdigit():
                is_real = True
                num_str += self.current_char()
                self.advance()
                
                while self.current_char() and self.current_char().isdigit():
                    num_str += self.current_char()
                    self.advance()
            elif self.peek_char() and self.peek_char() == '.':
                # Case like "123.." - error
                self.errors.append(f"Lexical Error at L{start_line}:C{start_col}: Invalid number format '{num_str}.' - consecutive dots")
                has_error = True
            # else: single dot followed by non-digit, don't consume the dot
        
        # Check for invalid number formats
        # Numbers cannot be followed directly by letters (e.g., 123abc is invalid)
        if self.current_char() and self.current_char().isalpha():
            error_str = num_str
            while self.current_char() and (self.current_char().isalnum() or self.current_char() == '.'):
                error_str += self.current_char()
                self.advance()
            self.errors.append(f"Lexical Error at L{start_line}:C{start_col}: Invalid identifier '{error_str}' - cannot start with digit")
            return Token(TokenType.ERROR, error_str, start_line, start_col)
        
        # Check for multiple decimal points (e.g., 12.34.56)
        temp_pos = self.pos
        temp_check = num_str
        if is_real and self.current_char() == '.':
            while temp_pos < len(self.source) and self.source[temp_pos] in '.0123456789':
                temp_check += self.source[temp_pos]
                temp_pos += 1
            if temp_check.count('.') > 1:
                self.errors.append(f"Lexical Error at L{start_line}:C{start_col}: Invalid number format '{temp_check}' - multiple decimal points")
                has_error = True
        
        token_type = TokenType.REAL_CONST if is_real else TokenType.INTEGER_CONST
        const_type_str = 'REAL' if is_real else 'INTEGER'
        
        # Add to constant table only if no error
        if not has_error and num_str not in self.constant_table:
            self.constant_table[num_str] = ConstantTableEntry(num_str, const_type_str, start_line)
        
        return Token(token_type, num_str, start_line, start_col)
    
    def read_identifier(self) -> Token:
        start_line = self.line
        start_col = self.column
        id_str = ''
        
        # First character must be a letter
        if self.current_char() and self.current_char().isalpha():
            id_str += self.current_char()
            self.advance()
        
        # Followed by letters or digits only (no special characters except apostrophe for jusqu'a)
        while self.current_char() and (self.current_char().isalnum()):
            id_str += self.current_char()
            self.advance()
        
        # Check if it's a keyword
        id_lower = id_str.lower()
        
        # Special handling for jusqu'a
        if id_lower == 'jusqu' and self.current_char() == '\'':
            self.advance()  # skip '
            if self.current_char() == 'a':
                id_str += '\'a'
                self.advance()
                id_lower = 'jusqu\'a'
        
        # Check for invalid characters in identifier (like underscore, special chars)
        if self.current_char() and self.current_char() in '_@#$%^&!':
            error_str = id_str
            invalid_char = self.current_char()
            while self.current_char() and (self.current_char().isalnum() or self.current_char() in '_@#$%^&!'):
                error_str += self.current_char()
                self.advance()
            self.errors.append(f"Lexical Error at L{start_line}:C{start_col}: Invalid identifier '{error_str}' - contains invalid character '{invalid_char}'")
            return Token(TokenType.ERROR, error_str, start_line, start_col)
        
        if id_lower in self.keywords:
            token_type = self.keywords[id_lower]
            return Token(token_type, id_str, start_line, start_col)
        else:
            # Add to symbol table
            if id_str not in self.symbol_table:
                self.symbol_table[id_str] = SymbolTableEntry(id_str, TokenType.IDENTIFIER, start_line)
            
            return Token(TokenType.IDENTIFIER, id_str, start_line, start_col)
    
    def scan(self) -> List[Token]:
        in_constant_section = False
        waiting_for_constant_value = False
        current_constant_name = None
        
        while self.pos < len(self.source):
            self.skip_whitespace()
            
            if self.pos >= len(self.source):
                break
            
            char = self.current_char()
            
            # Comments
            if char == '{' or (char == '(' and self.peek_char() == '*'):
                self.skip_comment()
                continue
            
            # Numbers
            if char.isdigit():
                token = self.read_number()
                self.tokens.append(token)
                
                # If we're waiting for a constant value, add the named constant
                if waiting_for_constant_value and current_constant_name:
                    if current_constant_name not in self.constant_table:
                        self.constant_table[current_constant_name] = ConstantTableEntry(
                            current_constant_name, 'NAMED', token.line
                        )
                    waiting_for_constant_value = False
                    current_constant_name = None
                continue
            
            # Identifiers and Keywords
            if char.isalpha():
                token = self.read_identifier()
                self.tokens.append(token)
                
                # Track if we enter constant section
                if token.type == TokenType.CONSTANTE:
                    in_constant_section = True
                elif token.type == TokenType.VARIABLE:
                    in_constant_section = False
                
                # If in constant section and this is an identifier, it might be a constant name
                if in_constant_section and token.type == TokenType.IDENTIFIER:
                    current_constant_name = token.value
                
                continue
            
            # Operators and Delimiters
            start_line = self.line
            start_col = self.column
            
            # Two-character operators
            if char == ':' and self.peek_char() == '=':
                self.advance()
                self.advance()
                self.tokens.append(Token(TokenType.ASSIGN, ':=', start_line, start_col))
            elif char == '<' and self.peek_char() == '=':
                self.advance()
                self.advance()
                self.tokens.append(Token(TokenType.LE, '<=', start_line, start_col))
            elif char == '>' and self.peek_char() == '=':
                self.advance()
                self.advance()
                self.tokens.append(Token(TokenType.GE, '>=', start_line, start_col))
            elif char == '<' and self.peek_char() == '>':
                self.advance()
                self.advance()
                self.tokens.append(Token(TokenType.NE, '<>', start_line, start_col))
            # Single-character operators
            elif char == '+':
                self.advance()
                self.tokens.append(Token(TokenType.PLUS, '+', start_line, start_col))
            elif char == '-':
                self.advance()
                self.tokens.append(Token(TokenType.MINUS, '-', start_line, start_col))
            elif char == '*':
                self.advance()
                self.tokens.append(Token(TokenType.MULT, '*', start_line, start_col))
            elif char == '<':
                self.advance()
                self.tokens.append(Token(TokenType.LT, '<', start_line, start_col))
            elif char == '>':
                self.advance()
                self.tokens.append(Token(TokenType.GT, '>', start_line, start_col))
            elif char == '=':
                self.advance()
                self.tokens.append(Token(TokenType.EQ, '=', start_line, start_col))
                waiting_for_constant_value = True
            elif char == ';':
                self.advance()
                self.tokens.append(Token(TokenType.SEMICOLON, ';', start_line, start_col))
                waiting_for_constant_value = False
                current_constant_name = None
            elif char == ':':
                self.advance()
                self.tokens.append(Token(TokenType.COLON, ':', start_line, start_col))
            elif char == ',':
                self.advance()
                self.tokens.append(Token(TokenType.COMMA, ',', start_line, start_col))
            elif char == '.':
                self.advance()
                self.tokens.append(Token(TokenType.DOT, '.', start_line, start_col))
            elif char == '(':
                self.advance()
                self.tokens.append(Token(TokenType.LPAREN, '(', start_line, start_col))
            elif char == ')':
                self.advance()
                self.tokens.append(Token(TokenType.RPAREN, ')', start_line, start_col))
            else:
                # Invalid character
                self.errors.append(f"Error at L{start_line}:C{start_col}: Invalid character '{char}'")
                self.advance()
        
        # Add EOF token
        self.tokens.append(Token(TokenType.EOF, '', self.line, self.column))
        return self.tokens
    
    def write_tokens_to_file(self, filename: str = "TOKEN"):
        with open(filename, 'w', encoding='utf-8') as f:
            for token in self.tokens:
                f.write(f"{token.type.value} {token.value} {token.line} {token.column}\n")
    
    def write_symbol_table_to_file(self, filename: str = "SYMBOL_TABLE"):
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("="*60 + "\n")
            f.write("SYMBOL TABLE (Identifiers)\n")
            f.write("="*60 + "\n")
            f.write(f"{'Name':<20} | {'Type':<15} | {'First Line'}\n")
            f.write("-"*60 + "\n")
            for entry in self.symbol_table.values():
                f.write(f"{entry.name:<20} | {entry.token_type.value:<15} | {entry.line}\n")
            f.write("="*60 + "\n")
            f.write(f"Total Identifiers: {len(self.symbol_table)}\n")
    
    def write_character_table_to_file(self, filename: str = "CHARACTER_TABLE"):
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write("CHARACTER TABLE - Constants and Special Characters\n")
            f.write("="*80 + "\n")
            
            # Write all constants first
            f.write("\n=== CONSTANTS ===\n")
            f.write(f"{'Value':<25} | {'Type':<15} | {'First Line'}\n")
            f.write("-"*80 + "\n")
            
            # Separate constants by type
            integer_consts = []
            real_consts = []
            named_consts = []
            
            for entry in self.constant_table.values():
                if entry.const_type == 'INTEGER':
                    integer_consts.append(entry)
                elif entry.const_type == 'REAL':
                    real_consts.append(entry)
                elif entry.const_type == 'NAMED':
                    named_consts.append(entry)
            
            # Write integer constants
            if integer_consts:
                f.write("\n--- INTEGER CONSTANTS ---\n")
                for entry in integer_consts:
                    f.write(f"{entry.value:<25} | {entry.const_type:<15} | {entry.line}\n")
            
            # Write real constants
            if real_consts:
                f.write("\n--- REAL CONSTANTS ---\n")
                for entry in real_consts:
                    f.write(f"{entry.value:<25} | {entry.const_type:<15} | {entry.line}\n")
            
            # Write named constants
            if named_consts:
                f.write("\n--- NAMED CONSTANTS ---\n")
                for entry in named_consts:
                    f.write(f"{entry.value:<25} | {entry.const_type:<15} | {entry.line}\n")
            
            # Now write special characters
            f.write("\n\n=== SPECIAL CHARACTERS ===\n")
            f.write(f"{'Character':<15} | {'ASCII Code':<12} | {'Category':<12} | {'Count'}\n")
            f.write("-"*80 + "\n")
            
            # Categorize special characters
            operators = []
            delimiters = []
            specials = []
            
            for entry in self.character_table.values():
                if entry.category == 'OPERATOR':
                    operators.append(entry)
                elif entry.category == 'DELIMITER':
                    delimiters.append(entry)
                else:
                    specials.append(entry)
            
            # Write operators
            if operators:
                f.write("\n--- OPERATORS ---\n")
                for entry in sorted(operators, key=lambda x: x.ascii_code):
                    f.write(f"{entry.character:<15} | {entry.ascii_code:<12} | {entry.category:<12} | {entry.count}\n")
            
            # Write delimiters
            if delimiters:
                f.write("\n--- DELIMITERS ---\n")
                for entry in sorted(delimiters, key=lambda x: x.ascii_code):
                    f.write(f"{entry.character:<15} | {entry.ascii_code:<12} | {entry.category:<12} | {entry.count}\n")
            
            # Write special characters
            if specials:
                f.write("\n--- OTHER SPECIAL ---\n")
                for entry in sorted(specials, key=lambda x: x.ascii_code):
                    display_char = entry.character if entry.character != '\n' else '\\n'
                    f.write(f"{display_char:<15} | {entry.ascii_code:<12} | {entry.category:<12} | {entry.count}\n")
            
            f.write("\n" + "="*80 + "\n")
            f.write("SUMMARY:\n")
            f.write(f"Total Constants: {len(self.constant_table)}\n")
            f.write(f"  - Integer: {len(integer_consts)}\n")
            f.write(f"  - Real: {len(real_consts)}\n")
            f.write(f"  - Named: {len(named_consts)}\n")
            f.write(f"\nTotal Special Characters: {len(self.character_table)}\n")
            f.write(f"  - Operators: {len(operators)}\n")
            f.write(f"  - Delimiters: {len(delimiters)}\n")
            f.write(f"  - Other: {len(specials)}\n")
            f.write(f"Total Special Character Occurrences: {sum(e.count for e in self.character_table.values())}\n")
    
    def display_results(self):
        print("\n" + "="*70)
        print("SCANNER2025 - LEXICAL ANALYSIS RESULTS")
        print("="*70)
        
        print("\n--- TOKEN SEQUENCE ---")
        for i, token in enumerate(self.tokens, 1):
            print(f"{i:3d}. {token}")
        
        print("\n--- SYMBOL TABLE (Identifiers) ---")
        print(f"{'Name':<20} | {'Type':<15} | {'First Line'}")
        print("-" * 50)
        for entry in self.symbol_table.values():
            print(f"{entry.name:<20} | {entry.token_type.value:<15} | {entry.line}")
        
        print("\n--- CONSTANT TABLE ---")
        print(f"{'Value':<20} | {'Type':<15} | {'First Line'}")
        print("-" * 50)
        for entry in self.constant_table.values():
            print(f"{entry.value:<20} | {entry.const_type:<15} | {entry.line}")
        
        print("\n--- CHARACTER TABLE (Special Characters Only) ---")
        # Categorize for display
        categories = {'OPERATOR': [], 'DELIMITER': [], 'SPECIAL': []}
        for entry in self.character_table.values():
            if entry.category in categories:
                categories[entry.category].append(entry)
        
        for cat_name, entries in categories.items():
            if entries:
                print(f"\n{cat_name}S:")
                sorted_entries = sorted(entries, key=lambda x: x.count, reverse=True)
                for entry in sorted_entries:
                    display_char = entry.character if entry.character != '\n' else '\\n'
                    print(f"  '{display_char}' | ASCII: {entry.ascii_code:<4} | Count: {entry.count}")
        
        if self.errors:
            print("\n--- ERRORS ---")
            for error in self.errors:
                print(f"  {error}")
        else:
            print("\n--- NO ERRORS DETECTED ---")
        
        print("\n" + "="*70)
        print(f"Total Tokens: {len(self.tokens)}")
        print(f"Total Identifiers: {len(self.symbol_table)}")
        print(f"Total Constants: {len(self.constant_table)}")
        print(f"Total Unique Characters: {len(self.character_table)}")
        print(f"Total Errors: {len(self.errors)}")
        print("="*70 + "\n")


def main():
    import sys
    import os
    
    # Set UTF-8 encoding for console output (Windows compatibility)
    if sys.platform == 'win32':
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except:
            pass  # If reconfigure fails, continue with ASCII characters
    
    print("MiniPascal-Fr Scanner2025")
    print("=" * 70)
    
    # Determine input file
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        input_file = "source.txt"
    
    # Check if file exists
    if not os.path.exists(input_file):
        print(f"\n[ERROR] File '{input_file}' not found!")
        print(f"\nUsage: python scanner2025.py [input_file]")
        print(f"Example: python scanner2025.py source.txt")
        print(f"\nCreating a sample '{input_file}' file...")
        
        # Create a sample source file
        sample_code = """programme exemple;
constante
    max = 100;
    pi = 3.14;
variable
    x, y : entier;
    z : reel;
debut
    x := 10;
    y := 20;
    z := x + y * 2;
    si x < y alors
        x := x + 1
    sinon
        y := y - 1;
    tantque x < max faire
        x := x + 1;
    pour i allant de 1 a 10 faire
        debut
            y := y + i
        fin
fin.
"""
        with open(input_file, 'w', encoding='utf-8') as f:
            f.write(sample_code)
        print(f"[OK] Sample file '{input_file}' created successfully!")
        print(f"\nRun the program again to scan this file.")
        return
    
    # Read source code from file
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            source_code = f.read()
        print(f"\n[OK] Reading source code from '{input_file}'")
    except Exception as e:
        print(f"\n[ERROR] Error reading file: {e}")
        return
    
    print("\nSource Code:")
    print("-" * 70)
    print(source_code)
    print("-" * 70)
    
    # Create scanner and analyze
    scanner = Scanner(source_code)
    tokens = scanner.scan()
    
    # Display results on screen
    scanner.display_results()
    
    # Write tokens to file
    scanner.write_tokens_to_file("TOKEN")
    print("[OK] Tokens written to 'TOKEN' file")
    
    # Write symbol table to file
    scanner.write_symbol_table_to_file("SYMBOL_TABLE")
    print("[OK] Symbol table written to 'SYMBOL_TABLE' file")
    
    # Write character table to file (includes constants and special characters)
    scanner.write_character_table_to_file("CHARACTER_TABLE")
    print("[OK] Character table (with constants) written to 'CHARACTER_TABLE' file")
    
    # Write errors to file if any
    if scanner.errors:
        with open("ERRORS", 'w', encoding='utf-8') as f:
            f.write("="*60 + "\n")
            f.write("LEXICAL ERRORS\n")
            f.write("="*60 + "\n")
            for error in scanner.errors:
                f.write(error + "\n")
            f.write("="*60 + "\n")
            f.write(f"Total Errors: {len(scanner.errors)}\n")
        print("[OK] Errors written to 'ERRORS' file")
    
    print("\n" + "="*70)
    print("SCAN COMPLETE!")
    print(f"Input file:  {input_file}")
    print(f"Output files: TOKEN, SYMBOL_TABLE, CHARACTER_TABLE" + (", ERRORS" if scanner.errors else ""))
    print("="*70)


if __name__ == "__main__":
    main()