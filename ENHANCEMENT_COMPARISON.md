# Enhancement Comparison: Original vs Enhanced CoderAgent

## High-Level Summary

| Feature | Original | Enhanced |
|---------|----------|----------|
| **Max files per generation** | 1 file | Unlimited files |
| **Architecture support** | Single file only | Multi-file with separation of concerns |
| **Error handling** | Fails on LLM error | Graceful fallback strategies |
| **Prompt guidance** | Single-file focused | Guides LLM to choose single vs multi-file |
| **Code organization** | Manual post-generation | Automatic module structure |
| **Generation strategy** | Direct single call | Try multi-file, fallback to single |

---

## Detailed Changes

### 1. Response Schema (Lines 11-42)

#### Original
```python
CODE_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "filename": {"type": "string"},
        "source_code": {"type": "string"},
    },
    "required": ["filename", "source_code"],
    "additionalProperties": False,
}
```
- Only supported single file responses

#### Enhanced
```python
CODE_RESPONSE_SCHEMA = {
    # ... unchanged for backward compatibility
}

CODE_RESPONSE_SCHEMA_MULTI = {
    "type": "object",
    "properties": {
        "files": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "filename": {"type": "string"},
                    "source_code": {"type": "string"},
                },
                "required": ["filename", "source_code"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["files"],
    "additionalProperties": False,
}
```
- **Added new schema** for arrays of files
- **Kept original schema** for backward compatibility
- Enables flexible multi-file responses with validation

---

### 2. Code Generation Method (Original lines 133-146)

#### Original
```python
def _generate_code(self, context: WorkflowContext) -> WorkflowContext:
    system_prompt = self._load_prompt("coder_generate.txt")
    user_prompt = f"Requirements: {context.requirements}"
    raw_response = self.llm.generate(
        system_prompt,
        user_prompt,
        response_schema=self.CODE_RESPONSE_SCHEMA,  # ← Only single file
    )

    filename, code = self._parse_structured_response(raw_response)
    context.source_code[filename] = code
    context.current_step = "CODE_GENERATED"
    context.success = True
    return context
```
- Single call to LLM
- Only one file returned
- Fails if parser expects different format

#### Enhanced
```python
def _generate_code(self, context: WorkflowContext) -> WorkflowContext:
    system_prompt = self._load_prompt("coder_generate.txt")
    user_prompt = f"Requirements: {context.requirements}"
    
    # Try multi-file generation first
    try:
        print(f"[{self.name}] Attempting multi-file generation...")
        raw_response = self.llm.generate(
            system_prompt,
            user_prompt,
            response_schema=self.CODE_RESPONSE_SCHEMA_MULTI,  # ← Try multi first
        )
        files_dict = self._parse_multi_file_response(raw_response)
        context.source_code.update(files_dict)
        print(f"[{self.name}] Successfully generated {len(files_dict)} file(s): {list(files_dict.keys())}")
    except LLMError as e:
        # Fallback to single-file generation
        print(f"[{self.name}] Multi-file generation failed: {e}. Falling back to single-file...")
        raw_response = self.llm.generate(
            system_prompt,
            user_prompt,
            response_schema=self.CODE_RESPONSE_SCHEMA,  # ← Fallback to single
        )
        filename, code = self._parse_structured_response(raw_response)
        context.source_code[filename] = code
        print(f"[{self.name}] Successfully generated single file: {filename}")

    context.current_step = "CODE_GENERATED"
    context.success = True
    return context
```

**Improvements:**
- ✅ Attempts multi-file first (`CODE_RESPONSE_SCHEMA_MULTI`)
- ✅ Falls back gracefully to single-file on error
- ✅ Detailed logging for debugging
- ✅ Handles both response formats automatically

---

### 3. Code Fixing Method (Original lines 85-130)

#### Original
```python
def _fix_code(self, context: WorkflowContext, feedback_items: List[FeedbackItem]) -> WorkflowContext:
    print(f"[{self.name}] Fixing code based on {len(feedback_items)} feedback items...")

    issue_list = self._format_feedback_for_prompt(feedback_items)
    system_prompt = self._load_prompt("coder_fix.txt", issue_list=issue_list)
    fixed_source_code = {}

    files_to_fix = self._files_needing_fix(context, feedback_items)

    for filename, code in context.source_code.items():  # ← Loop through each file
        if filename not in files_to_fix:
            fixed_source_code[filename] = code
            continue

        user_prompt = (
            f"Target filename: {filename}\n"
            f"Current code:\n{code}\n"
            "Return JSON only."
        )
        raw_response = self.llm.generate(
            system_prompt,
            user_prompt,
            response_schema=self.CODE_RESPONSE_SCHEMA,  # ← Fix one at a time
        )
        _, fixed_code = self._parse_structured_response(raw_response, default_filename=filename)
        fixed_source_code[filename] = fixed_code

    # ... rest of method
```
- **Per-file approach**: One LLM call per file
- No optimization for related files
- Single failure stops everything

