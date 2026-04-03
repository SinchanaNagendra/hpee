# Multi-File Code Generation Enhancement Guide

## Overview

The CoderAgent has been enhanced to generate **multiple files** when you provide requirements for a complete application or project (like "create a todo app").

## Key Enhancements

### 1. **Dual Response Schema**

The agent now supports two response formats:

#### Single File Response (Backward Compatible)
```json
{
  "filename": "module.py",
  "source_code": "# code here"
}
```

#### Multiple Files Response (New)
```json
{
  "files": [
    {
      "filename": "models.py",
      "source_code": "# models code"
    },
    {
      "filename": "manager.py",
      "source_code": "# manager code"
    },
    {
      "filename": "cli.py",
      "source_code": "# CLI code"
    }
  ]
}
```

### 2. **Smart Format Selection**

The system automatically chooses the appropriate format:

- **Multi-file mode**: When requirements describe a full application/project
- **Single-file mode**: When requirements describe a simple utility or component

The LLM prompt guides this decision with clear examples and criteria.

### 3. **Intelligent Fallback Strategy**

If multi-file generation fails:
1. The agent **automatically attempts single-file generation**
2. Individual files are processed one-by-one if needed
3. Graceful error handling with clear logging

## Implementation Details

### Modified Methods

#### `_generate_code()`
- Attempts multi-file generation first via `CODE_RESPONSE_SCHEMA_MULTI`
- Falls back to single-file if multi-file fails
- Includes detailed logging for debugging

#### `_fix_code()`
- Now supports fixing multiple files in a single LLM call
- Maintains backward compatibility with per-file fixing
- Preserves files not in the feedback list

#### `_parse_multi_file_response()`
- New static method to parse multi-file JSON responses
- Validates each file object has required fields
- Ensures `.py` extension on all files
- Provides detailed error messages

#### `_validate_code()` and `_hybrid_code()`
- Updated to handle multiple files in context
- Include error handling to prevent complete failure if one file fails

### Enhanced Prompts

#### `coder_generate.txt`
- Added guidelines for multi-file project structure
- Provides both response format examples
- Includes decision criteria (when to use multi vs single file)
- Emphasizes clean architecture and separation of concerns

#### `coder_fix.txt`
- Updated to support multi-file fixes
- Shows both response formats
- Maintains backward compatibility

## Usage Examples

### Example 1: Generate a Todo App

```python
from orchestrator.core.context import WorkflowContext
from orchestrator.agents.coder import CoderAgent

context = WorkflowContext(
    requirements="""
    Create a complete Todo application with:
    1. A Todo item class with properties: id, title, description, completed status
    2. A TodoManager class for CRUD operations
    3. File-based JSON storage
    4. CLI interface for user interaction
    5. Search and filter functionality
    """,
    mode="GENERATE",
)

coder = CoderAgent()
result = coder.execute(context)

# Access generated files
for filename, code in result.source_code.items():
    print(f"Generated: {filename}")
    # Save to disk, etc.
```

### Example 2: Generate a Simple Utility

```python
context = WorkflowContext(
    requirements="""
    Create a password strength validator function that checks:
    - Minimum 8 characters
    - Contains uppercase and lowercase letters
    - Contains at least one digit
    - Contains special characters
    - Returns detailed validation report
    """,
    mode="GENERATE",
)

result = coder.execute(context)
# Single file: password_validator.py
```

### Example 3: Fix Multiple Files

```python
# If feedback items reference multiple files
result = coder._fix_code(context, feedback_items)
# All files are fixed in the workflow
```

## Files Modified

1. **`src/orchestrator/agents/coder.py`**
   - Added `CODE_RESPONSE_SCHEMA_MULTI`
   - Added `_parse_multi_file_response()` method
   - Enhanced `_generate_code()`, `_fix_code()`, `_validate_code()`, `_hybrid_code()`

2. **`src/orchestrator/prompts/coder_generate.txt`**
   - Added multi-file generation guidelines
   - Provided both response format examples
   - Added decision criteria

3. **`src/orchestrator/prompts/coder_fix.txt`**
   - Updated to show multi-file response format
   - Maintained single-file backward compatibility

## Benefits

✅ **Better Code Organization**
- Applications are split into logical, testable modules
- Cleaner separation of concerns
- Easier to maintain and extend

✅ **Natural Multi-File Projects**
- Web apps, CLIs, and frameworks generate with appropriate structure
- No need to ask the LLM to generate multiple files manually
- Automatic module naming and organization

✅ **Backward Compatible**
- Single-file requirements still work perfectly
- Existing code and prompts are enhanced, not replaced
- Graceful fallback strategies

✅ **Better Developer Experience**
- Clear, organized project structure ready to use
- Less post-generation refactoring needed
- Type hints and docstrings throughout

## Testing

Run the example to see it in action:

```bash
python example_multi_file_generation.py
```

This will:
1. Generate a complete Todo app with multiple files
2. Generate a simple password validator utility
3. Save all files to `output/todo_app/`

## Notes

- The LLM decides whether to generate single or multiple files based on requirements
- All generated code includes type hints and Google-style docstrings
- PEP 8 compliance is enforced through prompts
- Generated files are immediately usable and importable
- Code is production-grade with proper error handling

## Future Enhancements

Potential improvements:
- Template-based file generation for specific project types
- Auto-generation of `__init__.py` files for package structure
- Configuration file generation (setup.py, pyproject.toml, etc.)
- Automatic dependency extraction and requirements.txt generation
- Integration with file_manager for automatic saving
