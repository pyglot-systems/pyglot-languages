# C# lexical structure for directive-free compilation units, pinned to C# 12.0.
# Section numbers are the current C# language specification's lexical-structure chapter.
#
# Every rule participates in one global scanner plan: there is no authored way at this
# revision to admit a rule only in a syntactic context, so the contextual keywords of the
# pinned version (get, set, init, var, async, await, where, yield, partial, ...) are NOT
# rules here -- they stay IDENTIFIERs and the grammar reads them as identifiers. The
# contract a contextual acquisition needs is stated in README.md under "Lexical capability
# gaps", together with the measured counterexample showing why authored `GET > IDENTIFIER`
# dominance is not a substitute.

# Identifiers and escaped identifiers (available_identifier, @ identifier). Unicode escape
# sequences inside identifiers and normalization-aware keyword comparison are outside the
# stateless-regex scanner's contract, so an identifier is exactly what its Unicode categories
# spell; `@`-prefixed keywords are ordinary identifiers here as they are in the language.
IDENTIFIER = /@?(?:_|\p{L}|\p{Nl})(?:_|\p{L}|\p{Nl}|\p{Nd}|\p{Pc}|\p{Mn}|\p{Mc}|\p{Cf})*/ -> IDENTIFIER

# Integer and real literal *tokenization* is bounded here; range, overflow and suffix-combination
# checks are semantic analysis and are not attempted by this scanner.
#
# Every numeral shape below, and the four shapes deliberately absent, were measured against the
# reference parser (Microsoft.CodeAnalysis.CSharp 4.12.0, LanguageVersion.Preview, syntax channel
# only). The inherited C# 1.x experiment claimed that C# 8.0 admits a trailing digit separator and
# carried an optional trailing `_` on every digit run; that is refuted by measurement: `1_`, `0x1_`,
# `0b1_` and `1.5_` are each rejected with CS1013, so a separator only ever sits *between* digits.
# Between digits the count is unbounded and irrelevant: `1_2`, `1__2`, `1___0`, `1____2`, `1_____2`,
# `1_2__3`, `1__2___3`, `1__0.5__5`, `0x1__F` and `0b1__0` are all syntax-clean, while `1_`, `1__`
# and `12__` are each CS1013. A digit run is therefore one-or-more digits followed by any number of
# `one-or-more separators then one-or-more digits` groups -- written `[0-9]+(?:_+[0-9]+)*` below, the
# same shape for the hex and binary digit classes.
#
# A digit run written `[0-9](?:_+[0-9])*` is *not* that language and this rule was wrong before: each
# iteration after the first must open with a separator, so `f123` against `[a-z][0-9](?:_+[0-9])*`
# yields the token `f1` and then a failure at offset 2. That partial token is the evidence that the
# star took its empty iteration correctly -- a starred group whose body is mandatory-bodied iterates
# zero times exactly as written -- so the behaviour is the authored language, not a generator defect.
# The leading `+` is what makes the run a run; keeping it is what makes `1__0` lex as one INTEGER.
#
# A bare trailing dot is not a real literal: `1.` is rejected (CS1001), while `1.f` and `1.e3` are
# accepted, so the dot-without-fraction alternative exists only behind a suffix or an exponent.
# Every alternative therefore needs a decimal point, an exponent or a floating-point suffix, which
# also means a plain integer never ties with INTEGER at plan build time. Hex and binary literals
# take no f/d/m suffix, which removes the hex digit `f` versus float suffix `f` tie.
REAL = /(?:(?:[0-9]+(?:_+[0-9]+)*\.(?:[0-9]+(?:_+[0-9]+)*)?|[0-9]+(?:_+[0-9]+)*|\.[0-9]+(?:_+[0-9]+)*)[eE][+-]?[0-9]+(?:_+[0-9]+)*(?:[fFdDmM])?|[0-9]+(?:_+[0-9]+)*\.[0-9]+(?:_+[0-9]+)*(?:[fFdDmM])?|\.[0-9]+(?:_+[0-9]+)*(?:[fFdDmM])?|[0-9]+(?:_+[0-9]+)*\.(?:[fFdDmM])|[0-9]+(?:_+[0-9]+)*(?:[fFdDmM]))/ -> REAL
# Digit separators, binary literals (both C# 7.0) and the suffix pairs. Hex and binary literals keep
# their own digit classes so a hex `F` cannot be read as a floating-point suffix.
INTEGER = /(?:0[xX][0-9A-Fa-f]+(?:_+[0-9A-Fa-f]+)*|0[bB][01]+(?:_+[01]+)*|[0-9]+(?:_+[0-9]+)*)(?:[uU][lL]?|[lL][uU]?)?/ -> INTEGER
# The three literal rules below stay on the raw-pattern route because of their escape sets, not for
# brevity. Measured with the pinned scanner's own source reader, one probe rule per escape: the native
# spelling accepts backslash-t, backslash-n and backslash-r both bare in a class and as a quoted class
# member, and refuses every other escape these rules need -- backslash-a, backslash-b, backslash-f,
# backslash-v and backslash-0 each report UnsupportedEscape at their own letter, a class or literal
# member written as a backslash-u or backslash-U code-point escape reports UnsupportedEscape('u'), and
# a backslash-p property class such as Zs, which IDENTIFIER and the comment rules would need as a class
# element, reports UnsupportedEscape('p'). A quoted class member is also narrower than a bare one:
# the class of quoted members tab and newline builds while the same escapes as bare members are
# accepted and quoted backslash-a, backslash-v and backslash-f are refused, so an author cannot read
# the shorthand support of a bare class across to its quoted members. The C# escape set additionally
# needs the counted hex repetitions x{1,4}, u{4} and U{8} beside those escapes; the counts are
# expressible in the raw route used here, so what blocks a native spelling of these three rules is the
# escapes and the property class, not the counts. README 'Lexical capability gaps' carries the full
# inventory and the requirement addressed to the lexical owner.
CHARACTER = /'(?:[^'\\\r\n]|\\(?:['"?\\0abfnrtv]|x[0-9A-Fa-f]{1,4}|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}))'/ -> CHARACTER
STRING = /"(?:[^"\\\r\n]|\\(?:['"?\\0abfnrtv]|x[0-9A-Fa-f]{1,4}|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}))*"/ -> STRING
VERBATIM_STRING = /@"(?:[^"]|"")*"/ -> STRING

# C# 1.x reserved words. Contextual words such as get/set remain identifiers;
# the current scanner cannot recognize them only in accessor contexts.
ABSTRACT = "abstract" -> ABSTRACT
AS = "as" -> AS
BASE = "base" -> BASE
BOOL = "bool" -> BOOL
BREAK = "break" -> BREAK
BYTE = "byte" -> BYTE
CASE = "case" -> CASE
CATCH = "catch" -> CATCH
CHAR = "char" -> CHAR
CHECKED = "checked" -> CHECKED
CLASS = "class" -> CLASS
CONST = "const" -> CONST
CONTINUE = "continue" -> CONTINUE
DECIMAL = "decimal" -> DECIMAL
DEFAULT = "default" -> DEFAULT
DELEGATE = "delegate" -> DELEGATE
DO = "do" -> DO
DOUBLE = "double" -> DOUBLE
ELSE = "else" -> ELSE
ENUM = "enum" -> ENUM
EVENT = "event" -> EVENT
EXPLICIT = "explicit" -> EXPLICIT
EXTERN = "extern" -> EXTERN
FALSE = "false" -> FALSE
FINALLY = "finally" -> FINALLY
FIXED = "fixed" -> FIXED
FLOAT = "float" -> FLOAT
FOR = "for" -> FOR
FOREACH = "foreach" -> FOREACH
GOTO = "goto" -> GOTO
IF = "if" -> IF
IMPLICIT = "implicit" -> IMPLICIT
IN = "in" -> IN
INT = "int" -> INT
INTERFACE = "interface" -> INTERFACE
INTERNAL = "internal" -> INTERNAL
IS = "is" -> IS
LOCK = "lock" -> LOCK
LONG = "long" -> LONG
NAMESPACE = "namespace" -> NAMESPACE
NEW = "new" -> NEW
NULL = "null" -> NULL
OBJECT = "object" -> OBJECT
OPERATOR = "operator" -> OPERATOR
OUT = "out" -> OUT
OVERRIDE = "override" -> OVERRIDE
PARAMS = "params" -> PARAMS
PRIVATE = "private" -> PRIVATE
PROTECTED = "protected" -> PROTECTED
PUBLIC = "public" -> PUBLIC
READONLY = "readonly" -> READONLY
REF = "ref" -> REF
RETURN = "return" -> RETURN
SBYTE = "sbyte" -> SBYTE
SEALED = "sealed" -> SEALED
SHORT = "short" -> SHORT
SIZEOF = "sizeof" -> SIZEOF
STACKALLOC = "stackalloc" -> STACKALLOC
STATIC = "static" -> STATIC
STRING_KW = "string" -> STRING_KW
STRUCT = "struct" -> STRUCT
SWITCH = "switch" -> SWITCH
THIS = "this" -> THIS
THROW = "throw" -> THROW
TRUE = "true" -> TRUE
TRY = "try" -> TRY
TYPEOF = "typeof" -> TYPEOF
UINT = "uint" -> UINT
ULONG = "ulong" -> ULONG
UNCHECKED = "unchecked" -> UNCHECKED
UNSAFE = "unsafe" -> UNSAFE
USHORT = "ushort" -> USHORT
USING = "using" -> USING
VIRTUAL = "virtual" -> VIRTUAL
VOID = "void" -> VOID
VOLATILE = "volatile" -> VOLATILE
WHILE = "while" -> WHILE

# Operators and punctuation use longest-match rules for compound forms.
PLUS_PLUS = "++" -> PLUS_PLUS
MINUS_MINUS = "--" -> MINUS_MINUS
ARROW = "->" -> ARROW
EQUAL_EQUAL = "==" -> EQUAL_EQUAL
BANG_EQUAL = "!=" -> BANG_EQUAL
LESS_EQUAL = "<=" -> LESS_EQUAL
GREATER_EQUAL = ">=" -> GREATER_EQUAL
AND_AND = "&&" -> AND_AND
OR_OR = "||" -> OR_OR
LESS_LESS = "<<" -> LESS_LESS
# No `>>` rule: C# closes nested type-argument lists with two independent `>` tokens
# (`List<List<int>>`) while `>>=` must stay a single token, and a global plan with a `>>`
# rule cannot serve both. Right shift is composed from two GREATER tokens in the grammar.
PLUS_EQUAL = "+=" -> PLUS_EQUAL
MINUS_EQUAL = "-=" -> MINUS_EQUAL
STAR_EQUAL = "*=" -> STAR_EQUAL
SLASH_EQUAL = "/=" -> SLASH_EQUAL
PERCENT_EQUAL = "%=" -> PERCENT_EQUAL
AMPERSAND_EQUAL = "&=" -> AMPERSAND_EQUAL
BAR_EQUAL = "|=" -> BAR_EQUAL
CARET_EQUAL = "^=" -> CARET_EQUAL
LESS_LESS_EQUAL = "<<=" -> LESS_LESS_EQUAL
GREATER_GREATER_EQUAL = ">>=" -> GREATER_GREATER_EQUAL
# C# 6.0+ compound and null-coalescing forms, plus the arrow used by expression bodies,
# lambda bindings and switch arms (lambda-arrow and switch-arrow are the same token spelling).
COALESCE = "??" -> COALESCE
COALESCE_EQUAL = "??=" -> COALESCE_EQUAL
EQUAL_GREATER = "=>" -> EQUAL_GREATER
DOT_DOT = ".." -> DOT_DOT

LBRACE = "{" -> LBRACE
RBRACE = "}" -> RBRACE
LBRACKET = "[" -> LBRACKET
RBRACKET = "]" -> RBRACKET
LPAREN = "(" -> LPAREN
RPAREN = ")" -> RPAREN
DOT = "." -> DOT
COMMA = "," -> COMMA
COLON = ":" -> COLON
SEMICOLON = ";" -> SEMICOLON
QUESTION = "?" -> QUESTION
PLUS = "+" -> PLUS
MINUS = "-" -> MINUS
STAR = "*" -> STAR
SLASH = "/" -> SLASH
PERCENT = "%" -> PERCENT
AMPERSAND = "&" -> AMPERSAND
BAR = "|" -> BAR
CARET = "^" -> CARET
BANG = "!" -> BANG
TILDE = "~" -> TILDE
EQUALS = "=" -> EQUALS
LESS = "<" -> LESS
GREATER = ">" -> GREATER

LINE_COMMENT = /\/\/[^\r\n\u0085\u2028\u2029]*/ -> skip
BLOCK_COMMENT = /\/\*(?:[^*]|\*+[^*\/])*\*+\// -> skip
WHITESPACE = /(?:\p{Zs}|[\t\n\v\f\r\u0085\u2028\u2029])+/ -> skip

# Reserved-word tokens win over IDENTIFIER only at equal source spellings.
ABSTRACT > IDENTIFIER
AS > IDENTIFIER
BASE > IDENTIFIER
BOOL > IDENTIFIER
BREAK > IDENTIFIER
BYTE > IDENTIFIER
CASE > IDENTIFIER
CATCH > IDENTIFIER
CHAR > IDENTIFIER
CHECKED > IDENTIFIER
CLASS > IDENTIFIER
CONST > IDENTIFIER
CONTINUE > IDENTIFIER
DECIMAL > IDENTIFIER
DEFAULT > IDENTIFIER
DELEGATE > IDENTIFIER
DO > IDENTIFIER
DOUBLE > IDENTIFIER
ELSE > IDENTIFIER
ENUM > IDENTIFIER
EVENT > IDENTIFIER
EXPLICIT > IDENTIFIER
EXTERN > IDENTIFIER
FALSE > IDENTIFIER
FINALLY > IDENTIFIER
FIXED > IDENTIFIER
FLOAT > IDENTIFIER
FOR > IDENTIFIER
FOREACH > IDENTIFIER
GOTO > IDENTIFIER
IF > IDENTIFIER
IMPLICIT > IDENTIFIER
IN > IDENTIFIER
INT > IDENTIFIER
INTERFACE > IDENTIFIER
INTERNAL > IDENTIFIER
IS > IDENTIFIER
LOCK > IDENTIFIER
LONG > IDENTIFIER
NAMESPACE > IDENTIFIER
NEW > IDENTIFIER
NULL > IDENTIFIER
OBJECT > IDENTIFIER
OPERATOR > IDENTIFIER
OUT > IDENTIFIER
OVERRIDE > IDENTIFIER
PARAMS > IDENTIFIER
PRIVATE > IDENTIFIER
PROTECTED > IDENTIFIER
PUBLIC > IDENTIFIER
READONLY > IDENTIFIER
REF > IDENTIFIER
RETURN > IDENTIFIER
SBYTE > IDENTIFIER
SEALED > IDENTIFIER
SHORT > IDENTIFIER
SIZEOF > IDENTIFIER
STACKALLOC > IDENTIFIER
STATIC > IDENTIFIER
STRING_KW > IDENTIFIER
STRUCT > IDENTIFIER
SWITCH > IDENTIFIER
THIS > IDENTIFIER
THROW > IDENTIFIER
TRUE > IDENTIFIER
TRY > IDENTIFIER
TYPEOF > IDENTIFIER
UINT > IDENTIFIER
ULONG > IDENTIFIER
UNCHECKED > IDENTIFIER
UNSAFE > IDENTIFIER
USHORT > IDENTIFIER
USING > IDENTIFIER
VIRTUAL > IDENTIFIER
VOID > IDENTIFIER
VOLATILE > IDENTIFIER
WHILE > IDENTIFIER
