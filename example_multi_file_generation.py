#!/usr/bin/env python3
"""
Example demonstrating multi-file code generation with the enhanced CoderAgent.

This example shows how to generate a complete Todo App with multiple Python modules.
"""

import sys
from pathlib import Path

# Add src to path so we can import orchestrator modules
sys.path.insert(0, str(Path(__file__).parent / "src"))

from orchestrator.core.context import WorkflowContext
from orchestrator.agents.coder import CoderAgent


def example_todo_app_generation():
    """
    Example: Generate a complete todo app with multiple files.
    
    The enhanced CoderAgent will automatically:
    1. Detect that this is a multi-file project
    2. Generate multiple well-organized Python files
    3. Ensure clean separation of concerns
    """
    print("=" * 70)
    print("Multi-File Code Generation Example: Todo App")
    print("=" * 70)

    # Create a workflow context with todo app requirements
    context = WorkflowContext(  # type: ignore
        requirements="""
        Create a complete Todo application with the following features:
        1. A Todo item class with properties: id, title, description, completed status, due_date
        2. A TodoManager class that handles CRUD operations (create, read, update, delete)
        3. A file-based storage system using JSON to persist todos
        4. A CLI interface that allows users to:
           - Add a new todo
           - List all todos (with filter options for completed/incomplete)
           - Mark a todo as complete
           - Delete a todo
           - Search todos by keyword
        5. Include proper error handling and validation throughout
        6. Use Python best practices: type hints, docstrings, PEP 8 compliance
        """,
        mode="GENERATE",
    )

    # Initialize the Coder Agent
    coder = CoderAgent()

    # Execute the code generation
    print("\n[INFO] Starting multi-file code generation...")
    print("[INFO] Mode:", context.mode)
    print("[INFO] Requirements:", context.requirements[:100] + "...")

    result_context = coder.execute(context)

    # Display results
    print("\n" + "=" * 70)
    print("Generation Results:")
    print("=" * 70)

    if result_context.success:
        print(f"✓ Code generation successful!")
        print(f"✓ Generated {len(result_context.source_code)} file(s):")
        print(f"✓ Step: {result_context.current_step}\n")

        for filename, code in result_context.source_code.items():
            lines = code.split("\n")
            print(f"\n{'─' * 70}")
            print(f"File: {filename} ({len(lines)} lines)")
            print(f"{'─' * 70}")
            # Print first 20 lines of each file
            preview_lines = min(20, len(lines))
            for i, line in enumerate(lines[:preview_lines], 1):
                print(f"{i:3d}: {line}")
            if len(lines) > preview_lines:
                print(f"... ({len(lines) - preview_lines} more lines)")

        # Save generated files to output directory
        output_dir = Path(__file__).parent / "output" / "todo_app"
        output_dir.mkdir(parents=True, exist_ok=True)

        print(f"\n{'=' * 70}")
        print("Saving generated files to output directory...")
        print(f"{'=' * 70}")

        for filename, code in result_context.source_code.items():
            filepath = output_dir / filename
            filepath.parent.mkdir(parents=True, exist_ok=True)
            filepath.write_text(code, encoding="utf-8")
            print(f"✓ Saved: {filepath}")

        print(f"\n✓ All files saved to: {output_dir}")

    else:
        print(f"✗ Code generation failed!")
        print(f"✗ Error: {result_context.error_message}")
        return False

    return True


def example_simple_utility():
    """
    Example: Generate a simple single-file utility.
    
    The CoderAgent will recognize this is a simple requirement
    and generate a single focused file.
    """
    print("\n" + "=" * 70)
    print("Single-File Code Generation Example: Utility Function")
    print("=" * 70)

    context = WorkflowContext(  # type: ignore
        requirements="""
        Create a password strength validator function that:
        1. Checks password length (minimum 8 characters)
        2. Validates that it contains uppercase and lowercase letters
        3. Validates that it contains at least one digit
        4. Validates that it contains at least one special character
        5. Returns a detailed validation report with feedback
        """,
        mode="GENERATE",
    )

    coder = CoderAgent()
    result_context = coder.execute(context)

    if result_context.success:
        print(f"✓ Generated {len(result_context.source_code)} file(s)")
        for filename in result_context.source_code.keys():
            print(f"  - {filename}")
    else:
        print(f"✗ Generation failed: {result_context.error_message}")

    return result_context.success


if __name__ == "__main__":
    print("\n")
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 15 + "Enhanced CoderAgent Multi-File Generation" + " " * 12 + "║")
    print("╚" + "=" * 68 + "╝")

    # Run examples
    result1 = example_todo_app_generation()
    result2 = example_simple_utility()

    print("\n" + "=" * 70)
    print("Examples Completed")
    print("=" * 70)
    print(f"Todo App Generation: {'✓ PASSED' if result1 else '✗ FAILED'}")
    print(f"Utility Generation:  {'✓ PASSED' if result2 else '✗ FAILED'}")