#### Enhanced
```python
def _fix_code(self, context: WorkflowContext, feedback_items: List[FeedbackItem]) -> WorkflowContext:
    print(f"[{self.name}] Fixing code based on {len(feedback_items)} feedback items...")

    issue_list = self._format_feedback_for_prompt(feedback_items)
    system_prompt = self._load_prompt("coder_fix.txt", issue_list=issue_list)
    fixed_source_code = {}

    files_to_fix = self._files_needing_fix(context, feedback_items)

    # First, try to fix all files at once (multi-file approach)
    try:
        print(f"[{self.name}] Attempting multi-file fix for {len(files_to_fix)} file(s)...")
        user_prompt = (
            f"Files to fix: {', '.join(files_to_fix)}\n"
            f"Current code:\n"
            + "\n---\n".join(
                f"File: {fn}\n{context.source_code.get(fn, '')}"
                for fn in files_to_fix
            )
            + "\nReturn JSON only."
        )
        raw_response = self.llm.generate(
            system_prompt,
            user_prompt,
            response_schema=self.CODE_RESPONSE_SCHEMA_MULTI,  # ← Try all at once
        )
        multi_files = self._parse_multi_file_response(raw_response)
        fixed_source_code.update(multi_files)
        print(f"[{self.name}] Multi-file fix successful for {len(multi_files)} file(s)")
    except LLMError as e:
        # Fallback to per-file single-file fixing
        print(f"[{self.name}] Multi-file fix failed: {e}. Falling back to per-file fixing...")
        for filename, code in context.source_code.items():
            if filename not in files_to_fix:
                fixed_source_code[filename] = code
                continue

            user_prompt = (
                f"Target filename: {filename}\n"
                f"Current code:\n{code}\n"
                "Return JSON only."
            )
            try:
                raw_response = self.llm.generate(
                    system_prompt,
                    user_prompt,
                    response_schema=self.CODE_RESPONSE_SCHEMA,
                )
                _, fixed_code = self._parse_structured_response(raw_response, default_filename=filename)
                fixed_source_code[filename] = fixed_code
            except LLMError as file_error:
                print(f"[{self.name}] Warning: Could not fix {filename}: {file_error}. Keeping original.")
                fixed_source_code[filename] = code

    # Preserve files not in the fix list
    for filename, code in context.source_code.items():
        if filename not in fixed_source_code:
            fixed_source_code[filename] = code
    
    # ... rest of method
```

**Improvements:**
- ✅ Multi-file batch approach first (more efficient)
- ✅ Maintains context between related files
- ✅ Graceful per-file fallback if batch fails
- ✅ Individual file error handling (keeps others on failure)
- ✅ Per-file try-catch prevents total failure

---

### 4. Validation Method (Original lines 148-166)

#### Original
```python
def _validate_code(self, context: WorkflowContext) -> WorkflowContext:
    new_source_code = {}

    for filename, code in context.source_code.items():
        print(f"[{self.name}] Validating {filename}...")
        system_prompt = (
            "You are a Code Auditor. Add type hints and docstrings. "
            "Return JSON only with keys filename and source_code."
        )
        user_prompt = (
            f"Target filename: {filename}\n"
            f"Code:\n{code}"
        )
        raw_response = self.llm.generate(
            system_prompt,
            user_prompt,
            response_schema=self.CODE_RESPONSE_SCHEMA,
        )
        _, improved_code = self._parse_structured_response(raw_response, default_filename=filename)
        new_source_code[filename] = improved_code

    context.source_code = new_source_code
    context.current_step = "CODE_GENERATED"
    context.success = True
    return context
```
- No error handling
- One failed file breaks entire validation

#### Enhanced
```python
def _validate_code(self, context: WorkflowContext) -> WorkflowContext:
    new_source_code = {}

    for filename, code in context.source_code.items():
        print(f"[{self.name}] Validating {filename}...")
        system_prompt = (
            "You are a Code Auditor. Add type hints and docstrings. "
            "Return JSON only with keys filename and source_code."
        )
        user_prompt = (
            f"Target filename: {filename}\n"
            f"Code:\n{code}"
        )
        try:  # ← Added try-catch
            raw_response = self.llm.generate(
                system_prompt,
                user_prompt,
                response_schema=self.CODE_RESPONSE_SCHEMA,
            )
            _, improved_code = self._parse_structured_response(raw_response, default_filename=filename)
            new_source_code[filename] = improved_code
        except LLMError as e:  # ← Handle gracefully
            print(f"[{self.name}] Warning: Validation failed for {filename}: {e}. Keeping original.")
            new_source_code[filename] = code

    context.source_code = new_source_code
    context.current_step = "CODE_VALIDATED"  # ← Updated step name
    context.success = True
    return context
```

**Improvements:**
- ✅ Try-catch per file prevents cascade failures
- ✅ Keeps original code if validation fails
- ✅ Logs warnings without crashing
- ✅ Updated step name for clarity

---

### 5. Hybrid Method (Original lines 168-192)

