"""Script to check whether we may read from and write to string"""

#!/usr/bin/env python

import traceback

from planarity import (
    QUIETMODE_NONE,
    WRITE_G6,
    gp_SetQuietMode,
    G6ReadIterator,
    G6WriteIterator,
    Graph,
)

if __name__ == "__main__":
    gp_SetQuietMode(QUIETMODE_NONE)

    unencodable_string = "\ud800"
    # Example from p. 84 of the nauty and Traces User's Guide; see
    # https://pallini.di.uniroma1.it/Guide.html
    g6_encoded_graph = '''>>graph6<<DQc
'''
    expected_output_chars = g6_encoded_graph.replace('\n', '\\n')

    graph = Graph()

    try:
        print(
                "\t[INFO] Trying to gp_ReadFromString() with unencodable graph "
                "input string.\n"
            )
        graph.gp_ReadFromString(unencodable_string)
    except ValueError as expected_encoding_error:
        print(
            "\t[INFO] gp_ReadFromString() successfully detected unencodable "
            "graph input string:\n"
        )
        traceback.print_exception(expected_encoding_error)
        print()
        print('='*50)
        print()

    try:
        graph.gp_ReadFromString(g6_encoded_graph)
    except RuntimeError as read_error:
        read_error.add_note(
            f"Failed to read graph from string: '{g6_encoded_graph}'"
        )

    output = graph.gp_WriteToString(WRITE_G6)
    if g6_encoded_graph != output:
        print("[ERROR] Graph written to string doesn't equal the input string.")
    else:
        print("[SUCCESS] Graph written to string matches the input string.")

    actual_output = output.replace('\n', '\\n')
    print(
        f"\t.g6 encoded input: '{expected_output_chars}' "
        f"was written as '{actual_output}'"
    )

    print()
    print('='*75)
    print()

    graph = Graph()
    reader = G6ReadIterator(graph)

    try:
        print(
            "\t[INFO] Trying to g6_InitReaderWithString() with unencodable "
            "graph input string.\n"
        )
        reader.g6_InitReaderWithString(unencodable_string)
    except ValueError as expected_encoding_error:
        print(
            "\t[INFO] Successfully detected unencodable graph input string:\n"
        )
        traceback.print_exception(expected_encoding_error)
        print()
        print('='*50)
        print()

    try:
        reader.g6_InitReaderWithString(g6_encoded_graph)
    except RuntimeError as init_error:
        init_error.add_note(
            f"Failed to initialize reader with string '{g6_encoded_graph}'"
        )
        raise

    reader.g6_ReadGraph()
    reader.g6_FreeReader()

    writer = G6WriteIterator(graph)
    writer.g6_InitWriterWithString()
    writer.g6_WriteGraph()

    # NOTE: Comment-out the following lines if you want to see the exception
    # raised when you don't explicitly call g6_FreeWriter() after writing to
    # string
    output = writer.g6_FreeWriter()

    if g6_encoded_graph != output:
        print(
            "[ERROR] Graph written to string doesn't equal the input string."
        )
    else:
        print("[SUCCESS] Graph written to string matches the input string.")

    actual_output = output.replace('\n', '\\n')
    print(
        f"\t.g6 encoded input: '{expected_output_chars}' "
        f"was written as '{actual_output}'"
    )