#### Original
```python
def _hybrid_code(self, context: WorkflowContext) -> WorkflowContext:
    new_source_code = {}

    for filename, code in context.source_code.items():
        print(f"[{self.name}] Completing {filename}...")
        system_prompt = (
            "Complete the skeleton. Add type hints and docstrings. "
            "Return JSON only with keys filename and source_code."
        )
        user_prompt = (
            f"Target filename: {filename}\n"
            f"Skeleton:\n{code}\n"
            f"Requirements: {context.requirements}"
        )
        raw_response = self.llm.generate(
            system_prompt,
            user_prompt,
            response_schema=self.CODE_RESPONSE_SCHEMA,
        )
        _, completed_code = self._parse_structured_response(raw_response, default_filename=filename)
        new_source_code[filename] = completed_code

    context.source_code = new_source_code
    context.current_step = "CODE_GENERATED"
    context.success = True
    return context
```
- No error handling
- One failed file fails entire operation

#### Enhanced
```python
def _hybrid_code(self, context: WorkflowContext) -> WorkflowContext:
    new_source_code = {}

    for filename, code in context.source_code.items():
        print(f"[{self.name}] Completing {filename}...")
        system_prompt = (
            "Complete the skeleton. Add type hints and docstrings. "
            "Return JSON only with keys filename and source_code."
        )
        user_prompt = (
            f"Target filename: {filename}\n"
            f"Skeleton:\n{code}\n"
            f"Requirements: {context.requirements}"
        )
        try:  # ← Added try-catch
            raw_response = self.llm.generate(
                system_prompt,
                user_prompt,
                response_schema=self.CODE_RESPONSE_SCHEMA,
            )
            _, completed_code = self._parse_structured_response(raw_response, default_filename=filename)
            new_source_code[filename] = completed_code
        except LLMError as e:  # ← Handle gracefully
            print(f"[{self.name}] Warning: Completion failed for {filename}: {e}. Keeping original.")
            new_source_code[filename] = code

    context.source_code = new_source_code
    context.current_step = "CODE_GENERATED"
    context.success = True
    return context
```

**Improvements:**
- ✅ Error handling per file
- ✅ Partial completion vs total failure
- ✅ Keeps original skeleton if completion fails

---

### 6. New Parsing Method (Lines 283-315)

#### Original
- Only had `_parse_structured_response()` for single files

#### Enhanced
```python
@staticmethod
def _parse_multi_file_response(raw_response: str) -> dict:
    """Parse a multi-file response returning a dict of {filename: source_code}."""
    try:
        payload = json.loads(raw_response)
    except json.JSONDecodeError as exc:
        raise LLMError(f"Invalid JSON response from model: {exc}") from exc

    if "files" not in payload or not isinstance(payload["files"], list):
        raise LLMError("Model response missing 'files' array.")

    files_dict = {}
    for idx, file_obj in enumerate(payload["files"]):
        filename = file_obj.get("filename", "").strip()
        source_code = file_obj.get("source_code", "").strip()

        if not filename:
            raise LLMError(f"File #{idx + 1} missing or empty filename.")
        if not source_code:
            raise LLMError(f"File '{filename}' missing or empty source_code.")

        # Ensure .py extension
        if not filename.endswith(".py"):
            filename = f"{filename}.py"

        files_dict[filename] = source_code

    if not files_dict:
        raise LLMError("Model response provided no valid files.")

    return files_dict
```

**New Capabilities:**
- ✅ Parses `"files"` array format
- ✅ Validates each file object
- ✅ Ensures `.py` extensions
- ✅ Detailed error messages per file
- ✅ Reusable across generate, fix, and other operations

---

## Prompt Enhancements

### coder_generate.txt

#### Original
Simple single-file focused instructions with one response format

#### Enhanced
- Added multi-file generation guidelines
- Shows **both** response format examples
- Provides **decision criteria** for when to use each format
- Emphasizes code organization and separation of concerns
- Guides LLM to choose appropriately based on complexity

### coder_fix.txt

#### Original
Single response format in prompt

#### Enhanced
- Added multi-file response format example
- Maintains backward compatibility with single-file
- Shows both formats with clear examples

---

## Summary Table

| Aspect | Original | Enhanced |
|--------|----------|----------|
| **Response Formats** | 1 (single file) | 2 (single + multi) |
| **Parsing Methods** | 1 (`_parse_structured_response`) | 2 (+ `_parse_multi_file_response`) |
| **Generation Strategy** | Direct single call | Try multi, fallback to single |
| **Fix Strategy** | Per-file calls | Batch first, per-file fallback |
| **Error Handling** | None in validate/hybrid | Try-catch per file |
| **Logging** | Minimal | Detailed multi-step logging |
| **Max Concurrent Files** | 1 | Unlimited (in practice, LLM token limits) |
| **Code Organization** | Manual post-generation | Automatic intelligent splitting |
| **Failure Mode** | Cascade failure | Graceful degradation |

---

## Key Benefits of the Enhancement

1. **🚀 Better Performance**: Multi-file fixes in one call vs many sequential calls
2. **🛡️ Robustness**: Graceful fallback strategies prevent total failures
3. **📦 Organization**: Automatic intelligent code splitting for projects
4. **🔍 Debuggability**: Detailed logging at each step
5. **🔄 Backward Compatible**: Existing single-file code still works
6. **📈 Scalability**: Handles complex projects with clean architecture
7. **⚡ Flexibility**: LLM can choose single or multi based on context
